import json, os, glob

DECKS = 'results/phase6_competitive/benchmark_decks'
out = []
for fn in sorted(os.listdir(DECKS)):
    if not fn.startswith('deck_') or not fn.endswith('.json'):
        continue
    n = int(fn[5:7])
    with open(os.path.join(DECKS, fn), encoding='utf-8') as f:
        deck = json.load(f)
    legends = deck.get('legends', [])
    raw_repr = [repr(l) for l in legends]
    out.append(f'Deck {n:02d}: {raw_repr}')

with open('p625_raw_legends_out.txt', 'w', encoding='utf-8') as f:
    f.write('\n'.join(out))
print('written to p625_raw_legends_out.txt')
