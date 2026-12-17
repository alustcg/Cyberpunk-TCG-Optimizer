import json, os

base_dir = 'results/phase6_competitive/benchmark_decks'
deck_files = sorted([f for f in os.listdir(base_dir) if f.startswith('deck_') and f.endswith('.json')])

print("=" * 80)
print("SIDEBARD PROVENANCE CLASSIFICATION - ALL 24 DECKS")
print("=" * 80)
print()

for df in deck_files:
    with open(os.path.join(base_dir, df), 'r', encoding='utf-8') as f:
        deck = json.load(f)
    
    deck_num = df.split('_')[1].split('_')[0]
    name = deck.get('name', 'N/A')
    
    # Check sideboard
    sb = deck.get('sideboard', None)
    if sb is None:
        sb_class = "NOT SUPPLIED (key absent)"
        sb_count = -1
    elif isinstance(sb, list) and len(sb) == 0:
        sb_class = "EMPTY (supplied, 0 cards)"
        sb_count = 0
    elif isinstance(sb, list) and len(sb) > 0:
        sb_class = f"POPULATED ({len(sb)} cards)"
        sb_count = len(sb)
    else:
        sb_class = f"TYPE: {type(sb).__name__} - {sb}"
        sb_count = -1
    
    # Check main deck size
    main = deck.get('main', [])
    main_size = len(main) if isinstance(main, list) else -1
    
    # Check legends
    legends = deck.get('legends', [])
    leg_count = len(legends) if isinstance(legends, list) else -1
    
    # Check for legend-type cards in main/sideboard
    legend_names_in_main = []
    for card in (main if isinstance(main, list) else []):
        if isinstance(card, dict):
            cname = card.get('card_name', card.get('name', ''))
        elif isinstance(card, str):
            cname = card
        else:
            cname = str(card)
        # Check if it looks like a legend
        if ' - ' in cname or ': ' in cname:
            if any(kw in cname for kw in ['Smasher', 'Cunningham', 'DeShawn', 'Dum Dum', 'Parker', 'Takemura', 'Arasaka', 'Welles', 'Silverhand', 'Alvarez', 'Álvarez', 'Eurodyne', 'Reyes', 'Padre', 'Palmer', 'Ward', 'Amendiares', 'Royce', 'Yakovleva', 'Vektor', 'Okada', 'V - ', 'V:']):
                legend_names_in_main.append(cname)
    
    # Also check if legends list contains the exact legend names
    # Check sideboard for legend-type cards
    legend_in_sb = []
    for card in (sb if isinstance(sb, list) else []):
        if isinstance(card, dict):
            cname = card.get('card_name', card.get('name', ''))
        elif isinstance(card, str):
            cname = card
        else:
            cname = str(card)
        if ' - ' in cname or ': ' in cname:
            if any(kw in cname for kw in ['Smasher', 'Cunningham', 'DeShawn', 'Dum Dum', 'Parker', 'Takemura', 'Arasaka', 'Welles', 'Silverhand', 'Alvarez', 'Álvarez', 'Eurodyne', 'Reyes', 'Padre', 'Palmer', 'Ward', 'Amendiares', 'Royce', 'Yakovleva', 'Vektor', 'Okada', 'V - ', 'V:']):
                legend_in_sb.append(cname)
    
    print(f"Deck {deck_num} ({name})")
    print(f"  Legends: {leg_count}")
    print(f"  Main size: {main_size}")
    print(f"  Sideboard: {sb_class}")
    if legend_names_in_main:
        print(f"  WARNING: Legend-like cards in main: {legend_names_in_main}")
    if legend_in_sb:
        print(f"  WARNING: Legend-like cards in sideboard: {legend_in_sb}")
    print()
