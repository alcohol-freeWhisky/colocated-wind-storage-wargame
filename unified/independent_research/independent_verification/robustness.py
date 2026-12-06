"""One-factor sensitivity of contractual benchmarks, all 60 days, exact LP BRs."""
import numpy as np,pandas as pd
from audit import D,N,P,E,K,eta,lp
import audit,game
from game import OwnerLP,getplan,eq,engine,caps
from concurrent.futures import ProcessPoolExecutor,as_completed

def run_one(args):
 name,kfrac,rho,pscale,wear,weights_kind,price_kind=args
 N0=N.copy();P0=P*pscale;E0=E*pscale;K0=kfrac*N0.sum();H=rho*P0;B=H/eta;ke=K0-H.sum();weights=N0.copy() if weights_kind=='nameplate' else N0.copy()*np.array([.8,1.15,.9,1.2,.85]);quota=ke*weights/weights.sum()
 audit.wear=wear;game.wear=wear;game.P=P0;game.E=E0;game.N=weights
 dat=pd.read_csv(D/'anchor_hourly.csv');res=[]
 for date,f in dat.groupby('date'):
  W=f.iloc[:,2:7].to_numpy();p=f.RT.to_numpy();view=f.DA.to_numpy() if price_kind=='DA' else p
  a=lp(W,view,P0,E0,ke,H,B);b=lp(W,view,P0,E0,None,H,B,quota);own=[OwnerLP(W[:,i],view,P0[i],E0[i],H[i]) for i in range(5)];x,o,g,s,ok=eq(W,view,H,ke,own,getplan(b),B,range(5),1,maxsweeps=30,tol=.02);act=engine(W,p,P0,E0,H,ke,weights,x,priority=1)
  jso=float((p[:,None]*a['x']-wear*a['d']).sum());jc0=float((p[:,None]*b['x']-wear*b['d']).sum());actual_oracle=lp(W,p,P0,E0,ke,H,B)['J'] if price_kind=='DA' else jso;acap=caps(o['q'],ke,weights);gg=[own[i].solve(acap[:,i],0.)[1]-own[i].solve(acap[:,i],B[i])[1] for i in range(5)]
  res.append(dict(scenario=name,date=date,rho=rho,cap_fraction=kfrac,wear=wear,battery_scale=pscale,price_view=price_kind,Jso=jso,Jc0=jc0,Jc1=act['J'],oracle_Jso=actual_oracle,maxgap=g,certified=ok,sum_unilateral_gain=sum(gg),Jso_view=a['J'],Jc1_view=o['J']))
 return res

def main():
 scenarios=[('base',.6,.2,1,10,'nameplate','RT'),('line40',.4,.2,1,10,'nameplate','RT'),('line80',.8,.2,1,10,'nameplate','RT'),('reserve10',.6,.1,1,10,'nameplate','RT'),('reserve30',.6,.3,1,10,'nameplate','RT'),('battery_half',.6,.2,.5,10,'nameplate','RT'),('battery_1.5',.6,.2,1.5,10,'nameplate','RT'),('wear5',.6,.2,1,5,'nameplate','RT'),('wear20',.6,.2,1,20,'nameplate','RT'),('heterogeneous_rights',.6,.2,1,10,'hetero','RT'),('DA_price_oracle_wind',.6,.2,1,10,'nameplate','DA')];out=[]
 with ProcessPoolExecutor(max_workers=2) as ex:
  for f in as_completed([ex.submit(run_one,s) for s in scenarios]):
   r=f.result();out+=r;pd.DataFrame(out).to_csv(D/'robustness_daily.csv',index=False);print(r[0]['scenario'],len(r),flush=True)
 # Continuous SOC within each contiguous segment, no missing-DST day artificially bridged.
 dat=pd.read_csv(D/'anchor_hourly.csv');H=.2*P;B=H/eta;ke=K-H.sum();quota=ke*N/N.sum();rr=[]
 for label,group in [('Mar1-8',dat[dat.date<'2025-03-09']),('Mar10-Apr30',dat[dat.date>'2025-03-09'])]:
  W=group.iloc[:,2:7].to_numpy();p=group.RT.to_numpy()
  for m,cap,ind in [('SO',ke,None),('C0',None,quota)]:
   a=lp(W,p,P,E,cap,H,B,ind);b=lp(W,p,P,E,cap,H,np.zeros(5),ind);rr.append(dict(segment=label,mech=m,days=len(W)/24,J=a['J'],relax_gain=b['J']-a['J']))
 pd.DataFrame(rr).to_csv(D/'continuous_segments.csv',index=False);print('continuous',rr,flush=True)
if __name__=='__main__':main()
