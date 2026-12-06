# Research findings, experiment rationale and mathematical checks

Archive of findings reported in the independent ChatGPT review and experiments, December 4–5, 2026. Values below are the previously reported results; consult original READMEs, CSVs, logs and scripts for definitions and exact numerical outputs. This document records the research rather than claiming new replication. All operating values exclude fixed reserve payments unless specified. All gains are gross counterfactuals, not observed misconduct.

## 1. Fundamental research questions
Does noncompliance occur? Why is it profitable? When, where and how does it happen? Separate actual observed deficiencies, documented service violations, economic motives and operational feasibility. Do not assume shared-capacity competition is the primary cause. Compare the planner, independently optimizing compliant operators, one potential violator, and two potential violators. Use identical physical assumptions, inputs, prices and information within matched comparisons.

## 2. Model and review decisions
Use wind availability W, generation g, curtailment r, charging c, discharge d, actual export x=g-c+d and SOC s. W=g+r; wind-only c<=g; 0<=c,d<=P, 0<=s<=E; s(t+1)=s(t)+(eta_c*c-d/eta_d)*dt. No simultaneous charging/discharging. The aggregate physical cap K is never relaxed. Under exogenous upward reserve H and delivery duration tau, keep energy floor B=H*tau/eta_d, battery headroom d+H<=P, and aggregate export headroom sum(x+H)<=K. Fixed contractual rights K_i may impose x_i+H_i<=K_i, with sum(K_i)=K. Conservative discharge-only reserve deliverability and fixed awards are counterfactual assumptions, not actual ERCOT product specifications.

The price-taking objective is actual energy revenue less degradation, sum_t (p_t*x_t-gamma*d_t)*dt. Fixed DA and AS revenues are constants for dispatch. No artificial overflow charge. Separate operating value from reserve shortfall, fines and transfers. Perfect foresight is an oracle benchmark; it does not make incremental violation gains universal upper bounds under imperfect information.

Centralized P1 is an LP under wind-only charging and positive discharge wear. A simultaneous cycle can be removed by taking a=min(c,d/(eta_c*eta_d)), then c'=c-a, d'=d-eta_c*eta_d*a, r'=r+(1-eta_c*eta_d)*a. Net export and SOC preserved; wear strictly decreases. This proof assumes free curtailment and the baseline constraints. A grid-import variant uses MILP to prevent simultaneous charging/discharging, especially with negative prices.

P2 compares compliant independent best responses. P3 relaxes only one operator's selected obligation and holds rivals' strategies fixed, recomputing physical outcomes. P4 allows a selected pair to reoptimize independently with the remaining strategies fixed (not collusion). No general existence or uniqueness claim. Verify equilibrium by the maximum unilateral improvement, not iteration convergence. Use multiple initializations; report failures. Physical constraints always hold.

Use C0 fixed contractual capacity entitlements as institutional benchmark, C1 weighted water filling with redistribution as interacting comparison, PR proportional requests as a mechanism-design treatment, NC nonbinding connection as validation. C1 x_i=min(q_i,theta*N_i) with theta solving sum x=min(K^E,sum q), using nameplate weights. For fixed rivals, C1 reduces to min(q_i,cap_i); best responses via exact LP in tested strategy class. PR x_i=q_i*min(1,K^E/sum q). PR R1 executes battery discharge first, R2 cancels unaccepted discharge first. Rejected-wind absorption when executed discharge is zero, subject to power/SOC capacity; charge clipping becomes curtailment so requests remain invariant. PR R1 may spend battery energy to shift share; R2 can inflate feasible requests at zero wear cost. Neither is automatically false reporting or unlawful without a contract rule. In toy W=(10,10), K^E=10, raising operator 1 discharge request by 3 shifts exports (5,5) to (5.652,4.348); R1 executes 3 and total pre-absorption wind curtailment rises from 10 to 13 MWh; R2 executes none. Contractual restrictions may also yield discharge while other wind is curtailed, so that metric alone is not evidence of strategic waste.

Use planned physical feasibility under full acceptance, planned reserve floor in legal game, actual-only compliance and no floor as separate unilateral comparisons. Under nested feasible sets V_planned<=V_actual<=V_relaxed; scheduling-flexibility gain V_actual-V_planned is not actual violation gain V_relaxed-V_actual. Actual-only compliance can make strategy sets rival-dependent (generalized Nash). C1 flexibility gap is zero because optimal executed trajectory is attainable as direct request. PR continuous allocation concave for fixed rivals, not exactly piecewise linear; MILP tangent relaxation yields upper bound only if all exact outcomes are included; feasible exact reevaluation yields lower bound. Refine bounds and certify individual and equilibrium gaps. Example $70 at eta=1; at eta=.922 compliant discharge 1.688 MWh, relaxed 3 MWh, gain $87.21 (66.47 per extra MWh); 2 MW one-hour reserve needs 2.1692 MWh.

