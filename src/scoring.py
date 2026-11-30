"""Transparent format-specific normalization and scoring for Cricklytics."""

from __future__ import annotations

from typing import Any
import numpy as np
import pandas as pd

RECENCY_WEIGHTS: dict[int, float] = {1: 0.10, 2: 0.15, 3: 0.20, 4: 0.25, 5: 0.30}


def min_max_norm(series: pd.Series, *, invert: bool = False) -> pd.Series:
    """Normalize numeric series to [0, 1]; NaNs become 0.0 safely."""
    numeric = pd.to_numeric(series, errors="coerce")
    valid = numeric.dropna()
    if valid.empty:
        return pd.Series(0.0, index=series.index, dtype=float)

    lo = float(valid.min())
    hi = float(valid.max())
    if np.isclose(hi, lo):
        norm = pd.Series(0.5, index=series.index, dtype=float)
    else:
        norm = (numeric - lo) / (hi - lo)

    if invert:
        norm = 1.0 - norm

    return norm.where(numeric.notna(), 0.0).clip(0.0, 1.0).astype(float)


def compute_recent_form(recent_df: pd.DataFrame, match_format: str) -> pd.DataFrame:
    """Compute weighted recent form score and recent match aggregates per player."""
    fmt_df = recent_df[recent_df["format"] == match_format].copy()
    if fmt_df.empty:
        return pd.DataFrame(
            columns=[
                "player_id",
                "recent_form_raw",
                "recent_runs",
                "recent_wickets",
                "recent_catches",
                "recent_stumpings",
            ]
        )

    fmt_df["recency_w"] = fmt_df["match_number"].map(RECENCY_WEIGHTS).fillna(0.20)
    fmt_df["weighted_perf"] = fmt_df["match_performance_score"] * fmt_df["recency_w"]

    grouped = fmt_df.groupby("player_id", as_index=False).agg(
        weighted_sum=("weighted_perf", "sum"),
        weight_total=("recency_w", "sum"),
        recent_runs=("batting_runs", "sum"),
        recent_wickets=("wickets", "sum"),
        recent_catches=("catches", "sum"),
        recent_stumpings=("stumpings", "sum"),
    )
    grouped["recent_form_raw"] = np.where(
        grouped["weight_total"] > 0,
        grouped["weighted_sum"] / grouped["weight_total"],
        0.0,
    )
    return grouped[
        [
            "player_id",
            "recent_form_raw",
            "recent_runs",
            "recent_wickets",
            "recent_catches",
            "recent_stumpings",
        ]
    ]


