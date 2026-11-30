# Cricklytics — Synthetic Dataset Documentation

## 1. Overview & Purpose
This document describes the synthetic dataset built for **Cricklytics**, an intelligent cricket analytics and squad-selection prototype. All records were generated deterministically using NumPy's PCG64 generator (`np.random.default_rng(42)`) so the entire 300-player pool, 900 format records, 4,500 recent match logs, 300 fitness profiles, and 24 match scenarios are reproducible via `scripts/generate_dataset.py`.

**Synthetic Data Disclaimer:** All player names, team identifiers, career statistics, match performances, and fitness scores are completely fictional. They do not represent real cricketers, historical match records, or medical assessments.

---

## 2. Generative Architecture & Variable Relationships
Rather than sampling columns independently, each of the 300 players is assigned hidden latent traits conditioned on their `primary_role` (`105 Batters`, `105 Bowlers`, `75 All-rounders`, `15 Wicketkeepers`) and tactical `player_type`:
- **Latent Skill Traits:** `bat_ability`, `bowl_ability`, `consistency`, `aggression`, `spin_play`, `pace_play`, and `fielding`.
- **Format Affinities:** `t20_aff`, `odi_aff`, and `test_aff` so individual players exhibit realistic format specialization.
- **Accounting Identities:**
  - Dismissals = Innings - Not-outs
  - Batting Average = Runs / Dismissals
  - Batting Strike Rate = (Runs / Balls Faced) * 100
  - Total Balls Bowled = 6 * Complete Overs + Remaining Balls
  - Economy Rate = Runs Conceded / (Total Balls Bowled / 6) (`NaN` when Total Balls Bowled == 0)
  - Bowling Average = Runs Conceded / Wickets (`NaN` when Wickets == 0)
  - Bowling Strike Rate = Total Balls Bowled / Wickets (`NaN` when Wickets == 0)

---

## 3. Recent Performances Design Note
`data/recent_performances.csv` contains 4,500 rows (`300 players x 3 formats x 5 recent matches`). Each row represents an **independent player-level simulated match performance** (`match_id` formatted as `REC_<FORMAT>_<01-05>_<PLR_ID>`) driven by the player's career format baseline, a latent `form_factor`, and match-level lognormal variance scaled inversely by `consistency`. Because these logs simulate individual player form trajectories rather than shared multi-player scorecards, `match_id` uniquely identifies each player-match log (`4,500` unique values).

---

## 4. Limitations of Synthetic Data
1. **No Ball-by-Ball or Phase Splits:** Career and match statistics aggregate full innings without powerplay, middle-overs, or death-overs breakdowns.
2. **Independent Recent Logs:** `recent_performances.csv` rows are simulated per player rather than reconciled across opposing XIs in shared matches.
3. **Non-Clinical Fitness Scores:** `player_fitness.csv` provides abstract readiness indicators (`0-100`) for software demonstration and must be divided by `100` before combining with `[0, 1]` normalized performance features.
