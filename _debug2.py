import csv

cards = {}
for fn in ['Unit.csv','Program.csv','Gear.csv','Legend.csv']:
    with open(f'data/{fn}', newline='', encoding='utf-8') as f:
        for row in csv.reader(f):
            if not row or row[0].strip().lower() == 'card_name':
                continue
            name = row[0].strip()
            cards[name] = fn

# normalize: collapse multiple spaces
import re
def norm(s):
    s = re.sub(r'\s+', ' ', s).strip()
    return s

def canon(name):
    name = norm(name)
    name = name.replace(':', ' - ')
    name = re.sub(r'\s+', ' ', name).strip()
    return name

test = "Jackie Welles: Pour One Out For Me"
c = canon(test)
print(f'canon result: {repr(c)}')

# Try all Jackie cards
for k in cards:
    if 'Jackie' in k:
        ck = canon(k)
        print(f'  card canon: {repr(ck)}')
        if ck == c:
            print(f'  MATCH: {repr(k)}')

# Also try simple approach: just replace ':' with '-' and strip
def canon2(name):
    name = re.sub(r'\s+', ' ', name).strip()
    name = name.replace(':', '-')
    name = re.sub(r'\s+', ' ', name).strip()
    return name

test2 = canon2(test)
print(f'canon2 result: {repr(test2)}')

for k in cards:
    if 'Jackie' in k:
        ck = canon2(k)
        if ck == test2:
            print(f'  MATCH canon2: {repr(k)}')
