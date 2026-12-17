"""Comprehensive 24-deck scan: legends, RAM, sideboard, status."""
import sys, json, os
sys.path.insert(0, 'src')
from ctcg.cards.loader import load_cards
from ctcg.cards.models import Colour

db = load_cards('data')
DECKS = 'results/phase6_competitive/benchmark_decks'

def resolve_legend(leg_str):
    """Try to resolve a legend string to a Card. Returns Card or None."""
    # Try exact slug
    slug = leg_str.lower().strip()
    card = db.get(slug)
    if card:
        return card
    # Try with colon -> hyphen
    slug2 = leg_str.lower().replace(':', ' - ').strip()
    card = db.get(slug2)
    if card:
        return card
    # Try name only (before - or :)
    name_part = leg_str.split(' - ')[0].split(':')[0].strip().lower()
    card = db.get(name_part)
    if card:
        return card
    return None

results = []
for fn in sorted(os.listdir(DECKS)):
    if not fn.startswith('deck_') or not fn.endswith('.json'):
        continue
    n = int(fn[5:7])
    with open(os.path.join(DECKS, fn)) as f:
        deck = json.load(f)

    legends_raw = deck.get('legends', [])
    main = deck.get('main', {})
    side = deck.get('sideboard', {})
    main_total = sum(main.values())
    side_total = sum(side.values())

    # Resolve legends
    resolved = []
    unresolved = []
    for leg in legends_raw:
        card = resolve_legend(leg)
        if card:
            resolved.append((leg, card))
        else:
            unresolved.append(leg)

    # RAM limits from resolved legends only
    limits = {c: 0 for c in Colour}
    for leg_name, card in resolved:
        if card.ram_colour and card.ram_value:
            limits[card.ram_colour] += card.ram_value

    # RAM violations (per-card check)
    ram_violations = []
    for card_name, qty in main.items():
        c = db.get(card_name.lower())
        if c and c.ram_value and c.ram_colour:
            if c.ram_value > limits[c.ram_colour]:
                ram_violations.append(
                    f'{card_name} ({c.name}) needs {c.ram_value}/{c.ram_colour.name}, limit={limits[c.ram_colour]}')

    # Sideboard legality
    side_legal = side_total in (0, 7)

    # Status
    if unresolved:
        if ram_violations:
            status = 'ILLEGAL_OR_INDETERMINATE'
        else:
            status = 'PARTIAL_INDETERMINATE'
    elif ram_violations:
        status = 'ILLEGAL'
    else:
        status = 'LEGAL'

    results.append({
        'n': n, 'file': fn, 'main_total': main_total, 'side_total': side_total,
        'legends_raw': legends_raw,
        'legends_resolved': [c.name for _, c in resolved],
        'legends_unresolved': unresolved,
        'limits': {c.name: v for c, v in limits.items() if v > 0},
        'ram_violations': ram_violations,
        'side_legal': side_legal,
        'status': status,
    })

# Summary
print(f'{"Deck":<5}{"Main":<6}{"Side":<6}{"Unres":<7}{"RAM Violations":<50}{"Status"}')
print('-' * 120)
for r in results:
    viol = '; '.join(r['ram_violations'][:2]) if r['ram_violations'] else ''
    unres = len(r['legends_unresolved'])
    print(f'{r["n"]:02d}    {r["main_total"]:<6}{r["side_total"]:<6}{unres:<7}{viol:<50}{r["status"]}')

print()
legal = [r['n'] for r in results if r['status'] == 'LEGAL']
illegal = [r['n'] for r in results if r['status'] == 'ILLEGAL']
partial = [r['n'] for r in results if r['status'] == 'PARTIAL_INDETERMINATE']
ill_or_ind = [r['n'] for r in results if r['status'] == 'ILLEGAL_OR_INDETERMINATE']
print(f'LEGAL ({len(legal)}): {sorted(legal)}')
print(f'ILLEGAL ({len(illegal)}): {sorted(illegal)}')
print(f'PARTIAL_INDETERMINATE ({len(partial)}): {sorted(partial)}')
print(f'ILLEGAL_OR_INDETERMINATE ({len(ill_or_ind)}): {sorted(ill_or_ind)}')
print()
print(f'Total: {len(results)} decks')
print(f'Sideboard 0: {sum(1 for r in results if r["side_total"] == 0)}')
print(f'Sideboard 7: {sum(1 for r in results if r["side_total"] == 7)}')
print(f'Sideboard other: {sum(1 for r in results if r["side_total"] not in (0, 7))}')
print(f'All main=40: {all(r["main_total"] == 40 for r in results)}')
