"""Pilot PR equilibria with certified nonlinear best-response bounds, exact rollout.
Each case has a maximum sweep cap; noncertified cases never enter violation comparisons.
Parallel workers by date; outputs written by parent after each completed date.
"""
from proportional import best,evaluate
from game import engine,getplan,request
from audit import *
import multiprocessing as mp, time,sys,os
EPS=1.0

def solve_br(w,p,H,ke,plan,i,mode,pr,fast=False):
 q=request(w,plan);S=q.sum(1)-q[:,i]
 return best(w[:,i],p,S,ke,P[i],E[i],H[i],mode,pr,base=plan[:,:,i],seconds=.75 if fast else 2,segments=(3,6,12) if fast else (3,6,12,24,48),tol=.35 if not fast else 1.5)

def equil(w,p,H,ke,start,pr,active=tuple(range(5)),relax=(),maxsweeps=20):
 a=start.copy(); B=H/eta;calls=0
 for s in range(maxsweeps+1):
  gains=[];ubs=[];o=engine(w,p,P,E,H,ke,N,a,rule='PR',priority=pr)
  # Check all current payoffs against certified bounds on exact BR. A coarse bound can be refined at the final profile.
  for i in active:
   ar,eo,lo,up,_=solve_br(w,p,H,ke,a,i,'relaxed' if i in relax else 'planned',pr,fast=True);calls+=1
   gains.append(max(0,lo-o['u'][i]));ubs.append(max(0,up-o['u'][i]))
  if max(ubs,default=0)<=EPS:return a,o,max(gains),max(ubs),s,calls,True
  if max(gains,default=0)<=.2 or s==maxsweeps:
   gains=[];ubs=[]
   for i in active:
    ar,eo,lo,up,_=solve_br(w,p,H,ke,a,i,'relaxed' if i in relax else 'planned',pr);calls+=1
    gains.append(max(0,lo-o['u'][i]));ubs.append(max(0,up-o['u'][i]))
   if max(ubs,default=0)<=EPS:return a,o,max(gains),max(ubs),s,calls,True
   if max(gains,default=0)<=.2 or s==maxsweeps:break
  for i in active:
   o=engine(w,p,P,E,H,ke,N,a,rule='PR',priority=pr);ar,eo,lo,up,_=solve_br(w,p,H,ke,a,i,'relaxed' if i in relax else 'planned',pr,fast=True);calls+=1
   if lo-o['u'][i]>.15:
    a[:,:,i]=ar;oo=engine(w,p,P,E,H,ke,N,a,rule='PR',priority=pr);assert abs(oo['u'][i]-lo)<1e-4,(oo['u'][i],lo)
 o=engine(w,p,P,E,H,ke,N,a,rule='PR',priority=pr)
 return a,o,max(gains),max(ubs),s,calls,False

def met(o,B,ke):return dict(J=o['J'],curt=o['r'].sum(),discharge=o['d'].sum(),reject=(o['q']-o['x']).sum(),waste=((o['r'].sum(1)>1e-6)&(o['d'].sum(1)>1e-6)).sum(),deficit=np.maximum(B-o['s'],0).sum())

