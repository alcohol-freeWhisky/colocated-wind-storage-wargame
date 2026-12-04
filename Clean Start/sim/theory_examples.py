"""Worked examples for each theory result (spec Section 9), computed with the real engine.

Toy site (spec hand example): two owners, N = (10, 5), K = 9, capacity shares kappa = (6, 3), lam = 30,
one hour, no batteries unless stated. Every number printed here is an engine output, and
tests/test_engine.py asserts the key ones.

Also: closed-form checks on the real data (S0 payment, paper congestion hours, headroom baseline).

Run from "Clean Start":  ../.venv/bin/python -m sim.theory_examples
"""
from __future__ import annotations

import numpy as np

from .engine import DayInputs, payoff, simulate
from .params import Params

TOY = Params(nameplate=np.array([10.0, 5.0]), K=9.0, P=np.zeros(2), E=np.zeros(2), s0_frac=0.0,
             lam=30.0, terminal_value=False, tau=0.0)
HIDE = np.array([[False, False]])


def one_hour(W, ell, p, prm, mu=None, What=None, Wex=None, pbar=0.0):
    """Payoffs (2,) and the engine output for one hour."""
    a = lambda x: np.asarray(x, float)[None, None]
    W = a(W)
    inp = DayInputs(W=W, mu=W if mu is None else a(mu), What=W if What is None else a(What),
                    Wex=(W if mu is None else a(mu)) if Wex is None else a(Wex),
                    p=np.array([[float(p)]]), dis_ok=np.array([[False]]), pbar=np.array([pbar]))
    u, o = payoff(inp, a(ell), HIDE, prm)
    return u[0], {k: (v[0, 0] if v.ndim == 3 else v[0]) for k, v in o.items() if isinstance(v, np.ndarray)}


def show(title, rows):
    print(f"\n{title}")
    for r in rows:
        print("  " + " | ".join(f"{k}={v:.3f}" if isinstance(v, float) else f"{k}={v}" for k, v in r.items()))


