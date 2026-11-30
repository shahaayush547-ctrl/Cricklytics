"""Unit tests for Cricklytics data loading, scoring, and integer squad optimization."""

from __future__ import annotations

import unittest
import numpy as np
import pandas as pd

from src.data_loader import load_dataset
from src.optimizer import DEFAULT_ROLE_LIMITS, optimize_squad
from src.scoring import min_max_norm, score_players


class TestCricklyticsAnalytics(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.data = load_dataset()

    def test_dataset_shapes(self) -> None:
        self.assertEqual(len(self.data.players), 300)
        self.assertEqual(len(self.data.format_stats), 900)
        self.assertEqual(len(self.data.recent_performances), 4500)
        self.assertEqual(len(self.data.fitness), 300)
        self.assertEqual(len(self.data.match_conditions), 24)
        self.assertFalse(self.data.players["bowling_style"].isna().any())

    def test_min_max_norm_edge_cases(self) -> None:
        s = pd.Series([10.0, 20.0, np.nan, 30.0])
        norm = min_max_norm(s)
        self.assertAlmostEqual(norm.iloc[0], 0.0)
        self.assertAlmostEqual(norm.iloc[1], 0.5)
        self.assertAlmostEqual(norm.iloc[2], 0.0)
        self.assertAlmostEqual(norm.iloc[3], 1.0)

        inv = min_max_norm(s, invert=True)
        self.assertAlmostEqual(inv.iloc[0], 1.0)
        self.assertAlmostEqual(inv.iloc[1], 0.5)
        self.assertAlmostEqual(inv.iloc[2], 0.0)
        self.assertAlmostEqual(inv.iloc[3], 0.0)

        const = min_max_norm(pd.Series([5.0, 5.0, np.nan]))
        self.assertAlmostEqual(const.iloc[0], 0.5)
        self.assertAlmostEqual(const.iloc[2], 0.0)

    def test_scoring_formulas_all_formats(self) -> None:
        cond = {
            "pitch_condition": "Spin-friendly",
            "expected_weather": "Clear & Sunny",
            "opponent_style": "Balanced",
        }
        for fmt in ("T20", "ODI", "Test"):
            scored = score_players(
                self.data.players,
                self.data.format_stats,
                self.data.recent_performances,
                self.data.fitness,
                fmt,
                cond,
            )
            self.assertEqual(len(scored), 300)
            for col in (
                "batting_score",
                "bowling_score",
                "allrounder_score",
                "role_performance",
                "fitness_score",
                "conditions_suitability",
                "final_score",
            ):
                self.assertTrue((scored[col] >= 0.0).all(), f"{col} < 0 in {fmt}")
                self.assertTrue((scored[col] <= 1.0).all(), f"{col} > 1 in {fmt}")
                self.assertFalse(scored[col].isna().any(), f"{col} has NaN in {fmt}")

            # Non-bowlers should have 0.0 bowling_score
            non_bowlers = scored[scored["total_balls_bowled"] == 0]
            self.assertTrue((non_bowlers["bowling_score"] == 0.0).all())

            # Check exact final_score identity
            expected_final = (
                0.70 * scored["role_performance"]
                + 0.20 * scored["fitness_score"]
                + 0.10 * scored["conditions_suitability"]
            )
            self.assertTrue(np.allclose(scored["final_score"], expected_final))

    def test_integer_optimizer_selects_15_and_excludes_unavailable(self) -> None:
        cond = {
            "pitch_condition": "Seam-friendly",
            "expected_weather": "Overcast & Humid",
            "opponent_style": "Pace-heavy",
        }
        scored = score_players(
            self.data.players,
            self.data.format_stats,
            self.data.recent_performances,
            self.data.fitness,
            "T20",
            cond,
        )
        # Build a 25-player shortlist intentionally containing 2 Unavailable and 2 Doubtful
        unavail = scored[scored["availability_status"] == "Unavailable"].head(2)
        doubtful = scored[scored["availability_status"] == "Doubtful"].head(2)
        avail = scored[scored["availability_status"] == "Available"]

        bat = avail[avail["primary_role"] == "Batter"].head(7)
        bowl = avail[avail["primary_role"] == "Bowler"].head(7)
        ar = avail[avail["primary_role"] == "All-rounder"].head(5)
        wk = avail[avail["primary_role"] == "Wicketkeeper"].head(2)
        shortlist = pd.concat([unavail, doubtful, bat, bowl, ar, wk], ignore_index=True)
        self.assertEqual(len(shortlist), 25)

        res = optimize_squad(
            shortlist,
            role_limits=DEFAULT_ROLE_LIMITS,
            squad_size=15,
            exclude_doubtful=False,
            doubtful_penalty=0.05,
            min_pace_options=2,
            min_spin_options=1,
        )
        self.assertTrue(res.feasible)
        self.assertEqual(len(res.selected_df), 15)
        self.assertEqual(len(res.excluded_unavailable_df), 2)
        self.assertFalse((res.selected_df["availability_status"] == "Unavailable").any())

        for role, (lo, hi) in DEFAULT_ROLE_LIMITS.items():
            cnt = res.role_counts[role]
            self.assertGreaterEqual(cnt, lo)
            self.assertLessEqual(cnt, hi)

        # Exclude doubtful mode
        res_no_doubt = optimize_squad(
            shortlist,
            role_limits=DEFAULT_ROLE_LIMITS,
            squad_size=15,
            exclude_doubtful=True,
        )
        self.assertTrue(res_no_doubt.feasible)
        self.assertEqual(res_no_doubt.doubtful_selected_count, 0)
        self.assertFalse((res_no_doubt.selected_df["availability_status"] == "Doubtful").any())


if __name__ == "__main__":
    unittest.main()
