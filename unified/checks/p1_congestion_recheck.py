"""Re-check of the E0 congestion claim (external review of 2026-12-04, item 2).

E0 classified an hour as congested when sum_i W_it > K^E (wind availability). The external
review notes that binding congestion is sum_i x_it = K^E (actual exports), and that the E0
script looked at hours with more *aggregate* discharge, not hours with individual deficits.
This script recomputes, at rho = 0.2, for the compliant P1 and the all-relaxed P1(I):
  - binding hours: sum_i q_it >= K^E - 1e-6 in the relaxed solution
  - deficit hours: some operator has s_{i,t+1} < B_i - 1e-6 (relaxed solution)
  - extra-discharge hours (as in E0) cross-tabulated with both congestion measures
  - Lemma check: in any P1 / P1(S) optimum, no hour has d_it > 0 and r_jt > 0 together.
Run from the repo root:  python3 unified/checks/p1_congestion_recheck.py
"""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
from p1_lp import solve_p1, load  # noqa: E402

ds = load(); D, T, N = ds.W.shape
Nm = ds.nameplate; P = 0.29 * Nm; E = 1.5 * P; K = 0.6 * Nm.sum(); H = 0.2 * P
tol = 1e-6
rows = dict(extra=0, extra_bind=0, extra_wsurplus=0, def_h=0, def_bind=0, def_wsurplus=0,
            bind_relax=0, bind_comp=0, wsurplus=0, overlap_dr=0.0, def_price=[], all_price=[])
for k in range(D):
    a = solve_p1(ds.W[k], ds.p[k], P, E, K, H)
    b = solve_p1(ds.W[k], ds.p[k], P, E, K, H, relax=tuple(range(N)))
    KE, B = b["KE"], b["B"]
    qb = ds.W[k].T - b["r"] - b["c"] + b["d"]; qa = ds.W[k].T - a["r"] - a["c"] + a["d"]
    bind_b = qb.sum(0) >= KE - tol; bind_a = qa.sum(0) >= KE - tol
    wsur = ds.W[k].sum(1) > KE + 1e-9
    extra = (b["d"].sum(0) - a["d"].sum(0)) > tol
    deficit = (b["s"] < B[:, None] - tol).any(0)          # s_{t+1} below floor, per hour t
    rows["extra"] += extra.sum(); rows["extra_bind"] += (extra & bind_b).sum()
    rows["extra_wsurplus"] += (extra & wsur).sum()
    rows["def_h"] += deficit.sum(); rows["def_bind"] += (deficit & bind_b).sum()
    rows["def_wsurplus"] += (deficit & wsur).sum()
    rows["bind_relax"] += bind_b.sum(); rows["bind_comp"] += bind_a.sum(); rows["wsurplus"] += wsur.sum()
    for s in (a, b):
        dis = (s["d"] > tol).any(0); cur = (s["r"] > tol).any(0)
        rows["overlap_dr"] = max(rows["overlap_dr"], float((dis & cur).sum()))
    rows["def_price"] += list(ds.p[k][deficit]); rows["all_price"] += list(ds.p[k])
n = D * T
print(f"rho=0.2, days={D}, hours={n}")
print(f"wind-surplus hours (sum W > K^E): {rows['wsurplus']}  ({rows['wsurplus']/n:.2f})")
print(f"binding hours (sum q = K^E): compliant {rows['bind_comp']} ({rows['bind_comp']/n:.2f}), "
      f"relaxed {rows['bind_relax']} ({rows['bind_relax']/n:.2f})")
print(f"extra-discharge hours: {rows['extra']}; of which binding {rows['extra_bind']}, "
      f"wind-surplus {rows['extra_wsurplus']}")
print(f"hours with an individual reserve deficit (relaxed): {rows['def_h']}; of which binding "
      f"{rows['def_bind']}, wind-surplus {rows['def_wsurplus']}; mean price {np.mean(rows['def_price']):.1f} "
      f"(all hours {np.mean(rows['all_price']):.1f})")
print(f"max over days of #hours with discharge and curtailment together: {rows['overlap_dr']:.0f}")
