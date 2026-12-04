# Unified optimization formulation — v0 (as proposed)

**Record status.** This is the proposal as submitted on 2026-12-04, recorded so that later versions can be compared against it.
- Every equation, number, definition and stated assumption is kept. Explanatory prose is condensed from §6 on.
- Chat-interface leftovers were removed: favicons, an interactive widget, and figure placeholders.
- Math delimiters were converted to `$…$`.
- One typo is marked `[sic]`.

Equation numbers are the original ones. The assessment, corrections and numerical checks are in [`REVIEW_v0.md`](REVIEW_v0.md). **Do not implement from this file without applying the review's deltas (§4 of the review).**

---

We propose a single model of independently owned wind–storage systems that share a constrained point of interconnection (POI). The physical system, prices, battery dynamics and allocation mechanism are the same in every problem. The problems differ only in **who makes the decisions and which agents are allowed to violate a specific contractual obligation.**

The first violation is an **ancillary-service energy-reserve obligation**. A battery is paid to keep a specified reserve capability, but its operator may have an economic incentive to sell the committed energy as ordinary electricity instead. We chose it because it adds a concrete, measurable compliance constraint. It needs no artificial minimum-generation obligation and allows no physically impossible actions.

Strategic misreporting remains an alternative. It needs more assumptions: what is reported, how the report affects allocation, and what shows that a report was deliberately false.

The formulation combines the existing centralized optimization, the newer realized-revenue decentralized model, and the reserve-compliance extension in `docs/model_formulation.md`. Unlike the existing reserve extension, it keeps multiple interacting operators and a binding shared connection.

## 1. Economic and institutional setting

There are $N\ge2$ independent wind–storage operators $i\in\mathcal I$, operating over $T$ periods. Initial assumptions:

- Operators are price takers.
- Each operator controls its own wind curtailment and battery operation.
- Batteries charge only from their own wind.
- Electry [sic] and reserve commitments are set outside the operating game.
- Reserve commitments are fixed within each experiment.
- All operators initially have perfect foresight.
- Reserves are not activated during the horizon. We study only the obligation to stay ready.
- There is no learning, strategic price bidding, collusion or inspection yet.

**Real-world motivation.**
- *Shared interconnection capacity:* CAISO has introduced aggregate capability constraints for co-located resources and supports their participation in ancillary services.
- *Battery reserve obligations:* ERCOT's NPRR1186, implemented in June 2024, addressed SOC accounting and the energy needed to support ancillary-service responsibilities. RTC+B goes further and builds SOC into energy and ancillary-service feasibility.

The model is inspired by these arrangements but does not reconstruct either market's dispatch. In particular, local operators keep control of storage dispatch, and the reserve-energy requirement is an enforceable obligation rather than a physical dispatch limit imposed automatically.

## 2. Common notation

**Exogenous parameters**

| Symbol | Definition | Units |
|---|---|---|
| $W_{it}$ | Available wind generation | MW |
| $p_t$ | Real-time electricity price | \$/MWh |
| $p_t^{AS}$ | Reserve capacity payment | \$/MW-h |
| $P_i$ | Battery power capacity | MW |
| $E_i$ | Battery energy capacity | MWh |
| $\eta_i^c,\eta_i^d$ | Charging, discharging efficiencies | — |
| $\gamma_i$ | Battery degradation cost | \$/MWh |
| $K$ | Shared connection capacity | MW |
| $s_{i0}$ | Initial stored energy | MWh |
| $H_i$ | Committed upward reserve capacity | MW |
| $\tau^{AS}$ | Required reserve delivery duration | h |
| $\Delta t$ | Time-step duration | h |

$H_i$ is constant within each operating day.

**Decision and outcome variables:** $c_{it}$ requested charging; $d_{it}$ requested discharge; $r_{it}$ voluntary curtailment; $q_{it}$ requested net export; $x_{it}$ actual net export; $\widetilde d_{it}$ executed discharge; $\widetilde r_{it}$ total realized curtailment; $s_{it}$ stored energy at the start of $t$; $v_{it}$ reserve-energy deficit.

## 3. Common physical model

