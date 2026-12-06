"""Aggregate archived outputs, check counts and generate figures; no optimizer rerun required."""
from pathlib import Path
import pandas as pd,numpy as np,zipfile,io,json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
D=Path(__file__).resolve().parent
F=D/'figures';F.mkdir(exist_ok=True)
def load(name,archive):
 p=D/name
 if p.exists():return pd.read_csv(p)
 with zipfile.ZipFile(D/'results'/archive) as z:return pd.read_csv(z.open(name))
def batches(prefix,n,step,archive):return pd.concat([load(f'{prefix}_{i}_{min(i+step,n)}.csv',archive) for i in range(0,n,step)],ignore_index=True)
a=batches('count',60,10,'count_window.zip');w=batches('window',60,10,'count_window.zip');j=load('joint_count_window.csv','count_window.zip');p=batches('participation',60,15,'enforcement.zip');t=batches('thresholds',60,15,'enforcement.zip');v=load('architecture_daily.csv','architecture.zip');r=load('recourse_daily.csv','recovery.zip');d=load('detector_model_test.csv','detection_cases.zip');c=load('case_priority.csv','detection_cases.zip');g=load('thermal_analogue.csv','detection_cases.zip')
assert [len(x) for x in [a,w,j,p,t,v,r,d,c,g]]==[1860,10800,1488,960,600,8064,52164,10080,5376,672]
for x in [a,j,p]:assert x.certified.all() and x.gap.max()<.020001
assert v.gain.min()>-2e-5 and v.solver_gap.max()<1e-6
assert v[(v.K==120)&(v.relax=='line')].gain.abs().max()<1e-5
assert r[r.import_limit==29].recovered.all()
assert (r.remaining_deficit>=0).all()
assert np.allclose(c.combined_energy_revenue_change,0)
assert not ((d.noisy_flag=='deficient')&~d.model_label).any()
s={}
s['counts']=a.groupby('m')[['gain_members','gain_all','gain_nonmembers','local_gain_sum','planner_gain']].mean().reset_index().to_dict('records')
s['windows']=w.groupby(['mech','L','mode']).gain.mean().mul(5).reset_index().to_dict('records')
s['joint']=j.groupby(['L','m'])[['gain_members','gain_all','shortfall_mwh','n_deficient']].mean().reset_index().to_dict('records')
s['enforcement']=p.groupby(['rule','rate']).agg(n_actual=('n_actual','mean'),days_deficient=('n_actual',lambda z:(z>0).sum()),shortfall_mwh=('shortfall_mwh','mean'),net_gain=('net_gain','mean'),max_gap=('gap','max')).reset_index().to_dict('records')
s['architecture']=v[(v.K==60)&(v.rho==.2)].groupby(['market','technology','charging','relax']).gain.agg(['mean','median',lambda x:(x>1).sum()]).reset_index().rename(columns={'<lambda_0>':'positive_days'}).to_dict('records')
s['recovery']=r[r.technology!='standalone'].groupby(['renewable_multiplier','deadline','import_limit']).recovered.mean().reset_index().to_dict('records')
s['thermal']=g.groupby('variable_cost').gross_avoidance_value.agg(['mean','median',lambda x:(x>1).mean()]).reset_index().to_dict('records')
s['priority']=c.groupby('dispatch_fraction').agg(conflicts=('dispatch_shortfall',lambda x:(x>1e-6).sum()),shortfall=('dispatch_shortfall','mean'),solar_gain=('solar_energy_revenue_change','mean')).reset_index().to_dict('records')
s['same_cohort']=[]
for rule in ['C0','C1']:
 b=p[(p.rule==rule)&(p.rate==0)].set_index('date')
 for rate in sorted(p.rate.unique()):
  z=p[(p.rule==rule)&(p.rate==rate)];old=[];new=[]
  for row in z.itertuples():
   for i in range(1,6):
    if getattr(row,f'deficit{i}')>1e-5:
     old.append(b.loc[row.date,f'gross_opportunity{i}']);new.append(getattr(row,f'gross_opportunity{i}'))
  s['same_cohort'].append(dict(rule=rule,rate=rate,n=len(old),baseline=float(np.mean(old)) if old else None,at_rate=float(np.mean(new)) if new else None))
(D/'summary.json').write_text(json.dumps(s,indent=2,allow_nan=False,default=lambda x:x.item())+'\n')
def save(name):
 plt.tight_layout();plt.savefig(F/(name+'.svg'),metadata={'Date':None});plt.close()
z=a.groupby('m')[['gain_members','gain_all']].mean();z.plot(marker='o');plt.ylabel('Mean daily gain (USD)');plt.xlabel('Permitted operators');plt.title('Aggregate gain by participant count');plt.legend(['Selected operators','All operators']);save('count')
z=w[w.mech=='C1'].groupby(['L','mode']).gain.mean().unstack()*5;z.plot(marker='o');plt.ylabel('Mean sum of unilateral gains (USD/day)');plt.xlabel('Permitted hours');plt.title('Timing and duration');save('window')
z=p.groupby(['rate','rule']).shortfall_mwh.mean().unstack();z.plot(marker='o');plt.xscale('symlog',linthresh=5);plt.ylabel('Unavailable reserve (MW-hours/day)');plt.xlabel('Hypothetical deficit charge (USD/MWh-hour)');save('enforcement')
z=r[(r.technology!='standalone')&(r.deadline==1)].groupby(['renewable_multiplier','import_limit']).recovered.mean().unstack()*100;z.plot.bar(rot=0);plt.ylabel('Recovery feasible (%)');plt.xlabel('Renewable generation multiplier');plt.legend(title='Import limit (MW)');save('recovery')
print('Verified counts, certificates, feasible-set gains, nonbinding-line control, recovery feasibility and detector negative controls.')
