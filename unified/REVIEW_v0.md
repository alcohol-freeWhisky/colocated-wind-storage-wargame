# Review of the unified formulation v0

**Reviewed:** [`FORMULATION_v0.md`](FORMULATION_v0.md), proposed 2026-12-04.
**Compared against:**
- `docs/model_formulation.md`, especially §3–5 (common physics, realization) and §7 (single-farm reserve extension).
- `code/wargame/solvers/realize.py`.
- `Clean Start/game_spec_v1.md`.

**New computations:** `unified/checks/examples.py` and `unified/checks/p1_lp.py`. Outputs are in `unified/results/`. They cover the worked examples, P1 as an LP, and the planner-level relaxation P1($\mathcal S$) on the 60 Anchor days. Nothing else was run: P2–P4 are **not implemented**.

---

## 1. Verdict

Adopt the structure:
- one physical model;
- the violation-permitted set $\mathcal S$ as the only treatment parameter;
- P1 → P2 → P3 → P4;
- energy value and reserve shortfall reported separately.

It is a sound and well-scoped design. Before implementing P2, three problems need fixing, because each one changes what the results mean:

1. **The export request is a strategic share bid (§3.1).** Under proportional rationing of *requests*, inflating the request pays. The realization priority decides whether that inflation is costly or free. So "legal" P2 already contains request-sizing behaviour close to misreporting, and the realization priority is a first-order treatment, not a sensitivity.
2. **Rejected wind cannot be stored (§3.2).** Eq. (16) curtails all rejected wind even when the battery has room. The planner never faces this, so $J^{SO}-J^L$ would partly measure a rule artifact rather than a coordination failure.
3. **$J^D$ is benchmarked against the wrong optimum (§3.3).** $J^{SO}$ is compliant, while $J^D$ uses released reserve energy. A planner benchmark with the same relaxation, P1($\mathcal S$), is needed to separate "value of the released energy" from "coordination loss".

Two empirical findings from the P1 runs bear directly on the research questions (§3.4–3.5):
- The modeled violation can reach only **~16–18 %** of the reserve's energy-market cost. The rest comes from POI and power headroom, which stay enforced.
- At the planner level, using reserve energy pays **only in uncongested, high-price hours**, and the gains are concentrated on a few days.

---

## 2. Verified as stated

| Item | Check | Result |
|---|---|---|
| Allocation example (§3.4) | `examples.py` | 42.86 / 57.14 ✓ |
| Reserve energy, 2 MW × 1 h at $\eta^d=0.922$ | `examples.py` | 2.1692 MWh ✓ |
| §8.3 gain, $\eta=1$ | 2-hour LP | \$70.00 ✓ |
| §8.3 gain, $\eta=0.922$ (calibrated value) | 2-hour LP | \$87.21 total; \$66.47 per extra MWh $=90-20/\eta^2$. The figure in the text holds only for $\eta=1$. |
| Marginal-share derivatives (§7) | algebra | ✓ |
| Energy conservation of (15)–(17); $0\le s\le E$ | algebra | ✓, given $c\,d=0$: cancelled discharge implies $c=0$, so no overflow |
| $G_k\ge0$ (27) | $\mathcal A^L_k\subseteq\mathcal A^E_k$ since $L^E\le L^L$ | ✓ |
| Feasibility of every problem | Idling ($c=d=0$, $r=W$) is feasible when $B_i\le s_{i0}$, i.e. $\rho\le0.75\eta^d/\tau^{AS}=0.69$ at $E=1.5P$ | ✓ for $\rho\le0.3$ |
| Deficit measures (26), (28), $\bar v$ | SOC is linear within an interval, so the worst endpoint is the worst point; $\delta H=\eta v/\tau$ is valid since $v\le B$ | ✓ |
| **P1 needs no binaries** | Proof below, plus a numerical check | ✓ P1 is an **LP** |

**P1 is an LP.** Suppose a feasible point has $a=\min(c,d/\rho)>0$, with $\rho=\eta^c\eta^d$. Apply the map $c'=c-a$, $d'=d-\rho a$, $r'=r+(1-\rho)a$:
- It preserves $q$ and the SOC increment.
- It preserves $c'+r'=c+r-\rho a\le W$ and $d'+H\le P$.
- It lowers degradation by $\gamma\rho a>0$.

