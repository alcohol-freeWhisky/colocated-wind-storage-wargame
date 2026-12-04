"""E3 — validation of individual best responses (FORMULATION_v2 §5, §8 E3).

A. Closed-form instances (one or two operators, 1-2 hours).
B. Randomized two-operator instances, T in {1, 2, 3}: certified PR best response (LB, UB) vs exhaustive
   grid search over plans, for rules R1/R2 and modes robust/actual/relaxed. Pass criteria:
   grid optimum <= UB + 1e-6 (the upper bound is valid), LB >= grid optimum - tol (the incumbent is at
   least as good as the grid), UB - LB <= tol (certified), LB(robust) <= UB(actual), LB(actual) <= UB(relaxed).
C. Real days: exact LP best response under NC / C0 / C1 equals the generic certified solver in all three
   modes (checks the theorem V^actual = V^robust under NC/C0/C1); sum of independent C0 best responses
   equals the contractual planner B1 (H1); with a non-binding POI the PR best response equals the
   single-operator LP.
Run from repo root: python3 unified/experiments/e3_br_validation.py
"""
import itertools
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from core import System, make_system, solve_lp, br_pr, br_lp, realize, load_data, _f_pr  # noqa: E402

rng = np.random.default_rng(7)
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(f"  [{'PASS' if ok else 'FAIL'}] {name} {detail}")


def sys1(P=5.0, E=8.0, H=2.0, eta=1.0, K=1e3, N=10.0):
    return System(N=np.array([N]), P=np.array([P]), E=np.array([E]), H=np.array([H]), K=K, rho=H / P, eta=eta)


def zero_plans(T, n):
    z = np.zeros((T, n))
    return z, z.copy(), z.copy()


# ----------------------------------------------------------------------------------------- A
def part_a():
    print("== A. Closed-form instances ==")
    for eta, expect in ((1.0, 70.0), (0.922, None)):
        S = sys1(eta=eta)
        W = np.array([[0.0], [10.0]]); p = np.array([100.0, 20.0])
        rb = br_pr(0, W, p, S, zero_plans(2, 1), alloc="C0" if False else "PR", mode="robust", tol=1e-6)
        rx = br_pr(0, W, p, S, zero_plans(2, 1), alloc="PR", mode="relaxed", tol=1e-6)
        gain = rx["LB"] - rb["LB"]
        B = S.B[0]; extra = min(S.P[0] - S.H[0], eta * S.s0[0]) - eta * (S.s0[0] - B)
        closed = extra * (100 - 10 - 20 / eta ** 2)
        check(f"§8.3 violation gain, eta={eta}", abs(gain - closed) < 1e-4 and (expect is None or abs(gain - expect) < 1e-4),
              f"gain={gain:.4f} closed form={closed:.4f}")
        if eta == 1.0:
            check("binding floor: compliant discharge = s0 - B = 2 MWh", abs(rb["plan"][1][0] - 2.0) < 1e-6,
                  f"d1={rb['plan'][1][0]:.4f}")
    S = sys1(eta=0.922, H=0.0)
    W = np.array([[10.0]]); p = np.array([-20.0])
    b = br_pr(0, W, p, S, zero_plans(1, 1), mode="robust", tol=1e-6, terminal=False)
    c, d, r = b["plan"]
    check("negative price: nothing exported", abs(W[0, 0] - r[0] - c[0] + d[0]) < 1e-6 and abs(b["LB"]) < 1e-6,
          f"q={W[0,0]-r[0]-c[0]+d[0]:.4f}")
    S = sys1(eta=0.922, H=0.0, E=8.0, P=5.0)
    W = np.array([[10.0], [0.0]]); p = np.array([5.0, 100.0])
    b = br_pr(0, W, p, S, zero_plans(2, 1), mode="robust", tol=1e-6, terminal=False)
    # discharge d2 = P = 5 needs SOC 5/eta; charge only the shortfall (5/eta - s0)/eta in hour 1
    d2 = min(5.0, 0.922 * (4.0 + 0.922 * min(5.0, 4.0 / 0.922)))
    cs = max(d2 / 0.922 - 4.0, 0.0) / 0.922
    closed = 5 * (10 - cs) + (100 - 10) * d2
    check("low-then-high price: arbitrage value", abs(b["LB"] - closed) < 1e-4, f"LB={b['LB']:.4f} closed={closed:.4f}")
    # PR, two operators, one hour, R2, no terminal, SOC slack: request W + P - H, no executed discharge
    S = System(N=np.array([10.0, 10.0]), P=np.array([3.0, 3.0]), E=np.array([20.0, 20.0]), H=np.zeros(2),
               K=10.0, rho=0.0, eta=0.922)
    W = np.array([[10.0, 10.0]]); p = np.array([100.0])
    b = br_pr(0, W, p, S, zero_plans(1, 2), rule="R2", mode="robust", tol=1e-6, terminal=False)
    c, d, r = b["plan"]; q1 = 10 - r[0] - c[0] + d[0]
    closed = 100 * 10 * 13 / 23
    check("PR2 one-hour closed form: q1 = W + P - H, value = p K q1/(q1+Q2), no executed discharge",
          abs(q1 - 13) < 1e-6 and abs(b["LB"] - closed) < 1e-4, f"q1={q1:.4f} LB={b['LB']:.4f} closed={closed:.4f}")
    b1 = br_pr(0, W, p, S, zero_plans(1, 2), rule="R1", mode="robust", tol=1e-6, terminal=False)
    closed1 = 100 * 10 * 13 / 23 - 10 * 3
    check("PR1 one-hour: same request, 3 MWh really discharged, value = share - degradation",
          abs(b1["LB"] - closed1) < 1e-4, f"LB={b1['LB']:.4f} closed={closed1:.4f}")


