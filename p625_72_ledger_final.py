import json, os, sys, re
sys.path.insert(0, 'src')
from ctcg.cards.loader import load_cards
db = load_cards('data')

DECKS = 'results/phase6_competitive/benchmark_decks'
out = []
exact = normalized = unresolved = 0
unresolved_list = []

for n in range(1, 25):
    matches = [f for f in os.listdir(DECKS) if f.startswith(f'deck_{n:02d}') and f.endswith('.json')]
    fn = matches[0]
    with open(os.path.join(DECKS, fn), encoding='utf-8') as f:
        deck = json.load(f)
    legends = deck.get('legends', [])
    out.append(f'Deck {n:02d} ({fn}):')
    for leg in legends:
        # 1. Exact case-insensitive match
        c = db.get(leg.strip().lower())
        if c:
            out.append(f'  {leg!r} => EXACT -> {c.name} ({c.ram_colour.name}/{c.ram_value})')
            exact += 1
        else:
            # 2. Normalize: colon -> hyphen, collapse whitespace, lowercase
            norm = re.sub(r'\s*:\s*', ' - ', leg).strip().lower()
            c2 = db.get(norm)
            if c2:
                out.append(f'  {leg!r} => VERIFIED_NORMALIZED -> {c2.name} ({c2.ram_colour.name}/{c2.ram_value})')
                normalized += 1
            else:
                out.append(f'  {leg!r} => UNRESOLVED')
                unresolved += 1
                unresolved_list.append((n, leg, fn))

out.append(f'\n=== TOTALS ===')
out.append(f'EXACT_MATCH: {exact}')
out.append(f'VERIFIED_NORMALIZED_MATCH: {normalized}')
out.append(f'UNRESOLVED: {unresolved}')
out.append(f'SUM: {exact + normalized + unresolved}')
out.append(f'')
out.append(f'UNRESOLVED DETAIL:')
for n, leg, fn in unresolved_list:
    out.append(f'  Deck {n:02d} ({fn}): {leg!r}')

with open('p625_72_ledger_final.txt', 'w', encoding='utf-8') as f:
    f.write('\n'.join(out))
print('written to p625_72_ledger_final.txt')
print(f'TOTALS: EXACT={exact} NORMALIZED={normalized} UNRESOLVED={unresolved} SUM={exact+normalized+unresolved}')
