"""Summarize matched episodes without imputing or dropping failed trajectories."""
import csv,gzip,math,argparse
import numpy as np
from pathlib import Path
from collections import defaultdict
from evaluate import GRID
Z=1.959963984540054

def wilson(k,n):
    p=k/n
    half=Z*math.sqrt(p*(1-p)/n+Z**2/(4*n**2))
    return [(p+Z**2/(2*n)+s*half)/(1+Z**2/n) for s in (-1,1)]

def save(path,rows):
    with open(path,'w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys())
        w.writeheader()
        for row in rows:
            w.writerow({k:round(v,7) if isinstance(v,float) else v for k,v in row.items()})

def paired(a,b,seed):
    # Paired, goal-size-stratified percentile bootstrap. Multinomial sampling
    # of the {-1,0,1} histogram equals resampling each matched difference.
    diff=a-b
    rng=np.random.default_rng(183)
    samples=np.zeros(20000)
    for size in range(3):
        x=diff[seed%3==size]
        if len(x):
            h=np.bincount(x+1,minlength=3)
            draws=rng.multinomial(len(x),h/len(x),len(samples))
            samples+=draws[:,2]-draws[:,0]
    lo,hi=np.quantile(samples/len(diff),[.025,.975])
    return dict(wins=int((diff==1).sum()),losses=int((diff==-1).sum()),delta=diff.mean(),lo=lo,hi=hi)

def report(root):
    summary,contrasts,by_size=[],[],[]
    for path in sorted(root.glob('*.csv.gz')):
        suite=path.name.split('.')[0]
        groups=defaultdict(dict)
        with gzip.open(path,'rt') as stream:
            for row in csv.DictReader(stream):
                d=groups[row['method']]; seed=int(row['seed'])
                assert seed not in d and row['suite']==suite
                d[seed]=row
        if not groups: raise ValueError(path)
        if suite in GRID:
            _,first,n,*_,methods=GRID[suite]
            assert set(groups)==set(methods.split())
            assert all(set(d)==set(range(first,first+n)) for d in groups.values())
        data={}
        ref=None
        for method,d in groups.items():
            rows=[d[i] for i in sorted(d)]
            worlds=[(r['seed'],r['goal'],r['truth']) for r in rows]
            if ref is None: ref=worlds
            assert worlds==ref
            x={k:np.array([float(r[k]) for r in rows]) for k in
               'seed success decision mapping early held missed rounds touches peak_mm confidence cpu_ms total_ms'.split()}
            data[method]=x
            n=len(rows); wins=int(x['success'].sum());lo,hi=wilson(wins,n)
            stats={k:x[k].mean() for k in x if k!='seed'}
            summary.append(dict(suite=suite,method=method,n=n,wins=wins,lo=lo,hi=hi,**stats,
                                brier=np.mean((x['confidence']-x['decision'])**2),
                                right_with_wrong_map=int((x['success']*(1-x['mapping'])).sum())))
            for k in (2,3,4):
                mask=np.array([int(r['goal']).bit_count()==k for r in rows])
                if mask.any():
                    by_size.append(dict(suite=suite,method=method,k=k,n=int(mask.sum()),success=x['success'][mask].mean()))
        for a in data:
            for b in data:
                if a==b: continue
                for metric in ('success','mapping','early'):
                    contrasts.append(dict(suite=suite,a=a,b=b,metric=metric,n=len(ref),
                         **paired(data[a][metric].astype(int),data[b][metric].astype(int),data[a]['seed'])))
    save(root/'summary.csv',summary)
    save(root/'paired.csv',contrasts)
    save(root/'size.csv',by_size)
    print(sum(r['n'] for r in summary),'episodes in',len(summary),'groups')
if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('folder',nargs='?',type=Path,default=Path('results'))
    report(a.parse_args().folder)
