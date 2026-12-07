# Five wind farms on one connection

Five owners sell electricity at the same hourly price and share a 156.95 MW connection. Each controls its own wind and battery. When total requested export exceeds the line rating, each positive exporter receives the same fraction of its request. This gives the project four questions. How much does joint scheduling improve fleet earnings? How much rival information does an individual owner need? Can an owner infer enough from its own settlements to change its decisions? What happens when an owner gains an additional operating strategy that may violate an obligation?

| Question | Minimum comparison | Evidence |
|---|---|---|
| 1. Who schedules the batteries? | One fleet planner and five self-interested owners with full information | Original 60-day simulation |
| 2. What must each owner know? | Same five-owner game with zero assumed rival exports, aggregate rival requests, or individual rival plans | Original 60-day simulation; the full-information case also serves question 1 |
| 3. Does updating beliefs matter? | Frozen and updated beliefs under the same controller; compare commands of both the focal owner and its peers | 20-day matched runs; fixed and switched policies check whether the inferred rule is recognizable |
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

This branch uses accepted-export revenue less degradation with zero overflow fee in both arms. The experiment isolates updating within that incentive setting. The $1,342.68 information contrast in question 2 measures a different payoff, different observations and a different sample.

| Actual peer behavior | Focal gain from updating ($/day) | Focal command changes in 480 hours |
|---|---:|---:|
| Fixed threshold policies | +3.01 | 2 |
| Largest rival switches threshold policy at noon | +4.02 | 3 |
| All peers update and replan | +2.78 | 7 |

In the switch test the posterior reached 75% for the second rule after noon on 8 of 20 days. Two days already crossed that threshold going into noon. With fixed opponents it exceeded the same threshold for 2.4 hours/day. The owner's settlement identifies aggregate congestion more readily than the identity or SOC of the rival causing it.

In the all-adaptive game the focal owner changed **7** commands and the other four changed **0 of 1,920** commands relative to freezing the focal belief. The focal profit interval was **−$0.09 to +$7.99/day** by paired day bootstrap. The code permits feedback in both directions. These runs show a few changes by the focal owner and no downstream change in peer command choices. Updating selects between specified behavior models; it does not discover arbitrary new policies or train the controller during evaluation. [Hourly owner and peer decisions](../results/opponent_updates/observers.csv) · [Paired results](../results/opponent_updates/paired_summary.csv)

## 4. Which deviations pay, and what can the monitor verify?

Return to the five-owner, equal-fee, full-information game of question 1 and switch learning off. Keep the four peers, shared line, price-taking behavior and rolling best responses. WIND2 receives a fixed 5.73 MW reserve obligation for one hour of delivery, requiring 6.22 MWh at each interval end. The matched compliant game enforces that floor. Every arm keeps the same award, discharge headroom and daily terminal return.

First give WIND2 just one additional option. Then evaluate its **own** opening incentive, let all owners replan, and measure each owner's **realized** settlement. Net settlement deducts allocated congestion fees from operating value. The monitor sees the resulting record after operation.

| Additional option | Focal net change | Four peers combined | All owners, net | Fleet operating value |
|---|---:|---:|---:|---:|
| Ignore the reserve SOC floor | +$90.11/day | −$133.03/day | −$42.91/day | +$72.94/day |
| Shut down wind for one hour against fixed rival plans | $0 | $0 | $0 | $0 |
| Announce a binding one-hour wind shutdown before peers plan | +$24.08/day | +$138.73/day | +$162.81/day | −$2.31/day |

**Reserve.** Removing the floor improved WIND2's opening best response by $145.02/day on average against fixed rivals. In rolling settlement the four peers' individual average changes were −$25.63, −$45.82, −$34.26 and −$27.32/day (WIND1, 3, 4 and 5). Their combined loss has a paired interval from −$312.79 to +$27.85/day. The fleet produced more energy margin but paid more congestion fees. Reserve shortfall occurred on 19/20 days; 22 of the 28 shortfall episodes began at a high price. Accurate SOC telemetry and the contract identify each deficient hour directly through $[s^{req}_{i,t+1}-s_{i,t+1}]_+$. This measures unavailable reserve energy; an actual reserve call and its cost were outside the experiment.

**Wind outage.** With fixed rival plans, voluntarily shutting off the wind unit duplicates an existing feasible action: curtail all wind and stop charging for that hour. None of 480 candidate hours improved the opening best response. A public, binding commitment can change peer schedules. It was selected on **one day**, April 21. In the selected run WIND2 gained $481.58 at settlement, its four peers together gained $2,774.63 and fleet energy margin fell $46.22. Restarting the opening games from the compliant profile changed the preferred outage hour from 10 to 23. The specific hour and resulting profit depend on the selected equilibrium. This experiment models wind shutdown with the battery still online and no exemption from reserve obligations.

A monitor can verify that wind output fell. A genuine equipment failure producing the same shutdown schedule, telemetry and settlement would look identical in these market records. Timing and profit alone cannot establish a false claim or intent. Equipment trip records and independent operating records would be needed to investigate cause. [Paired settlements](../results/strategic_violations/paired_summary.csv) · [Opening outage choices](../results/strategic_violations/outage_options.csv)

## Evidence retained outside the main comparisons

The forecast-error, persistence and oracle runs establish forecasting benchmarks. Particle filtering tests hidden SOC estimation. DP and DQN compare battery controllers; the trained DQN is frozen at evaluation. These results address narrower questions than the paired strategy update in section 3. The old withholding ROC injects an export reduction after dispatch; it supplies no evidence of profitable deviation, peer losses or fault attribution. A mandatory-shutdown run measures the consequences of imposing one outage daily and belongs outside the voluntary incentive comparison. Source audits, the full experiment inventory, equations and reproduction commands are in the [technical appendix](experiment_review.md).
