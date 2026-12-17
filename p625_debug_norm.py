import sys, unicodedata
sys.path.insert(0, 'src')
from ctcg.cards.loader import load_cards
db = load_cards('data')

# What keys are in by_full_name?
print("DB by_full_name keys (legends):")
for k in sorted(db.by_full_name.keys()):
    if db.by_full_name[k].card_type == __import__('ctcg.cards.models', fromlist=['CardType']).CardType.LEGEND:
        print(f'  {k!r}')

print()
# Test the colon->hyphen normalization
test = "Jackie Welles: Mama's Favorite"
print(f'Test: {test!r}')
print(f'  Exact lower: {test.lower().strip()!r}')
print(f'  DB has exact? {db.get(test.lower().strip())}')
norm = ''.join(ch for ch in unicodedata.normalize('NFKD', test) if not unicodedata.combining(ch))
norm = norm.replace(':', ' - ').strip().lower()
print(f'  Normalized: {norm!r}')
print(f'  DB has normalized? {db.get(norm)}')
print()
# Check the actual DB key
for k in db.by_full_name:
    if 'jackie' in k and 'mama' in k:
        print(f'  DB key: {k!r}')