For each permitted violation set S, match centralized planner J_SO(S). J_D(S)-J_SO(empty) = [J_SO(S)-J_SO(empty)] - [J_SO(S)-J_D(S)]. The latter nonnegative for feasible matched outcomes. A private gain need not be bounded by the central released-energy value because of redistribution. Separate physical scarcity, contractual inefficiency and decentralization: J_SO-J_L=(J_SO-J_C)+(J_C-J_L). Under C0 separable objectives/constraints, joint constrained planner equals independent solutions. Pair interaction Gamma_ij=G_i(pair)+G_j(pair)-G_i(single)-G_j(single); central analog J_SO({i,j})-J_SO({i})-J_SO({j})+J_SO(empty); outcome-level interaction not proof of strategic complementarity.

## 3. Real-world motivation and sources
- CAISO contractual entitlements vs master physical aggregate capability constraints: FERC Nov 30 2021 order ER21-2853, https://www.caiso.com/Documents/Nov30-2021-OrderAcceptingHybrid-Resources-and-Co-located-Resources-ER21-2853.pdf . Institutionally supports fixed rights, but not proof of actual water-filling redistribution.
- ERCOT NPRR1186 approved April 11 2024, implemented June 27 2024, SOC-aware ancillary-service capability; NPRR1149 failed-quantity settlement charges effective June 28 2024. RTC+B launched Dec 5 2025, after March–April sample. See original archive sources. ERCOT Feb 3 2025 System Operations Update p15 https://www.ercot.com/files/docs/2025/01/27/9-2-system-operations-update.pdf documents actual AS shortfalls due to insufficient SOC; approximate chart values Nov 2024 ordinary .35%, SOC-adjusted .57%; Dec .29%, .62%. Nov 10 evening notable shortfall. These do not identify intent or causality.
- FERC Arlington Energy et al. IN24-10-000 Aug 8 2024: 3,835 five-minute noncompliant intervals, $381,724 incremental revenues, $105,000 civil penalty, solar prioritized over battery dispatch by outdated controller; admitted tariff violations, not necessarily deliberate misconduct. https://ferc.gov/sites/default/files/2024-08/20240808-188FERC61117-IN24-10-000-Arlington%20Energy%20et%20al-Settlement%20Agreement.pdf
- Terra-Gen Mojave 89/90 wind/storage, FERC IN26-2-000 Apr 7 2026: $4.95m penalty, $681,007 disgorgement before interest, selective avoidance of regulation-down obligations in 2020–22, economic motivation from avoiding expensive electricity purchases. Admitted specified violations; manipulation allegations neither admitted nor denied. https://www.ferc.gov/civil-penalties/all-civil-penalty-actions-2026 ; https://www.utilitydive.com/news/terra-gen-ferc-caiso-market-manipulation/817178/
- Vista Energy Storage August 2024 FERC settlement, bids on 33 summer 2022 days not reasonably expected deliverable, $1m penalty, $1.67m disgorgement; stipulated facts but neither admitted nor denied allegations. See FERC 2024 civil penalty actions.
- Prior project motivations: Intini & Waterson (2023), IJIO 89, GB curtailment compensation and strategic availability notifications; empirical motivation for alternate reporting model, not identical to reserve-floor problem.

The above establishes actual related breaches and SOC-related shortfalls. It does not demonstrate modeled intentional SOC depletion at Anchor or Vortex. A trusted dispatch controller may prevent a modeled violation. Retention of payment with no penalty is an unenforced gross-incentive counterfactual.

## 4. Independent verification, 60 ERCOT days
Historical Anchor HSL proxy and HB_WEST RT/DA, March–April 2025 excluding DST day March 9. Five hypothetical agents, N=[16,98.8095,88.80175,38.7,19.275] MW, P=.29N, E=1.5P, eta=.922, wear=10, K=.6sum N, s0=.5E and terminal>=s0, H=.2P primary, tau=1h. No reserve activation. 3,960 centralized LP cases, 720 C1 compliant multistart runs, 600 unilateral cases, 3,600 restricted pair multistart runs, 660 robustness cases. Exact C1 residual below $0.02/day. Tests on random realization, toy examples, monotonicity, planner gaps, energy conservation and enumeration. PR nonlinear pilot only, no full 60-day certification.

