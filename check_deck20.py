import csv, json

# Build full card name set from all CSVs
all_names = set()
for f in ['data/Unit.csv','data/Program.csv','data/Gear.csv','data/Legend.csv']:
    try:
        with open(f,'r',encoding='utf-8') as fh:
            for r in csv.reader(fh):
                if r and r[0]:
                    all_names.add(r[0].strip())
    except Exception as e:
        print(f"Error reading {f}: {e}")

print(f"Total unique card names in DB: {len(all_names)}")
print()

# Check deck_20 main deck cards
deck20_main = {
    "6th Street Recruits": 3, "Bonnie and Clyde": 3, "Carnage at the Colosseum": 3,
    "Chrome Reverie": 3, "Detonate": 3, "Floor It": 3, "Industrial Assembly": 3,
    "Mantis Blades": 3, "Meredith Stout: Stone Cold Corpo": 3, "Nocturne OP55 N1": 3,
    "Yorinobu Arasaka: Steel Dragon": 3, "Animals Wrecker": 2, "Lizzy Wizzy: Delicate Weapon": 2,
    "Over the Edge": 2, "Placide: Voodoo Sentinel": 2
}

print("DECK 20 MAIN DECK CARD RESOLUTION:")
for card, count in deck20_main.items():
    direct = card in all_names
    # Try colon->dash
    dash = card.replace(': ', ' - ')
    dash_match = dash in all_names
    # Try dash->colon
    colon = card.replace(' - ', ': ')
    colon_match = colon in all_names
    
    if direct:
        status = "EXACT MATCH"
    elif dash_match:
        status = f"DASH MATCH ({dash})"
    elif colon_match:
        status = f"COLON MATCH ({colon})"
    else:
        status = "NOT FOUND"
    print(f"  [{status}] {card} (x{count})")

print()
# Check sideboard
deck20_sb = {
    "Modded Kusanagi": 2, "NetWatch Netdriver": 2, "Royce: Don't Call Me Simon": 2
}
print("DECK 20 SIDEBORD CARD RESOLUTION:")
for card, count in deck20_sb.items():
    direct = card in all_names
    dash = card.replace(': ', ' - ')
    dash_match = dash in all_names
    colon = card.replace(' - ', ': ')
    colon_match = colon in all_names
    
    if direct:
        status = "EXACT MATCH"
    elif dash_match:
        status = f"DASH MATCH ({dash})"
    elif colon_match:
        status = f"COLON MATCH ({colon})"
    else:
        status = "NOT FOUND"
    print(f"  [{status}] {card} (x{count})")

# Check if any of these are legends
print()
print("LEGEND CHECK for deck_20 cards:")
legend_names = set()
with open('data/Legend.csv','r',encoding='utf-8') as fh:
    for r in csv.reader(fh):
        if r and r[0]:
            legend_names.add(r[0].strip())

for card in list(deck20_main.keys()) + list(deck20_sb.keys()):
    if card in legend_names:
        print(f"  IS LEGEND: {card}")
    dash = card.replace(': ', ' - ')
    if dash in legend_names:
        print(f"  IS LEGEND (dash): {card} -> {dash}")
