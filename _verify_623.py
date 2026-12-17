"""Phase 6.2.3 — comprehensive source-grounded verification of all 24 decks."""
import csv, json, os

BASE = os.path.dirname(os.path.abspath(__file__))

# ── Load card DB (CSVs use 'card_name' as column 0) ──────────────────────
db = {}
legend_db = {}  # name -> row dict (for colour/RAM checks)
for fname, cat in [("Unit.csv","unit"),("Program.csv","program"),
                   ("Gear.csv","gear"),("Legend.csv","legend")]:
    path = os.path.join(BASE, "data", fname)
    with open(path, newline='', encoding='utf-8') as f:
        rows = list(csv.reader(f))
    header = rows[0]
    name_col = header[0]  # 'card_name'
    rc_col = header.index('ram_colour') if 'ram_colour' in header else None
    for r in rows[1:]:
        name = r[0].strip() if r else ''
        if name:
            db[name] = {'cat': cat, 'row': r, 'name_col': name_col}
            if cat == 'legend':
                colour = r[rc_col].strip() if rc_col is not None and rc_col < len(r) else ''
                legend_db[name] = {'colour': colour, 'row': r}

print(f"Loaded {len(db)} unique cards ({len(legend_db)} legends)")
print(f"Legend.csv sample colours: {list(legend_db.items())[:3]}")

# ── Load all 24 deck JSONs (filenames include colour suffix) ─────────────
decks = {}
deck_files = []
for fname in sorted(os.listdir(os.path.join(BASE, "results/phase6_competitive/benchmark_decks"))):
    if fname.startswith("deck_") and fname.endswith(".json"):
        deck_files.append(fname)
for fname in deck_files:
    # extract deck number from filename like "deck_01_Red-Yellow.json"
    parts = fname.split("_")
    if len(parts) >= 2:
        deck_no = int(parts[1])
        path = os.path.join(BASE, "results/phase6_competitive/benchmark_decks", fname)
        with open(path, encoding='utf-8') as f:
            d = json.load(f)
        d['_filename'] = fname
        decks[deck_no] = d

print(f"Loaded {len(decks)} deck JSONs")

# ── Load submission files ────────────────────────────────────────────────
# _submissions.py: decks 01-14, schema: legends, units, gears, programs (NO sideboard key)
# _submissions_62.py: decks 14-24, schema: legends, main (list of tuples), sideboard (list of tuples or empty)

# ── Verification results ─────────────────────────────────────────────────
results = []
for i in range(1, 25):
    d = decks[i]
    legends = d.get('legends', [])
    main = d.get('main', {})
    side = d.get('sideboard', {})
    prov = d.get('_provenance', {})
    
    r = {'deck': i, 'legends': [], 'legend_issues': [], 'main_cards': [],
         'main_issues': [], 'side_cards': [], 'side_issues': [],
         'main_size': sum(main.values()) if main else 0,
         'side_size': sum(side.values()) if side else 0,
         'prov': prov}
    
    # ── Legend resolution (check Legend.csv specifically) ──
    for lg in legends:
        if lg in legend_db:
            r['legends'].append({'name': lg, 'status': 'RESOLVED', 'colour': legend_db[lg]['colour']})
        else:
            # try colon->dash conversion
            alt = lg.replace(': ', ' - ')
            if alt in legend_db:
                r['legends'].append({'name': lg, 'status': 'NEAR_MISS', 'resolved_to': alt, 'colour': legend_db[alt]['colour']})
            else:
                r['legends'].append({'name': lg, 'status': 'NOT_FOUND'})
            r['legend_issues'].append(f"legend '{lg}' not in Legend.csv")
    
    # ── Main card resolution ──
    for card, qty in sorted(main.items()):
        if card in db:
            r['main_cards'].append({'name': card, 'qty': qty, 'status': 'RESOLVED'})
        else:
            alt = card.replace(': ', ' - ')
            if alt in db:
                r['main_cards'].append({'name': card, 'qty': qty, 'status': 'NEAR_MISS', 'resolved_to': alt})
            else:
                r['main_cards'].append({'name': card, 'qty': qty, 'status': 'NOT_FOUND'})
                r['main_issues'].append(f"main '{card}' (qty {qty}) not in DB")
    
    # ── Sideboard resolution ──
    for card, qty in sorted(side.items()):
        if card in db:
            r['side_cards'].append({'name': card, 'qty': qty, 'status': 'RESOLVED'})
        else:
            alt = card.replace(': ', ' - ')
            if alt in db:
                r['side_cards'].append({'name': card, 'qty': qty, 'status': 'NEAR_MISS', 'resolved_to': alt})
            else:
                r['side_cards'].append({'name': card, 'qty': qty, 'status': 'NOT_FOUND'})
                r['side_issues'].append(f"side '{card}' (qty {qty}) not in DB")
    
    results.append(r)

# ── Print summary ────────────────────────────────────────────────────────
print("\n" + "="*80)
print("PHASE 6.2.3 — COMPREHENSIVE VERIFICATION SUMMARY")
print("="*80)

