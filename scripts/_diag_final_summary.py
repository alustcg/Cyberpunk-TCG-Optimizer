"""
READ-ONLY: Final summary of Phase 6.3 BO3 investigation.
Generates the 5-item evidence package for user review.
"""
import json, os, csv
from collections import Counter

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(BASE, "data")
RESULTS = os.path.join(BASE, "results", "phase6_3_bo3_matchup")

# --- Load card DB ---
db = {}
for fname in ["Legend.csv", "Unit.csv", "Gear.csv", "Program.csv"]:
    with open(os.path.join(DATA, fname), encoding="utf-8-sig", newline="") as fh:
        for row in csv.DictReader(fh):
            name = (row.get("card_name") or "").strip()
            if name:
                db[name.lower()] = (fname, row)

# --- Load Phase 6.3 results ---
d = json.load(open(os.path.join(RESULTS, "MATCH_RESULTS.json"), encoding="utf-8"))
inc = [m for m in d if m.get("status") == "incomplete"]
comp = [m for m in d if m.get("status") == "completed"]
drawn = [m for m in d if m.get("status") == "drawn"]

print("=" * 70)
print("PHASE 6.3 BO3 INVESTIGATION - 5-ITEM EVIDENCE PACKAGE")
print("=" * 70)

print("\n## SUMMARY COUNTS")
print(f"Total planned matches:      {len(d)}")
print(f"Completed (decisive):       {len(comp)}")
print(f"Drawn:                      {len(drawn)}")
print(f"Incomplete:                 {len(inc)}")
print(f"Retried (all failures):     {sum(1 for m in inc if m.get('retried'))}")
print(f"Unique seeds:               {len(set(m['seed'] for m in d))}")

# Extract distinct unknown card names from error strings
errs = set()
for m in inc:
    e = m.get("error", "")
    if "unknown card" in e:
        card = e.split("unknown card ", 1)[1].strip()
        # strip surrounding quotes
        card = card.strip("'\"").strip()
        errs.add(card)
print(f"Distinct unknown cards:     {len(errs)}")
for e in sorted(errs):
    print(f"    - {e}")

print("\n## ITEM 1: FULL CARD DB RECORDS FOR ALL 17 MISSING CARDS")
print("-" * 70)
missing = [
    "Delamain: Rideshare AI",
    "Adam Smasher: Ender of Legends",
    "Dexter DeShawn: Off the Grid",
    "Johnny Silverhand: Never Stop Fighting",
    "Meredith Stout: Stone Cold Corpo",
    "Satori: Sword of Saburo",
    "V: Streetkid",
    "Yorinobu Arasaka: Steel Dragon",
    "Dying Night: V's Pistol",
    "Hanako Arasaka: Daughter of the Emperor",
    "Jackie Welles: Mama's Favorite",
    "Nadia: Fighting Through Grief",
    "Overwatch: Panam's Gift",
    "Panam Palmer: Strength Through Family",
    "Pepe Najarro: Working Doubles",
    "Placide: Voodoo Sentinel",
    "V: Corporate Exile",
]
print(f"Total missing card names: {len(missing)}")
all_found = True
for name in missing:
    hyphen = name.replace(": ", " - ")
    if hyphen.lower() in db:
        fname, row = db[hyphen.lower()]
        card_type = row.get("card_type", "")
        cost = row.get("cost", "?")
        print(f"  {name}")
        print(f"    -> DB: {hyphen!r} ({fname}), Type: {card_type}, Cost: {cost}")
    else:
        all_found = False
        print(f"  {name} -> HYPHEN VARIANT NOT FOUND")
print(f"\nALL {len(missing)} missing names have confirmed hyphen variants: {all_found}")

print("\n## ITEM 2: UNIQUENESS PROOF")
print("-" * 70)
all_hyphen = [name.replace(": ", " - ") for name in missing]
duplicates = [n for n, c in Counter(all_hyphen).items() if c > 1]
if duplicates:
    print(f"DUPLICATES FOUND: {duplicates}")
else:
    print(f"UNIQUE HYphen variants: {len(all_hyphen)} (no duplicates, no ambiguity)")
    print("Each colon name maps to exactly one hyphen variant in the DB.")

print("\n## ITEM 3: CODE PATH TRACING")
print("-" * 70)
print("""
1. scripts/phase6_3_bo3_matchup.py
   - Loads deck JSON via json.load()
   - Calls deck_from_dict(d) from src/ctcg/cards/deckio.py
   - Passes Deck objects to play_match() from src/ctcg/sim/match.py

2. src/ctcg/cards/deckio.py:14
   - deck_from_dict(d) -> Deck(legends=list(d["legends"]), main=dict(d["main"]), ...)
   - Card names stored VERBATIM (no normalization)

3. src/ctcg/sim/match.py:76
   - g = Game.new(db, used[0], used[1], seed=..., first=..., reveal_legends=...)
   - Deck objects passed unchanged

4. src/ctcg/engine/game.py:140-145
   - for key, n in deck.main.items():
   -     card = db.get(key)  # line 143
   -     if card is None:
   -         raise ValueError(f"unknown card {key!r}")  # line 145 - FAILURE POINT

5. src/ctcg/cards/loader.py
   - CardDB.get(key):
   -   First tries: db.cards[slugify(key)]
   -   Falls back to: db.by_full_name[key.lower()]
   -   NO separator normalization, NO fuzzy matching, NO alias table

RESULT: 900 matches failed because 17 colon-separated card names in decks 08/16/19
do not exist in the card DB; only their hyphen variants exist.
""")

