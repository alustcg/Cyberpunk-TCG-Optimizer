import sys
sys.path.insert(0, 'src')
from ctcg.cards.loader import load_cards

db = load_cards('data')
by = db.by_full_name
names = [
    'dum dum - maelstrom triggerman',
    'viktor vektor - sit down and relax',
    'delamain: rideshare ai',
    'delamain cab',
    'jackie welles - pour one out for me',
    'jackie welles - pour one out',
    "jackie welles - mama's favorite",
    'jackie welles - ride or die choom',
    't-bug - amateur philosopher',
]
for name in names:
    c = by.get(name)
    if c is None:
        print(f'{name!r:50s} -> NOT IN DB')
    else:
        print(f'{name!r:50s} -> {c.card_type:10s} ram={c.ram_value}/{c.ram_colour}')
