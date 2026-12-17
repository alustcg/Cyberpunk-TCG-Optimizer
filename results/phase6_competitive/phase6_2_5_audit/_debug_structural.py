import json

with open(r'c:\source\CyberpunkTCGOptimizer\results\phase6_competitive\phase6_2_5_audit\PHASE6_2_5_STRUCTURED_RESULTS.json') as f:
    data = json.load(f)

print("Decks with our_construction_issues:")
print("-" * 80)
for d in data['decks']:
    if d['our_construction_issues']:
        print(f"Deck {d['deck_no']:2d}: {d['our_construction_issues']}")
        print(f"  legends={len(d['legends'])}, main_size={d['main_size']}, sideboard_size={d['sideboard_size']}")
        print()

print("\nAll deck structural stats:")
print("-" * 80)
for d in data['decks']:
    print(f"Deck {d['deck_no']:2d}: legends={len(d['legends'])}, main={d['main_size']}, sideboard={d['sideboard_size']}, sb_state={d['sideboard_state']}")
