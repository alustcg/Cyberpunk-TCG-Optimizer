"""Verification [4]: confirm 5 Jackie decks INDETERMINATE + list ILLEGAL + construction-illegal."""
import json, os
d = os.path.dirname(os.path.abspath(__file__))
res = json.load(open(os.path.join(d, 'PHASE6_2_5_STRUCTURED_RESULTS.json'), 'r', encoding='utf-8'))

def _legend_rows(x):
    """Pull legend ledger rows from the per-deck ledger."""
    return [r for r in x['ledger'] if r['section'] == 'legend']

ind = [x for x in res['decks'] if x['ram_status'] == 'INDETERMINATE']
print('=== INDETERMINATE RAM (%d) ===' % len(ind))
for x in ind:
    print('Deck %d: %s  (verified=%d unverified=%d indet=%d)' % (
        x['deck_no'], x['file'],
        x['verified_legend_count'], x['unverified_legend_count'], x['indeterminate_legend_count']))
    for r in _legend_rows(x):
        print('  legend: %r  status=%s  card_type=%r  ram_colour=%r  ram_value=%s' % (
            r['card_name_in_deck'], r['resolution_status'], r['card_type'],
            r['ram_colour'], r['ram_value']))

ill = [x for x in res['decks'] if x['ram_status'] == 'ILLEGAL']
print()
print('=== ILLEGAL RAM (%d) ===' % len(ill))
for x in ill:
    print('Deck %d: %s' % (x['deck_no'], x['file']))
    for r in _legend_rows(x):
        print('  legend: %r  status=%s' % (r['card_name_in_deck'], r['resolution_status']))
    for i in x.get('ram_issues', []):
        print('  ram_issue: %s' % i)

ci = [x for x in res['decks'] if x['construction_legal'] is False]
print()
print('=== CONSTRUCTION ILLEGAL (%d) ===' % len(ci))
for x in ci:
    print('Deck %d: %s  (engine_codes=%s)' % (x['deck_no'], x['file'], x.get('engine_codes')))
    for i in x.get('our_construction_issues', []):
        print('  ours:   %s' % i)
    for i in x.get('engine_messages', []):
        print('  engine: %s' % i)

ready = [x['deck_no'] for x in res['decks'] if x['bo1_ready']]
notr = [(x['deck_no'], x['ram_status'], x['construction_legal'], x['card_resolution_overall']) for x in res['decks'] if not x['bo1_ready']]
print()
print('=== BO1 READY (%d) ===' % len(ready))
print(ready)
print()
print('=== NOT READY (%d) ===' % len(notr))
for t in notr:
    print('  Deck %d: ram=%s cons=%s cardres=%s' % t)
