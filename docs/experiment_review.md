# Opponent updating and strategic violations

Both studies use the same five Anchor wind farms and the same 20 retrospective operating days, April 11–30, 2025. ANCHOR_WIND2 is the focal owner. Each comparison changes one decision rule within a study. Dollar differences across the two studies combine different market incentives.

## 1. Opponent recognition and the original-payoff rerun

Script 16 reuses the two hypotheses and the private censored observation from script 13, and replaces the zero-fee controller with the original equal-share AgentLP, realizations and fees. Five owners replan each hour and the focal treatment alone varies. With the original incentives, update minus frozen is −$2.85/day for WIND2 and changes 15 focal dispatches and zero peer dispatches. Update minus persistence is −$1,777.53/day. [Daily estimates and intervals](../results/matched_beliefs/paired_summary.csv)

### Earlier zero-fee experiment

Script 13 uses the direct battery controller, wind-only charging, terminal return, proportional acceptance and actual export revenue less discharge degradation. The controller sees its own wind and SOC, prices and its own previous requests and settlements. For positive requested export, a cut reveals the other owners' total requests. Full acceptance gives an upper bound. Neither observation identifies four separate owners.

Each observer uses its own wind capacity factor and other farms' nameplates to construct two possible aggregate request paths. Both paths track battery energy from its daily initial condition. On path A all peers charge below the training median price and discharge above the 75th percentile. On path B the largest peer uses the 25th and 99th percentiles instead. Each rule charges at equality with its lower threshold. These are specified response rules. No rival meter or actual rival SOC enters the forecast.

Let $b_t$ denote the pre-action probability of B. The controller uses $(1-b_t)Q^A_{-i,t:}+b_tQ^B_{-i,t:}$ in its remaining-day battery optimization. After observing its settlement, the updating owner uses a two-state prior $p=.02+.96b_t$ and posterior odds $pL_B/[(1-p)L_A]$. Exact observations use a Gaussian error likelihood with standard deviation 8% of rival nameplate. Bounds use the corresponding Gaussian CDF. Zero requests supply no likelihood information. The implementation evaluates one full-day trajectory per hypothesis, including after a switch; it does not reconstruct every possible switch-time SOC trajectory. All five owners choose simultaneously before seeing the hour's settlement.

| Experiment | Actual rival decisions | Comparison |
|---|---|---|
| Fixed policy | Four fixed A policies | Focal updates its A/B weight or keeps it at 0.5 |
| Unannounced switch | Largest rival switches A to B at hour 12 | Same pair, with no switch-time signal to the owner |
| Adaptive peers | Five owners replan with dynamic programming. The four peers update in both arms | Only the focal owner's weight-update rule changes |

The first two rows test recognition in a specified policy family. In the third, peers' actual dynamic programs can produce behavior outside the A/B family. Each arm also has a persistence reference. That comparison changes the forecast representation as well as the update.

| Regime | Focal update minus frozen ($/day) | Focal command changes over 480 hours |
|---|---:|---:|
| Fixed | 3.01 | 2 |
| Switch | 4.02 | 3 |
| Adaptive peers | 2.78 | 7 |

With adaptive peers, the day-paired bootstrap interval for the focal gain is [−0.09, 7.99] dollars/day. Comparing update to frozen changes **zero of 1,920 peer battery commands**. Their controllers receive their own feedback and replan, yet the focal treatment produced no measured response in their command choices. In the switch experiment 8/20 days reached probability 0.75 after noon, and 2/20 were already above it going into noon. Fixed-A days spent 2.4 hours/day above the same threshold. The data support limited action effects and weak discrimination for this owner. The experiment updates beliefs over two rules; the controller and those rules stay fixed. The four other focal-owner rotations remain untested here.

## 2. Can one owner profit from a violation?

Script 14 calls the original rolling five-owner game, cell D_P_EQ_FULL. Every owner has perfect wind and price foresight and the same access to rivals' plans across cases. The owners solve sequential best responses at each replanning hour; the POI controller then allocates physical cuts in proportion to requested exports. No owner learns. The $100/MWh attempted-overflow fee is split equally in this cell. It is a designed strategic charge. Keeping it fixes the original incentives for this comparison.

The focal owner has a 5.730951 MW upward reserve award, one-hour duration, and a 6.215782 MWh post-interval SOC requirement. Reserve headroom, physical SOC bounds, terminal return, and the common connection remain in force. The other four owners are unchanged. Fixed reserve payments cancel in paired differences. No reserve activation occurs.

