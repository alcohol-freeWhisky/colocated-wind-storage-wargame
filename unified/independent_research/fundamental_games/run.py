import sys,numpy as np,pandas as pd
from pathlib import Path
from scipy.optimize import linprog,milp,Bounds,LinearConstraint
from scipy.sparse import csr_matrix,vstack
D=Path(__file__).resolve().parent
def inputs():
 for name,path,N,P,E,oldN in [('Vortex','vortex_hourly.csv',350.2,121.8,190.,336.9),('Anchor','wind_verification/anchor_hourly.csv',262.9,71.5,108.6,261.58625)]:
  f=pd.read_csv(D.parent/'violation_drivers'/path)
  for date,g in f.groupby('date'):
   assert len(g)==24
   w=np.minimum(N,g.filter(regex=r'^W[0-9]+$').sum(axis=1).to_numpy()*N/oldN)
   yield name,date,N,P,E,w,g.RT.to_numpy(),g.DA.to_numpy()
T=24;I=np.eye(T);Z=0*I;prev=np.diag(np.ones(T-1),-1)
def solve(w,p,a,P,E,K,fee=0,cap=.2,grid=False,policy='joint',fixed=None,eta=np.sqrt(.9),tau=.5,min_def=False,share=None,energy_mode="floor",line_mode="net"):
 w,p,a=map(np.asarray,(w,p,a));R=P*cap;imp=P if grid else 0;n=6*T
 def mat(*co):return np.hstack([v*I for v in co])
 c,d,g,s,r,v=[mat(*[int(j==i) for j in range(6)]) for i in range(6)];b=d-c;x=g+b;A=[];B=[]
 def add(m,y):A.append(m);B.append(np.broadcast_to(y,(T,)))
 add(x,K);add(-x,imp)
 if not grid:add(c-g,0)
 add(v-r,0);add(b+v,P);add((x if line_mode=="net" else b)+v,K)
 if energy_mode=="floor":add(tau/eta*v-s,0)
 else:
  flow=d/eta-eta*c
  add(tau*((b+v)/eta-flow)-s,0);add(tau*(eta*(b+v)-flow)-s,0)
 s0=np.hstack([Z,Z,Z,prev,Z,Z]);init=np.r_[E*.5,np.zeros(T-1)];add(tau/eta*(b+v)-s0,init)
 if policy=='compliant':add(r-v,0)
 if share is not None:
  assert grid and policy=='compliant'
  add(g,(1-share)*K);add(b+v,share*K)
 eq=csr_matrix(np.hstack([-eta*I,I/eta,Z,I-prev,Z,Z]));rhs=init
 lo=np.zeros(n);hi=np.r_[np.full(T,P),np.full(T,P),w,np.full(T,E),np.full(T,R),np.full(T,R)];lo[4*T-1]=E*.5
 if fixed is not None:lo[4*T:5*T]=hi[4*T:5*T]=np.clip(fixed,0,R)
 if policy=='wind_first':
  wind=np.where(p>0,np.minimum(w,K),0);lo[2*T:3*T]=hi[2*T:3*T]=wind
 cost=np.r_[p,10-p,-p,np.zeros(T),fee-a,np.full(T,-fee)];A=csr_matrix(np.vstack(A));B=np.concatenate(B)
 def optimize(cost,A,B):
  z=linprog(cost,A_ub=A,b_ub=B,A_eq=eq,b_eq=rhs,bounds=list(zip(lo,hi)),method='highs')
  if z.status==2:return None
  assert z.success,z.message
  if np.minimum(z.x[:T],z.x[T:2*T]).max()<1e-7:return z.x
  aa=csr_matrix(np.hstack([A.toarray(),np.zeros((A.shape[0],T))]));ee=csr_matrix(np.hstack([eq.toarray(),Z]));mm=vstack([aa,csr_matrix(np.hstack([c,-P*I])),csr_matrix(np.hstack([d,P*I])),ee]);l=np.r_[np.full(len(B)+2*T,-np.inf),rhs];h=np.r_[B,np.zeros(T),np.full(T,P),rhs]
  z=milp(np.r_[cost,np.zeros(T)],integrality=np.r_[np.zeros(n),np.ones(T)],bounds=Bounds(np.r_[lo,np.zeros(T)],np.r_[hi,np.ones(T)]),constraints=LinearConstraint(mm,l,h),options={'mip_rel_gap':1e-9});assert z.success,z.message;return z.x[:n]
 q=np.r_[np.zeros(4*T),np.ones(T),-np.ones(T)];primary,secondary=(q,cost) if min_def else (cost,q)
 z=optimize(primary,A,B)
 if z is None:return None
 if policy != "compliant":
  z=optimize(secondary,vstack([A,csr_matrix(primary[None,:])]),np.r_[B,primary@z+1e-5]);assert z is not None
 C,F,G,S,R,V=z.reshape(6,T);X=G+F-C;B0=F-C
 end_bound=eta*S/tau if energy_mode=="floor" else np.minimum(eta*(S/tau+F/eta-eta*C)-B0,(S/tau+F/eta-eta*C)/eta-B0)
 actual=np.maximum(0,np.minimum.reduce([R,P-B0,K-(X if line_mode=="net" else B0),end_bound,eta*np.r_[E*.5,S[:-1]]/tau-B0]));short=R-actual
 assert np.max(np.minimum(C,F))<1e-5 and np.max(abs(S-np.r_[E*.5,S[:-1]]-eta*C+F/eta))<1e-5
 assert min(X.min()+imp,K-X.max(),S.min(),E-S.max(),S[-1]-E*.5)>-1e-5
 assert (V<=actual+1e-5).all()
 ep=p@X-10*F.sum();pay=a@R;charge=fee*short.sum();assert abs(ep+pay-charge+cost@z)<1e-3
 poi_reliable=np.minimum(actual,np.maximum(0,K-X)).sum()
 return dict(poi_reliable=poi_reliable,net=ep+pay-charge,energy=ep,payment=pay,charge=charge,award=R.sum(),reliable=actual.sum(),deficit=short.sum(),windprofit=p@G,batteryprofit=p@B0-10*F.sum()+pay-charge,curtail=(w-G).sum(),schedule=z.reshape(6,T))
