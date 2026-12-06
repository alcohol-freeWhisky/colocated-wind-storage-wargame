# Compliance follow-up: observed failures, participation, timing and recovery

**Run:** 2026-12-06 UTC. **Repository source:** `nico` at `88e3cae1fb429190f13d881467fc665544e507e9`. This is an independent extension of `../violation_drivers` and the earlier wind-game verification; it does not replace either formulation.

## Executive findings

1. Real reserve-deliverability failures and obligation breaches exist in battery, hybrid, wind and thermal markets. A physical deficiency, an unauthorized breach, and intentional economic misconduct are different findings. No Anchor, Vortex or European facility is accused of misconduct by these experiments.
2. Under the tested contractual redistribution rule, permitting more violators increases combined gains almost proportionally on average. Per-person benefits decrease modestly; nine of 1,860 subsets lose money relative to compliance. No universal profitable-participation threshold exists in these tests.
3. Duration and timing matter: retrospectively price-centered eight-hour windows capture 71% of full-day gross unilateral gain, versus 27% for the first eight hours. Actual deficit hours can be shorter than the permitted window. This is not a forecasting policy.
4. Deficit charges reduce participation and unavailability. Surviving cases have higher underlying incentives largely because of selection, not because enforcement induces strategic crowding out. Very high scarcity prices make uniform charges less effective. The hypothetical charges are not tariff recommendations.
5. Solar, wind, mixed and standalone battery models all show an economic incentive to release committed energy. Export-headroom incentives vanish when the line is nonbinding, but energy and inverter obligations remain distinct.
6. Grid purchase is physical recourse, not punishment. After reserve activation, some recovery deadlines are infeasible even if money is available. Test feasibility before attributing fault.
7. Historical unit-level attribution is not completed: official ERCOT report descriptions and aggregate operational evidence were accessible, but raw matched telemetry/award files were not obtainable in this runtime. The detector is validated on model ground truth only, not on actual operator labels.

## 1. Data and factual evidence

