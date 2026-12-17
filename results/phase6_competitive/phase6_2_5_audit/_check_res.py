import json
with open('PHASE6_2_5_STRUCTURED_RESULTS.json', encoding='utf-8') as f:
    data = json.load(f)
for a in data['decks']:
    unresolved = [r['card_name_in_deck'] for r in a['ledger'] if r['resolution_status'] in ('UNRESOLVED', 'AMBIGUOUS', 'INVALID_CARD_REFERENCE')]
    print(f"Deck {a['deck_no']:2d}: card_res={a['card_resolution_overall']:8s} ram={a['ram_status']:14s} unresolved={unresolved}")
