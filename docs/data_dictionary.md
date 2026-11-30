# Cricklytics — Complete Data Dictionary

## Relational Schema Overview

- **`data/players.csv`**: Primary Key `player_id`
- **`data/player_format_stats.csv`**: Composite Primary Key `(player_id, format)` | Foreign Key `player_id -> players.player_id`
- **`data/recent_performances.csv`**: Primary Key `match_id` (also unique on `(player_id, format, match_number)`) | Foreign Key `player_id -> players.player_id`
- **`data/player_fitness.csv`**: Primary Key `player_id` | Foreign Key `player_id -> players.player_id`
- **`data/match_conditions.csv`**: Primary Key `match_id` (scenario lookup table filtered/joined on `format` in analytics pipeline)

---

## 1. `data/players.csv` (300 rows)

| Column Name | Meaning | Data Type | Unit / Domain | Example Value | Nullable | Formula / Derivation | Table Connection |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `player_id` | Unique player identifier | `string` | `PLR_0001`-`PLR_0300` | `PLR_0001` | No | Sequential ID | **PK**; referenced by `player_format_stats`, `recent_performances`, `player_fitness` |
| `player_name` | Fictional full name | `string` | Text | `Aiden Vance` | No | Sampled from fictional name pool | None |
| `age` | Player age | `integer` | Years (`18`-`39`) | `27` | No | Uniform integer in `[18, 39]` | Constrains `experience_years` |
| `primary_role` | Main squad role | `string` | `Batter`, `Bowler`, `All-rounder`, `Wicketkeeper` | `Bowler` | No | Fixed distribution (`105 / 105 / 75 / 15`) | Determines latent ability priors |
| `batting_style` | Batting handedness | `string` | `Right-handed`, `Left-handed` | `Right-handed` | No | Categorical sample | None |
| `bowling_style` | Primary bowling discipline | `string` | `Pace`, `Spin`, `Medium pace`, `None` | `Pace` | No | Role-conditioned (`None` for Wicketkeepers) | Aligns with `match_conditions.pitch_condition` |
| `experience_years` | Simulated career years | `integer` | Years (`1`-`22`) | `8` | No | Integer in `[1, age - 17]` | Drives `matches` and `EXP` score |
| `batting_position` | Typical batting order | `integer` | Order (`1`-`11`) | `9` | No | Conditioned on `primary_role` and `player_type` | None |
| `player_type` | Tactical playing archetype | `string` | Tactical archetype labels | `Pace bowler` | No | Derived from role, bowling style, and latent traits | Used in conditions suitability `C` |
| `team_id` | Fictional domestic/club team | `string` | `TEAM_01`-`TEAM_12` | `TEAM_04` | No | Sampled across 12 teams | None |

---

## 2. `data/player_format_stats.csv` (900 rows)

