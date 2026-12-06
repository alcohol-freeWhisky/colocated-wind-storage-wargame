import numpy as np,pandas as pd
from scipy.optimize import linprog
from scipy.sparse import lil_matrix
from itertools import combinations
from pathlib import Path
D=Path(__file__).parent
N=np.array([16,98.8095,88.80175,38.7,19.275]); P=.29*N; E=1.5*P; K=.6*N.sum(); eta=.922; wear=10.

def lp(W,p,P,E,cap,H,floor,individual=None):
    T,n=W.shape; v=4*n*T; idx=lambda k,i,t:(k*n+i)*T+t
    cost=np.zeros(v); lb=np.zeros(v); ub=np.full(v,np.inf); rows=[]; rhs=[]; Aeq=lil_matrix((n*T,v)); beq=np.zeros(n*T)
    for i in range(n):
        for t in range(T):
            c,d,r,s=(idx(k,i,t) for k in range(4)); cost[[c,d,r]]=[p[t],wear-p[t],p[t]];ub[c]=P[i];ub[d]=P[i]-H[i];lb[s]=max(floor[i],.5*E[i] if t==T-1 else 0);ub[s]=E[i]
            rows.append({c:1,r:1});rhs.append(W[t,i]); e=i*T+t; Aeq[e,[c,d,s]]=[-eta,1/eta,1]
            if t:Aeq[e,idx(3,i,t-1)]=-1
            else:beq[e]=.5*E[i]
            if individual is not None:
                rows.append({c:-1,r:-1,d:1});rhs.append(np.broadcast_to(individual,(T,n))[t,i]-W[t,i])
    if cap is not None:
        for t in range(T):
            rows.append({idx(k,i,t):coef for i in range(n) for k,coef in [(0,-1),(1,1),(2,-1)]});rhs.append(np.broadcast_to(cap,(T,))[t]-W[t].sum())
    A=lil_matrix((len(rows),v));
    for j,row in enumerate(rows):
        for k,x in row.items():A[j,k]=x
    res=linprog(cost,A_ub=A.tocsr(),b_ub=rhs,A_eq=Aeq.tocsr(),b_eq=beq,bounds=list(zip(lb,ub)),method='highs');assert res.success,res.message
    c,d,r,s=res.x.reshape(4,n,T).transpose(0,2,1); x=W-c-r+d
    assert np.min(x)>=-1e-7 and np.max(np.minimum(c,d))<1e-6 and np.max(c+r-W)<1e-6
    assert np.min(s-floor)>=-1e-6 and np.min(s[-1]-.5*E)>=-1e-6
    if cap is not None:assert np.max(x.sum(1)-cap)<1e-6
    if individual is not None:assert np.max(x-individual)<1e-6
    j=(p[:,None]*x-wear*d).sum(0); dual=res.lower.marginals.reshape(4,n,T)[3].T
    return dict(c=c,d=d,r=r,s=s,x=x,J=j.sum(),u=j,dual=dual,line_dual=(-res.ineqlin.marginals[-T:] if cap is not None else np.zeros(T)))

def main():
 data=pd.read_csv(D/'anchor_hourly.csv');out=[];hour=[];ind=[]
 for date,frame in data.groupby('date'):
    W=frame.iloc[:,2:7].to_numpy();p=frame.RT.to_numpy()
    for rho in [0,.1,.2,.3]:
        H=rho*P;B=H/eta;ke=K-H.sum();quota=ke*N/N.sum();
        masks=[()] if not rho else [(),tuple(range(5))]+([(i,) for i in range(5)]+list(combinations(range(5),2)) if rho==.2 else [])
        for mech,cap,ent in [('SO',ke,None),('C0',None,quota),('NC',None,None)]:
          for S in masks:
            floor=B.copy();floor[list(S)]=0
            a=lp(W,p,P,E,cap,H,floor,ent)
            rec={'date':date,'rho':rho,'mech':mech,'relax':','.join(map(str,S)) or 'none','J':a['J'],'export':a['x'].sum(),'curt':a['r'].sum(),'discharge':a['d'].sum(),'deficit_endpoint':np.maximum(B-a['s'],0).sum(),'binding':(a['x'].sum(1)>=ke-1e-6).sum() if mech!='NC' else 0,'wind_over':(W.sum(1)>ke+1e-6).sum(),'discharge_curtail':((a['d'].sum(1)>1e-6)&(a['r'].sum(1)>1e-6)).sum()}
            out.append(rec)
            if rho==.2:
             for i in range(5):ind.append(dict(date=date,mech=mech,relax=rec['relax'],i=i,J=a['u'][i],deficit=np.maximum(B[i]-a['s'][:,i],0).sum(),violation_hours=(a['s'][:,i]<B[i]-1e-6).sum()))
             if mech=='SO' and S in [(),tuple(range(5))]:
              for t in range(24):hour.append(dict(date=date,t=t,relax=rec['relax'],p=p[t],W=W[t].sum(),x=a['x'][t].sum(),d=a['d'][t].sum(),r=a['r'][t].sum(),deficit=np.maximum(B-a['s'][t],0).sum(),binding=a['x'][t].sum()>=ke-1e-6,line_dual=a['line_dual'][t]))
        if rho==.2:
          c=lp(W,p,P,E,None,H,B,quota)
          sol=[lp(W[:,i:i+1],p,P[i:i+1],E[i:i+1],None,H[i:i+1],B[i:i+1],quota[i:i+1]) for i in range(5)]
          assert abs(sum(x['J'] for x in sol)-c['J'])<1e-5
 pd.DataFrame(out).to_csv(D/'planner_daily.csv',index=False);pd.DataFrame(ind).to_csv(D/'individual_daily.csv',index=False);pd.DataFrame(hour).to_csv(D/'planner_hourly.csv',index=False)
 print('solved',len(out),'LPs, dates',data.date.nunique());print(pd.DataFrame(out).query("relax=='none'").groupby(['rho','mech']).J.mean())
if __name__=='__main__':main()
