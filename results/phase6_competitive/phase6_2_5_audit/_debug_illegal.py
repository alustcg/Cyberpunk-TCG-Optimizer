import json

with open(r'c:\source\CyberpunkTCGOptimizer\results\phase6_competitive\phase6_2_5_audit\PHASE6_2_5_STRUCTURED_RESULTS.json') as f:
    data = json.load(f)

print("Decks with construction_legal=False (original ILLEGAL):")
print("-" * 80)
for d in data['decks']:
    if d['construction_legal'] == False:
        engine = d['engine_codes']
        our = d['our_construction_issues']
        print(f"Deck {d['deck_no']:2d}: engine={engine}")
        if our:
            print(f"           our={our}")
        print()

print("\nSummary of engine codes across all ILLEGAL decks:")
from collections import Counter
codes = Counter()
for d in data['decks']:
    if d['construction_legal'] == False:
        for c in d['engine_codes']:
            codes[c] += 1
print(dict(codes))
