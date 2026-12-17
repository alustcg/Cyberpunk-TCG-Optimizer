import sys, re
sys.path.insert(0, 'src')
from ctcg.cards.loader import load_cards
db = load_cards('data')

# Check what's actually in the DB for these names
print("All legends in DB:")
for leg in db.legends:
    print(f"  {leg.full_name!r}  ram={leg.ram_colour.name}/{leg.ram_value if leg.ram_colour else 'None'}")

print()
# Try with accents
tests = [
    'Muamar Reyes: El Capit\u00e1n',  # with accent
    'Judy \u00c1lvarez: Braindance Maestro',  # with accent
    'Jackie Welles: Pour One Out For Me',
]
for t in tests:
    c = db.get(t.lower().strip())
    if not c:
        fixed = re.sub(r'\s*:\s*', ' - ', t).strip().lower()
        c = db.get(fixed)
    if c:
        print(f'  {t!r} => RESOLVED -> {c.name} ({c.ram_colour.name}/{c.ram_value})')
    else:
        print(f'  {t!r} => UNRESOLVED')