So when $\gamma>0$, no LP optimum has simultaneous charge and discharge. Numerically, $\max\min(c,d)=0$ across all 60 days × 4 values of $\rho$ × all relaxations.

---

## 3. Issues, ranked

### 3.1 Critical: the request $q_{it}$ is a strategic share bid, and the realization rule sets its cost

Allocation (12)–(13) rations *requests*, and a request can be raised up to the physical limit $W-c+P-H$ by requesting discharge. Its cost depends on what happens to unaccepted energy.

**R1 (proposal, wind curtailed first: $\widetilde d=\min\{d,x\}$).** Requested discharge is executed *before* the operator's own wind. In congestion, raising $d$ by $y$ has three effects:
- export rises by only $a_ty$, where $a_t=K^EQ_{-i,t}/Q_t^2<1$;
- the full $y$ of stored energy is used;
- $(1-a_t)y$ of free wind is curtailed instead.

Toy example (`examples.py`): two operators, $W=(10,10)$, $K^E=10$, and operator 1 requests $d=3$.
- Exports go from $(5,5)$ to $(5.652, 4.348)$; total export is unchanged.
- Curtailed wind rises from 10 to **13 MWh**.
- Operator 1 gains $0.652p-3\gamma-(\text{recharge value})$. At $p=100$ with recharge from wind that would otherwise be curtailed, that is $+\$35$: privately profitable and socially pure waste.

**R2 (reverse: unaccepted discharge cancelled first, $\widetilde d=[x-(W-r-c)]_+$).** While accepted export stays at or below the operator's own wind, requested discharge is never executed. It still enlarges the share, at no energy or degradation cost. In congested hours with positive prices, operators therefore inflate requests with discharge they never deliver. The request becomes a costless claim, bounded by physics and by the SOC guard, but otherwise the same as the strategic misreporting the proposal set aside.

**Consequences:**
- The proposal says strategic misreporting is avoided. It is not: it is present in P2 as legal request-sizing. That is fine, since it is exactly the externality being studied, but it must be said.
- The realization priority changes the P2 equilibrium qualitatively. Run R1 and R2 as **treatments**.
- Add a **capacity-share control**, as in Clean Start rule C: $\kappa_i=K^EN_i/\sum_jN_j$, with unused share redistributed. If $J^L\approx J^{SO}$ under shares but not under proportional rationing, the inefficiency is attributable to the allocation rule.
- Add a metric for **request inflation** and for **discharge into congestion**: executed discharge in hours with $Q_t>K^E$.

### 3.2 Critical: rejected wind is curtailed even when the battery has room

Under (16), $c$ is fixed before allocation, so rejected wind is always curtailed. A real co-located plant would store it; Clean Start's battery rule does exactly that ("store the surplus $(W-k)^+$").

In P2 this also distorts behaviour. Planned charging lowers $q$, which lowers the operator's share, so operators face an artificial trade-off between storing and holding their share. The planner never faces it. In the toy example, operator 2 has 5.65 MW of wind rejected while its battery sits idle.

**Fix:** add a post-allocation absorption step. If $\widetilde d_{it}=0$, rejected wind is charged up to $\min\{P_i-c_{it},\,(E_i-s_{it})/(\eta^c\Delta t)-c_{it}\}$ before any curtailment. Call the variants R1a and R2a. Absorption keeps $c\,d=0$ and only raises SOC, so the monotonicity in §3.6 still holds.

### 3.3 Major: benchmark mismatch for $J^D$; add P1($\mathcal S$)

Define $J^{SO}(\mathcal S)$: P1 with the floor $B_i$ removed for $i\in\mathcal S$, and both headroom constraints still enforced. Then:

$$
J^{D}-J^{SO}=\underbrace{\big[J^{SO}(\mathcal S)-J^{SO}\big]}_{\text{value of released reserve energy}}-\underbrace{\big[J^{SO}(\mathcal S)-J^{D}\big]}_{\text{coordination loss given }\mathcal S}.
$$

