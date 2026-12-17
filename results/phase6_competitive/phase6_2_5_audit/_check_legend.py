import json
r = json.load(open('PHASE6_2_5_RECONCILED_RESULTS.json', encoding='utf-8'))
l = r['decks'][0]['legends'][0]
print('LEGEND KEYS:', sorted(l.keys()))
print()
sb = r['decks'][0]['sideboard_state']
print('SIDEBOARD_STATE:', sb)
print()
led = r['decks'][0]['ledger'][0]
print('LEDGER KEYS:', sorted(led.keys()))