for r in results:
    i = r['deck']
    lg_status = [l['status'] for l in r['legends']]
    main_status = [m['status'] for m in r['main_cards']]
    side_status = [s['status'] for s in r['side_cards']]
    
    all_resolved = all(s == 'RESOLVED' for s in lg_status + main_status + side_status)
    all_near_miss = all(s in ('RESOLVED','NEAR_MISS') for s in lg_status + main_status + side_status)
    
    print(f"\n--- deck_{i:02d} ---")
    print(f"  Legends ({len(lg_status)}): {', '.join(lg_status)}")
    for lg in r['legends']:
        if lg['status'] != 'RESOLVED':
            print(f"    !! {lg['name']} -> {lg.get('resolved_to','NOT_FOUND')}")
    print(f"  Main ({len(main_status)} unique, {r['main_size']} total): "
          f"{'ALL RESOLVED' if all(s=='RESOLVED' for s in main_status) else 'ISSUES'}")
    for m in r['main_cards']:
        if m['status'] != 'RESOLVED':
            print(f"    !! {m['name']} (qty {m['qty']}) -> {m.get('resolved_to','NOT_FOUND')}")
    if r['side_cards']:
        print(f"  Sideboard ({len(side_status)} unique, {r['side_size']} total): "
              f"{'ALL RESOLVED' if all(s=='RESOLVED' for s in side_status) else 'ISSUES'}")
    else:
        print(f"  Sideboard: EMPTY")
    for s in r['side_cards']:
        if s['status'] != 'RESOLVED':
            print(f"    !! {s['name']} (qty {s['qty']}) -> {s.get('resolved_to','NOT_FOUND')}")
    if r['main_issues'] or r['side_issues'] or r['legend_issues']:
        print(f"  ISSUES: {r['legend_issues'] + r['main_issues'] + r['side_issues']}")
    
    # main size check
    ms = r['main_size']
    if not (40 <= ms <= 50):
        print(f"  !! MAIN SIZE OUT OF RANGE: {ms} (need 40-50)")
    
    # sideboard size check (0 or 7)
    ss = r['side_size']
    if ss != 0 and ss != 7:
        print(f"  !! SIDEBOARD SIZE INVALID: {ss} (need 0 or 7)")

# ── Special checks ───────────────────────────────────────────────────────
print("\n" + "="*80)
print("SPECIAL CHECKS")
print("="*80)

# Deck 16: explicitly empty sideboard?
d16 = decks[16]
print(f"\ndeck_16 sideboard key present: {'sideboard' in d16}")
print(f"deck_16 sideboard value: {d16.get('sideboard')}")

# Deck 22: one-card sideboard?
d22 = decks[22]
sb22 = d22.get('sideboard', {})
print(f"\ndeck_22 sideboard: {sb22} (total={sum(sb22.values()) if sb22 else 0})")

# Deck 20: legend-named unit cards in main
d20 = decks[20]
main20 = d20.get('main', {})
print(f"\ndeck_20 main cards:")
for card, qty in sorted(main20.items()):
    if card in db:
        info = db[card]
        if info['cat'] == 'legend':
            print(f"  LEGEND CARD IN MAIN: {card} (qty {qty})")
        # also check if it's a unit with legend-like name
        # check for known legend-named units
    else:
        alt = card.replace(': ', ' - ')
        if alt in db:
            info = db[alt]
            if info['cat'] == 'legend':
                print(f"  LEGEND CARD IN MAIN (near-miss): {card} -> {alt} (qty {qty})")

# Check all decks for legend cards in main/sideboard
print("\nLegend cards appearing in main or sideboard across all decks:")
found = False
for i in range(1, 25):
    d = decks[i]
    main = d.get('main', {})
    side = d.get('sideboard', {})
    for card, qty in main.items():
        if card in db and db[card]['cat'] == 'legend':
            print(f"  deck_{i:02d} MAIN: {card} (qty {qty})")
            found = True
        else:
            alt = card.replace(': ', ' - ')
            if alt in db and db[alt]['cat'] == 'legend':
                print(f"  deck_{i:02d} MAIN (near-miss): {card} -> {alt} (qty {qty})")
                found = True
    for card, qty in side.items():
        if card in db and db[card]['cat'] == 'legend':
            print(f"  deck_{i:02d} SIDE: {card} (qty {qty})")
            found = True
        else:
            alt = card.replace(': ', ' - ')
            if alt in db and db[alt]['cat'] == 'legend':
                print(f"  deck_{i:02d} SIDE (near-miss): {card} -> {alt} (qty {qty})")
                found = True
if not found:
    print("  (none found)")

# ── Phase 6.1 vs 6.2 provenance ──────────────────────────────────────────
print("\n" + "="*80)
print("PROVENANCE / PHASE ASSIGNMENT")
print("="*80)
for i in range(1, 25):
    d = decks[i]
    prov = d.get('_provenance', {})
    phase = prov.get('phase', '?')
    sb = d.get('sideboard')
    sb_type = type(sb).__name__ if sb is not None else 'absent'
    sb_val = len(sb) if isinstance(sb, dict) else (len(sb) if isinstance(sb, list) else sb)
    print(f"  deck_{i:02d}: phase={phase}, sideboard_type={sb_type}, sideboard_len={sb_val}")
