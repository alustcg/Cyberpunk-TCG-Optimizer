"""Read-only: for decks 08/16/19, list ALL colon-separated names and whether
they are in legends, main, or sideboard."""
import json, os

DECKS = os.path.join(os.path.dirname(__file__), "..", "results", "phase6_competitive", "benchmark_decks")

for decknum in (8, 16, 19):
    deckfile = None
    for f in sorted(os.listdir(DECKS)):
        if f.startswith(f"deck_{decknum:02d}_"):
            deckfile = f
            break
    with open(os.path.join(DECKS, deckfile), encoding="utf-8") as fh:
        d = json.load(fh)

    print(f"=== deck {decknum:02d} ({deckfile}) ===")
    for section in ("legends", "main", "sideboard"):
        names = d.get(section, [])
        if section in ("main", "sideboard") and isinstance(names, dict):
            items = list(names.keys())
        else:
            items = names
        colon = [n for n in items if ":" in n]
        if colon:
            print(f"  {section}: {len(colon)} colon names -> {colon}")
        else:
            print(f"  {section}: 0 colon names")
    print()