# ----------------------------------------------------------------------------------------- B
def grid_opt(W, p, S, Qo, rule, mode, terminal, nu, nr):
    """Exhaustive search over plans of operator 0 (c d = 0) on a grid. Returns best value."""
    T = len(p)
    P, E, H, s0, B, eta, gam = S.P[0], S.E[0], S.H[0], S.s0[0], S.B[0], S.eta, S.gam
    us = np.linspace(-P, P - H, nu)
    per_t = []
    for t in range(T):
        opts = []
        for u in us:
            c, d = max(-u, 0.0), max(u, 0.0)
            if c > W[t] + 1e-12:
                continue
            for fr in np.linspace(0, 1, nr):
                opts.append((c, d, fr * (W[t] - c)))
        per_t.append(np.array(opts))
    best = -np.inf
    for combo in itertools.product(*[range(len(o)) for o in per_t]):
        c = np.array([per_t[t][k][0] for t, k in enumerate(combo)])
        d = np.array([per_t[t][k][1] for t, k in enumerate(combo)])
        r = np.array([per_t[t][k][2] for t, k in enumerate(combo)])
        sp = s0 + np.cumsum(eta * c - d / eta)
        lo = B if mode == "robust" else 0.0
        if (sp < lo - 1e-9).any() or (sp > E + 1e-9).any() or (terminal and sp[-1] < s0 - 1e-9):
            continue
        q = W - r - c + d
        x = _f_pr(q, Qo, S.KE)
        w = W - r - c
        dt = np.minimum(d, x) if rule == "R1" else np.maximum(x - w, 0)
        if mode == "actual":
            s = s0; ok = True
            for t in range(T):
                wind_x = min(x[t] - min(dt[t], x[t]), w[t])
                room = max((E - s) / eta, 0)
                cp = min(c[t], room); om = w[t] - wind_x
                cx = max(min(om, P - cp, room - cp), 0) if dt[t] <= 1e-7 else 0.0
                s = s + eta * (cp + cx) - dt[t] / eta
                if s < B - 1e-9:
                    ok = False; break
            if not ok:
                continue
        v = (p * x).sum() - gam * dt.sum()
        best = max(best, v)
    return best


