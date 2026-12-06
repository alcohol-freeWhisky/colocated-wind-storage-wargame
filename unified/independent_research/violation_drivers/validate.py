"""Penalty sensitivity, paired bootstrap, and numerical checks."""
from drivers import *

def main():
 rows=[]
 for site,data,N in inputs():
  P=.29*N;E=1.5*P;H=.2*P;K=.6*N.sum();quota=(K-H.sum())*N/N.sum()
  for date,f in data.groupby('date'):
   W=f[[f'W{i+1}' for i in range(len(N))]].to_numpy();p=f.RT.to_numpy()
   for i in range(len(N)):
    w=W[:,[i]];P1=P[[i]];E1=E[[i]];H1=H[[i]];c=solve(w,p,P1,E1,H1,cap=quota[i]);last=np.inf
    for penalty in [0,5,10,25,50,100,400,1600]:
     v=solve(w,p,P1,E1,H1,cap=quota[i],relax=(0,),penalty=penalty);dd=v['deficit'].sum();assert dd<=last+1e-4;last=dd;assert v['pay']>=c['J']-1e-5
     rows.append(dict(site=site,date=date,operator=i+1,penalty=penalty,deficit=dd,net_gain=v['pay']-c['J'],gross_gain=v['J']-c['J']))
 pd.DataFrame(rows).to_csv(D/'penalty_sensitivity.csv',index=False)
 daily=pd.read_csv(D/'daily.csv');s=pd.read_csv(D/'driver_sensitivities.csv');h=pd.read_csv(D/'hourly.csv');equ=pd.read_csv(D/'equilibria.csv');pairs=pd.read_csv(D/'pairs.csv');ext=pd.read_csv(D/'cross_market.csv');o=pd.read_csv(D/'obligations.csv');arch=pd.read_csv(D/'grid_architecture.csv');chg=pd.read_csv(D/'charge_obligation.csv');sub=pd.read_csv(D/'planner_subsets.csv')
 assert len(daily)==1260 and len(s)==7140 and len(h)==10080 and len(equ)==120 and len(pairs)==660 and len(ext)==464 and len(o)==2940 and len(arch)==232 and len(chg)==464 and len(sub)==1260
 assert daily.gain.min()>-1e-5 and s.gain.min()>-1e-5 and o.gain.min()>-1e-5 and ext.gain.min()>-1e-5
 assert (equ.fixed<=equ.redistribution+1e-5).all() and (equ.redistribution<=equ.planner+1e-5).all() and equ.gap.max()<.02 and pairs.certified.all()
 assert s[s.setting.isin(['wind_zero','zero_price','flat_price_no_curtail'])].gain.abs().max()<1e-5 and ext[ext.case=='flat_price_no_line'].gain.abs().max()<1e-5
 assert arch.max_abs_solver_gap.max()<1e-5 and chg.max_abs_solver_gap.max()<1e-5
 # Reproduce old per-day planner values and validate nested subset values.
 for (site,date),f in sub.groupby(['site','date']):
  S={frozenset() if x.S=='none' else frozenset(map(int,x.S.split(','))):x.gain for x in f.itertuples()}
  for i,j in combinations(S,2):
   if i<=j:assert S[i]<=S[j]+1e-5
   if j<=i:assert S[j]<=S[i]+1e-5
 print('All recorded numerical consistency and nesting checks passed.')
 # Paired, circular 7-day blocks; same historical price days across Texas sites; not independent site samples.
 rng=np.random.default_rng(888);ix=(rng.integers(0,60,(4000,9,1))+np.arange(7))%60;ix=ix.reshape(4000,-1)[:,:60];out=[]
 for site,f in daily.groupby('site'):
  a=f.groupby(['date','mech']).gain.sum().unstack().sort_index();b=s[s.site==site].groupby(['date','setting']).gain.sum().unstack().sort_index();cols={'C0':a.C0,'C1':a.C1,'NC':a.NC,'NC_minus_C0':a.NC-a.C0,'C1_minus_C0':a.C1-a.C0,'half_spread_minus_actual':b.price_spread_half-b.actual,'double_spread_minus_actual':b.price_spread_double-b.actual,'flat_price':b.flat_price}
  for k,v in cols.items():
   val=v.to_numpy();q=np.quantile(val[ix].mean(1),[.025,.975]);out.append(dict(site=site,case=k,mean=val.mean(),lo=q[0],hi=q[1],exclude_april7=v[v.index!='2025-04-07'].mean()))
 pd.DataFrame(out).to_csv(D/'block_bootstrap.csv',index=False)
if __name__=='__main__':main()
