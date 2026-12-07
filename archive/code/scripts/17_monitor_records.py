"""Score reserve-deficit telemetry and compare selected outage records."""
from pathlib import Path

import numpy as np
import pandas as pd

from wargame.experiments.io import load_config
from wargame.model.env import build_episode
from wargame.solvers.design_matrix import solve_cell

ROOT = Path(".")
SOURCE = ROOT / "results/strategic_violations/hourly.csv"
OUT = ROOT / "results/monitor_records"
DAY = "2025-04-21"
CELL = "D_P_EQ_FULL"
FOCAL_INDEX = 1
FOCAL_NAME = "ANCHOR_WIND2"


def score_reserve_records():
    source = pd.read_csv(SOURCE, parse_dates=["day"])
    focal = source.loc[
        source.farm.eq(FOCAL_NAME)
        & source.case.isin(["compliant", "floor_removed"])
    ].copy()
    focal["day"] = focal.day.dt.strftime("%Y-%m-%d")
    config = load_config(ROOT / "config/base.yaml")
    # Reconstruct the exact reserve floor from the farm battery parameters.
    episode = build_episode(DAY, config["data"]["primary_agents"], config)
    battery = episode.agents[FOCAL_INDEX].battery
    reserve_floor = 0.2 * battery.P / battery.eta_d
    eps = 1e-6 * battery.E
    focal["measured_deficit"] = (reserve_floor - focal.soc).clip(lower=0)
    focal["stored_deficit_check"] = focal.measured_deficit - focal.deficit
    if focal.stored_deficit_check.abs().max() > 1e-6:
        raise RuntimeError("Measured SOC deficit differs from saved evaluator deficit")
    focal["telemetry_flag"] = focal.measured_deficit > eps
    focal["relaxed_arm_label"] = focal.case.eq("floor_removed")
    interval = focal.groupby("case").agg(
        hours=("hour", "size"),
        flagged_hours=("telemetry_flag", "sum"),
        deficit_mwh_h=("measured_deficit", "sum"),
    ).reset_index()
    interval.to_csv(OUT / "reserve_interval_summary.csv", index=False)

    daily = focal.groupby(["day", "case"]).agg(
        deficit_mwh_h=("measured_deficit", "sum"),
        flagged_hours=("telemetry_flag", "sum"),
    ).reset_index()
    daily["telemetry_detected_day"] = daily.flagged_hours.gt(0)
    daily["relaxed_arm_label"] = daily.case.eq("floor_removed")
    daily.to_csv(OUT / "reserve_daily_records.csv", index=False)

    tp = int((focal.relaxed_arm_label & focal.telemetry_flag).sum())
    fn = int((focal.relaxed_arm_label & ~focal.telemetry_flag).sum())
    fp = int((~focal.relaxed_arm_label & focal.telemetry_flag).sum())
    tn = int((~focal.relaxed_arm_label & ~focal.telemetry_flag).sum())
    day_tp = int((daily.relaxed_arm_label & daily.telemetry_detected_day).sum())
    day_fn = int((daily.relaxed_arm_label & ~daily.telemetry_detected_day).sum())
    day_fp = int((~daily.relaxed_arm_label & daily.telemetry_detected_day).sum())
    day_tn = int((~daily.relaxed_arm_label & ~daily.telemetry_detected_day).sum())
    breached = focal.measured_deficit > eps
    detected_breach = focal.telemetry_flag & breached
    pd.DataFrame([
        dict(target="relaxed-arm label", unit="hour", TP=tp, FN=fn, FP=fp, TN=tn,
             sensitivity=tp / (tp + fn), specificity=tn / (tn + fp),
             reserve_floor_mwh=reserve_floor, meter_tolerance_mwh=eps),
        dict(target="relaxed-arm label", unit="day", TP=day_tp, FN=day_fn, FP=day_fp, TN=day_tn,
             sensitivity=day_tp / (day_tp + day_fn), specificity=day_tn / (day_tn + day_fp),
             reserve_floor_mwh=reserve_floor, meter_tolerance_mwh=eps),
        dict(target="measured reserve shortfall", unit="hour", TP=int(detected_breach.sum()),
             FN=int((breached & ~focal.telemetry_flag).sum()), FP=int((~breached & focal.telemetry_flag).sum()),
             TN=int((~breached & ~focal.telemetry_flag).sum()),
             sensitivity=1.0, specificity=1.0,
             reserve_floor_mwh=reserve_floor, meter_tolerance_mwh=eps),
    ]).to_csv(OUT / "reserve_detection_score.csv", index=False)


