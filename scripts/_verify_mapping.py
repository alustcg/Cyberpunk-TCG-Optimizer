#!/usr/bin/env python3
"""One-shot verification of the 17-entry colon->hyphen mapping against the DB."""
import sys, json
sys.path.insert(0, "src")
from ctcg.cards import load_cards
from pathlib import Path

# Exact same conversion as in phase6_3_rerun_900.py (current code)
def convert(orig: str) -> str:
    head, sep, rest = orig.partition(": ")
    if not sep:
        return orig
    return head + " - " + rest

# Load all 17 colon-form names from the 3 affected decks
DECK_DIR = Path("results/phase6_competitive/benchmark_decks")
deck_dir_abs = Path(__file__).resolve().parent.parent / "results/phase6_competitive/benchmark_decks"

colon_names = []
for d in [8, 16, 19]:
    p = list(deck_dir_abs.glob(f"deck_{d:02d}_*.json"))[0]
    deck = json.loads(p.read_text(encoding="utf-8"))
    for section in ["legends", "main", "sideboard"]:
        entries = deck.get(section)
        if isinstance(entries, dict):
            names = list(entries.keys())
        else:
            names = entries
        for n in names:
            if ":" in n:
                colon_names.append(n)

print(f"Found {len(colon_names)} colon-form names across decks 08/16/19")
print()

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
DB = load_cards(DATA_DIR)
print(f"DB loaded: {len(DB.cards)} cards")
print()

verified = 0
failed = 0
for orig in sorted(set(colon_names)):
    mapped = convert(orig)
    matches = [r for r in DB.cards.values() if r.full_name == mapped]
    if len(matches) == 1:
        verified += 1
        print(f"  OK   {orig!r:50s} -> {mapped!r:55s} [{matches[0].card_id}]")
    else:
        failed += 1
        print(f"  FAIL {orig!r:50s} -> {mapped!r:55s} [{len(matches)} DB matches]")

print()
print(f"Verified: {verified}  Failed: {failed}")

# Also confirm double-space variant fails
print()
print("Double-space variant check (confirms the killed run's bug):")
for bad in ["Delamain -  Rideshare AI", "Meredith Stout -  Stone Cold Corpo", "Dying Night -  V's Pistol"]:
    matches = [r for r in DB.cards.values() if r.full_name == bad]
    print(f"  {bad!r:55s} -> {len(matches)} DB matches (0 = confirmed bug)")