def run_day(args):
 date,w,p,full=args;starttime=time.time();eqs=[];dev=[];pairs=[];hours=[]
 for rho in ([0,.2] if full else [.2]):
  H=rho*P;B=H/eta;ke=K-H.sum();sopl=getplan(lp(w,p,P,E,ke,H,B));c0=getplan(lp(w,p,P,E,None,H,B,ke*N/N.sum()));wind=np.zeros_like(sopl)
  for pr in [1,2]:
   sols=[]
   for start,a in [('SO',sopl),('C0',c0),('wind',wind)] if full else [('C0',c0)]:
    b,o,lo,up,s,calls,ok=equil(w,p,H,ke,a,pr,maxsweeps=20)
    eqs.append(dict(date=date,rho=rho,priority=pr,start=start,lower_gap=lo,upper_gap=up,sweeps=s,calls=calls,certified=ok,**met(o,B,ke)))
    if ok:sols.append((start,b,o,up))
   if rho==0 or not sols:continue
   # Highest aggregate value among certified starts; note sensitivity to this selection.
   start,b,o,up=max(sols,key=lambda s:s[2]['J']);one={}
   for i in range(5):
    vals={};ars={}
    for mode in ['planned','actual','relaxed']:
     ar,eo,l,u,n=solve_br(w,p,H,ke,b,i,mode,pr);vals[mode]=(l,u);ars[mode]=(ar,eo)
    # Tighten nesting using lower/upper bounds inherited from subset relations.
    pl,pu=vals['planned'];al,au=vals['actual'];rl,ru=vals['relaxed'];al=max(al,pl);rl=max(rl,al);au=min(au,ru);pu=min(pu,au)
    ar,eo=ars['relaxed'];bb=b.copy();bb[:,:,i]=ar;oo=engine(w,p,P,E,H,ke,N,bb,rule='PR',priority=pr);assert abs(oo['u'][i]-vals['relaxed'][0])<1e-4
    one[i]=(bb,oo,oo['u'][i]-o['u'][i]);f=B.copy();f[i]=0;planner=lp(w,p,P,E,ke,H,f)['J'];assert oo['J']<=planner+1e-5
    dev.append(dict(date=date,priority=pr,start=start,i=i+1,baseline=o['u'][i],gain=oo['u'][i]-o['u'][i],planned_lo=pl,planned_up=pu,actual_lo=al,actual_up=au,relax_lo=rl,relax_up=ru,flex_lo=max(0,al-pu),flex_up=max(0,au-pl),viol_lo=max(0,rl-au),viol_up=max(0,ru-al),deficit_i=np.maximum(B[i]-oo['s'][:,i],0).sum(),viol_hours=(oo['s'][:,i]<B[i]-1e-6).sum(),rival_gain=oo['J']-o['J']-(oo['u'][i]-o['u'][i]),Jmatched=planner,Jbase=o['J'],**met(oo,B,ke)))
    for h in range(len(p)):hours.append(dict(date=date,priority=pr,i=i+1,hour=h,price=p[h],deficit=max(B[i]-oo['s'][h,i],0),extra_d=oo['d'][h,i]-o['d'][h,i],delta_x=oo['x'][h,i]-o['x'][h,i],delta_rival_x=(oo['x'][h]-o['x'][h]).sum()-(oo['x'][h,i]-o['x'][h,i]),binding=oo['x'][h].sum()>=ke-1e-6,rawcong=w[h].sum()>ke))
   # Run all pairs only in full pilot, with legal start; pair alternate starts later if equilibrium passes.
   if full:
    for i,j in combinations(range(5),2):
     cc,oo,l,u,s,calls,ok=equil(w,p,H,ke,b,pr,active=(i,j),relax=(i,j),maxsweeps=15);f=B.copy();f[[i,j]]=0;planner=lp(w,p,P,E,ke,H,f)['J'];assert oo['J']<=planner+1e-5
     pairs.append(dict(date=date,priority=pr,start=start,i=i+1,j=j+1,lower_gap=l,upper_gap=u,sweeps=s,certified=ok,gain_i=oo['u'][i]-o['u'][i],gain_j=oo['u'][j]-o['u'][j],interaction=(oo['u'][i]-o['u'][i])+(oo['u'][j]-o['u'][j])-one[i][2]-one[j][2],Jmatched=planner,Jbase=o['J'],**met(oo,B,ke)))
 return date,eqs,dev,pairs,hours,time.time()-starttime

if __name__=='__main__':
 df=pd.read_csv(D/'anchor_hourly.csv');mode=sys.argv[1] if len(sys.argv)>1 else 'pilot';all_data=[(date,f.iloc[:,2:7].to_numpy(),f.RT.to_numpy()) for date,f in df.groupby('date')]
 # 10 predefined dates evenly spaced incl extreme April 7 and congested March 29; not random representative sample.
 pilot=['2025-03-01','2025-03-07','2025-03-14','2025-03-21','2025-03-29','2025-04-07','2025-04-14','2025-04-20','2025-04-26','2025-04-30']
 args=[(d,w,p,mode=='pilot') for d,w,p in all_data if (d in pilot if mode=='pilot' else True)];rows=[[],[],[],[]]
 with mp.get_context('fork').Pool(3) as pool:
  for d,e,v,pa,h,t in pool.imap_unordered(run_day,args):
   for a,b in zip(rows,[e,v,pa,h]):a.extend(b)
   for n,a in zip(['equilibria','unilateral','pairs','hourly'],rows):pd.DataFrame(a).to_csv(D/f'pr_{mode}_{n}.csv',index=False)
   print(d,'seconds',round(t,1),'certified',sum(x['certified'] for x in e),'/',len(e),'pairs',sum(x['certified'] for x in pa),'/',len(pa),flush=True)
