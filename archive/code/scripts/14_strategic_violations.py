"""Single-owner deviations in the five-owner rolling D_P_EQ_FULL game."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from wargame.experiments.io import load_config, assess_complete_days
from wargame.model.env import build_episode
from wargame.solvers.agent_lp import AgentLP
from wargame.solvers.game import solve_game
from wargame.solvers.design_matrix import solve_cell

CELL = 'D_P_EQ_FULL'
I = 1
OUT = Path('results/strategic_violations')


def experiment(day):
    cfg = load_config(Path('config/base.yaml'))
    ep = build_episode(day, cfg['data']['primary_agents'], cfg)
    agent = ep.agents[I]
    award = .2 * agent.battery.P
    floor = award / agent.battery.eta_d
    limits = dict(reserve_mw=award, soc_floor=floor)
    cfg['operating_limits'] = {agent.name: limits}
    opening = solve_game(ep, cfg, share_rule='equal', information='full')
    rivals = opening.q.sum(axis=0)-opening.q[I]
    def response():
        return AgentLP(agent, ep.T, cfg).solve(W=ep.W[I], prices=ep.pi_RT,
            K=ep.K, q_other=rivals, beta_plus=1/ep.N).objective
    base = response()
    limits['soc_floor'] = 0
    floor_unilateral_gain = response()-base
    limits['soc_floor'] = floor

    def planned_payoff(plan):
        a = cfg['battery']['eps_tiebreak_usd_per_mwh']
        return (ep.pi_RT @ plan.q[I] - agent.battery.c_deg * plan.d[I].sum()
                - cfg['poi']['lambda_plus'] * plan.Vplus.sum()/ep.N
                - a * (plan.c[I]+plan.d[I]+plan.r[I]).sum())

    opening_value = planned_payoff(opening)
    assert opening.converged
    offers = []
    for h in range(ep.T):
        limits['outage_from_end'] = ep.T-h
        conditional = solve_game(ep, cfg, share_rule='equal', information='full')
        assert conditional.converged
        offers.append(dict(day=str(day),hour=h,wind=ep.W[I,h],price=ep.pi_RT[h],
                           commitment_gain=planned_payoff(conditional)-opening_value,
                           floor_unilateral_gain=floor_unilateral_gain,
                           unilateral_gain=response()-base))
    del limits['outage_from_end']
    assert max(row['unilateral_gain'] for row in offers) < .01
    # Tie goes to continued operation. Stress the best positive-wind event
    # separately, conditional on having to take one.
    eligible = [r for r in offers if r['wind']>1e-6]
    best = max(eligible, key=lambda r:r['unilateral_gain'], default=None)
    commitment = max(eligible, key=lambda r:r['commitment_gain'], default=None)
    # Two dollars exceeds the sum of the two $1 unilateral solver tolerances.
    # It is an exercise threshold, not an equilibrium-selection error bound.
    exercise = commitment is not None and commitment['commitment_gain'] > 2.
    if exercise:
        # Test whether the opening profit survives restarting each conditional
        # best-response game from the compliant profile.
        restarted = solve_game(ep, cfg, share_rule='equal', information='full', initial_plan=opening)
        assert restarted.converged
        for row in eligible:
            limits['outage_from_end'] = ep.T-row['hour']
            alt = solve_game(ep, cfg, share_rule='equal', information='full', initial_plan=opening)
            assert alt.converged
            row['restart_gain'] = planned_payoff(alt)-planned_payoff(restarted)
        del limits['outage_from_end']
    rows = []
    for case in ['compliant','floor_removed','required_outage','announced_option']:
        limits['soc_floor'] = 0 if case=='floor_removed' else floor
        limits.pop('outage_from_end',None)
        event_hour = best['hour'] if case=='required_outage' and best is not None else (
            commitment['hour'] if case=='announced_option' and exercise else None)
        if event_hour is not None:
            limits['outage_from_end'] = ep.T-event_hour
        res = solve_cell(ep,CELL,cfg)
        assert np.all(res.soc>=-1e-6) and np.all(res.q.sum(axis=0)<=ep.K+1e-6)
        assert np.all(res.soc[:,-1] >= np.array([a.battery.soc0 for a in ep.agents])-1e-5)
        if case!='floor_removed':
            assert min(res.soc[I,1:]) >= floor-1e-5
        if event_hour is not None:
            assert abs(res.r_planned[I,event_hour]-ep.W[I,event_hour])<1e-5
        for i,a in enumerate(ep.agents):
            for h,price in enumerate(ep.pi_RT):
                margin=price*res.q[i,h]-a.battery.c_deg*res.d[i,h]
                fee=cfg['poi']['lambda_plus']*res.Vplus_attempted[h]*res.w_plus[i,h]
                rows.append(dict(day=str(day),case=case,farm=a.name,hour=h,price=price,
                    wind=ep.W[i,h],curtailment=res.r[i,h],request=res.q_planned[i,h],
                    export=res.q[i,h],charge=res.c[i,h],
                    discharge=res.d[i,h],soc=res.soc[i,h+1],margin=margin,net=margin-fee,
                    deficit=max(0,floor-res.soc[i,h+1]) if i==I else 0,
                    outage=i==I and h==event_hour,
                    converged=res.game_converged_by_hour[h]))
    return rows,offers


def main():
    cfg=load_config(Path('config/base.yaml'))
    days,_=assess_complete_days(cfg,cfg['data']['primary_agents'])
    OUT.mkdir(exist_ok=True)
    with ProcessPoolExecutor(max_workers=4) as pool:
        results=list(pool.map(experiment,days[-20:]))
    for j,name in enumerate(['hourly','outage_options']):
        pd.DataFrame(row for result in results for row in result[j]).to_csv(OUT/f'{name}.csv',index=False)


if __name__=='__main__':
    main()
