# Five wind farms on one grid connection

Five price-taking wind farms with batteries share a 156.95 MW export limit. The simulations use hourly ERCOT wind and West Hub prices from March and April 2025.

| Question | Result |
|---|---|
| Does centralized dispatch pay? | A fleet planner earned $593 more per day in operating margin than five fully informed owners facing an equal-share congestion fee. |
| How much rival information matters? | Knowing total rival requests increased fleet margin by $1,343/day over assuming zero rival exports. Individual plans added no value once the total was known. |
| Can one owner learn from its settlements? | Updating beliefs about two rival strategies changed WIND2's dispatch in 15 of 480 hours. Its net earnings changed by −$2.85/day; the paired 95% interval spans zero. |
| Who gains from a violation, and what can a monitor see? | Relaxing WIND2's reserve floor earned it $90/day and cost its peers $133/day on average. SOC telemetry revealed the shortfalls. In a matched shutdown, a physical wind fault and a strategic outage could produce the same earnings. |

[Model, parameters and results](docs/study_results.md) · [Input data](data/processed/README.md) · [Historical experiments](archive/README.md)

## Reproduce

From the repository root with Python 3.13:

```sh
python3.13 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
export PYTHONPATH=code
python code/scripts/coordination_information.py
python code/scripts/opponent_learning.py
python code/scripts/strategic_violations.py
python code/scripts/violation_summary.py
python code/scripts/monitor_records.py
python -m pytest -q
```
