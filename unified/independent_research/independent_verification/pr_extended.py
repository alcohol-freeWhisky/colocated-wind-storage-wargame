"""Stress-day and regular-day proportional allocation pilot. Each reported upper bound uses global MILP dual bound."""
from audit import *
from game import engine,getplan
from pr_bound import solve_br,evaluate
from concurrent.futures import ProcessPoolExecutor
import os

def task(arg):
 date,pr=arg;data=pd.read_csv(D/'anchor_hourly.csv');f=data[data.date==date];W=f.iloc[:,2:7].to_numpy();p=f.RT.to_numpy();H=.2*P;B=H/eta;ke=K-H.sum();so=lp(W,p,P,E,ke,H,B);base=getplan(so)
 def solve(a,i,m):
  o=engine(W,p,P,E,H,ke,N,a,rule='PR',priority=pr);S=o['q'].sum(1)-o['q'][:,i]
  return solve_br(W[:,i],p,P[i],E[i],H[i],ke,S,B[i],m,pr,a[:,:,i],sec=1.5,rounds=3,target=.5)
 def eq(a,active,relaxed=(),sweeps=5):
  a=a.copy();last=[]
  for sw in range(sweeps):
   for i in active:
    o=engine(W,p,P,E,H,ke,N,a,rule='PR',priority=pr);aa,l,u,n,st=solve(a,i,'none' if i in relaxed else 'planned');
    if l-o['u'][i]>1e-6:a[:,:,i]=aa
   o=engine(W,p,P,E,H,ke,N,a,rule='PR',priority=pr);last=[]
   for i in active:
    aa,l,u,n,st=solve(a,i,'none' if i in relaxed else 'planned');last.append((l-o['u'][i],u-o['u'][i]))
   if max(x[1] for x in last)<=1.:break
  return a,o,np.max(last,axis=0),sw+1
 a,o,g,s=eq(base,range(5));out=dict(date=date,priority=pr,J=o['J'],J_SO=so['J'],max_gain_lower=g[0],max_gain_upper=g[1],sweeps=s,certified=g[1]<=1,curt=o['r'].sum(),discharge=o['d'].sum(),reject=(o['q']-o['x']).sum(),waste_hours=((o['r'].sum(1)>1e-6)&(o['d'].sum(1)>1e-6)).sum());dev=[];plans={};pairs=[]
 for i in range(5):
  S=o['q'].sum(1)-o['q'][:,i];vals=[];prev=a[:,:,i];aa=None
  for m in ['planned','actual','none']:
   aa,l,u,n,st=solve_br(W[:,i],p,P[i],E[i],H[i],ke,S,B[i],m,pr,prev,sec=1.5,rounds=3,target=.5);vals.append((l,u));prev=aa
  bb=a.copy();bb[:,:,i]=aa;oo=engine(W,p,P,E,H,ke,N,bb,rule='PR',priority=pr);plans[i]=bb
  dev.append(dict(date=date,priority=pr,i=i,eq_certified=g[1]<=1,flex_L=max(0,vals[1][0]-vals[0][1]),flex_U=max(0,vals[1][1]-vals[0][0]),viol_L=max(0,vals[2][0]-vals[1][1]),viol_U=max(0,vals[2][1]-vals[1][0]),gain=oo['u'][i]-o['u'][i],deficit=np.maximum(B[i]-oo['s'][:,i],0).sum(),rival=oo['J']-o['J']-(oo['u'][i]-o['u'][i]),J=oo['J'],Jbase=o['J'],max_relaxed_gap=vals[2][1]-vals[2][0]))
 # Pairs on two stress days; use fixed legal baseline, only selected pair adjusts.
 if date in ['2025-03-10','2025-04-11'] and g[1]<=1:
  for i,j in combinations(range(5),2):
   b,oo,gp,ss=eq(a,[i,j],(i,j),4);pairs.append(dict(date=date,priority=pr,pair=f'{i},{j}',gap_lower=gp[0],gap_upper=gp[1],certified=gp[1]<=1,interaction=oo['u'][i]-o['u'][i]+oo['u'][j]-o['u'][j]-dev[i]['gain']-dev[j]['gain'],J=oo['J'],Jbase=o['J'],deficit=np.maximum(B-oo['s'],0).sum()))
 return out,dev,pairs

def main():
 # Eight additional dates (two regular early dates, spaced and stress dates), supplement two-day pilot.
 dates=['2025-03-01','2025-03-10','2025-03-16','2025-03-30','2025-04-02','2025-04-09','2025-04-11','2025-04-25'];args=[(d,p) for d in dates for p in (1,2)];eqs=[];dev=[];pairs=[]
 with ProcessPoolExecutor(max_workers=3) as ex:
  from concurrent.futures import as_completed
  jobs=[ex.submit(task,a) for a in args]
  for job in as_completed(jobs):
   try:o,d,b=job.result()
   except Exception as e:print('ERROR',repr(e),flush=True);continue
   eqs.append(o);dev+=d;pairs+=b;pd.DataFrame(eqs).to_csv(D/'pr_extended_eq.csv',index=False);pd.DataFrame(dev).to_csv(D/'pr_extended_dev.csv',index=False);pd.DataFrame(pairs).to_csv(D/'pr_extended_pairs.csv',index=False);print(o,flush=True)
if __name__=='__main__':main()
