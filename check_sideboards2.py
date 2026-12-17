import json, os

base_dir = 'results/phase6_competitive/benchmark_decks'
deck_files = sorted([f for f in os.listdir(base_dir) if f.startswith('deck_') and f.endswith('.json')])

# Build exact legend name set from DB
import csv
legend_names = set()
with open('data/Legend.csv', 'r', encoding='utf-8') as f:
    reader = csv.reader(f)
    for row in reader:
        if row and row[0]:
            legend_names.add(row[0].strip())

print("=" * 90)
print("SIDEBORD PROVENANCE + LEGEND IN-MAIN/SB DETECTION - ALL 24 DECKS")
print("=" * 90)
print(f"Canonical legend count: {len(legend_names)}")
print()

for df in deck_files:
    with open(os.path.join(base_dir, df), 'r', encoding='utf-8') as f:
        deck = json.load(f)
    
    deck_num = df.split('_')[1].split('_')[0]
    
    # Legends from the legends field
    legends = deck.get('legends', [])
    leg_count = len(legends) if isinstance(legends, list) else -1
    
    # Main deck
    main = deck.get('main', [])
    main_size = len(main) if isinstance(main, list) else -1
    
    # Sideboard - check the actual type and content
    sb = deck.get('sideboard', None)
    sb_key_present = 'sideboard' in deck
    
    if not sb_key_present:
        sb_class = "NOT SUPPLIED (key absent)"
        sb_count = -1
    elif isinstance(sb, list):
        sb_count = len(sb)
        sb_class = f"EMPTY (supplied, 0 cards)" if sb_count == 0 else f"POPULATED ({sb_count} cards)"
    elif isinstance(sb, dict):
        sb_count = len(sb)
        sb_class = f"DICT with {sb_count} entries: {list(sb.keys())}"
    else:
        sb_class = f"TYPE: {type(sb).__name__} = {sb}"
        sb_count = -1
    
    # Detect legend cards appearing in main deck (exact DB name match or partial)
    legends_in_main = []
    if isinstance(main, list):
        for card in main:
            if isinstance(card, dict):
                cname = card.get('card_name', card.get('name', ''))
            elif isinstance(card, str):
                cname = card
            else:
                cname = str(card)
            # Exact match against DB legend names
            if cname in legend_names:
                legends_in_main.append(cname)
            # Partial match (legend first name)
            else:
                for ln in legend_names:
                    first_part = ln.split(' - ')[0].split(': ')[0].strip()
                    if first_part and first_part in cname and (' - ' in cname or ': ' in cname):
                        legends_in_main.append(f"{cname} [partial match of {ln}]")
    
    # Detect legend cards in sideboard
    legends_in_sb = []
    if isinstance(sb, list):
        for card in sb:
            if isinstance(card, dict):
                cname = card.get('card_name', card.get('name', ''))
            elif isinstance(card, str):
                cname = card
            else:
                cname = str(card)
            if cname in legend_names:
                legends_in_sb.append(cname)
    
    print(f"Deck {deck_num} ({df})")
    print(f"  Legends field: {leg_count}")
    if isinstance(legends, list):
        for lg in legends:
            if isinstance(lg, dict):
                print(f"    - {lg.get('card_name', lg.get('name','?'))}")
            else:
                print(f"    - {lg}")
    print(f"  Main size: {main_size}")
    print(f"  Sideboard: {sb_class}")
    if legends_in_main:
        print(f"  *** WARNING: LEGEND CARDS IN MAIN DECK: {legends_in_main}")
    if legends_in_sb:
        print(f"  *** WARNING: LEGEND CARDS IN SIDEBORD: {legends_in_sb}")
    print()
