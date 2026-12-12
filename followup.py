"""New-seed follow-up after the two live Astra sessions. Kept separate from the initial grid."""
import argparse
from functools import lru_cache
import numpy as np
import inference as f
import evaluate as ev
from live.raw.choose import choose

LABELS='sparse focus spread spreadmap spreadentropy astra active'
DESIGN=('omni',100000,2400,.35,.03,1,LABELS)
@lru_cache(None)
def actions(k):
    a=np.array([i for i in range(256) if i.bit_count()==k],np.uint8)
    return a,f._RESPONSE[a].T.copy()
class Followup(f.Policy):
    def __init__(self,method,goal,seed,flip,erase):
        self.variant=method
        self.letters=''.join(c for j,c in enumerate('ABCDEFGH') if goal>>j&1)
        self.masks=[]; self.y=[]
        super().__init__(method if method in f.METHODS else 'focus',goal,seed,flip,erase)
    def _choose(self):
        if self.variant=='astra':
            return choose(self.letters,self.masks,self.y)[0]
        if not self.variant.startswith('spread'):
            return super()._choose()
        if self._t<2: return (7,25)[self._t]
        a,r=actions(3 if self._t<4 else 2)
        if self.variant=='spreadentropy':
            p=f._predict(self._posterior(),a)
            q=self.flip+(1-2*self.flip)*p
            return a[(q*np.log(q)+(1-q)*np.log(1-q)).sum(axis=1).argmin()]
        g=None if self.variant=='spreadmap' else self._groups
        return f._adaptive(self._errors,g,self.r,f._overlap(self.flip,self.erase),int(a[0]),a,r)
    def observe(self,obs):
        if self.variant=='astra':
            self.masks.append(self._pending)
            self.y.append(''.join('?' if v<0 else str(v) for v in obs))
        super().observe(obs)
    def decide(self):
        if self.variant=='astra':
            return choose(self.letters,self.masks,self.y)
        return super().decide()

def configure():
    ev.GRID['followup']=DESIGN
    ev.Policy=Followup

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--jobs',type=int,default=2)
    p.add_argument('--n',type=int);p.add_argument('--out',default='rerun')
    args=p.parse_args()
    configure()
    ev.evaluate('followup',args.jobs,args.n,args.out)
