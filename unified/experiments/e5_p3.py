"""E5 — one potential violator (Stage D, P3), FORMULATION_v2 §8 E5.

For each mechanism (C0, C1, PR-R1a, PR-R2a; NC as control), rho (0.2 primary; 0.1, 0.3 as E8
sensitivity with --rhos), day and operator k, against the selected compliant equilibrium a^L (planner
start, from E4 for rho = 0.2 or recomputed otherwise):
  V^robust, V^actual, V^relaxed  (certified; exact LPs for NC/C0/C1 where V^actual = V^robust)
  G_flex = V^actual - V^robust,  G_viol = V^relaxed - V^actual,  G = V^relaxed - U_k(a^L)
  deviation profile = relaxed best response: J^D, rivals' payoff change, reserve deficit D_k, F_k,
  max unavailable reserve MW, payoff under an informed controller that enforces the floor,
  gain decomposition (system energy value / capacity taken from rivals / degradation),
  matched planner decomposition J^D - J^B0(none) = [J^B0({k}) - J^B0(none)] - [J^B0({k}) - J^D].
  P3-eq: all operators re-optimize with k's floor removed (new equilibrium from a^L).
Outputs: results/e5_rows.csv, results/e5_hours.csv (deviator hour-level data for E7), stdout summary.
Run from repo root: python3 unified/experiments/e5_p3.py [--rhos 0.2]
"""
import argparse
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from core import make_system, solve_lp, load_data, br_pr, realize  # noqa: E402
from equilibrium import solve_equilibrium, starts, evaluate, best_response, MECH  # noqa: E402
from stats import boot_ci  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "results"
MECHS = ["NC", "C0", "C1", "PR-R1a", "PR-R2a"]
_ds = None; _plans = None


def init():
    global _ds, _plans
    _ds = load_data()
    f = OUT / "e4_plans.npz"
    _plans = dict(np.load(f)) if f.exists() else {}


def values(k_op, W, p, S, aL, mech, tol=0.1):
    """(V_robust, V_actual, V_relaxed) as dicts with LB, UB, plan."""
    alloc, rule = MECH[mech]
    c, d, r = aL
    out = {}
    if alloc in ("NC", "C0", "C1"):
        pr, vr, _, _ = best_response(k_op, W, p, S, aL, mech, floor_on=True)
        px, vx, _, _ = best_response(k_op, W, p, S, aL, mech, floor_on=False)
        out["robust"] = dict(LB=vr, UB=vr, plan=pr); out["actual"] = dict(LB=vr, UB=vr, plan=pr)
        out["relaxed"] = dict(LB=vx, UB=vx, plan=px)
        return out
    seed = [(c[:, k_op], d[:, k_op], r[:, k_op])]
    for mode in ("robust", "actual", "relaxed"):
        b = br_pr(k_op, W, p, S, aL, rule=rule, mode=mode, tol=tol, seeds=seed)
        out[mode] = b
        seed = seed + [b["plan"]]
    return out


