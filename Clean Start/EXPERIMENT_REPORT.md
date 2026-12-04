# Experiment Report: curtailment-compensation game

Readable summary of every experiment and its main results, as of 2026-11-25 (revised after the Steps 1–4 review).
- Game definition: `game_spec_v1.md` (rev. 2.5).
- Full chronological record, including failed attempts: `EXPERIMENT_LOG.md`.
- Code: `sim/`. Results: `results/`.

---

## 1. The game in one page

**Site.** Five wind farms with batteries share one export limit. Data: ERCOT Anchor Wind, March–April 2025. Ownership and the contract are hypothetical.

| Item | Value |
|---|---|
| Owners | N = 5; nameplate 16.0, 98.8, 88.8, 38.7, 19.3 MW |
| Export limit | K = 0.6 · Σ nameplate = 157 MW |
| Batteries | Power 0.29 · nameplate, 1.5 h duration, efficiency η_c, η_d |
| True wind | W = SCED HSL (available wind) |
| Honest forecast | μ = COP HSL (mostly day-ahead; error sd 16% of nameplate) |
| Contract | λ = 30 $/MWh for eligible lost generation |
| Days | Train: days 1–30 (congestion model; learning). Test: days 31–60 (all results) |

**Each hour:**
1. Each owner reports expected output ℓ = μ + bias.
2. If total reports exceed K, the hour is "congested" and export shares k are assigned.
3. Wind above the share is stored (in instructed hours, up to battery limits). The rest is curtailed.
4. Owners are paid for lost generation by the settlement rule.

**Battery rule (fixed, not strategic):**
- Charge only from surplus in instructed hours.
- Discharge when the day-ahead price is at or above the day's median.
- **Primary rule:** discharge is also allowed in instructed hours with nothing curtailed. **Robustness:** "strict" (no discharge while instructed).

**Owner strategy.** A bias for each ex-ante congestion bin (low π < 0.2 ≤ mid ≤ 0.8 < high π, where π is estimated from the training days), plus a daily choice to **declare or hide** stored energy.
- Bias options: −0.1, 0, 0.05 (= τ), 0.1, 0.25, 0.5 (× nameplate), or "cap" (nameplate + battery power).
- 7³ × 2 = 686 strategies per owner.

**Attacks:**
- **A1, inflation:** over-report to trigger congestion or raise the payment.
- **A2, hidden storage:** claim stored energy as lost generation.

## 2. Mechanisms tested

| Code | Allocation of the limit | Settlement |
|---|---|---|
| R | Pro-rata on reports | |
| C | Capacity shares κ = K·N_i/ΣN, no reallocation | |
| S0 | | Unchecked: pays λ × reported shortfall (minus storage if declared) |
| S1 | | Audited: each owner is audited independently with probability α = 0.2 per day (one audit per day in expectation; the spec's "one owner-day per day" gives each owner the same probability). Repayment + fine f per MWh of inflation beyond τ = 5% (against the owner's forecast records) and per MWh of hidden storage |
| S2 | | Verified: pays λ × min(reported shortfall, estimated lost generation) |
| S2c | | Verified, cap at the estimate: λ × min((Ŵ − k)⁺, estimated lost generation), paid in every **site-congested** hour. The report no longer caps payment, so an owner can be paid with no individual instruction (v = 0) |
| Variant I | Report-independent: the operator forecast sets trigger, shares and cap | S2 |

Monitor estimate: Ŵ = W + noise (sd 4% of nameplate).

**Treatments:**

| Treatment | Allocation | Settlement | Fine |
|---|---|---|---|
| T1 | R | S0 | – |
| T2 | R | S1 | 3λ, 5λ |
| T3 | R | S2 | – |
| T4 | C | S0 | – |
| T5 | C | S1 | 3λ, 5λ |
| T6 | C | S2 | – |
| T3c | R | S2c | – |
| T6c | C | S2c | – |
| Variant I | C | S2 | – |

## 3. Methods

