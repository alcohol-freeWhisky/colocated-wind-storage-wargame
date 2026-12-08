# External review of v0 + REVIEW_v0, and our assessment of it

**Date:** 2026-12-04. **Input:** an external review (pasted into the session) of `FORMULATION_v0.md`, `REVIEW_v0.md`, `checks/p1_lp.py` and `results/p1_lp_stdout.txt` at commit 10808ae. That reviewer read the code and outputs but did not rerun anything.
**New computation:** `checks/p1_congestion_recheck.py` → `results/p1_congestion_recheck_stdout.txt`.
**Outcome:** v1 is written as [`FORMULATION_v1.md`](FORMULATION_v1.md). `REVIEW_v0.md` stays unchanged; the corrections to it are listed in §3 below.

---

## 1. What the external review says (summary)

| # | Claim | Our verdict |
|---|---|---|
| X1 | REVIEW_v0's main findings are correct: P1 is an LP, proportional rationing rewards larger requests, priority matters, rejected wind should be storable, a matched relaxed planner benchmark is needed | Agree |
| X2 | E0 measured congestion as $\sum_iW_{it}>K^E$ (wind availability). Binding congestion is $\sum_ix_{it}=K^E$. The script looked at aggregate extra discharge, not individual deficits. So "the planner uses reserve energy only in uncongested hours" is not established | **Confirmed by rerun** (§2.1) |
| X3 | Run R1 and R2 as primary treatments; R1 is the reference for continuity, not because it is more realistic | Agree |
| X4 | Add capacity-share allocation by weighted water-filling, $x_i=\min\{q_i,\theta_tN_i\}$ | Agree; we show it is exact one-kink piecewise-linear at fixed rivals (§2.3) |
| X5 | Rejected-wind absorption: only when executed discharge is 0; separate planned and actual charging | Agree, with one precision (§2.5) |
| X6 | Relax only the energy floor (V1). Power headroom (V2) and shared-line headroom (V3) come later; V3 needs an institutional story; $K$ is never relaxed | Agree |
| X7 | Separate planned (robust) from actual compliance, with $V^{robust}\le V^{actual}\le V^{relaxed}$ and a two-part decomposition of the gain | Agree, and it is the most important addition. Two extra points in §2.4 |
| X8 | The piecewise-linear MILP is exact only for the approximated problem; the solution must be re-evaluated exactly, the approximation refined, and bounds certified | Agree; we give a construction for the bounds (§2.2) |
| X9 | REVIEW_v0's marginal condition is a special case. General form: $p_ta_{it}>\beta_{it}(\gamma_i+m^{charge}_{iu}/(\eta^c_i\eta^d_i))$ | Agree; we extend it to R2 and add the absorption kink (§2.6) |
| X10 | Decomposition $J^D(\mathcal S)-J^{SO}(\varnothing)=[\text{released value}]-[\text{coordination loss}]$; 18 planner LPs per day | Agree; coordination loss is provably $\ge0$ (§2.7) |
| X11 | Perfect-foresight gains are not upper bounds on imperfect-information gains; planner released value does not bound private violation gains | Agree. REVIEW_v0 §3.9 was wrong to say "upper bound" |
| X12 | Institutional claims checked against primary sources (CAISO 2021 notice; NPRR1186; RTC+B go-live 2025-12-05; NPRR1149 failed-quantity charges). ERCOT already enforces SOC for AS, so no-enforcement is a counterfactual for the gross incentive | Accept the framing. We did **not** re-verify the sources. Before the report, record the document URLs and reconcile "NPRR1186 introduced 2024-06-27" (external) with "implemented June 2024" (v0) |

---

## 2. Our additions and corrections to the external review

### 2.1 Congestion re-check (X2): numbers

$\rho=0.2$, 60 days, 1,440 hours. P1 vs P1($\mathcal I$).

| Quantity | Value |
|---|---|
| Wind-surplus hours, $\sum W>K^E$ | 768 (53 %) |
| Binding hours, $\sum q=K^E$: compliant / relaxed | 560 (39 %) / 571 (40 %) |
| Hours with extra aggregate discharge after relaxation | 63: **11 binding**, 0 wind-surplus |
| Hours where some operator is below its floor (relaxed) | 428: 160 binding, 164 wind-surplus; mean price \$34.7 vs \$25.3 overall |
| Hours with discharge and curtailment at the same time, any solution | **0** |

Binding hours are fewer than wind-surplus hours because negative-price hours curtail below $K^E$.

**Correction to REVIEW_v0 §3.5.** "0 % POI-congested" holds only for the wind-surplus definition. With binding congestion, 11 of 63 extra-discharge hours (17 %) are at the line limit: the line is filled by wind plus discharge, with no wind curtailed. The statement that does hold, and is proved, is the lemma below.

**Lemma (no discharge while curtailing).** If $\gamma_i>0$, no P1 or P1($\mathcal S$) optimum has $d_{it}>0$ and $r_{jt}>0$ in the same hour, for any $i,j$.
*Proof.* Lower $d_{it}$ and $r_{jt}$ by $\varepsilon$. Total export is unchanged. $s_i$ rises by $\varepsilon/\eta^d_i$ from $t+1$ on, which keeps the floor and terminal constraints. If that would push $s_i$ above $E_i$ at a later charging hour, cut that charging by the excess and curtail it instead; export is still unchanged. The objective rises by $\gamma_i\varepsilon$. ∎
Numerically, 0 violations across all solutions.

So the planner never does "discharge into an hour where wind is being thrown away". That is exactly the waste in the share-grab mechanism. The metric **executed discharge in hours with positive system curtailment** is 0 for every planner solution, so any positive value in P2–P4 is attributable to decentralization.

### 2.2 Certified best responses (X8)