| Metric | Result |
|---|---:|
| No-reserve planner | $61,950.65/day |
| Compliant SO | $58,294.71/day |
| SO all floors relaxed | $58,898.83/day |
| Released energy mean / median | $604.13 / $345.41 |
| Gain >$1 | 40/60 days |
| Largest gain April 7 | $7,193.17 (19.84% of total) |
| Extra aggregate discharge hours | 63 |
| Of those, W>K^E / actual line full | 0 / 11 |
| Mean price during extra discharge / overall | $88.83 / $25.26 |
| Relaxed aggregate-deficit hourly endpoints / full line | 428 / 160 |

At rho=.1/.2/.3 reserve opportunity costs $1,762.5/$3,655.9/$5,707.9, released floors $316.5/$604.1/$887.2 (18.0/16.5/15.5% conditional cost recovery). Remaining headroom costs interact; not independent causal attribution. Planner never discharges while curtailing wind in unrestricted common-price case, but contractual rights can generate this. No claim of never discharging during binding congestion.

| Architecture | Zero reserves | 20% reserve |
|---|---:|---:|
| Nonbinding | 69,966 | 68,735 |
| Shared coordinated | 61,951 | 58,295 |
| Fixed rights | 61,252 | 57,530 |
| Redistribution independent | gap 133 | 58,114 |

C1 recovers 76.38% of fixed-rights loss; remaining gap $180.51 (0.31%); no days below C0 in tested equilibria. C0 fixed individual optimum equals constrained planner. C1 one-at-a-time gains WF1–5 $51.72, $212.45, $207.45, $87.10, $65.40/day; 41,41,41,41,42 days above $1; endpoint violation hours 5.90,5.58,5.12,5.75,5.85. Sum 624.13 separate counterfactuals, rivals aggregate -46.55. Of 300 additional discharge operator-hour events, 48 full connection, 46 reduced rival export; 193 additional discharge with below-floor SOC, 29 of those reduced rivals. Mean price $77.43. Pair 600 primary outcomes: 485 additive within $1, 86 diminished, 29 amplified; mean pair gain 247.97, interaction -1.68, planner analog -1.50. No systematic amplification.

PR 10-day pilot: 19/20 legal certified at $1; nine matched dates C1 gap $485.91, PR R1 $463.49, R2 $496.37. March 14 WF2 legal flexibility $31.24–31.42, actual violation component $0–0.09. Separate multistart pilot finished 7/10 days, 75/84 legal starts and 133/140 pairs certified; retain unresolved runs. Not independent samples.

| C1 sensitivity | Planner gap/day | Separate unilateral sum/day |
|---|---:|---:|
| Base | 181 | 624 |
| K 40% | 194 | 519 |
| K 80% | 90 | 643 |
| Reserve 10% | 159 | 324 |
| Reserve 30% | 181 | 928 |
| Half-sized batteries | 89 | 340 |
| 1.5x batteries | 152 | 865 |
| Wear 5 | 181 | 693 |
| Wear 20 | 183 | 504 |
| Heterogeneous rights | 124 | 634 |

Without April 7: SO released value $492, C1 violation sum $513, C1 gap $184. Seven-day block bootstrap 4,000: SO released $423–844, C1 gain $437–869, C1 gap $92–314. Continuous SOC centralized released value $643/day versus $604 daily resets. DA price oracle-wind sensitivity centralized realized $55,924 versus $58,295 RT oracle; not causal forecast experiment. Hypothetical C0 deficit charge at 0/25/100/400/1600 gives 78.00/6.84/.33/.04/0 MWh-h and 48/25/2/1/0 days with deficits. Later minimum-deficit tie break changes duration results (see extension).

## 5. Violation drivers extension (separate study)
Data: same Anchor and Vortex HSL (two grouped owners, 173.5/163.4 MW; same dates/prices, independent wind profiles not independent market dates). Vortex rounded .1 MW; excluded Vera after integrity failure. Third-party ENTSO-E Germany/Spain 2024 Jan 1–14 and July 1–14, national wind production scaled to 100 MW, not plant availability, DA EUR prices; source commit and normalization in original README. Texas normalized to Anchor 2 scaled to 100 MW. Same 29 MW/43.5 MWh battery, H=5.8 MW, reserve duration 1 h. All counterfactuals, perfect foresight, not historical reserve awards.