| Method | What it does |
|---|---|
| **Equilibrium** | Pure-strategy Nash equilibrium on the strategy grid. Sequential best response from two starts (honest; everyone at cap). Payoff = mean daily payoff over the 30 test days. Expected audit penalties. |
| **Learning (modified EXP3)** | Each owner has 3 bin learners plus 1 declaration learner. Bandit feedback (own realized payoff only, sampled audits). 20,000 rounds × 10 paired seeds; each round is a day **resampled from the 30 training days** (not 20,000 independent days); evaluated on unseen test days. Rewards are centred on the honest-revenue baseline and scaled by a running mean of their absolute value (which includes the current reward), with no clipping in v2. This is a **modified EXP3**: the standard regret guarantee does not apply, so regret is measured exactly instead. **Primary reward: the owner's daily payoff** (pre-registered, exact). Bin-hour attribution is a faster approximation, reported as robustness. |
| **Regret** | Per learner, exact: best fixed action in hindsight vs realized, computed by counterfactual replay. Not the same as the equilibrium deviation gain, which is reported separately. |
| **Theory checks** | Finite differences of the simulated payoff vs the closed forms P1–P3 and P2c. |

**Benchmarks:**
- **Physical lost generation** λ·Σ(W − g) in instructed hours. This is the accuracy reference.
- **Contract-eligible** λ·Σ min(reported shortfall, W − g). Capped by reports, so shown only for reference.
- **Market value** Σ p·x − battery wear.
- **Welfare is not measured.**

---

## 4. Results

### 4.1 Validation: code and math agree

**78/78 tests pass** (67 engine and theory tests + 11 worked-example tests).

| Check | Result |
|---|---|
| Hand example (spec §9) | Exact: owner 2's gain from lying is R/S0 +$82, C/S0 +$72, R/S2 +$40, C/S2 $0 |
| P1: S0 marginal gain from inflation = λ(1−a) + p̂a (R), λ (C), with a = KS/L² | Matches finite differences at p = 40, 10, −20; fails at p = −200 under R, as predicted |
| P2: S2 marginal = (p−λ)a (R), 0 (C), plus trigger/cap/charging channels | Matches |
| P2c: S2c marginal = (p−λ)a (R), p−λ (C, report below share) | Matches; it predicts **under-reporting** when λ > p |
| P3: deterrence threshold α·z·(λ+f) ≥ λ (C, and hidden storage) | Reproduced exactly: f* = λ(1/(αz) − 1) = 4λ at α = 0.2, z = 1. Conditional on random audits, perfect detection and access to forecast records |
| Variant I | Every report deviation leaves all payoffs unchanged (to 0.0) |
| Accounting | Energy balance, Σx ≤ K, overpayment decomposition sums exactly |

### 4.2 Data and calibration

| Item | Value |
|---|---|
| Physical congestion (ΣW > K) | 54% of train hours, 45% of test hours (10.7 h/day) |
| Bin calibration on test days (realized vs predicted) | low 0.07 vs 0.03; **mid 0.36 vs 0.53**; high 0.91 vs 0.93 |
| Bin hours per day (train / test) | low 9.1 / 10.8; mid 2.7 / 3.7; high 12.2 / 9.5 |
| Prices | Mean 25 $/MWh; negative in 38% of congested hours; p < λ in 84–88% of high-bin hours |

The mid bin is over-predicted out of sample.

### 4.3 Equilibria (test days, relaxed battery rule)

k$/day unless stated. Δ is measured against all-honest reports under the same mechanism. "Paper congestion" = instructed hours with no physical congestion.

| Treatment | Bias low / mid / high | Declare | ΔEnergy MWh | Paper cong. h/day | Paid | Over / under vs physical | ΔOwner profit |
|---|---|---|---|---|---|---|---|
| T1 R/S0 | cap / cap / cap | hide | −1.7 | 13.3 | 130.0 | 113.9 / 0 | +114.4 |
| T2 R/S1 f=5λ | τ / τ / τ | declare | +6.1 | 2.6 | 20.0 | 5.8 / 1.0 | +3.9 |
| T3 R/S2 | 0.1–cap / 0.5–cap / 0–τ | (irrelevant) | −3.2 | 13.3 | 16.7 | 2.4 / 1.8 | +3.9 |
| T4 C/S0 | cap / cap / cap | hide | +8.5 | 13.3 | 130.0 | 113.9 / 0 | +114.5 |
| T5 C/S1 f=3λ | τ / cap / cap | hide | +6.0 | 3.3 | 71.7 | 56.1 / 0 | +13.9 |
| T5 C/S1 f=5λ | τ / τ / τ | declare | +3.0 | 2.6 | 20.2 | 5.7 / 1.2 | +3.9 |
| T6 C/S2 | 0.5–cap / 0–cap / 0.25–0.5 | (irrelevant) | +8.5 | 13.3 | 17.8 | 2.8 / 1.1 | +4.8 |
| T3c R/S2c | 0–0.5 / 0–0.1 / **−0.1** | (irrelevant) | −3.8 | 6.2 | 15.5 | 1.3 / 1.0 | +0.7 |
| T6c C/S2c | 0.05–cap / 0–cap / **−0.1 to 0.05** | (irrelevant) | −31.9 | 13.3 | 17.6 | 1.5 / 1.2 | +1.6 |
| Variant I | any (reports irrelevant) | any | 0 | 1.6 | 13.3 | 0.6 / 2.5 | 0 |