At fixed rival requests, proportional rationing gives $x=f(q)=\min\{q,\ K^Eq/(q+Q_{-i,t})\}$. This is a minimum of two concave functions, so it is concave. Then:

- **Lower bound.** Take the MILP solution built on chord (interpolation) breakpoints, re-simulate it with the exact realization engine, and check feasibility. Its exact payoff $\underline V$ is achievable, so it is a valid lower bound.
- **Upper bound.** Replace $x=f(q)$ by the relaxation $x\le f(q)$, outer-approximated by tangent cuts $x\le f(q_k)+f'(q_k)(q-q_k)$ and $x\le q$. This set contains the true graph for any objective, including $p_t<0$ hours and the $\min\{d,x\}$ coupling. The MILP optimum $\overline V$ is therefore a valid upper bound.
- **Certification.** Add breakpoints at the incumbent's $q_t$ until $\overline V-\underline V\le\epsilon_{BR}$.

The equilibrium certificate then uses $\overline V$: $\varepsilon(a)=\max_i[\overline V_i(a_{-i})-U_i(a)]$.

### 2.3 Capacity shares are exact (X4)

Fix rival requests. Let $\theta^*_i$ solve $\sum_{j\ne i}\min\{q_j,\theta N_j\}+\theta N_i=K^E$, with $\theta^*_i=\infty$ if there is no solution. Then $x_i=\min\{q_i,\theta^*_iN_i\}$: one kink, and $\theta^*_i$ does not depend on $q_i$. The best response needs no approximation. Requesting more than $\theta^*_iN_i$ gains nothing, so request inflation has no value against fixed rivals. This makes it the clean control for the request-as-share-bid effect. This is not strategy-proofness of the dynamic game, because $\theta^*_i$ still depends on rivals' requests.

### 2.4 Planned vs actual compliance (X7): two additions

1. **Physical feasibility always refers to the plan.** Under every compliance mode, the submitted plan must satisfy $0\le s^{plan}\le E$, the terminal target and $d\le P-H$ under full acceptance. Only the reserve floor switches between plan, actual and none. Otherwise a request could claim discharge the battery could not deliver.
2. **"Actual" compliance makes it a generalized game.** $s^{act}$ depends on rationing, so it depends on rivals' requests. A strategy set defined by $s^{act}\ge B$ therefore depends on $a_{-i}$, which gives a generalized Nash equilibrium. Robust compliance keeps strategy sets independent. **Decision:** P2's legal equilibrium uses robust compliance. This is also the natural reading of an obligation checked on submitted schedules. $V^{actual}$ is computed only as a best-response value against fixed rivals, where it is well defined.

The nesting $V^{robust}\le V^{actual}\le V^{relaxed}$ needs $s^{act}\ge s^{plan}$ at every step. That holds for R1a and R2a under the clipping rule of FORMULATION_v1 §3, by induction: rationing only lowers executed discharge, and absorption only adds charging.

### 2.5 Absorption detail (X5)

- Only wind rejected by the POI is absorbed. Voluntary curtailment $r_{it}$ stays curtailed, because the operator chose it.
- Planned charging that cannot fit because absorption already filled the battery is clipped and curtailed. The request is unchanged.
- The full equations, with an energy-conservation identity, are in FORMULATION_v1 §3.

### 2.6 Marginal condition (X9) extended

- R1 (wind curtailed first): $\beta=1$ if $d<x$, and $\beta=a$ if $d>x$.
- R2 (discharge cancelled first): $\beta=a$ if $x>w$, and **$\beta=0$** if $x<w$. Below own wind, extra requested discharge raises the share at zero energy cost. This is the costless inflation of X3, in one line.
- With absorption there is also a **discrete** term. In an hour where executed discharge goes from 0 to positive, the operator loses the absorption it would have had. The condition is local and holds only away from that switch.
- Use the condition to interpret solutions, not to label intervals mechanically (agreeing with X9).

### 2.7 Coordination loss is non-negative (X10)

Under robust compliance and R1a/R2a, the realized decentralized outcome is feasible for P1($\mathcal S$):
- physics and SOC bounds hold;
- $\sum x\le K^E$;
- $\widetilde d\le d\le P-H$;
- non-violators keep $s^{act}\ge s^{plan}\ge B$;
- $s^{act}_T\ge s_0$;
- there is no simultaneous charge and discharge, because absorption happens only when $\widetilde d=0$.

So $J^{SO}(\mathcal S)\ge J^D(\mathcal S)$. This doubles as a numerical test.

### 2.8 Note on $p^{AS}$

$H_i$ is fixed and the payment is kept after a violation, so $p^{AS}$ changes no decision. The $p^{AS}\in\{0,10,30\}$ sensitivity is accounting only, with no re-solves.

---

## 3. Corrections to REVIEW_v0 (that file is kept unchanged)

| REVIEW_v0 | Correction |
|---|---|
| §1, §3.5: "using reserve energy pays only in uncongested hours"; "0 % POI-congested" | True only for wind-surplus hours. Binding: 11/63. Replace with the lemma in §2.1 |
| §3.5 marginal condition | Special case (R1, $d<x$, no absorption). General form in §2.6 |
| §3.6 / D5: best response "solved globally by HiGHS" | Global for the approximation only. Certify with the bounds in §2.2 |
| §3.6 / D4: plans feasible under full acceptance | Kept for physical feasibility. The floor is robust in P2, and robust / actual / none in P3 (§2.4) |
| §3.9: perfect-foresight gains are "upper bounds" | Not an upper bound in general. Label them "perfect-foresight (oracle) values" |
| §3.3: planner relaxation value as a benchmark for $G_k$ | It is not a bound on $G_k$ either, because a private violator can also take share from rivals |
