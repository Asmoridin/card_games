import csv
from collections import defaultdict

# 1. Canonical Reference Data (Expand as you progress through cycles)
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
}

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

            # Validate Archetype Lookup
            if len(p1_heroes) == 3 and all(h in VALID_HEROES for h in p1_heroes):
                if p1_heroes not in ARCHETYPE_MAP:
                    errors.append(f"Line {line_num}: Unmapped archetype for lineup {p1_heroes}")

            # Validate Player 2 (Either 2nd solo hand with '/' or Co-op partner name)
            is_two_handed = "/" in p2_raw
            p2_heroes = ()
            if is_two_handed:
                p2_heroes = tuple(sorted(h.strip() for h in p2_raw.split("/")))
                # Inside parse_and_lint, under `if is_two_handed:`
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
                    "won": result != "L",
                    "score": int(result) if result.isdigit() else None
                })

    if errors:
        print("=== DATA LINTER ERRORS FOUND (Fix before generating stats) ===")
        for err in errors:
            print(err)
        return None

    return clean_games

# Example usage:
# games = parse_and_lint("lotr_lcg_log.csv")
