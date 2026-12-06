import pandas as pd,numpy as np
from pathlib import Path
D=Path(__file__).parent
p=pd.read_csv(D/'planner_daily.csv');d=pd.read_csv(D/'c1_deviations.csv');e=pd.read_csv(D/'c1_equilibria.csv');b=pd.read_csv(D/'c1_full_pairs.csv');h=pd.read_csv(D/'c1_hourly_complete.csv.gz');r=pd.read_csv(D/'robustness_daily.csv');q=pd.concat([pd.read_csv(D/'pr_pilot_eq.csv'),pd.read_csv(D/'pr_extended_eq.csv')]);q['loss']=q.J_SO-q.J
assert len(p)==3960 and len(e)==720 and len(d)==600 and len(b)==3600 and len(h)==7200 and len(r)==660 and len(q)==20
assert e.certified.all() and b.certified.all() and r.certified.all()
print('Planner daily means:');print(p.query('relax=="none"').groupby(['rho','mech']).J.mean());m=p.query('rho==.2').pivot(index='date',columns=['mech','relax'],values='J');base=e.query('rho==.2 and priority==1 and start=="SO"').set_index('date');c=d.query('priority==1');bb=b.query('priority==1 and pstart=="legal"')
print('\nC1 legal equilibrium:');print(e.groupby(['rho','priority','start']).agg(J=('J','mean'),gap=('gap','max'),cert=('certified','sum')))
print('\nC1 unilateral:');print(c.groupby('i').agg(gain=('viol_gain','mean'),rival=('rival_gain','mean'),deficit=('deficit_i','mean'),hours=('viol_hours','sum'),positive=('viol_gain',lambda x:(x>1).sum())))
assert np.min([m.loc[t,('SO',str(i))]-j for t,i,j in zip(c.date,c.i,c.J)])>=-1e-6
assert np.min([m.loc[t,('SO',s)]-j for t,s,j in zip(bb.date,bb.pair,bb.J)])>=-1e-6
print('positive gain',sum(c.viol_gain>1),'and rival loss',sum((c.viol_gain>1)&(c.rival_gain<-1e-5)),'and site loss',sum((c.viol_gain>1)&((c.gain+c.rival_gain)<-1e-5)))
print('\nPair effects:');print(bb.groupby('pair').interaction.agg(['mean','min','max']));print('overall mean/min/max',bb.interaction.mean(),bb.interaction.min(),bb.interaction.max())
x=h.extra_discharge>1e-6;v=h.deficit>1e-6;print('C1 incremental discharge hours',x.sum(),'binding',sum(x&h.binding),'rival export decline',sum(x&(h.rival_export_change<-1e-6)),'deficit',sum(x&v),'deficit and rival decline',sum(x&v&(h.rival_export_change<-1e-6)),'mean price',h.price[x].mean())
print('\nRobustness:');r['gap']=r.Jso-r.Jc1;print(r.groupby('scenario').agg(Jso=('Jso','mean'),Jc0=('Jc0','mean'),Jc1=('Jc1','mean'),gap=('gap','mean'),sum_unilateral_gain=('sum_unilateral_gain','mean'),cert=('certified','sum')))
print('\nPR pilots:');print(q[['date','priority','J','J_SO','loss','certified','max_gain_upper']].sort_values(['date','priority']));print('certified',q.certified.sum(),'/',len(q));z=pd.read_csv(D/'pr_extended_pairs.csv');print('PR restricted pair games',z.certified.sum(),'/',len(z),'max upper deviation',z.gap_upper.max())
print('\nCircular 7-day block bootstrap, 4000 resamples, 95% percentile intervals (descriptive):')
rng=np.random.default_rng(593);ix=((rng.integers(0,60,(4000,9))[:,:,None]+np.arange(7))%60).reshape(4000,63)[:,:60]
for label,val in [('contractual_loss',(m.SO['none']-m.C0['none']).values),('C1_gap',(m.SO['none']-base.J).values),('C1_recovered',(base.J-m.C0['none']).values),('SO_floor_gain',(m.SO['0,1,2,3,4']-m.SO['none']).values),('C1_sum_unilateral',c.groupby('date').viol_gain.sum().values)]:print(label,val.mean(),np.quantile(val[ix].mean(1),[.025,.975]))