| Architecture | Anchor gain/day | Vortex gain/day | Anchor >$1 | Vortex >$1 |
|---|---:|---:|---:|---:|
| Fixed | 605.40 | 772.95 | 66.7% | 66.7% |
| Redistribution | 624.13 | 779.09 | 68.7% | 67.5% |
| Nonbinding | 719.35 | 919.40 | 94.7% | 95.0% |

1,260 operator-day mechanism comparisons, 7,140 driver sensitivities, 10,080 C0 hourly records, 120 selected C1 legal equilibria, 660 pair cases, 2,940 obligation-combination cases, 3,360 penalty scenarios, 464 normalized market cases, 232 grid-import paired MILPs, 464 charging instructions. Numbers refer to specific experiments, not summed independent observations.

| Driver (normalized fixed baseline 100) | Anchor | Vortex |
|---|---:|---:|
| Actual | 100 | 100 |
| Half price variation | 52.4 | 55.9 |
| Double variation | 184.3 | 184.7 |
| Flat daily price | 20.2 | 24.5 |
| Half wind | 120.2 | 135.0 |
| 50% more wind capped at nameplate | 91.3 | 83.5 |
| Flat daily wind | 62.7 | 68.9 |

Flat price gains $122/$189/day remain because storing otherwise-curtailed wind is valuable later. Flat prices AND nonbinding connection eliminates incentive in both sites and all 116 normalized market days; zero wind and wind-only charging also zero because terminal SOC must be restored. Price scaling changes variation around daily mean, not observed causal experiments. Low wind permits export but zero wind prevents recharge; architecture matters.

| Extra discharge conditions | Anchor | Vortex |
|---|---:|---:|
| Mean price overall | 25.26 | 25.26 |
| Mean price during extra discharge | 76.79 | 78.25 |
| Mean wind fraction overall | 54.0% | 55.4% |
| Mean wind fraction during extra discharge | 21.7% | 22.9% |
| Additional discharge hours (>0.01 MW) | 314 | 130 |
| Those with binding export limit | 41 | 17 |

Daily price spread bins 0–30/30–60/60–120/>120 dollars: average gain per MW battery/day Anchor .41/2.42/7.95/26.69, Vortex .37/3.09/6.82/21.61; counts Anchor 15/125/100/60, Vortex 6/50/40/24. Daily wind 0–30/30–60/>60%: Anchor 26.51/7.81/2.00, Vortex 22.41/8.80/.65; counts 61/105/134 and 22/48/50. Descriptive, not causal. No direct meteorological measurements.

| Market sample | Profitable days | Median | Mean |
|---|---:|---:|---:|
| Texas spring 2025 | 39/60 | $68 | $198 |
| Germany Jan 2024 | 9/14 | EUR5 | EUR61.11 |
| Germany July | 14/14 | EUR294 | EUR318.05 |
| Spain Jan | 9/14 | EUR13 | EUR75.14 |
| Spain July | 14/14 | EUR352 | EUR340.76 |

Small two-week samples do not establish seasonal generalization. Currency not converted. Data are a third-party compilation not independently rebuilt from raw ENTSO-E.

Representative modeled Anchor WF1 March 31: 16 MW wind, 4.64 MW/6.96 MWh battery, H=.928, B=1.007, s0=terminal 3.48. Extra discharge 1.856 MWh, charging 2.183, energy revenue +105.48, wear +18.56, profit +86.92; 9 end-hour deficit endpoints. Same end SOC does not reveal intra-day deficiency. Refer to exact hourly CSV and PNG figures rather than transcribing rounded trajectories.

Marginal condition for one extra delivered MWh with feasible replacement and headroom: p_sell - gamma - m_charge/(eta_c eta_d)>0. At eta=.922, wear 10, p=50, replacement cost zero => +40; replacement cost 50 => -18.82. Congestion may lower marginal accepted revenue or opportunity cost of charging. In proportional R1 marginal executed discharge beta=1 if d<x, beta=a=dx/dq if d>x. Compare p*a>beta*(gamma+m_charge/(eta_c eta_d)), away from kinks and switches. R2 below wind-only accepted export marginal executed discharge zero. These local conditions are not full multi-period optimality conditions.

| Reserve duration | Anchor | Vortex |
|---|---:|---:|
| .5 h | 283.97 | 317.93 |
| 1 h | 605.40 | 772.95 |
| 2 h | 1406.16 | 1945.08 |

4h battery at same power/award reduces gain to $148/$142 (75.5/81.6%). Larger battery energy at fixed awards differs from scaling both P and reserve award. Individual C0 gain WF1–5 50.43/195.53/208.17/86.37/64.89; per MW battery 10.87/6.82/8.08/7.70/11.61. Vortex A/B 413.75/359.20; per MW 8.22/7.58. Absolute gains scale with size, normalized gain depends on wind and opportunity.