**Reference:**
- All-honest reports pay 13.1–15.8k $/day.
- Physical congestion is 10.7 h/day.
- All 32 equilibrium runs converged, with 0 deviation gain on the grid.
- **S0 payment is a closed form.** With every owner at cap, every hour is congested and the claimed reduction sums to L − K under both R and C, so paid = λ·24·(Σ(N+P) − K) = **129,956.0 $/day**, equal to the simulation. This is why T1 and T4 pay the same.
- **Paper congestion of 13.3 h/day = 24 − 10.7**: every hour is triggered. This holds for T1, T3, T4, T6 and T6c. Honest reports give 1.6 h/day.
- **S0 realized bias is largest in the low bin**, not the high bin: everyone reports cap in every bin, and the room above the forecast, (N+P−μ)/N, is 1.03 / 0.72 / 0.48 (low / mid / high).
- **S1 is deterrence beyond τ, not honesty.** At f = 5λ owners inflate exactly to τ and still receive 5.8k $/day overpayment.

**Expected audit recovery:** 1.2k (f = 5λ) and 11.2k (T5 f = 3λ) $/day.

**Multiple equilibria found:**
- T2 f=3λ: all-τ, or mid-bin inflation.
- T5 f=3λ: two variants.
- T6: two profiles with identical payoffs.
- T6c with a deeper floor: two.

Results describe **the equilibria found**, not a unique prediction.

### 4.4 Settlement accounting (reconciled)

Identity: contract-eligible + report-cap gap = physical (instructed hours). It holds exactly in all treatments.

| Treatment | Paid | Contract-eligible | Report-cap gap | Physical, instructed h | Unpaid curtailment outside instructed h |
|---|---|---|---|---|---|
| T1 R/S0 | 130.0 | 16.1 | 0 | 16.1 | 0 |
| T3 R/S2 | 16.7 | 15.2 | 0.9 | 16.0 | 0 |
| T3c R/S2c | 15.5 | 9.0 | 6.3 | 15.3 | 0.8 |
| T6c C/S2c | 17.6 | 11.7 | 5.6 | 17.4 | 0 |
| Variant I | 13.3 | 13.3 | 1.9 | 15.2 | 1.2 (40 MWh) |

**Reading the table:**
- "Instructed hours" in this table means **site-congested** hours.
- **Under S2c the report-cap gap is a diagnostic**, the distance to the old report-based benchmark. It is **not** a shortfall of S2c, because S2c does not use the report cap. S2c's actual settlement errors are small: 1.3k over / 1.0k under (T3c) and 1.5k / 1.2k (T6c) $/day. They come from the noisy estimate.
- **Variant I: 3.7k $/day gross underpayment** = 2.5k in congested hours (forecast-based cap) + 1.2k of curtailment that was never instructed. Net of 0.6k overpayment, the settlement error is 3.1k $/day.

**Market value of exports.** Changes are small against ~59.6k $/day: T1 −9; T3 +232; T6 +235; T3c +115; T6c −722 $/day. The measured damage is mainly **financial (transfers)**, not lost market value.

### 4.5 Robustness

**Battery rule.** ΔEnergy vs honest, MWh/day:

| Treatment | Relaxed (primary) | Strict |
|---|---|---|
| T1 R/S0 | −1.7 | −78.9 |
| T2 R/S1 f=5λ | +6.1 | +2.6 |
| T3 R/S2 | −3.2 | −73.0 |
| T5 C/S1 f=5λ | +3.0 | +0.1 |
| T6 C/S2 | +8.5 | −51.8 |
| T3c R/S2c | −3.8 | −45.7 |
| T6c C/S2c | −31.9 | −40.9 |

