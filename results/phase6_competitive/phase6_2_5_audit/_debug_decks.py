import json

with open(r'c:\source\CyberpunkTCGOptimizer\results\phase6_competitive\phase6_2_5_audit\PHASE6_2_5_STRUCTURED_RESULTS.json') as f:
    data = json.load(f)

for d in data['decks']:
    if d['deck_no'] in [18, 21, 24]:
        print(f"Deck {d['deck_no']}:")
        print(f"  engine_codes: {d['engine_codes']}")
        print(f"  our_construction_issues: {d['our_construction_issues']}")
        print(f"  card_resolution_overall: {d['card_resolution_overall']}")
        print(f"  ram_status: {d['ram_status']}")
        print(f"  construction_legal: {d['construction_legal']}")
        print(f"  sideboard_legal: {d['sideboard_legal']}")
        print(f"  sideboard_state: {d['sideboard_state']}")
        print(f"  sideboard_size: {d['sideboard_size']}")
        print()
