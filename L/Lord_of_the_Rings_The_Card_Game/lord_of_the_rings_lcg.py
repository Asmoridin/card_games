import csv
from collections import Counter, defaultdict
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent / "Data"

# ==========================================
# 1. CANONICAL REFERENCE DATA
# ==========================================

CYCLE_ORDER = {
    "Core Set": 1,
    "Shadows of Mirkwood": 2,
    "Khazad-dum": 3,
    "Dwarrowdelf": 4,
}

SCENARIOS = {
    "Passage Through Mirkwood": "Core Set",
    "Journey Along the Anduin": "Core Set",
    "Escape from Dol Guldur": "Core Set",
    "The Hunt for Gollum": "Shadows of Mirkwood",
    "Conflict at the Carrock": "Shadows of Mirkwood",
    "A Journey to Rhosgobel": "Shadows of Mirkwood",
    "The Hills of Emyn Muil": "Shadows of Mirkwood",
    "The Dead Marshes": "Shadows of Mirkwood",
    "Return to Mirkwood": "Shadows of Mirkwood",
    "Into the Pit": "Khazad-dum",
    "The Seventh Level": "Khazad-dum",
    "Flight from Moria": "Khazad-dum",
}

VALID_HEROES = {
    "Aragorn (Ld)", "Theodred", "Gloin", "Gimli", "Legolas", "Thalin",
    "Eowyn (Sp)", "Eleanor", "Dunhere", "Denethor", "Glorfindel (Lo)",
    "Beravor", "Bilbo Baggins", "Frodo Baggins", "Prince Imrahil",
    "Brand son of Bain", "Boromir (Ta)", "Elrond", "Glorfindel (Sp)"
}

# Map sorted hero tuples -> (Archetype Name, Card Pool Era)
ARCHETYPE_MAP = {
    ("Eleanor", "Eowyn (Sp)", "Theodred"): ("Core Quest & Leadership", "Core Set"),
    ("Frodo Baggins", "Prince Imrahil", "Theodred"): ("Gondor/Hobbit Valour", "Shadows of Mirkwood"),
    ("Beravor", "Boromir (Ta)", "Legolas"): ("Tactics Combat & Draw", "Shadows of Mirkwood"),
    ("Elrond", "Eowyn (Sp)", "Glorfindel (Sp)"): ("Vilya & Spirit Power", "Dwarrowdelf"),
    ("Bilbo Baggins", "Brand son of Bain", "Denethor"): ("Lore/Tactics Support", "Shadows of Mirkwood"),
}


# ==========================================
# 2. DATA LINTER & PARSER
# ==========================================

