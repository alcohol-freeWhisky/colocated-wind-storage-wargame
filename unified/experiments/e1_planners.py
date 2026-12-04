"""E1 — centralized benchmarks (FORMULATION_v2 §2, §8 E1). Stage A (physical) and Stage B (contractual).

Planner configurations (labels avoid the P1-P4 game names):
  NC       non-binding connection, no reserve
  B0(r,S)  aggregate POI limit K^E = K - sum H, reserve fraction r, floors removed for operators in S
  B1(r,S)  contractual entitlements x_i <= K_i - H_i, K_i = K N_i / sum N, same S
S ranges over: none, each single operator, each pair, all (17 subsets) at r = 0.2; none/all at
r in {0, 0.1, 0.3}. Also K at 40 % / 80 % of nameplate for none (E8 capacity sensitivity).
Writes results/e1_daily.csv (one row per day x configuration) and prints the summary.
Run from repo root: python3 unified/experiments/e1_planners.py
"""
import itertools
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from core import make_system, solve_lp, load_data  # noqa: E402
from stats import boot_ci  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "results"
ds = load_data()
D, T, n = ds.W.shape
SUBSETS = [()] + [(i,) for i in range(n)] + list(itertools.combinations(range(n), 2)) + [tuple(range(n))]
lab = lambda S_: "none" if not S_ else ("all" if len(S_) == n else "+".join(str(i + 1) for i in S_))


def run(kind, rho, relax, kfrac=0.6):
    S = make_system(ds.nameplate, rho, kfrac=kfrac)
    floor = np.where(np.isin(np.arange(n), relax), 0.0, S.B)
    rows, checks = [], dict(own_overlap=0, cross_overlap=0, soc_res=0.0, poi=0.0, ent=0.0, sim=0.0)
    for k in range(D):
        W, p = ds.W[k], ds.p[k]
        kw = dict(floor=floor, duals=True)
        if kind == "NC":
            sol = solve_lp(W, p, S, **kw)
        elif kind == "B0":
            sol = solve_lp(W, p, S, cap_tot=np.full(T, S.KE), **kw)
        else:
            sol = solve_lp(W, p, S, cap_ind=S.KEi, **kw)
        c, d, r, s, q = sol["c"], sol["d"], sol["r"], sol["s"], sol["q"]
        tol = 1e-6
        dis, cur = d > tol, r > tol
        checks["own_overlap"] += int((dis & cur).sum())
        checks["cross_overlap"] += int((dis.any(1) & cur.any(1)).sum())
        sprev = np.vstack([S.s0, s[:-1]])
        checks["soc_res"] = max(checks["soc_res"], np.abs(s - sprev - S.eta * c + d / S.eta).max())
        checks["sim"] = max(checks["sim"], np.minimum(c, d).max())
        if kind != "NC":
            checks["poi"] = max(checks["poi"], (q.sum(1) - S.KE).max())
        if kind == "B1":
            checks["ent"] = max(checks["ent"], (q - S.KEi).max())
        binding = q.sum(1) >= S.KE - tol
        deficit = np.clip(S.B - s, 0, None)
        rows.append(dict(kind=kind, rho=rho, kfrac=kfrac, S=lab(relax), day=str(ds.days[k].date()), J=sol["J"],
                         curt=r.sum(), dis=d.sum(), binding_h=int(binding.sum()),
                         wsurplus_h=int((W.sum(1) > S.KE).sum()),
                         deficit=deficit.sum(), deficit_h=int((deficit > tol).any(1).sum()),
                         dual_poi=sol["dual_poi"].sum(), dual_ent=sol["dual_ent"].sum(),
                         dual_floor=sol["dual_floor"].sum(), dual_Pd=sol["dual_Pd"].sum(),
                         dual_E=sol["dual_E"].sum(), maxprice=p.max(),
                         poi_dual_h=int((sol["dual_poi"] > 1e-6).sum()),
                         ent_dual_h=int((sol["dual_ent"] > 1e-6).any(1).sum()),
                         floor_dual_h=int((sol["dual_floor"] > 1e-6).any(1).sum())))
    return rows, checks