def evaluate_conditions_suitability(
    row: pd.Series, conditions: dict[str, Any]
) -> tuple[float, str]:
    """Compute transparent [0, 1] conditions suitability and human-readable reasons."""
    score = 0.50
    reasons: list[str] = []

    pitch_cond = str(conditions.get("pitch_condition", "Balanced pitch"))
    weather = str(conditions.get("expected_weather", "Clear & Sunny"))
    opponent = str(conditions.get("opponent_style", "Balanced"))

    role = str(row.get("primary_role", ""))
    ptype = str(row.get("player_type", ""))
    bstyle = str(row.get("bowling_style", "None"))

    # 1. Pitch condition alignment
    if pitch_cond == "Spin-friendly":
        if bstyle == "Spin" or "Spin" in ptype:
            score += 0.25
            reasons.append("Spin bowling suits spin-friendly pitch (+0.25)")
        elif role in ("Batter", "Wicketkeeper") and ptype in ("Anchor batter", "Middle-order batter"):
            score += 0.08
            reasons.append("Middle-order/anchor batting handles spin (+0.08)")
        elif bstyle == "Pace":
            score -= 0.08
            reasons.append("Pure pace less favored on spin pitch (-0.08)")
    elif pitch_cond == "Seam-friendly":
        if bstyle == "Pace" or ptype in ("Pace bowler", "Swing bowler"):
            score += 0.25
            reasons.append("Pace/swing bowling suits seam-friendly pitch (+0.25)")
        elif bstyle == "Medium pace":
            score += 0.16
            reasons.append("Medium pace gains seam movement (+0.16)")
        elif bstyle == "Spin":
            score -= 0.08
            reasons.append("Spin less favored on green/seam pitch (-0.08)")
    elif pitch_cond == "Flat batting pitch":
        if role in ("Batter", "Wicketkeeper") or ptype in ("Batting all-rounder", "Aggressive opener", "Finisher"):
            score += 0.20
            reasons.append("Attacking/batting profile thrives on flat pitch (+0.20)")
        elif role == "Bowler":
            score -= 0.05
            reasons.append("Flat deck challenges pure bowlers (-0.05)")
    elif pitch_cond == "Slow pitch":
        if bstyle in ("Spin", "Medium pace"):
            score += 0.18
            reasons.append("Spin/medium-pace cutters suit slow surface (+0.18)")
        elif ptype in ("Anchor batter", "Defensive all-rounder"):
            score += 0.10
            reasons.append("Controlled batting suits slow surface (+0.10)")
    else:  # Balanced pitch
        if role == "All-rounder":
            score += 0.12
            reasons.append("All-round versatility suits balanced pitch (+0.12)")
        else:
            score += 0.06
            reasons.append("Balanced surface neutral-positive (+0.06)")

    # 2. Weather alignment
    if weather == "Overcast & Humid":
        if bstyle == "Pace" or ptype == "Swing bowler":
            score += 0.12
            reasons.append("Overcast humidity aids swing/seam (+0.12)")
        elif bstyle == "Medium pace":
            score += 0.07
            reasons.append("Overcast conditions aid medium pace (+0.07)")
    elif weather == "Dew Expected (Evening)":
        if ptype in ("Finisher", "Aggressive opener") or role == "Batter":
            score += 0.08
            reasons.append("Dew favors chasing/strokeplay (+0.08)")
        elif bstyle == "Spin":
            score -= 0.06
            reasons.append("Evening dew can hinder spin grip (-0.06)")
    elif weather in ("Hot & Dry", "Clear & Sunny") and bstyle == "Spin":
        score += 0.06
        reasons.append("Dry conditions aid turn (+0.06)")
    elif weather == "Cool & Breezy" and bstyle in ("Pace", "Medium pace"):
        score += 0.06
        reasons.append("Breezy conditions aid seamers (+0.06)")

    # 3. Opponent style alignment
    if opponent == "Spin-heavy" and ptype in ("Anchor batter", "Middle-order batter", "Spin bowler"):
        score += 0.07
        reasons.append("Profile counters spin-heavy opponent (+0.07)")
    elif opponent == "Pace-heavy" and ptype in ("Aggressive opener", "Pace bowler", "Swing bowler"):
        score += 0.07
        reasons.append("Profile matches pace-heavy opponent (+0.07)")
    elif opponent == "Batting-heavy" and role in ("Bowler", "All-rounder"):
        score += 0.07
        reasons.append("Bowling depth helps contain batting-heavy side (+0.07)")
    elif opponent == "Balanced" and role == "All-rounder":
        score += 0.05
        reasons.append("Multi-skill balance vs balanced opponent (+0.05)")

    clipped = float(np.clip(score, 0.0, 1.0))
    reason_text = "; ".join(reasons) if reasons else "Standard baseline suitability (0.50)"
    return clipped, reason_text


