"""Run matched MuJoCo trials. Seeds identify worlds, goals, readout noise and mechanics."""
import argparse
import csv
import gzip
import multiprocessing as mp
import time
from pathlib import Path
import numpy as np
from panel import Panel,bits,pack,ON,FIRE
from inference import Policy

# (robot, first seed, number of worlds, erasure, flip, mechanical scale, policies)
BROAD = 'serial random binary ecc independent entropy agnostic map active'
LIGHT = 'sparse fixedsingle entsingle fullsingle focus'
GRID = {
    'main':('omni',10000,2400,.35,.03,1,BROAD+' '+LIGHT+' oracle'),
    'mild':('omni',20000,900,.22,.02,1,'ecc active sparse focus entropy'),
    'clean':('omni',30000,300,0,0,1,'serial:3 serial:7 active:3 random:3'),
    'budget':('omni',40000,900,.35,.03,1,
              'ecc:3 ecc:4 active:4 ecc:6 active:6 serial:7 ecc:7 active:7 focus:4'),
    'burst':('omni',50000,900,.35,.03,1,'ecc active entropy sparse focus'),
    'shift':('omni',60000,1200,.35,.03,3.5,'active active-raw active-tuned ecc ecc-raw ecc-tuned oracle'),
    'severe':('omni',70000,900,.35,.03,4,'active active-raw active-tuned ecc ecc-tuned oracle'),
    'open':('open',80000,900,.35,.03,1,'serial random ecc active sparse focus entropy'),
}
def problem(seed,erase,flip,burst=False):
    r=np.random.default_rng([seed,202])
    h=r.permutation(8)
    goal=pack(np.isin(np.arange(8),r.choice(8,2+seed%3,False)))
    bad=r.random((7,8))<flip
    missing=r.random((7,8))<erase
    if burst:
        # Adjacent outage, same expected number (2.8) of missing readings per row.
        starts=r.integers(0,8,(7,1))
        missing=(np.arange(8)-starts)%8 < 2+(r.random((7,1))<.8)
    return goal,h,missing,bad

def observe(depth,h,missing,bad):
    y=(depth[h]>=ON)^bad
    return np.where(missing,-1,y).tolist()

def outcome(depth,trace,h,goal):
    # Require the exact set at every step of the last 50 ms and no wrong deep event.
    held=(trace[60:80,h]>=FIRE)
    wrong=bool((trace[:,h][:,~bits(goal)]>=FIRE).any())
    return int((held==bits(goal)).all() and not wrong),pack(depth[h]>=FIRE)

def run(panel,suite,seed,label,recorder=None):
    robot,_,_,erase,flip,scale,_=GRID[suite]
    assert panel.robot==robot
    goal,h,missing,bad=problem(seed,erase,flip,suite=='burst')
    start=time.process_time_ns()
    variant,_,budget=label.partition(':')
    method,_,control=variant.partition('-')
    T=int(budget or 5) if method!='oracle' else 0
    panel.reset(seed,scale)
    correct=pack(np.isin(np.arange(8),h[bits(goal)]))
    if recorder: panel.hook=recorder
    actions=[]; obs=[]; peak=0.; mis=0; cpu=0
    if T:
        t=time.process_time_ns()
        policy=Policy(method,goal,seed+12345,flip,erase)
        cpu+=time.process_time_ns()-t
        for i in range(T):
            t=time.process_time_ns()
            a=policy.probe()
            cpu+=time.process_time_ns()-t
            if recorder: recorder.action(i,a,goal,h)
            base=panel.shallow
            if control=='tuned': panel.shallow=.90*base
            depth,hi,_=panel.play(a,guard=not control)
            panel.shallow=base
            mis+=int(pack(depth>=ON)!=a)
            peak=max(peak,float(hi.max()))
            y=observe(depth,h,missing[i],bad[i])
            t=time.process_time_ns()
            policy.observe(y)
            cpu+=time.process_time_ns()-t
            actions.append(a)
            obs.append(''.join('?' if v<0 else str(v) for v in y))
        t=time.process_time_ns()
        choice,confidence=policy.decide()
        inferred=policy.map_estimate()
        cpu+=time.process_time_ns()-t
    else:
        choice,confidence,inferred=correct,1.,h.tolist()
    if recorder: recorder.action(T,choice,goal,h)
    depth,_,trace=panel.play(choice,True)
    ok,lit=outcome(depth,trace,h,goal)
    return dict(suite=suite,seed=seed,method=label,goal=goal,truth=''.join(map(str,h)),
                probes='.'.join(map(str,actions)),readings='.'.join(obs),guess=choice,
                correct=correct,final=lit,success=ok*int(peak<FIRE),early=int(peak>=FIRE),
                held=ok,missed=mis,decision=int(choice==correct),mapping=int(np.array_equal(inferred,h)),
                confidence=round(float(confidence),9),rounds=T,touches=sum(a.bit_count() for a in actions),
                peak_mm=round(peak*1000,5),cpu_ms=round(cpu/1e6,4),
                total_ms=round((time.process_time_ns()-start)/1e6,4))

def init(robot):
    global sim
    sim=Panel(robot)
def batch(item):
    suite,seed,methods=item
    return [run(sim,suite,seed,label) for label in methods]

def evaluate(suite,jobs=1,n=None,out='results',methods=None,first=None):
    robot,seed,num,*_,labels=GRID[suite]
    if n is not None: num=n
    if first is not None: seed=first
    methods=methods or labels.split()
    path=Path(out)/(suite+'.csv.gz')
    path.parent.mkdir(exist_ok=True,parents=True)
    tmp=path.with_suffix('.tmp')
    start=time.time()
    with mp.Pool(jobs,initializer=init,initargs=(robot,)) as pool,gzip.open(tmp,'wt',newline='') as f:
        rows=pool.imap(batch,((suite,s,methods) for s in range(seed,seed+num)),chunksize=3)
        for i,world in enumerate(rows):
            if not i:
                writer=csv.DictWriter(f,fieldnames=world[0])
                writer.writeheader()
            writer.writerows(world)
            if (i+1)%300==0 or i+1==num:
                print(suite,i+1,num,round(time.time()-start,1),'seconds',flush=True)
    tmp.replace(path)

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--suite',choices=[*GRID,'all'],default='open')
    ap.add_argument('--jobs',type=int,default=2)
    ap.add_argument('--n',type=int)
    ap.add_argument('--first',type=int)
    ap.add_argument('--out',default='rerun')
    ap.add_argument('--methods',nargs='+')
    args=ap.parse_args()
    for name in (GRID if args.suite=='all' else [args.suite]):
        evaluate(name,args.jobs,args.n,args.out,args.methods,args.first)
