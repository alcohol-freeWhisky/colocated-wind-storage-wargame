from audit import *
from game import engine,eq,getplan,OwnerLP,caps,metrics

def run():
 data=pd.read_csv(D/'anchor_hourly.csv');h=.2*P;B=h/eta;ke=K-h.sum();rows=[];duals=[]
 for date,f in data.groupby('date'):
  W=f.iloc[:,2:7].to_numpy();p=f.RT.to_numpy();so=lp(W,p,P,E,ke,h,B);c0=lp(W,p,P,E,None,h,B,ke*N/N.sum());sol=[];own=[OwnerLP(W[:,i],p,P[i],E[i],h[i]) for i in range(5)];sopl=getplan(so)
  for start,a in [('SO',sopl),('C0',getplan(c0)),('wind',np.zeros_like(sopl))]:
   b,o,g,s,ok=eq(W,p,h,ke,own,a,B,range(5),1);assert ok;sol.append((start,b,o))
  start,b,o=max(sol,key=lambda a:a[2]['J']);cc=caps(o['q'],ke,N)
  for i in range(5):
   aa,v=own[i].solve(cc[:,i],0.);bb=b.copy();bb[:,:,i]=aa;z=engine(W,p,P,E,h,ke,N,bb,priority=1);gain=v-o['u'][i];
   for t in range(24):
    dx=z['x'][t]-o['x'][t];dd=z['d'][t]-o['d'][t];
    rows.append(dict(date=date,operator=i+1,hour=t,price=p[t],baseline_gain=gain,wind_total=W[t].sum(),own_W=W[t,i],own_SOC_legal=o['s'][t,i],own_SOC_relaxed=z['s'][t,i],reserve_floor=B[i],deficit=max(0,B[i]-z['s'][t,i]),deficit_start=max(0,B[i]-(z['s'][t-1,i] if t else .5*E[i])),extra_discharge=dd[i],own_export_change=dx[i],rival_export_change=dx.sum()-dx[i],site_export_change=dx.sum(),site_discharge_change=dd.sum(),site_curt=z['r'][t].sum(),binding=z['x'][t].sum()>=ke-1e-6,wind_over=W[t].sum()>ke,legal_own_profit=p[t]*o['x'][t,i]-wear*o['d'][t,i],relaxed_own_profit=p[t]*z['x'][t,i]-wear*z['d'][t,i],rival_profit_change=p[t]*(dx.sum()-dx[i])-wear*(dd.sum()-dd[i])))
    duals.append(dict(date=date,operator=i+1,hour=t,price=p[t],floor_opportunity_cost=so['dual'][t,i] if t<23 else 0.,line_opportunity_cost=so['line_dual'][t],floor_binding=so['s'][t,i]<=B[i]+1e-6,actual_export_binding=so['x'][t].sum()>=ke-1e-6))
 df=pd.DataFrame(rows);df.to_csv(D/'c1_hourly_complete.csv.gz',index=False,compression='gzip');pd.DataFrame(duals).to_csv(D/'planner_duals.csv',index=False);e=df.extra_discharge>1e-6;v=df.deficit>1e-6;print('hourly records',len(df),'extra',int(e.sum()),'deficit',int(v.sum()),'binding_extra',int((e&df.binding).sum()),'wind_over_extra',int((e&df.wind_over).sum()),'rival_decline_extra',int((e&(df.rival_export_change<-1e-6)).sum()),'curtail_extra',int((e&(df.site_curt>1e-6)).sum()),'extra_mean_price',float(df.price[e].mean()),'extra_deficit',int((e&v).sum()),'extra_deficit_binding',int((e&v&df.binding).sum()),'extra_deficit_rival_decline',int((e&v&(df.rival_export_change<-1e-6)).sum()),'deficit_binding',int((v&df.binding).sum()),'gain',float((df.relaxed_own_profit-df.legal_own_profit).sum()/60),'rival_change',float(df.rival_profit_change.sum()/60),flush=True)
if __name__=='__main__':run()