For attempted overflow $V_t$, planned export $q_{it}$, accepted export $\widetilde q_{it}$ and realized discharge $\widetilde d_{it}$, the quantities used to select and evaluate an action are

$$
U_i^{plan}=\sum_t[\pi_t q_{it}-10d_{it}-100 V_t/5-0.001(c_{it}+d_{it}+r_{it})],
$$

$$
J_i^{energy}=\sum_t(\pi_t\widetilde q_{it}-10\widetilde d_{it}),\qquad
J_i^{net}=J_i^{energy}-\sum_t 100V_t/5.
$$

Collective accounts include both the sum of owner settlements and the sum of energy margins. Neither prices the reliability loss from unavailable reserves. Reserve deficit-duration is recorded separately in MWh-hours.

| Arm | Additional choice | Timing and comparator |
|---|---|---|
| Reserve floor removed | Owner may use energy backing the award. Discharge headroom still binds. | Compare with the same award and enforced floor. First solve a unilateral best response against the compliant opening profile. Then re-solve and settle the five-owner game. |
| Optional wind shutdown, fixed rival plans | Continue or shut down the wind unit for one hour; battery stays online | Compare the exact opening best response with each of 24 restricted responses against identical rival plans. All shutdown actions are feasible through voluntary curtailment and zero charging. Continuing wins ties. |
| Publicly binding wind shutdown | At opening choose continued operation or commit to one positive-wind hour offline | Solve a conditional opening game for every hour. Rank by focal planned payoff. Exercise above a designed $2 improvement and enforce at every subsequent replan. No outage payment, exemption or price change. |
| Required shutdown stress test | A positive-wind hour must be selected | Use the least costly hour against the opening rival profile, then let peers re-optimize. This estimates consequences when shutdown occurs. |

In both outage experiments the wind component loses all output and cannot charge storage. The battery keeps its existing energy and reserve duties. Representing the shutdown by full wind curtailment retains the original numerical activity charge. A claim that changes a contractual obligation, a whole-site outage, and a real equipment failure with a different repair duration would be different games.

### Paired results

Mean change from compliance, dollars per operating day. The first three monetary columns include congestion fees. The last column gives total accepted energy revenue less degradation.

| Arm | Focal net | Four peers' net | All owners' net | All owners' energy margin |
|---|---:|---:|---:|---:|
| Floor removed | +90.11 | −133.03 | −42.91 | +72.94 |
| Optional shutdown against fixed plans | 0 | 0 | 0 | 0 |
| Public commitment available | +24.08 | +138.73 | +162.81 | −2.31 |
| One shutdown required | −1,296.57 | +2,589.26 | +1,292.70 | −68.38 |

**Reserve.** The focal opening best-response gain averaged $145.02/day with rival plans fixed. After rolling responses and settlement its mean gain was $90.11/day (day-paired 95% interval $2.31 to $186.82). The four individual mean net changes were −$25.63, −$45.82, −$34.26 and −$27.32 for WIND1, WIND3, WIND4 and WIND5. The $133.03 combined peer loss has interval [−312.79, 27.85]. Total energy margin increased by $72.94/day; total congestion fees increased by $115.86/day. The floor was breached on 19 days, for 141 hours in total and 40.06 MWh-hours of deficit per day. Of 28 deficit onsets, 22 occurred at or above the training upper-quartile price of $34.285/MWh. Deficits can persist into later, lower-price hours.

**Outage.** None of the 480 shutdowns improved the exact unilateral opening objective against fixed rival plans. Allowing a public commitment changed the selected opening profile on April 21. Committing to hour 10 at $6.84/MWh gave a planned gain of $228.84 with responding peers and a planned loss of $46.23 against fixed peers. On that date focal net settlement increased $481.58, four peers together gained $2,774.63, and aggregate energy margin fell $46.22. Restarting the April 21 opening games from the compliant profile moves the preferred hour from 10 to 23. Hour 10 then gives a planned loss of $46.19 and hour 23 gives a planned gain of $84.14. The $481.58 realized gain applies to the original hour-10 selection. Script 17 settles the alternative hour-23 schedule: WIND2 gains $561.87 versus compliance, and a matched physical wind fault also gains $561.87. The other 19 days selected continued operation. Requiring an outage every day changes the frequency, private incentive and external effects. Those stress losses cannot be attributed to a freely choosing owner.