def parse_and_lint(filepath):
    errors = []
    clean_games = []

    with open(filepath, mode="r", encoding="utf-8") as f:
        reader = csv.reader(f, delimiter=";")
        for line_num, row in enumerate(reader, start=1):
            if not row:
                continue
            if len(row) != 4:
                errors.append(f"Line {line_num}: Expected 4 columns, got {len(row)} -> {row}")
                continue

            quest, p1_raw, p2_raw, result = [col.strip() for col in row]

            # Validate Scenario
            if quest not in SCENARIOS:
                errors.append(f"Line {line_num}: Unknown scenario '{quest}'")

            # Validate Player 1 Heroes (Strict '/' separator)
            p1_heroes = tuple(sorted(h.strip() for h in p1_raw.split("/")))
            if len(p1_heroes) != 3:
                errors.append(f"Line {line_num}: P1 must have 3 heroes separated by '/' -> '{p1_raw}'")
            for h in p1_heroes:
                if h not in VALID_HEROES:
                    errors.append(f"Line {line_num}: Unknown P1 hero '{h}'")

            # Validate Player 1 Archetype
            if len(p1_heroes) == 3 and all(h in VALID_HEROES for h in p1_heroes):
                if p1_heroes not in ARCHETYPE_MAP:
                    errors.append(f"Line {line_num}: Unmapped archetype for P1 lineup {p1_heroes}")

            # Validate Player 2 (Either 2nd solo hand with '/' or Co-op partner name)
            is_two_handed = "/" in p2_raw
            p2_heroes = ()
            if is_two_handed:
                p2_heroes = tuple(sorted(h.strip() for h in p2_raw.split("/")))
                if len(p2_heroes) != 3:
                    errors.append(f"Line {line_num}: P2 solo deck must have 3 heroes -> '{p2_raw}'")
                for h in p2_heroes:
                    if h not in VALID_HEROES:
                        errors.append(f"Line {line_num}: Unknown P2 hero '{h}'")
                
                # Validate Player 2 Archetype
                if len(p2_heroes) == 3 and all(h in VALID_HEROES for h in p2_heroes):
                    if p2_heroes not in ARCHETYPE_MAP:
                        errors.append(f"Line {line_num}: Unmapped archetype for P2 lineup {p2_heroes}")

            # Validate Score
            if result != "L" and not result.isdigit():
                errors.append(f"Line {line_num}: Invalid score '{result}' (must be integer or 'L')")

            if not errors:
                clean_games.append({
                    "quest": quest,
                    "cycle": SCENARIOS.get(quest),
                    "p1_heroes": p1_heroes,
                    "archetype": ARCHETYPE_MAP.get(p1_heroes),
                    "is_two_handed": is_two_handed,
                    "p2_info": p2_heroes if is_two_handed else p2_raw,
                    "p2_archetype": ARCHETYPE_MAP.get(p2_heroes) if is_two_handed else None,
                    "won": result != "L",
                    "score": int(result) if result.isdigit() else None
                })

    if errors:
        print("=== DATA LINTER ERRORS FOUND (Fix before generating stats) ===")
        for err in errors:
            print(err)
        return None

    return clean_games


# ==========================================
# 3. STAT AGGREGATION & REPORTING
# ==========================================