This turns the "$J^D>J^{SO}$ is not a contradiction" remark into a measured decomposition. The LP duals of $s_{i,t+1}\ge B_i$ in P1 also give the planner's hourly marginal value of reserve energy: a direct map of where violations could pay.

**Planner-level results** ($\rho=0.2$, 60 days, `p1_lp_stdout.txt`). These are P1($\mathcal S$) values, *not* P3 private gains. Decentralized gains can be larger or smaller.

| Quantity | Value |
|---|---|
| $J^{SO}$ | \$58,295/day |
| $J^{SO}(\mathcal I)-J^{SO}$ | **\$604/day mean (1.0 % of $J^{SO}$)**; median \$345; max \$7,193; positive on 40/60 days |
| Reserve deficit when relaxed | 88.7 MWh·h/day, summed over post-interval endpoints |
| Single-operator relaxation (op1–op5) | \$52, \$212, \$207, \$85, \$64 per day (\$7.4–11.5 per MW of $P$) |
| Sum of single vs. all relaxed | \$620 vs \$604, a planner-level analogue of $\Gamma\approx-\$15$/day (slight substitutes) |
| Concentration | 2025-04-07 (RT max \$1,541/MWh) gives 20 % of the total; corr(daily gain, daily max price) = 0.89 |

### 3.4 Major: the modeled violation reaches only a small part of the reserve's cost

| $\rho$ | Cost of the reserve, $J^{SO}(0)-J^{SO}(\rho)$ | Recovered by relaxing the energy floor | Share | AS payment at \$10/MW-h |
|---|---|---|---|---|
| 0.1 | \$1,763/day | \$317 | 18.0 % | \$1,821 |
| 0.2 | \$3,656/day | \$604 | 16.5 % | \$3,641 |
| 0.3 | \$5,708/day | \$887 | 15.5 % | \$5,462 |

About 83 % of the reserve's energy-market cost comes from **POI headroom** ($K^E=K-\sum H$) and **power headroom** ($d\le P-H$). The proposal keeps both enforced for violators. Isolating one violation is legitimate, but say plainly that:
- the measured $G_k$ is a lower bound on the total incentive to breach reserve obligations;
- "exporting into the withheld headroom" is a distinct, larger violation that could be studied next.

Separately, at \$10/MW-h the reserve payment almost exactly equals the energy-market cost of the commitment. This is a coincidence of the chosen price. Participation is exogenous, so report $p^{AS}$ sensitivity (0, 10, 30) for the private totals.

### 3.5 Major: what drives a violation, analytically and in the data

Take a compliant schedule sitting at its floor. Discharging $y$ more in hour $t$, then recharging the deficit from wind in hour $u$ before $T$, is profitable at the margin when

$$
p_t\,a_t-\gamma_i \;>\; \frac{a_u\,[p_u]_+}{\eta^c_i\eta^d_i},\qquad a_t=\begin{cases}1&\text{uncongested}\\ K^EQ_{-i,t}/Q_t^2&\text{congested}\end{cases}
$$

- This assumes R1 and no absorption.
- With absorption (§3.2), recharging from rejected wind in a congested $u$ costs nothing.
- Further limits: power headroom $P_i-H_i-d_{it}$, terminal reachability $L^0$, and the floor having to be the binding constraint.

This gives two mechanism classes to label in every violation interval:
- **(i) Intertemporal arbitrage:** sell in a high-price hour, recharge in a cheap or congested hour.
- **(ii) Share-grab:** extra discharge into a congested hour.

Mechanism (ii) pays privately but not socially. It is more effective when $a_t$ is large, that is, when the operator's own request is small relative to its rivals'.

At the planner level, extra discharge after relaxation occurs in 63 day-hours:
- mean RT price **\$88.8/MWh**, against \$25.3 over all hours;
- **0 %** of them POI-congested, against 53 % of all hours.

So the planner uses reserve energy only for mechanism (i). Whether decentralized violators also use mechanism (ii) is the main new question P3 can answer.

