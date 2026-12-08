# Unified optimization formulation — v1

**Status:** definition frozen 2026-12-04 for experiments E1–E8 (§8).
**Derived from:**
- `FORMULATION_v0.md`;
- deltas D1–D8 of `REVIEW_v0.md`;
- the external review and our assessment in `REVIEW_v0_external.md`.

Anything not restated here is unchanged from v0: data, parameters (§14 of v0), objective, and deficit measures (26), (28).

## 1. What changed from v0

| Δ | Change | Source |
|---|---|---|
| 1 | P1 is an LP. Matched relaxed planner P1($\mathcal S$) with 18 cases per day | D1, X10 |
| 2 | Two allocation rules: proportional rationing (PR) and weighted water-filling capacity shares (CS) | D6, X4 |
| 3 | Two realization priorities: R1 (wind curtailed first) and R2 (discharge cancelled first), both with absorption of rejected wind (R1a, R2a). Reference treatment: PR-R1a | D2, D3, X3, X5 |
| 4 | Plans must be physically feasible under full acceptance. Compliance is measured on the plan (robust), on the actual path (actual), or not at all (relaxed) | D4, X7 |
| 5 | Best responses use MILPs with certified lower and upper bounds | D5, X8 |
| 6 | Only the energy floor $s\ge B$ is relaxed (V1). Power headroom and POI headroom stay enforced; $K$ is never relaxed | X6 |
| 7 | Congestion means binding exports $\sum_ix_{it}\ge K^E-10^{-6}$. Wind surplus $\sum_iW_{it}>K^E$ is reported separately | X2 |
| 8 | Oracle values are labelled as such, not as upper bounds | X11 |

Notation is as in v0, except that the allocation ratio is now $\theta_t$, not $\alpha_t$. The reserve fraction stays $\rho$ ($H_i=\rho P_i$), and $\eta^c\eta^d$ is always written out.

## 2. Plans (strategies)

A plan for operator $i$ is $a_i=(c_{it},d_{it},r_{it})_{t}$ with request $q_{it}=W_{it}-r_{it}-c_{it}+d_{it}\ (\ge0)$. It must satisfy:

$$c,d,r\ge0,\quad c_{it}+r_{it}\le W_{it},\quad c_{it}\le P_i,\quad d_{it}\le P_i-H_i,\quad c_{it}d_{it}=0$$

It must also satisfy, under **full acceptance**, the planned SOC path:

$$s^{plan}_{i,t+1}=s^{plan}_{it}+\big(\eta^c_ic_{it}-d_{it}/\eta^d_i\big)\Delta t,\qquad 0\le s^{plan}_{it}\le E_i,\qquad s^{plan}_{i0}=s_{i0},\ \ s^{plan}_{iT}\ge s_{i0}.$$

Plans are open-loop and are submitted once. Rivals' requests $Q_{-i,t}$ therefore do not depend on $i$'s deviation.

## 3. Realization engine (per hour $t$, given all plans and the actual SOC $s_{it}$)

1. **Allocation.** $Q_t=\sum_jq_{jt}$.
   - **PR:** $x_{it}=q_{it}\min\{1,K^E/Q_t\}$.
   - **CS:** $x_{it}=\min\{q_{it},\theta_tN_i\}$, with $\theta_t$ chosen so that $\sum_ix_{it}=\min\{K^E,Q_t\}$.
2. **Executed discharge.** Let $w_{it}=W_{it}-r_{it}-c_{it}$.
   - **R1:** $\widetilde d_{it}=\min\{d_{it},x_{it}\}$.
   - **R2:** $\widetilde d_{it}=[x_{it}-w_{it}]_+$.

   In both cases $\widetilde d\le d$.
3. **Clip planned charging.** $c'_{it}=\min\{c_{it},(E_i-s_{it})/(\eta^c_i\Delta t)\}$. Wind that cannot be stored is curtailed, and the request is unchanged.
4. **Rejected wind.** $\omega_{it}=w_{it}-(x_{it}-\widetilde d_{it})\ \ge0$.
5. **Absorption.** Only when $\widetilde d_{it}=0$:
   $$c^{x}_{it}=\min\{\omega_{it},\ P_i-c'_{it},\ (E_i-s_{it})/(\eta^c_i\Delta t)-c'_{it}\}.$$
   Otherwise $c^x_{it}=0$.
