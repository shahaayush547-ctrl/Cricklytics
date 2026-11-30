"""Read-only CSV data loader for the Cricklytics synthetic dataset."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"


@dataclass(frozen=True)
class CricklyticsData:
    """Container for all five Cricklytics dataset tables."""

    players: pd.DataFrame
    format_stats: pd.DataFrame
    recent_performances: pd.DataFrame
    fitness: pd.DataFrame
    match_conditions: pd.DataFrame


def load_dataset(data_dir: Path | str | None = None) -> CricklyticsData:
    """Load all existing CSV files from data/ without modifying them."""
    base = Path(data_dir) if data_dir is not None else DATA_DIR

    players = pd.read_csv(base / "players.csv")
    players["bowling_style"] = players["bowling_style"].fillna("None")

    format_stats = pd.read_csv(base / "player_format_stats.csv")
    recent_performances = pd.read_csv(base / "recent_performances.csv")
    fitness = pd.read_csv(base / "player_fitness.csv")
    match_conditions = pd.read_csv(base / "match_conditions.csv")

    return CricklyticsData(
        players=players,
        format_stats=format_stats,
        recent_performances=recent_performances,
        fitness=fitness,
        match_conditions=match_conditions,
    )
