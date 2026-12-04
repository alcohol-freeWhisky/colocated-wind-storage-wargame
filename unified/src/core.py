"""Core of the unified model, formulation v2 (unified/FORMULATION_v2.md).

Contents
  System / make_system      parameters (P, E, H, B, K, entitlements) from nameplate and rho
  solve_lp                  planner LP (B0 aggregate POI, B1 contractual entitlements, NC) and the
                            single-operator LP used for best responses under C0 / C1 / NC
  waterfill, c1_cap         weighted water-filling (C1) and the exact cap theta*_i N_i at fixed rivals
  realize                   realization engine: allocation {NC, C0, C1, PR} x priority {R1, R2},
                            optional rejected-wind absorption and optional reserve-enforcing controller
  br_pr                     certified best response under PR (tangent-cut MILP upper bound,
                            exact re-simulation lower bound), modes robust / actual / relaxed
  br_lp                     exact best response under NC / C0 / C1 (LP; truthful requests)
All quantities in MW / MWh with dt = 1 h. Objective J = sum p x - GAM * executed discharge.
"""
from __future__ import annotations

import sys
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from scipy.optimize import linprog, milp, LinearConstraint, Bounds
from scipy.sparse import lil_matrix, csr_matrix

REPO = Path(__file__).resolve().parents[2]
ETA, GAM, TAU = 0.922, 10.0, 1.0
TOL = 1e-7


# --------------------------------------------------------------------------- system
@dataclass
class System:
    N: np.ndarray            # nameplate (n,)
    P: np.ndarray
    E: np.ndarray
    H: np.ndarray
    K: float                 # physical POI limit
    rho: float
    eta: float = ETA
    gam: float = GAM
    s0: np.ndarray = field(init=False)
    B: np.ndarray = field(init=False)
    KE: float = field(init=False)        # aggregate energy-export capacity K - sum H
    Ki: np.ndarray = field(init=False)   # contractual entitlements K N_i / sum N
    KEi: np.ndarray = field(init=False)  # energy-export entitlements K_i - H_i

    def __post_init__(self):
        self.s0 = 0.5 * self.E
        self.B = self.H * TAU / self.eta
        self.KE = self.K - self.H.sum()
        self.Ki = self.K * self.N / self.N.sum()
        self.KEi = self.Ki - self.H
        assert (self.KEi > 0).all() and (self.B <= self.s0 + 1e-12).all()

    @property
    def n(self):
        return len(self.N)


def make_system(nameplate, rho=0.2, kfrac=0.6, pfrac=0.29, hours=1.5):
    N = np.asarray(nameplate, float)
    P = pfrac * N
    return System(N=N, P=P, E=hours * P, H=rho * P, K=kfrac * N.sum(), rho=rho)


def load_data():
    sys.path.insert(0, str(REPO / "Clean Start"))
    from sim.data import load  # noqa: E402
    return load()


