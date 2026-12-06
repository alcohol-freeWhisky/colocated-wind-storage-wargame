"""Paired solar, wind, mixed renewable and standalone battery counterfactuals.
Uses archived solver; no observed facility claims."""
from pathlib import Path
import os,sys,numpy as np,pandas as pd
D=Path(__file__).resolve().parent;R=Path(os.environ.get('RESEARCH_INPUT',str(D.parent/'violation_drivers')))
sys.path.insert(0,str(R));import drivers as drv
from extensions import grid
from scipy.optimize import linprog
ETA=drv.ETA;P=29.;E=43.5;H=.2*P;B=H/ETA;K=60.
def main():
 e=pd.read_csv(D/'europe_solar.csv');e['date']=e.timestamp.str[:10];a=pd.read_csv(R/'wind_verification/anchor_hourly.csv');v=pd.read_csv(R/'vortex_hourly.csv')
 rows=[];rec=[];gas=[]
 for (country,date),f in ([] if '--recourse-only' in sys.argv else e.groupby(['country','date'])):
  p=f.price_eur.to_numpy();w=f.wind_proxy_100MW.to_numpy();solar=f.solar_proxy_100MW.to_numpy()
  for tech,g in [('wind',w),('solar',solar),('mixed_50_50',(w+solar)/2),('standalone',w*0)]:
   for connection in [40.,60.,120.]:
    for rho in [.1,.2,.3]:
     h=rho*P
     if tech!='standalone':
      for label,cap,pow_ in [('compliant',connection-h,False),('energy',connection-h,False),('power',connection-h,True),('line',connection,False),('all',connection,True)]:
       sol=drv.solve(g[:,None],p,[P],[E],[h],cap=cap,relax=(0,) if label in ('energy','all') else (),relax_power=(0,) if pow_ else ())
       if label=='compliant':base=sol['J']
       else:
        gain=sol['J']-base;assert gain>=-2e-5;rows.append(dict(market=country,date=date,technology=tech,charging='renewable_only',K=connection,rho=rho,relax=label,gain=gain,energy_deficit=sol['deficit'].sum(),power_deficit=float(np.maximum(sol['d']+h-P,0).sum()),line_deficit=float(np.maximum(sol['x']+h-connection,0).sum()),solver_gap=0))
     # Run grid-compatible baseline and energy relaxation; archived MILP with true grid import and no simultaneous cycle.
     co=grid(g,p,P,E,h,connection-h);vi=grid(g,p,P,E,h,connection-h,True);assert vi['J']>=co['J']-1e-5
     rows.append(dict(market=country,date=date,technology=tech,charging='grid_enabled',K=connection,rho=rho,relax='energy',gain=vi['J']-co['J'],energy_deficit=float(np.maximum(h/ETA-vi['s'],0).sum()),power_deficit=float(np.maximum(vi['d']+h-P,0).sum()),line_deficit=float(np.maximum(vi['x']+h-connection,0).sum()),solver_gap=max(co['gap'],vi['gap'])))
  print(country,date,flush=True)
 if rows:pd.DataFrame(rows).to_csv(D/'architecture_daily.csv',index=False)
 # Recourse stress experiment: post-authorized deployment at pre-existing floor, no baseline discharge during recovery.
 # No claim that events occurred historically. A fixed 5.8 MW, one-hour deployment leaves zero usable SOC; same starting state in every comparison.
 # Baseline (no discharge) export = min(renewable,cap) if price positive, else zero.
 # At recovery deadline, minimize remaining energy deficit first, then opportunity cost. Import limit = 0, .1P, or P.
 # Maximum reachable charge = min(P, renewable + import limit); exact in this simplified recovery-only model.
 def recovery(w,p,L,imp,shock):
  w=w[:L].copy()*shock;p=p[:L].copy();cmax=np.minimum(P,w+imp);reachable=min(E,ETA*cmax.sum());target=min(B,reachable)
  # variables c, export, import; balance export-import+c <= available generation (curtailment permitted).
  # c <= w + imported power (avoid net import being re-exported); with nonnegative surcharge simultaneous buy/sell strictly suboptimal.
  # Objective p*export - (p+fee)*import; fee ensures exact net accounting; target fixed exactly (no speculative charging after recovery).
  I=np.eye(L);A=np.vstack([np.hstack([I,I,-I]),np.hstack([I,np.zeros_like(I),-I]),np.hstack([-I,-I,I])]);b=np.r_[w,w,np.zeros(L)];cost=np.r_[np.zeros(L),-p,p+2];bounds=list(zip(np.zeros(3*L),np.r_[cmax,np.full(L,K-H),np.full(L,imp)]));eq=np.r_[np.ones(L),np.zeros(2*L)][None,:]
  r=linprog(cost,A_ub=A,b_ub=b,A_eq=eq,b_eq=[target/ETA],bounds=bounds,method='highs');assert r.success,r.message
  c,x,z=r.x.reshape(3,L);assert np.max(np.minimum(x,z))<1e-5 and np.min(x-z+c)>-1e-6 and np.max(x-z+c-w)<1e-6
  base=(np.maximum(p,0)*np.minimum(w,K-H)).sum();net=base+r.fun
  return max(0,B-reachable),net,z.sum(),float(c.sum()),reachable
 series=[]
 for site,df,cols,scales in [('Anchor',a,[f'W{i+1}' for i in range(5)],drv.N0),('Vortex',v,['W1','W2'],drv.N1)]:
  for date,f in df.groupby('date'):
   for j,(col,n) in enumerate(zip(cols,scales)):series.append((site,date,str(j+1),'wind',100*f[col].to_numpy()/n,f.RT.to_numpy()))
 for (country,date),f in e.groupby(['country','date']):
  w=f.wind_proxy_100MW.to_numpy();s=f.solar_proxy_100MW.to_numpy();p=f.price_eur.to_numpy()
  for tech,g in [('wind',w),('solar',s),('mixed_50_50',(w+s)/2),('standalone',w*0)]:series.append((country,date,'normalized',tech,g,p))
 for market,date,agent,tech,w,p in series:
  for t in (6,12,18):
   for shock in [1.,.25,0.]:
    for L in [1,2,4]:
     for imp in [0.,.1*P,P]:
      de,cost,purchase,charge,reach=recovery(w[t:],p[t:],L,imp,shock);rec.append(dict(market=market,date=date,agent=agent,technology=tech,start=t,renewable_multiplier=shock,deadline=L,import_limit=imp,remaining_deficit=de,recovered=de<1e-6,opportunity_cost=cost,grid_mwh=purchase,charge_mwh=charge,max_reachable=reach))
 pd.DataFrame(rec).to_csv(D/'recourse_daily.csv',index=False)
 # Mathematical fuel-recourse analogue: gas generator 29 MW commitment, marginal cost shock.
 # No actual fuel series: explicitly stylized cost sensitivity using historical hourly energy prices only.
 for market,date,agent,tech,w,p in series:
  if market not in ('DE','ES') or tech!='wind':continue
  for fuel in (20.,50.,100.,200.):
   # Fixed delivery 5.8 MW for one hour at 06/12/18; retain capacity revenue, no exemption or penalty.
   for t in (6,12,18):gas.append(dict(market=market,date=date,hour=t,price=p[t],variable_cost=fuel,gross_avoidance_value=H*max(0,fuel-p[t])))
 pd.DataFrame(gas).to_csv(D/'thermal_analogue.csv',index=False)
if __name__=='__main__':main()
