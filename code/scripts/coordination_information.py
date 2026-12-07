"""Compare coordination and rival information on complete operating days."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd
from wargame.experiments.io import assess_complete_days, load_config
from wargame.experiments.metrics import episode_metrics
from wargame.model.env import build_episode
from wargame.solvers.design_matrix import solve_cell


def operating_day(day):
    cfg = load_config(Path("config/base.yaml"))
    episode = build_episode(day, cfg["data"]["primary_agents"], cfg)
    rows = []
    for cell in ("C_P", "D_P_EQ_NONE", "D_P_EQ_PRICE", "D_P_EQ_FULL"):
        result = solve_cell(episode, cell, cfg)
        metrics = episode_metrics(episode, result, cell)
        if (cell.startswith("D_") and not result.converged
                or metrics["realized_overflow_mwh"] > 1e-6
                or metrics["simultaneous_charge_discharge_hours"]):
            raise RuntimeError(f"Dispatch failed for {day} in {cell}")
        rows.append(dict(day=str(day)[:10], cell=cell,
                         energy_margin=metrics["system_profit_realized"],
                         attempted_overflow=metrics["attempted_overflow_mwh"]))
    return rows


if __name__ == "__main__":
    cfg = load_config(Path("config/base.yaml"))
    dates, _ = assess_complete_days(cfg, cfg["data"]["primary_agents"])
    with ProcessPoolExecutor(max_workers=4) as pool:
        daily = pd.DataFrame(row for batch in pool.map(operating_day, dates) for row in batch)
    out = Path("results/coordination_information")
    out.mkdir(parents=True, exist_ok=True)
    daily.to_csv(out/"daily.csv", index=False)
    daily.groupby("cell").agg(days=("day","size"), energy_margin=("energy_margin","mean"),
                              attempted_overflow=("attempted_overflow","mean")).to_csv(out/"summary.csv")