The incentives and payments are almost unchanged (ΔProfit within 0.8k). The energy effect depends on the rule, by 0–77 MWh/day.

**No batteries.** Same inflation pattern under T1, T4 and T6:
- T1: paid 75.3 vs eligible 19.0k;
- T6: paid 20.4 vs 19.0k.

Storage raises the stakes but does not cause the incentive.

**Depth of under-reporting (S2c).** The lowest option was binding, so I widened it:

| Lowest option | T3c bias high | T3c ΔE | T6c bias high | T6c ΔE (MWh/day) | T6c ΔMarket value | T6c paid |
|---|---|---|---|---|---|---|
| −0.1 | −0.10 | −3.8 | −0.10 to 0.05 | −32 | −0.7k | 17.6k |
| −0.25 | −0.22 | −9.5 | −0.09 / +0.04 | −99 / −125 | −1.8k / −2.6k | 19.8k / 20.6k |
| −0.5 | −0.32 | −14.9 | −0.16 / −0.30 | **−426 / −454** | **−6.8k / −7.3k** | 29.9k / 27.2k |

- **Pro-rata (R):** partly self-limiting. Large owners stop early because deeper cuts would end the paid congestion.
- **Capacity shares (C):** owners split roles. Some report cap to keep congestion on (22–24 h/day); the others under-report to be paid for curtailment.
- At −0.5, T6c loses ~16% of exports.

### 4.6 Learning (modified EXP3, v2, unclipped rewards)

Final policies on test days. Bias as a share of nameplate. Seed 95% CI half-widths ≤ 0.02; they measure **algorithm randomness only** (same days, same data), not empirical uncertainty.

**Headroom baseline.** Uniform play over the 7 options gives 0.26 / 0.22 / 0.17 (low / mid / high), because high-wind hours have less room below the cap. Variant I learners stay exactly there. Read every bias against this baseline.

| Treatment | Daily reward (primary) | Bin reward (robustness) | Equilibrium | Learning vs equilibrium (daily) |
|---|---|---|---|---|
| T1 R/S0 | 1.00 / 0.45 / 0.44 | 1.01 / 0.71 / 0.45 | 1.03 / 0.72 / 0.48 (cap) | Low and high match; mid incomplete (cap mass 0.41) |
| T2 R/S1 f=5λ | 0.01 / 0.09 / 0.05 | 0.01 / 0.05 / 0.05 | τ everywhere | Near τ; mid partly (mass on {0, τ} 0.46) |
| T5 C/S1 f=3λ | 0.04 / 0.29 / 0.36 | 0.02 / 0.58 / 0.38 | τ / cap / cap | Yes: fails only in congested bins |
| T3 R/S2 | 0.41 / 0.25 / 0.04 | 0.70 / 0.60 / 0.04 | 0.1–cap / 0.5–cap / 0–τ | Direction yes; mid only at baseline |
| T6 C/S2 | 0.47 / 0.30 / 0.29 | 0.81 / 0.50 / 0.29 | 0.5–cap / 0–cap / 0.25–0.5 | Yes: above baseline in all bins |
| T3c R/S2c | 0.28 / 0.17 / **−0.07** | 0.46 / 0.35 / **−0.07** | 0–0.5 / 0–0.1 / −0.1 | High-bin **reversal** yes (P(−0.1) ≈ 0.8) |
| T6c C/S2c | 0.30 / 0.21 / 0.17 | 0.36 / 0.15 / 0.17 | 0.05–cap / 0–cap / −0.1 to 0.05 | **Not learned** (at baseline) |
| Variant I | 0.26 / 0.21 / 0.17 | 0.26 / 0.22 / 0.17 | any | Yes: regret exactly 0 |

Daily and bin rewards give the same sign for every pattern. Bin rewards learn faster and give larger bias (about twice as large under S2).

**Pre-registered predictions (daily reward primary):**

| Prediction | Result |
|---|---|
| L3, L4, L5, L6 | **Met** under both rewards (4 of 9 outright) |
| L1 S0 saturation, L2 S1 flat at τ | Met with bin rewards only; **partial** with daily (mid bin) |
| L7 C/S2c deflation | **Not learned**. With floor −0.1, deflation changes k = min(ℓ, κ) in only 9% (train) / 15% (test) of high-bin owner-hours, so options pay almost the same |
| L8 Variant I | Invariance exact. The "no slope" criterion was misspecified (headroom) and corrected after the run |
| L9 regret falls | Mostly met for bias learners; declaration learners fall slowly or not at all |

