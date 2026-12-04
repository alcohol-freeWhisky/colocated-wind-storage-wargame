"""E6 — two potential violators (Stage D, P4), FORMULATION_v2 §8 E6.

For each mechanism, day and pair (i, j), rho = 0.2: restricted equilibrium in which only i and j
re-optimize, both with the floor removed, the other three fixed at a^L (planner-start equilibrium from
E4). G2 = payoff change vs a^L; Gamma_ij = G2_i + G2_j - G1_i - G1_j with G1 from E5.
Planner analogue Gamma^SO_ij from B0 (B1 for C0).
Output: results/e6_rows.csv and stdout summary.
Run from repo root (after E4, E5): python3 unified/experiments/e6_p4.py
"""
import itertools
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from core import make_system, solve_lp, load_data  # noqa: E402
from equilibrium import solve_equilibrium, evaluate  # noqa: E402
from stats import boot_ci  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "results"
MECHS = ["NC", "C0", "C1", "PR-R1a", "PR-R2a"]
RHO = 0.2
_ds = None; _plans = None


def init():
    global _ds, _plans
    _ds = load_data()
    _plans = dict(np.load(OUT / "e4_plans.npz"))


def task(args):
    k, mech = args
    W, p = _ds.W[k], _ds.p[k]
    T, n = W.shape
    S = make_system(_ds.nameplate, RHO, kfrac=10.0 if mech == "NC" else 0.6)
    S0 = make_system(_ds.nameplate, RHO)
    aL = tuple(np.array(a) for a in _plans[f"{mech}|{RHO}|planner|{k}"])
    base = evaluate(W, p, S, aL, mech)
    capt = None if mech == "NC" else np.full(T, S0.KE)
    Sref = S if mech == "NC" else S0

    def Jref(relax):
        fl = np.where(np.isin(np.arange(n), relax), 0.0, S0.B)
        if mech == "C0":
            return solve_lp(W, p, S0, cap_ind=S0.KEi, floor=fl)["J"]
        return solve_lp(W, p, Sref, cap_tot=capt, floor=fl)["J"]
    J0 = Jref(()); J1 = {i: Jref((i,)) for i in range(n)}
    rows = []
    for i, j in itertools.combinations(range(n), 2):
        t0 = time.time()
        eq = solve_equilibrium(W, p, S, aL, mech, movers=(i, j), floor_off=(i, j))
        o = evaluate(W, p, S, eq["plans"], mech)
        dU = o["U"] - base["U"]
        rows.append(dict(day=str(_ds.days[k].date()), k=k, mech=mech, i=i + 1, j=j + 1,
                         G2_i=dU[i], G2_j=dU[j], dU_others=dU.sum() - dU[i] - dU[j], dJ=o["J"] - base["J"],
                         GammaSO=Jref((i, j)) - J1[i] - J1[j] + J0,
                         def_i=float(np.clip(S.B[i] - o["s"][1:, i], 0, None).sum()),
                         def_j=float(np.clip(S.B[j] - o["s"][1:, j], 0, None).sum()),
                         conv=eq["converged"], eps=eq["eps"], rounds=eq["rounds"], secs=time.time() - t0))
    return rows


def main():
    tasks = [(k, m) for m in MECHS for k in range(60)]
    tasks.sort(key=lambda x: x[1].startswith("PR"), reverse=True)
    t0 = time.time()
    with Pool(9, initializer=init) as pool:
        out = pool.map(task, tasks, chunksize=1)
    df = pd.DataFrame([r for o in out for r in o])
    e5 = pd.read_csv(OUT / "e5_rows.csv")
    e5 = e5[e5.rho == RHO].assign(G1=lambda d: d.V_rel - d.U_L)[["day", "mech", "op", "G1"]]
    for side in ("i", "j"):
        df = df.merge(e5.rename(columns={"op": side, "G1": f"G1_{side}"}), on=["day", "mech", side])
    df["Gamma"] = df.G2_i + df.G2_j - df.G1_i - df.G1_j
    df.to_csv(OUT / "e6_rows.csv", index=False)
    print(f"rows={len(df)} wall={(time.time()-t0)/60:.1f} min  converged={df.conv.mean():.3f}"
          f"  max eps={df.eps.max():.3f}  max rounds={df.rounds.max()}")
    print("\n== Mean interaction per pair ($/day): decentralized Gamma (strategic) vs planner Gamma^SO ==")
    piv = df.groupby(["mech", "i", "j"])[["Gamma", "GammaSO"]].mean().round(2)
    print(piv.unstack("mech").to_string())
    print("\n== Summary over pairs (mean of pair means, $/day) [95% CI of the per-day sum over pairs] ==")
    for m in MECHS:
        s = df[df.mech == m]
        daily = s.groupby("day").Gamma.sum()
        lo, hi = boot_ci(daily.to_numpy())
        print(f"  {m:7s} Gamma mean {s.Gamma.mean():+7.2f}  sum over pairs {daily.mean():+8.2f} [{lo:+8.2f},{hi:+8.2f}]"
              f"  Gamma^SO sum {s.groupby('day').GammaSO.sum().mean():+8.2f}"
              f"  pairs with Gamma<0: {(s.groupby(['i','j']).Gamma.mean() < -0.01).sum()}/10"
              f"  others' payoff change {s.dU_others.mean():+7.2f}")


if __name__ == "__main__":
    main()
