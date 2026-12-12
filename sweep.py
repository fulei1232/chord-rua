import inference as f, numpy as np
from evaluate import problem,pack,bits
from multiprocessing import Pool
A={k:np.array([i for i in range(256) if i.bit_count()==k],np.uint8) for k in [1,2,3,4]}
R={k:f._RESPONSE[a].T.copy() for k,a in A.items()}
class Alt(f.Policy):
 def _choose(self):
  t,scheme=self._t,self.scheme
  if t<2:return int(scheme[0][t])
  k=int(scheme[1][t-2]);a,r=A[k],R[k]
  if scheme[2]=='e':
   p=f._predict(self._posterior(),a)
   q=self.flip+(1-2*self.flip)*p
   return a[(q*np.log(q)+(1-q)*np.log(1-q)).sum(axis=1).argmin()]
  return f._adaptive(self._errors,self._groups if scheme[2]=='g' else None,self.r,f._overlap(self.flip,self.erase),int(a[0]),a,r)
def pilot(s):
 w=[]
 for seed in range(900):
  goal,h,m,b=problem(seed,.35,.03)
  p=Alt('focus',goal,flip=.03,erase=.35)
  p.scheme=s
  for i in range(5):
   key=p.probe();p.observe(np.where(m[i],-1, bits(key)[h]^b[i]).tolist())
  w.append((pack(bits(p.decide()[0])[h])==goal,np.array_equal(h,p.map_estimate())))
 print(s,np.mean(w,axis=0),flush=True)
if __name__=='__main__':
 with Pool(14) as pool:pool.map(pilot,[(first,k,v) for first,ks in [([170,204],['411','321','222','123']),([7,25],['332','233']),([170,7],['322','223'])] for k in ks for v in 'ge'])
