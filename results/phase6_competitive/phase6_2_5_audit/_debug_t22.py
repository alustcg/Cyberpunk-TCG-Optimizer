import json
p = json.loads(open(r'c:\source\CyberpunkTCGOptimizer\results\phase6_competitive\phase6_2_5_audit\PHASE6_2_5_RECONCILED_RESULTS.json').read())
for a in p['decks']:
    if a['reconciled_construction_status'] == 'ILLEGAL':
        norm = [r['card_name_in_deck'] for r in a['ledger'] if r['resolution_status'] == 'VERIFIED_NORMALIZED_MATCH']
        if norm:
            print(f"Deck {a['deck_no']}: normalized={norm}")
            print(f"  genuine={a['genuine_engine_violations']}")
            print(f"  our_issues={a['our_construction_issues']}")
            print(f"  engine_codes={a['engine_codes']}")
