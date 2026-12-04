# Unified model: shared POI, wind–storage operators, reserve-energy compliance

The record for the unified optimization problem: P1 (centralized), P2 (compliant Nash), P3 (one potential violator) and P4 (two). Each version of the formulation is kept unchanged once it is reviewed. Later changes are written as deltas in a new version.

| File | Content |
|---|---|
| `FORMULATION_v0.md` | The proposal as submitted, 2026-12-04 |
| `REVIEW_v0.md` | Assessment, verified items, ranked issues, deltas D1–D8 for v1, experiment plan, E0 results |
| `checks/examples.py` | Hand checks of the worked examples, and the realization-rule toy |
| `checks/p1_lp.py` | P1 and P1($\mathcal S$) as LPs on the 60 Anchor days, for $\rho\in\{0,0.1,0.2,0.3\}$ |
| `results/` | Captured stdout of every run listed below |

## Run log

| Date | Step | Command | Output | Status |
|---|---|---|---|---|
| 2026-12-04 | Example checks | `python3 unified/checks/examples.py` | `results/examples_stdout.txt` | Done |
| 2026-12-04 | E0: P1 / P1($\mathcal S$) LP | `python3 unified/checks/p1_lp.py` | `results/p1_lp_stdout.txt` | Done |
| — | E1: P2 (R1a, R2a, capacity shares) | — | — | Not started; waiting on deltas D2–D5 |

## Open decisions (see REVIEW_v0 §4)

1. Primary realization rule (R1a or R2a). Recommended: run both as treatments, with R1a as primary.
2. Whether to accept the absorption step (D3).
3. Whether P3/P4 also target the headroom violation (REVIEW_v0 §3.4), or stay with the energy floor only.
