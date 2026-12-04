"""Review checks for the unified formulation v0 (unified/FORMULATION_v0.md).

P1 (centralized, compliant) solved as an LP (no binaries) on the 60 Anchor days, plus the
planner-level relaxation P1(S) in which operators in S may go below the reserve floor B_i
(POI headroom K^E and power headroom d <= P - H stay enforced, as in the proposal).

Reports, per reserve fraction rho: congestion at K^E, J^SO, value released by relaxing the
floor for all operators / for each operator alone, simultaneous charge-discharge in the LP
solution, and when the extra (floor-violating) discharge happens.

Run from the repo root:  python3 unified/checks/p1_lp.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from scipy.optimize import linprog
from scipy.sparse import lil_matrix

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "Clean Start"))
from sim.data import load  # noqa: E402  (same data pipeline as Clean Start)

ETA, GAM, TAU = 0.922, 10.0, 1.0


def solve_p1(W, p, P, E, K, H, relax=()):
    """max sum_{i,t} p_t q_it - GAM d_it  s.t. physics, s_{t+1} >= B_i (i not in relax),
    s_T >= s_0, d <= P - H, sum_i q_it <= K - sum H.  W: (T,N). Returns dict of trajectories."""
    T, N = W.shape
    s0, B, KE = 0.5 * E, H * TAU / ETA, K - H.sum()
    ix = lambda k, i, t: (k * N + i) * T + t          # k: 0=c, 1=d, 2=r, 3=s_{t+1}
    nv = 4 * N * T
    cost, lb, ub = np.zeros(nv), np.zeros(nv), np.full(nv, np.inf)
    Aub, bub = lil_matrix((N * T + T, nv)), np.zeros(N * T + T)
    Aeq, beq = lil_matrix((N * T, nv)), np.zeros(N * T)
    row = 0
    for i in range(N):
        floor = 0.0 if i in relax else B[i]
        for t in range(T):
            cost[ix(0, i, t)], cost[ix(1, i, t)], cost[ix(2, i, t)] = p[t], -(p[t] - GAM), p[t]
            ub[ix(0, i, t)], ub[ix(1, i, t)] = P[i], P[i] - H[i]
            lb[ix(3, i, t)], ub[ix(3, i, t)] = floor, E[i]
            if t == T - 1:
                lb[ix(3, i, t)] = max(floor, s0[i])
            Aub[row, ix(0, i, t)] = Aub[row, ix(2, i, t)] = 1; bub[row] = W[t, i]; row += 1
            e = i * T + t
            Aeq[e, ix(3, i, t)], Aeq[e, ix(0, i, t)], Aeq[e, ix(1, i, t)] = 1, -ETA, 1 / ETA
            if t > 0:
                Aeq[e, ix(3, i, t - 1)] = -1
            else:
                beq[e] = s0[i]
    for t in range(T):
        for i in range(N):
            Aub[row, ix(0, i, t)] = Aub[row, ix(2, i, t)] = -1; Aub[row, ix(1, i, t)] = 1
        bub[row] = KE - W[t].sum(); row += 1
    res = linprog(cost, A_ub=Aub.tocsr(), b_ub=bub, A_eq=Aeq.tocsr(), b_eq=beq,
                  bounds=list(zip(lb, ub)), method="highs")
    assert res.status == 0, res.message
    c, d, r, s = res.x.reshape(4, N, T)
    q = W.T - r - c + d
    return dict(c=c, d=d, r=r, s=s, J=float((p[None] * q).sum() - GAM * d.sum()),
                deficit=float(np.clip(B[:, None] - s, 0, None).sum()), sim=float(np.minimum(c, d).max()),
                B=B, KE=KE)


def main():
    ds = load()
    D, T, N = ds.W.shape
    Nm = ds.nameplate; P = 0.29 * Nm; E = 1.5 * P; K = 0.6 * Nm.sum()
    print(f"days={D}  sumN={Nm.sum():.3f}  K={K:.3f}  sumP={P.sum():.3f}")
    print(f"P={np.round(P, 3)}  E={np.round(E, 3)}")
    J0 = None
    for rho in (0.0, 0.1, 0.2, 0.3):
        H = rho * P
        a = [solve_p1(ds.W[k], ds.p[k], P, E, K, H) for k in range(D)]
        b = [solve_p1(ds.W[k], ds.p[k], P, E, K, H, relax=tuple(range(N))) for k in range(D)]
        Jc, Jr = np.array([x["J"] for x in a]), np.array([x["J"] for x in b])
        J0 = Jc.mean() if rho == 0 else J0
        cong = int((ds.W.sum(-1) > a[0]["KE"] + 1e-9).sum())
        print(f"\nrho={rho}: K^E={a[0]['KE']:.2f}  B={np.round(a[0]['B'], 3)}")
        print(f"  hours with sum W > K^E: {cong}/{D*T}")
        print(f"  J_SO mean {Jc.mean():,.1f} $/day ; cost vs rho=0: {J0 - Jc.mean():,.1f} $/day"
              f" ; AS payment at $10/MW-h: {10*H.sum()*T:,.1f} $/day")
        print(f"  floor relaxed for all: +{(Jr-Jc).mean():,.1f} $/day mean, median {np.median(Jr-Jc):,.1f},"
              f" max {(Jr-Jc).max():,.1f}, days with gain>$1: {(Jr-Jc > 1).sum()}/{D};"
              f" deficit {np.mean([x['deficit'] for x in b]):.2f} MWh-h/day")
        print(f"  max_t,i min(c,d) over all LP solutions: {max(x['sim'] for x in a + b):.2e}")
        if rho == 0.2:
            G1 = []
            for i in range(N):
                Ji = np.array([solve_p1(ds.W[k], ds.p[k], P, E, K, H, relax=(i,))["J"] for k in range(D)])
                G1.append((Ji - Jc).mean())
                print(f"  relax op{i+1} only (N={Nm[i]:.1f} MW): +{G1[-1]:.1f} $/day ({G1[-1]/P[i]:.2f} $/day per MW of P)")
            print(f"  sum of single-operator gains {sum(G1):.1f} vs all-relaxed {(Jr-Jc).mean():.1f}")
            gain = Jr - Jc; pmax = ds.p.max(1)
            print(f"  corr(daily gain, daily max RT price) = {np.corrcoef(gain, pmax)[0,1]:.2f}")
            top = np.argsort(-gain)[:5]
            print("  top-5 days (date, gain $, max price):",
                  [(str(ds.days[k].date()), round(gain[k]), round(pmax[k])) for k in top])
            print(f"  share of total gain from top day: {gain[top[0]]/gain.sum():.2f}")
            KE = a[0]["KE"]; ep, ec, ap, ac = [], [], [], []
            for k in range(D):
                extra = (b[k]["d"].sum(0) - a[k]["d"].sum(0)) > 1e-6
                cg = ds.W[k].sum(1) > KE
                ep += list(ds.p[k][extra]); ec += list(cg[extra]); ap += list(ds.p[k]); ac += list(cg)
            print(f"  hours with extra discharge when floor relaxed: n={len(ep)}, mean price {np.mean(ep):.1f}"
                  f" (all hours {np.mean(ap):.1f}); share POI-congested {np.mean(ec):.2f} (all hours {np.mean(ac):.2f})")


if __name__ == "__main__":
    main()
