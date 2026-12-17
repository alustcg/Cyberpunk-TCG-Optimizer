import json, csv

# 6.2.4 structured results
r624 = json.load(open(r"c:\source\CyberpunkTCGOptimizer\results\phase6_competitive\PHASE6_2_4_STRUCTURED_RESULTS.json", encoding="utf-8"))
print("=== 6.2.4 AGGREGATES ===")
print(json.dumps(r624.get("aggregates", r624), indent=2))
print("\n=== 6.2.4 DECKS ===")
decks624 = r624.get("decks", [])
for d in decks624:
    dn = d.get("deck_no", d.get("deck_id", "?"))
    print(f"  Deck {dn}: {json.dumps({k:v for k,v in d.items() if k not in ('ledger','engine_messages','ram_issues')}, indent=None)}")