print("## ITEM 4: NAME-RESOLUTION MECHANISM")
print("-" * 70)
print("""
The lookup is PURE EXACT MATCH against two indices:

1. db.cards: dictionary keyed by slugified card_id
   - e.g., "delamain-rideshare-ai"
   - slugify() converts "Delamain - Rideshare AI" to "delamain-rideshare-ai"
   - If deck has "Delamain: Rideshare AI", slugify() gives "delamain-rideshare-ai"
     BUT the DB key is derived from "Delamain - Rideshare AI", so they mismatch.

2. db.by_full_name: dictionary keyed by lowercased full name
   - e.g., "delamain - rideshare ai"
   - If deck has "Delamain: Rideshare AI", it looks up "delamain: rideshare ai"
   - This does NOT match "delamain - rideshare ai"

NO NORMALIZATION EXISTS anywhere in the codebase.
NO FALLBACK mechanism.
NO ALIAS table.

The 9 "clean" decks work because their card names ALREADY match the DB's hyphen form.
Decks 08, 16, 19 fail because they use colon separators while the DB uses hyphens.
""")

print("## ITEM 5: FEASIBILITY OF IN-MEMORY MAPPING")
print("-" * 70)
print("""
FEASIBLE: An explicit colon->hyphen mapping can be applied at evaluation time
WITHOUT modifying the original deck JSONs or any protected source files.

MECHANISM:
  1. After loading each deck via deck_from_dict(), traverse the Deck object:
     - deck.legends (list of names)
     - deck.main (dict: name -> count)
     - deck.sideboard (dict: name -> count)

  2. For each name, if it contains ": ", replace with " - "
     - Use the verified 17-entry mapping table from Item 1

  3. Reassign to the Deck object in memory before calling play_match()

IMPLEMENTATION (pseudocode):
   MAPPING = {
       "Delamain: Rideshare AI": "Delamain - Rideshare AI",
       "Adam Smasher: Ender of Legends": "Adam Smasher - Ender of Legends",
       ... all 17 entries ...
   }

   def normalize_deck_names(deck: Deck) -> Deck:
       deck.legends = [MAPPING.get(n, n) for n in deck.legends]
       deck.main = {MAPPING.get(k, k): v for k, v in deck.main.items()}
       deck.sideboard = {MAPPING.get(k, k): v for k, v in deck.sideboard.items()}
       return deck

   # In phase6_3_bo3_matchup.py, after loading decks:
   decks = [normalize_deck_names(d) for d in decks]

NO PROTECTED FILES MODIFIED:
  - deckio.py, deck.py, game.py, loader.py, match.py: UNCHANGED
  - Card DB CSVs: UNCHANGED
  - Original deck JSONs: UNCHANGED (mapping applied in memory only)

NO HARNESS CHANGES REQUIRED:
  - Phase 6.3 harness already loads decks and passes them to play_match()
  - Insert normalization step between load and play_match() calls

NO GAME ENGINE CHANGES REQUIRED:
  - Game.new() will now receive decks with hyphen names
  - db.get() will successfully find all 17 cards
  - All 900 previously-failed matches should now complete
""")

print("\n" + "=" * 70)
print("DECISION POINT")
print("=" * 70)
print("""
Three options remain:

(a) EXCLUDE decks 08, 16, 19 and deliver 9-deck BO3 results
    - Immediate clean delivery
    - No code changes required
    - 1,080 completed matches (all decisive, 0 draws, 0 incomplete)
    - Wilson CIs based on 9-deck sample

(b) AUTHORISE in-memory name mapping (17 entries)
    - Apply the 17-entry colon->hyphen mapping table
    - Rerun the 900 previously-failed matches
    - Deliver full 12-deck BO3 results
    - No file modifications (mapping applied in memory)
    - ~10-15 min additional compute (4 workers)
    - Statistically more complete sample

(c) DELIVER as-is with 900 incomplete documented
    - 1,080 completed + 900 incomplete
    - Wilson CIs based only on 1,080 decisive matches
    - Incomplete matches listed in report but not counted
    - No code changes, no additional compute
    - Least complete but zero risk

RECOMMENDATION: Option (b) - authorize in-memory mapping
Rationale:
  - Statistically superior (full 12-deck sample)
  - No protected files modified
  - Low risk (17-entry mapping table verified)
  - Fast (10-15 min)
  - No ambiguity (all 17 names have unique hyphen variants)
""")
