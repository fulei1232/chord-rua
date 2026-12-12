"""Additional diagnostic. Replay another world's entire probe sequence under identical costs."""
import argparse,csv,gzip,time
from pathlib import Path
import numpy as np
import evaluate as ev
from followup import Followup,DESIGN
from inference import _PREIMAGE

def rows(root):
    with gzip.open(root/'followup.csv.gz','rt') as f:
        yield from csv.DictReader(f)

def timing(root,n):
    # Process one world at a time, in a fresh random method order in each world.
    rng=np.random.default_rng(572)
    jobs={}
    for row in rows(root):
        if int(row['seed'])<100000+n:
            jobs.setdefault(int(row['seed']),[]).append(row)
    with open(root/'timing.csv','w',newline='') as out:
        w=csv.writer(out);w.writerow(['seed','method','cpu_ms'])
        for seed,batch in sorted(jobs.items()):
            rng.shuffle(batch)
            for row in batch:
                obs=[[-1 if x=='?' else int(x) for x in o] for o in row['readings'].split('.')]
                actions=list(map(int,row['probes'].split('.')))
                t=time.process_time_ns()
                p=Followup(row['method'],int(row['goal']),seed+12345,.03,.35)
                for a,o in zip(actions,obs):
                    assert p.probe()==a
                    p.observe(o)
                assert p.decide()[0]==int(row['guess'])
                p.map_estimate()
                w.writerow([seed,row['method'],round((time.process_time_ns()-t)/1e6,6)])

class Control(Followup):
    def __init__(self,method,goal,seed,flip,erase):
        self.donor=(seed-12345)-10000
        self.condition=method
        super().__init__('spread' if method!='sparse' else 'sparse',goal,seed,flip,erase)
    def _choose(self):
        if self.condition=="other": return donors[self.donor][self._t]
        if self.condition=="replay":
            donor=100000+(self.donor-100000+1)%2400
            assert donor%3==(self.donor+10000)%3
            return donors[donor][self._t]
        if self.condition=='decoy':
            # Rotate the designated lamps by one only for scoring. Keep the actual goal for decoding.
            g=self._groups
            self._groups=_PREIMAGE[((self.goal<<1)&255)|(self.goal>>7)]
            result=super()._choose()
            self._groups=g
            return result
        return super()._choose()

def diagnostic(root,jobs):
    global donors
    donors={int(r['seed']):list(map(int,r['probes'].split('.'))) for r in rows(root) if r['method']=='spread'}
    assert len(donors)==2400
    ev.Policy=Control
    ev.GRID['control']=('omni',110000,2400,.35,.03,1,'spread replay other decoy sparse')
    ev.evaluate('control',jobs,out=root)

if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('action',choices=['timing','diagnostic'])
    a.add_argument('--jobs',type=int,default=12)
    a.add_argument('--root',type=Path,default=Path('rerun'))
    args=a.parse_args()
    if args.action=='timing': timing(args.root,300)
    else: diagnostic(args.root,args.jobs)