| Column Name | Meaning | Data Type | Unit / Domain | Example Value | Nullable | Formula / Derivation | Table Connection |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `player_id` | Player identifier | `string` | `PLR_0001`-`PLR_0300` | `PLR_0001` | No | Foreign key | **Composite PK (1/2)**; **FK** -> `players.player_id` |
| `format` | Cricket match format | `string` | `T20`, `ODI`, `Test` | `T20` | No | 3 formats per player | **Composite PK (2/2)**; links to `recent_performances.format` & `match_conditions.format` |
| `matches` | Career matches played | `integer` | Matches (>= 1) | `64` | No | Scaled from `experience_years` and format affinity | Used in `EXP` normalization |
| `innings` | Career batting innings | `integer` | Innings (>= 1) | `28` | No | `<= matches` (T20/ODI); `<= 2 * matches` (Test) | Used in `Dismissals` |
| `not_outs` | Innings finished not out | `integer` | Innings (>= 0) | `9` | No | `< innings` | Used in `Dismissals` |
| `runs` | Career runs scored | `integer` | Runs (>= 1) | `245` | No | Derived from latent `bat_ability` and `Dismissals` | Numerator of batting average and strike rate |
| `balls_faced` | Career legal balls faced | `integer` | Balls (>= 1) | `210` | No | Derived from `runs` and target strike rate | Denominator of batting strike rate |
| `fours` | Career boundary 4s | `integer` | Boundaries (>= 0) | `22` | No | `4*fours + 6*sixes <= runs` | None |
| `sixes` | Career boundary 6s | `integer` | Boundaries (>= 0) | `7` | No | Derived from `runs` and `aggression` | None |
| `batting_average` | Runs per dismissal | `float` | Runs / Dismissal | `12.89` | No | `runs / (innings - not_outs)` | Core batting feature |
| `batting_strike_rate` | Runs scored per 100 balls | `float` | Runs / 100 balls | `116.67` | No | `(runs / balls_faced) * 100` | Core batting feature |
| `highest_score` | Highest single-innings score | `integer` | Runs (>= 1) | `41` | No | Bounded by format caps and total `runs` | None |
| `bowling_innings` | Career innings bowled | `integer` | Innings (>= 0) | `60` | No | `0` if non-bowler / Wicketkeeper | Indicates bowling involvement |
| `total_balls_bowled` | Total legal deliveries bowled | `integer` | Balls (>= 0) | `1240` | No | Exact integer ball count (`0` for non-bowlers) | Exact denominator for economy and bowling SR |
| `overs_bowled` | Overs in cricket notation | `float` | `O.B` (`B` in `0..5`) | `206.4` | No | `(total_balls_bowled // 6) + (total_balls_bowled % 6) / 10` | Display notation only |
| `runs_conceded` | Career runs conceded bowling | `integer` | Runs (>= 0) | `1512` | No | Derived from `(total_balls_bowled / 6) * economy` | Numerator of bowling average and economy |
| `wickets` | Career wickets taken | `integer` | Wickets (>= 0) | `72` | No | Derived from `total_balls_bowled / bowling_SR` | Denominator of bowling average and SR |
| `bowling_average` | Runs conceded per wicket | `float` | Runs / Wicket | `21.00` | **Yes** (`NaN` if `wickets == 0`) | `runs_conceded / wickets` when `wickets > 0`, else `NaN` | Core bowling feature (inverted) |
| `economy_rate` | Runs conceded per 6-ball over | `float` | Runs / Over | `7.32` | **Yes** (`NaN` if `total_balls_bowled == 0`) | `runs_conceded / (total_balls_bowled / 6)` when `total_balls_bowled > 0`, else `NaN` | Core bowling feature (inverted) |
| `bowling_strike_rate` | Legal balls bowled per wicket | `float` | Balls / Wicket | `17.22` | **Yes** (`NaN` if `wickets == 0`) | `total_balls_bowled / wickets` when `wickets > 0`, else `NaN` | Core bowling feature (inverted) |
| `best_bowling_figures` | Best single-innings haul | `string` | `W/R` | `4/19` | **Yes** (`NaN` if `bowling_innings == 0`) | Formatted `best_wickets/best_runs` | Display metric |

---

## 3. `data/recent_performances.csv` (4,500 rows)

Each row is an **independent player-level simulated match log** (`REC_<FORMAT>_<01-05>_<PLR_ID>`), not a shared multi-player scorecard.

| Column Name | Meaning | Data Type | Unit / Domain | Example Value | Nullable | Formula / Derivation | Table Connection |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `player_id` | Player identifier | `string` | `PLR_0001`-`PLR_0300` | `PLR_0001` | No | Foreign key | **FK** -> `players.player_id` |
| `match_id` | Unique simulated match log ID | `string` | `REC_<FMT>_<NN>_<PID>` | `REC_T20_01_PLR_0001` | No | Deterministic log identifier | **PK** |
| `format` | Match format | `string` | `T20`, `ODI`, `Test` | `T20` | No | 3 formats per player | Links to `player_format_stats.format` |
| `match_number` | Chronological recent match index | `integer` | `1`-`5` (`5` = latest) | `1` | No | Sequential `1..5` | Weights recency |
| `batting_runs` | Runs scored in the match | `integer` | Runs (>= 0) | `5` | No | Probabilistic draw around career & form baseline | Form evaluation |
| `balls_faced` | Balls faced in the match | `integer` | Balls (>= 1) | `5` | No | Derived from runs and match strike rate | Form evaluation |
| `batting_dismissal` | Dismissal outcome | `string` | `Out`, `Not Out` | `Not Out` | No | Dismissal indicator | Form evaluation |
| `wickets` | Wickets taken in the match | `integer` | Wickets (`0`-`7`) | `2` | No | Poisson draw scaled by overs bowled & bowling SR | Form evaluation |
| `runs_conceded` | Runs conceded in the match | `integer` | Runs (>= 0) | `21` | No | Derived from `(balls_bowled / 6) * match_econ` | Form evaluation |
| `balls_bowled` | Legal balls bowled in the match | `integer` | Balls (>= 0) | `24` | No | Role/format-conditioned balls (`0` if non-bowler) | Form evaluation |
| `catches` | Catches taken in the match | `integer` | Catches (>= 0) | `0` | No | Poisson draw scaled by fielding & WK role | Contributes to `match_performance_score` |
| `stumpings` | Stumpings effected in the match | `integer` | Stumpings (>= 0) | `0` | No | Poisson draw for Wicketkeepers (`0` otherwise) | Contributes to `match_performance_score` |
| `match_performance_score` | Composite single-match impact | `float` | Points (`0`-`100`) | `40.75` | No | Clipped composite of batting, bowling, and fielding points | Aggregated into Recent Form Score |

