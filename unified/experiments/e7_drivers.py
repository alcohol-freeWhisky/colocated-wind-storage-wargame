"""E7 — why violations occur (FORMULATION_v2 §8 E7). Analysis of the E5 deviation profiles (rho = 0.2).

Hour level (deviator k, relaxed best response vs a^L):
  violating hours (s_{t+1} < B): price, binding POI (actual exports), later minimum price, SOC;
  extra-discharge hours (dt - dt_L > 0): price, binding, system curtailment in the same hour
  (discharge while wind is curtailed somewhere: the planner never does this, B0 lemma).
Day level: correlation of the daily violation gain with max price and binding hours; gain per MW of
battery power by operator size; source of the private gain (system energy value vs capacity taken
from rivals vs degradation). No mechanical labelling of intervals: sources are additive dollar terms.
Run from repo root (after E5): python3 unified/experiments/e7_drivers.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parents[1] / "results"
MECHS = ["NC", "C0", "C1", "PR-R1a", "PR-R2a"]


def main():
    h = pd.read_csv(OUT / "e5_hours.csv"); h = h[h.rho == 0.2]
    r = pd.read_csv(OUT / "e5_rows.csv"); r = r[r.rho == 0.2]
    r = r.assign(G=r.V_rel - r.U_L, G_viol=r.V_rel - r.V_act, G_flex=r.V_act - r.V_rob)
    tol = 1e-6
    print("== Violating hours (deviator SOC below floor after the hour) ==")
    rows = []
    for m in MECHS:
        s = h[h.mech == m]
        v = s[s.v > tol]
        ex = s[(s.dt - s.dt_L) > tol]
        rows.append(dict(mech=m, viol_h_per_opday=len(v) / s.groupby(["day", "op"]).ngroups,
                         price_viol=v.p.mean(), price_all=s.p.mean(),
                         binding_share_viol=v.binding.mean(), binding_share_all=s.binding.mean(),
                         deficit_share_binding=(v.v * v.binding).sum() / v.v.sum(),
                         extra_dis_h=len(ex), price_extra=ex.p.mean(), binding_share_extra=ex.binding.mean(),
                         extra_dis_while_curt_share=((ex.dt - ex.dt_L) * (ex.curt_sys > tol)).sum()
                         / (ex.dt - ex.dt_L).sum(),
                         later_min_price_viol=v.later_min.mean()))
    print(pd.DataFrame(rows).set_index("mech").round(3).T.to_string())

    print("\n== Source of the private gain G = V_rel - U_L (mean per operator-day, $) ==")
    src = r.groupby("mech")[["G", "gain_sysenergy", "gain_from_rivals", "gain_degradation"]].mean()
    src["share_from_rivals"] = src.gain_from_rivals / src.G
    print(src.round(3).to_string())

    print("\n== Daily drivers: correlation of total daily G_viol (sum over k) with daily max price and"
          " binding hours of a^L ==")
    hb = h.groupby(["mech", "day"]).agg(maxp=("p", "max"), bindL=("binding_L", "mean"))
    gd = r.groupby(["mech", "day"]).G_viol.sum()
    j = hb.join(gd)
    for m in MECHS:
        s = j.loc[m]
        print(f"  {m:7s} corr(G_viol, max price) = {np.corrcoef(s.G_viol, s.maxp)[0,1]:+.2f}"
              f"   corr(G_viol, binding share) = {np.corrcoef(s.G_viol, s.bindL)[0,1]:+.2f}"
              f"   top-day share {s.G_viol.max()/s.G_viol.sum():.2f}")

    print("\n== Operator size: mean G, G_flex, G_viol per MW of battery power ($/MW-day) ==")
    r["P"] = 0.29 * r.N
    t = r.groupby(["mech", "op"]).apply(lambda d: pd.Series(dict(
        N=d.N.iloc[0], G_perMW=d.G.mean() / d.P.iloc[0], flex_perMW=d.G_flex.mean() / d.P.iloc[0],
        viol_perMW=d.G_viol.mean() / d.P.iloc[0], from_rivals_perMW=d.gain_from_rivals.mean() / d.P.iloc[0])),
        include_groups=False)
    print(t.round(2).unstack("mech").to_string())

    print("\n== Marginal condition, interpretive (§8 of FORMULATION_v2): extra-discharge hours under PR-R1a ==")
    s = h[(h.mech == "PR-R1a") & ((h.dt - h.dt_L) > tol)]
    print(f"  n={len(s)}  binding {s.binding.mean():.2f}  mean price {s.p.mean():.1f}"
          f"  mean later-min price {s.later_min.mean():.1f}  mean request share {s.share_req.mean():.3f}")


if __name__ == "__main__":
    main()
