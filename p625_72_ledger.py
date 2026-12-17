import json, os, sys
sys.path.insert(0, 'src')
from ctcg.cards.loader import load_cards
db = load_cards('data')

DECKS = 'results/phase6_competitive/benchmark_decks'
out = []
exact = normalized = unresolved = 0
for n in range(1, 25):
    matches = [f for f in os.listdir(DECKS) if f.startswith(f'deck_{n:02d}') and f.endswith('.json')]
    fn = matches[0]
    with open(os.path.join(DECKS, fn), encoding='utf-8') as f:
        deck = json.load(f)
    legends = deck.get('legends', [])
    out.append(f'Deck {n:02d}:')
    for leg in legends:
        c = db.get(leg.lower().strip())
        if c:
            out.append(f'  {leg!r} => EXACT -> {c.name} ({c.ram_colour.name}/{c.ram_value})')
            exact += 1
        else:
            # Try normalized (accent fold, colon->hyphen)
            import unicodedata
            norm = ''.join(ch for ch in unicodedata.normalize('NFKD', leg) if not unicodedata.combining(ch))
            norm = norm.replace(':', ' - ').strip().lower()
            c2 = db.get(norm)
            if c2:
                out.append(f'  {leg!r} => NORMALIZED -> {c2.name} ({c2.ram_colour.name}/{c2.ram_value})')
                normalized += 1
            else:
                out.append(f'  {leg!r} => UNRESOLVED')
                unresolved += 1

out.append(f'\nTOTALS: EXACT={exact} NORMALIZED={normalized} UNRESOLVED={unresolved} SUM={exact+normalized+unresolved}')
with open('p625_72_ledger.txt', 'w', encoding='utf-8') as f:
    f.write('\n'.join(out))
print('written to p625_72_ledger.txt')
