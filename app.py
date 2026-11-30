"""Cricklytics — Streamlit Cricket Analytics & Squad Selection App."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from src.charts import (
    bowling_mix_chart,
    comparison_metrics_chart,
    recent_form_trend_chart,
    role_availability_chart,
    score_contribution_chart,
)
from src.data_loader import CricklyticsData, load_dataset
from src.optimizer import DEFAULT_ROLE_LIMITS, ROLES, optimize_squad
from src.scoring import score_players

st.set_page_config(
    page_title="Cricklytics — Cricket Analytics & Squad Selection",
    page_icon="🏏",
    layout="wide",
    initial_sidebar_state="expanded",
)


@st.cache_data(show_spinner=False)
def get_dataset() -> CricklyticsData:
    """Load and cache the read-only synthetic CSV dataset."""
    return load_dataset()


def _auto_fill_balanced_shortlist(scored_df: pd.DataFrame, target: int = 25) -> list[str]:
    """Select top available players ensuring balanced role coverage for 15-player optimization."""
    avail = scored_df[scored_df["availability_status"] == "Available"].copy()
    chosen: list[str] = []

    # First reserve minimum required per role + buffer
    role_targets = {"Batter": 7, "Bowler": 7, "All-rounder": 5, "Wicketkeeper": 2}
    for role, count in role_targets.items():
        picks = avail[avail["primary_role"] == role].head(count)["player_id"].tolist()
        chosen.extend(picks)

    remaining_needed = max(0, target - len(chosen))
    if remaining_needed > 0:
        rest = avail[~avail["player_id"].isin(chosen)].head(remaining_needed)["player_id"].tolist()
        chosen.extend(rest)

    return chosen[:target]


def _render_sidebar(data: CricklyticsData) -> tuple[str, dict[str, str]]:
    """Render sidebar controls for match format and conditions setup."""
    st.sidebar.title("🏏 Cricklytics")
    st.sidebar.caption(
        "Prototype heuristic analytics using synthetic data — not validated predictions."
    )
    st.sidebar.divider()

    st.sidebar.subheader("Match-Format & Conditions")
    match_format = st.sidebar.selectbox("Match Format", options=["T20", "ODI", "Test"], index=0)

    cond_df = data.match_conditions[data.match_conditions["format"] == match_format].copy()
    mode = st.sidebar.radio("Conditions Source", ["Preset Scenario", "Custom Conditions"], horizontal=True)

    if mode == "Preset Scenario" and not cond_df.empty:
        scenario_labels = {
            row["match_id"]: (
                f"{row['match_id']} | {row['pitch_condition']} | {row['venue_type']} ({row['match_importance']})"
            )
            for _, row in cond_df.iterrows()
        }
        selected_id = st.sidebar.selectbox(
            "Select Match Scenario",
            options=list(scenario_labels.keys()),
            format_func=lambda mid: scenario_labels[mid],
        )
        row = cond_df[cond_df["match_id"] == selected_id].iloc[0]
        conditions = {
            "match_id": str(row["match_id"]),
            "venue_type": str(row["venue_type"]),
            "pitch_type": str(row["pitch_type"]),
            "pitch_condition": str(row["pitch_condition"]),
            "expected_weather": str(row["expected_weather"]),
            "opponent_style": str(row["opponent_style"]),
            "match_importance": str(row["match_importance"]),
        }
    else:
        conditions = {
            "match_id": "CUSTOM",
            "venue_type": st.sidebar.selectbox(
                "Venue Type", sorted(data.match_conditions["venue_type"].unique().tolist())
            ),
            "pitch_type": st.sidebar.selectbox(
                "Pitch Type", sorted(data.match_conditions["pitch_type"].unique().tolist())
            ),
            "pitch_condition": st.sidebar.selectbox(
                "Pitch Condition", sorted(data.match_conditions["pitch_condition"].unique().tolist())
            ),
            "expected_weather": st.sidebar.selectbox(
                "Expected Weather", sorted(data.match_conditions["expected_weather"].unique().tolist())
            ),
            "opponent_style": st.sidebar.selectbox(
                "Opponent Style", sorted(data.match_conditions["opponent_style"].unique().tolist())
            ),
            "match_importance": st.sidebar.selectbox(
                "Match Importance", sorted(data.match_conditions["match_importance"].unique().tolist())
            ),
        }

    with st.sidebar.expander("Active Conditions Summary", expanded=True):
        st.markdown(
            f"- **Format:** `{match_format}`\n"
            f"- **Venue:** {conditions['venue_type']}\n"
            f"- **Pitch:** {conditions['pitch_condition']} ({conditions['pitch_type']})\n"
            f"- **Weather:** {conditions['expected_weather']}\n"
            f"- **Opponent:** {conditions['opponent_style']}\n"
            f"- **Stakes:** {conditions['match_importance']}"
        )

    st.sidebar.divider()
    shortlist_ids: list[str] = st.session_state.get("shortlist_ids", [])
    st.sidebar.metric("Coach Shortlist", f"{len(shortlist_ids)} / 25")

    return match_format, conditions


def _render_dashboard(scored_df: pd.DataFrame, match_format: str, conditions: dict[str, str]) -> None:
    """Render overview KPIs, top-ranked leaderboard, and transparent formulas."""
    st.subheader(f"Analytics Dashboard — {match_format} ({conditions['pitch_condition']})")

    avail_counts = scored_df["availability_status"].value_counts().to_dict()
    top_player = scored_df.iloc[0]

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Player Pool", len(scored_df))
    c2.metric("Available", avail_counts.get("Available", 0))
    c3.metric("Doubtful (Flagged)", avail_counts.get("Doubtful", 0))
    c4.metric("Unavailable", avail_counts.get("Unavailable", 0))
    c5.metric("Top Ranked", top_player["player_name"], f"{top_player['final_score']:.3f}")

    left, right = st.columns([3, 2])
    with left:
        st.altair_chart(
            score_contribution_chart(scored_df.head(15), title=f"Top 15 Players — {match_format} Score Breakdown"),
            use_container_width=True,
        )
    with right:
        st.markdown("#### Pool Role & Availability")
        st.altair_chart(role_availability_chart(scored_df), use_container_width=True)

    st.markdown("#### Top 20 Leaderboard")
    cols = [
        "format_rank",
        "player_id",
        "player_name",
        "primary_role",
        "player_type",
        "bowling_style",
        "availability_status",
        "batting_score",
        "bowling_score",
        "role_performance",
        "fitness_score",
        "conditions_suitability",
        "final_score",
    ]
    st.dataframe(
        scored_df[cols].head(20).style.format(
            {
                "batting_score": "{:.3f}",
                "bowling_score": "{:.3f}",
                "role_performance": "{:.3f}",
                "fitness_score": "{:.3f}",
                "conditions_suitability": "{:.3f}",
                "final_score": "{:.3f}",
            }
        ),
        use_container_width=True,
        hide_index=True,
    )

    with st.expander("Transparent Scoring Formulas & Prototype Disclaimer"):
        st.markdown(
            """
