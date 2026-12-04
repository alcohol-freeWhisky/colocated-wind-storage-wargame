"""E2 — realization engine verification (FORMULATION_v2 §3, §8 E2).

Single-hour randomized tests (10,000), multi-period randomized tests (2,000 x 24 h), and the named
mechanism tests. Every check is an assert; the script prints counts and maxima of residuals.
Run from repo root: python3 unified/experiments/e2_engine_tests.py
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from core import System, make_system, realize, allocate, waterfill, c1_cap, ETA  # noqa: E402

rng = np.random.default_rng(20261204)
ALLOCS, RULES = ("NC", "C0", "C1", "PR"), ("R1", "R2")


def rand_system(n):
    N = rng.uniform(10, 100, n)
    return make_system(N, rho=rng.choice([0.0, 0.1, 0.2, 0.3]), kfrac=rng.uniform(0.3, 0.9))


def rand_plan(S, W, T):
    """Random plan feasible under full acceptance (c d = 0, planned SOC within [0 or B, E], terminal)."""
    n = S.n
    c = np.zeros((T, n)); d = np.zeros((T, n)); r = np.zeros((T, n))
    s = S.s0.copy()
    floor = np.where(rng.random(n) < 0.5, S.B, 0.0)
    for t in range(T):
        for i in range(n):
            u = rng.random()
            left = T - t - 1
            # keep the terminal target reachable: need s_T >= s0, charging capacity eta*min(P, W) later
            if u < 0.4:
                cmax = min(S.P[i], W[t, i], (S.E[i] - s[i]) / ETA)
                c[t, i] = rng.uniform(0, max(cmax, 0))
            elif u < 0.75:
                need = S.s0[i] - ETA * min(S.P[i], W[:, i][t + 1:].min() if left else 0) * left
                lo = max(floor[i], need, 0)
                dmax = min(S.P[i] - S.H[i], ETA * max(s[i] - lo, 0))
                d[t, i] = rng.uniform(0, max(dmax, 0))
            r[t, i] = rng.uniform(0, W[t, i] - c[t, i]) * (rng.random() < 0.3)
            s[i] += ETA * c[t, i] - d[t, i] / ETA
    return c, d, r, floor


def single_hour_tests(n_tests=10000):
    m = dict(cons=0.0, poi=0.0, dt_le_d=0.0, overlap=0.0, c0=0.0, c1_brute=0.0, c1_cap=0.0, soc=0.0)
    for _ in range(n_tests):
        n = rng.integers(2, 6)
        S = rand_system(n)
        W = rng.uniform(0, 1, (1, n)) * S.N * (rng.random() < 0.9)
        s_start = rng.uniform(S.B, S.E)
        c = np.zeros((1, n)); d = np.zeros((1, n))
        mode = rng.random(n)
        c[0] = np.where(mode < 0.4, rng.uniform(0, 1, n) * np.minimum.reduce([S.P, W[0], (S.E - s_start) / ETA]), 0)  # plan feasible
        d[0] = np.where(mode > 0.6, rng.uniform(0, 1, n) * np.minimum(S.P - S.H, ETA * s_start), 0)
        r = rng.uniform(0, 1, (1, n)) * (W - c) * (rng.random(n) < 0.3)
        p = rng.normal(30, 40, 1)
        for alloc in ALLOCS:
            for rule in RULES:
                S2 = System(N=S.N, P=S.P, E=S.E, H=S.H, K=S.K, rho=S.rho)
                S2.s0 = s_start                       # start the hour at a random SOC
                o = realize(W, p, S2, c, d, r, alloc=alloc, rule=rule)
                m["cons"] = max(m["cons"], o["cons"])
                if alloc != "NC":
                    m["poi"] = max(m["poi"], o["x"].sum() - S.KE)
                m["dt_le_d"] = max(m["dt_le_d"], (o["dt"] - d).max())
                m["overlap"] = max(m["overlap"], (np.minimum(o["ct"], o["dt"])).max())
                m["soc"] = max(m["soc"], (o["sp"][1] - o["s"][1]).max(), (o["s"][1] - S.E).max(), -o["s"][1].min())
                if alloc == "C0":
                    m["c0"] = max(m["c0"], (o["xacc"][0] - S.KEi).max())
        # C1 water-filling vs bisection, and the exact one-kink cap
        q = W[0] - r[0] - c[0] + d[0]
        x = allocate(q, S, "C1")
        target = min(S.KE, q.sum())
        lo, hi = 0.0, 1e6
        for _ in range(200):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if np.minimum(q, mid * S.N).sum() < target else (lo, mid)
        xb = np.minimum(q, hi * S.N)
        m["c1_brute"] = max(m["c1_brute"], np.abs(x - xb).max())
        for i in range(n):
            m["c1_cap"] = max(m["c1_cap"], abs(x[i] - min(q[i], c1_cap(q, i, S))))
    return m


def multi_period_tests(n_tests=2000, T=24):
    m = dict(cons=0.0, soc_ge_plan=0.0, bounds=0.0, terminal=0.0, overlap=0.0, enforce_deficit=0.0,
             planned_floor_then_actual=0.0)
    for _ in range(n_tests):
        n = rng.integers(2, 6)
        S = rand_system(n)
        prof = rng.uniform(0.0, 1.0, (T, 1)) * rng.uniform(0.5, 1.0, (1, n))
        W = np.clip(prof + rng.normal(0, 0.1, (T, n)), 0, 1) * S.N
        c, d, r, floor = rand_plan(S, W, T)
        p = rng.normal(30, 40, T)
        for alloc in ALLOCS:
            for rule in RULES:
                o = realize(W, p, S, c, d, r, alloc=alloc, rule=rule)
                m["cons"] = max(m["cons"], o["cons"])
                m["soc_ge_plan"] = max(m["soc_ge_plan"], (o["sp"] - o["s"]).max())
                m["bounds"] = max(m["bounds"], (o["s"] - S.E).max(), -o["s"].min())
                m["overlap"] = max(m["overlap"], np.minimum(o["ct"], o["dt"]).max())
                # planned terminal met -> actual terminal met
                ok = o["sp"][-1] >= S.s0 - 1e-9
                m["terminal"] = max(m["terminal"], ((S.s0 - o["s"][-1]) * ok).max())
                # planned floor met -> actual floor met
                okf = (o["sp"][1:] >= S.B - 1e-9).all(0)
                m["planned_floor_then_actual"] = max(m["planned_floor_then_actual"],
                                                     ((S.B - o["s"][1:]) * okf).max())
                oe = realize(W, p, S, c, d, r, alloc=alloc, rule=rule, enforce=True)
                m["enforce_deficit"] = max(m["enforce_deficit"], (S.B - oe["s"][1:]).max())
                m["cons"] = max(m["cons"], oe["cons"])
    return m


def named_tests():
    out = []
    # toy: two operators, W = 10 each, K^E = 10, no batteries limits binding (P large), no reserve
    S = System(N=np.array([10.0, 10.0]), P=np.array([5.0, 5.0]), E=np.array([20.0, 20.0]),
               H=np.zeros(2), K=10.0, rho=0.0)
    W = np.array([[10.0, 10.0]]); p = np.array([100.0]); z = np.zeros((1, 2))
    o = realize(W, p, S, z, z, z, alloc="PR", rule="R1", absorb=False)
    out.append(("PR baseline exports (5,5)", np.allclose(o["x"], [[5, 5]]), o["x"].round(3).tolist()))
    d = np.array([[3.0, 0.0]])
    o1 = realize(W, p, S, z, d, z, alloc="PR", rule="R1", absorb=False)
    out.append(("PR1: +3 MW discharge -> (5.652, 4.348), 3 MWh discharged, 13 MWh curtailed",
                np.allclose(o1["x"], [[130 / 23, 100 / 23]]) and np.isclose(o1["dt"].sum(), 3)
                and np.isclose(o1["rt"].sum(), 13), (o1["x"].round(3).tolist(), o1["dt"].sum(), o1["rt"].sum())))
    o2 = realize(W, p, S, z, d, z, alloc="PR", rule="R2", absorb=False)
    out.append(("PR2: same request -> same shares, 0 discharge, 10 MWh curtailed",
                np.allclose(o2["x"], o1["x"]) and o2["dt"].sum() == 0 and np.isclose(o2["rt"].sum(), 10),
                (o2["x"].round(3).tolist(), o2["dt"].sum(), o2["rt"].sum())))
    o3 = realize(W, p, S, z, d, z, alloc="PR", rule="R1", absorb=True)
    out.append(("PR1a: operator 2 absorbs rejected wind up to P=5", np.isclose(o3["ct"][0, 1], 5.0),
                o3["ct"].round(3).tolist()))
    # C1: below capacity all accepted; unused capacity redistributed; inflation beyond cap gains nothing
    S1 = System(N=np.array([10.0, 30.0]), P=np.array([1.0, 1.0]), E=np.array([2.0, 2.0]),
                H=np.zeros(2), K=20.0, rho=0.0)
    x = allocate(np.array([4.0, 12.0]), S1, "C1")
    out.append(("C1: total request below K^E -> all accepted", np.allclose(x, [4, 12]), x.tolist()))
    x = allocate(np.array([2.0, 30.0]), S1, "C1")
    out.append(("C1: op1 uses 2 of its 5 -> op2 gets 18 (> its 15 entitlement)", np.allclose(x, [2, 18]), x.tolist()))
    x0 = allocate(np.array([2.0, 30.0]), S1, "C0")
    out.append(("C0: fixed entitlements, unused capacity lost (2, 15)", np.allclose(x0, [2, 15]), x0.tolist()))
    xa = allocate(np.array([8.0, 30.0]), S1, "C1"); xb = allocate(np.array([50.0, 30.0]), S1, "C1")
    out.append(("C1: request above cap theta*N_i gains nothing", np.isclose(xa[0], xb[0]), (xa.tolist(), xb.tolist())))
    xa = allocate(np.array([8.0, 30.0]), S1, "PR"); xb = allocate(np.array([50.0, 30.0]), S1, "PR")
    out.append(("PR: same inflation raises share", xb[0] > xa[0] + 1, (xa.round(3).tolist(), xb.round(3).tolist())))
    return out


if __name__ == "__main__":
    print("== single-hour randomized tests (10,000 hours x 4 allocations x 2 rules) ==")
    m1 = single_hour_tests()
    for k, v in m1.items():
        print(f"  max {k:12s} = {v:.2e}")
    print("== multi-period randomized tests (2,000 days x 24 h x 4 x 2, plus enforcing controller) ==")
    m2 = multi_period_tests()
    for k, v in m2.items():
        print(f"  max {k:26s} = {v:.2e}")
    print("== named mechanism tests ==")
    named = named_tests()
    for name, ok, val in named:
        print(f"  [{'PASS' if ok else 'FAIL'}] {name}: {val}")
    tol = 1e-7
    assert all(v <= tol for v in m1.values()), m1
    assert all(v <= tol for v in m2.values()), m2
    assert all(ok for _, ok, _ in named)
    print("ALL E2 TESTS PASSED")