def generate_stats(clean_games):
    if not clean_games:
        print("No valid games to analyze.")
        return

    hero_plays = Counter()
    hero_wins = Counter()
    
    scenario_stats = defaultdict(lambda: {"plays": 0, "wins": 0, "scores": []})
    archetype_stats = defaultdict(lambda: {"plays": 0, "wins": 0, "era_legal_wins": 0})
    mode_stats = defaultdict(lambda: {"plays": 0, "wins": 0})
    pairing_stats = defaultdict(lambda: {"plays": 0, "wins": 0, "scores": []})

    for game in clean_games:
        quest = game["quest"]
        quest_cycle_num = CYCLE_ORDER[game["cycle"]]
        won = game["won"]
        score = game["score"]
        
        # 1. Mode Breakdown (Two-Handed Solo vs. Co-op)
        mode = "Two-Handed Solo" if game["is_two_handed"] else f"Co-op ({game['p2_info']})"
        mode_stats[mode]["plays"] += 1
        if won:
            mode_stats[mode]["wins"] += 1

        # 2. Scenario Performance
        scenario_stats[quest]["plays"] += 1
        if won:
            scenario_stats[quest]["wins"] += 1
            if score is not None:
                scenario_stats[quest]["scores"].append(score)

        # 3. Hero Usage (Counts P1 heroes, plus P2 heroes if playing Two-Handed Solo)
        heroes_used = list(game["p1_heroes"])
        if game["is_two_handed"]:
            heroes_used.extend(game["p2_info"])

        for hero in heroes_used:
            hero_plays[hero] += 1
            if won:
                hero_wins[hero] += 1

        # 4. Individual Archetype & Progression Era Tracking
        decks_in_game = [game["archetype"]]
        if game["is_two_handed"] and game["p2_archetype"]:
            decks_in_game.append(game["p2_archetype"])

        for arch_name, deck_era in decks_in_game:
            arch_key = f"{arch_name} [{deck_era}]"
            deck_cycle_num = CYCLE_ORDER[deck_era]
            
            archetype_stats[arch_key]["plays"] += 1
            if won:
                archetype_stats[arch_key]["wins"] += 1
                if deck_cycle_num <= quest_cycle_num:
                    archetype_stats[arch_key]["era_legal_wins"] += 1

        # 5. Two-Handed Deck Pairing Tracking
        if game["is_two_handed"] and game["archetype"] and game["p2_archetype"]:
            arch1_name, arch1_era = game["archetype"]
            arch2_name, arch2_era = game["p2_archetype"]
            
            label1 = f"{arch1_name} [{arch1_era}]"
            label2 = f"{arch2_name} [{arch2_era}]"
            pair_key = " + ".join(sorted([label1, label2]))
            
            pairing_stats[pair_key]["plays"] += 1
            if won:
                pairing_stats[pair_key]["wins"] += 1
                if score is not None:
                    pairing_stats[pair_key]["scores"].append(score)

    # --- PRINT REPORTS ---

    print("\n=== 1. SCENARIO LEADERBOARD ===")
    for quest, data in scenario_stats.items():
        win_rate = (data["wins"] / data["plays"]) * 100
        best_score = min(data["scores"]) if data["scores"] else "N/A"
        avg_score = round(sum(data["scores"]) / len(data["scores"]), 1) if data["scores"] else "N/A"
        print(f"{quest:<28} | Record: {data['wins']}-{data['plays'] - data['wins']} ({win_rate:>5.1f}%) | Best: {str(best_score):<4} | Avg Win: {avg_score}")

    print("\n=== 2. HERO USAGE & WIN RATES ===")
    for hero, plays in hero_plays.most_common():
        win_rate = (hero_wins[hero] / plays) * 100
        print(f"{hero:<20} | Plays: {plays:<3} | Wins: {hero_wins[hero]:<3} ({win_rate:>5.1f}%)")

    print("\n=== 3. BENCHWARMERS (0 PLAYS) ===")
    benchwarmers = sorted(VALID_HEROES - set(hero_plays.keys()))
    print(", ".join(benchwarmers) if benchwarmers else "None! Every hero has been played.")

    print("\n=== 4. INDIVIDUAL ARCHETYPE & PROGRESSION PERFORMANCE ===")
    for arch, data in archetype_stats.items():
        win_rate = (data["wins"] / data["plays"]) * 100
        print(f"{arch:<42} | Record: {data['wins']}-{data['plays'] - data['wins']} ({win_rate:>5.1f}%) | Era-Appropriate Wins: {data['era_legal_wins']}")

    print("\n=== 5. PLAY MODE SPLIT ===")
    for mode, data in mode_stats.items():
        win_rate = (data["wins"] / data["plays"]) * 100
        print(f"{mode:<25} | Record: {data['wins']}-{data['plays'] - data['wins']} ({win_rate:>5.1f}%)")

    print("\n=== 6. TWO-HANDED ARCHETYPE PAIRINGS ===")
    if not pairing_stats:
        print("No two-handed solo games logged yet.")
    else:
        sorted_pairings = sorted(
            pairing_stats.items(),
            key=lambda item: (item[1]["wins"] / item[1]["plays"], item[1]["plays"]),
            reverse=True
        )
        for pair, data in sorted_pairings:
            win_rate = (data["wins"] / data["plays"]) * 100
            best_score = min(data["scores"]) if data["scores"] else "N/A"
            avg_score = round(sum(data["scores"]) / len(data["scores"]), 1) if data["scores"] else "N/A"
            print(f"{pair}")
            print(f"   Record: {data['wins']}-{data['plays'] - data['wins']} ({win_rate:>5.1f}%) | Best Score: {best_score} | Avg Win Score: {avg_score}")

if __name__ == "__main__":
    games = parse_and_lint(DATA_DIR / "Quest Results.txt")
    if games:
        generate_stats(games)