def task(args):
    k, mech, rho = args
    W, p = _ds.W[k], _ds.p[k]
    T, n = W.shape
    S = make_system(_ds.nameplate, rho, kfrac=10.0 if mech == "NC" else 0.6)
    S0 = make_system(_ds.nameplate, rho)
    key = f"{mech}|{rho}|planner|{k}"
    if key in _plans:
        aL = tuple(_plans[key])
    else:
        aL = solve_equilibrium(W, p, S, starts(W, p, S0)["planner"], mech)["plans"]
    aL = tuple(np.array(a) for a in aL)
    base = evaluate(W, p, S, aL, mech)
    capt = None if mech == "NC" else np.full(T, S0.KE)
    JB0 = solve_lp(W, p, S0 if mech != "NC" else S, cap_tot=capt)["J"]
    JB1 = solve_lp(W, p, S0, cap_ind=S0.KEi)["J"]
    rows, hours = [], []
    for kk in range(n):
        t0 = time.time()
        V = values(kk, W, p, S, aL, mech)
        dev = [a.copy() for a in aL]
        for a, b in zip(dev, V["relaxed"]["plan"]):
            a[:, kk] = b
        o = evaluate(W, p, S, dev, mech)
        oe = realize(W, p, S, *dev, alloc=MECH[mech][0], rule=MECH[mech][1], enforce=True)
        v = np.clip(S.B[kk] - o["s"][1:, kk], 0, None)
        dU = o["U"] - base["U"]
        dX = o["x"].sum(1) - base["x"].sum(1)
        dxr = (o["x"] - base["x"]).sum(1) - (o["x"][:, kk] - base["x"][:, kk])
        fl = np.where(np.arange(n) == kk, 0.0, S0.B)
        JB0k = solve_lp(W, p, S0 if mech != "NC" else S, cap_tot=capt, floor=fl)["J"]
        JB1k = solve_lp(W, p, S0, cap_ind=S0.KEi, floor=fl)["J"]
        # P3-eq: everyone re-optimizes, k may violate
        eq = solve_equilibrium(W, p, S, aL, mech, floor_off=(kk,))
        oq = evaluate(W, p, S, eq["plans"], mech)
        rows.append(dict(
            day=str(_ds.days[k].date()), k=k, mech=mech, rho=rho, op=kk + 1, N=S.N[kk],
            U_L=base["U"][kk], J_L=base["J"], J_B0=JB0, J_B1=JB1, J_B0k=JB0k, J_B1k=JB1k,
            V_rob=V["robust"]["LB"], V_act=V["actual"]["LB"], V_rel=V["relaxed"]["LB"],
            UB_rob=V["robust"]["UB"], UB_act=V["actual"]["UB"], UB_rel=V["relaxed"]["UB"],
            J_D=o["J"], dU_rivals=dU.sum() - dU[kk], deficit=v.sum(), F=int((v > 1e-6).sum()),
            dH_max=S.eta * v.max() / 1.0, U_enforced=oe["U"][kk],
            gain_sysenergy=float((p * dX).sum()), gain_from_rivals=float(-(p * dxr).sum()),
            gain_degradation=float(-S.gam * (o["dt"][:, kk] - base["dt"][:, kk]).sum()),
            eq_conv=eq["converged"], eq_eps=eq["eps"], U_k_eq=oq["U"][kk], J_eq=oq["J"],
            deficit_eq=float(np.clip(S.B[kk] - oq["s"][1:, kk], 0, None).sum()),
            secs=time.time() - t0))
        binding = o["x"].sum(1) >= S.KE - 1e-6
        later_min = np.array([p[t + 1:].min() if t < T - 1 else np.nan for t in range(T)])
        for t in range(T):
            hours.append(dict(day=rows[-1]["day"], mech=mech, rho=rho, op=kk + 1, t=t, p=p[t], v=v[t],
                              s=o["s"][t + 1, kk], B=S.B[kk], dt=o["dt"][t, kk], dt_L=base["dt"][t, kk],
                              x=o["x"][t, kk], x_L=base["x"][t, kk], binding=bool(binding[t]),
                              binding_L=bool(base["x"][t].sum() >= S.KE - 1e-6), later_min=later_min[t],
                              share_req=o["q"][t, kk] / max(o["q"][t].sum(), 1e-9), W=W[t, kk],
                              curt_sys=o["rt"][t].sum()))
    return rows, hours


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rhos", type=float, nargs="+", default=[0.2])
    ap.add_argument("--days", type=int, default=60)
    ap.add_argument("--tag", default="")
    a = ap.parse_args()
    tasks = [(k, m, rho) for rho in a.rhos for m in MECHS for k in range(a.days)]
    tasks.sort(key=lambda x: x[1].startswith("PR"), reverse=True)
    t0 = time.time()
    with Pool(9, initializer=init) as pool:
        out = pool.map(task, tasks, chunksize=1)
    df = pd.DataFrame([r for o in out for r in o[0]])
    hr = pd.DataFrame([h for o in out for h in o[1]])
    df.to_csv(OUT / f"e5_rows{a.tag}.csv", index=False)
    hr.to_csv(OUT / f"e5_hours{a.tag}.csv", index=False)
    report(df, time.time() - t0)