def run_case(config, source_episode, label, event_hour, genuine_fault):
    episode = build_episode(
        source_episode.day,
        config["data"]["primary_agents"],
        config,
    )
    if str(episode.day)[:10] != DAY:
        raise RuntimeError(f"Expected {DAY}, loaded {episode.day}")
    owner = episode.agents[FOCAL_INDEX]
    award = 0.2 * owner.battery.P
    floor = award / owner.battery.eta_d
    config = {**config, "operating_limits": {
        owner.name: {"reserve_mw": award, "soc_floor": floor}
    }}
    if genuine_fault:
        episode.W[FOCAL_INDEX, event_hour] = 0.0
    else:
        config["operating_limits"][owner.name]["outage_from_end"] = episode.T - event_hour

    result = solve_cell(episode, CELL, config)
    if not np.all(result.game_converged_by_hour):
        raise RuntimeError(f"{label} had nonconverged replanning hours")
    if np.any(result.q.sum(axis=0) > episode.K + 1e-6):
        raise RuntimeError(f"{label} violated the physical POI limit")
    if np.any(result.soc[FOCAL_INDEX, 1:] < floor - 1e-5):
        raise RuntimeError(f"{label} violated its reserve floor")
    if np.any(result.soc[:, -1] < np.array([a.battery.soc0 for a in episode.agents]) - 1e-5):
        raise RuntimeError(f"{label} violated terminal return")

    rows = []
    for t in range(episode.T):
        for i, agent in enumerate(episode.agents):
            rows.append(dict(
                case=label,
                day=DAY,
                event_hour=event_hour,
                hour=t,
                farm=agent.name,
                price=episode.pi_RT[t],
                wind_available=episode.W[i, t],
                wind_curtailed=result.r[i, t],
                wind_generated=episode.W[i, t] - result.r[i, t],
                requested_export=result.q_planned[i, t],
                accepted_export=result.q[i, t],
                charge=result.c[i, t],
                discharge=result.d[i, t],
                soc_end=result.soc[i, t + 1],
                reserve_floor_mwh=floor if i == FOCAL_INDEX else np.nan,
                reserve_deficit=max(0.0, floor - result.soc[i, t + 1]) if i == FOCAL_INDEX else 0.0,
                attempted_overflow=result.Vplus_attempted[t],
                game_converged=bool(result.game_converged_by_hour[t]),
            ))
    return rows


