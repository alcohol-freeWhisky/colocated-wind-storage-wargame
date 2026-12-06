"""Exact LP driver audit with paired historical inputs. No claim of observed misconduct."""
import numpy as np,pandas as pd
from pathlib import Path
from scipy.optimize import linprog
from scipy.sparse import lil_matrix,vstack,csr_matrix
from itertools import combinations
import sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D/'wind_verification'))
from audit import lp as prior_lp
from game_multistart import caps,engine,OwnerLP,getplan
ETA=.922; WEAR=10.; TOL=1e-6
N0=np.array([16,98.8095,88.80175,38.7,19.275]); N1=np.array([173.5,163.4])
# c,d,r,s,v=wind charging, discharge, curtailment, end SOC, reserve deficit.
def solve(W,p,P,E,H,cap=None,quota=None,relax=(),relax_power=(),penalty=0.,duration=1.,initial=.5,terminal=.5,lex=True):
 W=np.asarray(W,float);p=np.asarray(p,float);T,n=W.shape;P=np.asarray(P);E=np.asarray(E);H=np.asarray(H);B=H*duration/ETA
 m=5*n*T; ix=lambda k,t,i:(k*n+i)*T+t
 cost=np.zeros(m);lb=np.zeros(m);ub=np.full(m,np.inf);eq=lil_matrix((T*n,m));rhs_eq=np.zeros(T*n); rows=[];rhs=[]
 def add(row,b):rows.append(row);rhs.append(b)
 for i in range(n):
  for t in range(T):
   c,d,r,s,v=[ix(k,t,i) for k in range(5)];cost[[c,d,r,v]]=[p[t],WEAR-p[t],p[t],penalty];ub[c]=P[i];ub[d]=P[i] if i in relax_power else P[i]-H[i];ub[s]=E[i];lb[s]=0 if i in relax else B[i];ub[v]=B[i]
   if t==T-1:lb[s]=max(lb[s],terminal*E[i])
   add({c:1,r:1},W[t,i]);add({s:-1,v:-1},-B[i]);e=i*T+t;eq[e,[c,d,s]]=[-ETA,1/ETA,1]
   if t:eq[e,ix(3,t-1,i)]=-1
   else:rhs_eq[e]=initial*E[i]
   if quota is not None:add({c:-1,d:1,r:-1},np.broadcast_to(quota,(T,n))[t,i]-W[t,i])
 if cap is not None:
  for t in range(T):add({ix(k,t,i):v for i in range(n) for k,v in [(0,-1),(1,1),(2,-1)]},np.broadcast_to(cap,(T,))[t]-W[t].sum())
 A=lil_matrix((len(rows),m));
 for j,row in enumerate(rows):
  for k,x in row.items():A[j,k]=x
 A=A.tocsr();eq=eq.tocsr();bounds=np.c_[lb,ub];res=linprog(cost,A_ub=A,b_ub=rhs,A_eq=eq,b_eq=rhs_eq,bounds=bounds,method='highs');assert res.success,res.message
 primary=res.fun
 # Choose the minimum actual deficit among primary optima (numerical objective tolerance $1e-7).
 if lex and relax:
  vc=np.zeros(m);vc[4*n*T:]=1
  rr=linprog(vc,A_ub=vstack([A,csr_matrix(cost[None,:])]),b_ub=np.r_[rhs,primary+1e-7],A_eq=eq,b_eq=rhs_eq,bounds=bounds,method='highs');assert rr.success,rr.message;res=rr
 c,d,r,s,v=res.x.reshape(5,n,T).transpose(0,2,1);x=W-c-r+d
 assert np.min(x)>=-1e-6 and np.max(np.minimum(c,d))<1e-5
 assert (s>=-TOL).all() and (s<=E+TOL).all() and (s[-1]>=terminal*E-TOL).all()
 if cap is not None:assert (x.sum(1)<=cap+TOL).all()
 if quota is not None:assert (x<=quota+TOL).all()
 deficit=np.maximum(B-s,0);u=(p[:,None]*x-WEAR*d).sum(0);pay=u-penalty*deficit.sum(0)
 assert abs(pay.sum()-(p[:,None]*W).sum()+primary)<2e-4
 return dict(c=c,d=d,r=r,s=s,x=x,deficit=deficit,u=u,J=u.sum(),pay=pay.sum())

