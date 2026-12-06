# Compliance follow-up experiments

Start with [REPORT.md](REPORT.md). This independent extension uses the existing `violation_drivers` directory and its archived source inputs. No existing formulation is replaced. `evidence.csv` distinguishes observed deficiency, admitted breach and allegations. `summary.json` and `figures/` are generated from full results, not manually entered.

## Reproduction

From this directory, Python 3 with numpy, pandas, scipy and matplotlib. Set `RESEARCH_INPUT` only if the sibling `../violation_drivers` directory is elsewhere. Verify `source_blobs.txt` against the source snapshot using `git hash-object <file>`.

```sh
export OPENBLAS_NUM_THREADS=1
python solar_inputs.py
for start in 0 10 20 30 40 50; do python count_windows.py "$start" "$((start+10))"; done
python joint_windows.py
for start in 0 15 30 45; do python participation.py "$start" "$((start+15))"; done
python architectures.py
python detector.py
python case_priority.py
python summarize_followup.py
```

The LP/MILP sweeps take time; batches may be parallelized independently. `architectures.py --recourse-only` runs corrected recovery and thermal scenarios without repeating architecture optimizations. Generated CSVs go into this directory; `summarize_followup.py` reads them preferentially or uses archived ZIPs. To reproduce only aggregation and plots: `python summarize_followup.py`. To screen an independently normalized external file: `python detector.py /path/to/normalized.csv`; required fields and assumptions in the script. Never use the demo labels as actual misconduct labels.

| Archive | Content |
|---|---|
| count_window.zip | 1,860 subset equilibrium rows, 10,800 unilateral window comparisons, 1,488 joint cases |
| enforcement.zip | 960 endogenous penalty equilibria, 600 dual checks, run logs |
| architecture.zip | 8,064 paired comparisons and log |
| recovery.zip | 52,164 corrected recovery LP scenarios |
| detection_cases.zip | 10,080 modeled detector checks, 5,376 McCoy-dimension conditional priority cases, 672 thermal analogues, log |

The reported checks are numerical, within the stated strategy sets and assumptions; no unique or unrestricted Nash equilibrium claim. Source hashes pin the original solver/data. National solar inputs were retrieved from the pinned third-party ENTSO-E-derived file and rounded; `solar_inputs.py` reconstructs the exact transferred series. Full outputs use unrounded solver values. Note small floating-point tolerances. No raw actual resource SOC/award telemetry was available in this runtime; no historical misconduct attribution or market-wide violation probability is claimed.