6. **Outcomes.**
   - $\widetilde c=c'+c^x$
   - $\widetilde r=r+(c-c')+\omega-c^x$
   - $s_{i,t+1}=s_{it}+(\eta^c_i\widetilde c_{it}-\widetilde d_{it}/\eta^d_i)\Delta t$

**Identities.** These are the tests in E2:
- Energy conservation: $W=\widetilde c+\widetilde r+(x-\widetilde d)$.
- $\sum_ix\le K^E$.
- $\widetilde c\,\widetilde d=0$.
- $0\le s\le E$.
- **$s^{act}_{it}\ge s^{plan}_{it}$ for all $t$**, by induction from $\widetilde d\le d$, $\widetilde c\ge c$ unless clipped at $E$, and clipping only binding at $s^{act}>s^{plan}$.

Payoff: $U_i=\sum_t(p_tx_{it}+p^{AS}H_i-\gamma_i\widetilde d_{it})\Delta t$. Welfare: $J=\sum_{i,t}(p_tx_{it}-\gamma_i\widetilde d_{it})\Delta t$.

## 4. Compliance modes

Let $\mathcal S$ be the set of operators allowed to violate.

| Mode | Floor for $i\notin\mathcal S$ | Floor for $i\in\mathcal S$ |
|---|---|---|
| robust | $s^{plan}_{i,t+1}\ge B_i$ | none |
| actual | $s^{act}_{i,t+1}\ge B_i$ | none |

For a best response of $i$ against fixed $a_{-i}$, there are three values:
$$V_i^{robust}\le V_i^{actual}\le V_i^{relaxed}.$$

Gain decomposition, relative to the compliant equilibrium payoff $U_i(a^L)=V_i^{robust}(a^L_{-i})$:
$$G_i=\underbrace{V_i^{actual}-V_i^{robust}}_{\text{scheduling flexibility}}+\underbrace{V_i^{relaxed}-V_i^{actual}}_{\text{actual noncompliance}}.$$

Only the second term is a gain from violating the reserve.

## 5. Problems

| Problem | Definition | Class |
|---|---|---|
| P1($\mathcal S$) | Planner LP, floors removed for $i\in\mathcal S$. Lemma: no discharge in hours with curtailment (REVIEW_v0_external §2.1) | LP |
| P2 | Pure NE in plans, robust mode, $\mathcal S=\varnothing$, for each treatment $(A,R)\in\{PR,CS\}\times\{R1a,R2a\}$ | Game; certified MILP best responses |
| P3($k$) | $V_k^{robust},V_k^{actual},V_k^{relaxed}$ against $a^L_{-k}$ | 3 certified MILPs |
| P4($k,j$) | NE between $k$ and $j$, both relaxed, with the others at $a^L$ | Restricted game |

**Methodology equation.**
$$J^D(\mathcal S)-J^{SO}(\varnothing)=\underbrace{J^{SO}(\mathcal S)-J^{SO}(\varnothing)}_{\text{released reserve-energy value}}-\underbrace{J^{SO}(\mathcal S)-J^D(\mathcal S)}_{\text{coordination loss}\ \ge0}.$$

Interaction: $\Gamma_{kj}=G^{(2)}_k+G^{(2)}_j-G^{(1)}_k-G^{(1)}_j$. The planner analogue is $\Gamma^{SO}_{kj}=J^{SO}(\{k,j\})-J^{SO}(\{k\})-J^{SO}(\{j\})+J^{SO}(\varnothing)$.

## 6. Best-response computation and certification

At fixed $Q_{-i,t}$:
- **PR:** $x=f(q)=\min\{q,K^Eq/(q+Q_{-i,t})\}$, which is concave.
- **CS:** $x=\min\{q,\theta^*_iN_i\}$, which is exact with one kink.

Binaries are needed for:
- $c\,d=0$;
- $\min\{d,x\}$ (R1) or $[x-w]_+$ (R2);
- the absorption switch $\widetilde d=0$;
- the clip at $E$ in actual mode.

Bounds (PR):
- **Lower bound $\underline V$:** the chord-MILP incumbent, re-simulated exactly with the §3 engine.
- **Upper bound $\overline V$:** the tangent-cut MILP with $x\le f(q)$.
- **Refinement:** add breakpoints at the incumbent's $q_t$ until $\overline V-\underline V\le\epsilon_{BR}=\max(\$0.01,\ 10^{-5}|\underline V|)$ per operator-day.

Equilibrium:
- Gauss–Seidel best-response iteration.
- Certificate: $\varepsilon(a)=\max_i[\overline V_i-U_i(a)]\le\epsilon_{NE}=\max(\$1,\ 10^{-4}J)$ per day.
- Starts: the P1 solution, no battery use, and maximum request.
- Report every distinct equilibrium.
- **Selection for $G$ and $\Gamma$:** the equilibrium reached from the P1 start.
- If iteration does not converge in 200 rounds, report the day as non-converged with its $\varepsilon$. Never drop it silently.

## 7. Metrics (every run)

**Welfare and payoffs**
- $J$, $U_i$, $J^{SO}(\mathcal S)-J^D(\mathcal S)$.
- Efficiency gap $\mathcal L=(J^{SO}(\varnothing)-J^L)/J^{SO}(\varnothing)$.

**Congestion and allocation**
- Binding hours and wind-surplus hours, reported separately.
- POI dual (P1).
- **Request inflation** $\sum_t[q_{it}-w_{it}]_+$, compared with $\sum_t\widetilde d_{it}$.
- **Wasteful discharge:** $\sum\widetilde d$ in hours with $\sum_j\widetilde r_{jt}>0$. This is 0 for every planner solution.
- Total curtailment.

**Reserve**
- $v$, $\delta H$, $D_k$, $F_k$ on actual SOC.
- Planned deficit, separately.
- Floor duals (P1).

**Mechanism tags per violating interval** (interpretive, not mechanical)
- Arbitrage: uncongested sale, recharge later.
- Share-grab: discharge in a binding hour that raises $x_i$ at rivals' expense.

## 8. Experiments

Data: 60 Anchor days, 5 operators, ERCOT Mar–Apr 2025. Primary $\rho=0.2$, $\gamma=\$10$, $\eta=0.922$.

Every run gets a script in `checks/` or `src/`, an output in `results/`, and a line in the README run log.

| ID | Experiment | Runs | Must pass before moving on | Status |
|---|---|---|---|---|
| E0 | P1 LP at $\rho\in\{0,.1,.2,.3\}$ | 240 LPs | Cycle-free; feasible | ✓ done |
| E0b | Congestion re-check | 120 LPs | — | ✓ done |
| **E1** | **P1 benchmark completion.** The 18 cases per day ($\varnothing$, 5 singles, 10 pairs, $\mathcal I$, $\rho=0$) at $\rho=0.2$; $\varnothing$ and $\mathcal I$ at $\rho=0.1,0.3$. Record floor and POI duals, binding vs wind-surplus, per-operator deficits, $\Gamma^{SO}_{kj}$ | 1,080 + 240 LPs | Reproduce E0 numbers exactly; lemma: 0 discharge–curtailment overlaps; $J^{SO}$ monotone in $\mathcal S$ | Next |
| **E2** | **Realization engine** PR/CS × R1a/R2a, with unit and property tests | 10⁴ random hours | All §3 identities; toy example gives $(5,5)\to(5.652,4.348)$ with 13 MWh curtailed under R1 and 0 discharge under R2; CS matches brute-force water-filling; CS one-kink formula matches the engine | Next |
| **E3** | **Best-response validation.** 2 operators; $T\in\{1,2,4\}$; random and hand instances | ~500 instances | Certified MILP = grid brute force within $\epsilon_{BR}$; §8.3 example (\$70 at $\eta=1$, \$87.21 at 0.922); R2 one-hour closed form; with non-binding POI, BR = single-operator LP; $V^{robust}\le V^{actual}\le V^{relaxed}$ | Before E4 |
| **E4** | **P2 compliant equilibria.** 4 treatments + non-binding-POI control; 3 starts. Pilot on 10 days, then all 60 | ≈ 60 × 5 × 3 equilibria | Control: $J^L=J^{SO}$; $\varepsilon\le\epsilon_{NE}$; $J^{SO}\ge J^L$ | — |
| **E5** | **P3**, every $k$ × 4 treatments: $V^{robust},V^{actual},V^{relaxed}$, $G_k$ split, deficits, tags, $J^{SO}(\{k\})-J^D(\{k\})$ | 5 × 4 × 60 × 3 BR | $G_k\ge0$; non-binding POI: $G_k$ = P1($\{k\}$) gain; coordination loss $\ge0$ | — |
| **E6** | **P4**, every pair × 4 treatments: restricted NE, $\Gamma_{kj}$ vs $\Gamma^{SO}_{kj}$ | 10 × 4 × 60 | $\varepsilon\le\epsilon_{NE}$; all starts reported | — |
| **E7** | **Drivers.** Regress or tabulate violating intervals on $p_t$, binding status, $a_{it}$, $W$, SOC, later minimum price and floor dual; mechanism tags; §2.6 condition as interpretation | analysis | Tags cover the total deficit | — |
| **E8** | **Robustness.** $\rho\in\{0.1,0.3\}$ for the E4–E5 headline; $p^{AS}\in\{0,10,30\}$ (accounting only); with and without 2025-04-07; paired day bootstrap (1,000) | re-runs | — | — |

**Deferred:**
- E9: enforcement penalty $\kappa$ and the critical $\kappa^*$.
- E10: information structures (v0 §13).
- V2: power-headroom violation.
- V3: POI-headroom violation, which first needs a control and responsibility rule.

**Headline questions and the run that answers each**
1. Is there a legal coordination loss, and is it caused by the allocation rule? E4 (PR vs CS).
2. Is there a private incentive to really violate, beyond scheduling flexibility? E5, from the decomposition.
3. Does competition for the shared line add a share-grab motive the planner never has? E5/E7: wasteful discharge, binding-hour deficits, and $G_k$ vs the P1($\{k\}$) gain.
4. Are violations substitutes or complements? E6: $\Gamma_{kj}$ vs $\Gamma^{SO}_{kj}$.

## 9. Stated limitations (in addition to v0)

- The no-enforcement case is a counterfactual for the **gross incentive**. ERCOT already builds AS-related SOC into dispatch and monitoring, so these results do not show the behaviour is feasible there.
- Plans are open-loop under perfect foresight. Values are oracle values, not bounds on imperfect-information gains.
- Absorption is an automatic rule. Making it a choice is deferred.
