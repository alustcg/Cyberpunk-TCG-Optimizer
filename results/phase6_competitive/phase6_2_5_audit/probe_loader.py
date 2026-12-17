import sys
sys.path.insert(0, r'c:\source\CyberpunkTCGOptimizer')
from pathlib import Path
ROOT = Path(r'c:\source\CyberpunkTCGOptimizer')
from ctcg.cards.loader import load_cards
import csv

def load(path):
    with open(path, newline='', encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))

leg = load(ROOT/'data'/'Legend.csv')
units = load(ROOT/'data'/'Unit.csv')
gear = load(ROOT/'data'/'Gear.csv')
prog = load(ROOT/'data'/'Program.csv')
db = load_cards(leg, units, gear, prog)

print('by_name count:', len(db.by_name))
print('by_full_name count:', len(db.by_full_name))
print()
for k in list(db.by_full_name)[:12]:
    print(' full:', repr(k))
print()
print('by_full_name has "dum dum - maelstrom triggerman"?', 'dum dum - maelstrom triggerman' in db.by_full_name)
print('by_name keys containing "dum":', [k for k in db.by_name if 'dum' in k.lower()][:8])
print('by_name.get("Dum Dum"):', db.by_name.get('Dum Dum'))
card = db.by_name.get('Dum Dum')
if card:
    print('  -> card_type:', card.card_type, 'is_legend:', card.is_legend, 'ram_colour:', card.ram_colour, 'ram_value:', card.ram_value)
