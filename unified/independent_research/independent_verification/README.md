# Independent Wind Shared Line verification

## Scope and data

Independent experiments run in the chat execution environment; no GitHub changes. Repository remote `nico` inspected at commit `10808ae63c1d288e1ba431582cf97d8e7e17c27d`. Local unpushed v1 was not available. Real-data inputs are extracted from the committed processed files, not newly downloaded raw reports:
- `data/processed/wind_hourly.parquet` blob `de83cc43470cfa4436fd9c84231d798e2c7a60c5`: Anchor Wind 1–5, hourly W_avail (SCED HSL proxy).
- `data/processed/prices_hourly.parquet` blob `43e93b95faaa0c6e87bf77a4751a1c25fa9b0d2a`: HB_WEST RT and DA.
- `data/processed/resources.csv` blob `0b3cb84967ba6b3f4f2d42392b7758ca6dc6afca`: nameplate proxy.

All 1,440 hours of 60 complete days (2025-03-01 through 2025-04-30 excluding 2025-03-09 DST transition) included. `packed.txt` contains six encoded ten-day blocks; `unpack.py` verifies each against a checksum calculated directly from the connector-extracted values and writes `anchor_hourly.csv`. This is an exact reproduction to the processed input precision; hashes are transfer checks, not cryptographic provenance claims. Original raw ERCOT records were not re-downloaded. Official report IDs: SCED NP3-965-ER, RT hub NP6-785-ER, DA hub NP4-180-ER. The model uses real historical prices and wind proxies, but the hypothetical owners, export rights, battery allocations, and reserve awards are not historical claims. 

## Baseline

Five independent hypothetical operators; nameplates [16, 98.8095, 88.80175, 38.7, 19.275] MW; P=0.29 N, E=1.5 P, charge/discharge efficiency .922, wear $10/MWh discharged, K=.6 sum N, initial/terminal SOC at least .5 E, wind-only charging, H=rho P, reserve floor H/.922, energy line K^E=K-sum H; battery power limit P-H. Common price-taking energy objective, fixed reserve revenue omitted as a constant, no enforcement or reserve activation. Hourly perfect foresight unless specifically labelled DA-price sensitivity. Separate 24-hour episodes except two continuous segments. Reserve energy deficit is measured at post-interval endpoints, not continuous deficit-duration.

C0 = fixed net energy entitlements proportional to nameplate. C1 = weighted water filling with redistribution, also nameplate weights. PR = proportional requested exports. Priority 1 = wind curtailed first, priority 2 = discharge cancelled first; automatic rejected wind absorption when executed discharge is zero. Planned physical feasibility under full acceptance, actual SOC is propagated; clipped charge becomes curtailment so requests remain invariant. Compliant legal equilibria use planned reserve compliance. C1: exact best response via LP, because own accepted export is min(own request, cap determined by rivals), and any attainable feasible realized trajectory is itself a feasible fully accepted request. Hence actual-only vs planned-floor best-response flexibility gap is zero under C1. PR: piecewise chord/tangent MILP outer relaxation + exact feasible candidate evaluation; lower and upper bounds on original objective, not a claim that approximate MILP is exact. Outer model relaxes zero-discharge switch to permit omission of absorption, which preserves a valid upper bound; original candidate evaluation always applies actual rules. All certified equilibria checked against the same fixed final profile; no assertion of uniqueness or global game-theoretic equilibrium outside the tested strategy class. Pair games hold other three operators fixed and permit the selected two to reoptimize.

## How to reproduce

Python 3, numpy, pandas, scipy 1.17.0 (HiGHS). From the directory:

```
python unpack.py
OPENBLAS_NUM_THREADS=1 python audit.py
OPENBLAS_NUM_THREADS=1 python game.py
OPENBLAS_NUM_THREADS=1 python diagnostics.py
OPENBLAS_NUM_THREADS=1 python pr_bound.py
OPENBLAS_NUM_THREADS=1 python pr_pilot.py
OPENBLAS_NUM_THREADS=1 python pr_extended.py
OPENBLAS_NUM_THREADS=1 python robustness.py
python summarize.py
```

PR is a selected ten-day pilot, not a representative random sample or full 60-day PR study. `pr_pilot.py` covers March 29 and April 7; `pr_extended.py` covers eight more dates, and all 10 pairs on March 10 and April 11 under both priorities. Some individual actual-compliance bounds are wide; keep intervals. There is one failed PR legal equilibrium (April 25 priority 1) with lower deviation bound $1.3829 and upper $2.2792, after five sweeps; do not treat it as a certified equilibrium. PR only used planner initialization in these runs. No actual enforcement design, actual reserve award reconstruction, resource-node price retrieval, full stochastic game, actual historical misconduct detection, or real site contract verification. DA-price sensitivity still has oracle wind; it is not a realistic causal forecast experiment.

