import json, os, re, sys, hashlib
from collections import OrderedDict
sys.path.insert(0, 'src')
from ctcg.cards.loader import load_cards
db = load_cards('data')
DECKS = 'results/phase6_competitive/benchmark_decks'
OUT = 'results/phase6_competitive/phase6_2_5_final_verification'
os.makedirs(OUT, exist_ok=True)

def resolve_legend(leg):
    key = leg.strip().lower()
    c = db.get(key)
    if c: return c, 'EXACT_MATCH'
    norm = re.sub(r'\s*:\s*', ' - ', leg).strip().lower()
    c2 = db.get(norm)
    if c2: return c2, 'VERIFIED_NORMALIZED_MATCH'
    return None, 'UNRESOLVED'

def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(8192), b''):
            h.update(chunk)
    return h.hexdigest()

results = []
legend_rows = []
ram_rows = []
sideboard_rows = []

for n in range(1, 25):
    fn = [f for f in os.listdir(DECKS) if f.startswith(f'deck_{n:02d}') and f.endswith('.json')][0]
    fpath = os.path.join(DECKS, fn)
    with open(fpath, encoding='utf-8') as f:
        deck = json.load(f)

    legends = deck.get('legends', [])
    main = deck['main']
    side = deck.get('sideboard', {})

    main_total = sum(main.values())
    side_total = sum(side.values()) if isinstance(side, dict) else len(side) if isinstance(side, list) else 0
    over3 = {k: v for k, v in main.items() if v > 3}
    sideboard_over3 = {}
    if isinstance(side, dict):
        sideboard_over3 = {k: v for k, v in side.items() if v > 3}

    legends_in_main = [name for name in main if db.get(name.lower()) and db.get(name.lower()).card_type.name == 'LEGEND']
    legends_in_side = []
    if isinstance(side, dict):
        legends_in_side = [name for name in side if db.get(name.lower()) and db.get(name.lower()).card_type.name == 'LEGEND']

    # Resolve legends
    resolved = []
    unresolved_count = 0
    exact_count = 0
    norm_count = 0
    for leg in legends:
        card, status = resolve_legend(leg)
        resolved.append((leg, card, status))
        if status == 'EXACT_MATCH':
            exact_count += 1
        elif status == 'VERIFIED_NORMALIZED_MATCH':
            norm_count += 1
        else:
            unresolved_count += 1
        legend_rows.append({
            'deck_number': f'{n:02d}',
            'deck_filename': fn,
            'legend_submitted': leg,
            'resolution_status': status,
            'db_card': card.full_name if card else 'N/A',
            'ram_colour': card.ram_colour.name if card else 'UNRESOLVED',
            'ram_value': card.ram_value if card else 'UNRESOLVED',
        })

    # RAM check (only for resolved legends)
    resolved_legends = [(leg, card) for leg, card, status in resolved if status != 'UNRESOLVED']
    from ctcg.cards.models import Colour
    limits = {c: 0 for c in Colour}
    for leg, card in resolved_legends:
        if card.ram_colour is not None:
            limits[card.ram_colour] += card.ram_value

    ram_violations = []
    for card_name, qty in main.items():
        c = db.get(card_name.lower())
        if c and c.card_type.name in ('UNIT', 'PROGRAM', 'GEAR'):
            if c.ram_colour in limits and c.ram_value is not None and limits[c.ram_colour] < c.ram_value:
                ram_violations.append({
                    'card': card_name,
                    'qty': qty,
                    'requires': f'{c.ram_value} {c.ram_colour.name}',
                    'limit': limits[c.ram_colour],
                    'deficit': c.ram_value - limits[c.ram_colour],
                })

    if unresolved_count > 0:
        classification = 'INDETERMINATE'
    elif ram_violations:
        classification = 'ILLEGAL_RAM'
    else:
        classification = 'LEGAL'

    # BO1 readiness
    bo1_ready = classification == 'LEGAL'

    # RAM audit row
    limits_str = ', '.join(f'{col.name}={limits[col]}' for col in Colour)
    ram_rows.append({
        'deck_number': f'{n:02d}',
        'deck_filename': fn,
        'ram_limits': limits_str,
        'unresolved_legends': unresolved_count,
        'ram_violations': len(ram_violations),
        'classification': classification,
        'bo1_ready': 'YES' if bo1_ready else 'NO',
    })

    # Sideboard audit row
    sideboard_rows.append({
        'deck_number': f'{n:02d}',
        'deck_filename': fn,
        'sideboard_total': side_total,
        'sideboard_unique': len(side) if isinstance(side, dict) else len(side) if isinstance(side, list) else 0,
        'sideboard_over3': str(sideboard_over3) if sideboard_over3 else 'NONE',
        'legends_in_sideboard': str(legends_in_side) if legends_in_side else 'NONE',
        'legal': 'YES' if side_total <= 7 and not sideboard_over3 and not legends_in_side else 'NO',
    })

    results.append({
        'deck_number': f'{n:02d}',
        'deck_filename': fn,
        'legends': legends,
        'main_total': main_total,
        'main_unique': len(main),
        'sideboard_total': side_total,
        'sideboard_unique': len(side) if isinstance(side, dict) else len(side) if isinstance(side, list) else 0,
        'exact': exact_count,
        'normalized': norm_count,
        'unresolved': unresolved_count,
        'ram_violations': ram_violations,
        'classification': classification,
        'bo1_ready': bo1_ready,
        'legends_in_main': legends_in_main,
        'over3_main': over3,
        'over3_sideboard': sideboard_over3,
        'legends_in_sideboard': legends_in_side,
        'main_total_valid': 40 <= main_total <= 50,
        'sideboard_valid': side_total <= 7,
        'no_over3': not over3 and not sideboard_over3,
        'no_legends_in_main': not legends_in_main,
        'no_legends_in_side': not legends_in_side,
        'sha256': sha256(fpath),
        'limits': {col.name: limits[col] for col in Colour},
    })