def main():
    rows, chk = [], {}
    cfgs = [("NC", 0.0, (), 0.6)]
    for rho in (0.0, 0.1, 0.2, 0.3):
        for kind in ("B0", "B1"):
            for S_ in (SUBSETS if rho == 0.2 else [(), tuple(range(n))] if rho > 0 else [()]):
                cfgs.append((kind, rho, S_, 0.6))
    for kf in (0.4, 0.8):
        for kind in ("B0", "B1"):
            for rho in (0.0, 0.2):
                cfgs.append((kind, rho, (), kf))
    for kind, rho, S_, kf in cfgs:
        r, c = run(kind, rho, S_, kf)
        rows += r; chk[(kind, rho, lab(S_), kf)] = c
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "e1_daily.csv", index=False)
    g = lambda kind, rho, S_="none", kf=0.6: df[(df.kind == kind) & (df.rho == rho) & (df.S == S_)
                                                 & (df.kfrac == kf)].set_index("day")["J"]

    print(f"days={D}  configurations={len(cfgs)}  LPs={len(cfgs)*D}")
    print("\n== Checks (max over days) ==")
    worst = {k: max(v[k] for v in chk.values()) for k in next(iter(chk.values()))}
    print("  " + "  ".join(f"{k}={v:.2e}" if isinstance(v, float) else f"{k}={v}" for k, v in worst.items()))
    for kind in ("B0", "B1"):
        ov = sum(v["own_overlap"] for k, v in chk.items() if k[0] == kind)
        cr = sum(v["cross_overlap"] for k, v in chk.items() if k[0] == kind)
        print(f"  {kind}: hours with own discharge+own curtailment = {ov};"
              f" hours with discharge by one and curtailment by another = {cr}")
    # inclusion checks
    inc = []
    inc.append(("NC >= B0(0)", (g("NC", 0.0) - g("B0", 0.0) >= -1e-6).all()))
    for rho in (0.1, 0.2, 0.3):
        inc.append((f"B0(0) >= B0({rho})", (g("B0", 0.0) - g("B0", rho) >= -1e-6).all()))
        inc.append((f"B0({rho}) >= B1({rho})", (g("B0", rho) - g("B1", rho) >= -1e-6).all()))
        inc.append((f"B0({rho},all) >= B0({rho})", (g("B0", rho, "all") - g("B0", rho) >= -1e-6).all()))
    for kind in ("B0", "B1"):
        okk = True
        for S_ in SUBSETS[1:]:
            for sub in [()] + [(i,) for i in S_]:
                if len(sub) < len(S_):
                    okk &= bool((g(kind, 0.2, lab(S_)) - g(kind, 0.2, lab(sub)) >= -1e-6).all())
        inc.append((f"{kind}(0.2,S) monotone in S", okk))
    for name, ok in inc:
        print(f"  [{'PASS' if ok else 'FAIL'}] {name}")

    print("\n== Stage A/B decomposition, $/day: mean [95% block-bootstrap CI] / median ==")

    def rep(name, s):
        lo, hi = boot_ci(s.to_numpy())
        print(f"  {name:58s} {s.mean():10,.1f} [{lo:9,.1f}, {hi:9,.1f}]  median {s.median():9,.1f}")
    rep("J NC (no POI limit, no reserve)", g("NC", 0.0))
    rep("J B0(0)", g("B0", 0.0)); rep("J B0(0.2)", g("B0", 0.2)); rep("J B1(0)", g("B1", 0.0)); rep("J B1(0.2)", g("B1", 0.2))
    rep("cost of shared physical capacity NC - B0(0)", g("NC", 0.0) - g("B0", 0.0))
    for rho in (0.1, 0.2, 0.3):
        rep(f"reserve opportunity cost B0(0) - B0({rho})", g("B0", 0.0) - g("B0", rho))
    rep("contractual cost, no reserve B0(0) - B1(0)", g("B0", 0.0) - g("B1", 0.0))
    for rho in (0.1, 0.2, 0.3):
        rep(f"contractual cost B0({rho}) - B1({rho})", g("B0", rho) - g("B1", rho))
        rep(f"released energy B0({rho},all) - B0({rho})", g("B0", rho, "all") - g("B0", rho))
        rep(f"released energy B1({rho},all) - B1({rho})", g("B1", rho, "all") - g("B1", rho))
    for kf in (0.4, 0.8):
        rep(f"K={kf:.0%}: contractual cost B0(0.2) - B1(0.2)", g("B0", 0.2, kf=kf) - g("B1", 0.2, kf=kf))
        rep(f"K={kf:.0%}: reserve cost B0(0) - B0(0.2)", g("B0", 0.0, kf=kf) - g("B0", 0.2, kf=kf))

    print("\n== Released reserve energy by subset, rho = 0.2 ($/day mean) ==")
    print(f"  {'S':6s} {'B0':>8s} {'B1':>8s}")
    for S_ in SUBSETS[1:]:
        print(f"  {lab(S_):6s} {(g('B0',0.2,lab(S_))-g('B0',0.2)).mean():8.1f} {(g('B1',0.2,lab(S_))-g('B1',0.2)).mean():8.1f}")
    print("\n== Planner pairwise interaction Gamma^SO_ij = J(ij) - J(i) - J(j) + J(none), rho = 0.2 ($/day mean) ==")
    for kind in ("B0", "B1"):
        vals = []
        for i, j in itertools.combinations(range(n), 2):
            G = g(kind, 0.2, f"{i+1}+{j+1}") - g(kind, 0.2, str(i + 1)) - g(kind, 0.2, str(j + 1)) + g(kind, 0.2)
            vals.append(f"{i+1}{j+1}:{G.mean():+.2f}")
        print(f"  {kind}: " + "  ".join(vals))
    print("\n== Shadow prices and binding constraints, rho = 0.2, S = none (per day means) ==")
    for kind in ("B0", "B1"):
        sub = df[(df.kind == kind) & (df.rho == 0.2) & (df.S == "none") & (df.kfrac == 0.6)]
        print(f"  {kind}: binding-POI hours {sub.binding_h.mean():.1f}/24 (wind-surplus {sub.wsurplus_h.mean():.1f});"
              f" POI-dual hours {sub.poi_dual_h.mean():.1f}; entitlement-dual hours {sub.ent_dual_h.mean():.1f};"
              f" floor-dual hours {sub.floor_dual_h.mean():.1f}")
        print(f"       sum of duals ($/MW or $/MWh, summed over hours): POI {sub.dual_poi.mean():,.1f}"
              f"  entitlements {sub.dual_ent.mean():,.1f}  floor {sub.dual_floor.mean():,.1f}"
              f"  discharge headroom {sub.dual_Pd.mean():,.1f}  energy cap {sub.dual_E.mean():,.1f}")
        print(f"       curtailment {sub.curt.mean():,.1f} MWh/day, discharge {sub.dis.mean():,.1f} MWh/day")
    print("\n== Heavy tail: released energy B0(0.2,all) - B0(0.2) without 2025-04-07 ==")
    x = g("B0", 0.2, "all") - g("B0", 0.2)
    print(f"  with: {x.mean():.1f}  without: {x.drop('2025-04-07').mean():.1f}  share of top day {x.max()/x.sum():.2f}")


if __name__ == "__main__":
    main()