def scalar(r):return {k:v for k,v in r.items() if np.isscalar(v)}
def day(item):
 site,date,N,P,E,w,p,da=item;K=.6*N;rows=[];pr=[];fc=[]
 for grid in [False,True]:
  base=solve(w,p,np.zeros(T),P,E,K,cap=0,grid=grid)
  for rate in [1,5,10,20]:
   a=np.full(T,rate)
   for fee in [0,rate/2,rate,rate+1]:
    r=solve(w,p,a,P,E,K,fee=fee,grid=grid);assert r
    rows.append(dict(site=site,date=date,grid=grid,rate=rate,fee=fee,**scalar(r),gain=r['net']-base['net']))
   c=solve(w,p,a,P,E,K,policy='compliant',grid=grid);assert c
   rows.append(dict(site=site,date=date,grid=grid,rate=rate,fee=-1,**scalar(c),gain=c['net']-base['net']))
   fixed=solve(w,p,a,P,E,K,policy='compliant',fixed=np.full(T,.2*P),grid=grid)
   record=dict(site=site,date=date,grid=grid,rate=rate,flex_award=c['award'],flex_gain=c['net']-base['net'],fixed_gain=fixed['net']-base['net'] if fixed else np.nan,fixed_accept=bool(fixed and fixed['net']>base['net']+1e-5))
   if grid:
    f=solve(w,p,a,P,E,K,fee=rate+1,grid=True,policy='wind_first');assert f
    record.update(windfirst_gain=f['net']-base['net'],windfirst_award=f['award'],windfirst_windprofit=f['windprofit'],windfirst_batteryprofit=f['batteryprofit'],joint_windprofit=c['windprofit'],joint_batteryprofit=c['batteryprofit'],coordination_surplus=c['net']-f['net'])
   pr.append(record)
   if rate==5:
    cda=solve(w,da,a,P,E,K,policy='compliant',grid=grid);nda=solve(w,da,np.zeros(T),P,E,K,cap=0,grid=grid)
    def val(z):
     C,F,G,S,R,V=z['schedule'];return p@(G+F-C)-10*F.sum()+a@R
    fc.append(dict(site=site,date=date,grid=grid,realized_gain=val(cda)-val(nda),perfect_gain=c['net']-base['net'],award_DA=cda['award'],award_RT=c['award'],regret=c['net']-val(cda)))
 return rows,pr,fc
if __name__=='__main__':
 from concurrent.futures import ProcessPoolExecutor
 out=[[],[],[]]
 with ProcessPoolExecutor(max_workers=4) as pool:
  for i,rr in enumerate(pool.map(day,inputs())):
   for j,v in enumerate(rr):out[j].extend(v)
   if (i+1)%10==0:print(i+1,flush=True)
 for name,r in zip(['offers','participation','forecast'],out):pd.DataFrame(r).to_csv(D/(name+'.csv'),index=False)
