"""Read-only: summarize the 900 incomplete matches in Phase 6.3 output."""
import json, os

path = os.path.join(os.path.dirname(__file__), "..", "results", "phase6_3_bo3_matchup", "MATCH_RESULTS.json")
d = json.load(open(path, encoding="utf-8"))
inc = [m for m in d if m.get("status") == "incomplete"]
print(f"Total matches: {len(d)}, incomplete: {len(inc)}")

errors = {}
for m in inc:
    e = m.get("error", "")
    if "unknown card " in e:
        card = e.split("unknown card ")[-1].strip().strip("'\"")
        errors[card] = errors.get(card, 0) + 1

print("\nDistinct unknown cards causing failures:")
for card, count in sorted(errors.items(), key=lambda x: -x[1]):
    print(f"  {card!r}: {count} matches")

deck0 = set(m["player0_deck"] for m in inc)
deck1 = set(m["player1_deck"] for m in inc)
print(f"\ndeck0 values in incomplete: {sorted(deck0)}")
print(f"deck1 values in incomplete: {sorted(deck1)}")

# Check the clean decks too
completed = [m for m in d if m.get("status") == "completed"]
print(f"\nCompleted: {len(completed)}")
d0_clean = set(m["player0_deck"] for m in completed)
d1_clean = set(m["player1_deck"] for m in completed)
print(f"deck0 values in completed: {sorted(d0_clean)}")
print(f"deck1 values in completed: {sorted(d1_clean)}")

# Which pairings are affected?
affected_pairings = set((m["i"], m["j"]) for m in inc)
print(f"\nAffected pairings: {len(affected_pairings)}")
for i, j in sorted(affected_pairings):
    pa = "08" if i == 8 or j == 8 else ("16" if i == 16 or j == 16 else ("19" if i == 19 or j == 19 else "?"))
    print(f"  {i:02d} vs {j:02d}")