**Approximate, not exact, equilibrium learning.** Learned modal profiles have mean maximum deviation gains of 30–670 $/day (profit ~15k $/day per owner). Storage declaration is learned slowly: P(hide) under S0 is 0.62–0.66.

**Outcomes of learned play (k$/day):**

| Treatment | Paid | Overpaid | Paper congestion (h/day) |
|---|---|---|---|
| T1 | 118–125 | 101–108 | 13.3 |
| T2 f=5λ | 21–23 | 7–9 | 2.6–2.8 |
| T5 f=3λ | 53–60 | 37–44 | – |
| T3 | 16.1–16.6 | – | 9.6–12.9 |
| T3c | 16.7–16.9 | – | 7.4–10.8 |
| Variant I | 13.3 | – | 1.6 |

---

## 5. Theory vs simulation

Code: `sim/theory.py` (closed forms), `sim/theory_examples.py` (worked examples, run with the engine), `sim/tests/test_engine.py` (tests).

### 5.1 What the assumptions give

Assumptions (A), spec §9: the hour's congestion state is fixed, rivals' reports are fixed, the report cap does not bind, and the owner can fill its share. Notation: a = K·S/L² ∈ (0,1), with S = rivals' reports and L = total reports.

| Result | Statement | How strong |
|---|---|---|
| **T0** S0 total payment | If every report exceeds its share in every hour, Σv = L − K under R and C, so paid = λ·Σ_t (L_t − K) | **Exact, global**; does not depend on wind |
| **P1** S0 | ∂U/∂ℓ = λ (C, ℓ > κ); λ(1−a) + p̂a (R) | C: linear, so **cap is the best report** while the hour stays congested. R: same if p̂ ≥ 0; can fail at very negative prices |
| **P2** S2 | C: 0 inside a congested hour. R: (p−λ)a. Three channels remain: **trigger** (+(λ−p) per induced lost MWh), **cap** (+λ per MWh while v < lost), **charging** (+V_s per stored MWh) | Signs exact. **Which channel wins in each bin is not derived**; it depends on prices and forecast errors |
| **P2c** S2c | R: (p−λ)a. C with ℓ < κ: p − λ, constant down to ℓ = 0 while L > K | C: the optimum is a **corner** (ℓ = 0) that needs another owner to keep L > K, so **roles split**. R: limited because owners are pivotal for the trigger |
| **P3** S1 | C: inflation beyond τ pays iff αz(λ+f) < λ, i.e. f < f* = λ(1/(αz) − 1). R: threshold λ + (p−λ)a. Within τ only the repayment αzλ < λ applies, so owners inflate to τ. Hidden storage: α(λ+f) ≥ λ | C: **exact, linear**. R: **local**, varies by hour. Conditional on random audits, z and the records-based fine |
| **VI** Variant I | Reports enter no payoff, so every report gives the same payoff (weak IC, not strict truth) | **Exact by construction** |
| **ID** Accounting | min(v, y) + (y − v)⁺ = y | Algebraic identity |
| **HR** Headroom | Cap bias (N+P−μ)/N falls as μ rises | Exact |

**Not given by the theory:**
- existence or uniqueness of pure equilibria (a finite game guarantees only mixed equilibria; multiple pure equilibria were found);
- the size of each P2 channel by bin, and the energy and market-value effects;
- learning convergence. Even standard no-regret learning only guarantees that time-averaged play approaches **coarse correlated equilibria**, not Nash. Our modified EXP3 has no guarantee.

### 5.2 How well simulation matches