| Architecture | Texas USD | Germany EUR | Spain EUR |
|---|---:|---:|---:|
| Wind only | 198 | 190 | 208 |
| Wind + grid charging | 220 | 299 | 231 |
| Standalone grid battery | 290 | 304 | 234 |

Profitable day frequency hybrid 81.67/85.71/89.29%, standalone 98.33/92.86/89.29%. Thus wind and rivalry not necessary. Grid charging MILP objective gaps within numerical tolerance.

| Obligation relaxed | Anchor | Vortex |
|---|---:|---:|
| Energy only | 605 | 773 |
| Power only | 290 | 228 |
| Connection headroom only | 2643 | 3548 |
| Energy + power | 1045 | 1297 |
| Energy + connection | 3265 | 4336 |
| Power + connection | 2953 | 3796 |
| All three | 3722 | 4875 |

Only reserve headroom released, physical constraints retained. Largest gross economic incentive is not necessarily operationally accessible; especially trusted POI controller. Charging avoidance counterfactual fixed one-hour 5.8 MWh charge instruction at 02/08/14/20, same other-hour optimization: Texas mean 85.62 USD, 5.40 MWh avoided; Germany 91.94 EUR, 5.28; Spain 84.27 EUR, 4.87. At instruction prices <100 vs >=100, mean gains Texas 74.41/343.38, DE 76.21/146.67, ES 63.73/155.73 (high-price counts 10/25/25). Simplified obligation, not actual AGC settlements.

Pair results extension with minimum-deficit selection and selected legal starts: Anchor 600 cases 486 additive within $1, 28 amplified, 86 diminished, mean -1.87; Vortex 60 cases 41 additive, 4 amplified, 15 diminished, mean -18.14. Approximately 80% additive. Residual <1e-6 in recorded checks.

| Hypothetical endpoint deficit charge | Anchor MWh-h/day | Vortex |
|---|---:|---:|
| 0 | 50.96 | 69.70 |
| 5 | 23.26 | 34.45 |
| 10 | 16.17 | 18.67 |
| 25 | 6.85 | 7.38 |
| 50 | 1.57 | 1.09 |
| 100 | .33 | .51 |
| 400 | .04 | .10 |
| 1600 | 0 | 0 |

Among near-optimal schedules select smallest reserve deficits (lexicographic second LP, objective tolerance 1e-7); explains differences vs earlier deficiency counts. These are hypothetical charges, not actual recommended penalties.

Paired circular seven-day block bootstrap, 4,000 draws, descriptive intervals: removing line Anchor +57 to +173, Vortex +44 to +269; redistribution −7 to +41 / −26 to +35; half price variation −420 to −191 / −521 to −209; double variation +342 to +731 / +412 to +1005. Price spread effects large, redistribution effect small and interval crosses zero. No general market-population inference.

## 6. Experimental plan and scientific conclusion
E1 all matched planner subsets and duals, no reserve and nonbinding controls. E2 random single and multihour physical/realization tests. E3 small analytically/enumeratively verifiable best responses with bounds. E4 compliant equilibria under fixed rights, redistribution, PR priorities; test separability and nonbinding equality. E5 one potential violator, planned vs actual vs relaxed. E6 all pairs, compare with planner interactions, later allow all operators to adapt. E7 hourly price, wind, binding line, actual deficits, charge/discharge trajectories and opportunity cost. E8 sensitivity to size, duration, rights, wear, extreme days and historical datasets. E9 imperfect information and E10 product-specific enforcement remain open. Full PR 60-day certification also open.

Key result: a contracted service restricts use of the same asset for a more valuable alternative service. Independent self-interest and time-varying opportunity cost can create profitable noncompliance even without shared line or wind. Shared infrastructure may either constrain or create additional gains. Near-efficient decentralized coordination and serious reserve-deliverability risk can coexist. Do not infer that every shortfall is intentional; actual obligations, awards, SOC, dispatch, exemptions, telemetry and enforcement evidence needed to identify observed misconduct. No verified actual independent ownership or local sharing contracts at modeled sites. No direct weather measurements or causal price model. ERCOT market control already considers SOC; violation operationally possible only if obligation is not perfectly enforced. Reserve payment fixed in baseline changes accounting only; penalties, product-specific activation and realistic forecast policy need future work.

The research should focus on does it happen, why, and how, rather than design a game that guarantees inefficiency. Keep negative findings and computational failures alongside positive findings.