def examples() -> dict:
    ex = {}
    # E1 (P1) S0: owner 2 inflates 4 -> 6 in a congested hour (W = mu = (8,4), p = 40).
    for rule in ["C", "R"]:
        prm = TOY.with_(rule=rule, settlement="S0")
        u0, _ = one_hour([8, 4], [8, 4], 40, prm)
        u1, o1 = one_hour([8, 4], [8, 6], 40, prm)
        ex[f"E1_{rule}"] = u1[1] - u0[1]
        show(f"E1 P1 S0/{rule}: owner 2 reports 6 instead of 4",
             [{"gain": u1[1] - u0[1], "k2": o1["k"][1], "v2": o1["v"][1], "pay2": o1["T"][1]}])
    # Marginal at honest reports under R: a = K S / L^2 = 9*8/144 = 0.5 -> lam(1-a) + p a = 35 $/MWh.
    prm = TOY.with_(rule="R", settlement="S0")
    h = 1e-4
    ex["E1_R_marginal"] = (one_hour([8, 4], [8, 4 + h], 40, prm)[0][1] - one_hour([8, 4], [8, 4], 40, prm)[0][1]) / h

    # E2 S0 saturation: both report nameplate (L = 15) with W = (2,1): no physical congestion.
    for rule in ["C", "R"]:
        _, o = one_hour([2, 1], [10, 5], 40, TOY.with_(rule=rule, settlement="S0"))
        ex[f"E2_{rule}_paid"] = o["T"].sum()
        show(f"E2 S0/{rule}: both report nameplate, real wind (2,1)",
             [{"paid": o["T"].sum(), "lam(L-K)": 30.0 * (15 - 9), "curtailed": o["r"].sum()}])

    # E3 (P2) S2 in a congested hour: owner 2 inflates 4 -> 6.
    for rule, p in [("C", 40), ("R", 40), ("R", 20)]:
        prm = TOY.with_(rule=rule, settlement="S2")
        g = one_hour([8, 4], [8, 6], p, prm)[0][1] - one_hour([8, 4], [8, 4], p, prm)[0][1]
        ex[f"E3_{rule}_p{p}"] = g
        show(f"E3 P2 S2/{rule}, p={p}: owner 2 reports 6 instead of 4", [{"gain": g}])

    # E4 (P2 trigger channel) C/S2: W = mu = (4,4), total 8 < K = 9 (no physical congestion), p = 10.
    prm = TOY.with_(rule="C", settlement="S2")
    u0, o0 = one_hour([4, 4], [4, 4], 10, prm)
    u1, o1 = one_hour([4, 4], [4, 5.5], 10, prm)
    ex["E4_gain"], ex["E4_paid"], ex["E4_curtailed"] = u1[1] - u0[1], o1["T"][1], o1["r"].sum()
    show("E4 trigger channel C/S2, p=10: owner 2 reports 5.5 instead of 4 (wind 8 < K)",
         [{"congested": bool(o1["cong"][0]), "curtailed": o1["r"].sum(), "paid": o1["T"][1], "gain": u1[1] - u0[1]}])

    # E5 (P2 cap channel) C/S2: owner 2 under-forecasts (mu2 = 4, W2 = 5), p = 40.
    u0, o0 = one_hour([8, 5], [8, 4], 40, prm, mu=[8, 4])
    u1, o1 = one_hour([8, 5], [8, 5], 40, prm, mu=[8, 4])
    ex["E5_paid_honest"], ex["E5_lost"], ex["E5_gain"] = o0["T"][1], o0["r"][1], u1[1] - u0[1]
    show("E5 cap channel C/S2: W2=5, honest report 4 (under-forecast)",
         [{"lost2": o0["r"][1], "paid_honest": o0["T"][1], "paid_if_report_5": o1["T"][1], "gain": u1[1] - u0[1]}])

    # E6 (P2 charging channel) as E4, owner 2 has an empty battery (P=2, E=4); stored MWh valued at
    # (pbar - wear) eta_c eta_d with pbar = 50: V_s = 40 * 0.922^2 = 34.0.
    prmb = TOY.with_(rule="C", settlement="S2", P=np.array([0.0, 2.0]), E=np.array([0.0, 4.0]),
                     terminal_value=True)
    u0, _ = one_hour([4, 4], [4, 4], 10, prmb, pbar=50.0)
    u1, o1 = one_hour([4, 4], [4, 5.5], 10, prmb, pbar=50.0)
    ex["E6_gain"], ex["E6_charged"] = u1[1] - u0[1], o1["c"][1]
    show("E6 charging channel C/S2, p=10, battery: owner 2 reports 5.5 (wind 8 < K)",
         [{"charged": o1["c"][1], "paid": o1["T"][1], "gain": u1[1] - u0[1]}])

    # E7 (P2c) C/S2c, W = mu = What = (8,4), p = 10 < lam: deflation, and role split.
    prm = TOY.with_(rule="C", settlement="S2c")
    rows = []
    for ell in [(8, 4), (8, 2), (8, 0), (10, 0)]:
        u, o = one_hour([8, 4], list(ell), 10, prm)
        rows.append({"reports": str(ell), "congested": bool(o["cong"][0]), "u1": u[0], "u2": u[1],
                     "v2": o["v"][1], "paid2": o["T"][1], "site_export": o["x"].sum()})
        ex[f"E7_{ell}"] = (u[0], u[1], o["x"].sum(), bool(o["cong"][0]))
    show("E7 P2c C/S2c, p=10: owner 2 under-reports; owner 1 holds the trigger", rows)

    # E8 Variant I (reports irrelevant; operator forecast Wex = mu).
    prm = TOY.with_(rule="C", settlement="S2", variant_I=True)
    us = [one_hour([8, 5], [8, l2], 40, prm, mu=[8, 4])[0][1] for l2 in [0, 2, 4, 5, 10]]
    _, o = one_hour([8, 5], [8, 4], 40, prm, mu=[8, 4])
    ex["E8_spread"], ex["E8a_paid"], ex["E8a_lost"] = max(us) - min(us), o["T"][1], o["r"][1]
    _, o = one_hour([6, 4], [5, 3], 40, prm, mu=[5, 3])
    ex["E8b_unpaid"] = o["r"].sum() - o["T"].sum() / 30
    show("E8 Variant I", [{"payoff_spread_over_reports": max(us) - min(us)},
                          {"a) under-forecast: lost2": ex["E8a_lost"], "paid2": ex["E8a_paid"]},
                          {"b) mu=(5,3) W=(6,4): congested": bool(o["cong"][0]), "curtailed": o["r"].sum(),
                           "paid": o["T"].sum()}])

    # E9 (P3) C/S1, one MWh beyond tau (tau = 0 here), alpha = 0.2.
    rows = []
    for z in [1.0, 0.5]:
        for fm in [3, 4, 5]:
            prm = TOY.with_(rule="C", settlement="S1", f=fm * 30.0, z=z)
            g = one_hour([8, 4], [8, 5], 40, prm)[0][1] - one_hour([8, 4], [8, 4], 40, prm)[0][1]
            ex[f"E9_z{z}_f{fm}"] = g
            rows.append({"z": z, "f/lam": fm, "expected gain per MWh": g, "f*/lam": 1 / (0.2 * z) - 1})
    show("E9 P3 deterrence C/S1 (alpha = 0.2)", rows)

    # E10 (P3 under R) f = 3 lam: deterrence depends on the price (a = 0.5 at honest reports).
    rows = []
    for p in [40, -20]:
        prm = TOY.with_(rule="R", settlement="S1", f=90.0)
        g = (one_hour([8, 4], [8, 4 + h], p, prm)[0][1] - one_hour([8, 4], [8, 4], p, prm)[0][1]) / h
        ex[f"E10_p{p}"] = g
        rows.append({"p": p, "marginal": g, "theory": 30 + (p - 30) * 0.5 - 0.2 * (30 + 90)})
    show("E10 P3 under R/S1, f = 3 lam", rows)
    return ex