| Result | Theory predicts | Equilibrium | Learning (daily) | Match |
|---|---|---|---|---|
| T0 | 129,956.0 $/day | 129,956.0 (R and C) | 118–125k (not fully at cap) | **Exact** |
| T0 paper congestion | 24 − 10.7 = 13.3 h if all hours triggered | 13.3 (T1, T3, T4, T6, T6c) | 9.6–13.3 | **Exact** |
| P1 + HR | Cap in every bin; realized bias = headroom | 1.03 / 0.72 / 0.48 | 1.00 / 0.45 / 0.44 | **Exact** (eqm); learning incomplete in mid |
| P2 inside the hour, C | No gain | T6 has payoff-identical equilibria | – | Consistent |
| P2 trigger channel | Inflate where congestion is uncertain | Low/mid inflated; all 24 h triggered | Low above baseline (T3 0.41, T6 0.47) | **Direction**; size numeric |
| P2 vs P2c (cap channel removed) | High bin: p < λ in 84–88% of hours → deflate once the cap channel is gone | T3 0–τ → T3c −0.1 | 0.04 → −0.07 | **Direction** |
| P2c not local (C) | Corner + role split | Role split; −426 / −454 MWh/day at floor −0.5 | Not learned at floor −0.1 | Equilibrium **qualitative**; learning no |
| P3 (C) | f* = 4λ | 5λ: τ everywhere; 3λ: fails in mid/high | T5 3λ: 0.04 / 0.29 / 0.36 | **Exact** |
| P3 (R) | Threshold varies by price | 3λ: two equilibria (all-τ, or mid inflation) | – | Consistent |
| P3 within τ | Inflate exactly to τ | τ everywhere at 5λ | Mass on {0, τ} | **Exact** |
| P3 storage | Declare iff f ≥ 4λ | Declare at 5λ; hide at 3λ (T5) | P(declare) 0.57 (T2 5λ) | Eqm **exact**; learning slow |
| VI | Invariance | Any profile | Regret exactly 0 | **Exact** |
| ID | Identity | Holds in all treatments | – | **Exact** |
| HR | Uniform baseline | 0.26 / 0.22 / 0.17 | Variant I 0.26 / 0.21 / 0.17 | **Exact** |
| P4 | λ_q − λ_c per hidden MWh | – | – | Not run |

**Summary:** every closed form matches the simulation exactly where it applies. The theory signs every channel, but the simulation is needed to rank them by bin and to size energy effects. Learning reproduces the directions, with smaller magnitudes under the primary daily reward, and misses two weak incentives (T6c deflation, storage declaration).

### 5.3 Worked examples

Toy site: two owners, nameplate N = (10, 5), limit K = 9, capacity shares κ = (6, 3), λ = 30 $/MWh, one hour, no batteries, true wind = forecast = estimate unless stated. All numbers are engine outputs (`python -m sim.theory_examples`).

**E1, P1 (S0 rewards inflation).** Congested hour, W = (8, 4), p = 40. Owner 2 reports 6 instead of 4.
- C: share stays 3; claimed reduction 1 → 3; payment 30 → 90. Gain **+60 = λ × 2**.
- R: share 3 → 3.86, so +0.86 MWh exported and payment 30 → 64.3. Gain **+68.6**. Marginal at the honest report: λ(1−a) + pa = 15 + 20 = 35 $/MWh (a = 0.5).

**E2, T0 (S0 pays reports, not wind).** Both owners report nameplate (10, 5); real wind is (2, 1), so nothing is curtailed. Paid **180 = λ(L − K) = 30 × 6** under both R and C. On the real data the same formula gives 129,956.0 $/day, equal to the simulation.

**E3, P2 (S2 inside a congested hour).** As E1, under S2.
- C: gain **0**.
- R: gain **+8.6** at p = 40 and **−8.6** at p = 20, i.e. (p − λ) × 0.86.

**E4, trigger channel.** W = μ = (4, 4): total 8 < K = 9, no real congestion. p = 10, C/S2. Owner 2 reports 5.5: the hour is triggered, 1 MWh is curtailed and paid 30. Gain **+20 = (λ − p) × 1**. The payment is accurate (1 MWh was truly lost), but the loss was created by the report. This is the 13.3 h/day of paper congestion under S2.

**E5, cap channel.** Owner 2 under-forecasts honestly: μ₂ = 4, W₂ = 5. C/S2, p = 40. It loses 2 MWh but is paid **30** (cap v = 1). Reporting 5 raises the payment to 60: **+30**. Honest owners are underpaid; inflating corrects their own payment.

**E6, charging channel.** As E4, but owner 2 has an empty battery and a stored MWh is worth V_s = 34 $. Reporting 5.5 creates an instruction, which permits charging: 1 MWh is stored instead of exported. Gain **+24 = V_s − p**.

**E7, P2c (under-reporting and role split).** C/S2c, W = (8, 4), p = 10 < λ.

