"""Verification [6]: Legend collision-safety — no two distinct cards share the same lowercased full-name key."""
import sys, os
from collections import defaultdict

root = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
sys.path.insert(0, root)
from src.ctcg.cards.loader import load_cards

db = load_cards(os.path.join(root, 'data'))

# Check: are there any two distinct card objects that map to the same lowercased full-name?
# by_full_name is a dict, so keys are unique by construction. But let's verify:
# 1. Total card count in by_full_name
# 2. Any key collision risk (should be none since dict keys are unique)
# 3. Specifically for Legends: list all legend keys and check for near-duplicates

legends = {}
for key, card in db.by_full_name.items():
    if card.card_type.value == "Legend":
        legends[key] = card

print("=== Legend collision-safety ===")
print("Total cards in DB: %d" % len(db.by_full_name))
print("Total legends:     %d" % len(legends))
print()
print("All legend keys (lowercased):")
for k in sorted(legends):
    print("  %r" % k)
print()

# Check for near-collisions: two legends where one's key is a substring of the other's
print("Near-collision check (one legend key contains another):")
keys = sorted(legends.keys())
found = False
for i, a in enumerate(keys):
    for b in keys[i+1:]:
        if a in b or b in a:
            print("  POTENTIAL COLLISION: %r  vs  %r" % (a, b))
            found = True
if not found:
    print("  (none)")
print()

# Check: for each legend key, confirm the card object is distinct (id check)
print("Distinct card object check:")
ids = [id(c) for c in legends.values()]
print("  %d legends, %d unique object IDs" % (len(legends), len(set(ids))))
if len(set(ids)) != len(legends):
    print("  WARNING: duplicate card objects detected!")
else:
    print("  OK: all legends are distinct card objects")
