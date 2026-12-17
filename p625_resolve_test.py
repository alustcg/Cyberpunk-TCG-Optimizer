import sys, re
sys.path.insert(0, 'src')
from ctcg.cards.loader import load_cards
db = load_cards('data')

def resolve_legend(leg_str):
    c = db.get(leg_str.lower().strip())
    if c:
        return c, 'exact'
    fixed = re.sub(r'\s*:\s*', ' - ', leg_str).strip().lower()
    c = db.get(fixed)
    if c:
        return c, 'colon-to-hyphen'
    return None, 'unresolved'

tests = [
    "Jackie Welles: Mama's Favorite",
    'Padre: Man of the Cross',
    'V: Streetkid',
    'Alt Cunningham: Soulkiller Architect',
    'Hanako Arasaka: Daughter of the Emperor',
    'Jackie Welles: Pour One Out For Me',
    'Adam Smasher: Ender of Legends',
    'Dexter DeShawn: Off the Grid',
    'Muamar Reyes: El Capitan',
    'River Ward: Detective on the Hunt',
    'Rogue Amendiares: Preem Solo',
    'Judy Alvarez: Braindance Maestro',
    'Goro Takemura: Hands Unclean',
    'Panam Palmer: Nomad Cavalry',
]
for t in tests:
    c, method = resolve_legend(t)
    if c:
        print(f'  {t} => RESOLVED ({method}) -> {c.name} ({c.ram_colour.name}/{c.ram_value})')
    else:
        print(f'  {t} => UNRESOLVED')