### 3.1 Wind and storage decisions

$$q_{it}=W_{it}-r_{it}-c_{it}+d_{it} \tag{1}$$
$$c_{it}\ge0,\quad r_{it}\ge0,\quad c_{it}+r_{it}\le W_{it} \tag{2}$$
$$0\le c_{it}\le P_i,\qquad 0\le d_{it}\le P_i \tag{3}$$
$$c_{it}d_{it}=0 \tag{4}$$

Exact MILP form: $y_{it}\in\{0,1\}$, $c_{it}\le P_iy_{it}$, $d_{it}\le P_i(1-y_{it})$.

### 3.2 Battery feasibility

$$\eta_i^cc_{it}\Delta t\le E_i-s_{it} \tag{5}$$
$$d_{it}\Delta t/\eta_i^d\le s_{it} \tag{6}$$
$$s_{i,t+1}=s_{it}+\eta_i^cc_{it}\Delta t-\widetilde d_{it}\Delta t/\eta_i^d \tag{7}$$
$$0\le s_{it}\le E_i \tag{8}$$
$$s_{i0}=0.5E_i,\qquad s_{iT}\ge s_{i0} \tag{9}$$

### 3.3 Shared connection and reserve headroom

$$K^E=K-\textstyle\sum_iH_i,\qquad \sum_iH_i\le K \tag{10}$$
$$d_{it}+H_i\le P_i \tag{11}$$

Both (10) and (11) stay enforced when the reserve-energy obligation may be violated.

### 3.4 Allocation of the shared connection

$$Q_t=\textstyle\sum_jq_{jt},\qquad \alpha_t=\begin{cases}1,&Q_t\le K^E\\ K^E/Q_t,&Q_t>K^E\end{cases} \tag{12}$$
$$x_{it}=\alpha_tq_{it} \tag{13}$$
$$\textstyle\sum_ix_{it}\le K^E\le K \tag{14}$$

Example: with $K^E=100$, requests of 60 and 80 MW are accepted as 42.86 and 57.14 MW.

### 3.5 Realization of requested dispatch (wind curtailed first)

$$\widetilde d_{it}=\min\{d_{it},x_{it}\} \tag{15}$$
$$\widetilde r_{it}=W_{it}-c_{it}-(x_{it}-\widetilde d_{it}) \tag{16}$$
$$x_{it}=W_{it}-\widetilde r_{it}-c_{it}+\widetilde d_{it} \tag{17}$$

Charging is unchanged, wind export is curtailed first, and unaccepted discharge stays in storage. The opposite priority should be tested as a sensitivity.

## 4. The regulatory or contractual constraint

$$B_i=H_i\tau^{AS}/\eta_i^d \tag{18}$$
$$s_{it}\ge B_i\qquad\forall t=0,\dots,T \tag{19}$$

$s\ge0$ is physical; $s\ge B_i$ is a compliance constraint that can be violated without violating the physical one. **(19) is the only constraint relaxed in the first violation experiments.**

## 5. Economic objective

$R_{it}^E=p_t^{DA}b_{it}+p_t(x_{it}-b_{it})$. With the day-ahead positions fixed, the dispatch-dependent part is $p_tx_{it}$. Reserve payment: $R_i^{AS}=\sum_tp_t^{AS}H_i\Delta t$. Degradation: $C_i^{deg}=\sum_t\gamma_i\widetilde d_{it}\Delta t$.

$$U_i=\sum_t\left(p_tx_{it}+p_t^{AS}H_i-\gamma_i\widetilde d_{it}\right)\Delta t \tag{20}$$
$$J=\sum_{i,t}\left(p_tx_{it}-\gamma_i\widetilde d_{it}\right)\Delta t \tag{21}$$

There is no overflow charge. Reserve deficits are measured separately, and payments and fines are transfers.

## 6. P1 — Centralized social optimum

The planner sets $q=x$, $d=\widetilde d$ and $r=\widetilde r$:

$$J^{SO}=\max_{c,d,r,s}\sum_{i,t}(p_tq_{it}-\gamma_id_{it})\Delta t \tag{P1}$$

