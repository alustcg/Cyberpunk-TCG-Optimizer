"""Verification [9]: after-state hashes — recompute and diff against _before_hashes.json.

Before-state JSON structure:
{
  "data_csvs":       [ { "file": "data\\Gear.csv", "sha256": "a14a45c9b11bf4ef", ... }, ... ],
  ...
}
Note: before-state SHA-256 values are TRUNCATED to 16 hex chars (8 bytes).
This script truncates after-state hashes to 16 chars before comparing.
"""
import hashlib, json, os

root = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
audit_dir = os.path.dirname(os.path.abspath(__file__))

def sha256_file(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(8192), b''):
            h.update(chunk)
    return h.hexdigest()

before = json.load(open(os.path.join(audit_dir, '_before_hashes.json'), 'r', encoding='utf-8'))

# Build flat before dict: { relpath: sha256 }  (relpath normalised with '/')
before_flat = {}
for group, entries in before.items():
    for e in entries:
        before_flat[e['file'].replace('\\', '/')] = e['sha256']

# Build the same target file list using the same scanning logic
after_flat = {}

# data/*.csv
data_dir = os.path.join(root, 'data')
for f in sorted(os.listdir(data_dir)):
    if f.endswith('.csv'):
        rel = 'data/' + f
        after_flat[rel] = sha256_file(os.path.join(data_dir, f))[:16]

# benchmark_decks/deck_*.json
deck_dir = os.path.join(root, 'results', 'phase6_competitive', 'benchmark_decks')
for f in sorted(os.listdir(deck_dir)):
    if f.endswith('.json') and f.startswith('deck_'):
        rel = 'results/phase6_competitive/benchmark_decks/' + f
        after_flat[rel] = sha256_file(os.path.join(deck_dir, f))[:16]

# src/ctcg/**/*.py
src_dir = os.path.join(root, 'src', 'ctcg')
for dirpath, dirnames, filenames in os.walk(src_dir):
    for f in sorted(filenames):
        if f.endswith('.py'):
            full = os.path.join(dirpath, f)
            rel = os.path.relpath(full, root).replace('\\', '/')
            after_flat[rel] = sha256_file(full)[:16]

# phase624 outputs (PHASE6_2_4_* in results/phase6_competitive/)
p624_dir = os.path.join(root, 'results', 'phase6_competitive')
for f in sorted(os.listdir(p624_dir)):
    if f.startswith('PHASE6_2_4_'):
        rel = 'results/phase6_competitive/' + f
        after_flat[rel] = sha256_file(os.path.join(p624_dir, f))[:16]

# Also pick up phase624_scripts and phase625_audit groups from before-state
for group in ('phase624_scripts', 'phase625_audit'):
    for e in before.get(group, []):
        fpath = e['file']
        full = os.path.join(root, fpath.replace('/', os.sep))
        rel = fpath.replace('\\', '/')
        if os.path.exists(full):
            after_flat[rel] = sha256_file(full)[:16]
        else:
            after_flat[rel] = '<MISSING>'

# Compare
all_keys = sorted(set(list(before_flat.keys()) + list(after_flat.keys())))
diffs = []
for k in all_keys:
    b = before_flat.get(k)
    a = after_flat.get(k)
    if b != a:
        diffs.append((k, b, a))

print("=== Verification [9]: after-state hash comparison ===")
print("Files compared: %d" % len(all_keys))
print()
if diffs:
    print("DIFFERENCES FOUND: %d" % len(diffs))
    for k, b, a in diffs:
        print("  %s:" % k)
        print("    before: %s" % (b or '(missing)'))
        print("    after:  %s" % (a or '(missing)'))
else:
    print("NO DIFFERENCES — all files unchanged.")

# Save after-state for the record
with open(os.path.join(audit_dir, '_after_hashes.json'), 'w', encoding='utf-8') as f:
    json.dump(after_flat, f, indent=2)
print("\nAfter-state saved to _after_hashes.json")
