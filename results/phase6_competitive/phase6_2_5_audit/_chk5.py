"""Verification [5]: Deck08 Delamain — check the exact card name in the deck vs the DB."""
import json, os, sys, re

root = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
deck_dir = os.path.join(root, 'results', 'phase6_competitive', 'benchmark_decks')

# --- Deck 08 source ---
p = os.path.join(deck_dir, 'deck_08_Blue.json')
deck = json.load(open(p, 'r', encoding='utf-8'))
print('=== Deck 08: Delamain occurrences ===')
found = 0
for k in deck['main']:
    if 'delamain' in k.lower():
        print('  main:      %r  x%s' % (k, deck['main'][k]))
        found += 1
for k in deck.get('sideboard', {}):
    if 'delamain' in k.lower():
        print('  sideboard: %r  x%s' % (k, deck['sideboard'][k]))
        found += 1
for lg in deck.get('legends', []):
    if 'delamain' in lg.lower():
        print('  legend:    %r' % lg)
        found += 1
if not found:
    print('  (no Delamain found in Deck 08)')

# --- Card DB: search for Delamain ---
sys.path.insert(0, root)
from src.ctcg.cards.loader import load_cards
db = load_cards(os.path.join(root, 'data'))
print()
print('=== DB: Delamain cards ===')
for name, card in db.by_full_name.items():
    if 'delamain' in name.lower():
        print('  key=%r  name=%r  type=%r  colour=%r' % (name, card.name, card.card_type.value, getattr(card, 'colour', '')))

# --- All 24 decks: find colon-form Delamain ---
print()
print('=== All decks: Delamain occurrences ===')
for f in sorted(os.listdir(deck_dir)):
    if not f.endswith('.json') or f.startswith('manifest') or f == 'audit_report.json':
        continue
    dp = os.path.join(deck_dir, f)
    d = json.load(open(dp, 'r', encoding='utf-8'))
    if not isinstance(d, dict) or 'main' not in d:
        continue
    hits = []
    for k in d['main']:
        if 'delamain' in k.lower():
            hits.append(('main', k, d['main'][k]))
    for k in d.get('sideboard', {}):
        if 'delamain' in k.lower():
            hits.append(('sideboard', k, d['sideboard'][k]))
    for lg in d.get('legends', []):
        if 'delamain' in lg.lower():
            hits.append(('legend', lg, 1))
    if hits:
        print('  %s:' % f)
        for section, name, copies in hits:
            print('    %s: %r x%s' % (section, name, copies))
