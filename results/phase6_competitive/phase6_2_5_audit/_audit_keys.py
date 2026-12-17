import json, re
script = open('C:/source/CyberpunkTCGOptimizer/results/phase6_competitive/phase6_2_5_audit/p625_generate_deliverables.py', encoding='utf-8').read()
pattern = re.compile(r'\b(?:rd|od)\[\"([^\"]+)\"\]')
keys_used = set()
for m in pattern.finditer(script):
    keys_used.add(m.group(1))
print('KEYS USED IN SCRIPT (rd/od):')
for k in sorted(keys_used):
    print(f'  {k}')
print()
r = json.load(open('C:/source/CyberpunkTCGOptimizer/results/phase6_competitive/phase6_2_5_audit/PHASE6_2_5_RECONCILED_RESULTS.json', encoding='utf-8'))
actual_keys = set(r['decks'][0].keys())
missing = keys_used - actual_keys
print('MISMATCHES (used in script but NOT in reconciled deck):')
for k in sorted(missing):
    print(f'  {k}')
print()
# Also check .get() calls
get_pattern = re.compile(r'\b(?:rd|od)\.get\(\"([^\"]+)\"')
get_keys = set()
for m in get_pattern.finditer(script):
    get_keys.add(m.group(1))
print('KEYS USED VIA .get():')
for k in sorted(get_keys):
    print(f'  {k}')
missing_get = get_keys - actual_keys
print('MISMATCHES in .get() (not in reconciled deck):')
for k in sorted(missing_get):
    print(f'  {k}')