# Write results JSON
with open(os.path.join(OUT, 'p625_results_raw.json'), 'w', encoding='utf-8') as f:
    json.dump(results, f, indent=2, ensure_ascii=False)

# Summary
exact_total = sum(r['exact'] for r in results)
norm_total = sum(r['normalized'] for r in results)
unres_total = sum(r['unresolved'] for r in results)
legal = sum(1 for r in results if r['classification'] == 'LEGAL')
indeterminate = sum(1 for r in results if r['classification'] == 'INDETERMINATE')
illegal = sum(1 for r in results if r['classification'] == 'ILLEGAL_RAM')

print(f'=== LEGEND RESOLUTION TOTALS ===')
print(f'EXACT_MATCH: {exact_total}')
print(f'VERIFIED_NORMALIZED_MATCH: {norm_total}')
print(f'UNRESOLVED: {unres_total}')
print(f'SUM: {exact_total + norm_total + unres_total}')
print(f'')
print(f'=== CLASSIFICATION ===')
print(f'LEGAL: {legal}')
print(f'INDETERMINATE: {indeterminate}')
print(f'ILLEGAL_RAM: {illegal}')
print(f'SUM: {legal + indeterminate + illegal}')
print(f'')
print(f'=== DECK STATUS ===')
for r in results:
    flags = []
    if not r['main_total_valid']: flags.append(f'main={r["main_total"]}!')
    if not r['sideboard_valid']: flags.append(f'side={r["sideboard_total"]}!')
    if not r['no_over3']: flags.append('over3!')
    if not r['no_legends_in_main']: flags.append('legends-in-main!')
    if not r['no_legends_in_side']: flags.append('legends-in-side!')
    flag_str = ' | '.join(flags) if flags else 'OK'
    print(f'  Deck {r["deck_number"]}: main={r["main_total"]} side={r["sideboard_total"]} unres={r["unresolved"]} violations={len(r["ram_violations"])} -> {r["classification"]} [{flag_str}]')
