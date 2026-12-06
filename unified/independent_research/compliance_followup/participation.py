"""Endogenous reserve-energy deficiencies under stylized enforcement. No market tariff claim."""
from pathlib import Path
import os,sys,numpy as np,pandas as pd
from scipy.optimize import linprog
from scipy.sparse import csr_matrix,hstack,vstack
D=Path(__file__).resolve().parent; R=Path(os.environ.get('RESEARCH_INPUT',str(D.parent/'violation_drivers')))
sys.path.insert(0,str(R));import drivers as drv
from game_multistart import OwnerLP,caps,engine,getplan
ETA=drv.ETA;TOL=1e-6
class Penalized(OwnerLP):
 def __init__(self,W,p,P,E,H):
  super().__init__(W,p,P,E,H);T=self.T; self.B=H/ETA
  I=csr_matrix(np.eye(T));Z=csr_matrix((T,3*T));self.AP=vstack([hstack([self.A,csr_matrix((2*T,T))]),hstack([Z,-I,-I])]).tocsr();self.EP=hstack([self.Aeq,csr_matrix((T,T))]).tocsr();self.lo=np.zeros(5*T);self.lo[4*T-1]=.5*E;self.hi=np.r_[np.full(T,P),np.full(T,P-H),np.full(T,np.inf),np.full(T,E),np.full(T,self.B)]
 def dual_bound(self,cap):
  T=self.T;lo=np.r_[np.zeros(3*T),np.full(T,self.B)];lo[-1]=max(self.B,.5*self.E);hi=self.hi[:4*T];b=np.r_[self.W,np.broadcast_to(cap,(T,))-self.W];r=linprog(self.cost,A_ub=self.A,b_ub=b,A_eq=self.Aeq,b_eq=self.b_eq,bounds=np.c_[lo,hi],method='highs');assert r.success
  return float(max(0,np.max(r.lower.marginals[3*T:4*T-1])))
 def penal(self,cap,lam):
  T=self.T;cost=np.r_[self.cost,np.full(T,lam)];b=np.r_[self.W,np.broadcast_to(cap,(T,))-self.W,np.full(T,-self.B)];rr=linprog(cost,A_ub=self.AP,b_ub=b,A_eq=self.EP,b_eq=self.b_eq,bounds=np.c_[self.lo,self.hi],method='highs');assert rr.success,rr.message
  # Choose minimum actual deficit among near-optimal plans, including zero-penalty ties.
  if lam==0:
   z=np.r_[np.zeros(4*T),np.ones(T)];r=linprog(z,A_ub=vstack([self.AP,csr_matrix(cost[None,:])]),b_ub=np.r_[b,rr.fun+1e-7],A_eq=self.EP,b_eq=self.b_eq,bounds=np.c_[self.lo,self.hi],method='highs');assert r.success; a=r.x
  else:a=rr.x
  v=self.p@self.W-cost@a;s=a[3*T:4*T];assert abs(v-(self.p@self.W-rr.fun))<2e-6
  return a[:3*T].reshape(3,T),float(v),np.maximum(self.B-s,0)