def part_b(n_inst=(120, 60, 12), tol=0.01):
    print("== B. Randomized two-operator instances: certified BR vs exhaustive grid ==")
    stats = dict(n=0, ub_viol=0.0, lb_short=0.0, gap=0.0, nest=0, time=0.0)
    for T, ninst in zip((1, 2, 3), n_inst):
        nu, nr = {1: (121, 11), 2: (25, 5), 3: (11, 3)}[T]
        for _ in range(ninst):
            N = rng.uniform(10, 30, 2)
            rho = rng.choice([0.0, 0.2, 0.3])
            S = make_system(N, rho=rho, kfrac=rng.uniform(0.3, 0.8))
            S.eta = 0.922; S.B = S.H / S.eta
            W = rng.uniform(0.2, 1.0, (T, 2)) * N
            p = rng.normal(40, 50, T)
            terminal = T > 1 and rng.random() < 0.7
            rivals = zero_plans(T, 2)
            q_r = W[:, 1] - rng.uniform(0, 0.5, T) * W[:, 1]
            rivals[2][:, 1] = W[:, 1] - q_r                    # rival curtails some wind
            Qo = q_r
            vals = {}
            for rule in ("R1", "R2"):
                for mode in ("robust", "actual", "relaxed"):
                    t0 = time.time()
                    seeds = [vals[(rule, "robust")]["plan"]] if mode == "actual" else []
                    b = br_pr(0, W, p, S, rivals, rule=rule, mode=mode, tol=tol, terminal=terminal, seeds=seeds)
                    stats["time"] += time.time() - t0
                    g = grid_opt(W[:, 0], p, S, Qo, rule, mode, terminal, nu, nr)
                    stats["n"] += 1
                    stats["ub_viol"] = max(stats["ub_viol"], g - b["UB"])
                    stats["lb_short"] = max(stats["lb_short"], g - b["LB"])
                    stats["gap"] = max(stats["gap"], b["UB"] - b["LB"])
                    vals[(rule, mode)] = b
                for a, bb in (("robust", "actual"), ("actual", "relaxed")):
                    if vals[(rule, a)]["LB"] > vals[(rule, bb)]["UB"] + 1e-6:
                        stats["nest"] += 1
    print(f"  instances x rules x modes = {stats['n']}, solver time {stats['time']:.1f} s")
    check("UB valid: max(grid - UB) <= 1e-6", stats["ub_viol"] <= 1e-6, f"{stats['ub_viol']:.2e}")
    check(f"LB at least grid optimum: max(grid - LB) <= tol={tol}", stats["lb_short"] <= tol, f"{stats['lb_short']:.2e}")
    check(f"certified gap: max(UB - LB) <= tol={tol}", stats["gap"] <= tol, f"{stats['gap']:.2e}")
    check("nesting robust <= actual <= relaxed", stats["nest"] == 0, f"violations={stats['nest']}")


# ----------------------------------------------------------------------------------------- C
def part_c(days=range(0, 60, 6)):
    print("== C. Real days (10 days x 5 operators, rho = 0.2) ==")
    ds = load_data()
    S = make_system(ds.nameplate, 0.2)
    T, n = 24, S.n
    dmax = dict(C0=0.0, C1=0.0, NC=0.0); h1 = 0.0; ncpr = 0.0
    for k in days:
        W, p = ds.W[k], ds.p[k]
        sol = solve_lp(W, p, S, cap_tot=np.full(T, S.KE))
        plans = (sol["c"], sol["d"], sol["r"])
        q = sol["q"]
        for alloc in ("C0", "C1", "NC"):
            for i in range(n):
                v_rob = br_lp(i, W, p, S, q, alloc)[1]
                v_rel = br_lp(i, W, p, S, q, alloc, floor_on=False)[1]
                for mode, ref in (("robust", v_rob), ("actual", v_rob), ("relaxed", v_rel)):
                    for rule in ("R1", "R2"):
                        if alloc == "NC":
                            Sx = make_system(ds.nameplate, 0.2, kfrac=10.0)
                            b = br_pr(i, W, p, Sx, plans, rule=rule, mode=mode, alloc="PR", tol=0.01)
                        else:
                            b = br_pr(i, W, p, S, plans, rule=rule, mode=mode, alloc=alloc, tol=0.01)
                        dmax[alloc] = max(dmax[alloc], abs(b["LB"] - ref), abs(b["UB"] - ref) - 0.01)
                        if alloc == "NC":
                            ncpr = max(ncpr, abs(b["LB"] - ref))
        tot = sum(br_lp(i, W, p, S, q, "C0")[1] for i in range(n))
        jb1 = solve_lp(W, p, S, cap_ind=S.KEi)["J"]
        h1 = max(h1, abs(tot - jb1))
    for alloc in ("C0", "C1"):
        check(f"{alloc}: exact LP BR = certified generic BR in robust/actual/relaxed, R1/R2 (V^actual = V^robust)",
              dmax[alloc] <= 0.02, f"max |diff| = {dmax[alloc]:.2e}")
    check("non-binding POI: PR BR = single-operator LP", ncpr <= 0.02, f"max |diff| = {ncpr:.2e}")
    check("H1: sum of independent C0 best responses = contractual planner B1", h1 <= 1e-5, f"max |diff| = {h1:.2e}")


if __name__ == "__main__":
    part_a()
    part_b()
    part_c()
    nf = sum(not ok for _, ok in results)
    print(f"\n{len(results) - nf}/{len(results)} checks passed")
    assert nf == 0
    print("ALL E3 CHECKS PASSED")