# --------------------------------------------------------------------------- planner / single-op LP
def solve_lp(W, p, S: System, idx=None, floor=None, cap_tot=None, cap_ind=None, duals=False,
             terminal=True):
    """max sum_{i,t} p_t q_it - gam d_it   (q = W - r - c + d, exported in full)
    s.t. c + r <= W, c <= P, d <= P - H, SOC recursion, floor <= s_{t+1} <= E, s_T >= s0,
         sum_i q_it <= cap_tot[t] (if given), q_it <= cap_ind[t, i] (if given).
    W: (T, m) for the operators idx (default all). floor: (m,) per-operator SOC floor.
    Returns dict with c, d, r, s (T, m), q, J and (optionally) dual values dJ/d(rhs)."""
    W = np.atleast_2d(W)
    T, m = W.shape
    idx = np.arange(S.n) if idx is None else np.atleast_1d(idx)
    P, E, H, s0, eta = S.P[idx], S.E[idx], S.H[idx], S.s0[idx], S.eta
    floor = S.B[idx] if floor is None else np.asarray(floor, float)
    ix = lambda k, i, t: (k * m + i) * T + t            # 0=c 1=d 2=r 3=s_{t+1}
    nv = 4 * m * T
    cost = np.zeros(nv); lb = np.zeros(nv); ub = np.full(nv, np.inf)
    rows_ub, b_ub, tags = [], [], []
    Aeq = lil_matrix((m * T, nv)); beq = np.zeros(m * T)
    for i in range(m):
        for t in range(T):
            cost[ix(0, i, t)] = p[t]; cost[ix(1, i, t)] = -(p[t] - S.gam); cost[ix(2, i, t)] = p[t]
            ub[ix(0, i, t)] = P[i]; ub[ix(1, i, t)] = P[i] - H[i]
            lb[ix(3, i, t)] = floor[i]; ub[ix(3, i, t)] = E[i]
            rows_ub.append({ix(0, i, t): 1, ix(2, i, t): 1}); b_ub.append(W[t, i]); tags.append(("wind", i, t))
            e = i * T + t
            Aeq[e, ix(3, i, t)] = 1; Aeq[e, ix(0, i, t)] = -eta; Aeq[e, ix(1, i, t)] = 1 / eta
            if t > 0:
                Aeq[e, ix(3, i, t - 1)] = -1
            else:
                beq[e] = s0[i]
        if terminal:
            rows_ub.append({ix(3, i, T - 1): -1}); b_ub.append(-s0[i]); tags.append(("term", i, T - 1))
    if cap_tot is not None:
        for t in range(T):
            r = {}
            for i in range(m):
                r[ix(0, i, t)] = -1; r[ix(2, i, t)] = -1; r[ix(1, i, t)] = 1
            rows_ub.append(r); b_ub.append(cap_tot[t] - W[t].sum()); tags.append(("poi", -1, t))
    if cap_ind is not None:
        cap_ind = np.asarray(cap_ind, float)
        cap_ind = np.broadcast_to(cap_ind if cap_ind.ndim == 2 else cap_ind[None, :], (T, m))
        for i in range(m):
            for t in range(T):
                if np.isfinite(cap_ind[t, i]):
                    rows_ub.append({ix(0, i, t): -1, ix(2, i, t): -1, ix(1, i, t): 1})
                    b_ub.append(cap_ind[t, i] - W[t, i]); tags.append(("ent", i, t))
    A = lil_matrix((len(rows_ub), nv))
    for k, r in enumerate(rows_ub):
        for j, v in r.items():
            A[k, j] = v
    res = linprog(cost, A_ub=A.tocsr(), b_ub=np.array(b_ub), A_eq=Aeq.tocsr(), b_eq=beq,
                  bounds=list(zip(lb, ub)), method="highs")
    assert res.status == 0, res.message
    c, d, r, s = (res.x.reshape(4, m, T).transpose(0, 2, 1))   # each (T, m)
    c, d, r, s = [np.clip(a, 0, None) for a in (c, d, r, s)]
    q = W - r - c + d
    out = dict(c=c, d=d, r=r, s=s, q=q, J=float((p[:, None] * q).sum() - S.gam * d.sum()))
    if duals:
        mu = -res.ineqlin.marginals                       # dJ/db >= 0 for <= rows
        out["dual_poi"] = np.zeros(T); out["dual_ent"] = np.zeros((T, m))
        for k, (tag, i, t) in enumerate(tags):
            if tag == "poi":
                out["dual_poi"][t] = mu[k]
            elif tag == "ent":
                out["dual_ent"][t, i] = mu[k]
        lo = res.lower.marginals.reshape(4, m, T).transpose(0, 2, 1)
        up = -res.upper.marginals.reshape(4, m, T).transpose(0, 2, 1)
        out["dual_floor"] = lo[3]          # $ gained per MWh the floor on s_{t+1} is lowered
        out["dual_E"] = up[3]              # $ per MWh of extra energy capacity at s_{t+1}
        out["dual_Pd"] = up[1]             # $ per MW of extra discharge headroom
        out["dual_Pc"] = up[0]
    return out