subject to (1), the SOC recursion with $d$, the binary $c/d$ exclusion, $c+r\le W$, $r\ge0$, $d+H\le P$, $\sum_iq_{it}\le K^E$, $B_i\le s_{it}\le E_i$, $s_{i0}=0.5E_i$ and $s_{iT}\ge s_{i0}$. MILP; LP without the binary.

## 7. P2 — Individualistic, compliant operators

$a_i=(c_i,d_i,r_i)$. Each operator maximizes:

$$\max_{a_i}U_i(a_i,a_{-i}) \tag{P2}$$

subject to (1)–(19), with $x_{it}=q_{it}\min\{1,K^E/(q_{it}+\sum_{j\ne i}q_{jt})\}$ and $s_{it}\ge B_i$.

In congestion, $\partial x_{it}/\partial q_{it}=K^EQ_{-i,t}/(q_{it}+Q_{-i,t})^2>0$ and $\partial x_{jt}/\partial q_{it}=-K^Eq_{jt}/Q_t^2\le0$.

**7.1 Dynamically feasible strategies.**

$$L_{it}^0=\max\Big\{0,\ s_{i0}-\eta_i^c\Delta t\sum_{k=t}^{T-1}\min(P_i,W_{ik})\Big\} \tag{22}$$
$$L_{it}^L=\max\{L_{it}^0,B_i\} \tag{23}$$

Requests are restricted to $c_{it}\ge[L_{i,t+1}^L-s_{it}]_+/(\eta_i^c\Delta t)$ and $d_{it}\le\eta_i^d[s_{it}-L^L_{i,t+1}]_+/\Delta t$, using actual SOC. A strategy is a full-horizon schedule adjusted by these rules.

**7.2 Legal equilibrium.** A profile $a^L$ with $U_i(a_i^L,a_{-i}^L)\ge U_i(a_i,a_{-i}^L)$ for all $a_i\in\mathcal A_i^L$ and all $i$ (24). $J^L=J(a^L)$.

**7.3 Legal inefficiency.** $\Delta J^L=J^{SO}-J^L$ (25), and $\mathcal L^L=(J^{SO}-J^L)/J^{SO}$.

## 8. P3 — One agent may violate

Operator $k$ drops $s_{kt}\ge B_k$ and keeps $0\le s_{kt}\le E_k$. Its deficit is $v_{kt}=[B_k-s_{kt}]_+$ (26), and its guard is $L^E_{kt}=L^0_{kt}$.

$$a_k^D\in\arg\max_{a_k\in\mathcal A_k^E}U_k(a_k,a_{-k}^L) \tag{P3}$$
$$G_k=U_k(a_k^D,a_{-k}^L)-U_k(a^L)\ \ (\ge0) \tag{27}$$

*Illustration (§8.3):* $P=5$ MW, $s_0=4$ MWh, $H=2$ MW, $\tau=1$ h, $\eta=1$, prices \$100 now and \$20 later, $\gamma=\$10$. Compliant discharge is 2 MWh; with violation, 3 MWh. $G_k=100-10-20=\$70$.

*Measurement (§8.4):* the available reserve is $H^{avail}_{kt}=\min\{H_k,\eta^d_ks_{kt}/\tau^{AS}\}$ and the shortfall is $\delta H_{kt}=\eta_k^dv_{kt}/\tau^{AS}$ (28). The interval deficit is $\bar v_{kt}=\max\{v_{kt},v_{k,t+1}\}$, with $D_k=\sum_t\bar v_{kt}\Delta t$ and $F_k=\sum_t\mathbf 1\{\bar v_{kt}>0\}$. *Widget example:* a 2 MW, 1 h commitment at $\eta^d=0.922$ requires 2.17 MWh.

## 9. P4 — Two agents may violate

$\mathcal S=\{k,j\}$. Restricted Nash equilibrium between $k$ and $j$, with the others fixed at $a^L_{-\mathcal S}$ (P4). Interaction:

$$\Gamma_{kj}=G_k^{(2)}+G_j^{(2)}-G_k^{(1)}-G_j^{(1)} \tag{29}$$

Possible effects are competition and strategic reinforcement. Joint maximization (collusion) is deferred.

