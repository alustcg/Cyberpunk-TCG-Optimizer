"""READ-ONLY: Full DB records + separator audit + code-path trace."""
import csv, pathlib, json

DATA = pathlib.Path('data')
DECKS = pathlib.Path('results/phase6_competitive/benchmark_decks')

# ── 1. Full DB records for the 3 matched cards ──────────────────────────
targets = [
    'Delamain - Rideshare AI',
    'Meredith Stout - Stone Cold Corpo',
    "Dying Night - V's Pistol",
]

print('=' * 72)
print('1. FULL DATABASE RECORDS (all columns)')
print('=' * 72)
for fname in ['Gear.csv', 'Legend.csv', 'Program.csv', 'Unit.csv']:
    p = DATA / fname
    with open(p, encoding='utf-8-sig') as f:
        for row in csv.DictReader(f):
            cn = row.get('card_name', '').strip()
            if cn in targets:
                print(f'\n  FILE: {fname}')
                for k, v in sorted(row.items()):
                    if v and k != 'current_rules_text':
                        print(f'    {k}: {v}')
                    elif k == 'current_rules_text' and v:
                        print(f'    current_rules_text: {v[:80]}...')
                print()

# ── 2. Uniqueness: does each colon name map to exactly ONE hyphen name? ─
print('=' * 72)
print('2. UNIQUENESS CHECK (colon name -> exactly one DB record)')
print('=' * 72)

colon_names = [
    'Delamain: Rideshare AI',
    'Meredith Stout: Stone Cold Corpo',
    "Dying Night: V's Pistol",
]

all_db_names = {}
for fname in ['Gear.csv', 'Legend.csv', 'Program.csv', 'Unit.csv']:
    with open(DATA / fname, encoding='utf-8-sig') as f:
        for row in csv.DictReader(f):
            cn = row.get('card_name', '').strip()
            if cn:
                all_db_names.setdefault(cn, []).append(fname)

for cn in colon_names:
    hyphen = cn.replace(': ', ' - ')
    # Check: any OTHER DB names that could also match?
    key = cn.split(':')[0].strip()  # e.g. 'Delamain'
    suffix = cn.split(': ')[1].strip() if ': ' in cn else ''
    candidates = [n for n in all_db_names if key.lower() in n.lower() and suffix.lower() in n.lower()]
    print(f'\n  Colon name: {cn!r}')
    print(f'    Hyphen variant: {hyphen!r} -> {"FOUND in " + ",".join(all_db_names.get(hyphen,[])) if hyphen in all_db_names else "NOT FOUND"}')
    print(f'    All DB cards containing both {key!r} and {suffix!r}: {candidates}')
    print(f'    Unambiguous: {"YES" if len(candidates) == 1 else "NO - multiple candidates"}')

# ── 3. Separator audit: ALL colon-separated names in ALL 12 decks ───────
print('\n' + '=' * 72)
print('3. SEPARATOR AUDIT: colon-separated names in ALL decks')
print('=' * 72)

for i in range(1, 20):
    deck_files = list(DECKS.glob(f'deck_{i:02d}_*.json'))
    if not deck_files:
        continue
    d = json.loads(deck_files[0].read_text(encoding='utf-8'))
    colon_cards = []
    hyphen_cards = []
    for section in ['legends', 'main', 'sideboard']:
        for c in d.get(section, []):
            if ': ' in c:
                colon_cards.append((section, c))
            elif ' - ' in c:
                hyphen_cards.append((section, c))
    if colon_cards:
        print(f'\n  Deck {i:02d}: {len(colon_cards)} colon, {len(hyphen_cards)} hyphen')
        for sec, c in colon_cards:
            hyphen_variant = c.replace(': ', ' - ')
            in_db = hyphen_variant in all_db_names
            colon_in_db = c in all_db_names
            print(f'    [{sec}] {c!r}')
            print(f'      colon in DB: {colon_in_db}  |  hyphen in DB: {in_db}')
    else:
        print(f'\n  Deck {i:02d}: 0 colon, {len(hyphen_cards)} hyphen (all clean)')

# ── 4. How does the card lookup code work? ──────────────────────────────
print('\n' + '=' * 72)
print('4. CARD LOOKUP CODE PATH')
print('=' * 72)
print('\n  (reading source files for line references)')
