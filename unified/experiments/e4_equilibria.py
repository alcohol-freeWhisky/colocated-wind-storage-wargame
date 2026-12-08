"""E4 — compliant decentralized equilibria (Stage C), FORMULATION_v2 §8 E4.

Mechanisms NC, C0, C1, PR-R1a, PR-R2a; reserve fraction rho in {0, 0.2}; 60 days; three starts
(planner B0 dispatch, no-battery, wind-only). Robust (planned) compliance. NC uses a non-binding POI.
Outputs: results/e4_daily.csv (one row per mechanism x rho x day x start), results/e4_plans.npz
(equilibrium plans), stdout summary.
Run from repo root: python3 unified/experiments/e4_equilibria.py [--days 10]
"""
import argparse
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from core import make_system, solve_lp, load_data  # noqa: E402
from equilibrium import solve_equilibrium, starts, evaluate  # noqa: E402
from stats import boot_ci  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "results"
MECHS = ["NC", "C0", "C1", "PR-R1a", "PR-R2a"]
_ds = None


def init():
    global _ds
    _ds = load_data()


def system(rho, mech):
    return make_system(_ds.nameplate, rho, kfrac=10.0 if mech == "NC" else 0.6)


def metrics(W, p, S, plans, mech):
    o = evaluate(W, p, S, plans, mech)
    tol = 1e-6
    binding = o["x"].sum(1) >= S.KE - tol
    own = ((o["dt"] > tol) & (o["rt"] > tol))
    cross = o["dt"].sum(1) * (o["rt"].sum(1) > tol)
    return dict(J=o["J"], **{f"U{i+1}": o["U"][i] for i in range(S.n)},
                curt=o["rt"].sum(), dis=o["dt"].sum(), req_rejected=np.clip(o["q"] - o["xacc"], 0, None).sum(),
                fake_dis=(plans[1] - o["dt"]).sum(), binding_h=int(binding.sum()),
                own_overlap_h=int(own.sum()), dis_while_curtail=float(cross.sum()),
                dis_binding=float(o["dt"][binding].sum()),
                deficit=float(np.clip(S.B - o["s"][1:], 0, None).sum()),
                plan_deficit=float(np.clip(S.B - o["sp"][1:], 0, None).sum()))


def task(args):
    k, mech, rho, st = args
    W, p = _ds.W[k], _ds.p[k]
    S = system(rho, mech)
    t0 = time.time()
    st_plans = starts(W, p, make_system(_ds.nameplate, rho))[st]
    eq = solve_equilibrium(W, p, S, st_plans, mech)
    row = dict(day=str(_ds.days[k].date()), k=k, mech=mech, rho=rho, start=st, rounds=eq["rounds"],
               converged=eq["converged"], eps=eq["eps"], secs=time.time() - t0)
    row.update(metrics(W, p, S, eq["plans"], mech))
    S0 = make_system(_ds.nameplate, rho)
    T = W.shape[0]
    row["J_B0"] = solve_lp(W, p, S0, cap_tot=np.full(T, S0.KE))["J"]
    row["J_B1"] = solve_lp(W, p, S0, cap_ind=S0.KEi)["J"]
    row["J_NC"] = solve_lp(W, p, S0)["J"]
    return row, (k, mech, rho, st, np.stack(eq["plans"]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=60)
    ap.add_argument("--procs", type=int, default=9)
    a = ap.parse_args()
    tasks = [(k, m, rho, st) for k in range(a.days) for m in MECHS for rho in (0.0, 0.2)
             for st in ("planner", "nobattery", "windonly")]
    tasks.sort(key=lambda x: x[1].startswith("PR"), reverse=True)     # long tasks first
    t0 = time.time()
    with Pool(a.procs, initializer=init) as pool:
        out = pool.map(task, tasks, chunksize=1)
    rows = [o[0] for o in out]
    df = pd.DataFrame(rows).sort_values(["mech", "rho", "k", "start"])
    df.to_csv(OUT / "e4_daily.csv", index=False)
    plans = {f"{m}|{rho}|{st}|{k}": P for (k, m, rho, st, P) in (o[1] for o in out)}
    np.savez_compressed(OUT / "e4_plans.npz", **plans)
    report(df, time.time() - t0)


def report(df, secs):
    print(f"tasks={len(df)}  wall={secs/60:.1f} min  days={df.k.nunique()}")
    print("\n== Convergence and certificates ==")
    g = df.groupby(["mech", "rho"])
    print(g.agg(converged=("converged", "mean"), eps_max=("eps", "max"), rounds_mean=("rounds", "mean"),
                rounds_max=("rounds", "max"), secs_mean=("secs", "mean")).round(3).to_string())
    print("\n== Distinct equilibria across the three starts (|J difference| > $1 or > 0.01 MW plan difference) ==")
    for (m, rho), sub in g:
        spread = sub.groupby("k").J.agg(lambda s: s.max() - s.min())
        print(f"  {m:7s} rho={rho}: days with J spread > $1: {(spread > 1).sum()}/{len(spread)};"
              f" max spread ${spread.max():,.2f}")
    sel = df[df.start == "planner"].copy()
    print("\n== Welfare vs planners, selected equilibrium (planner start), $/day: mean [95% CI] / median ==")
    for rho in (0.0, 0.2):
        print(f" rho = {rho}")
        for m in MECHS:
            s = sel[(sel.mech == m) & (sel.rho == rho)].set_index("day")
            ref = s.J_NC if m == "NC" else s.J_B0
            gap = ref - s.J
            lo, hi = boot_ci(gap.to_numpy())
            name = "J^NC - J^L" if m == "NC" else "J^B0 - J^L"
            print(f"  {m:7s} J^L {s.J.mean():10,.1f}  {name} {gap.mean():9,.1f} [{lo:8,.1f}, {hi:8,.1f}]"
                  f"  median {gap.median():8,.1f}  ({100*gap.mean()/ref.mean():.2f} %)"
                  + (f"  | J^B1 - J^L {(s.J_B1 - s.J).mean():9,.2f}" if m in ("C0", "C1") else ""))
    print("\n== Mechanism diagnostics (selected equilibrium, per-day means) ==")
    cols = ["curt", "dis", "req_rejected", "fake_dis", "binding_h", "own_overlap_h", "dis_while_curtail",
            "dis_binding", "deficit", "plan_deficit"]
    print(sel.groupby(["rho", "mech"])[cols].mean().round(2).to_string())
    print("\n== Operator payoffs, rho = 0.2 (selected equilibrium, $/day mean) ==")
    us = [c for c in sel.columns if c.startswith("U")]
    print(sel[sel.rho == 0.2].groupby("mech")[us].mean().round(1).to_string())
    print("\n== Robustness: without 2025-04-07 (J^B0 - J^L mean, rho = 0.2) ==")
    for m in MECHS[1:]:
        s = sel[(sel.mech == m) & (sel.rho == 0.2) & (sel.day != "2025-04-07")]
        print(f"  {m:7s} {(s.J_B0 - s.J).mean():9,.1f}")


if __name__ == "__main__":
    main()
