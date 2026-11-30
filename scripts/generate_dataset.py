import os
import numpy as np
import pandas as pd

SEED = 42


def generate_cricklytics_dataset(output_dir: str = None, seed: int = SEED) -> None:
    if output_dir is None:
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        output_dir = os.path.join(base_dir, "data")

    rng = np.random.default_rng(seed)
    os.makedirs(output_dir, exist_ok=True)

    # 1. GENERATE PLAYERS (300 fictional players)
    first_names = [
        "Aarav", "Vihaan", "Aditya", "Sai", "Arjun", "Reyansh", "Muhammad", "Rohan", "Krishna", "Ishaan",
        "Shaurya", "Atharva", "Advik", "Pranav", "Kabir", "Ananya", "Zoya", "Rishi", "Karan", "Dev",
        "Liam", "Noah", "Oliver", "Elijah", "James", "William", "Benjamin", "Lucas", "Henry", "Theodore",
        "Jack", "Levi", "Alexander", "Jackson", "Mateo", "Daniel", "Michael", "Mason", "Sebastian", "Ethan",
        "Logan", "Owen", "Samuel", "Jacob", "Asher", "Aiden", "John", "Joseph", "Wyatt", "David",
        "Leo", "Luke", "Julian", "Hudson", "Grayson", "Matthew", "Ezra", "Gabriel", "Carter", "Isaac",
        "Jayden", "Luca", "Anthony", "Dylan", "Lincoln", "Thomas", "Maverick", "Elias", "Josiah", "Charles",
        "Caleb", "Christopher", "Ezekiel", "Miles", "Jaxon", "Isaiah", "Andrew", "Joshua", "Nathan", "Nolan",
        "Adrian", "Cameron", "Santiago", "Eli", "Aaron", "Ryan", "Angel", "Cooper", "Waylon", "Easton",
        "Kai", "Christian", "Landon", "Colton", "Roman", "Axel", "Brooks", "Jonathan", "Robert", "Jameson",
        "Ian", "Everett", "Greyson", "Wesley", "Jeremiah", "Hunter", "Leonardo", "Jordan", "Jose", "Bennett",
        "Silas", "Nicholas", "Parker", "Beau", "Weston", "Austin", "Connor", "Carson", "Dominic", "Xavier",
        "Jaxson", "Jace", "Emmett", "Adam", "Declan", "Rowan", "Micah", "Kayden", "Gael", "River",
        "Ryder", "Kingston", "Damian", "Sawyer", "Luka", "Evan", "Vincent", "Legend", "Myles", "Harrison",
        "August", "Bryson", "Amir", "Giovanni", "Chase", "Diego", "Milo", "Jasper", "Walker", "Jason"
    ]

    last_names = [
        "Vance", "Sterling", "Mercer", "Thorne", "Kensington", "Vargas", "Harrington", "Sinclair", "Blackwood", "Caldwell",
        "Pendleton", "Whitaker", "Holloway", "Garrison", "Callahan", "Bramwell", "Cromwell", "Gallagher", "Donovan", "Kavanagh",
        "Pritchard", "Llewellyn", "Davenport", "Beaumont", "Montague", "Ainsworth", "Ashford", "Bainbridge", "Carlisle", "Fairfax",
        "Kulkarni", "Deshmukh", "Chatterjee", "Subramanian", "Ranganathan", "Bhattacharya", "Malhotra", "Sengupta", "Natarajan", "Venkatesh",
        "Krishnamurthy", "Choudhury", "Mahajan", "Joshi", "Rao", "Reddy", "Nair", "Menon", "Pillai", "Iyer",
        "Fernando", "Perera", "Jayasuriya", "Silva", "Mendis", "DeSilva", "Bandara", "Karunaratne", "Wickramasinghe", "Dissanayake",
        "Alvarez", "Castillo", "Mendoza", "Ortiz", "Delgado", "Rios", "Salazar", "Navarro", "Guerrero", "Estrada",
        "Lindqvist", "Sorensen", "Kowalski", "Novak", "Horvat", "Petrovic", "Babic", "Vukovic", "Markovic", "Nikolic",
        "Okafor", "Mensah", "Boateng", "Diallo", "Toure", "Traore", "Kamara", "Ndiaye", "Kone", "Cisse",
        "Takahashi", "Watanabe", "Ito", "Yamamoto", "Nakamura", "Kobayashi", "Kato", "Yoshida", "Yamada", "Sasaki"
    ]

    all_possible_names = [f"{fn} {ln}" for fn in first_names for ln in last_names]
    rng.shuffle(all_possible_names)
    selected_names = all_possible_names[:300]

    roles = (
        ["Batter"] * 105 +
        ["Bowler"] * 105 +
        ["All-rounder"] * 75 +
        ["Wicketkeeper"] * 15
    )
    rng.shuffle(roles)

    teams = [f"TEAM_{i:02d}" for i in range(1, 13)]

    players_data = []
    latent_abilities = {}

    for idx in range(300):
        player_id = f"PLR_{idx+1:04d}"
        name = selected_names[idx]
        role = roles[idx]
        age = int(rng.integers(18, 40))
        max_exp = max(1, age - 17)
        exp_years = int(rng.integers(1, max_exp + 1))
        batting_style = rng.choice(["Right-handed", "Left-handed"], p=[0.72, 0.28])
        team_id = rng.choice(teams)

        consistency = np.clip(rng.normal(0.55, 0.15), 0.15, 0.95)
        aggression = np.clip(rng.normal(0.50, 0.18), 0.10, 0.95)
        spin_play = np.clip(rng.normal(0.55, 0.18), 0.10, 0.95)
        pace_play = np.clip(rng.normal(0.55, 0.18), 0.10, 0.95)
        fielding = np.clip(rng.normal(0.60, 0.16), 0.20, 0.98)

        if role == "Batter":
            bat_ability = np.clip(rng.normal(0.75, 0.12), 0.45, 0.98)
            bowl_ability = np.clip(rng.normal(0.15, 0.10), 0.01, 0.45)
            bowling_style = rng.choice(["None", "Spin", "Medium pace"], p=[0.65, 0.20, 0.15])
            if aggression > 0.65:
                player_type = rng.choice(["Aggressive opener", "Finisher"])
            elif consistency > 0.65:
                player_type = "Anchor batter"
            else:
                player_type = "Middle-order batter"

            if player_type == "Aggressive opener":
                bat_pos = int(rng.choice([1, 2]))
            elif player_type == "Anchor batter":
                bat_pos = int(rng.choice([2, 3, 4]))
            elif player_type == "Middle-order batter":
                bat_pos = int(rng.choice([3, 4, 5]))
            else:
                bat_pos = int(rng.choice([5, 6]))

        elif role == "Bowler":
            bat_ability = np.clip(rng.normal(0.22, 0.11), 0.05, 0.50)
            bowl_ability = np.clip(rng.normal(0.76, 0.12), 0.48, 0.98)
            bowling_style = rng.choice(["Pace", "Spin", "Medium pace"], p=[0.45, 0.35, 0.20])
            if bowling_style == "Pace":
                player_type = rng.choice(["Pace bowler", "Swing bowler"], p=[0.6, 0.4])
            elif bowling_style == "Medium pace":
                player_type = "Swing bowler"
            else:
                player_type = "Spin bowler"
            bat_pos = int(rng.choice([8, 9, 10, 11], p=[0.2, 0.3, 0.3, 0.2]))

        elif role == "All-rounder":
            sub_type = rng.choice(["Batting all-rounder", "Bowling all-rounder", "Defensive all-rounder"], p=[0.4, 0.4, 0.2])
            player_type = sub_type
            if sub_type == "Batting all-rounder":
                bat_ability = np.clip(rng.normal(0.66, 0.10), 0.45, 0.88)
                bowl_ability = np.clip(rng.normal(0.55, 0.10), 0.35, 0.78)
                bat_pos = int(rng.choice([5, 6, 7]))
            elif sub_type == "Bowling all-rounder":
                bat_ability = np.clip(rng.normal(0.52, 0.10), 0.35, 0.75)
                bowl_ability = np.clip(rng.normal(0.68, 0.10), 0.48, 0.88)
                bat_pos = int(rng.choice([7, 8]))
            else:
                bat_ability = np.clip(rng.normal(0.58, 0.09), 0.40, 0.78)
                bowl_ability = np.clip(rng.normal(0.60, 0.09), 0.40, 0.80)
                bat_pos = int(rng.choice([6, 7, 8]))
            bowling_style = rng.choice(["Medium pace", "Spin", "Pace"], p=[0.45, 0.35, 0.20])

        else:
            bat_ability = np.clip(rng.normal(0.68, 0.12), 0.42, 0.92)
            bowl_ability = 0.0
            bowling_style = "None"
            player_type = "Wicketkeeper-batter"
            bat_pos = int(rng.choice([1, 4, 5, 6, 7], p=[0.2, 0.2, 0.25, 0.25, 0.1]))
            fielding = np.clip(rng.normal(0.78, 0.10), 0.55, 0.98)

        t20_aff = np.clip(rng.normal(1.0, 0.12), 0.75, 1.25)
        odi_aff = np.clip(rng.normal(1.0, 0.10), 0.80, 1.20)
        test_aff = np.clip(rng.normal(1.0, 0.14), 0.70, 1.30)

        latent_abilities[player_id] = {
            "bat_ability": bat_ability,
            "bowl_ability": bowl_ability,
            "consistency": consistency,
            "aggression": aggression,
            "spin_play": spin_play,
            "pace_play": pace_play,
            "fielding": fielding,
            "t20_aff": t20_aff,
            "odi_aff": odi_aff,
            "test_aff": test_aff,
            "role": role,
            "bowling_style": bowling_style,
            "exp_years": exp_years
        }

        players_data.append({
            "player_id": player_id,
            "player_name": name,
            "age": age,
            "primary_role": role,
            "batting_style": batting_style,
            "bowling_style": bowling_style,
            "experience_years": exp_years,
            "batting_position": bat_pos,
            "player_type": player_type,
            "team_id": team_id
        })

    df_players = pd.DataFrame(players_data)

    # 2. GENERATE PLAYER FORMAT STATS (900 rows)
    formats = ["T20", "ODI", "Test"]
    format_stats_data = []

    for _, p_row in df_players.iterrows():
        pid = p_row["player_id"]
        lat = latent_abilities[pid]
        role = lat["role"]
        exp = lat["exp_years"]

        for fmt in formats:
            aff = lat[f"{fmt.lower()}_aff"]

            if fmt == "T20":
                matches = int(np.clip(rng.poisson(exp * 11 * aff) + rng.integers(3, 15), 5, 220))
            elif fmt == "ODI":
                matches = int(np.clip(rng.poisson(exp * 8 * aff) + rng.integers(2, 12), 3, 180))
            else:
                matches = int(np.clip(rng.poisson(exp * 5 * aff) + rng.integers(1, 10), 1, 120))

            if fmt == "Test":
                max_inn = matches * 2
                if role in ["Batter", "Wicketkeeper"]:
                    innings = int(np.clip(round(max_inn * rng.uniform(0.88, 0.98)), 1, max_inn))
                elif role == "All-rounder":
                    innings = int(np.clip(round(max_inn * rng.uniform(0.75, 0.92)), 1, max_inn))
                else:
                    innings = int(np.clip(round(max_inn * rng.uniform(0.55, 0.80)), 1, max_inn))
            else:
                if role in ["Batter", "Wicketkeeper"]:
                    innings = int(np.clip(round(matches * rng.uniform(0.85, 0.98)), 1, matches))
                elif role == "All-rounder":
                    innings = int(np.clip(round(matches * rng.uniform(0.65, 0.88)), 1, matches))
                else:
                    innings = int(np.clip(round(matches * rng.uniform(0.25, 0.55)), 1, matches))

            if role in ["Batter", "Wicketkeeper"]:
                no_rate = rng.uniform(0.08, 0.22)
            elif role == "All-rounder":
                no_rate = rng.uniform(0.15, 0.30)
            else:
                no_rate = rng.uniform(0.25, 0.45)

            not_outs = int(min(innings - 1, round(innings * no_rate))) if innings > 1 else 0
            dismissals = innings - not_outs

            eff_bat = lat["bat_ability"] * aff
            if fmt == "T20":
                target_avg = 12 + eff_bat * 34 + rng.normal(0, 2.5)
                target_sr = 100 + eff_bat * 35 + lat["aggression"] * 35 + rng.normal(0, 5.0)
            elif fmt == "ODI":
                target_avg = 14 + eff_bat * 42 + rng.normal(0, 3.0)
                target_sr = 65 + eff_bat * 25 + lat["aggression"] * 22 + rng.normal(0, 4.0)
            else:
                target_avg = 12 + eff_bat * 46 + rng.normal(0, 3.5)
                target_sr = 35 + eff_bat * 18 + lat["aggression"] * 18 + rng.normal(0, 3.0)

            target_avg = max(4.0, target_avg)
            target_sr = max(25.0, target_sr)

            runs = int(max(1, round(target_avg * dismissals)))
            balls_faced = int(max(runs if fmt == "T20" and target_sr > 100 else 1, round((runs / target_sr) * 100)))
            if balls_faced <= 0:
                balls_faced = 1

            bat_avg = round(runs / dismissals, 2)
            bat_sr = round((runs / balls_faced) * 100, 2)

            if fmt == "T20":
                four_pct = np.clip(0.32 + lat["aggression"] * 0.18 + rng.normal(0, 0.03), 0.15, 0.60)
                six_pct = np.clip(0.10 + lat["aggression"] * 0.22 + rng.normal(0, 0.03), 0.02, 0.45)
            elif fmt == "ODI":
                four_pct = np.clip(0.35 + lat["aggression"] * 0.15 + rng.normal(0, 0.03), 0.18, 0.58)
                six_pct = np.clip(0.05 + lat["aggression"] * 0.14 + rng.normal(0, 0.02), 0.01, 0.30)
            else:
                four_pct = np.clip(0.40 + lat["aggression"] * 0.12 + rng.normal(0, 0.03), 0.20, 0.62)
                six_pct = np.clip(0.02 + lat["aggression"] * 0.08 + rng.normal(0, 0.015), 0.00, 0.18)

            fours = int(round((runs * four_pct) / 4))
            sixes = int(round((runs * six_pct) / 6))
            while (fours * 4 + sixes * 6) > runs:
                if sixes > 0:
                    sixes -= 1
                elif fours > 0:
                    fours -= 1
                else:
                    break

            avg_per_inn = runs / innings
            hs_mult = rng.uniform(2.2, 4.2) if role in ["Batter", "Wicketkeeper", "All-rounder"] else rng.uniform(1.8, 3.2)
            highest_score = int(min(runs, max(int(np.ceil(avg_per_inn)), round(avg_per_inn * hs_mult))))
            if fmt == "T20":
                highest_score = min(highest_score, 175)
            elif fmt == "ODI":
                highest_score = min(highest_score, 264)
            else:
                highest_score = min(highest_score, 350)

            if lat["bowling_style"] == "None" or role == "Wicketkeeper":
                bowl_innings = 0
                total_balls_bowled = 0
                overs_formatted = 0.0
                runs_conceded = 0
                wickets = 0
                bowl_avg = np.nan
                econ_rate = np.nan
                bowl_sr = np.nan
                best_bowling = None
            else:
                if role == "Bowler":
                    bowl_prob = rng.uniform(0.88, 0.99)
                elif role == "All-rounder":
                    bowl_prob = rng.uniform(0.65, 0.92)
                else:
                    bowl_prob = rng.uniform(0.10, 0.30)

                max_b_inn = matches * 2 if fmt == "Test" else matches
                bowl_innings = int(round(max_b_inn * bowl_prob))
                if bowl_innings == 0 and bowl_prob > 0.05:
                    bowl_innings = 1

                if bowl_innings == 0:
                    total_balls_bowled = 0
                    overs_formatted = 0.0
                    runs_conceded = 0
                    wickets = 0
                    bowl_avg = np.nan
                    econ_rate = np.nan
                    bowl_sr = np.nan
                    best_bowling = None
                else:
                    eff_bowl = lat["bowl_ability"] * aff
                    if fmt == "T20":
                        avg_balls_per_inn = rng.uniform(16, 23.5) if role == "Bowler" else (rng.uniform(10, 18) if role == "All-rounder" else rng.uniform(6, 12))
                        target_econ = 10.5 - eff_bowl * 3.8 + rng.normal(0, 0.45)
                        target_bsr = 34 - eff_bowl * 17 + rng.normal(0, 2.0)
                    elif fmt == "ODI":
                        avg_balls_per_inn = rng.uniform(42, 57) if role == "Bowler" else (rng.uniform(24, 45) if role == "All-rounder" else rng.uniform(12, 24))
                        target_econ = 7.2 - eff_bowl * 2.6 + rng.normal(0, 0.35)
                        target_bsr = 58 - eff_bowl * 28 + rng.normal(0, 3.0)
                    else:
                        avg_balls_per_inn = rng.uniform(85, 135) if role == "Bowler" else (rng.uniform(45, 90) if role == "All-rounder" else rng.uniform(18, 42))
                        target_econ = 4.2 - eff_bowl * 1.4 + rng.normal(0, 0.25)
                        target_bsr = 95 - eff_bowl * 45 + rng.normal(0, 5.0)

                    target_econ = max(2.0, target_econ)
                    target_bsr = max(12.0, target_bsr)

                    total_balls_bowled = int(max(6, round(bowl_innings * avg_balls_per_inn)))
                    complete_overs = total_balls_bowled // 6
                    rem_balls = total_balls_bowled % 6
                    overs_formatted = float(f"{complete_overs}.{rem_balls}")

                    exact_overs = total_balls_bowled / 6.0
                    runs_conceded = int(max(1, round(exact_overs * target_econ)))
                    wickets = max(0, int(round(total_balls_bowled / target_bsr)))

                    econ_rate = round(runs_conceded / exact_overs, 2)
                    if wickets > 0:
                        bowl_avg = round(runs_conceded / wickets, 2)
                        bowl_sr = round(total_balls_bowled / wickets, 2)
                        max_w = min(wickets, 7 if fmt == "Test" else (6 if fmt == "ODI" else 5))
                        best_w = int(np.clip(round(rng.uniform(1, max_w)), 1, max_w))
                        best_r = int(np.clip(round(best_w * rng.uniform(4.5, 11.0)), best_w * 2, runs_conceded))
                        best_bowling = f"{best_w}/{best_r}"
                    else:
                        bowl_avg = np.nan
                        bowl_sr = np.nan
                        best_bowling = f"0/{int(min(runs_conceded, rng.integers(8, 25)))}"

            format_stats_data.append({
                "player_id": pid,
                "format": fmt,
                "matches": matches,
                "innings": innings,
                "not_outs": not_outs,
                "runs": runs,
                "balls_faced": balls_faced,
                "fours": fours,
                "sixes": sixes,
                "batting_average": bat_avg,
                "batting_strike_rate": bat_sr,
                "highest_score": highest_score,
                "bowling_innings": bowl_innings,
                "total_balls_bowled": total_balls_bowled,
                "overs_bowled": overs_formatted,
                "runs_conceded": runs_conceded,
                "wickets": wickets,
                "bowling_average": bowl_avg,
                "economy_rate": econ_rate,
                "bowling_strike_rate": bowl_sr,
                "best_bowling_figures": best_bowling
            })

    df_format_stats = pd.DataFrame(format_stats_data)

    # 3. GENERATE RECENT PERFORMANCES (4,500 independent player-level simulated match logs)
    recent_perf_data = []
    stats_lookup = df_format_stats.set_index(["player_id", "format"]).to_dict("index")

    for _, p_row in df_players.iterrows():
        pid = p_row["player_id"]
        lat = latent_abilities[pid]
        role = lat["role"]
        form_factor = np.clip(rng.normal(1.0, 0.22), 0.55, 1.50)

        for fmt in formats:
            c_stats = stats_lookup[(pid, fmt)]
            career_avg = c_stats["batting_average"]
            career_sr = c_stats["batting_strike_rate"]
            career_econ = c_stats["economy_rate"] if pd.notna(c_stats["economy_rate"]) else 7.5
            career_bsr = c_stats["bowling_strike_rate"] if pd.notna(c_stats["bowling_strike_rate"]) else 36.0
            does_bowl = c_stats["bowling_innings"] > 0

            for m_num in range(1, 6):
                match_id = f"REC_{fmt}_{m_num:02d}_{pid}"
                sigma = 0.65 - 0.35 * lat["consistency"]
                perf_shock = rng.lognormal(mean=0.0, sigma=sigma)

                event_roll = rng.random()
                if event_roll < 0.12:
                    perf_shock *= rng.uniform(0.05, 0.35)
                elif event_roll > 0.90:
                    perf_shock *= rng.uniform(1.6, 2.3)

                exp_runs = career_avg * form_factor * perf_shock
                bat_runs = int(max(0, round(exp_runs)))
                if fmt == "T20":
                    bat_runs = min(bat_runs, 135)
                elif fmt == "ODI":
                    bat_runs = min(bat_runs, 195)
                else:
                    bat_runs = min(bat_runs, 240)

                match_sr = career_sr * rng.uniform(0.80, 1.25)
                if bat_runs == 0:
                    balls_f = int(rng.integers(1, 8))
                    dismissal = "Out"
                else:
                    balls_f = int(max(1, round((bat_runs / match_sr) * 100)))
                    dismissal = rng.choice(["Out", "Not Out"], p=[0.82, 0.18])

                if not does_bowl:
                    balls_b = 0
                    runs_conc = 0
                    wkts = 0
                else:
                    if fmt == "T20":
                        balls_b = int(rng.choice([12, 18, 24], p=[0.2, 0.3, 0.5])) if role in ["Bowler", "All-rounder"] else int(rng.choice([0, 6, 12], p=[0.5, 0.3, 0.2]))
                    elif fmt == "ODI":
                        balls_b = int(rng.choice([36, 48, 54, 60], p=[0.15, 0.25, 0.25, 0.35])) if role in ["Bowler", "All-rounder"] else int(rng.choice([0, 12, 24], p=[0.6, 0.25, 0.15]))
                    else:
                        balls_b = int(rng.integers(48, 132)) if role in ["Bowler", "All-rounder"] else int(rng.choice([0, 18, 36], p=[0.6, 0.25, 0.15]))

                    if balls_b > 0:
                        bowl_shock = rng.normal(1.0, 0.22) / form_factor
                        match_econ = np.clip(career_econ * bowl_shock, 1.5, 16.0)
                        runs_conc = int(max(0, round((balls_b / 6.0) * match_econ)))
                        exp_wkts = (balls_b / career_bsr) * form_factor * rng.uniform(0.4, 1.8)
                        wkts = int(np.clip(rng.poisson(max(0.1, exp_wkts)), 0, 7))
                    else:
                        runs_conc = 0
                        wkts = 0

                catches = int(rng.poisson(0.45 * lat["fielding"] * (2.5 if role == "Wicketkeeper" else 1.0)))
                stumpings = int(rng.poisson(0.25 * lat["fielding"])) if role == "Wicketkeeper" else 0

                bat_pts = min(55.0, (bat_runs * (0.85 if fmt == "T20" else (0.55 if fmt == "ODI" else 0.40))) + (max(0, (bat_runs / max(1, balls_f) * 100 - 100) * 0.1) if fmt == "T20" else 0))
                bowl_pts = min(55.0, wkts * 16.0 + (max(0, (career_econ - (runs_conc / max(1, balls_b / 6.0))) * 3.0) if balls_b > 0 else 0))
                field_pts = min(20.0, catches * 5.0 + stumpings * 7.0)
                match_score = round(float(np.clip(bat_pts + bowl_pts + field_pts, 0.0, 100.0)), 2)

                recent_perf_data.append({
                    "player_id": pid,
                    "match_id": match_id,
                    "format": fmt,
                    "match_number": m_num,
                    "batting_runs": bat_runs,
                    "balls_faced": balls_f,
                    "batting_dismissal": dismissal,
                    "wickets": wkts,
                    "runs_conceded": runs_conc,
                    "balls_bowled": balls_b,
                    "catches": catches,
                    "stumpings": stumpings,
                    "match_performance_score": match_score
                })

    df_recent = pd.DataFrame(recent_perf_data)

    # 4. GENERATE FITNESS AND READINESS (300 rows)
    fitness_data = []
    for _, p_row in df_players.iterrows():
        pid = p_row["player_id"]
        age = p_row["age"]
        role = p_row["primary_role"]

        age_penalty = max(0, (age - 28) * 1.1)
        role_load = 5.0 if role in ["Bowler", "All-rounder"] else 0.0

        stamina = round(float(np.clip(rng.normal(82 - age_penalty * 0.6, 10), 40, 100)), 1)
        mobility = round(float(np.clip(rng.normal(84 - age_penalty * 0.7, 9), 42, 100)), 1)
        recovery = round(float(np.clip(rng.normal(80 - age_penalty * 0.8 - role_load * 0.5, 11), 35, 100)), 1)
        workload_readiness = round(float(np.clip(0.35 * stamina + 0.30 * mobility + 0.35 * recovery + rng.normal(0, 4), 30, 100)), 1)

        if workload_readiness >= 78:
            workload_level = rng.choice(["Low", "Moderate"], p=[0.45, 0.55])
        elif workload_readiness >= 58:
            workload_level = rng.choice(["Moderate", "High"], p=[0.65, 0.35])
        else:
            workload_level = rng.choice(["High", "Very High"], p=[0.60, 0.40])

        if workload_readiness < 50:
            avail = rng.choice(["Available", "Doubtful", "Unavailable"], p=[0.15, 0.45, 0.40])
        elif workload_readiness < 68:
            avail = rng.choice(["Available", "Doubtful", "Unavailable"], p=[0.65, 0.28, 0.07])
        else:
            avail = rng.choice(["Available", "Doubtful", "Unavailable"], p=[0.93, 0.05, 0.02])

        fitness_data.append({
            "player_id": pid,
            "stamina_score": stamina,
            "mobility_score": mobility,
            "workload_readiness": workload_readiness,
            "recovery_score": recovery,
            "availability_status": avail,
            "workload_level": workload_level
        })

    df_fitness = pd.DataFrame(fitness_data)

    # 5. GENERATE MATCH CONDITIONS (24 scenarios)
    venue_types = ["Subcontinent", "SENA (Seam/Bounce)", "Island/Coastal", "High-Altitude/Dry"]
    pitch_types = ["Dry dusty", "Green top", "Hard true", "Slow worn", "Balanced turf"]
    pitch_conditions = ["Spin-friendly", "Seam-friendly", "Flat batting pitch", "Slow pitch", "Balanced pitch"]
    weathers = ["Clear & Sunny", "Overcast & Humid", "Hot & Dry", "Cool & Breezy", "Dew Expected (Evening)"]
    opponent_styles = ["Spin-heavy", "Pace-heavy", "Balanced", "Batting-heavy"]
    importances = ["Bilateral Series", "Tournament Group Stage", "Knockout / Quarter-Final", "Semi-Final", "Championship Final"]

    conditions_data = []
    for i in range(1, 25):
        fmt = formats[(i - 1) % 3]
        p_cond = pitch_conditions[(i - 1) % len(pitch_conditions)]

        if p_cond == "Spin-friendly":
            p_type = "Dry dusty"
            v_type = rng.choice(["Subcontinent", "Island/Coastal"])
        elif p_cond == "Seam-friendly":
            p_type = "Green top"
            v_type = "SENA (Seam/Bounce)"
        elif p_cond == "Flat batting pitch":
            p_type = "Hard true"
            v_type = rng.choice(["Subcontinent", "High-Altitude/Dry", "SENA (Seam/Bounce)"])
        elif p_cond == "Slow pitch":
            p_type = "Slow worn"
            v_type = rng.choice(["Subcontinent", "Island/Coastal"])
        else:
            p_type = "Balanced turf"
            v_type = rng.choice(venue_types)

        conditions_data.append({
            "match_id": f"MCH_{i:03d}",
            "format": fmt,
            "venue_type": v_type,
            "pitch_type": p_type,
            "pitch_condition": p_cond,
            "expected_weather": rng.choice(weathers),
            "opponent_style": rng.choice(opponent_styles),
            "match_importance": rng.choice(importances)
        })

    df_conditions = pd.DataFrame(conditions_data)

    df_players.to_csv(os.path.join(output_dir, "players.csv"), index=False)
    df_format_stats.to_csv(os.path.join(output_dir, "player_format_stats.csv"), index=False)
    df_recent.to_csv(os.path.join(output_dir, "recent_performances.csv"), index=False)
    df_fitness.to_csv(os.path.join(output_dir, "player_fitness.csv"), index=False)
    df_conditions.to_csv(os.path.join(output_dir, "match_conditions.csv"), index=False)


if __name__ == "__main__":
    generate_cricklytics_dataset()
    print("Generated Cricklytics dataset in data/ with SEED = 42.")
