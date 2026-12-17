import json, os, csv

base_dir = 'results/phase6_competitive/benchmark_decks'
deck_files = sorted([f for f in os.listdir(base_dir) if f.startswith('deck_') and f.endswith('.json')])

# Load Legend.csv with correct colour column (index 9 = ram_colour)
legend_cards = {}  # name -> colour
with open('data/Legend.csv','r',encoding='utf-8') as fh:
    reader = csv.reader(fh)
    header = next(reader)
    for r in reader:
        if r and r[0]:
            name = r[0].strip()
            color = r[9].strip()
            legend_cards[name] = color

# Load all card DBs for resolution checks
all_cards = {}
for fname in ['data/Unit.csv','data/Program.csv','data/Gear.csv','data/Legend.csv']:
    with open(fname,'r',encoding='utf-8') as fh:
        reader = csv.reader(fh)
        header = next(reader)
        for r in reader:
            if r and r[0]:
                all_cards[r[0].strip()] = fname.replace('data/','').replace('.csv','')

print("=" * 110)
print("PHASE 6.2.2 — FULL DECK AUDIT (24 decks)")
print("=" * 110)
print()

for df in deck_files:
    with open(os.path.join(base_dir, df), 'r', encoding='utf-8') as fp:
        deck = json.load(fp)
    
    deck_num = df.split('_')[1].split('_')[0]
    legends = deck.get('legends', [])
    main = deck.get('main', {})
    sb = deck.get('sideboard', {})
    provenance = deck.get('_provenance', {})
    
    main_total = sum(main.values()) if isinstance(main, dict) else len(main)
    sb_total = sum(sb.values()) if isinstance(sb, dict) else len(sb)
    
    # Sideboard provenance classification
    if 'sideboard' not in deck:
        sb_provenance = "MISSING (key not present in JSON)"
    elif isinstance(sb, dict) and len(sb) == 0:
        sb_provenance = "EMPTY (key present, value {} — explicitly empty)"
    elif isinstance(sb, dict) and len(sb) > 0:
        sb_provenance = f"POPULATED ({len(sb)} distinct cards, {sb_total} total)"
    else:
        sb_provenance = f"UNKNOWN (type: {type(sb).__name__})"
    
    print(f"Deck {deck_num}  [{df}]")
    print(f"  Legends ({len(legends)}):")
    
    # Legend resolution + colour
    legend_colours = set()
    for leg in legends:
        if leg in legend_cards:
            c = legend_cards[leg]
            status = f"[EXACT] {leg} → {c}"
            legend_colours.add(c)
        else:
            leg_dash = leg.replace(': ', ' - ')
            if leg_dash in legend_cards:
                c = legend_cards[leg_dash]
                status = f"[COLON→DASH] {leg} → {leg_dash} → {c}"
                legend_colours.add(c)
            else:
                status = f"[FAILED] {leg} — NOT FOUND in Legend.csv"
                legend_colours.add("UNRESOLVED")
        print(f"    {status}")
    
    colour_identity = " + ".join(sorted(legend_colours)) if legend_colours else "UNRESOLVED"
    if "UNRESOLVED" in legend_colours:
        colour_identity += " [HAS UNRESOLVED LEGEND]"
    
    print(f"  COLOUR IDENTITY (from legends only): {colour_identity}")
    print(f"  Main: {len(main)} distinct cards, {main_total} total")
    print(f"  Sideboard: {sb_provenance}")
    if sb_total > 0 and isinstance(sb, dict):
        sb_display = {k: v for k, v in sb.items()}
        print(f"    Sideboard cards: {sb_display}")
    if provenance:
        print(f"  Provenance: {provenance}")
    print()

print("=" * 110)
print("SECTION C DISCREPANCY INVESTIGATION")
print("=" * 110)
print()

discrepancies = ["Gloria", "Kermit", "Lizzie", "N41D-07"]
for disc_name in discrepancies:
    print(f"--- {disc_name} ---")
    found_in_legends = {n: c for n, c in legend_cards.items() if disc_name.lower() in n.lower()}
    print(f"  In Legend.csv: {found_in_legends if found_in_legends else 'NOT FOUND'}")
    found_in_all = {n: f for n, f in all_cards.items() if disc_name.lower() in n.lower()}
    print(f"  In all card DBs: {found_in_all if found_in_all else 'NOT FOUND'}")
    
    found_in_decks = []
    for df2 in deck_files:
        with open(os.path.join(base_dir, df2), 'r', encoding='utf-8') as fp2:
            d = json.load(fp2)
        for leg in d.get('legends', []):
            if disc_name.lower() in leg.lower():
                found_in_decks.append((df2, 'legend', leg))
        main2 = d.get('main', {})
        if isinstance(main2, dict):
            for card in main2:
                if disc_name.lower() in card.lower():
                    found_in_decks.append((df2, 'main', card))
        sb2 = d.get('sideboard', {})
        if isinstance(sb2, dict):
            for card in sb2:
                if disc_name.lower() in card.lower():
                    found_in_decks.append((df2, 'sideboard', card))
    print(f"  In deck JSONs: {found_in_decks if found_in_decks else 'NOT FOUND'}")
    print()

print("=" * 110)
print("LEGEND-IN-MAIN CHECK (all 24 decks)")
print("=" * 110)
print()
any_found = False
for df in deck_files:
    with open(os.path.join(base_dir, df), 'r', encoding='utf-8') as fp:
        deck = json.load(fp)
    main = deck.get('main', {})
    sb = deck.get('sideboard', {})
    deck_num = df.split('_')[1].split('_')[0]
    
    legends_in_main = []
    if isinstance(main, dict):
        for card in main.keys():
            if card in legend_cards:
                legends_in_main.append((card, 'exact'))
            elif card.replace(': ', ' - ') in legend_cards:
                legends_in_main.append((card, 'colon→dash'))
    legends_in_sb = []
    if isinstance(sb, dict):
        for card in sb.keys():
            if card in legend_cards:
                legends_in_sb.append((card, 'exact'))
            elif card.replace(': ', ' - ') in legend_cards:
                legends_in_sb.append((card, 'colon→dash'))
    
    if legends_in_main or legends_in_sb:
        any_found = True
        print(f"  Deck {deck_num}: legends_in_main={legends_in_main}, legends_in_sb={legends_in_sb}")
if not any_found:
    print("  No legend cards found in any main or sideboard. All clean.")
print()
print("Done.")
