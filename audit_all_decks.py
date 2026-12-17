import json, os, csv

base_dir = 'results/phase6_competitive/benchmark_decks'
deck_files = sorted([f for f in os.listdir(base_dir) if f.startswith('deck_') and f.endswith('.json')])

# Build all card names from DB
all_names = {}  # name -> file
for f in ['data/Unit.csv','data/Program.csv','data/Gear.csv','data/Legend.csv']:
    with open(f,'r',encoding='utf-8') as fh:
        for r in csv.reader(fh):
            if r and r[0]:
                all_names[r[0].strip()] = f

legend_names = set()
with open('data/Legend.csv','r',encoding='utf-8') as fh:
    for r in csv.reader(fh):
        if r and r[0]:
            legend_names.add(r[0].strip())

print("=" * 100)
print("COMPREHENSIVE AUDIT OF ALL 24 DECKS")
print("=" * 100)
print()

for df in deck_files:
    with open(os.path.join(base_dir, df), 'r', encoding='utf-8') as fp:
        deck = json.load(fp)
    
    deck_num = df.split('_')[1].split('_')[0]
    legends = deck.get('legends', [])
    main = deck.get('main', {})
    sideboard = deck.get('sideboard', None)
    provenance = deck.get('_provenance', {})
    
    main_size = sum(main.values()) if isinstance(main, dict) else (len(main) if isinstance(main, list) else 0)
    
    # Sideboard classification
    if sideboard is None:
        sb_status = "NOT SUPPLIED (key absent)"
        sb_count = -1
    elif isinstance(sideboard, dict):
        sb_count = sum(sideboard.values())
        sb_status = f"EMPTY (0 cards)" if sb_count == 0 else f"POPULATED ({sb_count} cards)"
    elif isinstance(sideboard, list):
        sb_count = len(sideboard)
        sb_status = f"EMPTY (0 cards)" if sb_count == 0 else f"POPULATED ({sb_count} cards)"
    else:
        sb_status = f"UNKNOWN TYPE: {type(sideboard).__name__}"
        sb_count = -1
    
    print(f"--- Deck {deck_num} ({df}) ---")
    print(f"  Legends ({len(legends)}): {legends}")
    print(f"  Main size: {main_size}")
    print(f"  Sideboard: {sb_status}")
    print(f"  Provenance: {provenance}")
    
    # Check legend resolution
    print(f"  LEGEND RESOLUTION:")
    for leg in legends:
        # Normalize: try exact, colon->dash, dash->colon
        leg_dash = leg.replace(': ', ' - ')
        leg_colon = leg.replace(' - ', ': ')
        
        if leg in all_names:
            status = f"EXACT"
        elif leg_dash in all_names:
            status = f"DASH→({leg_dash})"
        elif leg_colon in all_names:
            status = f"COLON→({leg_colon})"
        else:
            status = "NOT FOUND"
        
        if leg in legend_names or leg_dash in legend_names:
            is_legend = "LEGEND"
        else:
            is_legend = "NOT A LEGEND"
        
        print(f"    [{status}] [{is_legend}] {leg}")
    
    # Check for unresolved main deck cards
    unresolved_main = []
    for card, count in (main.items() if isinstance(main, dict) else []):
        if card not in all_names:
            card_dash = card.replace(': ', ' - ')
            if card_dash not in all_names:
                unresolved_main.append((card, count))
    
    if unresolved_main:
        print(f"  *** UNRESOLVED MAIN CARDS: {unresolved_main}")
    
    # Check for legend cards in main deck
    legends_in_main = []
    for card in (main.keys() if isinstance(main, dict) else []):
        card_dash = card.replace(': ', ' - ')
        if card in legend_names or card_dash in legend_names:
            legends_in_main.append(card)
    
    if legends_in_main:
        print(f"  *** LEGEND CARDS IN MAIN DECK: {legends_in_main}")
    
    # Check for legend cards in sideboard
    legends_in_sb = []
    if isinstance(sideboard, dict):
        for card in sideboard.keys():
            card_dash = card.replace(': ', ' - ')
            if card in legend_names or card_dash in legend_names:
                legends_in_sb.append(card)
    elif isinstance(sideboard, list):
        for card in sideboard:
            if isinstance(card, str):
                card_dash = card.replace(': ', ' - ')
                if card in legend_names or card_dash in legend_names:
                    legends_in_sb.append(card)
    
    if legends_in_sb:
        print(f"  *** LEGEND CARDS IN SIDEBORD: {legends_in_sb}")
    
    # Check for unresolved sideboard cards
    if isinstance(sideboard, dict):
        unresolved_sb = []
        for card, count in sideboard.items():
            if card not in all_names:
                card_dash = card.replace(': ', ' - ')
                if card_dash not in all_names:
                    unresolved_sb.append((card, count))
        if unresolved_sb:
            print(f"  *** UNRESOLVED SIDEBORD CARDS: {unresolved_sb}")
    elif isinstance(sideboard, list) and sideboard:
        unresolved_sb = []
        for card in sideboard:
            if isinstance(card, str) and card not in all_names:
                card_dash = card.replace(': ', ' - ')
                if card_dash not in all_names:
                    unresolved_sb.append(card)
        if unresolved_sb:
            print(f"  *** UNRESOLVED SIDEBORD CARDS: {unresolved_sb}")
    
    print()
