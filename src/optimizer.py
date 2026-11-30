"""Exact 0-1 integer optimization for selecting a balanced 15-player squad."""

from __future__ import annotations

from dataclasses import dataclass
import pandas as pd

ROLES = ("Batter", "Bowler", "All-rounder", "Wicketkeeper")

DEFAULT_ROLE_LIMITS: dict[str, tuple[int, int]] = {
    "Batter": (5, 7),
    "Bowler": (4, 6),
    "All-rounder": (2, 4),
    "Wicketkeeper": (1, 2),
}


@dataclass
class OptimizationResult:
    """Result of the 15-player integer squad optimization."""

    feasible: bool
    selected_df: pd.DataFrame
    excluded_unavailable_df: pd.DataFrame
    doubtful_selected_count: int
    total_score: float
    role_counts: dict[str, int]
    message: str


def optimize_squad(
    shortlist_df: pd.DataFrame,
    role_limits: dict[str, tuple[int, int]] | None = None,
    squad_size: int = 15,
    exclude_doubtful: bool = False,
    doubtful_penalty: float = 0.05,
    min_pace_options: int = 0,
    min_spin_options: int = 0,
) -> OptimizationResult:
    """Select exactly `squad_size` players from `shortlist_df` maximizing score.

    Uses exact branch-and-bound integer optimization over binary decision variables
    x_i in {0, 1}, excluding Unavailable players and respecting role bounds and
    optional pace/spin bowling minimums.
    """
    limits = role_limits or DEFAULT_ROLE_LIMITS
    excluded_unavail = shortlist_df[shortlist_df["availability_status"] == "Unavailable"].copy()

    if exclude_doubtful:
        pool = shortlist_df[shortlist_df["availability_status"] == "Available"].copy()
    else:
        pool = shortlist_df[shortlist_df["availability_status"] != "Unavailable"].copy()

    if len(pool) < squad_size:
        return OptimizationResult(
            feasible=False,
            selected_df=pool.iloc[0:0].copy(),
            excluded_unavailable_df=excluded_unavail,
            doubtful_selected_count=0,
            total_score=0.0,
            role_counts={r: 0 for r in ROLES},
            message=(
                f"Infeasible: only {len(pool)} eligible players remain after availability "
                f"filtering, fewer than required squad size {squad_size}."
            ),
        )

    pool = pool.copy()
    pool["opt_score"] = pool["final_score"] - (
        pool["availability_status"].eq("Doubtful").astype(float) * float(doubtful_penalty)
    )
    pool = pool.sort_values(by=["opt_score", "final_score"], ascending=False).reset_index(drop=True)

    # Check per-role feasibility upfront
    for role in ROLES:
        min_r, max_r = limits.get(role, (0, squad_size))
        avail_r = int((pool["primary_role"] == role).sum())
        if avail_r < min_r:
            return OptimizationResult(
                feasible=False,
                selected_df=pool.iloc[0:0].copy(),
                excluded_unavailable_df=excluded_unavail,
                doubtful_selected_count=0,
                total_score=0.0,
                role_counts={r: 0 for r in ROLES},
                message=(
                    f"Infeasible: role '{role}' has {avail_r} eligible players in shortlist, "
                    f"below minimum {min_r}."
                ),
            )
        if min_r > max_r:
            return OptimizationResult(
                feasible=False,
                selected_df=pool.iloc[0:0].copy(),
                excluded_unavailable_df=excluded_unavail,
                doubtful_selected_count=0,
                total_score=0.0,
                role_counts={r: 0 for r in ROLES},
                message=f"Infeasible: role '{role}' min ({min_r}) exceeds max ({max_r}).",
            )

    n = len(pool)
    scores = pool["opt_score"].to_list()
    roles = pool["primary_role"].to_list()
    bstyles = pool["bowling_style"].fillna("None").to_list()
    is_pace = [1 if s in ("Pace", "Medium pace") else 0 for s in bstyles]
    is_spin = [1 if s == "Spin" else 0 for s in bstyles]

    role_idx_map = {r: idx for idx, r in enumerate(ROLES)}
    role_ids = [role_idx_map.get(r, 0) for r in roles]
    min_bounds = [limits.get(r, (0, squad_size))[0] for r in ROLES]
    max_bounds = [limits.get(r, (0, squad_size))[1] for r in ROLES]

    # Precompute suffix counts and suffix score prefix sums for fast upper-bound pruning
    suffix_role_avail = [[0] * 4 for _ in range(n + 1)]
    suffix_pace = [0] * (n + 1)
    suffix_spin = [0] * (n + 1)
    for i in range(n - 1, -1, -1):
        for r in range(4):
            suffix_role_avail[i][r] = suffix_role_avail[i + 1][r]
        suffix_role_avail[i][role_ids[i]] += 1
        suffix_pace[i] = suffix_pace[i + 1] + is_pace[i]
        suffix_spin[i] = suffix_spin[i + 1] + is_spin[i]

    # Since pool is sorted descending by opt_score, top-k remaining gives tight upper bound
    suffix_scores = [[0.0] * (n - i + 1) for i in range(n + 1)]
    for i in range(n):
        acc = 0.0
        row_s = suffix_scores[i]
        for k in range(1, n - i + 1):
            acc += scores[i + k - 1]
            row_s[k] = acc

    best_val = -1e18
    best_mask: list[int] | None = None
    cur_counts = [0, 0, 0, 0]
    cur_chosen: list[int] = []

    def dfs(idx: int, picked: int, cur_val: float, cur_pace: int, cur_spin: int) -> None:
        nonlocal best_val, best_mask
        need = squad_size - picked

        if need == 0:
            if (
                all(min_bounds[r] <= cur_counts[r] <= max_bounds[r] for r in range(4))
                and cur_pace >= min_pace_options
                and cur_spin >= min_spin_options
            ):
                if cur_val > best_val:
                    best_val = cur_val
                    best_mask = cur_chosen.copy()
            return

        if idx + need > n:
            return

        # Upper bound pruning
        if cur_val + suffix_scores[idx][need] <= best_val + 1e-12:
            return

        # Feasibility pruning for role bounds and pace/spin minimums
        if cur_pace + suffix_pace[idx] < min_pace_options:
            return
        if cur_spin + suffix_spin[idx] < min_spin_options:
            return
        for r in range(4):
            if cur_counts[r] + suffix_role_avail[idx][r] < min_bounds[r]:
                return

        r_id = role_ids[idx]
        # Branch 1: pick idx if role max allows
        if cur_counts[r_id] < max_bounds[r_id]:
            cur_counts[r_id] += 1
            cur_chosen.append(idx)
            dfs(
                idx + 1,
                picked + 1,
                cur_val + scores[idx],
                cur_pace + is_pace[idx],
                cur_spin + is_spin[idx],
            )
            cur_chosen.pop()
            cur_counts[r_id] -= 1

        # Branch 2: skip idx
        dfs(idx + 1, picked, cur_val, cur_pace, cur_spin)

    dfs(0, 0, 0.0, 0, 0)

    if best_mask is None:
        return OptimizationResult(
            feasible=False,
            selected_df=pool.iloc[0:0].copy(),
            excluded_unavailable_df=excluded_unavail,
            doubtful_selected_count=0,
            total_score=0.0,
            role_counts={r: 0 for r in ROLES},
            message=(
                "No feasible 15-player combination satisfies all role limits and bowling "
                "variety constraints from the current 25-player shortlist."
            ),
        )

    selected_df = pool.iloc[best_mask].copy().sort_values(
        by=["primary_role", "final_score"], ascending=[True, False]
    ).reset_index(drop=True)
    selected_df["selection_reason"] = selected_df.apply(_build_selection_reason, axis=1)

    role_counts = {r: int((selected_df["primary_role"] == r).sum()) for r in ROLES}
    doubtful_count = int((selected_df["availability_status"] == "Doubtful").sum())
    total_score = float(selected_df["final_score"].sum())

    return OptimizationResult(
        feasible=True,
        selected_df=selected_df,
        excluded_unavailable_df=excluded_unavail,
        doubtful_selected_count=doubtful_count,
        total_score=total_score,
        role_counts=role_counts,
        message="Optimal 15-player squad found.",
    )


def _build_selection_reason(row: pd.Series) -> str:
    """Create a concise, transparent explanation for why a player was selected."""
    parts = [
        f"Role perf {row['role_performance']:.2f} (w=0.70)",
        f"Fitness {row['fitness_score']:.2f} (w=0.20)",
        f"Conditions {row['conditions_suitability']:.2f} (w=0.10)",
    ]
    if row["availability_status"] == "Doubtful":
        parts.append("FLAG: Doubtful fitness")
    return " | ".join(parts)