# --------------------------------------------------------------------------- allocation
def waterfill(q, w, cap):
    """theta with sum_j min(q_j, theta w_j) = min(cap, sum q). q may contain inf. Returns theta (inf if
    sum q <= cap)."""
    q = np.asarray(q, float); w = np.asarray(w, float)
    if np.isfinite(q).all() and q.sum() <= cap + 1e-12:
        return np.inf
    br = q / w
    order = np.argsort(br)
    filled, wrem = 0.0, w.sum()
    for j in order:
        th = (cap - filled) / wrem
        if th <= br[j]:
            return th
        filled += q[j]; wrem -= w[j]
    return np.inf


def allocate(q, S: System, alloc):
    """Accepted export x for requests q (n,) in one hour."""
    q = np.maximum(q, 0.0)
    if alloc == "NC":
        return q.copy()
    if alloc == "C0":
        return np.minimum(q, S.KEi)
    if alloc == "C1":
        th = waterfill(q, S.N, S.KE)
        return q.copy() if not np.isfinite(th) else np.minimum(q, th * S.N)
    if alloc == "PR":
        Q = q.sum()
        return q * (1.0 if Q <= S.KE else S.KE / Q)
    raise ValueError(alloc)


def c1_cap(q_others, i, S: System):
    """Exact C1 cap theta*_i N_i for operator i at fixed rival requests (one hour)."""
    q = np.array(q_others, float); q[i] = np.inf
    return waterfill(q, S.N, S.KE) * S.N[i]


# --------------------------------------------------------------------------- realization engine
def realize(W, p, S: System, c, d, r, alloc="PR", rule="R1", absorb=True, enforce=False):
    """Hour-by-hour realization of open-loop plans (c, d, r), each (T, n).
    Returns dict: x (executed export), dt (executed discharge), ct (charging), rt (curtailment),
    s (T+1, n) actual SOC, sp (T+1, n) planned SOC, U (n,) energy payoff, J, and checks."""
    T, n = W.shape
    eta = S.eta
    q = W - r - c + d
    s = np.zeros((T + 1, n)); s[0] = S.s0
    sp = np.zeros((T + 1, n)); sp[0] = S.s0
    X = np.zeros((T, n)); DT = np.zeros((T, n)); CT = np.zeros((T, n)); RT = np.zeros((T, n))
    Xacc = np.zeros((T, n))
    for t in range(T):
        x = allocate(q[t], S, alloc)
        Xacc[t] = x
        w = W[t] - r[t] - c[t]
        if rule == "R1":
            dt = np.minimum(d[t], x)
        elif rule == "R2":
            dt = np.maximum(x - w, 0.0)
        else:
            raise ValueError(rule)
        if enforce:                                   # controller keeps s_{t+1} >= B
            dt = np.minimum(dt, np.maximum(eta * (s[t] - S.B), 0.0))
        wind_x = np.minimum(x - np.minimum(dt, x), w)  # own wind fills the accepted slot not used by dt
        if rule == "R1" and not enforce:
            wind_x = x - dt
        room = np.maximum((S.E - s[t]) / eta, 0.0)
        cp = np.minimum(c[t], room)
        omega = w - wind_x                            # wind not exported, not planned for charging
        cx = np.where((dt <= TOL) & absorb, np.minimum.reduce([omega, S.P - cp, room - cp]), 0.0)
        cx = np.maximum(cx, 0.0)
        ct = cp + cx
        rt = r[t] + (c[t] - cp) + omega - cx
        X[t] = wind_x + dt; DT[t] = dt; CT[t] = ct; RT[t] = rt
        s[t + 1] = s[t] + eta * ct - dt / eta
        sp[t + 1] = sp[t] + eta * c[t] - d[t] / eta
    U = (p[:, None] * X).sum(0) - S.gam * DT.sum(0)
    cons = np.abs(W - (CT + RT + X - DT)).max()
    return dict(q=q, xacc=Xacc, x=X, dt=DT, ct=CT, rt=RT, s=s, sp=sp, U=U, J=float(U.sum()),
                cons=float(cons), poi=float((X.sum(1) - (S.KE if alloc != "NC" else np.inf)).max()))


