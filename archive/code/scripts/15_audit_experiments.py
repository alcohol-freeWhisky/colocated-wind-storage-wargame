"""Audit the paired treatments and summarize results at the operating-day level."""
from pathlib import Path

import numpy as np
import pandas as pd


def interval(values):
    draws = np.random.default_rng(6974).choice(values, (10000, len(values)))
    return np.quantile(draws.mean(axis=1), [.025,.975])


def audit_game():
    out = Path('results/strategic_violations')
    x = pd.read_csv(out/'hourly.csv')
    o = pd.read_csv(out/'outage_options.csv')
    assert not x.duplicated(['day','case','farm','hour']).any()
    assert x.groupby(['day','case']).size().eq(120).all()
    assert o.groupby('day').size().eq(24).all()
    assert x.converged.all()
    assert o.unilateral_gain.max() < .01 and o.floor_unilateral_gain.min() >= -.01
    focal = 'ANCHOR_WIND2'
    peers = x.farm != focal
    assert x.loc[peers,'deficit'].eq(0).all()
    s = x.groupby(['day','case','farm'])[['margin','net','deficit']].sum()
    base = s.xs('compliant',level='case')
    screen = o[o.wind>1e-6].groupby('day').commitment_gain.max()>2
    announced = x[x.case=='announced_option'].groupby('day').outage.sum()
    assert (announced==screen.reindex(announced.index)).all()
    candidates = o[o.wind>1e-6]
    winners = candidates.loc[candidates.groupby('day').commitment_gain.idxmax()].set_index('day')
    for event in x[x.outage & (x.case=='announced_option')].itertuples():
        assert event.hour == winners.loc[event.day,'hour']
    idle = announced.index[announced==0]
    check = x[x.day.isin(idle)].pivot(index=['day','hour','farm'],columns='case',
                                      values=['export','soc','net'])
    for field in ['export','soc','net']:
        assert np.allclose(check[field].announced_option,check[field].compliant)
    assert x.loc[x.case!='floor_removed','deficit'].max()<1e-5
    rows = []
    for case in ['floor_removed','required_outage','announced_option']:
        d = s.xs(case,level='case')-base
        by_farm = d.net.unstack()
        metrics = {name:by_farm[name] for name in by_farm}
        metrics.update(peers_net=by_farm.drop(columns=focal).sum(axis=1),
                       total_net=by_farm.sum(axis=1),
                       energy_margin=d.margin.groupby('day').sum(),
                       reserve_deficit=d.deficit.groupby('day').sum())
        assert np.allclose(metrics[focal]+metrics['peers_net'],metrics['total_net'])
        for metric,values in metrics.items():
            lo,hi=interval(values)
            rows.append(dict(case=case,metric=metric,mean=values.mean(),low=lo,high=hi,
                             positive_days=(values>1e-5).sum(),negative_days=(values< -1e-5).sum()))
    pd.DataFrame(rows).to_csv(out/'paired_summary.csv',index=False)


def audit_learning():
    out=Path('results/opponent_updates')
    d=pd.read_csv(out/'daily.csv')
    a=pd.read_csv(out/'observers.csv')
    assert not a.duplicated(['day','regime','method','observer','hour']).any()
    assert (a.query("observer==1 and method=='frozen'").prob_before==.5).all()
    records=[]
    for regime,g in d.groupby('regime'):
        for metric in ['gain_vs_frozen','gain_vs_persistence','changed_hours']:
            lo,hi=interval(g[metric])
            records.append(dict(regime=regime,metric=metric,mean=g[metric].mean(),low=lo,high=hi))
    p=a.query("regime=='adaptive_peers' and observer!=1").pivot(
        index=['day','hour','observer'],columns='method',values='command')
    assert len(p)==20*24*4
    changed=(p['update']!=p.frozen).groupby('day').sum()
    lo,hi=interval(changed)
    records.append(dict(regime='adaptive_peers',metric='peer_changed_commands_per_day',
                        mean=changed.mean(),low=lo,high=hi))
    pd.DataFrame(records).to_csv(out/'paired_summary.csv',index=False)


if __name__=='__main__':
    audit_learning()
    audit_game()
