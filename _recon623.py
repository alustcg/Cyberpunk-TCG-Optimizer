import json, csv, os, importlib.util, re

os.chdir(os.path.dirname(os.path.abspath(__file__)))

# Load all cards
cards = {}
legend_rows = []
for fn in ['Unit.csv', 'Program.csv', 'Gear.csv', 'Legend.csv']:
    with open(f'data/{fn}', newline='', encoding='utf-8') as f:
        for row in csv.reader(f):
            if not row or row[0].strip().lower() == 'card_name':
                continue
            name = row[0].strip()
            color = row[9].strip() if len(row) > 9 else ''
            cards[name] = (fn, color)
            if fn == 'Legend.csv':
                legend_rows.append((name, color))

# Build canonical lookup (colon -> dash, normalized spaces)
def norm(s):
    return re.sub(r'\s+', ' ', s).strip()

def canon(name):
    name = norm(name)
    name = name.replace(':', ' - ')
    return norm(name)

resolved = {}
for name, (src, color) in cards.items():
    c = canon(name)
    resolved[c] = (src, color)

# The user-corrected Jackie name (GitHub authoritative)
CORRECTED_JACKIE = 'Jackie Welles - Pour One Out For Me'
# Stale local name
STALE_JACKIE = 'Jackie Welles - Pour One Out'

# Add the corrected Jackie to resolved if not present
if CORRECTED_JACKIE not in resolved:
    # Find the stale entry to get its colour
    stale_entry = resolved.get(STALE_JACKIE)
    if stale_entry:
        resolved[CORRECTED_JACKIE] = stale_entry
    else:
        resolved[CORRECTED_JACKIE] = ('Legend.csv', 'Blue')  # known Blue

print(f'Loaded {len(cards)} unique cards, {len(legend_rows)} legend rows')
print(f'Unique legend names: {len(set(n for n, _ in legend_rows))}')
print(f'Jackie corrected in resolved: {CORRECTED_JACKIE in resolved}')
print()

def canon_list(lst):
    return [canon(x) for x in lst]

def load_submissions(path):
    spec = importlib.util.spec_from_file_location('sub', path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if hasattr(mod, 'SUBMISSIONS'):
        return mod.SUBMISSIONS
    if hasattr(mod, 'SUBMISSIONS_62'):
        return mod.SUBMISSIONS_62
    for attr in dir(mod):
        val = getattr(mod, attr)
        if isinstance(val, list) and len(val) > 0 and isinstance(val[0], dict):
            return val
    raise AttributeError(f'No submissions list found in {path}')

def check(sub):
    no = sub['submission_no']
    legends = sub['legends']
    legend_issues = []
    legend_colors = []
    for lg in legends:
        c = canon(lg)
        if c in resolved:
            legend_colors.append(resolved[c][1])
        else:
            legend_issues.append(f'UNRESOLVED legend: {lg}')

    main = []
    if 'main' in sub:
        main = sub['main']
    else:
        for k in ['units', 'gears', 'programs']:
            for name, qty in sub.get(k, []):
                main.append((name, qty))

    main_total = sum(q for _, q in main)
    side = sub.get('sideboard', [])
    side_total = sum(q for _, q in side)
    main_names = set(n for n, q in main if q > 0)
    legend_names_set = set(canon_list(legends))
    overlap = main_names & legend_names_set
    side_in_main = [n for n, q in side if q > 0 and canon(n) in set(canon(m) for m in main_names)]
    unknown_main = [n for n in main_names if canon(n) not in resolved]
    unknown_side = [n for n, q in side if q > 0 and canon(n) not in resolved]

    return {
        'no': no,
        'legends': legends,
        'legend_colors': legend_colors,
        'legend_issues': legend_issues,
        'main_total': main_total,
        'side_total': side_total,
        'side_unique': len(set(n for n, q in side if q > 0)),
        'legend_in_main': sorted(overlap),
        'side_in_main': side_in_main,
        'unknown_main': unknown_main,
        'unknown_side': unknown_side,
        'has_sideboard_key': 'sideboard' in sub,
    }

sub1 = load_submissions('results/phase6_competitive/benchmark_decks/_submissions.py')
sub2 = load_submissions('results/phase6_competitive/benchmark_decks/_submissions_62.py')

print('=== DECKS 01-13 (Phase 6.1) ===')
for sub in sub1:
    if sub['submission_no'] > 13:
        continue
    r = check(sub)
    print(f"deck_{r['no']:02d}: main={r['main_total']} side={r['side_total']} sideboard_key={r['has_sideboard_key']}")
    if r['legend_issues']:
        print('  LEGEND ISSUES:', r['legend_issues'])
    if r['legend_in_main']:
        print('  LEGEND IN MAIN:', r['legend_in_main'])
    if r['unknown_main']:
        print('  UNKNOWN MAIN:', r['unknown_main'])
    if r['unknown_side']:
        print('  UNKNOWN SIDE:', r['unknown_side'])
    if r['side_in_main']:
        print('  SIDE IN MAIN:', r['side_in_main'])
    print('  legend colors:', r['legend_colors'])

print()
print('=== DECKS 14-24 (Phase 6.2) ===')
for sub in sub2:
    r = check(sub)
    print(f"deck_{r['no']:02d}: main={r['main_total']} side={r['side_total']} sideboard_key={r['has_sideboard_key']}")
    if r['legend_issues']:
        print('  LEGEND ISSUES:', r['legend_issues'])
    if r['legend_in_main']:
        print('  LEGEND IN MAIN:', r['legend_in_main'])
    if r['unknown_main']:
        print('  UNKNOWN MAIN:', r['unknown_main'])
    if r['unknown_side']:
        print('  UNKNOWN SIDE:', r['unknown_side'])
    if r['side_in_main']:
        print('  SIDE IN MAIN:', r['side_in_main'])
    print('  legend colors:', r['legend_colors'])
