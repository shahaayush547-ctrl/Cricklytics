"""Altair visualizations for the Cricklytics Streamlit dashboard."""

from __future__ import annotations

import altair as alt
import pandas as pd


def role_availability_chart(df: pd.DataFrame) -> alt.Chart:
    """Stacked bar chart of player counts by primary_role and availability_status."""
    counts = (
        df.groupby(["primary_role", "availability_status"], as_index=False)
        .size()
        .rename(columns={"size": "players"})
    )
    return (
        alt.Chart(counts)
        .mark_bar(cornerRadiusTopLeft=3, cornerRadiusTopRight=3)
        .encode(
            x=alt.X("primary_role:N", title="Primary Role", sort=["Batter", "Bowler", "All-rounder", "Wicketkeeper"]),
            y=alt.Y("players:Q", title="Players"),
            color=alt.Color(
                "availability_status:N",
                title="Availability",
                scale=alt.Scale(
                    domain=["Available", "Doubtful", "Unavailable"],
                    range=["#16a34a", "#f59e0b", "#dc2626"],
                ),
            ),
            tooltip=["primary_role", "availability_status", "players"],
        )
        .properties(height=280)
    )


def score_contribution_chart(df: pd.DataFrame, title: str = "Score Contributions") -> alt.Chart:
    """Stacked horizontal bar chart of weighted score contributions."""
    melted = df[
        ["player_name", "primary_role", "contrib_role", "contrib_fitness", "contrib_conditions", "final_score"]
    ].melt(
        id_vars=["player_name", "primary_role", "final_score"],
        value_vars=["contrib_role", "contrib_fitness", "contrib_conditions"],
        var_name="component",
        value_name="contribution",
    )
    label_map = {
        "contrib_role": "Role Performance (0.70)",
        "contrib_fitness": "Fitness (0.20)",
        "contrib_conditions": "Conditions (0.10)",
    }
    melted["component_label"] = melted["component"].map(label_map)

    return (
        alt.Chart(melted)
        .mark_bar()
        .encode(
            y=alt.Y("player_name:N", sort="-x", title=None),
            x=alt.X("contribution:Q", title="Weighted Score Contribution", scale=alt.Scale(domain=[0, 1])),
            color=alt.Color(
                "component_label:N",
                title="Component",
                scale=alt.Scale(
                    domain=[
                        "Role Performance (0.70)",
                        "Fitness (0.20)",
                        "Conditions (0.10)",
                    ],
                    range=["#2563eb", "#10b981", "#f59e0b"],
                ),
            ),
            tooltip=[
                alt.Tooltip("player_name:N", title="Player"),
                alt.Tooltip("primary_role:N", title="Role"),
                alt.Tooltip("component_label:N", title="Component"),
                alt.Tooltip("contribution:Q", title="Contribution", format=".3f"),
                alt.Tooltip("final_score:Q", title="Final Score", format=".3f"),
            ],
        )
        .properties(title=title, height=max(260, 24 * len(df)))
    )


def recent_form_trend_chart(
    recent_df: pd.DataFrame,
    player_ids: list[str],
    name_map: dict[str, str],
    match_format: str,
) -> alt.Chart:
    """Line chart of match_performance_score across recent matches 1..5."""
    sub = recent_df[
        (recent_df["format"] == match_format) & (recent_df["player_id"].isin(player_ids))
    ].copy()
    sub["player_name"] = sub["player_id"].map(name_map)

    return (
        alt.Chart(sub)
        .mark_line(point=True, strokeWidth=2.5)
        .encode(
            x=alt.X("match_number:O", title="Recent Match (1 = Oldest, 5 = Latest)"),
            y=alt.Y("match_performance_score:Q", title="Match Performance Score", scale=alt.Scale(domain=[0, 100])),
            color=alt.Color("player_name:N", title="Player"),
            tooltip=[
                alt.Tooltip("player_name:N", title="Player"),
                alt.Tooltip("match_number:O", title="Match #"),
                alt.Tooltip("match_performance_score:Q", title="Perf Score", format=".2f"),
                alt.Tooltip("batting_runs:Q", title="Runs"),
                alt.Tooltip("wickets:Q", title="Wickets"),
            ],
        )
        .properties(height=280)
    )


def comparison_metrics_chart(compare_df: pd.DataFrame) -> alt.Chart:
    """Grouped bar chart comparing normalized component scores across players."""
    metrics = [
        "batting_score",
        "bowling_score",
        "allrounder_score",
        "fitness_score",
        "conditions_suitability",
        "final_score",
    ]
    labels = {
        "batting_score": "Batting",
        "bowling_score": "Bowling",
        "allrounder_score": "All-rounder",
        "fitness_score": "Fitness",
        "conditions_suitability": "Conditions",
        "final_score": "Final Score",
    }
    melted = compare_df[["player_name"] + metrics].melt(
        id_vars=["player_name"], value_vars=metrics, var_name="metric", value_name="score"
    )
    melted["metric_label"] = melted["metric"].map(labels)

    return (
        alt.Chart(melted)
        .mark_bar(cornerRadiusTopLeft=3, cornerRadiusTopRight=3)
        .encode(
            x=alt.X(
                "metric_label:N",
                title="Metric",
                sort=["Batting", "Bowling", "All-rounder", "Fitness", "Conditions", "Final Score"],
            ),
            y=alt.Y("score:Q", title="Normalized Score (0-1)", scale=alt.Scale(domain=[0, 1])),
            xOffset="player_name:N",
            color=alt.Color("player_name:N", title="Player"),
            tooltip=[
                alt.Tooltip("player_name:N", title="Player"),
                alt.Tooltip("metric_label:N", title="Metric"),
                alt.Tooltip("score:Q", title="Score", format=".3f"),
            ],
        )
        .properties(height=320)
    )


def bowling_mix_chart(squad_df: pd.DataFrame) -> alt.Chart:
    """Bar chart of bowling styles within the selected squad."""
    counts = (
        squad_df.groupby("bowling_style", as_index=False)
        .size()
        .rename(columns={"size": "players"})
    )
    return (
        alt.Chart(counts)
        .mark_bar(cornerRadiusTopLeft=3, cornerRadiusTopRight=3)
        .encode(
            x=alt.X("bowling_style:N", title="Bowling Style"),
            y=alt.Y("players:Q", title="Players"),
            color=alt.Color("bowling_style:N", legend=None),
            tooltip=["bowling_style", "players"],
        )
        .properties(title="Squad Bowling Variety", height=240)
    )
