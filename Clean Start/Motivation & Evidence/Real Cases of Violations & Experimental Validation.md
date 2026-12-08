
---

# <u>Case 1:</u> NextEra solar+battery, violated safe battery bound

**Source:** https://www.ferc.gov/all-civil-penalty-actions-2024

- **TLDR:** NextEra's <u>solar-plus-battery</u> facilities prioritized selling solar electricity over following the battery operating instructions of the electricity grid operator, even when the batteries had commitments to provide grid reliability services
	- They blamed the software: "outdated operational software", so FERC did not establish intentional fraud or market manipulation.
### 1. **Who was involved in the process?** ("players")

| Entity                                             | Role                                                                                                                     |
| -------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------ |
| **NextEra**                                        | **(Generators)** Owns and operates generation + battery storage facilities (through subsidiaries).                       |
| **CAISO** (California Independent System Operator) | **(Market)** Operates the electricity grid and wholesale electricity markets.                                            |
| **DMM** (Department of Market Monitoring)          | **(Monitor)** CAISO's market watchdog - responsible for identifying suspicious market activity and potential violations. |
| **FERC** (Federal Energy Regulatory Commission)    | **(Penalty enforcer (?))** Federal regulator with the legal authority to investigate and penalize violations.            |
- **Note:** we are more or less combining DMM + FERC into 1 single concept of monitor.

### **2. What were they selling? They sell 2 thing apparently**

<u>2 markets:</u> the energy one and the "emergency cases" market:
1. **Energy:** Actual electricity delivered to the grid (MWh).
2. **Ancillary services (AS):** The ability to rapidly adjust electricity production or consumption to maintain grid stability and reliability. 

The battery op. can participate in both markets, but it ==must respect its commitments to the grid operator==.
### **3. What exactly did they do?**

The solar farm and battery are separate market resources but share a single connection to the electricity grid (Point of Interconnection, or POI).
- Example: the McCoy facility had these capacities:

![[Pasted image 20261205120433.png |500]]

- Example:

![[Pasted image 20261205120935.png | 500]]

- <u>Total electricity delivered is identical</u>. But in the second scenario, the battery fails to follow CAISO's instructions (dispatch deviation).

**The benefits:** A lot of money in less than 3 days of violation

| Violated 5-min intervals         | Additional solar <u>revenue</u> |
| -------------------------------- | ------------------------------- |
| 3,835 (==63 hours, 55 minutes==) | ==$381,724==                    |

### **4. Why is it illegal?**

1. ==Violation of CAISO Tariff== (Section 34.13.3.)
	- The rule prohibits a co-located battery (Non-Generator Resource) from using the section's dispatch-deviation exception while providing ancillary services during the same dispatch interval. (basically, what they did is forbidden)
	- CAISO's tariff is a federally approved, legally binding market rulebook, not a voluntary guideline. 
	- FERC has civil enforcement authority under Section 316A of the Federal Power Act (16 U.S.C. § 825o-1).

The reasons:
- **Grid reliability:** ==CAISO must be able to depend on resources that have committed to supporting the grid==.
- **Operational control:** Private companies cannot independently substitute their own operating preferences for binding grid instructions.
- **Market fairness:** Companies should not earn additional revenue by disregarding obligations that other participants must respect.

### **5. Who detected it, and how?**

- CAISO's **Department of Market Monitoring ==(DMM)** referred the matter to FERC== in April 2023, triggering a federal investigation.
- CAISO has access to ==operational and commercial information== that allows this type of violation to be identified.

**The monitoring**: CAISO receives <u>electronic measurements</u> of resource performance (telemetry) and monitors compliance with operating requirements.

**What is not publicly disclosed:** The exact detection algorithm, initial alert, evidence collection process and particular ancillary service products involved in this case. The diagram illustrates how such behavior can be detected rather than claiming to reproduce the actual investigation.

![[Pasted image 20261205192946.png |500]]

# 6. Who can penalize and how exactly?

**In this case:** extra revenue return to CAISO + fine to the US Treasury. 

![[Pasted image 20261205193306.png |500]]

### Details and search of Case 1

|                     |                                      |
| ------------------- | ------------------------------------ |
| Indexer of the case | ![[Pasted image 20261205114515.png]] |
| Violation report    | ![[Pasted image 20261205114425.png]] |

---

# <u>Case 2:</u> Wind–battery facilities avoiding ancillary-service obligations

**Context:** On April 7, 2026, FERC approved a settlement with Terra-Gen involving the Mojave 89 and Mojave 90 wind–storage resources. 

The operator sometimes: ==disconnected resources from automatic generation control== or ==declared unjustified outages==. Avoiding the obligation to purchase electricity for charging during expensive periods was an economic motivation identified in reporting on the settlement.
- **Note:** The ability to buy more electricity in for charging and maintain cap(?) 
- Avoiding costly-charging obligations can generate an incentive for noncompliance.

| Civil fine | Disgorgement, before interest |
| ---------- | ----------------------------- |
| $4.95M     | $681,007                      |


![[Pasted image 20261205193724.png]]

# <u>Case 3:</u> Wind–battery facilities avoiding ancillary-service obligations

**Context:** In August 2024, FERC approved a settlement with Vista Energy Storage concerning battery bids submitted on 33 days in summer 2022, when ==the battery was not reasonably expected to deliver the offered performance==.


----