def eq_c1(W,p,N,P,E,H,K,floors,initial,active=None,tol=.02):
 ke=K-H.sum();active=list(range(len(N))) if active is None else active;a=initial.copy();owners=[OwnerLP(W[:,i],p,P[i],E[i],H[i]) for i in range(len(N))]
 for sweep in range(51):
  o=engine(W,p,P,E,H,ke,N,a,priority=1);ca=caps(o['q'],ke,N);br=[owners[i].solve(ca[:,i],floors[i]) for i in active];gap=max(0,max(v-o['u'][i] for i,(_,v) in zip(active,br)))
  if gap<=tol:return a,o,gap,sweep
  for i in active:
   o=engine(W,p,P,E,H,ke,N,a,priority=1);cap=caps(o['q'],ke,N)[:,i];ai,v=owners[i].solve(cap,floors[i]);
   if v-o['u'][i]>tol:a[:,:,i]=ai
 return a,o,gap,sweep

def inputs():return [('Anchor',pd.read_csv(D/'wind_verification/anchor_hourly.csv'),N0),('Vortex',pd.read_csv(D/'vortex_hourly.csv'),N1)]
def main():
 daily=[];hourly=[];combo=[];equilibria=[];pair=[];settings=[];counter=[]
 for site,data,N in inputs():
  P=.29*N;E=1.5*P;H=.2*P;B=H/ETA;K=.6*N.sum();ke=K-H.sum();quota=ke*N/N.sum();n=len(N)
  for day,f in data.groupby('date'):
   W=f[[f'W{i+1}' for i in range(n)]].to_numpy();p=f.RT.to_numpy();da=f.DA.to_numpy()
   so=solve(W,p,P,E,H,cap=ke);fixed=solve(W,p,P,E,H,quota=quota)
   old=prior_lp(W,p,P,E,ke,H,B);assert abs(so['J']-old['J'])<1e-5
   a,o,gap,sw=eq_c1(W,p,N,P,E,H,K,B,getplan(so));assert gap<=.020001
   equilibria.append(dict(site=site,date=day,gap=gap,sweeps=sw,planner=so['J'],fixed=fixed['J'],redistribution=o['J']))
   opts={}
   for S in sorted(set([(),*[(i,) for i in range(n)],*combinations(range(n),2),tuple(range(n))])):
    q=solve(W,p,P,E,H,cap=ke,relax=S);opts[S]=q['J'];combo.append(dict(site=site,date=day,S=','.join(map(str,S)) or 'none',J=q['J'],gain=q['J']-so['J'],deficit=q['deficit'].sum()))
   ones={}
   for i in range(n):
    p1=P[[i]];e1=E[[i]];h1=H[[i]];w1=W[:,[i]];cap1=caps(o['q'],ke,N)[:,i];n1=N[i]
    for mech,cap in [('NC',None),('C0',quota[i]),('C1',cap1)]:
     co=solve(w1,p,p1,e1,h1,cap=cap);v=solve(w1,p,p1,e1,h1,cap=cap,relax=(0,));gain=v['J']-co['J'];assert gain>=-2e-5
     if mech=='C1':
      aa=a.copy();aa[:,:,i]=getplan(v)[:,:,0];vo=engine(W,p,P,E,H,ke,N,aa);assert abs(vo['u'][i]-v['J'])<1e-5;ones[i]=(aa,vo,v['J']-o['u'][i]);assert vo['J']<=opts[(i,)]+1e-4
      rival=vo['J']-o['J']-(vo['u'][i]-o['u'][i]);
     else:rival=0.
     daily.append(dict(site=site,date=day,operator=i+1,mech=mech,P=p1[0],N=n1,profit=co['J'],gain=gain,deficit=v['deficit'].sum(),hours=(v['deficit']>1e-5).sum(),extra_d=np.maximum(v['d']-co['d'],0).sum(),extra_c=np.maximum(v['c']-co['c'],0).sum(),rival_gain=rival,wind_cf=w1.mean()/n1,price_max=p.max(),price_spread=p.max()-p.min()))
     if mech=='C0':
      for t in range(24):hourly.append(dict(site=site,date=day,operator=i+1,hour=t,price=p[t],wind=w1[t,0]/n1,wind_mw=w1[t,0],cap=quota[i],P=p1[0],B=B[i],s_legal=co['s'][t,0],s_relaxed=v['s'][t,0],d_legal=co['d'][t,0],d_relaxed=v['d'][t,0],c_legal=co['c'][t,0],c_relaxed=v['c'][t,0],x_legal=co['x'][t,0],x_relaxed=v['x'][t,0],r_legal=co['r'][t,0],r_relaxed=v['r'][t,0],deficit=v['deficit'][t,0],gain=gain,extra_d=v['d'][t,0]-co['d'][t,0],extra_c=v['c'][t,0]-co['c'][t,0],binding=v['x'][t,0]>=quota[i]-1e-6))
    # Controlled sensitivities, fixed entitlement; only one input changes.
    for label,ww,pp,cc,hh,ee,du in [
       ('actual',w1,p,quota[i],h1,e1,1.),('flat_price',w1,np.full(24,p.mean()),quota[i],h1,e1,1.),('flat_price_no_curtail',w1,np.full(24,p.mean()),None,h1,e1,1.),('zero_price',w1,np.zeros(24),quota[i],h1,e1,1.),('wind_zero',w1*0,p,quota[i],h1,e1,1.),('wind_half',w1*.5,p,quota[i],h1,e1,1.),('wind_high',np.minimum(w1*1.5,n1),p,quota[i],h1,e1,1.),('wind_flat',np.full_like(w1,w1.mean()),p,quota[i],h1,e1,1.),('price_spread_half',w1,p.mean()+.5*(p-p.mean()),quota[i],h1,e1,1.),('price_spread_double',w1,p.mean()+2*(p-p.mean()),quota[i],h1,e1,1.),('price_clipped_100',w1,np.minimum(p,100),quota[i],h1,e1,1.),('DA_price',w1,da,quota[i],h1,e1,1.),('reserve_10pct',w1,p,.6*n1-.1*p1[0],.1*p1,e1,1.),('reserve_30pct',w1,p,.6*n1-.3*p1[0],.3*p1,e1,1.),('duration_0.5h',w1,p,quota[i],h1,e1,.5),('duration_2h',w1,p,quota[i],h1,e1,2.),('long_battery_4h',w1,p,quota[i],h1,4*p1,1.)]:
     co=solve(ww,pp,p1,ee,hh,cap=cc,duration=du);v=solve(ww,pp,p1,ee,hh,cap=cc,relax=(0,),duration=du);g=v['J']-co['J'];settings.append(dict(site=site,date=day,operator=i+1,setting=label,P=p1[0],gain=g,deficit=v['deficit'].sum(),hours=(v['deficit']>1e-5).sum(),price_eval_gain=float((p[:,None]*(v['x']-co['x'])-WEAR*(v['d']-co['d'])).sum())))
    base=solve(w1,p,p1,e1,h1,cap=quota[i]);
    for name,fl,pow_,line in [('energy',True,False,False),('power',False,True,False),('line',False,False,True),('energy_power',True,True,False),('energy_line',True,False,True),('power_line',False,True,True),('all',True,True,True)]:
     v=solve(w1,p,p1,e1,h1,cap=.6*n1 if line else quota[i],relax=(0,) if fl else (),relax_power=(0,) if pow_ else ());counter.append(dict(site=site,date=day,operator=i+1,setting=name,P=p1[0],gain=v['J']-base['J'],deficit=v['deficit'].sum(),power_short=np.maximum(v['d'][:,0]+h1[0]-p1[0],0).sum(),line_short=np.maximum(v['x'][:,0]+h1[0]-.6*n1,0).sum()))
   for i,j in combinations(range(n),2):
    fl=B.copy();fl[[i,j]]=0;aa,oo,gg,ss=eq_c1(W,p,N,P,E,H,K,fl,ones[i][0],active=[i,j]);pair.append(dict(site=site,date=day,i=i+1,j=j+1,gap=gg,certified=gg<=.020001,gain_i=oo['u'][i]-o['u'][i],gain_j=oo['u'][j]-o['u'][j],interaction=oo['u'][i]-o['u'][i]+oo['u'][j]-o['u'][j]-ones[i][2]-ones[j][2]))
   if int(f.index[0]/24)%10==0:print(site,day,flush=True)
  for name,rows in [('daily',daily),('hourly',hourly),('planner_subsets',combo),('equilibria',equilibria),('pairs',pair),('driver_sensitivities',settings),('obligations',counter)]:pd.DataFrame(rows).to_csv(D/(name+'.csv'),index=False)
if __name__=='__main__':main()
