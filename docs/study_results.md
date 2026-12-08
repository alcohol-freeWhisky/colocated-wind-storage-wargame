# Model and results

Five Anchor wind farms sell energy at the ERCOT West Hub real-time price. Each controls its own battery. The first two comparisons use 60 complete operating days from March 1 through April 30, 2025. The learning and compliance experiments use April 11–30 from the same sample. WIND2 is the focal owner throughout those 20-day comparisons.

## Operating model

For owner $i$ in hour $t$, available wind $W_{it}$ can be exported, curtailed ($r_{it}$), or used to charge the battery ($c_{it}$). Discharge $d_{it}$ increases the export request $q_{it}$. With one-hour intervals,

$$
q_{it}=W_{it}-r_{it}-c_{it}+d_{it},\qquad
s_{i,t+1}=s_{it}+\eta_c c_{it}-d_{it}/\eta_d.
$$

Charging uses wind only: $0\le c_{it}+r_{it}\le W_{it}$. Charge and discharge each have power limit $P_i$, physical SOC lies in $[0,E_i]$, and closing SOC must reach the initial level. The realization step removes simultaneous charging and discharging. Define $Q_t=\sum_i q_{it}$ and attempted overflow $V_t=[Q_t-K]_+$. For $Q_t>0$ the accepted export is

$$
\widetilde q_{it}=q_{it}\min(1,K/Q_t).
$$

At zero total request all exports are zero. The controller cuts wind first, then discharge if the battery can retain the energy. Let $\widetilde d_{it}$ denote realized discharge. Each owner's planned objective, realized operating margin and realized net settlement are

$$
U_i=\sum_t\left[\pi_t q_{it}-10d_{it}-100V_t/5-0.001(c_{it}+d_{it}+r_{it})\right],
$$

$$
J_i=\sum_t(\pi_t\widetilde q_{it}-10\widetilde d_{it}),\qquad
J_i^{net}=J_i-\sum_t100V_t/5.
$$

The centralized planner enforces $Q_t\le K$ in its plan. Decentralized owners replan hourly and split the modeled overflow fee equally. All four comparisons use perfect foresight of the owner's wind and market prices.

| Input | Source or setting |
|---|---|
| Hourly prices and wind | ERCOT West Hub real-time prices and hourly mean SCED high sustained limits |
| Nameplate proxy $N_i$ | Resource-specific 99.5th percentile of high sustained limit |
| Battery sizing | $P_i=0.29N_i$, $E_i=1.5P_i$; calibrated to co-located Anchor storage |
| Battery operation | 50% initial SOC; $\eta_c=\eta_d=0.922$; degradation $10/MWh discharged |
| Connection and fee | $K=0.6\sum_i N_i=156.95$ MW; $100/MWh of attempted overflow |
| Game solver | Sequential best responses, damping 0.5, maximum unilateral improvement $1/day at convergence |

[Configuration](../config/base.yaml) · [Physical realization](../code/wargame/solvers/realize.py)

## 1. Centralized and decentralized dispatch

| Decision maker | Fleet operating margin ($/day) | Attempted overflow (MWh/day) |
|---|---:|---:|
| Central planner | 61,950.65 | 0.00 |
| Five fully informed owners | 61,357.58 | 154.09 |

Joint scheduling gained $593.07/day. Both arrangements respected the connection limit at delivery. [Daily paired results](../results/coordination_information/daily.csv)

## 2. Rival information

Keep decentralized ownership and settlement fixed. Mean fleet operating margin was $60,014.90/day when each owner assumed zero rival exports and $61,357.58/day with the aggregate rival request path. Providing individual plans gave the same result: the best response uses their sum. The aggregate path reduced attempted overflow from 460.14 to 154.09 MWh/day. [Cell means](../results/coordination_information/summary.csv)

## 3. Learning from private settlements

Owners choose simultaneously. After a proportional cut, own positive request and accepted export reveal $Q_{-i,t}=Kq_{it}/\widetilde q_{it}-q_{it}$. Full acceptance gives the upper bound $Q_{-i,t}\le K-q_{it}$. A zero request supplies no observation.

