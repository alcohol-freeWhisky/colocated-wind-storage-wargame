# Five wind farms on one connection

Five owners sell electricity at the same hourly price and share a 156.95 MW connection. Each controls its own wind and battery. When total requested export exceeds the line rating, each positive exporter receives the same fraction of its request. This gives the project four questions. How much does joint scheduling improve fleet earnings? How much rival information does an individual owner need? Can an owner infer enough from its own settlements to change its decisions? What happens when an owner gains an additional operating strategy that may violate an obligation?

| Question | Minimum comparison | Evidence |
|---|---|---|
| 1. Who schedules the batteries? | One fleet planner and five self-interested owners with full information | Original 60-day simulation |
| 2. What must each owner know? | Same five-owner game with zero assumed rival exports, aggregate rival requests, or individual rival plans | Original 60-day simulation; the full-information case also serves question 1 |
| 3. Does updating beliefs matter? | Frozen and updated beliefs under the same controller; compare commands of both the focal owner and its peers | 20 days under the original fee and best-response solver; fixed and switched policies give separate recognition diagnostics |
| 4. Can a deviation pay, whom does it affect, and what can the monitor verify? | Compliant five-owner game paired with one owner's reserve-floor relaxation or optional one-hour wind shutdown | 20-day matched runs, same price and wind records as question 3 |

## 1. Centralized and decentralized operation

Let $q_{it}$ denote requested export, $\widetilde q_{it}$ accepted export and $\widetilde d_{it}$ realized discharge. The common measure of operating value is

$$
J^{energy}=\sum_{i,t}(\pi_t\widetilde q_{it}-c_i^{deg}\widetilde d_{it})\Delta t.
$$

The planner jointly schedules the five batteries and enforces the line limit in its plan. In the decentralized game each owner chooses a best response; the physical controller enforces the limit at delivery. Use the original equal-share cell throughout questions 1, 2 and 4. Each owner in that cell pays one fifth of the designed $100/MWh fee on attempted overflow. Wind and prices have perfect foresight in both scheduling comparisons. Full information for decentralized owners still leaves five distinct payoff objectives.

| Original cell | Mean fleet operating value ($/day) | Attempted overflow (MWh/day) |
|---|---:|---:|
| Central planner, C_P | 61,950.65 | 0.00 |
| Five owners, D_P_EQ_FULL | 61,357.58 | 154.09 |

Joint scheduling gained **$593.07/day** over this decentralized arrangement. Both obeyed the physical limit at delivery. The earlier reported **$149.47/day** gap used injection-weighted fees. Its decentralized comparator was D_P_INJ_FULL. [Original cell results](../results/tables/design_matrix_summary.csv)

## 2. How much opponent information is valuable?

Hold decentralized control, equal fees, foresight and operating days fixed. The original solver calls each owner's best response with the other owners' aggregate request path. FULL constructs it from individual plans; PRICE supplies the aggregates directly; NONE substitutes zeros.

| Information at the time of planning | Mean fleet operating value ($/day) | Attempted overflow (MWh/day) |
|---|---:|---:|
| Zero assumed rival exports | 60,014.90 | 460.14 |
| Aggregate rival requests | 61,357.58 | 154.09 |
| Individual plans available | 61,357.58 | 154.09 |

Access to the aggregate path gained **$1,342.68/day** relative to the zero-rival assumption. The extra owner identities added **$0** because the payoff uses the sum. This answers the full-information question for the original stage game. It also gives learning a specific target: future aggregate requests. Past settlements give only partial observations. With line capacity $K$ and positive own request, a proportional cut reveals

$$
Q_{-i,t}=Kq_{it}/\widetilde q_{it}-q_{it}.
$$

Full acceptance gives $Q_{-i,t}\le K-q_{it}$; a zero own request supplies no such bound. These observations arrive after dispatch. [Original best-response inputs](../code/wargame/solvers/game.py) · [Original cell results](../results/tables/design_matrix_summary.csv)

## 3. Does learning a rival's behavior change anyone's decision?

ANCHOR_WIND2 uses its own wind, SOC, prices and metering history to weight two rival price-response rules. The rules give different charge and discharge schedules and therefore different SOC and request paths. Each hour the owner selects a battery command using the weighted request forecast. After settlement it can update the weights and plan again. The control arm uses the same two paths and optimizer with weights fixed at 50/50. The four peers have the same decision rules across each pair.

The main learning run retains the original equal overflow fee, wind and price foresight, continuous battery choices, pro-rata settlement and terminal condition from section 2. Five owners now plan simultaneously against forecasts instead of receiving current rival plans during best-response sweeps. Each solves the original owner LP once per hour. All four peers update in every run. Only WIND2's forecast treatment changes.

| WIND2 forecast treatment | Economic comparison against updating |
|---|---|
| Two rival-rule templates, weights held at 50/50 | Measures the value of changing beliefs after settlement |
| Last inferred aggregate rival request, held constant across the remaining hours | Measures the value of the complete two-template predictor relative to a simple forecast |

