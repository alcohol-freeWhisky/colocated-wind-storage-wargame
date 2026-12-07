"""Rival-belief update with the original equal-fee best response and settlement."""
from pathlib import Path

import numpy as np
import pandas as pd

from wargame.model.env import build_episode
from wargame.experiments.io import assess_complete_days, load_config
from wargame.learning.experiment import Day, Plant
from wargame.learning.control import direct_action
from wargame.learning.opponent import paths, rule, update
from wargame.solvers.agent_lp import AgentLP
from wargame.solvers.realize import realize_hour
from wargame.solvers.receding import perfect_subhorizon, reachable_terminal_soc

OUT = Path('results/matched_beliefs')
FOCAL = 1


def simulate(ep, p, thresholds, models, method, regime):
    day = Day(str(ep.day), ep.W, ep.pi_RT)
    forecasts = [paths(day,p,i,thresholds)[0] for i in range(ep.N)]
    beliefs = np.full(ep.N,.5)
    last = .5*(p.N.sum()-p.N)
    terminal = .5*p.E
    s = terminal.copy()
    rows = []
    for h,price in enumerate(day.price):
        view = perfect_subhorizon(ep,h)
        target = reachable_terminal_soc(view,s,terminal)
        c,d,r = np.zeros((3,ep.N))
        for i in range(ep.N):
            if regime != 'adaptive' and i != FOCAL:
                big = np.argmax(np.where(np.arange(ep.N)==FOCAL, -1, p.N))
                mode = int(regime=='switch' and i==big and h>=12)
                command = rule(price,thresholds[mode])
                remaining = np.minimum(ep.W[i,h+1:],p.P[i]).sum()
                c[i],d[i],r[i] = direct_action(ep.W[i,h],price,s[i],p.P[i],p.E[i],
                    command,p.eta_c,p.eta_d,remaining)
                continue
            pred = (1-beliefs[i])*forecasts[i][0,h:]+beliefs[i]*forecasts[i][1,h:]
            if i==FOCAL and method=='persistence':
                pred=np.full(ep.T-h,last[i])
            plan = models[h][i].solve(W=ep.W[i,h:],prices=day.price[h:],K=ep.K,q_other=pred,
                beta_plus=1/ep.N,initial_soc=s[i],terminal_soc=target[i],warm_start=False)
            c[i],d[i],r[i]=plan.c[0],plan.d[0],plan.r[0]
        request=ep.W[:,h]-c+d-r
        accepted,rc,rd,rr,s,_=realize_hour(ep.W[:,h],c,d,r,ep.agents,s,ep.K)
        overflow=max(0., request.sum()-ep.K)
        fee=ep.cfg['poi']['lambda_plus']*overflow/ep.N
        assert abs(accepted.sum()-min(ep.K,request.sum()))<1e-5
        for i in range(ep.N):
            prior=beliefs[i]
            if (i!=FOCAL and regime=='adaptive') or (i==FOCAL and method=='update'):
                beliefs[i]=update(prior,forecasts[i][:,h],request[i],accepted[i],ep.K,
                                 .08*(p.N.sum()-p.N[i]))
            if request[i]-accepted[i]>1e-8:
                last[i]=ep.K*request[i]/accepted[i]-request[i]
            energy=price*accepted[i]-p.deg*rd[i]
            rows.append(dict(day=str(ep.day),hour=h,farm=i+1,method=method,regime=regime,prior=prior,
                posterior=beliefs[i],charge_request=c[i],discharge_request=d[i],
                curtail_request=r[i],request=request[i],accepted=accepted[i],soc=s[i],
                energy_margin=energy,net=energy-fee))
    assert np.all(s>=terminal-1e-5)
    return rows


def main():
    cfg=load_config(Path('config/base.yaml'))
    names=cfg['data']['primary_agents']
    dates,_=assess_complete_days(cfg,names)
    episodes=[build_episode(d,names,cfg) for d in dates]
    ep=episodes[0]
    b=[a.battery for a in ep.agents]
    p=Plant(names,ep.nameplates,np.array([v.P for v in b]),np.array([v.E for v in b]),
            ep.K,b[0].eta_c,b[0].eta_d,b[0].c_deg,cfg['battery']['eps_tiebreak_usd_per_mwh'])
    thresholds=np.quantile(np.concatenate([e.pi_RT for e in episodes[:30]]),[[.5,.75],[.25,.99]])
    models=[[AgentLP(a,ep.T-h,cfg) for a in ep.agents] for h in range(ep.T)]
    rows=[]
    for ep in episodes[-20:]:
        for regime in ['adaptive','fixed','switch']:
            methods = ['frozen','update','persistence'] if regime=='adaptive' else ['frozen','update']
            for method in methods:
                rows.extend(simulate(ep,p,thresholds,models,method,regime))
    OUT.mkdir(exist_ok=True)
    df=pd.DataFrame(rows)
    df.to_csv(OUT/'hourly.csv',index=False)
    fields=['charge_request','discharge_request','curtail_request','net','energy_margin']
    keyed=df[df.regime=='adaptive'].set_index(['method','day','hour','farm'])[fields]
    records=[]
    for ref in ['frozen','persistence']:
        delta=keyed.loc['update']-keyed.loc[ref]
        for day,g in delta.groupby(level='day'):
            owner=g.index.get_level_values('farm')==FOCAL+1
            changed=g[fields[:3]].abs().max(axis=1)>1e-5
            records.append(dict(reference=ref,day=day,focal_net=g.net[owner].sum(),
                peer_net=g.net[~owner].sum(),fleet_net=g.net.sum(),
                fleet_energy=g.energy_margin.sum(),fleet_fees=(g.energy_margin-g.net).sum(),
                focal_dispatch_changes=changed[owner].sum(),peer_dispatch_changes=changed[~owner].sum()))
    diagnostic = []
    focal = df[(df.farm==FOCAL+1) & (df.method=='update')]
    for (regime,day),group in focal[focal.regime!='adaptive'].groupby(['regime','day']):
        diagnostic.append(dict(regime=regime,day=day,
            B_before_noon=group.loc[group.hour==12,'prior'].iloc[0]>=.75,
            B_after_noon=(group.loc[group.hour>=12,'posterior']>=.75).any(),
            B_hours=(group.posterior>=.75).sum()))
    pd.DataFrame(diagnostic).to_csv(OUT/'recognition.csv',index=False)
    daily=pd.DataFrame(records)
    daily.to_csv(OUT/'daily.csv',index=False)
    summary=[]
    for ref,g in daily.groupby('reference'):
        for metric in daily.columns[2:]:
            vals=g[metric].to_numpy()
            draws=np.random.default_rng(6974).choice(vals,(10000,len(vals))).mean(axis=1)
            summary.append(dict(reference=ref,metric=metric,mean=vals.mean(),
                low=np.quantile(draws,.025),high=np.quantile(draws,.975)))
    pd.DataFrame(summary).to_csv(OUT/'paired_summary.csv',index=False)


if __name__=='__main__':
    main()
