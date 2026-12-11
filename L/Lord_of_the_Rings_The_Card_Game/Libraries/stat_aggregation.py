from collections import Counter, defaultdict

def generate_stats(clean_games):
    if not clean_games:
        print("No valid games to analyze.")
        return

    # Trackers
    hero_plays = Counter()
    hero_wins = Counter()
    
    scenario_stats = defaultdict(lambda: {"plays": 0, "wins": 0, "scores": []})
    archetype_stats = defaultdict(lambda: {"plays": 0, "wins": 0, "era_legal_wins": 0})
    mode_stats = defaultdict(lambda: {"plays": 0, "wins": 0})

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

        # 4. Archetype & Progression Era Tracking
        arch_name, deck_era = game["archetype"]
        arch_key = f"{arch_name} [{deck_era}]"
        deck_cycle_num = CYCLE_ORDER[deck_era]
        
        archetype_stats[arch_key]["plays"] += 1
        if won:
            archetype_stats[arch_key]["wins"] += 1
            if deck_cycle_num <= quest_cycle_num:
                archetype_stats[arch_key]["era_legal_wins"] += 1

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

    print("\n=== 4. ARCHETYPE & PROGRESSION PERFORMANCE ===")
    for arch, data in archetype_stats.items():
        win_rate = (data["wins"] / data["plays"]) * 100
        print(f"{arch:<38} | Record: {data['wins']}-{data['plays'] - data['wins']} ({win_rate:>5.1f}%) | Era-Appropriate Wins: {data['era_legal_wins']}")

    print("\n=== 5. PLAY MODE SPLIT ===")
    for mode, data in mode_stats.items():
        win_rate = (data["wins"] / data["plays"]) * 100
        print(f"{mode:<25} | Record: {data['wins']}-{data['plays'] - data['wins']} ({win_rate:>5.1f}%)")

# Full Execution Flow:
# games = parse_and_lint("lotr_lcg_log.csv")
# if games:
#     generate_stats(games)