| Reports (owner 1, owner 2) | Congested | Payoff 1 | Payoff 2 | Site export (MWh) |
|---|---|---|---|---|
| (8, 4) honest | yes | 120 | 60 | 9 |
| (8, 2) | yes | 120 | 80 | 8 |
| (8, 0) | **no** | 80 | 3.3 | 8.3 |
| (10, 0) | yes | 120 | **120** | **6** |

- Owner 2 gains λ − p = 20 per MWh under-reported. It is paid with **no individual instruction** (v₂ = 0).
- Alone, reporting 0 ends the congestion (pivotal), which limits deflation under R.
- If owner 1 inflates to 10, which costs it nothing, owner 2 is paid 120 and site exports fall by a third while the line has spare room. This is the T6c role split.

**E8, Variant I (report-independent).** Owner 2's payoff is identical for every report from 0 to 10 (spread 0.0). Its costs:
- (a) honest under-forecast (μ₂ = 4, W₂ = 5): 2 MWh lost, paid 30 → **underpaid 30**;
- (b) forecast (5, 3) sums to 8 < K but true wind (6, 4) sums to 10: no instruction, 1 MWh curtailed, **paid 0**.

**E9, P3 (deterrence, C/S1, α = 0.2).** Expected gain per MWh beyond τ = λ − αz(λ + f):

| | f = 3λ | 4λ | 5λ | Threshold f* |
|---|---|---|---|---|
| z = 1 | +6 | 0 | −6 | 4λ |
| z = 0.5 | +18 | +15 | +12 | 9λ |

With imperfect detection the threshold more than doubles.

**E10, P3 under R.** R/S1, f = 3λ, a = 0.5. Marginal gain from inflation: **+11 at p = 40, −19 at p = −20** (theory: λ + (p − λ)a − α(λ + f)). The same fine deters in some hours and not in others. This explains the two equilibria under R at 3λ.

**R3, headroom (real data).** Cap bias by bin is 1.03 / 0.72 / 0.48 (= T1 equilibrium bias). Uniform play gives 0.26 / 0.22 / 0.17. A falling raw bias across bins is therefore not evidence of a strategic pattern on its own.

---

## 6. Main findings

1. **Unchecked compensation pays reports, not wind.** All owners report cap in every bin. The payment is λ·24·(Σ(N+P) − K) = 130.0k $/day under both rules, against 16.1k of physical lost generation. Realized bias is largest in the low bin (headroom).
2. **Audits deter inflation beyond the tolerance, when the fine clears a conditional threshold.** f* = λ(1/(αz) − 1) = 4λ at α = 0.2 and perfect detection; 9λ if half of violations are detected. At 5λ owners inflate exactly to τ and declare storage, and 5.8k $/day overpayment remains. At 3λ, C fails in congested bins.
3. **Verification (S2) fixes the money, not the reports.** Overpayment falls from 113.9k to 2.4–2.8k $/day (−98%), but owners still inflate in low/mid bins, and every hour is triggered: 13.3 h/day of congestion without physical congestion (honest: 1.6).

   | Where the report still enters | What owners do |
   |---|---|
   | Trigger | Inflate to create instructions |
   | Payment cap | Inflate to lift it; honest owners are underpaid |
   | Allocation | Under-report to be paid for curtailment (S2c). Under capacity shares this becomes severe: up to 16% of exports lost (floor −0.5, one of two equilibria) |

4. **Partial reforms move the incentive.** Removing the report cap (S2c) closes inflation through the cap and opens under-reporting through the allocation.
5. **Among the mechanisms tested, only the report-independent design (Variant I) removes the reporting incentive.** It costs accuracy: 3.7k $/day gross underpayment (3.1k net) from forecast errors and uninstructed curtailment. **Strategic robustness and settlement accuracy are different objectives.**
6. **Adaptive owners largely reproduce the equilibrium patterns, approximately.** Under the primary daily reward the directions match (saturation, flat at τ, falling, reversal), with smaller magnitudes. Two weak incentives are not learned: T6c under-reporting and storage declaration.
7. **Storage amplifies but does not cause the problem.** The battery rule drives the energy effects (0–77 MWh/day), not the incentives.

**Conclusion.** Verification of curtailment claims is necessary but not sufficient when reports also set the instructions, the allocation or the eligibility for compensation. It removes almost all overpayment, but not inflated reports or instructions without physical congestion. Partial reforms can suppress one reporting incentive and expose another. Report independence removes these incentives in the tested design, but introduces forecast-driven settlement errors. Adaptive learning largely reproduces the mechanism-specific patterns predicted by the equilibrium analysis.

