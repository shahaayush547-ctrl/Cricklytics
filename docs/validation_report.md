# Cricklytics — Dataset Validation Report

- **Validation Script:** `scripts/validate_dataset.py`
- **Generator Seed:** `42` (`scripts/generate_dataset.py`)
- **Result:** **PASS** (11/11 checks passed)

## Executed Checks
- `[PASS] 300 Unique Players`: rows=300, unique_ids=300, unique_names=300
- `[PASS] Role Distribution`: actual={'Bowler': 105, 'Batter': 105, 'All-rounder': 75, 'Wicketkeeper': 15}
- `[PASS] 900 Player-Format Records (No Duplicate Composite PK)`: rows=900, duplicates=0
- `[PASS] 4,500 Recent Performance Records (No Duplicate PK)`: rows=4500, unique_match_id=4500, dup_triple=0
- `[PASS] 300 Fitness Records (No Duplicate PK)`: rows=300, unique_ids=300
- `[PASS] 24 Match Condition Scenarios (No Duplicate PK)`: rows=24, unique_ids=24
- `[PASS] Foreign Key Integrity (player_id)`: stats_fk=True, recent_fk=True, fitness_fk=True
- `[PASS] No Negative Statistics & Fitness Bounds [0, 100]`: neg_stats=0, neg_recent=0, out_of_bounds_fitness=0
- `[PASS] Batting Calculations & Boundary Constraints`: avg_match=True, sr_match=True, boundary_ok=True
- `[PASS] Bowling Calculations & Cricket Overs Notation`: overs_notation=True, econ_match=True, bowl_avg_match=True, bowl_sr_match=True
- `[PASS] Independent Missing-Value (NaN) Handling`: econ_nan_only_when_balls_0=True, b_avg_nan_only_when_wkts_0=True, b_sr_nan_only_when_wkts_0=True
