import csv

cards = {}
for fn in ['Unit.csv','Program.csv','Gear.csv','Legend.csv']:
    with open(f'data/{fn}', newline='', encoding='utf-8') as f:
        for row in csv.reader(f):
            if not row or row[0].strip().lower() == 'card_name':
                continue
            name = row[0].strip()
            cards[name] = fn

def canon(name):
    return name.replace(':', ' - ').strip()

test = "Jackie Welles: Pour One Out For Me"
c = canon(test)
print(f'test: {repr(test)}')
print(f'canon: {repr(c)}')
print(f'exact in cards: {c in cards}')

for k in cards:
    if 'Jackie' in k:
        print(f'  Jackie card: {repr(k)}')

for k in cards:
    if 'Pour One Out' in k:
        print(f'  Pour One Out card: {repr(k)}')

# Check colon conversion
for k in cards:
    if ':' in k:
        print(f'  Colon in card name: {repr(k)}')