Updating the two weights changed WIND2's planned charge, discharge or curtailment in **15 of 480 hours** compared with freezing the weights. None of the four peers changed those planned controls across **1,920 peer-hours**. WIND2's realized net settlement changed by **−$2.85/day**, with a day-paired bootstrap interval of **−$23.89 to +$14.42**. Peer settlement changed by +$20.43/day even though their controls stayed the same: realized allocations and fees depend on the joint request. Against persistence, the complete two-template method earned WIND2 **$1,777.53/day less** (interval −$2,968.12 to −$762.14). That comparison changes the entire forecast. Only the frozen-weight pair isolates updating. [Original-payoff paired results](../results/matched_beliefs/paired_summary.csv)

For a recognition check under the same fee and focal LP, one scripted rival switches from A to B at noon. WIND2's posterior reaches 75% for B after noon on 8/20 switch days, versus 5/20 matched fixed-A days. Two switch days were already above the threshold going into noon. The fixed-A control averages 2.70 above-threshold hours/day. These records show limited separation of a known switch from a false alarm. In the all-adaptive game the real peer controllers can depart from both templates. Beliefs reset daily; this experiment measures intraday updating of two specified rules. [Matched switch diagnostics](../results/matched_beliefs/recognition.csv)

## 4. Which deviations pay, and what can the monitor verify?

Return to the five-owner, equal-fee, full-information game of question 1 and switch learning off. Keep the four peers, shared line, price-taking behavior and rolling best responses. WIND2 receives a fixed 5.73 MW reserve obligation for one hour of delivery, requiring 6.22 MWh at each interval end. The matched compliant game enforces that floor. Every arm keeps the same award, discharge headroom and daily terminal return.

First give WIND2 just one additional option. Then evaluate its **own** opening incentive, let all owners replan, and measure each owner's **realized** settlement. Net settlement deducts allocated congestion fees from operating value. The monitor sees the resulting record after operation.

| Additional option | Focal net change | Four peers combined | All owners, net | Fleet operating value |
|---|---:|---:|---:|---:|
| Ignore the reserve SOC floor | +$90.11/day | −$133.03/day | −$42.91/day | +$72.94/day |
| Shut down wind for one hour against fixed rival plans | $0 | $0 | $0 | $0 |
| Announce a binding one-hour wind shutdown before peers plan | +$24.08/day | +$138.73/day | +$162.81/day | −$2.31/day |

**Reserve.** Removing the floor improved WIND2's opening best response by $145.02/day on average against fixed rivals. In rolling settlement the four peers' individual average changes were −$25.63, −$45.82, −$34.26 and −$27.32/day (WIND1, 3, 4 and 5). Their combined loss has a paired interval from −$312.79 to +$27.85/day. The fleet produced more energy margin but paid more congestion fees. Reserve shortfall occurred on 19/20 days; 22 of the 28 shortfall episodes began at a high price. Accurate SOC telemetry and the contract identify each deficient hour directly through $[s^{req}_{i,t+1}-s_{i,t+1}]_+$. This measures unavailable reserve energy; an actual reserve call and its cost were outside the experiment.

**Wind outage.** With fixed rival plans, voluntarily shutting off the wind unit duplicates an existing feasible action: curtail all wind and stop charging for that hour. None of 480 candidate hours improved the opening best response. A public, binding commitment can change peer schedules. It was selected on **one day**, April 21. In the default initialization, hour 10 was selected. WIND2 gained $481.58 at settlement, its four peers together gained $2,774.63 and fleet energy margin fell $46.22. Restarting the opening games from the compliant profile changed the preferred outage hour from 10 to 23. The specific hour and resulting profit depend on the selected equilibrium. This experiment models wind shutdown with the battery still online and no exemption from reserve obligations.

### What the monitor can verify

| Monitor's record | Matched control | Result |
|---|---|---|
| Metered post-interval SOC and awarded reserve | 480 compliant owner-hours and 480 hours with the floor relaxed | 0 compliant flags and 141 shortfall flags. One of the 20 relaxed days stayed above the floor all day. |
| Wind generation, grid export and battery records | On April 21 replace strategic wind shutdown with physical wind unavailability at the same hour; both schedules are known at opening | At both tested event hours the two causes gave zero focal wind generation. For hour 23 the whole-day accepted-export traces differed by at most 0.00043 MW across all farms. For hour 10 the chosen operating profiles differed by up to 36.28 MW. |

The SOC flag uses only the contractual floor and metered energy. It detects realized shortfalls under accurate telemetry. The other 339 relaxed-arm hours met the floor within tolerance. For wind, the hour-23 rerun increased WIND2's settlement by $561.87 relative to compliance **under either cause**, including the genuine-fault control. Neither profit nor zero output establishes intent. The hour-10 difference shows how the solver-selected schedules can vary even when the event-hour wind production agrees. The comparison is conditional on the same advance notice; it does not model a surprise trip. Fault attribution requires independent equipment or operating records. [Monitor records and matched settlements](../results/monitor_records/) · [Opening outage choices](../results/strategic_violations/outage_options.csv)

## Evidence retained outside the main comparisons

The forecast-error, persistence and oracle runs establish forecasting benchmarks. Particle filtering tests hidden SOC estimation. DP and DQN compare battery controllers; the trained DQN is frozen at evaluation. These results address narrower questions than the paired strategy update in section 3. The old withholding ROC injects an export reduction after dispatch; it supplies no evidence of profitable deviation, peer losses or fault attribution. A mandatory-shutdown run measures the consequences of imposing one outage daily and belongs outside the voluntary incentive comparison. Source audits, the full experiment inventory, equations and reproduction commands are in the [technical appendix](experiment_review.md).
