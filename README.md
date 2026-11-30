# Cricklytics

Data-driven cricket analytics and squad-selection Streamlit application built on the Cricklytics synthetic dataset.

> **Disclaimer:** All player records, statistics, fitness indicators, and computed scores are prototype heuristics using synthetic data, not validated real-world predictions or medical assessments.

## Project Structure

```text
Cricklytics/
├── app.py                     # Streamlit entry point (Dashboard, Explorer, Comparison, Shortlist, Optimizer)
├── requirements.txt           # Python dependencies
├── README.md
├── src/
│   ├── __init__.py
│   ├── data_loader.py         # Read-only CSV loader
│   ├── scoring.py             # Format-specific normalization, component & final scoring
│   ├── optimizer.py           # Exact 0-1 integer optimization for 15-player squad selection
│   └── charts.py              # Altair visualizations
├── tests/
│   └── test_analytics.py      # Unit tests for data, scoring, and integer optimization
├── data/                      # Existing synthetic CSVs (read-only)
├── docs/                      # Dataset & specification documentation
└── scripts/                   # Dataset generation & validation scripts
```

## Transparent Scoring Formulas

All component metrics are min-max normalized to `[0, 1]` within the selected format (`T20`, `ODI`, `Test`), with missing bowling metrics (`NaN`) safely handled as `0.0`:

- **Batting** = `0.35 * recent_form + 0.25 * batting_average + 0.25 * batting_strike_rate + 0.15 * runs`
- **Bowling** = `0.35 * recent_form + 0.25 * wickets + 0.20 * (1 - economy_rate) + 0.20 * (1 - bowling_average)` *(0.0 for non-bowlers)*
- **All-rounder** = `0.50 * Batting + 0.50 * Bowling`
- **Role Performance** = Batting (Batters & Wicketkeepers), Bowling (Bowlers), All-rounder (All-rounders)
- **Fitness** = `(0.25 * stamina + 0.25 * mobility + 0.30 * workload_readiness + 0.20 * recovery) / 100`
- **Conditions Suitability** = Rule-based `[0, 1]` alignment of `player_type` and `bowling_style` with pitch, weather, and opponent style
- **Final Score** = `0.70 * role_performance + 0.20 * fitness + 0.10 * conditions_suitability`

## Running the App

From the `Cricklytics/` directory:

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Running Tests & Dataset Validation

```bash
python -m unittest discover -s tests -v
python scripts/validate_dataset.py
```
