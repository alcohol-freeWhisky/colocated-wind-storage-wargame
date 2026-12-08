"""Gauss-Seidel best-response iteration with certified epsilon (FORMULATION_v2 §5).

Mechanisms: NC, C0, C1 (exact LP best responses, truthful requests), PR-R1a, PR-R2a (certified MILP).
Adoption rule: operator i switches only if its certified lower bound beats its current payoff by more
than `adopt`. Converged = a full round with no switch; then every best response was computed against
the final profile and eps = max_i (UB_i - U_i) is a certificate of an eps-Nash equilibrium.
`movers` restricts which operators re-optimize (P4: only the pair); `floor_off` removes their floor.
"""
import numpy as np

from core import br_lp, br_pr, realize, solve_lp

MECH = {"NC": ("NC", "R1"), "C0": ("C0", "R1"), "C1": ("C1", "R1"), "PR-R1a": ("PR", "R1"), "PR-R2a": ("PR", "R2")}


def best_response(i, W, p, S, plans, mech, floor_on=True, tol=0.5, mode=None):
    alloc, rule = MECH[mech]
    c, d, r = plans
    if alloc in ("NC", "C0", "C1"):
        q = W - r - c + d
        sol, val = br_lp(i, W, p, S, q, alloc, floor_on=floor_on)
        return (sol["c"][:, 0], sol["d"][:, 0], sol["r"][:, 0]), val, val, "exact"
    mode = mode or ("robust" if floor_on else "relaxed")
    b = br_pr(i, W, p, S, plans, rule=rule, mode=mode, tol=tol,
              seeds=[(c[:, i], d[:, i], r[:, i])] if mode != "relaxed" or True else [])
    return b["plan"], b["LB"], b["UB"], b["status"]


def evaluate(W, p, S, plans, mech):
    alloc, rule = MECH[mech]
    if alloc == "NC":
        from core import make_system  # noqa
    return realize(W, p, S, *plans, alloc=alloc, rule=rule, absorb=True)


def solve_equilibrium(W, p, S, start, mech, movers=None, floor_off=(), adopt=0.5, tol=0.5, max_rounds=60):
    c, d, r = (np.array(a, float).copy() for a in start)
    n = S.n
    movers = range(n) if movers is None else movers
    history = []
    for rnd in range(1, max_rounds + 1):
        changed = False
        eps = 0.0
        for i in movers:
            U = evaluate(W, p, S, (c, d, r), mech)["U"][i]
            plan, LB, UB, st = best_response(i, W, p, S, (c, d, r), mech, floor_on=i not in floor_off, tol=tol)
            eps = max(eps, UB - U)
            if LB > U + adopt:
                c[:, i], d[:, i], r[:, i] = plan
                changed = True
        history.append(eps)
        if not changed:
            return dict(plans=(c, d, r), rounds=rnd, converged=True, eps=eps)
    return dict(plans=(c, d, r), rounds=max_rounds, converged=False, eps=history[-1])


def starts(W, p, S):
    T, n = W.shape
    sol = solve_lp(W, p, S, cap_tot=np.full(T, S.KE))
    z = np.zeros((T, n))
    nob = (z.copy(), z.copy(), np.where(p[:, None] < 0, W, 0.0))
    return {"planner": (sol["c"], sol["d"], sol["r"]), "nobattery": nob, "windonly": (z.copy(), z.copy(), z.copy())}