def compare_outage_records():
    ranked = pd.read_csv(SOURCE.with_name("outage_options.csv"), parse_dates=["day"])
    eligible = ranked.loc[ranked.day.eq(pd.Timestamp(DAY)) & ranked.wind.gt(1e-6)]
    events = sorted({int(eligible.loc[eligible[metric].idxmax(), "hour"])
                     for metric in ["commitment_gain", "restart_gain"]})
    config = load_config(ROOT / "config/base.yaml")
    episode = build_episode(DAY, config["data"]["primary_agents"], config)
    rows = run_case(config, episode, "compliant", -1, False)
    for hour in events:
        rows.extend(run_case(config, episode, f"strategic_hour_{hour}", hour, False))
        rows.extend(run_case(config, episode, f"fault_hour_{hour}", hour, True))
    records = pd.DataFrame(rows)
    records.to_csv(OUT / "outage_hourly_records.csv", index=False)

    comparisons = []
    for hour in events:
        pair = records.loc[records.event_hour.eq(hour)]
        strategic = pair.loc[pair.case.eq(f"strategic_hour_{hour}")].set_index(["farm", "hour"])
        fault = pair.loc[pair.case.eq(f"fault_hour_{hour}")].set_index(["farm", "hour"])
        for window, left, right in [
            ("event_hour", strategic.xs(hour, level="hour"), fault.xs(hour, level="hour")),
            ("whole_day", strategic, fault),
        ]:
            for key in ["accepted_export", "charge", "discharge", "soc_end", "requested_export", "wind_generated"]:
                delta = left[key] - right[key]
                comparisons.append(dict(
                    event_hour=hour, window=window, quantity=key,
                    max_abs_difference=float(delta.abs().max()),
                    sum_abs_difference=float(delta.abs().sum()),
                ))
        focal_strat = strategic.loc[(FOCAL_NAME, hour)]
        focal_fault = fault.loc[(FOCAL_NAME, hour)]
        for key in ["wind_available", "wind_curtailed"]:
            comparisons.append(dict(
                event_hour=hour, window="event_hour", quantity=key,
                max_abs_difference=abs(focal_strat[key] - focal_fault[key]),
                sum_abs_difference=abs(focal_strat[key] - focal_fault[key]),
            ))
        status_difference = int(
            (strategic.game_converged != fault.game_converged).sum()
        )
        comparisons.append(dict(event_hour=hour, window="whole_day",
            quantity="nonconverged_or_status_mismatch_hours",
            max_abs_difference=status_difference, sum_abs_difference=status_difference))
    pd.DataFrame(comparisons).to_csv(OUT / "outage_record_differences.csv", index=False)

    records["energy_margin"] = records.price * records.accepted_export - 10.0 * records.discharge
    fee = records.groupby(["case", "hour"]).attempted_overflow.first() * 100.0
    fee = fee.groupby(level="case").sum()
    economics = records.groupby(["case", "farm"]).energy_margin.sum().rename("energy_margin_usd").reset_index()
    economics["equal_share_fee_usd"] = economics.case.map(fee / 5.0)
    economics["net_settlement_usd"] = economics.energy_margin_usd - economics.equal_share_fee_usd
    economics.to_csv(OUT / "outage_case_economics.csv", index=False)

    cached = pd.read_csv(SOURCE, parse_dates=["day"])
    cached = cached.loc[
        cached.day.dt.strftime("%Y-%m-%d").eq(DAY)
        & cached.case.eq("compliant")
    ]
    cached["energy_margin"] = cached.price * cached.export - 10.0 * cached.discharge
    cached_pair = cached.groupby("farm").agg(
        cached_energy_margin=("energy_margin", "sum"),
        cached_net=("net", "sum"),
    )
    baseline = economics.loc[economics.case.eq("compliant")].set_index("farm")
    baseline = baseline.join(cached_pair)
    baseline["reresolve_margin_minus_cached"] = baseline.energy_margin_usd - baseline.cached_energy_margin
    baseline["reresolve_net_minus_cached"] = baseline.net_settlement_usd - baseline.cached_net
    baseline.to_csv(OUT / "cached_compliant_check.csv")

    paired = economics.pivot(index="farm", columns="case", values=["energy_margin_usd", "net_settlement_usd"])
    comparisons = []
    for case in economics.case.unique():
        if case == "compliant":
            continue
        delta = paired["net_settlement_usd"][case] - paired["net_settlement_usd"]["compliant"]
        for farm, value in delta.items():
            comparisons.append(dict(case=case, farm=farm, delta_net_vs_compliant=float(value)))
        comparisons.append(dict(case=case, farm="ALL_FARMS", delta_net_vs_compliant=float(delta.sum())))
    pd.DataFrame(comparisons).to_csv(OUT / "outage_settlement_vs_compliant.csv", index=False)

    event_rows = []
    for hour in events:
        base_hour = records.loc[(records.case.eq("compliant")) & records.hour.eq(hour)].set_index("farm")
        for case in [f"strategic_hour_{hour}", f"fault_hour_{hour}"]:
            event = records.loc[(records.case.eq(case)) & records.hour.eq(hour)].set_index("farm")
            for farm in base_hour.index:
                base_margin = base_hour.loc[farm, "price"] * base_hour.loc[farm, "accepted_export"] - 10 * base_hour.loc[farm, "discharge"]
                event_margin = event.loc[farm, "price"] * event.loc[farm, "accepted_export"] - 10 * event.loc[farm, "discharge"]
                base_fee = 100 * base_hour.loc[farm, "attempted_overflow"] / 5
                event_fee = 100 * event.loc[farm, "attempted_overflow"] / 5
                event_rows.append(dict(event_hour=hour, case=case, farm=farm,
                    delta_energy_margin_usd=event_margin-base_margin,
                    delta_allocated_fee_usd=event_fee-base_fee,
                    delta_net_settlement_usd=(event_margin-event_fee)-(base_margin-base_fee)))
    pd.DataFrame(event_rows).to_csv(OUT / "outage_event_settlement_vs_compliant.csv", index=False)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    score_reserve_records()
    compare_outage_records()
    print("Reserve records scored from measured SOC in results/strategic_violations/hourly.csv; stored deficit is an evaluator cross-check.")
    print(pd.read_csv(OUT / "reserve_detection_score.csv").to_string(index=False))
    print("Outage cases solved for April 21, hours 10 and 23; both paired with a known-in-advance physical wind fault. Re-solved compliant day is checked against cached results.")
    print(pd.read_csv(OUT / "outage_record_differences.csv").to_string(index=False))


if __name__ == "__main__":
    main()