### 3.6 Moderate: the §7.1 feasibility machinery can be simplified, which makes best responses tractable

Under R1 and R2, with or without absorption, rationing only reduces executed discharge or adds charging. So, step by step in time, realized SOC is at least the SOC under full acceptance. Consequences:

- A request plan that meets the floor and the terminal target under full acceptance meets them under *any* rationing. The guard (22)–(23) is therefore equivalent to "plans must be feasible under full acceptance", plus **one rule for charging clipped at $E$**.
- Specify that clipped charging is curtailed, so the request $q$ is unchanged. Then each rival's request schedule is invariant to operator $i$'s deviation, $Q_{-i,t}$ is exogenous, and the best response is a single-agent problem.
- Accepted export $x_t=\min\{q_t,\,K^Eq_t/(q_t+Q_{-i,t})\}$ is concave in $q_t$. The only nonconvexities are $\widetilde d=\min\{d,x\}$ (R1) or $[x-(W-r-c)]_+$ (R2), and $p_t<0$ hours.
- Piecewise-linearize $x(q)$ per hour (SOS2) and use one binary per hour for the min/max. That is a small **MILP solved globally by HiGHS** (`scipy.optimize.milp`, already available). A spatial branch-and-bound MINLP (§12) is unnecessary. Report the grid error of the linearization.
- Keep $L^0$ only for causal policies (§13).

### 3.7 Moderate: equilibrium concept and selection

- Pure open-loop Nash equilibria in schedules may not exist or may not be unique, because R1 best responses are nonconvex. Report $\varepsilon(a)$. Start from at least three profiles: P1 solution, no battery, maximum request. Report every distinct equilibrium found, following the Clean Start convention.
- $G_k$ and $\Gamma_{kj}$ depend on which $a^L$ is used. Fix and record the selection rule.
- Run P3 for **every** $k$ (5 runs) and P4 for **every** pair (10 runs). It is cheap, and it is the only way to answer RQ3 about which operator characteristics drive violations: size, wind profile, and share $a_t$.
- This is perfect-foresight open-loop play. It is not comparable to the repository's hourly receding-horizon design-matrix numbers, so label it accordingly.

### 3.8 Minor: notation and consistency with `docs/model_formulation.md`

| Proposal | Clash | Suggested |
|---|---|---|
| $\gamma_i$ (degradation) | §7 uses $\gamma^{AS}$ for the reserve fraction and $c^{deg}_i$ for degradation | $c^{deg}_i$ |
| $\rho$ (reserve fraction, §14) | $\rho=\eta^c\eta^d$ in cycle removal (eq. 7) | $\gamma^{AS}$ |
| $\alpha_t$ (allocation ratio) | $\alpha$ = best-response damping (repo) and audit probability (Clean Start) | $\theta_t$ |
| $p_t$ | $\pi_t^{RT}$ in the repo | $\pi_t$ |
| $H_i$ | $h^{AS}_{it}$ in the repo | $h^{AS}_i$ |
| $b_{it}$ (DA position) vs $B_i$ | Near-collision | Drop $b_{it}$; it is provenance only |
| $N$ (operator count) vs $N_i$ (nameplate) | Same letter | $|\mathcal I|$ for the count |
| $s_{it}\ge B_i$ for $t=0..T$ | Repo uses post-interval $s_{t+1}\ge s^{req}$ | Equivalent because $s_0\ge B$; use post-interval |

Other corrections:
- "Electry" is a typo, presumably "Energy".
- §8.3 should state $E$ (not binding) and give the general formula $(p_t-\gamma)-p_u/(\eta^c\eta^d)$ per MWh delivered.
- The institutional claims (CAISO aggregate capability constraint; ERCOT NPRR1186 implementation date; RTC+B SOC treatment) were **not verified in this review**. Check them against primary documents before they appear in a report.

### 3.9 Reporting

- Gains are heavy-tailed: one day carries 20 % of the planner-level value. Report:
  - per-day distributions and medians;
  - paired day-bootstrap intervals (1,000 replicates, as in model_formulation §8.4);
  - results with and without 2025-04-07.