---

## 4. `data/player_fitness.csv` (300 rows)

Simulated fitness indicators (`0-100`) are for prototype demonstration only and are not clinical/medical assessments.

| Column Name | Meaning | Data Type | Unit / Domain | Example Value | Nullable | Formula / Derivation | Table Connection |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `player_id` | Player identifier | `string` | `PLR_0001`-`PLR_0300` | `PLR_0001` | No | Foreign key | **PK**; **FK** -> `players.player_id` |
| `stamina_score` | Simulated aerobic readiness | `float` | Score (`0`-`100`) | `84.2` | No | Simulated score in `[0, 100]` | Normalized via `/ 100` in scoring |
| `mobility_score` | Simulated mobility readiness | `float` | Score (`0`-`100`) | `86.5` | No | Simulated score in `[0, 100]` | Normalized via `/ 100` in scoring |
| `workload_readiness` | Composite physical readiness | `float` | Score (`0`-`100`) | `83.1` | No | Weighted blend of stamina, mobility, and recovery | Normalized via `/ 100` in scoring |
| `recovery_score` | Simulated recovery rate | `float` | Score (`0`-`100`) | `79.8` | No | Simulated score in `[0, 100]` | Normalized via `/ 100` in scoring |
| `availability_status` | Selection availability | `string` | `Available`, `Doubtful`, `Unavailable` | `Available` | No | Status flag (`272 Available`, `18 Doubtful`, `10 Unavailable`) | Filters/penalizes squad selection |
| `workload_level` | Acute workload tier | `string` | `Low`, `Moderate`, `High`, `Very High` | `Low` | No | Derived from `workload_readiness` | Displayed in coach dashboard |

---

## 5. `data/match_conditions.csv` (24 rows)

| Column Name | Meaning | Data Type | Unit / Domain | Example Value | Nullable | Formula / Derivation | Table Connection |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `match_id` | Match scenario identifier | `string` | `MCH_001`-`MCH_024` | `MCH_001` | No | Sequential scenario ID | **PK** |
| `format` | Target match format | `string` | `T20`, `ODI`, `Test` | `T20` | No | 8 scenarios per format | Filters `player_format_stats` & `recent_performances` |
| `venue_type` | Venue region type | `string` | `Subcontinent`, `SENA (Seam/Bounce)`, `Island/Coastal`, `High-Altitude/Dry` | `Subcontinent` | No | Correlated with `pitch_condition` | Used in conditions suitability `C` |
| `pitch_type` | Pitch surface preparation | `string` | `Dry dusty`, `Green top`, `Hard true`, `Slow worn`, `Balanced turf` | `Dry dusty` | No | Mapped from `pitch_condition` | Used in conditions suitability `C` |
| `pitch_condition` | Tactical pitch profile | `string` | `Spin-friendly`, `Seam-friendly`, `Flat batting pitch`, `Slow pitch`, `Balanced pitch` | `Spin-friendly` | No | Cycled across scenarios | Primary driver of conditions suitability `C` |
| `expected_weather` | Expected match weather | `string` | Weather categories | `Clear & Sunny` | No | Categorical scenario field | Secondary modifier in `C` |
| `opponent_style` | Opposition tactical profile | `string` | `Spin-heavy`, `Pace-heavy`, `Balanced`, `Batting-heavy` | `Pace-heavy` | No | Categorical scenario field | Secondary modifier in `C` |
| `match_importance` | Fixture stakes | `string` | Importance tiers | `Semi-Final` | No | Categorical scenario field | Displayed in UI |