Each owner approximates rival wind using its own wind capacity factor. Rule A charges at or below the March median price and discharges above the 75th percentile. Under hypothesis B the largest rival uses the 25th and 99th percentiles instead. Both forecasts propagate battery energy. Owners start each day with probability 0.5 on B. After each hour the prior for the update is $p=0.02+0.96b_t$. Posterior odds equal prior odds times $L_B/L_A$, using a Gaussian density for a revealed request and its CDF for an upper bound. The error scale is 8% of rival nameplate. Each owner solves the same dispatch problem using its probability-weighted forecast for the remaining hours.

| Comparison for WIND2 | Result over 20 days |
|---|---|
| Update the weights vs freeze at 50/50; four peers update in both arms | 15 changed focal dispatches in 480 hours; zero changed peer dispatches in 1,920 peer-hours. Mean focal net change −$2.85/day, paired 95% interval [−$23.89, +$14.42]. |
| Two-rule predictor vs holding the last inferred aggregate request constant | The two-rule predictor earned $1,777.53/day less. This comparison changes the forecast as well as its update. |
| Recognize a scripted noon switch vs a fixed-policy control | The probability of B reached 75% after noon on 8/20 switch days and 5/20 fixed-policy days. |

Beliefs reset daily. The recognition check has a known switch; in the dispatch comparison all five owners re-optimize and can depart from either hypothesized rule. Intervals resample paired operating days (10,000 draws, seed 6974). [Paired earnings](../results/matched_beliefs/paired_summary.csv) · [Switch records](../results/matched_beliefs/recognition.csv)

## 4. Strategic violations and monitoring

Learning is off. Give WIND2 a fixed upward reserve award $H=0.2P_i=5.73$ MW for one hour of delivery. Compliant operation requires $d_{it}+H\le P_i$ and post-interval SOC $s_{i,t+1}\ge H/\eta_d=6.22$ MWh. Fixed reserve payments cancel in paired comparisons. Wind, prices, the four peers, terminal SOC and fee allocation are common across arms.

| Focal option vs compliance | WIND2 net | Peers' net | Fleet net | Fleet operating margin |
|---|---:|---:|---:|---:|
| Relax reserve SOC floor, retain discharge headroom | +$90.11 | −$133.03 | −$42.91 | +$72.94 |
| Optional one-hour wind shutdown, fixed rival plans | $0 | $0 | $0 | $0 |
| Public binding shutdown before peers plan | +$24.08 | +$138.73 | +$162.81 | −$2.31 |

Values are mean dollars per operating day. More energy revenue can coincide with lower fleet net earnings because attempted overflow incurs a fee. The reserve arm measures unavailable reserve energy; there was no reserve deployment.

**Reserve.** Relaxation improved WIND2's opening best response by $145.02/day against fixed peers. After peers replanned, their combined net change had a paired 95% interval of [−$312.79, +$27.85]/day. The monitor compared metered closing SOC with the unrounded floor (tolerance $10^{-6}E_i$). It found 141 deficient hours on 19 relaxed days and zero on compliant days. Of 28 shortfall episodes, 22 began at or above the March upper-quartile price ($34.285/MWh). SOC alone cannot identify a removed constraint during hours when the owner meets the award. [Settlements](../results/strategic_violations/paired_summary.csv) · [Monitor counts](../results/monitor_records/reserve_interval_summary.csv)

**Wind shutdown.** The battery stays online. Against fixed rival plans, each shutdown was already feasible through curtailment and zero charging; none of 480 candidate hours improved the opening payoff. For a binding announcement, solve an opening game for each candidate and exercise if its planned gain exceeds $2. Only April 21 met this criterion. The default solution chose hour 10: WIND2 gained $481.58 at settlement, its peers gained $2,774.63 and fleet operating margin fell $46.22. Restarting the opening games from the compliant profile selected hour 23. [Opening choices](../results/strategic_violations/outage_options.csv)

The monitor comparison pairs each strategic shutdown with a physical fault at the same hour, with identical advance notice. Both causes gave zero wind generation during the event. At hour 23 WIND2 gained $561.87 under either cause, and whole-day accepted exports differed by at most 0.00043 MW. At hour 10 the solver selected operating profiles that differed by up to 36.28 MW. These two simulations provide no reliable test of intent from earnings or export records alone. Establishing cause requires independent equipment or operating records. [Matched fault records](../results/monitor_records/outage_record_differences.csv)
