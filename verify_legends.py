import csv, json, os

# Load canonical legends
legends = {}
with open('data/Legend.csv', 'r', encoding='utf-8-sig') as f:
    reader = csv.DictReader(f)
    for row in reader:
        name = row['card_name']
        color = row['ram_colour']
        legends[name] = color

print(f"Canonical legends count: {len(legends)}")
print()

# Build a lookup by "Name" part (before the separator)
name_lookup = {}
for full_name, color in legends.items():
    if ' - ' in full_name:
        name_part = full_name.split(' - ')[0]
    elif ' : ' in full_name:
        name_part = full_name.split(' : ')[0]
    else:
        name_part = full_name
    name_lookup.setdefault(name_part, []).append((full_name, color))

print("Name lookup (unique names):")
for name in sorted(name_lookup.keys()):
    variants = name_lookup[name]
    print(f"  {name}: {variants}")
print()

# Now read all 24 decks and check legends
base_dir = 'results/phase6_competitive/benchmark_decks'
deck_files = sorted([f for f in os.listdir(base_dir) if f.startswith('deck_') and f.endswith('.json')])

print("=" * 80)
print("DECK-TO-LEGEND VERIFICATION")
print("=" * 80)
print()

all_legends_found = set()
discrepancies = []

for df in deck_files:
    with open(os.path.join(base_dir, df), 'r', encoding='utf-8') as f:
        deck = json.load(f)
    
    legends_in_deck = deck.get('legends', [])
    all_legends_found.update(legends_in_deck)
    
    deck_num = df.split('_')[1].split('_')[0]
    print(f"Deck {deck_num}: {len(legends_in_deck)} legends")
    
    for leg in legends_in_deck:
        # Check exact match first
        if leg in legends:
            status = f"EXACT MATCH - {legends[leg]}"
            all_resolved = True
        else:
            # Try fuzzy match by name part
            name_part = leg.split(': ')[0] if ': ' in leg else leg.split(' - ')[0] if ' - ' in leg else leg
            if name_part in name_lookup:
                variants = name_lookup[name_part]
                # Check if any variant matches exactly
                exact_found = False
                for variant, color in variants:
                    if variant == leg:
                        exact_found = True
                        break
                if exact_found:
                    status = f"NAME MATCH (variant: {legends[leg]})"
                else:
                    status = f"NAME MATCH (variants: {variants})"
                    discrepancies.append((deck_num, leg, 'name_match', variants))
            else:
                status = "NO MATCH - UNKNOWN"
                discrepancies.append((deck_num, leg, 'no_match', None))
        
        print(f"  {leg} -> {status}")
    print()

print("=" * 80)
print("UNIQUE LEGENDS ACROSS ALL 24 DECKS")
print("=" * 80)
print()

for leg in sorted(all_legends_found):
    if leg in legends:
        print(f"  {leg} -> {legends[leg]} (EXACT)")
    else:
        name_part = leg.split(': ')[0] if ': ' in leg else leg.split(' - ')[0] if ' - ' in leg else leg
        if name_part in name_lookup:
            variants = name_lookup[name_part]
            print(f"  {leg} -> {variants} (NAME MATCH)")
        else:
            print(f"  {leg} -> NO MATCH (UNKNOWN)")

print()
print("=" * 80)
print("DISCREPANCIES DETECTED")
print("=" * 80)
print()
for deck_num, leg, type_, data in discrepancies:
    print(f"  Deck {deck_num}: {leg} ({type_}) - {data if data else 'N/A'}")
