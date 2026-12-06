from run import *
def stage(w,p,K,R,a,k,f,theta,transfer=False,bonus=0):
 margin=max(p+bonus,0.);g0=min(w,K) if margin>0 else 0.;H=min(R,K-g0);t=margin if transfer else 0.
 options=[]
 for r in sorted(set([0.,H,R])):
  delta=max(0.,r-H);honor=t+theta*f>=margin-1e-10
  short=0. if honor else delta; comp=t*delta if honor else 0.
  wind=-margin*delta+comp if honor else -theta*f*short
  batt=(a-k)*r-comp-(1-theta)*f*short
  options.append((batt,-short,r-short,r,wind,comp))
 batt,negshort,delivered,r,wind,comp=max(options,key=lambda z:(round(z[0],9),round(z[1],9),z[2]));short=-negshort
 return np.array([r,delivered,short,batt,wind,batt+wind+f*short,comp,float(wind < -1e-7)])
rows=[];cols=['award','reliable','deficit','battery_net','wind_net','joint_before_charges','transfer','wind_loss_hours']
for site,date,N,P,E,w,p,da in inputs():
 for k in [0.,2.]:
  for a in [1.,5.,20.]:
   for bonus in [0.,20.]:
    for f,theta,transfer in [(0,0,False),(25,0,False),(25,.5,False),(25,1,False),(100,0,False),(100,.5,False),(100,1,False),(0,0,True)]:
     r=sum((stage(wi,pi,.6*N,.2*P,a,k,f,theta,transfer,bonus) for wi,pi in zip(w,p)),np.zeros(8));rows.append(dict(site=site,date=date,k=k,a=a,bonus=bonus,fee=f,wind_share=theta,transfer_rule=transfer,**dict(zip(cols,r))))
pd.DataFrame(rows).to_csv(D/'strategic.csv',index=False)
rows=[];prevs={}
for site,date,N,P,E,w,p,da in inputs():
 previous=prevs.get(site);prevs[site]=(date,w)
 if previous is None or (pd.Timestamp(date)-pd.Timestamp(previous[0])).days!=1:continue
 for grid in [False,True]:
  for a in [5.,20.]:
   aa=np.full(T,a);c=solve(previous[1],da,aa,P,E,.6*N,policy='compliant',grid=grid);r=np.clip(c['schedule'][4],0,.2*P);assert r.sum()>-1e-5
   v=solve(w,p,aa,P,E,.6*N,policy='compliant',fixed=r,grid=grid)
   minimum=0. if v else solve(w,p,aa,P,E,.6*N,fixed=r,grid=grid,min_def=True)['deficit']
   v=solve(w,p,aa,P,E,.6*N,fixed=r,grid=grid,fee=a,min_def=False)
   rows.append(dict(site=site,date=date,grid=grid,a=a,award=r.sum(),min_unavoidable=minimum,deficit_at_fee_a=v['deficit'],discretionary=max(0,v['deficit']-minimum),infeasible=int(minimum>1e-5),wind_forecast_mae=np.abs(w-previous[1]).mean()))
pd.DataFrame(rows).to_csv(D/'uncertainty.csv',index=False)