def uncycle(c, d, r, eta=ETA):
    """Remove simultaneous charge/discharge in a plan, keeping q and planned SOC (REVIEW_v0 §2 map)."""
    rho = eta * eta
    a = np.minimum(c, d / rho)
    return c - a, d - rho * a, r + (1 - rho) * a


# --------------------------------------------------------------------------- best responses
def br_lp(i, W, p, S: System, q_rivals, alloc, floor_on=True, terminal=True):
    """Exact best response under NC / C0 / C1 with truthful requests (q = x). q_rivals: (T, n) requests
    (column i ignored). Returns plan dict and value. Proof that inflated requests cannot do better:
    FORMULATION_v2 §4."""
    T = W.shape[0]
    if alloc == "NC":
        cap = None
    elif alloc == "C0":
        cap = np.full(T, S.KEi[i])
    elif alloc == "C1":
        cap = np.array([c1_cap(q_rivals[t], i, S) for t in range(T)])
    else:
        raise ValueError(alloc)
    fl = np.array([S.B[i] if floor_on else 0.0])
    sol = solve_lp(W[:, [i]], p, S, idx=[i], floor=fl, cap_ind=None if cap is None else cap[:, None],
                   terminal=terminal)
    return sol, sol["J"]


def _f_pr(q, Qo, KE):
    """PR accepted export at fixed rival requests Qo (vectorized)."""
    tot = q + Qo
    return np.where(tot <= KE, q, KE * q / np.maximum(tot, 1e-12))