def run(start=0,end=60):
 rows=[];thresholds=[];N=drv.N0;P=.29*N;E=1.5*P;H=.2*P;B=H/ETA;K=.6*N.sum();ke=K-H.sum();quota=ke*N/N.sum();n=len(N)
 data=pd.read_csv(R/'wind_verification/anchor_hourly.csv')
 for date,f in list(data.groupby('date'))[start:end]:
  W=f[[f'W{i+1}' for i in range(n)]].to_numpy();p=f.RT.to_numpy();so=drv.solve(W,p,P,E,H,cap=ke);a0,o0,gg,_=drv.eq_c1(W,p,N,P,E,H,K,B,getplan(so));assert gg<=.020001
  owners=[Penalized(W[:,i],p,P[i],E[i],H[i]) for i in range(n)];basecap=caps(o0['q'],ke,N)
  for i,own in enumerate(owners):
   for rule,cap in [('C0',quota[i]),('C1',basecap[:,i])]:
    bound=own.dual_bound(cap);_,v=own.solve(cap,B[i]);_,vp,de=own.penal(cap,bound+1e-4);assert abs(v-vp)<1e-4
    thresholds.append(dict(date=date,i=i+1,rule=rule,sufficient_rate=bound))
  fixed_a=np.stack([own.solve(quota[i],B[i])[0] for i,own in enumerate(owners)],axis=2);fixed_o=engine(W,p,P,E,H,ke,N,fixed_a,rule='C0')
  for rule,base,bo in [('C0',fixed_a,fixed_o),('C1',a0,o0)]:
   for lam in [0,5,10,25,50,100,400,1600]:
    a=base.copy();
    for sweep in range(51):
     o=engine(W,p,P,E,H,ke,N,a,rule=rule);defi=np.maximum(B-o['s'],0);u=o['u']-lam*defi.sum(0);cc=np.broadcast_to(quota,W.shape) if rule=='C0' else caps(o['q'],ke,N);br=[own.penal(cc[:,i],lam) for i,own in enumerate(owners)];gap=max(0,max(v-u[i] for i,(_,v,_) in enumerate(br)))
     if gap<.02:break
     for i,own in enumerate(owners):
      o=engine(W,p,P,E,H,ke,N,a,rule=rule);cc=np.broadcast_to(quota,W.shape) if rule=='C0' else caps(o['q'],ke,N);u0=o['u'][i]-lam*np.maximum(B[i]-o['s'][:,i],0).sum();ar,v,_=own.penal(cc[:,i],lam)
      if v-u0>.02:a[:,:,i]=ar
    # Actual SOC may improve via automatic absorption; certify against exact cap-based attainable LP.
    o=engine(W,p,P,E,H,ke,N,a,rule=rule);defi=np.maximum(B-o['s'],0);u=o['u']-lam*defi.sum(0);cc=np.broadcast_to(quota,W.shape) if rule=='C0' else caps(o['q'],ke,N);best=[own.penal(cc[:,i],lam)[1] for i,own in enumerate(owners)];gap=max(0,max(np.array(best)-u));netopp=[best[i]-own.solve(cc[:,i],B[i])[1] for i,own in enumerate(owners)];grossopp=[own.solve(cc[:,i],0)[1]-own.solve(cc[:,i],B[i])[1] for i,own in enumerate(owners)];active=(defi>1e-5).any(0);unavail=ETA*defi
    rows.append(dict(date=date,rule=rule,rate=lam,certified=gap<=.020001,gap=gap,sweeps=sweep,n_actual=int(active.sum()),max_simultaneous=int((defi>1e-5).sum(1).max()),shortfall_mwh=float(unavail.sum()),max_shortfall_mw=float(unavail.sum(1).max()),energy_gain=float(o['J']-bo['J']),net_gain=float(u.sum()-bo['J']),charges=float(lam*defi.sum()),mean_net_opportunity_active=float(np.mean(np.array(netopp)[active])) if active.any() else np.nan,mean_gross_opportunity_active=float(np.mean(np.array(grossopp)[active])) if active.any() else np.nan,**{f'deficit{i+1}':float(defi[:,i].sum()) for i in range(n)},**{f'gross_opportunity{i+1}':float(grossopp[i]) for i in range(n)},**{f'net_opportunity{i+1}':float(netopp[i]) for i in range(n)},**{f'net_gain{i+1}':float(u[i]-bo['u'][i]) for i in range(n)}))
  print(date,flush=True)
 pd.DataFrame(rows).to_csv(D/f'participation_{start}_{end}.csv',index=False);pd.DataFrame(thresholds).to_csv(D/f'thresholds_{start}_{end}.csv',index=False)
if __name__=='__main__':run(*map(int,sys.argv[1:]))
