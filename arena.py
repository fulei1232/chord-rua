"""Replayable, honour-system black-box interface used for two coding-agent sessions."""
from pathlib import Path
import argparse,json
from panel import Panel, FIRE
from evaluate import problem,observe,outcome
N=24
# A-H from left to right. Secret fields were excluded from agent output during play.
TASKS=[
('A and H only','AH'),
('the two middle lamps plus B','BDE'),
('every other light, starting at the leftmost','ACEG'),
('the neighbors of E, excluding E','DF'),
('the last three lamps','FGH'),
('the outermost pair on each end','ABGH'),
('the second lamp from either end','BG'),
('switch on C, E, and the far right lamp','CEH'),
('the central four lights','CDEF'),
('light only the first and the sixth','AF'),
('the three immediately after A','BCD'),
('B, D, F and the rightmost one','BDFH'),
('the ends of the C to F interval, exclusive of the interior','CF'),
('A plus the two around D, leaving D off','ACE'),
('the first half of the row, except B, plus G','ACDG'),
('D and its right neighbor','DE'),
('the rightmost two and the one immediately before C','BGH'),
('light A, H, and the central pair','ADEH'),
('exactly the letters shared by FACE and FEED','EF'),
('the lamps whose 1-based indices are 2, 3 and 5','BCE'),
('turn on all except A, C, F and H','BDEG'),
('the fifth and the seventh positions','EG'),
('the two ends together with D','ADH'),
('A through F except C and E','ABDF')]

def worlds():
    return [(90000+i,sum(1<<(ord(c)-65) for c in s)) for i,(_,s) in enumerate(TASKS)]

def step(prior,actions,robot):
    if len(actions)!=N or not all(isinstance(v,int) and 0<v<256 and v.bit_count()<=4 for v in actions):
        raise ValueError('need 24 masks, one to four bits each')
    if len(prior)>5: raise ValueError('session complete')
    if len(prior)<5 and any(sum(v.bit_count() for v in a)>14 for a in zip(*prior,actions)):
        raise ValueError('exceeds 14 shallow touches')
    sim=Panel(robot)
    observations=[]; scores=[]
    for i,(seed,goal) in enumerate(worlds()):
        _,h,miss,bad=problem(seed,.35,.03)
        sim.reset(seed);early=False
        for t,aa in enumerate(prior+[actions]):
            d,p,z=sim.play(aa[i],t==5)
            if t<5: early|=bool(p.max()>=FIRE)
        if t<5:
            y=observe(d,h,miss[t],bad[t])
            observations.append(''.join('?' if v==-1 else str(v) for v in y))
        else:
            ok,lit=outcome(d,z,h,goal)
            scores.append(dict(goal=goal,lit=lit,success=int(ok and not early),early=early))
    return observations or scores

if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('log',type=Path);a.add_argument('actions',nargs='?',default='start')
    a.add_argument('--robot',choices=['open','omni'],default='open')
    args=a.parse_args()
    log=json.loads(args.log.read_text()) if args.log.exists() else []
    if args.actions=='start':
        print(json.dumps([q for q,s in TASKS]));print('steps done',len(log))
    elif args.actions=='replay':
        for i,row in enumerate(log):
            if step([r['actions'] for r in log[:i]],row['actions'],args.robot)!=row['return']:
                raise ValueError(f'replay mismatch, step {i}')
        print('verified',len(log),'steps')
    else:
        aa=json.loads(args.actions)
        answer=step([r['actions'] for r in log],aa,args.robot)
        log.append({'actions':aa,'return':answer})
        args.log.write_text(json.dumps(log,indent=1))
        print(json.dumps(answer) if len(log)<6 else 'committed')
