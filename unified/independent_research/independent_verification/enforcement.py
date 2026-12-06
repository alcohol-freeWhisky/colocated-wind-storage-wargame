"""Fixed-rights reserve enforcement and price-only forecast controls, all 60 days.
Penalty is hypothetical $ per endpoint MWh-hour, not ERCOT's failed quantity rule.
"""
from audit import *
from scipy.optimize import linprog
from scipy.sparse import lil_matrix

def penalty_lp(W,p,P,E,H,cap,kappa):
 T,n=W.shape; v=5*n*T;idx=lambda k,i,t:(k*n+i)*T+t;B=H/eta
 cost=np.zeros(v);lb=np.zeros(v);ub=np.full(v,np.inf);A=lil_matrix((3*n*T,v));b=np.zeros(3*n*T);eq=lil_matrix((n*T,v));beq=np.zeros(n*T)
 for i in range(n):
  for t in range(T):
   c,d,r,s,z=[idx(k,i,t) for k in range(5)];cost[[c,d,r,z]]=[p[t],wear-p[t],p[t],kappa];ub[c]=P[i];ub[d]=P[i]-H[i];ub[s]=E[i];ub[z]=B[i];row=i*T+t
   A[row,[c,r]]=[1,1];b[row]=W[t,i];A[n*T+row,[c,d,r]]=[-1,1,-1];b[n*T+row]=cap[i]-W[t,i];A[2*n*T+row,[s,z]]=[-1,-1];b[2*n*T+row]=-B[i]
   eq[row,[c,d,s]]=[-eta,1/eta,1];
   if t:eq[row,idx(3,i,t-1)]=-1
   else:beq[row]=.5*E[i]
   if t==T-1:lb[s]=.5*E[i]
 res=linprog(cost,A_ub=A.tocsr(),b_ub=b,A_eq=eq.tocsr(),b_eq=beq,bounds=list(zip(lb,ub)),method='highs');assert res.success
 c,d,r,s,z=res.x.reshape(5,n,T).transpose(0,2,1);x=W-c-r+d;v=np.maximum(B-s,0);J=(p[:,None]*x-wear*d).sum();assert np.max(np.minimum(c,d))<1e-6
 return J,v.sum(),int((v>1e-6).sum()),J-kappa*v.sum()

if __name__=='__main__':
 data=pd.read_csv(D/'anchor_hourly.csv');rec=[];H=.2*P;B=H/eta;ke=K-H.sum();cap=ke*N/N.sum()
 for date,f in data.groupby('date'):
  W=f.iloc[:,2:7].to_numpy();p=f.RT.to_numpy();legal=lp(W,p,P,E,None,H,B,cap);rel=lp(W,p,P,E,None,H,np.zeros(5),cap);dual=legal['dual'].max()
  for k in [0,25,100,400,1600,max(dual+1,1)]:
   j,v,h,u=penalty_lp(W,p,P,E,H,cap,k);assert u>=legal['J']-1e-5
   if k>dual+1e-7:assert v<1e-5,(date,k,dual,v)
   if k==0:assert abs(j-rel['J'])<1e-5
   rec.append(dict(date=date,kappa=k,dual_max=dual,J=j,deficit=v,viol_hours=h,net=u,legal=legal['J'],label='dual_plus1' if k==max(dual+1,1) else str(k)))
 pd.DataFrame(rec).to_csv(D/'enforcement_daily.csv',index=False)
 print(pd.DataFrame(rec).groupby('label').agg(deficit=('deficit','mean'),days_viol=('deficit',lambda x:(x>1e-6).sum()),J=('J','mean'),net=('net','mean'),dual_max=('dual_max','max')).to_string(),flush=True)
