import json, os, csv

base_dir = 'results/phase6_competitive/benchmark_decks'
deck_files = sorted([f for f in os.listdir(base_dir) if f.startswith('deck_') and f.endswith('.json')])

# Load Legend.csv
legend_cards = {}
with open('data/Legend.csv','r',encoding='utf-8') as fh:
    for r in csv.reader(fh):
        if r and r[0]:
            name = r[0].strip()
            color = r[1].strip() if len(r) > 1 else 'Unknown'
            legend_cards[name] = color

# Load all card DBs
all_cards = {}
for f in ['data/Unit.csv','data/Program.csv','data/Gear.csv','data/Legend.csv']:
    with open(f,'r',encoding='utf-8') as fh:
        for r in csv.reader(fh):
            if r and r[0]:
                all_cards[r[0].strip()] = f

# For each deck, check:
# 1. Legends: resolve against legend_cards
# 2. Main: check if any card in main is a legend card
# 3. Sideboard: check if any card in sideboard is a legend card
# 4. Check if main deck has legend cards (legends should NOT be in main deck)
# 5. Sideboard provenance: check if sideboard key exists, is empty, or populated

print("=" * 100)
print("FULL DECK AUDIT — Legends, Main Size, Sideboard, Card Resolution, Colour Identity")
print("=" * 100)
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
        sb_provenance = "EMPTY (supplied as {} — explicitly empty)"
    elif isinstance(sb, dict) and len(sb) > 0:
        sb_provenance = f"POPULATED ({len(sb)} distinct cards, {sb_total} total)"
    else:
        sb_provenance = f"UNKNOWN (type: {type(sb).__name__})"
    
    print(f"Deck {deck_num} ({df})")
    print(f"  Legends ({len(legends)}): {legends}")
    print(f"  Main: {len(main)} distinct cards, {main_total} total")
    print(f"  Sideboard: {sb_provenance}")
    if sb_total > 0 and isinstance(sb, dict):
        print(f"    Sideboard cards: {list(sb.keys())}")
    print(f"  Provenance: {provenance}")
    
    # Legend resolution
    legend_errors = []
    for leg in legends:
        # Try exact match
        if leg in legend_cards:
            status = f"[EXACT] {leg} → {legend_cards[leg]}"
        else:
            # Try colon→dash conversion
            leg_dash = leg.replace(': ', ' - ')
            if leg_dash in legend_cards:
                status = f"[COLON→DASH] {leg} → {legend_dash} → {legend_cards[leg_dash]}"
            else:
                status = f"[FAILED] {leg} — NOT FOUND in Legend.csv"
                legend_errors.append(leg)
        print(f"  LEGEND: {status}")
    
    # Check for legend cards in main deck (legends should NOT be in main)
    legends_in_main = []
    if isinstance(main, dict):
        for card in main.keys():
            card_norm = card.replace(': ', ' - ')
            if card in legend_cards or card_norm in legend_cards:
                legends_in_main.append(card)
    
    if legends_in_main:
        print(f"  *** WARNING: LEGEND CARDS IN MAIN DECK: {legends_in_main}")
    
    # Check for legend cards in sideboard
    legends_in_sb = []
    if isinstance(sb, dict):
        for card in sb.keys():
            card_norm = card.replace(': ', ' - ')
            if card in legend_cards or card_norm in legend_cards:
                legends_in_sb.append(card)
    
    if legends_in_sb:
        print(f"  *** WARNING: LEGEND CARDS IN SIDEBORD: {legends_in_sb}")
    
    # Colour identity from legends only
    legend_colours = set()
    for leg in legends:
        leg_norm = leg.replace(': ', ' - ')
        if leg in legend_cards:
            legend_colours.add(legend_cards[leg])
        elif leg_norm in legend_cards:
            legend_colours.add(legend_cards[leg_norm])
    
    colour_identity = "-".join(sorted(legend_colours)) if legend_colours else "UNRESOLVED"
    print(f"  COLOUR IDENTITY (from legends only): {colour_identity}")
    print()

# Section C discrepancy investigation
print("=" * 100)
print("SECTION C DISCREPANCY INVESTIGATION")
print("=" * 100)
print()

# Discrepancies from PHASE6_2_1_RECONCILIATION.md Section C
discrepancies = ["Gloria", "Kermit", "Lizzie", "N41D-07"]

for disc_name in discrepancies:
    print(f"--- {disc_name} ---")
    
    # Check in legend DB
    found_in_legends = {n: c for n, c in legend_cards.items() if disc_name.lower() in n.lower()}
    print(f"  In Legend.csv: {found_in_legends if found_in_legends else 'NOT FOUND'}")
    
    # Check in all card DBs
    found_in_all = {n: f for n, f in all_cards.items() if disc_name.lower() in n.lower()}
    print(f"  In all card DBs: {found_in_all if found_in_all else 'NOT FOUND'}")
    
    # Check in deck JSONs (legends, main, sideboard)
    found_in_decks = []
    for df in deck_files:
        with open(os.path.join(base_dir, df), 'r', encoding='utf-8') as fp:
            d = json.load(fp)
        for leg in d.get('legends', []):
            if disc_name.lower() in leg.lower():
                found_in_decks.append((df, 'legend', leg))
        main = d.get('main', {})
        if isinstance(main, dict):
            for card in main:
                if disc_name.lower() in card.lower():
                    found_in_decks.append((df, 'main', card))
        sb = d.get('sideboard', {})
        if isinstance(sb, dict):
            for card in sb:
                if disc_name.lower() in card.lower():
                    found_in_decks.append((df, 'sideboard', card))
    
    print(f"  In deck JSONs: {found_in_decks if found_in_decks else 'NOT FOUND'}")
    print()

# Check for single-legend entries (decks with fewer than 3 legends)
print("=" * 100)
print("SINGLE-LEGEND / FEW-LEGEND CHECK")
print("=" * 100)
print()

for df in deck_files:
    with open(os.path.join(base_dir, df), 'r', encoding='utf-8') as fp:
        deck = json.load(fp)
    legends = deck.get('legends', [])
    deck_num = df.split('_')[1].split('_')[0]
    if len(legends) < 3:
        print(f"  Deck {deck_num}: only {len(legends)} legends: {legends}")
    else:
        pass  # 3 legends, fine

print()
print("Done.")
