from pathlib import Path
import os,sys,itertools,numpy as np,pandas as pd
from scipy.optimize import linprog
D=Path(os.environ.get('RESEARCH_INPUT',str(Path(__file__).resolve().parent.parent/'violation_drivers')))
sys.path.insert(0,str(D));import drivers as drv
from game_multistart import OwnerLP,caps,engine,getplan
O=Path(__file__).resolve().parent
class WindowLP(OwnerLP):
 def solve(self,cap,floor):
  T=self.T; f=np.broadcast_to(floor,(T,)).copy(); f[-1]=max(f[-1],.5*self.E)
  lo=np.r_[np.zeros(3*T),f];up=np.r_[np.full(T,self.P),np.full(T,self.P-self.H),np.full(T,np.inf),np.full(T,self.E)]
  r=linprog(self.cost,A_ub=self.A,b_ub=np.r_[self.W,np.broadcast_to(cap,(T,))-self.W],A_eq=self.Aeq,b_eq=self.b_eq,bounds=np.c_[lo,up],method='highs');assert r.success,r.message
  return r.x.reshape(4,T)[:3],float(self.p@self.W-r.fun)
def main():
 start,end=map(int,sys.argv[1:3]);rows=[];win=[];N=drv.N0;P=.29*N;E=1.5*P;H=.2*P;B=H/drv.ETA;K=.6*N.sum();ke=K-H.sum();quota=ke*N/N.sum();n=len(N)
 data=pd.read_csv(D/'wind_verification/anchor_hourly.csv')
 for day, f in list(data.groupby('date'))[start:end]:
  W=f[[f'W{i+1}' for i in range(n)]].to_numpy();p=f.RT.to_numpy();so=drv.solve(W,p,P,E,H,cap=ke)
  a,o,g,_=drv.eq_c1(W,p,N,P,E,H,K,B,getplan(so));assert g<=.020001
  owner=[WindowLP(W[:,i],p,P[i],E[i],H[i]) for i in range(n)];basecap=caps(o['q'],ke,N)
  peak=int(np.argmax(p));order=sorted(range(24),key=lambda t:(abs(t-peak),t))
  for i in range(n):
   for mech,cap in [('C0',quota[i]),('C1',basecap[:,i]),('NC',1e6)]:
    _,legal=owner[i].solve(cap,B[i])
    for L in [1,2,4,8,12,24]:
     for mode,inds in [('midnight',range(L)),('peak_centered',order[:L])]:
      floor=np.full(24,B[i]);floor[list(inds)]=0
      ar,v=owner[i].solve(cap,floor);s=.5*E[i]+np.cumsum(drv.ETA*ar[0]-ar[1]/drv.ETA);assert np.all(s>=floor-1e-6)
      win.append(dict(date=day,i=i+1,mech=mech,L=L,mode=mode,gain=v-legal,planned_deficit_hours=int(np.sum(s<B[i]-1e-6))))
  for m in range(1,n+1):
   for S in itertools.combinations(range(n),m):
    fl=B.copy();fl[list(S)]=0
    aa,oo,gg,ss=drv.eq_c1(W,p,N,P,E,H,K,fl,a,active=S,tol=.02)
    diff=oo['u']-o['u'];cc=caps(oo['q'],ke,N);local=[];entry=[]
    for i in range(n):
     _,l=owner[i].solve(cc[:,i],B[i]);_,v=owner[i].solve(cc[:,i],0)
     (local if i in S else entry).append(v-l)
    soS=drv.solve(W,p,P,E,H,cap=ke,relax=S);assert oo['J']<=soS['J']+1e-4
    rows.append(dict(date=day,S=','.join(str(i+1) for i in S),m=m,gap=gg,certified=gg<=.020001,gain_members=diff[list(S)].sum(),gain_all=diff.sum(),gain_nonmembers=diff.sum()-diff[list(S)].sum(),min_member_gain=diff[list(S)].min(),local_gain_sum=sum(local),local_gain_min=min(local),mean_excluded_gain=np.mean(entry) if entry else np.nan,positive_local_count=sum(x>1 for x in local),planner_gain=soS['J']-so['J'],actual_deficit=float(np.maximum(B-oo['s'],0).sum()),**{f'g{i+1}':diff[i] for i in range(n)}))
 pd.DataFrame(rows).to_csv(O/f'count_{start}_{end}.csv',index=False);pd.DataFrame(win).to_csv(O/f'window_{start}_{end}.csv',index=False)
if __name__=='__main__':main()
