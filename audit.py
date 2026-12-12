"""Check the released records. Optionally replay every logged press from initial state."""
import argparse
import csv
import gzip
from pathlib import Path
from multiprocessing import Pool
from collections import Counter
import numpy as np
from evaluate import GRID,problem,observe
from panel import Panel,FIRE,ON,pack,bits
from followup import DESIGN

SUITES=dict(GRID,followup=DESIGN,
            control=('omni',110000,2400,.35,.03,1,'spread replay other decoy sparse'))

def stream(root,suite):
    with gzip.open(root/(suite+'.csv.gz'),'rt') as inp:
        yield from csv.DictReader(inp)

def validate(root):
    with open(root/'summary.csv') as f:
        stats={(d['suite'],d['method']):d for d in csv.DictReader(f)}
    total=worlds=0
    donors={}
    for suite,(_,first,n,e,f,scale,labels) in SUITES.items():
        expected=labels.split()
        counts=Counter();success=Counter();seen=set()
        prev=None
        worlds+=n
        for row in stream(root,suite):
            seed=int(row['seed']);name=row['method']
            assert first<=seed<first+n and row['suite']==suite and name in expected
            assert (seed,name) not in seen
            seen.add((seed,name))
            if seed!=prev:
                prev=seed
                goal,h,missing,bad=problem(seed,e,f,suite=='burst')
                truth=sum(1<<int(h[i]) for i in range(8) if goal>>i&1)
            assert str(goal)==row['goal'] and ''.join(map(str,h))==row['truth']
            assert truth==int(row['correct']) and int(row['decision'])==int(int(row['guess'])==truth)
            actions=list(map(int,filter(None,row['probes'].split('.'))))
            y=list(filter(None,row['readings'].split('.')))
            assert len(y)==len(actions)==int(row['rounds'])
            assert all(0<u<256 and u.bit_count()<=4 for u in actions)
            assert int(row['touches'])==sum(u.bit_count() for u in actions)
            assert all(len(s)==8 and set(s)<=set('01?') for s in y)
            if suite=='followup' and name=='spread':donors[seed]=actions
            if suite=='control' and name=='replay':
                source=100000+(seed-110000+1)%2400
                assert seed%3==source%3 and actions==donors[source]
            if suite=='control' and name=='other':assert actions==donors[seed-10000]
            if not int(row['missed']):
                for t,u in enumerate(actions):
                    predicted=''.join('?' if missing[t,j] else str(((u>>int(h[j]))&1)^int(bad[t,j])) for j in range(8))
                    assert y[t]==predicted
            assert 0<=float(row['confidence'])<=1
            assert (float(row['peak_mm'])>=12)==bool(int(row['early']))
            if int(row['held']):assert int(row['final'])==goal
            assert int(row['success'])==int(row['held'])*(1-int(row['early']))
            counts[name]+=1;success[name]+=int(row['success'])
            total+=1
        for name in expected:
            s=stats[suite,name]
            assert n==counts[name]==int(s['n']) and success[name]==int(s['wins'])
    print('Verified',total,'scored simulations and',worlds,'world seeds',flush=True)

models={}
def replay(row):
    suite=row['suite']
    robot,_,_,e,f,scale,_=SUITES[suite]
    if robot not in models:models[robot]=Panel(robot)
    panel=models[robot];seed=int(row['seed'])
    goal,h,missing,bad=problem(seed,e,f,suite=='burst')
    panel.reset(seed,scale)
    peak=0.;miss=0;readings=[]
    original=panel.shallow
    if row['method'].endswith('-tuned'):panel.shallow=.90*original
    for t,act in enumerate(filter(None,row['probes'].split('.'))):
        depth,hi,_=panel.play(int(act),guard=not row['method'].endswith(('-raw','-tuned')))
        miss+=int(pack(depth>=ON)!=int(act));peak=max(peak,float(hi.max()))
        y=observe(depth,h,missing[t],bad[t])
        readings.append(''.join('?' if v<0 else str(v) for v in y))
    panel.shallow=original
    d,_,trace=panel.play(int(row['guess']),deep=True)
    hits=trace[:,h]>=FIRE
    target=bits(goal)
    held=int(np.all(hits[-20:]==target) and not hits[:,~target].any())
    expected=dict(held=held,success=held*int(peak<FIRE),final=pack(d[h]>=FIRE),missed=miss,
                  readings='.'.join(readings),peak_mm=round(peak*1000,5))
    for k,v in expected.items():
        if str(v)!=row[k]:raise ValueError((suite,seed,row['method'],k,v,row[k]))
    return 1
if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('--root',type=Path,default=Path('results'))
    a.add_argument('--physics',choices=['open','all'])
    a.add_argument('--jobs',type=int,default=2)
    args=a.parse_args()
    if not __debug__:raise RuntimeError('Assertions required')
    validate(args.root)
    if args.physics:
        with Pool(args.jobs) as pool:
            for name in SUITES:
                if args.physics=='all' or name=='open':
                    n=sum(pool.imap_unordered(replay,stream(args.root,name),chunksize=12))
                    print(name,n,'physical replays matched',flush=True)
