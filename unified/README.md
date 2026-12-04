# Unified model: shared POI, wind–storage operators, reserve-energy compliance

The record for the unified optimization problem: P1 (centralized), P2 (compliant Nash), P3 (one potential violator) and P4 (two). Each version of the formulation is kept unchanged once it is reviewed. Later changes are written as deltas in a new version.

| File | Content |
|---|---|
| `FORMULATION_v0.md` | The proposal as submitted, 2026-12-04 |
| `REVIEW_v0.md` | Assessment, verified items, ranked issues, deltas D1–D8 for v1, experiment plan, E0 results (kept unchanged; corrections in `REVIEW_v0_external.md` §3) |
| `REVIEW_v0_external.md` | External review of v0/REVIEW_v0, our assessment, congestion re-check, corrections |
| `FORMULATION_v1.md` | **Current definition** (frozen 2026-12-04) and experiment plan E1–E8 |
| `checks/examples.py` | Hand checks of the worked examples, and the realization-rule toy |
| `checks/p1_lp.py` | P1 and P1($\mathcal S$) as LPs on the 60 Anchor days, for $\rho\in\{0,0.1,0.2,0.3\}$ |
| `checks/p1_congestion_recheck.py` | Binding vs wind-surplus congestion, deficit hours, discharge–curtailment lemma ($\rho=0.2$) |
| `results/` | Captured stdout of every run listed below |

## Run log

| Date | Step | Command | Output | Status |
|---|---|---|---|---|
| 2026-12-04 | Example checks | `python3 unified/checks/examples.py` | `results/examples_stdout.txt` | Done |
| 2026-12-04 | E0: P1 / P1($\mathcal S$) LP | `python3 unified/checks/p1_lp.py` | `results/p1_lp_stdout.txt` | Done |
| 2026-12-04 | E0b: congestion re-check | `python3 unified/checks/p1_congestion_recheck.py` | `results/p1_congestion_recheck_stdout.txt` | Done |
| — | E1–E8 (see FORMULATION_v1 §8) | — | — | Not started |

## Decisions (resolved 2026-12-04, see FORMULATION_v1 §1)

1. Realization: PR/CS × R1a/R2a as treatments; PR-R1a is the reference (continuity, not realism).
2. Absorption of POI-rejected wind: accepted (automatic, only when executed discharge is 0).
3. Violation: energy floor only (V1); power (V2) and POI headroom (V3) deferred.
4. P2 legal equilibrium uses robust (planned) compliance; P3 reports robust / actual / relaxed values.