All component metrics are min-max normalized to `[0, 1]` within the selected format (`T20`, `ODI`, or `Test`). Missing bowling metrics (`NaN` for non-bowlers or zero wickets/balls) are safely assigned `0.0`.

- **Recent Form (`recent_form_norm`)**: Weighted mean of `match_performance_score` over the last 5 matches (`[0.10, 0.15, 0.20, 0.25, 0.30]`), normalized to `[0, 1]`.
- **Batting Score** = `0.35 * recent_form + 0.25 * batting_average + 0.25 * batting_strike_rate + 0.15 * runs`
- **Bowling Score** = `0.35 * recent_form + 0.25 * wickets + 0.20 * (1 - economy_rate) + 0.20 * (1 - bowling_average)` *(0.0 if non-bowler)*
- **All-rounder Score** = `0.50 * Batting + 0.50 * Bowling`
- **Role Performance** = Batting (Batters & Wicketkeepers), Bowling (Bowlers), All-rounder Score (All-rounders)
- **Fitness Score** = `(0.25 * stamina + 0.25 * mobility + 0.30 * workload_readiness + 0.20 * recovery) / 100`
- **Final Score** = `0.70 * role_performance + 0.20 * fitness + 0.10 * conditions_suitability`

*Note: Scores are prototype heuristics computed on synthetic data, not validated real-world predictions.*
            """
        )


def _render_explorer(
    scored_df: pd.DataFrame, recent_df: pd.DataFrame, match_format: str
) -> None:
    """Render filterable player explorer and detailed individual player profile."""
    st.subheader("Player Explorer & Profile")

    f1, f2, f3, f4 = st.columns(4)
    search_text = f1.text_input("Search Name or ID", placeholder="e.g. Aiden or PLR_0001")
    roles_sel = f2.multiselect("Primary Role", options=list(ROLES), default=list(ROLES))
    avail_sel = f3.multiselect(
        "Availability",
        options=["Available", "Doubtful", "Unavailable"],
        default=["Available", "Doubtful", "Unavailable"],
    )
    bstyle_opts = sorted(scored_df["bowling_style"].unique().tolist())
    bstyle_sel = f4.multiselect("Bowling Style", options=bstyle_opts, default=bstyle_opts)

    filtered = scored_df[
        scored_df["primary_role"].isin(roles_sel)
        & scored_df["availability_status"].isin(avail_sel)
        & scored_df["bowling_style"].isin(bstyle_sel)
    ].copy()

    if search_text.strip():
        q = search_text.strip().lower()
        filtered = filtered[
            filtered["player_name"].str.lower().str.contains(q)
            | filtered["player_id"].str.lower().str.contains(q)
        ]

    st.caption(f"Showing {len(filtered)} of {len(scored_df)} players")

    display_cols = [
        "format_rank",
        "player_id",
        "player_name",
        "primary_role",
        "player_type",
        "bowling_style",
        "availability_status",
        "matches",
        "runs",
        "batting_average",
        "batting_strike_rate",
        "wickets",
        "economy_rate",
        "bowling_average",
        "final_score",
    ]
    st.dataframe(
        filtered[display_cols].style.format(
            {
                "batting_average": "{:.2f}",
                "batting_strike_rate": "{:.2f}",
                "economy_rate": lambda v: "N/A" if pd.isna(v) else f"{v:.2f}",
                "bowling_average": lambda v: "N/A" if pd.isna(v) else f"{v:.2f}",
                "final_score": "{:.3f}",
            }
        ),
        use_container_width=True,
        hide_index=True,
        height=300,
    )

    st.divider()
    st.markdown("### Player Profile Inspector")
    if filtered.empty:
        st.info("No players match the current filters.")
        return

    player_options = filtered["player_id"].tolist()
    name_lookup = dict(zip(scored_df["player_id"], scored_df["player_name"]))
    selected_pid = st.selectbox(
        "Select Player to Inspect",
        options=player_options,
        format_func=lambda pid: f"{name_lookup[pid]} ({pid})",
    )
    p = scored_df[scored_df["player_id"] == selected_pid].iloc[0]

    shortlist_ids: list[str] = st.session_state.get("shortlist_ids", [])
    in_shortlist = selected_pid in shortlist_ids

    hdr_l, hdr_r = st.columns([4, 1])
    with hdr_l:
        badge = "✅ Available" if p["availability_status"] == "Available" else (
            "⚠️ Doubtful" if p["availability_status"] == "Doubtful" else "⛔ Unavailable"
        )
        st.markdown(
            f"**{p['player_name']}** (`{p['player_id']}`) · {p['primary_role']} · "
            f"{p['player_type']} · {badge}"
        )
        st.caption(
            f"Age: {p['age']} | Experience: {p['experience_years']} yrs | "
            f"Batting: {p['batting_style']} (Pos #{p['batting_position']}) | "
            f"Bowling: {p['bowling_style']} | Team: {p['team_id']}"
        )
    with hdr_r:
        if in_shortlist:
            if st.button("Remove from Shortlist", key=f"rem_{selected_pid}", use_container_width=True):
                st.session_state["shortlist_ids"] = [x for x in shortlist_ids if x != selected_pid]
                st.rerun()
        else:
            disabled = len(shortlist_ids) >= 25
            if st.button(
                "Add to Shortlist",
                key=f"add_{selected_pid}",
                disabled=disabled,
                use_container_width=True,
            ):
                st.session_state["shortlist_ids"] = shortlist_ids + [selected_pid]
                st.rerun()

    m1, m2, m3, m4, m5 = st.columns(5)
    m1.metric("Final Score", f"{p['final_score']:.3f}", f"Rank #{int(p['format_rank'])}")
    m2.metric("Role Perf (0.70)", f"{p['role_performance']:.3f}")
    m3.metric("Fitness (0.20)", f"{p['fitness_score']:.3f}", p["workload_level"])
    m4.metric("Conditions (0.10)", f"{p['conditions_suitability']:.3f}")
    m5.metric("Recent Form (0-1)", f"{p['recent_form_norm']:.3f}")

    st.info(f"**Conditions Suitability Reason:** {p['conditions_reason']}")

    col_stat, col_fit = st.columns(2)
    with col_stat:
        st.markdown(f"**{match_format} Career Stats**")
        bowl_avg_str = "N/A" if pd.isna(p["bowling_average"]) else f"{p['bowling_average']:.2f}"
        econ_str = "N/A" if pd.isna(p["economy_rate"]) else f"{p['economy_rate']:.2f}"
        best_bowl = "N/A" if pd.isna(p["best_bowling_figures"]) else str(p["best_bowling_figures"])
        st.markdown(
            f"- Matches: **{int(p['matches'])}** | Innings: **{int(p['innings'])}** | Not Outs: **{int(p['not_outs'])}**\n"
            f"- Runs: **{int(p['runs'])}** | High Score: **{int(p['highest_score'])}** | 4s/6s: **{int(p['fours'])}/{int(p['sixes'])}**\n"
            f"- Bat Avg: **{p['batting_average']:.2f}** | Bat SR: **{p['batting_strike_rate']:.2f}**\n"
            f"- Wickets: **{int(p['wickets'])}** | Overs: **{p['overs_bowled']}** | Best: **{best_bowl}**\n"
            f"- Bowl Avg: **{bowl_avg_str}** | Economy: **{econ_str}**"
        )
    with col_fit:
        st.markdown("**Fitness Readiness Profile (0–100)**")
        st.progress(float(p["stamina_score"]) / 100.0, text=f"Stamina: {p['stamina_score']:.1f}")
        st.progress(float(p["mobility_score"]) / 100.0, text=f"Mobility: {p['mobility_score']:.1f}")
        st.progress(float(p["workload_readiness"]) / 100.0, text=f"Workload Readiness: {p['workload_readiness']:.1f}")
        st.progress(float(p["recovery_score"]) / 100.0, text=f"Recovery: {p['recovery_score']:.1f}")

    st.markdown(f"**Recent 5-Match Form Trajectory ({match_format})**")
    st.altair_chart(
        recent_form_trend_chart(recent_df, [selected_pid], name_lookup, match_format),
        use_container_width=True,
    )
    rec_rows = recent_df[
        (recent_df["player_id"] == selected_pid) & (recent_df["format"] == match_format)
    ].sort_values("match_number")
    st.dataframe(
        rec_rows[
            [
                "match_number",
                "batting_runs",
                "balls_faced",
                "batting_dismissal",
                "wickets",
                "runs_conceded",
                "balls_bowled",
                "catches",
                "stumpings",
                "match_performance_score",
            ]
        ],
        use_container_width=True,
        hide_index=True,
    )


def _render_comparison(
    scored_df: pd.DataFrame, recent_df: pd.DataFrame, match_format: str
) -> None:
    """Render side-by-side player comparison."""
    st.subheader("Player Comparison")
    name_lookup = dict(zip(scored_df["player_id"], scored_df["player_name"]))
    default_ids = scored_df["player_id"].head(3).tolist()

    selected_ids = st.multiselect(
        "Select 2 to 4 players to compare",
        options=scored_df["player_id"].tolist(),
        default=default_ids,
        max_selections=4,
        format_func=lambda pid: f"{name_lookup[pid]} ({pid})",
    )
    if len(selected_ids) < 2:
        st.info("Select at least 2 players to compare.")
        return

    comp_df = scored_df[scored_df["player_id"].isin(selected_ids)].copy()

    c1, c2 = st.columns(2)
    with c1:
        st.altair_chart(comparison_metrics_chart(comp_df), use_container_width=True)
    with c2:
        st.altair_chart(
            recent_form_trend_chart(recent_df, selected_ids, name_lookup, match_format),
            use_container_width=True,
        )

    comp_cols = [
        "player_name",
        "primary_role",
        "player_type",
        "bowling_style",
        "availability_status",
        "matches",
        "runs",
        "batting_average",
        "batting_strike_rate",
        "wickets",
        "economy_rate",
        "bowling_average",
        "batting_score",
        "bowling_score",
        "allrounder_score",
        "fitness_score",
        "conditions_suitability",
        "final_score",
    ]
    st.dataframe(
        comp_df[comp_cols].style.format(
            {
                "batting_average": "{:.2f}",
                "batting_strike_rate": "{:.2f}",
                "economy_rate": lambda v: "N/A" if pd.isna(v) else f"{v:.2f}",
                "bowling_average": lambda v: "N/A" if pd.isna(v) else f"{v:.2f}",
                "batting_score": "{:.3f}",
                "bowling_score": "{:.3f}",
                "allrounder_score": "{:.3f}",
                "fitness_score": "{:.3f}",
                "conditions_suitability": "{:.3f}",
                "final_score": "{:.3f}",
            }
        ),
        use_container_width=True,
        hide_index=True,
    )


def _render_shortlist(scored_df: pd.DataFrame, match_format: str) -> None:
    """Render 25-player coach shortlist builder."""
    st.subheader("Coach 25-Player Shortlist")
    st.caption(
        "Workflow: 300 Players → Player Analytics → Coach Selects 25 → Integer Optimizer Recommends 15"
    )

    b1, b2, b3 = st.columns(3)
    if b1.button("Auto-Fill Top 25 (Balanced Available)", use_container_width=True):
        st.session_state["shortlist_ids"] = _auto_fill_balanced_shortlist(scored_df, 25)
        st.rerun()
    if b2.button("Auto-Fill Top 25 by Final Score", use_container_width=True):
        st.session_state["shortlist_ids"] = scored_df["player_id"].head(25).tolist()
        st.rerun()
    if b3.button("Clear Shortlist", use_container_width=True):
        st.session_state["shortlist_ids"] = []
        st.rerun()

    name_lookup = dict(zip(scored_df["player_id"], scored_df["player_name"]))
    role_lookup = dict(zip(scored_df["player_id"], scored_df["primary_role"]))
    avail_lookup = dict(zip(scored_df["player_id"], scored_df["availability_status"]))
    score_lookup = dict(zip(scored_df["player_id"], scored_df["final_score"]))

    current_ids: list[str] = st.session_state.get("shortlist_ids", [])
    selected = st.multiselect(
        "Curate 25-Player Shortlist",
        options=scored_df["player_id"].tolist(),
        default=current_ids,
        max_selections=25,
        format_func=lambda pid: (
            f"{name_lookup[pid]} | {role_lookup[pid]} | {score_lookup[pid]:.3f} | {avail_lookup[pid]}"
        ),
    )
    if selected != current_ids:
        st.session_state["shortlist_ids"] = selected
        current_ids = selected

    shortlist_df = scored_df[scored_df["player_id"].isin(current_ids)].copy()

    # Role & availability summary
    m1, m2, m3, m4, m5, m6 = st.columns(6)
    m1.metric("Shortlisted", f"{len(shortlist_df)} / 25")
    m2.metric("Batters", int((shortlist_df["primary_role"] == "Batter").sum()))
    m3.metric("Bowlers", int((shortlist_df["primary_role"] == "Bowler").sum()))
    m4.metric("All-rounders", int((shortlist_df["primary_role"] == "All-rounder").sum()))
    m5.metric("Wicketkeepers", int((shortlist_df["primary_role"] == "Wicketkeeper").sum()))
    unavail_cnt = int((shortlist_df["availability_status"] == "Unavailable").sum())
    doubtful_cnt = int((shortlist_df["availability_status"] == "Doubtful").sum())
    m6.metric("Doubtful / Unavail", f"{doubtful_cnt} / {unavail_cnt}")

    if len(shortlist_df) != 25:
        st.warning(f"Select exactly 25 players for the official shortlist (currently {len(shortlist_df)}).")
    if unavail_cnt > 0:
        st.error(f"{unavail_cnt} Unavailable player(s) in shortlist will be excluded by the squad optimizer.")
    if doubtful_cnt > 0:
        st.warning(f"{doubtful_cnt} Doubtful player(s) in shortlist will be flagged during optimization.")

    if not shortlist_df.empty:
        st.dataframe(
            shortlist_df[
                [
                    "format_rank",
                    "player_id",
                    "player_name",
                    "primary_role",
                    "player_type",
                    "bowling_style",
                    "availability_status",
                    "role_performance",
                    "fitness_score",
                    "conditions_suitability",
                    "final_score",
                ]
            ].style.format(
                {
                    "role_performance": "{:.3f}",
                    "fitness_score": "{:.3f}",
                    "conditions_suitability": "{:.3f}",
                    "final_score": "{:.3f}",
                }
            ),
            use_container_width=True,
            hide_index=True,
        )
        csv_bytes = shortlist_df.to_csv(index=False).encode("utf-8")
        st.download_button(
            "Export Shortlist CSV",
            data=csv_bytes,
            file_name=f"cricklytics_shortlist_{match_format.lower()}.csv",
            mime="text/csv",
        )


def _render_squad_optimizer(
    scored_df: pd.DataFrame, match_format: str, conditions: dict[str, str]
) -> None:
    """Render 15-player integer squad optimization, explanations, and CSV export."""
    st.subheader("15-Player Balanced Squad Optimizer")

    shortlist_ids: list[str] = st.session_state.get("shortlist_ids", [])
    if len(shortlist_ids) < 15:
        st.warning(
            f"Your shortlist currently has {len(shortlist_ids)} players. "
            "Please select 25 players in the **25-Player Shortlist** tab (or use Auto-Fill) to optimize a 15-player squad."
        )
        return
    if len(shortlist_ids) != 25:
        st.info(
            f"Shortlist has {len(shortlist_ids)} players (recommended: 25). Running optimizer on current shortlist."
        )

    shortlist_df = scored_df[scored_df["player_id"].isin(shortlist_ids)].copy()

    st.markdown("#### Configurable Role & Selection Constraints")
    r1, r2, r3, r4 = st.columns(4)
    bat_min, bat_max = r1.slider("Batters", 0, 10, DEFAULT_ROLE_LIMITS["Batter"])
    bowl_min, bowl_max = r2.slider("Bowlers", 0, 10, DEFAULT_ROLE_LIMITS["Bowler"])
    ar_min, ar_max = r3.slider("All-rounders", 0, 8, DEFAULT_ROLE_LIMITS["All-rounder"])
    wk_min, wk_max = r4.slider("Wicketkeepers", 0, 4, DEFAULT_ROLE_LIMITS["Wicketkeeper"])

    o1, o2, o3, o4 = st.columns(4)
    exclude_doubtful = o1.checkbox("Exclude Doubtful Players", value=False)
    doubtful_penalty = o2.number_input(
        "Doubtful Score Penalty", min_value=0.0, max_value=0.50, value=0.05, step=0.01, disabled=exclude_doubtful
    )
    min_pace = o3.number_input("Min Pace/Medium Options", min_value=0, max_value=10, value=2, step=1)
    min_spin = o4.number_input("Min Spin Options", min_value=0, max_value=10, value=1, step=1)

    role_limits = {
        "Batter": (bat_min, bat_max),
        "Bowler": (bowl_min, bowl_max),
        "All-rounder": (ar_min, ar_max),
        "Wicketkeeper": (wk_min, wk_max),
    }

    result = optimize_squad(
        shortlist_df=shortlist_df,
        role_limits=role_limits,
        squad_size=15,
        exclude_doubtful=exclude_doubtful,
        doubtful_penalty=float(doubtful_penalty),
        min_pace_options=int(min_pace),
        min_spin_options=int(min_spin),
    )

    if not result.excluded_unavailable_df.empty:
        unavail_names = ", ".join(result.excluded_unavailable_df["player_name"].tolist())
        st.info(f"Excluded Unavailable players from shortlist: {unavail_names}")

    if not result.feasible:
        st.error(result.message)
        return

    squad_df = result.selected_df

    k1, k2, k3, k4, k5, k6 = st.columns(6)
    k1.metric("Squad Size", len(squad_df))
    k2.metric("Total Final Score", f"{result.total_score:.3f}")
    k3.metric("Batters", result.role_counts["Batter"])
    k4.metric("Bowlers", result.role_counts["Bowler"])
    k5.metric("All-rounders", result.role_counts["All-rounder"])
    k6.metric("Wicketkeepers", result.role_counts["Wicketkeeper"])

    if result.doubtful_selected_count > 0:
        doubtful_names = ", ".join(
            squad_df[squad_df["availability_status"] == "Doubtful"]["player_name"].tolist()
        )
        st.warning(
            f"⚠️ {result.doubtful_selected_count} Doubtful player(s) selected — monitor fitness: {doubtful_names}"
        )

    st.markdown("#### Recommended 15-Player Squad & Explanations")
    show_cols = [
        "player_id",
        "player_name",
        "primary_role",
        "player_type",
        "bowling_style",
        "availability_status",
        "role_performance",
        "fitness_score",
        "conditions_suitability",
        "final_score",
        "selection_reason",
        "conditions_reason",
    ]
    st.dataframe(
        squad_df[show_cols].style.format(
            {
                "role_performance": "{:.3f}",
                "fitness_score": "{:.3f}",
                "conditions_suitability": "{:.3f}",
                "final_score": "{:.3f}",
            }
        ),
        use_container_width=True,
        hide_index=True,
    )

    c_left, c_right = st.columns([3, 2])
    with c_left:
        st.altair_chart(
            score_contribution_chart(squad_df, title="15-Player Squad — Score Contributions"),
            use_container_width=True,
        )
    with c_right:
        st.altair_chart(bowling_mix_chart(squad_df), use_container_width=True)

    export_df = squad_df.copy()
    export_df["selected_format"] = match_format
    export_df["scenario_id"] = conditions["match_id"]
    export_df["pitch_condition"] = conditions["pitch_condition"]
    csv_bytes = export_df.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="⬇️ Export 15-Player Squad CSV",
        data=csv_bytes,
        file_name=f"cricklytics_squad_15_{match_format.lower()}.csv",
        mime="text/csv",
        type="primary",
    )


def main() -> None:
    data = get_dataset()
    match_format, conditions = _render_sidebar(data)

    scored_df = score_players(
        players_df=data.players,
        format_stats_df=data.format_stats,
        recent_df=data.recent_performances,
        fitness_df=data.fitness,
        match_format=match_format,
        conditions=conditions,
    )

    if "shortlist_ids" not in st.session_state:
        st.session_state["shortlist_ids"] = _auto_fill_balanced_shortlist(scored_df, 25)

    tabs = st.tabs(
        [
            "📊 Dashboard",
            "🔎 Player Explorer & Profile",
            "⚖️ Comparison",
            "📋 25-Player Shortlist",
            "🏆 15-Player Squad Optimizer",
        ]
    )

    with tabs[0]:
        _render_dashboard(scored_df, match_format, conditions)
    with tabs[1]:
        _render_explorer(scored_df, data.recent_performances, match_format)
    with tabs[2]:
        _render_comparison(scored_df, data.recent_performances, match_format)
    with tabs[3]:
        _render_shortlist(scored_df, match_format)
    with tabs[4]:
        _render_squad_optimizer(scored_df, match_format, conditions)


if __name__ == "__main__":
    main()
