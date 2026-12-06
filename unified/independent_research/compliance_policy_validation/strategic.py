import numpy as np,pandas as pd
from scipy.optimize import linprog
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
D=Path(__file__).parent; ETA=.922; N0=np.array([16,98.8095,88.80175,38.7,19.275]); T=24
I=np.eye(T);Z=np.zeros_like(I);A=np.vstack([np.hstack([I,Z,I,Z,Z]),np.hstack([-I,I,-I,Z,Z]),np.hstack([Z,Z,Z,-I,-I])]);AE=np.hstack([-ETA*I,I/ETA,Z,I-np.eye(T,k=-1),Z]);tol=.002

def cap(q,K,N,i):
 m=np.arange(len(N))!=i;r=q[:,m];w=N[m];o=np.argsort(r/w,axis=1);sr=np.take_along_axis(r,o,axis=1);sw=w[o];return np.maximum(0,((K-np.c_[np.zeros(T),np.cumsum(sr,axis=1)])/(N.sum()-np.c_[np.zeros(T),np.cumsum(sw,axis=1)])).max(1)*N[i])
def engine(W,p,N,a,kappa=.6):
 P=.29*N;E=1.5*P;B=.2*P/ETA;K=kappa*N.sum()-(.2*P).sum();c,d,r=a;q=np.maximum(0,W-c-r+d);o=np.argsort(q/N,axis=1);sr=np.take_along_axis(q,o,axis=1);sw=N[o];theta=np.maximum(0,((K-np.c_[np.zeros(T),np.cumsum(sr,axis=1)[:,:-1]])/(N.sum()-np.c_[np.zeros(T),np.cumsum(sw,axis=1)[:,:-1]])).max(1));x=np.minimum(q,theta[:,None]*N);s=.5*E;S=[];D0=[]
 for t in range(T):
  cc=np.minimum(c[t],np.maximum(0,(E-s)/ETA));rr=r[t]+c[t]-cc;dd=np.minimum(d[t],x[t]);rt=np.maximum(0,W[t]-cc-x[t]+dd);cc+=np.where(dd<1e-8,np.minimum.reduce([np.maximum(0,rt-rr),np.maximum(0,P-cc),np.maximum(0,(E-s)/ETA-cc)]),0);s=s+ETA*cc-dd/ETA;S.append(s.copy());D0.append(dd)
 S=np.array(S);D0=np.array(D0);assert S.min()>-1e-6 and (S-E).max()<1e-6 and (S[-1]-.5*E).min()>-1e-6 and (x.sum(1)-K).max()<1e-6;return q,(p[:,None]*x-10*D0).sum(0),np.maximum(B-S,0)
def solve(w,p,n,cp,legal,lam):
 P=.29*n;E=1.5*P;H=.2*P;B=H/ETA;cost=np.r_[p,10-p,p,np.zeros(T),np.full(T,lam)];b=np.r_[w,np.broadcast_to(cp,(T,))-w,np.full(T,-B)];lo=np.r_[np.zeros(3*T),np.full(T,B if legal else 0),np.zeros(T)];lo[4*T-1]=.5*E;hi=np.r_[np.full(T,P),np.full(T,P-H),np.full(T,np.inf),np.full(T,E),np.full(T,0 if legal else B)];be=np.r_[.5*E,np.zeros(T-1)];rr=linprog(cost,A_ub=A,b_ub=b,A_eq=AE,b_eq=be,bounds=np.c_[lo,hi],method='highs');assert rr.success,rr.message;ar=rr.x
 if not legal and lam==0:
  r2=linprog(np.r_[np.zeros(4*T),np.ones(T)],A_ub=np.vstack([A,cost]),b_ub=np.r_[b,rr.fun+1e-7],A_eq=AE,b_eq=be,bounds=np.c_[lo,hi],method='highs');assert r2.success;ar=r2.x
 return ar[:3*T].reshape(3,T),p@w-rr.fun