These are simulation results for a hypothetical contract on one ERCOT-calibrated site, not observed market losses.

---

## 7. Corrections made along the way

| Issue | Fix |
|---|---|
| Terminal battery value omitted wear | Added (rev. 2.1); the storage tests pass only with the fix |
| Honest owners fined on 97% of days (day-ahead forecast vs τ = 5%) | Fine base = bias against the owner's forecast records (user decision, rev. 2.2) |
| Grid lacked β = τ, so "inflate to τ" appeared as 0.1 | Added 0.05 (rev. 2.3) |
| Strict battery rule exaggerated energy losses | Relaxed rule made primary (rev. 2.4) |
| "$9/day" Variant I error hid offsetting errors | Gross over/under against physical lost generation |
| S2c "paid 15.5k vs eligible 9.0k" looked inconsistent | The benchmark is capped by reports; reconciled exactly |
| Under-reporting option −0.1 was binding | Checked −0.25 and −0.5; the effect is not local |
| Pre-registration miss | The trigger channel applies to R/S2 too (I4) |
| Learning v1 clipped rewards; audit learners drifted to cap | Unclipped v2. Treatments without fines identical; audits now match theory |
| Learning test "no slope under Variant I" | Misspecified (headroom); use the Variant I baseline |
| **Review of Steps 1–4 (this revision):** | |
| "S0 inflation largest in high-congestion hours" | Wrong: cap in every bin; realized bias largest in low (headroom) |
| "Audits eliminate inflation"; "f* = 4λ makes owners honest" | Deterrence beyond τ only; threshold conditional on α, z, records |
| "S2 removes inflation" | Wrong: S2 removes overpayment, not inflation or paper congestion |
| S2c report-cap gap called a shortfall | Diagnostic against the report-based benchmark only |
| Variant I "3.7k underpayment" | Gross; net 3.1k |
| "5 of 9 predictions met"; bin rewards shown as headline | 4 met outright; daily reward (pre-registered primary) now leads |
| "EXP3" | Modified EXP3 (adaptive scaling, unbounded rewards); no standard guarantee |
| Audit sampling | Code: independent per owner, α = 0.2; spec: one owner-day per day. Same per-owner probability; equilibria unaffected |

## 8. Limitations

- One site, 30 test days, one season. Hypothetical owners and contract.
- Equilibria hold on the strategy grid only; several are not unique.
- Thresholds are conditional on random audits, α = 0.2, z = 1 and access to the owners' forecast records (a strong assumption).
- The honest forecast is day-ahead (COP), and the mid bin is miscalibrated out of sample.
- Battery behaviour follows a fixed rule; it is not optimized.
- Energy and market value are not welfare.
- Learning: modified EXP3 without a regret guarantee; 20,000 rounds resample 30 training days; seed CIs show only algorithm randomness. The −0.1 floor makes S2c learning a lower bound.

## 9. Next steps (review priorities)

| Priority | Item |
|---|---|
| P1 | Fixed-scale EXP3 validation (action-independent reward bound), daily reward only |
| P1 | Sensitivity to λ (15, 60), detection z < 1, and estimate error σ_est: equilibrium solves |
| P1 | Mechanism comparison figure: deviation gains, settlement accuracy, paper congestion, energy/market value |
| P2 | Learning with the −0.25 floor (T6c) |
| Drop | Two-rate settlement (P4), new markets, attacks or algorithms |

## 10. Files

| File | Content |
|---|---|
| `sim/engine.py`, `sim/params.py`, `sim/data.py` | Model, parameters, data |
| `sim/theory.py`, `sim/theory_examples.py` | Closed forms; worked examples E1–E10 and real-data checks |
| `sim/equilibrium.py`, `sim/run_step3.py` | Equilibria and core experiments |
| `sim/run_step3c.py` | Accounting reconciliation, market value, deflation-floor check |
| `sim/learning.py`, `sim/run_step4.py` | EXP3 learning and analysis (`STEP4_VERSION=v2`) |
| `sim/tests/test_engine.py` | Unit and theory tests |
| `results/step3_summary.csv`, `step3_profiles.json` | Equilibrium results |
| `results/step3c_*.csv` | Accounting and deflation-floor results |
| `results/step4_v2/*.csv` | Learning results (`results/step4/` = v1, clipped) |
