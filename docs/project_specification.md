# Cricklytics — System & Analytics Specification

## 1. System Purpose
**Cricklytics** supports cricket coaches in moving from a 300-player pool to a coach-curated 25-player shortlist and a balanced 15-player squad using transparent, format-aware, and condition-aware scoring:

`300 Players -> Player Analytics -> Coach Selects 25 -> Model Recommends Balanced 15-Player Squad`

---

## 2. Dataset & Analytics Pipeline

### Feature Engineering & Form
For a selected `format` (`T20`, `ODI`, `Test`) and match scenario (`match_conditions.csv`):
- **Batting features:** `batting_average`, `batting_strike_rate`, and boundary rate `(4*fours + 6*sixes) / balls_faced`.
- **Bowling features:** `bowling_average`, `economy_rate`, and `bowling_strike_rate` (retaining `NaN` for zero wickets / zero balls bowled).
- **Recent form:** Weighted mean of `match_performance_score` across `match_number` `1..5` (weights `[0.10, 0.15, 0.20, 0.25, 0.30]`).

### Normalization (0–1 Scale)
All features are scaled to `[0, 1]` using min-max normalization:

$$x_{\text{norm}} = \frac{x - x_{\min}}{x_{\max} - x_{\min}}$$

- Lower-is-better bowling metrics (`bowling_average`, `economy_rate`, `bowling_strike_rate`) are inverted via `1 - x_norm`, with `0.0` assigned when undefined (`NaN`).
- Fitness scores (`0-100` scale in `player_fitness.csv`) are converted to `[0, 1]` via:

$$\text{FIT}_{\text{norm}} = \frac{0.25\,\text{stamina} + 0.25\,\text{mobility} + 0.30\,\text{workload\_readiness} + 0.20\,\text{recovery}}{100}$$

### Component & Composite Scoring
- **Batting score (`B`):** `0.50 * avg_norm + 0.35 * sr_norm + 0.15 * boundary_norm`
- **Bowling score (`W`):** `0.35 * bowl_avg_inv + 0.35 * econ_inv + 0.30 * bowl_sr_inv` (`0.0` if non-bowler)
- **Role performance (`P`):** Role-weighted blend of `B` and `W` combined (`0.70`) with normalized recent form (`0.30`).
- **Conditions suitability (`C`):** Scores alignment of `player_type` and `bowling_style` with `pitch_condition`, `pitch_type`, `expected_weather`, and `opponent_style`.
- **Experience (`EXP`):** Normalized blend of `experience_years` and format `matches`.
- **Composite score (`S`):**

$$S = 0.50\,P + 0.25\,\text{FIT}_{\text{norm}} + 0.15\,C + 0.10\,\text{EXP}$$

---

## 3. Coach Shortlist (25) & Squad Optimization (15)
- **25-Player Shortlist:** Coach reviews ranked players (`player_name`, `primary_role`, `S`, recent form, fitness, and `availability_status`) and locks 25 candidates.
- **15-Player Squad:** Binary selection over the 25 shortlisted players maximizing total score subject to:
  - Squad size = `15`
  - `Unavailable` players excluded; `Doubtful` players penalized/flagged
  - Balanced role minimums and maximums (Batters, Bowlers, All-rounders, and Wicketkeepers) and bowling variety.
- **Explainability:** Each selected player displays weighted score contributions (`P`, `FIT_norm`, `C`, `EXP`) and role/condition match reasons.