### What a monitor can establish

1. For each metered post-interval SOC, compute $v_t=\max(0,6.215782-s_{t+1})$ MWh using the unrounded floor. Flag when $v_t>10^{-6}E_i$. With accurate telemetry and known commitment, the measurement establishes a reserve shortfall. The record cannot reveal whether the software constraint was removed on a day when it never binds.
2. For a reported wind shutdown, record the declaration, realized wind output, battery discharge, market price and peer response. Script 17 pairs the event with physical wind unavailability at the same announced time and re-solves both rolling games. Both causes give zero event-hour wind generation. Hour 23 produces nearly identical accepted-export trajectories (maximum difference 0.00043 MW); hour 10 produces different selected profiles (36.28 MW maximum difference). Telemetry can establish the loss of wind output even when the battery still exports. Confirming cause requires independent trip or equipment records. An intentional physical trip may also require evidence about the operator's actions. The historical data contain no matched fault-cause labels for estimating detection accuracy.

## 3. Which prior experiments answer which questions?

| Prior code and runs | Use in this project | Question answered |
|---|---|---|
| 07, decentralized perfect and forecast cells; FULL, PRICE, NONE; equal and injection shares | Keep as operating-game benchmarks. Use EQ/FULL within the paired violation study. | Effects of information, foresight and fee allocation under the original payoff. Decentralized perfect information already exists. |
| 07, central perfect and forecast | Keep for attainable fleet energy margin | Value of coordination. A central dispatch cannot measure a unilateral gain. |
| 08, fixed rivals, oracle, persistence and fitted aggregate forecast | Keep for forecast accuracy and conditional information benchmarks | Whether a better aggregate forecast helps a focal controller against the specified rivals. |
| 09, simultaneous forecasting with daily refits | Keep for effects of refreshing an aggregate forecast | Forecast coefficients update after a day of observations. Rival behavior rules are not individually identified. |
| 10, particle prior/filter/reset | Keep for latent SOC tracking under aggregate metering | Whether observations change state estimates and economic outcomes. These estimates are distinct from an operator's accurate SOC telemetry. |
| 11–12, DP and DQN, history and masked-history variants | Keep DP and persistence as controls; retain DQN as an economic comparison | Battery scheduling and incremental value of observation history. DQN evaluation freezes weights. |
| 05, forecast-error calibration, imposed withholding ROC and deterrence grids | Keep calibration as a possible noise reference; exclude the ROC and deterrence estimates from claims about either new deviation | Detection of an imposed output reduction under a specified noise model. No deviator selects the action and peers do not respond in that calculation. |
| Single-owner reserve formulation | Reuse award, duration, headroom, floor and terminal conventions | Defines the obligation. The five-owner rerun supplies the missing peer and collective outcomes. |

## 4. Review sequence and reproduction

| Check | Acceptance criterion |
|---|---|
| Information | Within each pair, an owner receives the same categories of observations at the same times. Evaluation-only true rival SOC stays outside dispatch. |
| Decision | Name the owner, feasible extra action, baseline, payoff, time of selection, and whether others observe a binding commitment. |
| Incentive | Evaluate the option against the no-event action. Separate fixed-rival gain from gains after others replan and from a mandatory event. |
| Execution | Check the original realization, line limit, SOC, unchanged discharge headroom, terminal return and per-hour convergence. |
| Attribution | Compare the same days. Record each owner, peers jointly, the sum of net settlements, energy margin and reserve deficit. Compare peer commands directly to demonstrate a response. |
| Monitoring | State the available measurements, the compliant or genuine-fault counterpart and exactly what the observation can identify. |
| Uncertainty | Resample the 20 paired days (10,000 draws, seed 6974). Report rare events individually. Serial weather dependence and equilibrium selection limit generalization. |

From the repository root:

```sh
PYTHONPATH=code python code/scripts/13_opponent_updates.py
PYTHONPATH=code python code/scripts/14_strategic_violations.py
python code/scripts/15_audit_experiments.py
PYTHONPATH=code python code/scripts/16_matched_belief_game.py
PYTHONPATH=code python code/scripts/17_monitor_records.py
PYTHONPATH=code python -m pytest -q
```

Hourly observations, settlements, the 480 outage rankings and day-paired summaries are under [opponent_updates](../results/opponent_updates/) and [strategic_violations](../results/strategic_violations/).