def br_pr(i, W, p, S: System, plans, rule="R1", mode="robust", alloc="PR", tol=1.0, max_iter=60,
          absorb=True, terminal=True, ncut0=16, time_limit=120, seeds=()):
    """Certified best response of operator i under allocation PR (or C0/C1 as a check), with rivals'
    plans fixed. mode: robust (planned SOC >= B), actual (actual SOC >= B), relaxed (no floor).
    Relaxation: x <= tangent cuts of the concave allocation f (outer), and, lazily per hour, x >= one of
    the chords of f (disjunction, one binary per chord; valid since f >= its interpolant). The MILP dual
    bound is a valid upper bound UB. LB = exact re-simulated payoff of the best candidate that is feasible
    under the exact engine (candidates: each MILP incumbent, its un-cycled version, and `seeds`).
    Returns dict(plan=(c,d,r), LB, UB, iters, status)."""
    T, n = W.shape
    eta, P, E, H, s0, B, gam = S.eta, S.P[i], S.E[i], S.H[i], S.s0[i], S.B[i], S.gam
    c_r, d_r, r_r = plans
    q_all = W - r_r - c_r + d_r
    Qo = q_all.sum(1) - q_all[:, i]
    Wi = W[:, i]
    qmax = Wi + (P - H)
    KE = S.KE
    if alloc == "C1":
        capt = np.array([c1_cap(q_all[t], i, S) for t in range(T)])
    elif alloc == "C0":
        capt = np.full(T, S.KEi[i])

    def f(qv, t):
        if alloc == "PR":
            return float(_f_pr(np.array(qv), Qo[t], KE))
        return float(min(qv, capt[t]))

    NB = 11      # blocks: 0 c,1 d,2 r,3 x,4 dt,5 sp,6 y,7 cx,8 ct,9 sa,10 z ; then chord binaries
    v = lambda k, t: k * T + t
    nb = NB * T
    use_y, use_a = rule == "R1", mode == "actual"
    lb0 = np.zeros(nb); ub0 = np.full(nb, np.inf); int0 = np.zeros(nb)
    for t in range(T):
        ub0[v(0, t)] = P; ub0[v(1, t)] = P - H; ub0[v(2, t)] = Wi[t]
        lb0[v(5, t)] = B if mode == "robust" else 0.0; ub0[v(5, t)] = E
        if terminal and t == T - 1:
            lb0[v(5, t)] = max(lb0[v(5, t)], s0)
        ub0[v(6, t)] = 1 if use_y else 0; int0[v(6, t)] = 1
        if use_a:
            ub0[v(7, t)] = P; ub0[v(8, t)] = P; lb0[v(9, t)] = B; ub0[v(9, t)] = E; ub0[v(10, t)] = 1
        else:
            ub0[v(7, t)] = ub0[v(8, t)] = ub0[v(9, t)] = ub0[v(10, t)] = 0
        int0[v(10, t)] = 1
    cost0 = np.zeros(nb)
    for t in range(T):
        cost0[v(3, t)] = -p[t]; cost0[v(4, t)] = gam

    base = []

    def add(row, lo, hi):
        base.append((row, lo, hi))

    M2 = qmax.max() + KE + 1.0
    for t in range(T):
        add({v(0, t): 1, v(2, t): 1}, -np.inf, Wi[t])
        rr = {v(5, t): 1, v(0, t): -eta, v(1, t): 1 / eta}
        if t > 0:
            rr[v(5, t - 1)] = -1
        add(rr, s0 if t == 0 else 0.0, s0 if t == 0 else 0.0)
        add({v(3, t): 1, v(2, t): 1, v(0, t): 1, v(1, t): -1}, -np.inf, Wi[t])            # x <= q
        fq = f(qmax[t], t); al = fq / qmax[t] if qmax[t] > 0 else 0.0
        add({v(3, t): -1, v(2, t): -al, v(0, t): -al, v(1, t): al}, -np.inf, -al * Wi[t])  # x >= al q
        if alloc != "PR":
            add({v(3, t): 1}, -np.inf, capt[t])
        if rule == "R2":
            add({v(3, t): 1, v(2, t): 1, v(0, t): 1, v(4, t): -1}, -np.inf, Wi[t])
        else:
            add({v(1, t): 1, v(4, t): -1, v(6, t): -P}, -np.inf, 0.0)
            add({v(3, t): 1, v(4, t): -1, v(6, t): M2}, -np.inf, M2)
        if use_a:
            ra = {v(9, t): 1, v(8, t): -eta, v(4, t): 1 / eta}
            if t > 0:
                ra[v(9, t - 1)] = -1
            add(ra, s0 if t == 0 else 0.0, s0 if t == 0 else 0.0)
            add({v(8, t): 1, v(0, t): -1, v(7, t): -1}, -np.inf, 0.0)
            add({v(7, t): 1, v(2, t): 1, v(0, t): 1, v(3, t): 1, v(4, t): -1}, -np.inf, Wi[t])
            add({v(7, t): 1, v(10, t): P}, -np.inf, P)
            add({v(4, t): 1, v(10, t): -M2}, -np.inf, 0.0)

    def h_cut(t, qk):
        Q = Qo[t]
        if Q <= 1e-12:
            return 0.0, KE
        hk = KE * qk / (qk + Q); sl = KE * Q / (qk + Q) ** 2
        return sl, hk - sl * qk

    cuts = [[] for _ in range(T)]
    if alloc == "PR":
        for t in range(T):
            pts = set(np.linspace(0, qmax[t], ncut0).round(9))
            kink = KE - Qo[t]
            if 0 < kink < qmax[t]:
                pts.add(round(kink, 9))
            for qk in pts:
                cuts[t].append(h_cut(t, qk))
    bps = [None] * T          # lazily activated chord breakpoints per hour

    def chords(t):
        if alloc != "PR":
            return [(1.0, 0.0), (0.0, capt[t])]
        pts = sorted(bps[t])
        return [((f(b, t) - f(a, t)) / (b - a), f(a, t) - (f(b, t) - f(a, t)) / (b - a) * a)
                for a, b in zip(pts[:-1], pts[1:]) if b - a > 1e-9]

    def activate(t):
        if alloc == "PR":
            pts = set(np.linspace(0, qmax[t], 9).round(9)) | {0.0, float(qmax[t])}
            kink = KE - Qo[t]
            if 0 < kink < qmax[t]:
                pts.add(round(kink, 9))
            bps[t] = pts
        else:
            bps[t] = True

    def build():
        rows = list(base)
        for t in range(T):
            for sl, ic in cuts[t]:
                rows.append(({v(3, t): 1, v(2, t): sl, v(0, t): sl, v(1, t): -sl}, -np.inf, ic + sl * Wi[t]))
        extra = []
        for t in range(T):
            if bps[t] is None:
                continue
            ch = chords(t)
            ids = []
            for sl, ic in ch:
                j = nb + len(extra); extra.append(t); ids.append(j)
                # x >= sl q + ic - M (1 - z_j)  <=>  -x - sl(r + c - d) + M z_j <= M - ic - sl W
                rows.append(({v(3, t): -1, v(2, t): -sl, v(0, t): -sl, v(1, t): sl, j: M2}, -np.inf,
                             M2 - ic - sl * Wi[t]))
            rows.append(({j: 1 for j in ids}, 1.0, 1.0))
        nv = nb + len(extra)
        A = lil_matrix((len(rows), nv))
        lo = np.empty(len(rows)); hi = np.empty(len(rows))
        for k, (r_, l_, h_) in enumerate(rows):
            for j, val in r_.items():
                A[k, j] = val
            lo[k], hi[k] = l_, h_
        lbv = np.concatenate([lb0, np.zeros(len(extra))]); ubv = np.concatenate([ub0, np.ones(len(extra))])
        integ = np.concatenate([int0, np.ones(len(extra))])
        cost = np.concatenate([cost0, np.zeros(len(extra))])
        return cost, LinearConstraint(csr_matrix(A), lo, hi), integ, Bounds(lbv, ubv)

    def evaluate(c, d, r):
        cc, dd, rrr = c_r.copy(), d_r.copy(), r_r.copy()
        cc[:, i], dd[:, i], rrr[:, i] = c, d, r
        out = realize(W, p, S, cc, dd, rrr, alloc=alloc, rule=rule, absorb=absorb)
        sp = out["sp"][1:, i]
        feas = (sp >= -1e-6).all() and (sp <= E + 1e-6).all() and (not terminal or sp[-1] >= s0 - 1e-6)
        if mode == "actual":
            feas &= (out["s"][1:, i] >= B - 1e-6).all()
        if mode == "robust":
            feas &= (sp >= B - 1e-6).all()
        return float(out["U"][i]), feas

    best = dict(LB=-np.inf, plan=None)
    for sd in seeds:
        val, feas = evaluate(*sd)
        if feas and val > best["LB"]:
            best = dict(LB=val, plan=tuple(np.array(a, float) for a in sd))
    UB = np.inf
    status = "max_iter"
    it = 0
    for it in range(1, max_iter + 1):
        cost, cons, integ, bnds = build()
        res = milp(cost, constraints=cons, integrality=integ, bounds=bnds,
                   options=dict(mip_rel_gap=1e-9, time_limit=time_limit, presolve=True))
        if res.x is None:
            status = f"milp_fail:{res.message}"
            break
        dual = getattr(res, "mip_dual_bound", None)
        UB = min(UB, -(dual if (dual is not None and np.isfinite(dual)) else res.fun))
        xv = res.x
        c = np.clip(xv[0:T], 0, None); d = np.clip(xv[T:2 * T], 0, None); r = np.clip(xv[2 * T:3 * T], 0, None)
        c2, d2, r2 = uncycle(c, d, r, eta)
        for cand in ((c2, d2, r2), (c, d, r)):
            val, feas = evaluate(*cand)
            if feas and val > best["LB"]:
                best = dict(LB=val, plan=cand)
        if UB - best["LB"] <= tol:
            status = "certified"
            break
        qv = Wi - r - c + d
        added = 0
        for t in range(T):
            ft = f(qv[t], t)
            if alloc == "PR" and xv[v(3, t)] > ft + 1e-9:
                cuts[t].append(h_cut(t, qv[t])); added += 1
            if xv[v(3, t)] < ft - 1e-9:
                if bps[t] is None:
                    activate(t); added += 1
                elif alloc == "PR" and round(float(qv[t]), 9) not in bps[t]:
                    bps[t].add(round(float(qv[t]), 9)); added += 1
        if added == 0:
            status = "no_cut"
            break
    return dict(plan=best["plan"], LB=best["LB"], UB=UB, iters=it, status=status)