def eq(W,p,N,a,rates,kappa):
 K=kappa*N.sum()-(.2*.29*N).sum();a=a.copy();active=range(len(N))
 for sweep in range(41):
  q,u,d=engine(W,p,N,a,kappa);val=u-np.maximum(0,rates)*d.sum(0);gap=max([0]+[solve(W[:,i],p,N[i],cap(q,K,N,i),rates[i]<0,max(0,rates[i]))[1]-val[i] for i in active])
  if gap<=tol or sweep==40:return a,u,d,gap,sweep
  for i in active:
   q,u,d=engine(W,p,N,a,kappa);ar,v=solve(W[:,i],p,N[i],cap(q,K,N,i),rates[i]<0,max(0,rates[i]))
   if v-u[i]+max(0,rates[i])*d[:,i].sum()>tol:a[:,:,i]=ar

def run(job):
 date,arr,k,kappa,fixed=job;n=5*k;N=np.repeat(N0/k,k);W=np.repeat(arr[:,:5]/k,k,axis=1);p=arr[:,5];K=kappa*N.sum()-(.2*.29*N).sum()
 if k>1:
  rng=np.random.default_rng(6974+k)
  for j in range(5):
   sl=slice(j*k,(j+1)*k);v=np.sin(np.arange(T)[:,None]*2*np.pi/24+rng.uniform(0,2*np.pi,k))+.4*rng.normal(size=(T,k));v-=v.mean(1,keepdims=True);v/=np.maximum(1,np.abs(v).max(1,keepdims=True));base=W[:,sl].copy();room=np.maximum(0,np.minimum(base,N[sl]-base));W[:,sl]+=0.8*room*v
  assert np.max(np.abs(W.reshape(T,5,k).sum(2)-arr[:,:5]))<1e-8 and W.min()>=-1e-8
 a=np.stack([solve(W[:,i],p,N[i],K*N[i]/N.sum(),True,0)[0] for i in range(n)],axis=2);base,u0,d0,g0,s=eq(W,p,N,a,np.full(n,-1.),kappa);assert g0<=tol and d0.max()<1e-6
 if fixed:floor=.2/n;remaining=.8;weight=.2/n+.8*N/N.sum();uniform=1/n
 else:floor=.05;remaining=.15*n;weight=.05+.15*n*N/N.sum();uniform=.2
 prob=np.full(n,floor)
 for i in np.argsort(-N,kind='stable'):
  inc=min(1-floor,remaining);prob[i]+=inc;remaining-=inc
  if remaining<1e-9:break
 assert weight.max()<=1 and abs(weight.sum()-uniform*n)<1e-8
 policies={'uniform':np.full(n,uniform),'size_weighted':weight,'concentrated':prob}
 if not fixed:policies={'none':np.zeros(n),**policies}
 out=[]
 for F in ([400] if fixed else [100,400]):
  for name,pr in policies.items():
   if F==400 and name=='none':continue
   rates=F*pr;a,u,d,g,s=eq(W,p,N,base,rates,kappa);out.append(dict(date=date,n=n,kappa=kappa,F=F,policy=name,expected_audits=pr.sum(),gain=(u-u0-rates*d.sum(0)).sum(),gross=(u-u0).sum(),deficit=ETA*d.sum(),peak=ETA*d.sum(1).max(),active=(d>1e-5).any(0).sum(),gap=g,sweeps=s))
 return out

if __name__=='__main__':
 import sys
 fixed='--fixed' in sys.argv;stem='fixed13' if fixed else 'all13';jobs=[]
 for line in (D/'inputs.txt').read_text().splitlines():
  date,raw=line.split(' ',1);arr=np.array([[int(v,36) for v in r.split()] for r in raw.split(';')],float)/np.array([40]*5+[100])
  for k in [1,2,5,10]:
   for kappa in ([.6] if fixed else [.4,.6,1.2]):jobs.append((date,arr,k,kappa,fixed))
 rows=[]
 with ProcessPoolExecutor(max_workers=4) as ex:
  for i,r in enumerate(ex.map(run,jobs)):
   rows+=r;print(i+1,len(jobs),flush=True)
 d=pd.DataFrame(rows);assert len(d)==(156 if fixed else 1092) and d.gap.max()<=tol;d.to_csv(D/(stem+'_results.csv'),index=False)
 d.groupby(['n','kappa','F','policy'])[['gain','gross','deficit','peak','active','gap']].mean().reset_index().to_csv(D/(stem+'_summary.csv'),index=False)
 print('scenarios',len(d),'maxgap',d.gap.max(),'uncertified',(d.gap>tol).sum())