def report(df, secs):
    df = df.copy()
    df["G"] = df.V_rel - df.U_L
    df["G_flex"] = df.V_act - df.V_rob
    df["G_viol"] = df.V_rel - df.V_act
    df["resid"] = df.V_rob - df.U_L
    df["G_eq"] = df.U_k_eq - df.U_L
    print(f"rows={len(df)} wall={secs/60:.1f} min")
    print("\n== Certification: max (UB - LB) per mode, and max (V_rob - U_L) (should be <= eps of a^L) ==")
    print(df.assign(g1=df.UB_rob - df.V_rob, g2=df.UB_act - df.V_act, g3=df.UB_rel - df.V_rel)
          .groupby(["rho", "mech"])[["g1", "g2", "g3", "resid"]].max().round(3).to_string())
    for rho, dr in df.groupby("rho"):
        print(f"\n######## rho = {rho} ########")
        print("\n== Private gains per operator-day ($): mean over days [95% CI of G]; G = G_flex + G_viol (+resid) ==")
        for m in MECHS:
            s = dr[dr.mech == m]
            line = []
            for op, so in s.groupby("op"):
                lo, hi = boot_ci(so.G.to_numpy())
                line.append(f"op{op}: G {so.G.mean():7.1f} [{lo:6.1f},{hi:6.1f}] flex {so.G_flex.mean():6.1f}"
                            f" viol {so.G_viol.mean():6.1f}")
            print(f"  {m:7s} " + "\n          ".join(line))
        print("\n== Totals over operators ($/day, mean): G, G_flex, G_viol, planner released value B0({k}) - B0(none) ==")
        t = dr.assign(rel_B0=dr.J_B0k - dr.J_B0, rel_B1=dr.J_B1k - dr.J_B1).groupby("mech")[
            ["G", "G_flex", "G_viol", "rel_B0", "rel_B1", "G_eq"]].sum() / dr.k.nunique()
        print(t.round(1).to_string())
        print("\n== Who gains and who pays (sum over operators k of single-deviator outcomes, $/day mean) ==")
        w = dr.groupby("mech")[["G", "dU_rivals", "gain_sysenergy", "gain_from_rivals", "gain_degradation"]].sum() / dr.k.nunique()
        w["dJ = J^D - J^L"] = (dr.J_D - dr.J_L).groupby(dr.mech).sum() / dr.k.nunique()
        print(w.round(1).to_string())
        print("\n== Violation size (per operator-day means over all k): deficit MWh-h, hours below floor, max unavailable MW ==")
        print(dr.groupby("mech")[["deficit", "F", "dH_max", "deficit_eq"]].mean().round(3).to_string())
        print("\n== Matched planner decomposition, mean per operator-day ($): J^D - J^ref(none) = released - coordination loss ==")
        print("   (ref = B1 contractual planner for C0, B0 aggregate planner otherwise; NC uses the uncapped planner)")
        is0 = dr.mech == "C0"
        ref, refk = dr.J_B0.where(~is0, dr.J_B1), dr.J_B0k.where(~is0, dr.J_B1k)
        dec = dr.assign(lhs=dr.J_D - ref, released=refk - ref, coord=refk - dr.J_D)
        print(dec.groupby("mech")[["lhs", "released", "coord"]].mean().round(2).to_string())
        print("  check: min coordination loss over rows (must be >= -1e-6):", f"{(refk - dr.J_D).min():.6f}")
        print("\n== Informed controller that enforces the floor: deviator payoff vs V_robust (mean $/op-day) ==")
        print(dr.assign(enf_minus_rob=dr.U_enforced - dr.V_rob).groupby("mech").enf_minus_rob
              .agg(["mean", "max"]).round(2).to_string())
        print("\n== Re-equilibration (P3-eq): k's gain after all re-optimize vs unilateral G (sum over k, $/day) ==")
        print((dr.groupby("mech")[["G", "G_eq"]].sum() / dr.k.nunique()).round(1).to_string(),
              f"\n  converged share {dr.eq_conv.mean():.3f}, max eps {dr.eq_eps.max():.3f}")
        print("\n== Without 2025-04-07: total G_viol ($/day) ==")
        s = dr[dr.day != "2025-04-07"]
        print((s.groupby("mech").G_viol.sum() / s.k.nunique()).round(1).to_string())


if __name__ == "__main__":
    main()