Texas: archived Anchor five and Vortex two wind profiles and HB_WEST hourly RT prices, 60 complete days March–April 2025 (DST day excluded). EU: 14 January and 14 July days per country in 2024, German and Spanish hourly national wind and solar production and day-ahead prices. Solar values were retrieved from `entsoe_clean.csv` at the pinned third-party dataset revision [777780e](https://github.com/ashrafiakter/entsoe-germany-spain-2021-2025/tree/777780ef3d67e6b4acb95f27f0eb895096fa1587); 336 aligned UTC rows per country/month; normalize by 99,300 MW DE and 38,587 MW ES 2024 installed solar capacity, round to nearest MW per 100 MW. Block checksums 480, 3899, 1927, 7568 (DE Jan/Jul, ES Jan/Jul). These are national production proxies, not plant-level weather or availability. Sources: [Bundesnetzagentur 2024 expansion](https://www.bundesnetzagentur.de/EN/Areas/Energy/Companies/RenewableEnergy/start.html), [IRENA Renewable Capacity Statistics 2025](https://www.irena.org/Publications/2025/Mar/Renewable-capacity-statistics-2025). Texas data provenance and prior normalization are in the archived READMEs. No USD/EUR conversion: costs use local market units.

See `evidence.csv` for regulatory cases and their legal qualifications. In particular FERC IN24-10-000 documented actual hybrid dispatch violations (3,835 five-minute intervals; incremental solar revenue $381,724, not necessarily combined incremental profit). The ERCOT February 3, 2025 system operations update reports reserve shortfalls in Nov/Dec 2024, including SOC-related unavailable capacity. Approximate chart readings (not raw telemetry) are 0.35%/0.29% originally reported, 0.57%/0.62% accounting for SOC. CAISO's October 2026 battery report documents availability concerns under tight consecutive-hour conditions, not proof of cheating. See official [ERCOT board materials](https://www.ercot.com/calendar), [CAISO Department of Market Monitoring reports](https://www.caiso.com/market-operations/market-monitoring/market-monitoring-reports).

Historical attribution requires synchronized resource/QSE identity, SOC with units and timestamp convention, minimum usable SOC, net battery and POI metering, baseline and actual dispatch instructions, product-specific AS awards/responsibilities, activation, substitution/trades, deratings and outages, operating-date rules, and independently validated telemetry. ERCOT [60-Day SCED NP3-965-ER](https://www.ercot.com/mp/data-products/data-product-details?id=NP3-965-ER) is a starting point; [NPRR1186](https://www.ercot.com/mktrules/issues/NPRR1186) implemented June 27, 2024 and [NPRR1149](https://www.ercot.com/mktrules/issues/NPRR1149) implemented June 28, 2024 matter for the pre-RTC+B period, including time-dependent SOC capability and portfolio failed-quantity rules. A public disclosure may omit fields or have corrections; verify schema and effective date. Raw report acquisition failed due to DNS/network access in execution environment. The repository does not contain matched actual resource SOC/AS/dispatch telemetry. This is the principal unfinished experiment; no unit-level historical violation rate is asserted.

## 2. Model and attribution

Archived model: price-taking agents, actual energy export revenue less $10/MWh discharged wear, renewable-only charging in C0/C1; P=.29 nameplate, E=1.5P, eta_c=eta_d=.922, H=.2P, reserve duration one hour, fixed awards and revenues, 24-hour perfect foresight, half-full initial and terminal SOC. The physical bounds always remain. C0 fixes energy entitlements proportional to nameplate; C1 weighted water filling redistributes unused entitlements. For fixed rivals the accepted export is min(request, cap); the feasible fully accepted schedule construction yields LP best responses. This is a hypothetical allocation contract, not a claim about actual site ownership or tariff. Nonselected submitted strategies are fixed in restricted games; in penalty experiments all five optimize. No unique equilibrium claim; same selected initial profile throughout. Currency amounts are operating profit, not gross electricity sales or reliability-adjusted welfare.

Original upward obligations: s >= H*tau/eta_d; d+H <= P; x+H <= K_i, or sum(x+H)<=K at common POI. Physical energy, inverter and line limits are not relaxed. For a constant signed baseline battery output b (positive discharge, negative charging), measured start SOC s, smin, unchanged renewable generation and sustained activation for tau, a more complete upward capability indicator is max(0,min(P_d-b,eta_d*(s-smin)/tau-b,Kexp-x)); downward is max(0,min(b+P_c,b+(E-s)/(eta_c*tau),x+Kimp)). These are simplified capability bounds, not tariff formulas. Stopping charging can supply upward response. Shared line headroom is counted once, not per unit; with fungible simultaneous awards an aggregate bound is min(sum of battery energy/power capabilities, max(0,K-sum(x))). Apply individual allocations, ramp, activation, product overlap and portfolio rules in actual market adapter. Do not add energy-, power- and line-related deficits as if independent shortfalls.

Historical counterfactual procedure: reconstruct applicable obligation and actual response; verify physical shortfall with telemetry uncertainty; remove authorized deployment, exemption or replaced capacity; compare realized profit with a feasible compliant counterfactual using contemporaneous information, identical starting state, settlements and continuation value. If compliance is infeasible, measure least unavoidable deficiency. If feasible, estimate incremental cost of compliance. An economic motive plus physical deficiency is still not proof of intent. The detector only flags candidates for review.

## 3. Participation, windows, enforcement

![Participant counts](figures/count.svg)

All 1,860 nonempty subset/day C1 equilibria certified (max residual ~1.1e-11 dollars). Means conditional on m: combined selected gains $124.83,247.78,367.85,484.30,596.76/day for m=1..5; system changes 115.66,232.61,350.84,471.79,596.76. Per member 124.83 to119.35. Nine selected group losses below -$1; worst -39.54 (Mar27, selected 1,2,5), system -66.12. Without Apr7, combined means 102.56,203.21,300.93,394.97,484.96. Differences depend on wind profiles and sizes: operator 2 mean gain decreases from 212.45 to190.95, operator 3 from207.45 to205.86. No universal number threshold. Fixed-rival own relaxed-optimum difference is nonnegative; equilibrium profit versus old baseline can be negative. Central planner value monotonic by feasible-set inclusion; private coalition payoff need not be. C0 separable gains exactly additive. Exogenous prices cannot capture endogenous price suppression at high penetration.

![Windows](figures/window.svg)

10,800 single-agent matched window cases: 60 days, 5 agents, 3 rules, 6 lengths and 2 timings. For C1 sum of unilateral gains, midnight vs centered around retrospective price maximum: 1h 4.99/68.77, 2h 15.47/78.13, 4h 55.87/242.88, 8h 171.14/445.75, 12h 297.54/468.07, 24h 624.13/624.13. 24h remains subject to terminal target. Nested permissions expand a fixed-rival feasible set; actual violation duration and equilibrium changes are different. The separate joint count/window study covers every fifth day (12 days x31 subsets x4 lengths=1,488 certified), not full 60-day factorial. Selected aggregate gains for m=1..5 by length:

|L|1|2|3|4|5|
|---:|---:|---:|---:|---:|---:|
|1h|11.72|23.45|35.17|46.90|58.62|
|4h|55.71|112.20|168.12|220.30|266.28|
|8h|61.69|122.21|180.65|235.82|285.68|
|24h|80.06|158.59|234.33|305.87|370.83|

Seven subset-days show nonmonotonic combined gain as window expands; seven joint outcomes below -$1. Windows are experimental controls, not advice on timing violations. Count/window runs do not lexicographically minimize all deficiency ties; durations/counts characterize selected schedules.

![Enforcement](figures/enforcement.svg)

960 C0/C1 equilibrium cases, all pass $0.02 best-response tolerance, max residual .01345. With objective U-lambda*sum(max(0,B-s)), C1 mean deficient operators per day 3.383,2.917,2.517,1.433,.383,.083,.05,0 at lambda=0,5,10,25,50,100,400,1600 USD/MWh-hour. Integrated missing reserve MW-hours/day 49.990,22.842,15.896,6.192,1.202,.264,.040,0. Net incremental operating profit 596.76,409.31,310.81,167.45,93.04,69.97,20.22,0. Deficit volume and simultaneity are better monitor outcomes than count alone. At rate 50 the same 23 surviving operator-days have mean gross opportunities 588.00 at zero-charge rivals vs590.63 at new rivals; under C0 exactly unchanged. Selection dominates. Sufficient fixed-rival exact penalty rate >= max nonterminal floor dual multiplier (one-hour steps); 600 LP checks, C1 95th percentile61.49, max1186.16. Equality can leave ties; strict excess sufficient for eliminating economically optimal positive deficit at fixed rivals, not a global guarantee for all equilibria. Charges hypothetical, no optimal policy claimed. No probabilistic detection or monitoring cost fitted.

## 4. Technology and obligation comparisons

8,064 paired cases (56 country-days, K40/60/120 MW, reserve fraction .1/.2/.3; wind/solar/mixed renewable-only with four relaxations; four grid-enabled architectures energy relaxation). Normalize generation to 100 MW, P29/E43.5; mixed is equal wind/solar nameplate split. Baseline K60/rho.2 mean gains EUR/day:

|Country|Tech|Energy only|Power only|Line only|All three|Grid-enabled energy only|
|---|---|---:|---:|---:|---:|---:|
|DE|Wind|189.58|69.3|153.0|417.3|299.43|
|DE|Solar|123.23|0|0|123.2|304.18|
|DE|Mixed|181.02|72.1|0|255.1|304.18|
|DE|Standalone|NA|NA|NA|NA|304.18|
|ES|Wind|207.95|21.5|14.3|249.3|230.73|
|ES|Solar|212.25|0|.3|212.5|233.88|
|ES|Mixed|211.18|24.7|0|236.6|233.88|
|ES|Standalone|NA|NA|NA|NA|233.88|

Nonbinding K120 makes line-only gains zero for every tested renewable-only architecture. Grid MILP max objective gap 3.64e-12; nested gain min -1.01e-7 numerical tolerance. Distinct technologies' operating incentives are not fixed independent of generation, price or capacity. Wind/solar proxies are not actual hypothetical plant telemetry.

## 5. Recovery after authorized activation

![Recovery](figures/recovery.svg)

52,164 LP stress scenarios: 644 asset-days x3 fixed times x3 renewable multipliers x3 deadlines x3 import limits. A normalized 5.8 MW one-hour authorized reserve deployment starting at SOC floor B=5.8/.922 MWh exhausts usable energy; assume no baseline discharge during recovery. New obligation to restore B by the imposed deadline is hypothetical. No wind cannot itself drain a charged battery in the lossless-idle model. Recovery is first maximize reachable reserve, then minimize opportunity cost to reach min(B, reachable); charging P29, export K-H, import 0/2.9/29 MW, grid fee2 local currency/MWh, no negative renewable generation. A first run permitted implicit negative renewable generation under negative prices; corrected balance and reran all recovery rows. Only corrected outputs archived.

Required input 5.8/.922^2=6.822855 MWh. At zero generation, 2.9 MW import cannot restore reserve in 1 or 2 hours but can in 4. Pooled renewable cases: with 25% of historical generation, one-hour feasibility 53.4%/71.0%/100% under no/limited/full imports; 2h76.0%/93.7%/100%; 4h88.7%/100%/100%. Normal generation one-hour 86.5%/90.4%/100%. Full import achieves 100% in all designed scenarios. Zero-gen full-import 1h cost mean Texas USD238.79, Germany EUR562.05, Spain EUR487.15. Negative prices can yield negative purchase cost. Physical impossibility and discretionary breach must not be conflated. Stress factors not probability estimates; no actual forecasts or actual deployment history. Replacement reserve procurement, verified controller intervention, and penalty assessment are different recourse instruments.

## 6. Detection, controller priority and thermal analogue

Detector: normalized start SOC, minimum SOC, P, signed baseline b, remaining applicable H, duration tau, net injection x, authenticated limit K, context. Bounds with known telemetry errors yield sufficient/deficient/indeterminate/unknown. Use `reserve_only` mode solely to compare archived modeled labels (post-hour SOC); sustained mode accounts for baseline. Ten unit assertions. On 10,080 modeled operator-hours (1,553 model-deficient), exact matching gives 1,553 TP and 0 FP/FN (consistency check, not independently measured detection accuracy). With synthetic 10% missing SOC, bounded ±.05 MWh noise, conservative detector flags1,386 definite, zero false positives;167 of true deficits not definite, 1,017 unknown,935 indeterminate. Price-only $50 threshold 368 TP,822 FP,1,185 FN; precision31%, recall24% on this sample. Synthetic context labels test routing only. No classifier of intent. A real adapter must validate units, timestamps, changing rules, portfolio responsibilities and exemptions. `detector.py <normalized.csv>` is a screening utility, not a production tariff parser.

FERC IN24-10-000 McCoy dimensions (250 MW solar,230 MW battery,250 MW POI) motivate controller-priority experiment: 5,376 independent hourly conditional tests using EU solar/price proxies, battery dispatch target 20/50/80/100% of P, assumes sufficient SOC and no ramp. Conflicts 0,4,226,447 of1,344 per fraction. At 100% target, mean shortfall17.51 MW across all intervals,52.65 MW conditional on conflict. Renewable-first priority reallocates injection away from instructed storage; combined energy revenue exactly unchanged at common price. Private renewable revenue can increase, battery energy revenue falls, avoided wear not full welfare. This is a mechanism sensitivity, NOT reconstruction of the FERC case's actual dispatch or gains. Hard independent controller can prevent this behavior if it enforces the correct obligation.

Thermal analogue: 672 stylized scenarios using EU prices and synthetic marginal cost20/50/100/200 EUR/MWh for a fixed 5.8 MW one-hour delivery. Avoidance value 5.8*max(cost-price,0) means 20.98/55.01/184.70/727.63 EUR. No real fuel cost series, actual thermal dispatch or unit commitment; mathematical analogue inspired by real fuel/availability cases. Do not infer real generator misconduct.

## 7. Conclusions and next empirical gate

Economic opportunity cost is a robust mechanism across several architectures. Competition and controller design can change distribution and risk without being necessary for noncompliance. No universal headcount or window threshold. Monitor physical deliverability, simultaneous shortages, ability to recover, and evidence of obligation breach before inferring motive. Treat fines as transfers/behavioral incentives, energy purchases as resource costs, replacement reserve procurement as service restoration. Quantify reliability harms independently of energy-market gains.

The most valuable unresolved step is acquisition of actual synchronized resource/QSE SOC, AS, deployment, metering, outage and settlement data; date-specific rule mapping; independently adjudicated incident labels; compliant counterfactual under available information; and prospective validation of tri-state screening including false positives and missed events. No actual historical shortfall attribution, causal strategic intent identification, endogenous price equilibrium, or full joint 60-day count/window factorial claimed. Stress tests use imposed shocks, not estimated forecast-error distributions. Existing proportional-allocation exploratory results are not extended here; C1/C0 used for exact certificates. Models use one-hour resolution and perfect foresight for economic opportunities, not a predictive real-time policy.

Reproduce with `README.md`; full CSVs in `results/*.zip`; `summary.json` and figures generated by `summarize_followup.py`. Original inputs are unchanged. See `source_blobs.txt` and `evidence.csv`.
