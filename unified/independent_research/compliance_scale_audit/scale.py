import numpy as np,pandas as pd
from scipy.optimize import linprog
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
D=Path(__file__).parent; ETA=.922; N0=np.array([16,98.8095,88.80175,38.7,19.275]); T=24
I=np.eye(T);Z=np.zeros_like(I);A=np.vstack([np.hstack([I,Z,I,Z,Z]),np.hstack([-I,I,-I,Z,Z]),np.hstack([Z,Z,Z,-I,-I])]);AE=np.hstack([-ETA*I,I/ETA,Z,I-np.eye(T,k=-1),Z]);tol=.002

def cap(q,K,N,i):
 m=np.arange(len(N))!=i;r=q[:,m];w=N[m];o=np.argsort(r/w,axis=1);sr=np.take_along_axis(r,o,axis=1);sw=w[o];return np.maximum(0,((K-np.c_[np.zeros(T),np.cumsum(sr,axis=1)])/(N.sum()-np.c_[np.zeros(T),np.cumsum(sw,axis=1)])).max(1)*N[i])
def engine(W,p,N,a):
 P=.29*N;E=1.5*P;B=.2*P/ETA;K=.6*N.sum()-(.2*P).sum();c,d,r=a;q=np.maximum(0,W-c-r+d);o=np.argsort(q/N,axis=1);sr=np.take_along_axis(q,o,axis=1);sw=N[o];theta=np.maximum(0,((K-np.c_[np.zeros(T),np.cumsum(sr,axis=1)[:,:-1]])/(N.sum()-np.c_[np.zeros(T),np.cumsum(sw,axis=1)[:,:-1]])).max(1));x=np.minimum(q,theta[:,None]*N);s=.5*E;S=[];D0=[]
 for t in range(T):
  cc=np.minimum(c[t],np.maximum(0,(E-s)/ETA));rr=r[t]+c[t]-cc;dd=np.minimum(d[t],x[t]);rt=np.maximum(0,W[t]-cc-x[t]+dd);cc+=np.where(dd<1e-8,np.minimum.reduce([np.maximum(0,rt-rr),np.maximum(0,P-cc),np.maximum(0,(E-s)/ETA-cc)]),0);s=s+ETA*cc-dd/ETA;S.append(s.copy());D0.append(dd)
 S=np.array(S);D0=np.array(D0);assert S.min()>-1e-6 and (S-E).max()<1e-6 and (S[-1]-.5*E).min()>-1e-6 and (x.sum(1)-K).max()<1e-6;return q,(p[:,None]*x-10*D0).sum(0),np.maximum(B-S,0)
def solve(w,p,n,cp,legal,lam):
 P=.29*n;E=1.5*P;H=.2*P;B=H/ETA;cost=np.r_[p,10-p,p,np.zeros(T),np.full(T,lam)];b=np.r_[w,np.broadcast_to(cp,(T,))-w,np.full(T,-B)];lo=np.r_[np.zeros(3*T),np.full(T,B if legal else 0),np.zeros(T)];lo[4*T-1]=.5*E;hi=np.r_[np.full(T,P),np.full(T,P-H),np.full(T,np.inf),np.full(T,E),np.full(T,0 if legal else B)];be=np.r_[.5*E,np.zeros(T-1)];rr=linprog(cost,A_ub=A,b_ub=b,A_eq=AE,b_eq=be,bounds=np.c_[lo,hi],method='highs');assert rr.success,rr.message;ar=rr.x
 if not legal and lam==0:
  r2=linprog(np.r_[np.zeros(4*T),np.ones(T)],A_ub=np.vstack([A,cost]),b_ub=np.r_[b,rr.fun+1e-7],A_eq=AE,b_eq=be,bounds=np.c_[lo,hi],method='highs');assert r2.success;ar=r2.x
 return ar[:3*T].reshape(3,T),p@w-rr.fun

def eq(W,p,N,a,active,lam):
 K=.6*N.sum()-(.2*.29*N).sum();a=a.copy()
 for sweep in range(41):
  q,u,d=engine(W,p,N,a);val=u-max(0,lam)*d.sum(0);gap=max([0]+[solve(W[:,i],p,N[i],cap(q,K,N,i),lam<0,max(0,lam))[1]-val[i] for i in active]);
  if gap<=tol or sweep==40:return a,u,d,gap,sweep
  for i in active:
   q,u,d=engine(W,p,N,a);ar,v=solve(W[:,i],p,N[i],cap(q,K,N,i),lam<0,max(0,lam));
   if v-u[i]+max(0,lam)*d[:,i].sum()>tol:a[:,:,i]=ar

def run(job):
 date,arr,k=job;n=5*k;N=np.repeat(N0/k,k);W=np.repeat(arr[:,:5]/k,k,axis=1);p=arr[:,5];K=.6*N.sum()-(.2*.29*N).sum();a=np.stack([solve(W[:,i],p,N[i],K*N[i]/N.sum(),True,0)[0] for i in range(n)],axis=2);base,u0,d0,g0,s=eq(W,p,N,a,range(n),-1);assert g0<=tol and d0.max()<1e-6;rows=[]
 for f in [.2,.4,.6,.8,1.]:
  for seed in ([6974,6975,6976,6977] if f<1 else [6974]):
   order=np.random.default_rng(seed).permutation(n);idx=order[:round(f*n)];a,u,d,g,s=eq(W,p,N,base,idx,0);rows.append(dict(date=date,n=n,kind='participation',setting=f,seed=seed,selected=len(idx),gain=(u-u0)[idx].sum(),system=(u-u0).sum(),shortfall=ETA*d.sum(),active=(d>1e-5).any(0).sum(),gap=g,sweeps=s))
 for lam in [25,100]:
  a,u,d,g,s=eq(W,p,N,base,range(n),lam);rows.append(dict(date=date,n=n,kind='charge',setting=lam,selected=n,gain=(u-u0).sum()-lam*d.sum(),system=(u-u0).sum(),shortfall=ETA*d.sum(),active=(d>1e-5).any(0).sum(),gap=g,sweeps=s))
 print(date,n,'done',flush=True);return rows
if __name__=='__main__':
 jobs=[]
 for line in (D/'inputs.txt').read_text().splitlines():
  date,raw=line.split(' ',1);arr=np.array([[int(v,36) for v in r.split()] for r in raw.split(';')],float)/np.array([40]*5+[100]);assert arr.shape==(24,6)
  for k in [1,2,5,10]:jobs.append((date,arr,k))
 rows=[]
 with ProcessPoolExecutor(max_workers=4) as ex:
  for r in ex.map(run,jobs):rows+=r;pd.DataFrame(rows).to_csv(D/'scale_results.csv',index=False)
 d=pd.DataFrame(rows);assert len(d)==988 and d.gap.max()<=tol
 d.groupby(['kind','setting','n'])[['gain','system','shortfall','active','gap']].mean().reset_index().to_csv(D/'scale_summary.csv',index=False,float_format='%.8f')