## 10. General formulation

$$\underline s_i(\mathcal S)=\begin{cases}B_i,&i\notin\mathcal S\\0,&i\in\mathcal S\end{cases} \tag{30}$$

$L_{it}(\mathcal S)=\max\{L^0_{it},\underline s_i(\mathcal S)\}$.

| Problem | Decision-making | $\mathcal S$ |
|---|---|---|
| P1 | Centralized planner | $\varnothing$ |
| P2 | Decentralized Nash | $\varnothing$ |
| P3 | One unilateral best response | $\{k\}$ |
| P4 | Two interacting best responses | $\{k,j\}$ |
| Future | All re-optimize | any $\mathcal S$ |

## 11. Comparisons

Metrics: $J$, $U_i$, $J^{SO}-J^L$, $G_i$, $v_{it}$, $\delta H_{it}$, $F_i$, curtailment $\sum\widetilde r\Delta t$, rival profit change $\Delta U_j$, and $\Gamma_{kj}$. Both $J^D>J^L$ and $J^D>J^{SO}$ are possible, because the violators use energy the compliant planner must keep. Energy value and reserve shortfall are reported separately. $J^{system}=J-C^{reliability}$ is deferred until the reliability cost can be calibrated.

## 12. Solution methods

| Problem | Class | Method |
|---|---|---|
| P1 | MILP | Global MILP |
| P2 | Nonlinear game | Global best responses + equilibrium verification |
| P3 | Piecewise nonlinear | Global optimization |
| P4 | Nonlinear game | Iterated global best responses + verification |

Proportional allocation is written as the bilinear $Q_tx_{it}=K^Eq_{it}$, with regimes and binaries. Local NLP solutions are not to be called global. Equilibrium check: $\varepsilon(a)=\max_i[\max_{a_i'}U_i(a_i',a_{-i})-U_i(a)]$.

## 13. Information structures

| Information | Oracle | Full current | Aggregate | Private |
|---|---|---|---|---|
| Own SOC, own wind, own forecast | ✓ | ✓ | ✓ | ✓ |
| Future realized prices / wind | ✓ | — | — | — |
| Rivals' current states | ✓ | ✓ | — | — |
| Aggregate congestion info | ✓ | ✓ | ✓ | Limited |

Under uncertainty, each operator chooses a causal policy $\mu_i$ that maximizes $\mathbb E[\sum_t(p_tx_{it}+p^{AS}_tH_i-\gamma_i\widetilde d_{it})\Delta t\mid\mathcal F_{i0}]$. A causal feasibility rule then replaces the perfect-foresight guard.

## 14. Initial numerical setup

5 Anchor Wind units; 24 h; ERCOT Mar–Apr 2025; wind = SCED HSL; price = HB_WEST RT. $P_i=0.29N_i$, $E_i=1.5P_i$, $\eta=0.922$, $K=0.6\sum N_i$, $\gamma=\$10$/MWh, $s_0=0.5E$, terminal $\ge s_0$, no overflow charge. Reserve $H_i=\rho P_i$ with $\rho\in\{0,0.1,0.2,0.3\}$ and $\tau^{AS}=1$ h. These are proposed settings, not calibrated awards.

## 15. Research questions

1. Coordination: does $J^L=J^{SO}$?
2. Violation incentive: how large is $G_k$?
3. Violation policy: under which prices, congestion, wind and SOC do violations occur?
4. Interaction: how do the incentives change with two potential violators?
5. Information: how robust are these conclusions to imperfect forecasts?

## Stated limitations

| Decision | Status |
|---|---|
| Proportional allocation | Proposed local mechanism, not verified ERCOT practice |
| Reserve-energy obligation | Institutionally motivated simplification |
| Constant reserve awards | Tractability |
| Full simultaneous reserve headroom | Conservative |
| Wind-first curtailment | Kept from the repository |
| Reserve payment retained after violation | Unenforced counterfactual (gross incentive) |
| Independent ownership | Hypothetical |
| Hidden violations | Not modeled; SOC deficits may be observable |
| Exact equilibrium computation | Not yet implemented |
