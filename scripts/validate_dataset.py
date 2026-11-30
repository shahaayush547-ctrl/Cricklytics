import os
import sys
import pandas as pd
import numpy as np


def run_validation(data_dir: str = None) -> tuple[bool, list[str]]:
    if data_dir is None:
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        data_dir = os.path.join(base_dir, "data")

    results = []
    all_passed = True

    def record(name: str, passed: bool, detail: str) -> None:
        nonlocal all_passed
        if not passed:
            all_passed = False
        status = "PASS" if passed else "FAIL"
        results.append(f"[{status}] {name}: {detail}")

    # Load tables
    players = pd.read_csv(os.path.join(data_dir, "players.csv"))
    stats = pd.read_csv(os.path.join(data_dir, "player_format_stats.csv"))
    recent = pd.read_csv(os.path.join(data_dir, "recent_performances.csv"))
    fitness = pd.read_csv(os.path.join(data_dir, "player_fitness.csv"))
    conds = pd.read_csv(os.path.join(data_dir, "match_conditions.csv"))

    # 1. Row counts & Primary Keys
    record(
        "300 Unique Players",
        len(players) == 300 and players["player_id"].nunique() == 300 and players["player_name"].nunique() == 300,
        f"rows={len(players)}, unique_ids={players['player_id'].nunique()}, unique_names={players['player_name'].nunique()}"
    )

    expected_roles = {"Batter": 105, "Bowler": 105, "All-rounder": 75, "Wicketkeeper": 15}
    actual_roles = players["primary_role"].value_counts().to_dict()
    record(
        "Role Distribution",
        actual_roles == expected_roles,
        f"actual={actual_roles}"
    )

    dup_stats = stats.duplicated(subset=["player_id", "format"]).sum()
    record(
        "900 Player-Format Records (No Duplicate Composite PK)",
        len(stats) == 900 and dup_stats == 0 and set(stats["format"].unique()) == {"T20", "ODI", "Test"},
        f"rows={len(stats)}, duplicates={dup_stats}"
    )

    dup_recent = recent["match_id"].duplicated().sum()
    dup_recent_triple = recent.duplicated(subset=["player_id", "format", "match_number"]).sum()
    record(
        "4,500 Recent Performance Records (No Duplicate PK)",
        len(recent) == 4500 and dup_recent == 0 and dup_recent_triple == 0,
        f"rows={len(recent)}, unique_match_id={recent['match_id'].nunique()}, dup_triple={dup_recent_triple}"
    )

    record(
        "300 Fitness Records (No Duplicate PK)",
        len(fitness) == 300 and fitness["player_id"].nunique() == 300,
        f"rows={len(fitness)}, unique_ids={fitness['player_id'].nunique()}"
    )

    record(
        "24 Match Condition Scenarios (No Duplicate PK)",
        len(conds) == 24 and conds["match_id"].nunique() == 24,
        f"rows={len(conds)}, unique_ids={conds['match_id'].nunique()}"
    )

    # 2. Foreign Key Integrity
    valid_pids = set(players["player_id"])
    fk_stats = set(stats["player_id"]).issubset(valid_pids)
    fk_recent = set(recent["player_id"]).issubset(valid_pids)
    fk_fitness = set(fitness["player_id"]).issubset(valid_pids)
    record(
        "Foreign Key Integrity (player_id)",
        fk_stats and fk_recent and fk_fitness,
        f"stats_fk={fk_stats}, recent_fk={fk_recent}, fitness_fk={fk_fitness}"
    )

    # 3. Non-negative statistics check
    stat_num_cols = ["matches", "innings", "not_outs", "runs", "balls_faced", "fours", "sixes",
                     "batting_average", "batting_strike_rate", "highest_score", "bowling_innings",
                     "total_balls_bowled", "overs_bowled", "runs_conceded", "wickets"]
    neg_stats = (stats[stat_num_cols].fillna(0) < 0).sum().sum()
    rec_num_cols = ["batting_runs", "balls_faced", "wickets", "runs_conceded", "balls_bowled",
                    "catches", "stumpings", "match_performance_score"]
    neg_rec = (recent[rec_num_cols] < 0).sum().sum()
    fit_num_cols = ["stamina_score", "mobility_score", "workload_readiness", "recovery_score"]
    fit_bounds = ((fitness[fit_num_cols] < 0) | (fitness[fit_num_cols] > 100)).sum().sum()
    record(
        "No Negative Statistics & Fitness Bounds [0, 100]",
        neg_stats == 0 and neg_rec == 0 and fit_bounds == 0,
        f"neg_stats={neg_stats}, neg_recent={neg_rec}, out_of_bounds_fitness={fit_bounds}"
    )

    # 4. Batting Mathematical Consistency (0.01 tolerance accounts for half-to-even rounding ties at 2 decimal places)
    dismissals = stats["innings"] - stats["not_outs"]
    calc_bat_avg = stats["runs"] / dismissals
    calc_bat_sr = (stats["runs"] / stats["balls_faced"]) * 100
    bat_avg_ok = np.allclose(stats["batting_average"], calc_bat_avg, atol=0.01 + 1e-9)
    bat_sr_ok = np.allclose(stats["batting_strike_rate"], calc_bat_sr, atol=0.01 + 1e-9)
    boundary_ok = ((stats["fours"] * 4 + stats["sixes"] * 6) <= stats["runs"]).all()
    record(
        "Batting Calculations & Boundary Constraints",
        bool(bat_avg_ok and bat_sr_ok and boundary_ok and (dismissals > 0).all()),
        f"avg_match={bat_avg_ok}, sr_match={bat_sr_ok}, boundary_ok={boundary_ok}"
    )

    # 5. Bowling Mathematical Consistency & Overs Notation
    expected_overs = (stats["total_balls_bowled"] // 6) + (stats["total_balls_bowled"] % 6) / 10.0
    overs_ok = np.allclose(stats["overs_bowled"], expected_overs, atol=1e-5)

    bowled_mask = stats["total_balls_bowled"] > 0
    wkts_mask = stats["wickets"] > 0

    exact_overs = stats.loc[bowled_mask, "total_balls_bowled"] / 6.0
    calc_econ = stats.loc[bowled_mask, "runs_conceded"] / exact_overs
    econ_ok = np.allclose(stats.loc[bowled_mask, "economy_rate"], calc_econ, atol=0.01 + 1e-9)

    calc_b_avg = stats.loc[wkts_mask, "runs_conceded"] / stats.loc[wkts_mask, "wickets"]
    calc_b_sr = stats.loc[wkts_mask, "total_balls_bowled"] / stats.loc[wkts_mask, "wickets"]
    b_avg_ok = np.allclose(stats.loc[wkts_mask, "bowling_average"], calc_b_avg, atol=0.01 + 1e-9)
    b_sr_ok = np.allclose(stats.loc[wkts_mask, "bowling_strike_rate"], calc_b_sr, atol=0.01 + 1e-9)

    record(
        "Bowling Calculations & Cricket Overs Notation",
        bool(overs_ok and econ_ok and b_avg_ok and b_sr_ok),
        f"overs_notation={overs_ok}, econ_match={econ_ok}, bowl_avg_match={b_avg_ok}, bowl_sr_match={b_sr_ok}"
    )

    # 6. Independent Missing-Value Handling
    nan_econ_ok = stats.loc[~bowled_mask, "economy_rate"].isna().all() and stats.loc[bowled_mask, "economy_rate"].notna().all()
    nan_b_avg_ok = stats.loc[~wkts_mask, "bowling_average"].isna().all() and stats.loc[wkts_mask, "bowling_average"].notna().all()
    nan_b_sr_ok = stats.loc[~wkts_mask, "bowling_strike_rate"].isna().all() and stats.loc[wkts_mask, "bowling_strike_rate"].notna().all()
    record(
        "Independent Missing-Value (NaN) Handling",
        bool(nan_econ_ok and nan_b_avg_ok and nan_b_sr_ok),
        f"econ_nan_only_when_balls_0={nan_econ_ok}, b_avg_nan_only_when_wkts_0={nan_b_avg_ok}, b_sr_nan_only_when_wkts_0={nan_b_sr_ok}"
    )

    return all_passed, results


if __name__ == "__main__":
    passed, report_lines = run_validation()
    print("=" * 64)
    print("CRICKLYTICS DATASET VALIDATION REPORT")
    print("=" * 64)
    for line in report_lines:
        print(line)
    print("=" * 64)
    print(f"OVERALL RESULT: {'PASS' if passed else 'FAIL'}")
    print("=" * 64)
    sys.exit(0 if passed else 1)
