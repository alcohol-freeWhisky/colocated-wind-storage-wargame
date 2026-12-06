"""Conservative screening only; no inferred intent. A rule adapter must supply authenticated obligations.
The demo uses archived MODEL trajectories, not real battery telemetry. Real cases live in evidence.csv.
"""
from pathlib import Path
import os,numpy as np,pandas as pd,sys
D=Path(__file__).resolve().parent;R=Path(os.environ.get('RESEARCH_INPUT',str(D.parent/'violation_drivers')))

def screen(row,mode='sustained',eta=.922,eps_s=.05,eps_mw=.05):
 """Return bounded reserve capability and a tri-state flag. MW/MWh; SOC at activation start.
 `H` is applicable remaining obligation after authorized activation/transfer/exemption adjustments.
 `mode=reserve_only` matches archived model, not a real tariff; `sustained` assumes constant base output.
 Never apply an individual K to a shared POI unless allocation is authenticated.
 """
 fields=['soc','smin','P','b','H','tau','x','K']
 if any(not np.isfinite(row.get(k,np.nan)) for k in fields) or row['tau']<=0 or row['H']<0:return dict(lower=np.nan,upper=np.nan,physical='unknown',review='missing_or_invalid')
 def cap(s,b,x):
  offset=b if mode=='sustained' else 0
  return max(0,min(eta*max(s-row['smin'],0)/row['tau']-offset,row['P']-b,row['K']-x))
 lo=cap(row['soc']-eps_s,row['b']+eps_mw,row['x']+eps_mw);hi=cap(row['soc']+eps_s,row['b']-eps_mw,row['x']-eps_mw)
 h=row['H'];physical='deficient' if hi<h-1e-7 else ('sufficient' if lo>=h-1e-7 else 'indeterminate')
 ctx=row.get('context','unknown');review='no_flag' if physical=='sufficient' else ('authorized_or_replaced' if ctx=='authorized_or_replaced' else ('candidate_review' if physical=='deficient' and ctx=='verified_no_exemption' else 'needs_context'))
 return dict(lower=lo,upper=hi,physical=physical,review=review)

def test():
 # Examples use 10 MW battery, 3 MW reserve, one hour; context not inferred from numerical data.
 base=dict(soc=8.,smin=0.,P=10.,b=0.,H=3.,tau=1.,x=5.,K=10.,context='verified_no_exemption')
 assert screen(base)['physical']=='sufficient'
 assert screen(dict(base,soc=1.))['review']=='candidate_review'
 assert screen(dict(base,b=9.,soc=20.))['physical']=='deficient'
 assert screen(dict(base,x=9.))['physical']=='deficient'
 assert screen(dict(base,soc=np.nan))['physical']=='unknown'
 assert screen(dict(base,soc=3/.922))['physical']=='indeterminate'
 assert screen(dict(base,soc=1.,context='authorized_or_replaced'))['review']=='authorized_or_replaced'
 assert screen(dict(base,soc=1.,context='unknown'))['review']=='needs_context'
 # Baseline discharge can leave insufficient total energy even if reserve-only floor is satisfied.
 assert screen(dict(base,soc=4.,b=2.))['physical']=='deficient'
 # Stopping baseline charging supplies some upward capability; not equivalent to extra discharge.
 assert screen(dict(base,soc=0.,b=-4.))['physical']=='sufficient'
 # Data-quality and portfolio checks are deliberately conservative: no verified contract => unknown review.

def demo():
 test();h=pd.read_csv(R/'hourly.csv');a=[];rng=np.random.default_rng(20261206)
 for t in h.itertuples():
  # Match archived reserve-only test and post-hour SOC. Export cap there is energy-only (K-H).
  H=.2*t.P;true=t.deficit>1e-5
  row=dict(soc=t.s_relaxed,smin=0.,P=t.P,b=t.d_relaxed,H=H,tau=1.,x=t.x_relaxed,K=t.cap+H,context='verified_no_exemption')
  clean=screen(row,mode='reserve_only',eps_s=0,eps_mw=0)
  # Ground truth excludes 1e-5 numerical noise; report mismatches separately.
  noise=float(rng.uniform(-.05,.05));missing=rng.random()<.1;auth=rng.random()<.1
  # Authorization labels are injected ONLY to verify tri-state review routing, not actual historical cases.
  disturbed=dict(row,soc=np.nan if missing else max(0,row['soc']+noise),context='authorized_or_replaced' if auth else 'unknown')
  robust=screen(disturbed,mode='reserve_only',eps_s=.05,eps_mw=1e-7)
  a.append(dict(site=t.site,date=t.date,operator=t.operator,hour=t.hour,price=t.price,model_deficit=t.deficit,model_label=true,clean_flag=clean['physical'],noisy_flag=robust['physical'],review=robust['review'],injected_missing=missing,injected_authorized=auth,high_price_flag=t.price>=50))
 out=pd.DataFrame(a);out.to_csv(D/'detector_model_test.csv',index=False)
 for key,flag in [('clean',out.clean_flag=='deficient'),('noisy_definite',out.noisy_flag=='deficient'),('high_price_50',out.high_price_flag)]:
  true=out.model_label;print(key,dict(tp=int((flag&true).sum()),fp=int((flag&~true).sum()),fn=int((~flag&true).sum()),tn=int((~flag&~true).sum())))
 print('Noisy statuses:',out.noisy_flag.value_counts().to_dict());print('All 10 unit assertions passed.')
if __name__=='__main__':
 if len(sys.argv)==2:
  # Normalized external input, not an automatic ERCOT parser; source schema/rule mapping is mandatory.
  df=pd.read_csv(sys.argv[1]);need={'soc','smin','P','b','H','tau','x','K','context'}
  if not need.issubset(df.columns):raise ValueError(f'missing normalized fields: {need-set(df.columns)}')
  pd.concat([df,pd.DataFrame([screen(r) for r in df.to_dict('records')])],axis=1).to_csv(D/'screened_external.csv',index=False)
 else:demo()
