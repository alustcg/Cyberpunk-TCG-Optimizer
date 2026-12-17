import csv, pathlib, json

# The 3 submitted names from deck JSONs
submitted = [
    ('deck_08_Blue.json', 'Delamain: Rideshare AI'),
    ('deck_16_Red.json', 'Meredith Stout: Stone Cold Corpo'),
    ('deck_19_Blue-Green-2.json', "Dying Night: V's Pistol"),
]

# Load all card names from the database
all_cards = {}  # name -> (file, row)
for fname in ['Gear.csv', 'Legend.csv', 'Program.csv', 'Unit.csv']:
    p = pathlib.Path('data') / fname
    with open(p, encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        for row in reader:
            name = row.get('card_name', '').strip()
            if name:
                all_cards[name] = (fname, row)

print('Total cards in DB:', len(all_cards))
print()
print('=' * 70)
print('EXACT MATCH SEARCH (submitted name vs DB)')
print('=' * 70)
for deck, name in submitted:
    found = name in all_cards
    if found:
        fname, row = all_cards[name]
        print(f'  {deck}: {name!r}')
        print(f'    FOUND in {fname}')
        print(f'    card_type: {row.get("card_type")}')
        print(f'    cost_eddies: {row.get("cost_eddies")}')
        print(f'    power: {row.get("power")}')
    else:
        print(f'  {deck}: {name!r}')
        print(f'    NOT FOUND (exact match)')
    print()

print('=' * 70)
print('VARIANT SEARCH (punctuation, spacing, case)')
print('=' * 70)
for deck, name in submitted:
    print(f'\n  {deck}: {name!r}')
    variants = [
        ('colon->dash', name.replace(': ', ' - ')),
        ('dash->colon', name.replace(' - ', ': ')),
        ('no-space-colon', name.replace(': ', ':')),
        ('no-space-dash', name.replace(' - ', '-')),
        ('lowercase', name.lower()),
        ('uppercase', name.upper()),
    ]
    any_found = False
    for label, v in variants:
        if v in all_cards:
            fname, row = all_cards[v]
            print(f'    VARIANT MATCH ({label}): {v!r} -> {fname}')
            print(f'      card_type: {row.get("card_type")}, cost: {row.get("cost_eddies")}, power: {row.get("power")}')
            any_found = True
    if not any_found:
        print('    No variant matches found')

print()
print('=' * 70)
print('FUZZY SEARCH (key word / phrase fragments)')
print('=' * 70)
fragments = {
    'Delamain: Rideshare AI': ['delamain', 'rideshare'],
    'Meredith Stout: Stone Cold Corpo': ['meredith', 'stone cold'],
    "Dying Night: V's Pistol": ['dying night', 'v.s pistol', "v's pistol"],
}
for name, frags in fragments.items():
    print(f'\n  Searching for fragments of: {name!r}')
    for frag in frags:
        matches = [(cn, fn) for cn, (fn, row) in all_cards.items() if frag in cn.lower()]
        if matches:
            print(f'    Fragment {frag!r} matches:')
            for cn, fn in matches:
                print(f'      {cn!r} ({fn})')
        else:
            print(f'    Fragment {frag!r}: no matches')

print()
print('=' * 70)
print('FULL DECK JSON ENTRIES (original submitted names)')
print('=' * 70)
deck_dir = pathlib.Path('results/phase6_competitive/benchmark_decks')
for fname in ['deck_08_Blue.json', 'deck_16_Red.json', 'deck_19_Blue-Green-2.json']:
    f = deck_dir / fname
    d = json.loads(f.read_text(encoding='utf-8'))
    print(f'\n  {fname}:')
    print(f'    legends: {d.get("legends")}')
    print(f'    main cards ({len(d.get("main", []))}):')
    for c in d.get('main', []):
        n = c if isinstance(c, str) else c.get('name')
        print(f'      {n}')

print()
print('=' * 70)
print('DB ROWS FOR MATCHED CARDS (full details)')
print('=' * 70)
db_matches = ['Delamain - Rideshare AI', 'Meredith Stout - Stone Cold Corpo', "Dying Night - V's Pistol"]
for name in db_matches:
    if name in all_cards:
        fname, row = all_cards[name]
        print(f'\n  {name!r} (in {fname}):')
        for k, v in row.items():
            if v and k not in ('current_rules_text', 'image_file'):
                print(f'    {k}: {v}')
    else:
        print(f'\n  {name!r}: NOT in DB')