## Output files

- `planner_daily.csv`: 3,960 LP cases, reserves 0/10/20/30%, all individual and pair relaxations at 20%, unrestricted shared line, fixed rights, nonbinding line.
- `individual_daily.csv`: operator-level value and deficit in 20% LP cases.
- `planner_hourly.csv`: compliant and all-floor-relaxed SO trajectories.
- `planner_duals.csv`: reserve-floor and line duals for 20% SO compliant LP; terminal bound reported separately by setting terminal reserve-floor marginal to zero (terminal return dominates).
- `c1_equilibria.csv`: 720 legal equilibria, all <=$0.02 maximum unilateral gain.
- `c1_deviations.csv`: 600 one-operator cases (both priorities), baseline selection highest J among three certified starts, ties deterministic order. Operator indices are zero-based.
- `c1_full_pairs.csv`: 3,600 restricted two-player equilibrium runs (all ten pairs, 60 days, 2 priorities, 3 starts). Zero-based indices.
- `c1_hourly_complete.csv.gz`: 7,200 hourly unilateral records for primary C1 priority 1; operator indices one-based. This records both deficit and incremental dispatch so they are not conflated.
- `robustness_daily.csv`: 660 C1 cases across eleven settings (including base and DA-only price forecast), all certified <=$0.02. `continuous_segments.csv`: SO/C0 centralized multi-day sensitivity split around the DST day.
- `pr_pilot_*`, `pr_extended_*`: certified-bound PR pilot results, explicitly flag failed legal equilibrium. For `pr_extended_dev.csv`, `flex_L/U` and `viol_L/U` bound the difference between respective optimization values; `gain` is the feasible relaxed candidate's improvement relative to the legal profile, which can differ from the strict violation component. `pr_extended_pairs.csv` interactions are based on achieved payoff changes (not mathematically exact due to bounded approximate best responses).
- `*_log.txt`, `*.log`: console records. `summary.txt` is generated from result CSVs.

## Principal conclusions

At rho=.2, SO $58,294.71/day; C0 $57,530.43; C1 $58,114.20; NC $68,735.50. Fixed rights are separable and independent optimizations exactly match the constrained planner; C1 recovers $583.77/day, 76.4% of C0 gap. SO all floor relaxed +$604.13/day; C0 sum unilateral +$605.40/day; C1 sum unilateral +$624.13/day. C1 is not a claim about actual ERCOT or CAISO water-filling practice. C1 coordination gap at oracle sensitivity settings ranges 0.14–0.43% of matched SO value. Under C1 priority 1, 206/300 unilateral gains exceed $1, 41 of those have negative aggregate rival payoff, 26 have negative collective value change. Across pair-day outcomes average interaction -$1.68 (range -$171.45 to +$32.90). All matched planner gaps nonnegative within numerical error. PR selected days establish that proportional allocation can yield material inefficiency even without reserve violations; some apparently illegal gains from relaxing planned floor are actually legal scheduling flexibility. One need not manufacture an illegal game to observe request-allocation inefficiency.

## Additional checks and computation limits

The separate multistart proportional pilot (`pr_game.py pilot`, using `proportional.py`) was stopped after 7 of its ten scheduled dates due to the run budget; only completed dates are in the CSVs. 75/84 legal starts and 133/140 restricted pair cases certified at $1. All completed legal settings had at least one certified start. Uncertified starts/pairs are explicitly flagged; incomplete dates are not zero outcomes. The initial 10-day PR pilot and this multistart pilot overlap, so their sample counts should not be added. `pr_pilot_equilibria.csv`, `pr_pilot_unilateral.csv`, `pr_pilot_pairs.csv`, `pr_pilot_hourly.csv` are outputs of the multistart pilot. Pair cases there use one legal start, not three. The full 60-day PR study, complete information experiment and actual reserve enforcement simulation remain unfinished.

`grid_check.py` enumerates 2,482–2,626 feasible quarter-MW schedules per toy configuration; all enumerated objectives are below certified continuous upper bounds. `enforcement.py` tests hypothetical per-MWh-hour endpoint-deficit charges in C0 (not ERCOT penalties); results in `enforcement_daily.csv`. `capacity_game.py` is a separately implemented engine and random property test; `game_multistart.py` is the exact LP C1 multistart experiment. `anchor_inputs.csv` is the timezone-labelled transfer of processed data; `anchor_hourly.csv` is the exact experiment input.

Additional reproduction commands:
```
OPENBLAS_NUM_THREADS=1 python grid_check.py
OPENBLAS_NUM_THREADS=1 python enforcement.py
OPENBLAS_NUM_THREADS=1 python proportional.py
OPENBLAS_NUM_THREADS=1 python pr_game.py pilot
```
The last command reruns all ten pilot dates and may take substantial CPU time. Results can vary numerically within solver tolerances.
