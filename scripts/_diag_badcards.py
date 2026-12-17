import json
from collections import Counter

rows = json.load(open(r'results/phase6_3_bo3_matchup/MATCH_RESULTS.json', encoding='utf-8'))
inc = [r for r in rows if r['status'] == 'incomplete']
print('num incomplete:', len(inc))

errs = Counter()
for r in inc:
    e = r.get('error', '')
    marker = "unknown card '"
    if marker in e:
        card = e.split(marker)[1].split("'")[0]
        errs[card] += 1
print('\ndistinct bad cards in errors:')
for c, n in errs.most_common():
    print(f'  {n:5d}  {c}')

# Which decks are involved in incomplete matches?
deck_inv = Counter()
for r in inc:
    deck_inv[r['deck_a']] += 1
    deck_inv[r['deck_b']] += 1
print('\ndeck involvement in incomplete matches:')
for d in sorted(deck_inv):
    print(f'  deck {d:2d}: {deck_inv[d]}')

# Now check each deck's JSON for cards not in the database
import sys
sys.path.insert(0, 'src')
from ctcg.cards.loaders import load_cards
from ctcg.cards.deckio import deck_from_dict
from pathlib import Path

DB = load_cards('data')
def card_names(db):
    out = set()
    for cat in ('gear', 'legend', 'program', 'unit'):
        for row in db.get(cat, []):
            out.add(row['name'])
    return out

known = card_names(DB)
print('\n--- scanning deck JSONs for unknown cards ---')
deck_dir = Path(r'results/phase6_competitive/benchmark_decks')
for f in sorted(deck_dir.glob('deck_*.json')):
    d = json.loads(f.read_text(encoding='utf-8'))
    names = set()
    for leg in d.get('legends', []):
        names.add(leg if isinstance(leg, str) else leg.get('name'))
    for main in d.get('main', []):
        n = main if isinstance(main, str) else main.get('name')
        names.add(n)
    unknown = [n for n in names if n and n not in known]
    if unknown:
        print(f'  {f.name}: {len(unknown)} unknown -> {sorted(unknown)}')
    else:
        print(f'  {f.name}: OK (no unknown cards)')
