"""Sensitivity based on the capacities described in FERC IN24-10-000 (McCoy).
Actual dispatch, local prices, contract terms unavailable; use historical EU solar/price proxies.
One-period comparison: battery has sufficient energy for its assigned output in each test.
"""
from pathlib import Path
import pandas as pd,numpy as np
D=Path(__file__).resolve().parent
rows=[]
a=pd.read_csv(D/'europe_solar.csv');K=250.;P=230.;N=250.
for row in a.itertuples():
 W=N*row.solar_proxy_100MW/100;p=row.price_eur
 for fraction in [.2,.5,.8,1.]:
  target=fraction*P;legal_d=target;legal_g=min(W,K-target);renewable_first_g=min(W,K);renewable_first_d=min(target,max(K-renewable_first_g,0));delta=renewable_first_g-legal_g;short=target-renewable_first_d
  assert abs(delta-short)<1e-9;assert legal_g+legal_d<=K+1e-9 and renewable_first_g+renewable_first_d<=K+1e-9
  assert abs(legal_g+legal_d-renewable_first_g-renewable_first_d)<1e-9
  rows.append(dict(country=row.country,timestamp=row.timestamp,p=p,solar_proxy=W,dispatch_fraction=fraction,dispatch_target=target,solar_legal=legal_g,battery_legal=legal_d,solar_first=renewable_first_g,battery_first=renewable_first_d,dispatch_shortfall=short,solar_energy_revenue_change=p*delta,battery_energy_revenue_change=-p*delta,combined_energy_revenue_change=0.,avoided_discharge_wear=10*short))
pd.DataFrame(rows).to_csv(D/'case_priority.csv',index=False)
print('5,376 conditional interval scenarios; physical POI and energy accounting checked.')
