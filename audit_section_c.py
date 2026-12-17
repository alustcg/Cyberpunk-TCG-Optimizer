import json, os, csv

base_dir = 'results/phase6_competitive/benchmark_decks'
deck_files = sorted([f for f in os.listdir(base_dir) if f.startswith('deck_') and f.endswith('.json')])

# Build all card names from DB with their source file
all_cards = {}  # name -> (file, row)
for f in ['data/Unit.csv','data/Program.csv','data/Gear.csv','data/Legend.csv']:
    with open(f,'r',encoding='utf-8') as fh:
        for i, r in enumerate(csv.reader(fh)):
            if r and r[0]:
                all_cards[r[0].strip()] = f

legend_names = set()
with open('data/Legend.csv','r',encoding='utf-8') as fh:
    for r in csv.reader(fh):
        if r and r[0]:
            legend_names.add(r[0].strip())

print("=" * 100)
print("SECTION C DISCREPANCY INVESTIGATION")
print("=" * 100)
print()

# Discrepancies from PHASE6_2_1_RECONCILIATION.md Section C
discrepancies = [
    ("Gloria", "Gloria", "Section C discrepancy"),
    ("Kermit", "Kermit", "Section C discrepancy"),
    ("Lizzie", "Lizzie", "Section C discrepancy"),
    ("N41D-07", "N41D-07", "Section C discrepancy"),
]

# Search for these names in all card DBs and deck JSONs
for disc_name, search_term, source in discrepancies:
    print(f"--- {disc_name} ---")
    
    # Check all card DBs
    found_in_db = [name for name in all_cards if search_term.lower() in name.lower()]
    print(f"  In card DBs: {found_in_db if found_in_db else 'NOT FOUND'}")
    
    # Check deck JSONs
    found_in_decks = []
    for df in deck_files:
        with open(os.path.join(base_dir, df), 'r', encoding='utf-8') as fp:
            deck = json.load(fp)
        # Check legends
        for leg in deck.get('legends', []):
            if search_term.lower() in leg.lower():
                found_in_decks.append((df, 'legend', leg))
        # Check main
        main = deck.get('main', {})
        if isinstance(main, dict):
            for card in main:
                if search_term.lower() in card.lower():
                    found_in_decks.append((df, 'main', card))
        # Check sideboard
        sb = deck.get('sideboard', {})
        if isinstance(sb, dict):
            for card in sb:
                if search_term.lower() in card.lower():
                    found_in_decks.append((df, 'sideboard', card))
    
    print(f"  In deck JSONs: {found_in_decks if found_in_decks else 'NOT FOUND'}")
    print()

# Now check all deck JSONs for legend cards appearing in main deck
print("=" * 100)
print("LEGEND CARDS IN MAIN DECK CHECK (all 24 decks)")
print("=" * 100)
print()

for df in deck_files:
    with open(os.path.join(base_dir, df), 'r', encoding='utf-8') as fp:
        deck = json.load(fp)
    
    deck_num = df.split('_')[1].split('_')[0]
    main = deck.get('main', {})
    legends = deck.get('legends', [])
    
    if not isinstance(main, dict):
        print(f"Deck {deck_num}: main is not a dict ({type(main).__name__})")
        continue
    
    legends_in_main = []
    for card in main.keys():
        card_dash = card.replace(': ', ' - ')
        card_colon = card.replace(' - ', ': ')
        if card in legend_names or card_dash in legend_names or card_colon in legend_names:
            legends_in_main.append(card)
    
    if legends_in_main:
        print(f"*** Deck {deck_num} ({df}): LEGEND CARDS IN MAIN: {legends_in_main}")
    
    # Also check sideboard
    sb = deck.get('sideboard', {})
    if isinstance(sb, dict):
        legends_in_sb = []
        for card in sb.keys():
            card_dash = card.replace(': ', ' - ')
            card_colon = card.replace(' - ', ': ')
            if card in legend_names or card_dash in legend_names or card_colon in legend_names:
                legends_in_sb.append(card)
        if legends_in_sb:
            print(f"*** Deck {deck_num} ({df}): LEGEND CARDS IN SIDEBORD: {legends_in_sb}")

print()
print("Done. If no legends found in main/sideboard, all clean.")