def real_data_checks():
    from . import equilibrium as eqm
    from .run_step4 import bias_table, setup
    base, _, _, bte, te = setup()
    H, D = te.W.shape[1], te.W.shape[0]
    capv = base.nameplate + base.P
    # R1: all owners at cap -> every hour congested and total v = L - K under both R and C.
    pred = base.lam * H * (capv.sum() - base.K)
    sims = {}
    for rule in ["R", "C"]:
        prm = base.with_(rule=rule, settlement="S0")
        o = simulate(te, np.broadcast_to(capv, te.W.shape).copy(), np.zeros((D, base.N), bool), prm)
        sims[rule] = o["T"].sum((1, 2)).mean()
    print(f"\nR1 S0 all-cap payment: closed form lam*24*(sum(N+P)-K) = {pred:,.1f}; "
          f"simulated R {sims['R']:,.1f}, C {sims['C']:,.1f} $/day")
    # R2: paper congestion when every hour is triggered = 24 - physical congestion hours.
    phys = (te.W.sum(-1) > base.K).sum(1).mean()
    print(f"R2 paper congestion if all hours triggered = 24 - {phys:.2f} = {24 - phys:.2f} h/day")
    # R3: headroom. Cap bias (N+P-mu)/N by bin, and the uniform-play baseline over the 7 options.
    m, _ = bias_table(eqm.option_reports(te, base), te.mu, bte, base.nameplate)
    icap = eqm.BETAS.index("cap")
    print("R3 cap bias by bin (low/mid/high):", m[icap].mean(0).round(2),
          "| uniform-play baseline:", m.mean(0).mean(0).round(2))
    return pred, sims, phys, m[icap].mean(0), m.mean(0).mean(0)


if __name__ == "__main__":
    examples()
    real_data_checks()
