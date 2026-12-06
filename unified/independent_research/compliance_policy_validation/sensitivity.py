import numpy as np,pandas as pd
from pathlib import Path
D=Path(__file__).parent;d=pd.read_csv(D/'all13_results.csv');b=pd.read_csv(D/'fixed13_results.csv');rng=np.random.default_rng(6974)
for F in [100,400]:
 p=d.query('F==@F and policy!="none"').groupby(['date','policy']).deficit.mean().unstack()
 diff=p.size_weighted-p.uniform;bs=rng.choice(diff.to_numpy(),(10000,len(diff)),replace=True).mean(1);loo=[diff.drop(day).mean() for day in diff.index]
 print(F,'weighted-uniform',diff.mean(),'descriptive day resampling',np.quantile(bs,[.025,.975]),'leave-one-out',min(loo),max(loo))
print('fixed without scarcity',b.query('date!="2025-04-07"').groupby(['n','policy']).deficit.mean().unstack())
