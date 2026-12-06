"""Cross-market and grid charging tests. European regional production is a scaled proxy."""
from drivers import *
from scipy.optimize import milp,Bounds,LinearConstraint

def grid(W,p,P,E,H,cap,relax=False,instruction=None,allow_avoid=False):
 W=np.asarray(W);p=np.asarray(p);T=len(p);B=H/ETA;m=5*T;ix=lambda j,t:j*T+t
 cost=np.r_[p,WEAR-p,p,np.zeros(2*T)];lower=np.zeros(m);upper=np.r_[np.full(T,P),np.full(T,P-H),W,np.full(T,E),np.ones(T)];lower[3*T:4*T]=0 if relax else B;lower[4*T-1]=max(lower[4*T-1],.5*E);A=[];lo=[];hi=[]
 def add(d,l,u):
  r=np.zeros(m)
  for k,v in d.items():r[k]=v
  A.append(r);lo.append(l);hi.append(u)
 for t in range(T):
  c,d,r,s,y=[ix(k,t) for k in range(5)];add({c:1,y:-P},-np.inf,0);add({d:1,y:P-H},-np.inf,P-H);add({c:-1,d:1,r:-1},-P-W[t],cap-W[t]);a={s:1,c:-ETA,d:1/ETA};b=.5*E if t==0 else 0
  if t:a[s-1]=-1
  add(a,b,b)
  if instruction is not None and t==instruction[0]:
   upper[c]=instruction[1];lower[c]=0 if allow_avoid else instruction[1];upper[d]=0
 A=np.array(A);lo=np.array(lo);hi=np.array(hi);res=milp(cost,integrality=np.r_[np.zeros(4*T),np.ones(T)],bounds=Bounds(lower,upper),constraints=LinearConstraint(csr_matrix(A),lo,hi),options={'mip_rel_gap':1e-9});assert res.success,res.message
 z=res.x;assert np.max(A@z-hi)<1e-5 and np.max(lo-A@z)<1e-5;assert res.mip_gap<=1e-7
 c,d,r,s,y=z.reshape(5,T);assert np.max(np.minimum(c,d))<1e-5
 return dict(J=float(p@(W-c+d-r)-WEAR*d.sum()),c=c,d=d,s=s,gap=abs(res.fun-res.mip_dual_bound),x=W-c+d-r)

def main():
 eu=pd.read_csv(D/'europe_hourly.csv');eu['date']=eu.timestamp.str[:10];market=[];charge=[];arch=[]
 a=pd.read_csv(D/'wind_verification/anchor_hourly.csv');data=[('Texas',date,'USD',f.RT.to_numpy(),f.W2.to_numpy()/98.8095*100) for date,f in a.groupby('date')]
 for (country,date),f in eu.groupby(['country','date']):data.append((country,date,'EUR',f.price_eur.to_numpy(),f.wind_proxy_100MW.to_numpy()))
 P=29.;E=43.5;H=.2*P;cap=60-H
 for site,date,curr,p,w in data:
  for lab,ww,pp,cc in [('fixed',w,p,cap),('nonbinding',w,p,None),('flat_price',w,np.full(24,p.mean()),cap),('flat_price_no_line',w,np.full(24,p.mean()),None)]:
   c=solve(ww[:,None],pp,[P],[E],[H],cap=cc);v=solve(ww[:,None],pp,[P],[E],[H],cap=cc,relax=(0,));market.append(dict(market=site,date=date,currency=curr,case=lab,gain=v['J']-c['J'],deficit=v['deficit'].sum(),P=P,spread=np.ptp(pp),wind_cf=w.mean()/100))
  for lab,ww in [('wind_grid',w),('grid_only',w*0)]:
   c=grid(ww,p,P,E,H,cap);v=grid(ww,p,P,E,H,cap,True);g=v['J']-c['J'];assert g>=-1e-5;arch.append(dict(market=site,date=date,currency=curr,case=lab,gain=g,P=P,max_abs_solver_gap=max(c['gap'],v['gap'])))
  for t in [2,8,14,20]:
   c=grid(w*0,p,P,E,0,60,instruction=(t,.2*P));v=grid(w*0,p,P,E,0,60,instruction=(t,.2*P),allow_avoid=True);g=v['J']-c['J'];assert g>=-1e-5;charge.append(dict(market=site,date=date,currency=curr,hour=t,price=p[t],gain=g,avoided_mwh=0 if g<1e-6 else .2*P-v['c'][t],max_abs_solver_gap=max(c['gap'],v['gap'])))
  if len(charge)%56==0:print(site,date,flush=True)
 for name,rows in [('cross_market',market),('grid_architecture',arch),('charge_obligation',charge)]:pd.DataFrame(rows).to_csv(D/(name+'.csv'),index=False)
if __name__=='__main__':main()