def score_players(
    players_df: pd.DataFrame,
    format_stats_df: pd.DataFrame,
    recent_df: pd.DataFrame,
    fitness_df: pd.DataFrame,
    match_format: str,
    conditions: dict[str, Any],
) -> pd.DataFrame:
    """Compute format-specific normalized component scores and final composite score."""
    fmt_stats = format_stats_df[format_stats_df["format"] == match_format].copy()
    recent_agg = compute_recent_form(recent_df, match_format)

    df = (
        players_df.merge(fmt_stats, on="player_id", how="inner")
        .merge(recent_agg, on="player_id", how="left")
        .merge(fitness_df, on="player_id", how="inner")
    )

    for col in ("recent_form_raw", "recent_runs", "recent_wickets", "recent_catches", "recent_stumpings"):
        if col in df.columns:
            df[col] = df[col].fillna(0.0)
        else:
            df[col] = 0.0

    # Normalized components (0-1)
    df["recent_form_norm"] = min_max_norm(df["recent_form_raw"])
    df["bat_avg_norm"] = min_max_norm(df["batting_average"])
    df["bat_sr_norm"] = min_max_norm(df["batting_strike_rate"])
    df["runs_norm"] = min_max_norm(df["runs"])

    df["wickets_norm"] = min_max_norm(df["wickets"])
    df["economy_inv_norm"] = min_max_norm(df["economy_rate"], invert=True)
    df["bowl_avg_inv_norm"] = min_max_norm(df["bowling_average"], invert=True)

    # Batting = 0.35 recent form + 0.25 average + 0.25 strike rate + 0.15 runs
    df["batting_score"] = (
        0.35 * df["recent_form_norm"]
        + 0.25 * df["bat_avg_norm"]
        + 0.25 * df["bat_sr_norm"]
        + 0.15 * df["runs_norm"]
    ).clip(0.0, 1.0)

    # Bowling = 0.35 recent form + 0.25 wickets + 0.20 economy (lower better) + 0.20 bowling avg (lower better)
    raw_bowling = (
        0.35 * df["recent_form_norm"]
        + 0.25 * df["wickets_norm"]
        + 0.20 * df["economy_inv_norm"]
        + 0.20 * df["bowl_avg_inv_norm"]
    ).clip(0.0, 1.0)

    has_bowled = (df["total_balls_bowled"].fillna(0) > 0) & (df["bowling_innings"].fillna(0) > 0)
    df["bowling_score"] = np.where(has_bowled, raw_bowling, 0.0)

    # All-rounder = 0.5 batting + 0.5 bowling
    df["allrounder_score"] = (0.50 * df["batting_score"] + 0.50 * df["bowling_score"]).clip(0.0, 1.0)

    # Role performance mapping
    df["role_performance"] = np.select(
        [
            df["primary_role"].isin(["Batter", "Wicketkeeper"]),
            df["primary_role"] == "Bowler",
            df["primary_role"] == "All-rounder",
        ],
        [
            df["batting_score"],
            df["bowling_score"],
            df["allrounder_score"],
        ],
        default=df["batting_score"],
    )

    # Fitness score (0-100 -> 0-1)
    df["fitness_score"] = (
        0.25 * df["stamina_score"].fillna(0.0)
        + 0.25 * df["mobility_score"].fillna(0.0)
        + 0.30 * df["workload_readiness"].fillna(0.0)
        + 0.20 * df["recovery_score"].fillna(0.0)
    ).clip(0.0, 100.0) / 100.0

    # Conditions suitability (0-1) + explanation
    cond_results = df.apply(lambda r: evaluate_conditions_suitability(r, conditions), axis=1)
    df["conditions_suitability"] = [res[0] for res in cond_results]
    df["conditions_reason"] = [res[1] for res in cond_results]

    # Final score = 0.70 role performance + 0.20 fitness + 0.10 conditions suitability
    df["final_score"] = (
        0.70 * df["role_performance"]
        + 0.20 * df["fitness_score"]
        + 0.10 * df["conditions_suitability"]
    ).clip(0.0, 1.0)

    # Transparent contribution breakdown
    df["contrib_role"] = 0.70 * df["role_performance"]
    df["contrib_fitness"] = 0.20 * df["fitness_score"]
    df["contrib_conditions"] = 0.10 * df["conditions_suitability"]

    df = df.sort_values(
        by=["final_score", "role_performance", "fitness_score"],
        ascending=[False, False, False],
    ).reset_index(drop=True)
    df["format_rank"] = np.arange(1, len(df) + 1)
    return df