- Perfect foresight sees price spikes in advance. Label every P3/P4 gain as an **upper bound** until §13 is run.

---

## 4. Deltas for v1 (to apply before coding P2)

| # | Change |
|---|---|
| D1 | P1 is an LP; drop the binary. Add P1($\mathcal S$) and record the floor duals. |
| D2 | Realization treatments: R1a (wind curtailed first, with absorption) and R2a (discharge cancelled first, with absorption). Primary: R1a, for continuity with `realize.py`. |
| D3 | Absorption step for rejected wind (§3.2). |
| D4 | Strategy = request plan feasible under full acceptance; charging clipped at $E$ is curtailed; rivals' $q$ is invariant to deviations (§3.6). |
| D5 | Best response = per-hour piecewise-linear MILP (HiGHS). Report the linearization error and $\varepsilon$-Nash. |
| D6 | Controls: capacity-share allocation; non-binding POI ($K^E\ge\sum(W+P)$). |
| D7 | Metrics added: request inflation; discharge into congestion; mechanism label (arbitrage / share-grab) per violating interval; decomposition in §3.3. |
| D8 | P3 for all $k$, P4 for all pairs; $p^{AS}$ sensitivity; notation per §3.8. |

---

## 5. Experiment plan and acceptance tests

| Step | Content | Exact tests that must pass first |
|---|---|---|
| E0 ✓ | P1, P1($\mathcal S$) LP (this review) | Cycle-free; feasible for all days and $\rho$ |
| E1 | P2 under R1a, R2a, capacity shares | (a) With non-binding POI, $J^L=J^{SO}$ exactly, since operators are separable. (b) One-hour, two-operator closed form under R2, with the SOC guard slack and $x_i\le W_i$ at the solution: requests $q_i=W_i+P_i-H_i$, shares $\propto q_i$, no executed discharge. (c) Energy balance, $\sum x\le K^E$, realized SOC ≥ planned SOC. |
| E2 | P3 for every $k$ | (a) $G_k\ge0$. (b) With non-binding POI, $G_k$ equals operator $k$'s P1($\{k\}$) gain. (c) Reproduces §8.3 on a 2-hour instance. |
| E3 | P4 for every pair; $\Gamma_{kj}$ | Restricted $\varepsilon$-Nash verified; all starts reported |
| E4 | Drivers: features per violating interval ($p_t$, $a_t$, congestion, SOC, $W$, later minimum price, floor dual); mechanism labels; condition in §3.5 | Labels sum to the total deficit |
| E5 | Enforcement $\kappa^{res}\in\{0,25,100,400\}$ (model_formulation §7.4) → critical $\kappa^*$ with $G_k=0$ | $\kappa=0$ reproduces E2 |
| E6 | Information structures (§13) | Oracle reproduces E2 |

---

## 6. Recorded results (E0)

Command: `python3 unified/checks/p1_lp.py` (scipy 1.18.1, HiGHS). Full output: `unified/results/p1_lp_stdout.txt`.

Data: Clean Start loader; 60 complete days, 2025-03-01 to 2025-04-30, with 2025-03-09 excluded. $\sum N_i=261.586$ MW, $K=156.952$ MW, $\sum P_i=75.860$ MW.

| $\rho$ | $K^E$ (MW) | Hours with $\sum W>K^E$ | $J^{SO}$ (\$/day) | $J^{SO}(\mathcal I)-J^{SO}$ mean / median / max | Deficit when relaxed (MWh·h/day) |
|---|---|---|---|---|---|
| 0 | 156.95 | 712/1440 (49 %) | 61,951 | 0 | 0 |
| 0.1 | 149.37 | 737 | 60,188 | 317 / 173 / 4,238 | 45.0 |
| 0.2 | 141.78 | 768 (53 %) | 58,295 | 604 / 345 / 7,193 | 88.7 |
| 0.3 | 134.19 | 798 | 56,243 | 887 / 518 / 9,215 | 134.0 |

Interpretation limits:
- These are centralized, perfect-foresight values. They bound what coordinated use of reserve energy is worth.
- They are not decentralized violation gains, and they say nothing yet about P2–P4.
