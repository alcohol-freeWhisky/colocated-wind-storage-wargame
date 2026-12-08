"""Paired opponent-policy experiments under private, censored metering."""
from pathlib import Path

import numpy as np
import pandas as pd
from wargame.learning.opponent import paths, rule, update
from wargame.learning.control import direct_action, dp_action
from wargame.learning.experiment import realize
from wargame.learning.study import context

FOCAL = 1
ACTIONS = np.linspace(-1, 1, 9)
OUT = Path('results/opponent_updates')


def simulate(day, p, thresholds, regime, method):
    s = .5*p.E.copy()
    active = list(range(5)) if regime == 'adaptive_peers' else [FOCAL]
    templates = {i: paths(day, p, i, thresholds) for i in active}
    probs = np.full(5, .5)
    persistence = .5*(p.N.sum()-p.N)
    target = np.argmax(np.where(np.arange(5) == FOCAL, -1, p.N))
    rows = []
    peer_rows = []
    for h, price in enumerate(day.price):
        cmd = np.full(5, rule(price, thresholds[0]))
        switched = regime == 'switch' and h >= 12
        if switched:
            cmd[target] = rule(price, thresholds[1])
        start = s.copy()
        for i in active:
            requests, _ = templates[i]
            path = (1-probs[i])*requests[0,h:] + probs[i]*requests[1,h:]
            if i == FOCAL and method == 'persistence':
                path = np.full(24-h, persistence[i])
            cmd[i] = ACTIONS[dp_action(day,h,i,s[i],path,p,ACTIONS)]
        rem = np.minimum(day.W[:,h+1:],p.P[:,None]).sum(axis=1)
        c,d,r = direct_action(day.W[:,h],price,s,p.P,p.E,cmd,p.eta_c,p.eta_d,rem)
        acc,s,rd,_,_,q = realize(day.W[:,h],s,c,d,r,p)
        assert acc.sum() <= p.K+1e-6 and np.all((s>=-1e-6)&(s<=p.E+1e-6))
        for i in active:
            before = probs[i]
            if i != FOCAL or method == 'update':
                probs[i] = update(before,templates[i][0][:,h],q[i],acc[i],p.K,.08*(p.N.sum()-p.N[i]))
            if q[i]-acc[i]>1e-8:
                persistence[i] = p.K*q[i]/acc[i]-q[i]
            rival = np.argmax(np.where(np.arange(5)==i,-1,p.N))
            expected_soc = np.array([1-before,before]) @ templates[i][1][:,h]
            peer_rows.append(dict(day=day.date,hour=h,regime=regime,method=method,
                observer=i,target=rival,prob_before=before,prob_after=probs[i],
                target_soc_estimate=expected_soc,target_soc_actual=start[rival],
                requested=q[i],accepted=acc[i],command=cmd[i]))
            if i == FOCAL:
                rows.append(dict(day=day.date,hour=h,regime=regime,method=method,
                    prob_before=before,prob_after=probs[i],command=cmd[i],charge=c[i],
                    discharge=rd[i],revenue_net=price*acc[i]-p.deg*rd[i],exact=q[i]-acc[i]>1e-8))
    assert np.all(s >= .5*p.E-1e-6)
    return rows,peer_rows


def main():
    _,p,days,*_ = context()
    prices = np.concatenate([d.price for d in days[:30]])
    thresholds = np.quantile(prices, [[.5,.75],[.25,.99]])
    rows = []
    observers = []
    for regime in ['fixed','switch','adaptive_peers']:
        for method in ['frozen','update','persistence']:
            for day in days[40:]:
                focal, peers = simulate(day,p,thresholds,regime,method)
                rows.extend(focal)
                observers.extend(peers)
    OUT.mkdir(exist_ok=True)
    pd.DataFrame(observers).to_csv(OUT/'observers.csv',index=False)
    df = pd.DataFrame(rows)
    df.to_csv(OUT/'hourly.csv',index=False)
    paired = df.pivot(index=['regime','day','hour'],columns='method',
                      values=['command','revenue_net'])
    records = []
    for (regime,day),g in paired.groupby(level=[0,1]):
        u = df[(df.regime==regime)&(df.day==day)&(df.method=='update')]
        hits = u.loc[(u.hour>=12)&(u.prob_after>=.75),'hour']
        records.append(dict(regime=regime,day=day,
            gain_vs_frozen=(g.revenue_net['update']-g.revenue_net.frozen).sum(),
            gain_vs_persistence=(g.revenue_net['update']-g.revenue_net.persistence).sum(),
            changed_hours=(g.command['update']!=g.command.frozen).sum(),
            hours_to_B=(hits.min()-11 if regime=='switch' and len(hits) else np.nan),
            already_B_at_switch=(u.iloc[12].prob_before>=.75 if regime=='switch' else np.nan),
            false_B_hours=(u.prob_after>=.75).sum() if regime=='fixed' else np.nan))
    pd.DataFrame(records).to_csv(OUT/'daily.csv',index=False)


if __name__ == '__main__':
    main()
