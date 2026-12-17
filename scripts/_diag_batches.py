#!/usr/bin/env python3
"""Read-only: inspect the 18 batch files in rerun_900/batches/."""
import json
from pathlib import Path

batch_dir = Path("results/phase6_3_bo3_matchup/rerun_900/batches")
batch_files = sorted(batch_dir.glob("batch_*.json"))
print(f"Batch files: {len(batch_files)}")
total = 0
dec = 0
inc = 0
exceptions = {}
for bf in batch_files:
    raw = json.loads(bf.read_text(encoding="utf-8"))
    # Each batch file is a dict with "matches" key
    matches = raw["matches"]
    for r in matches:
        total += 1
        if r.get("winner") in (0, 1):
            dec += 1
        elif r.get("exception") or r.get("original_exception"):
            inc += 1
            exc = r.get("exception") or r.get("original_exception")
            exceptions[exc] = exceptions.get(exc, 0) + 1
        else:
            # neither decisive nor exception — check outcome field
            outcome = r.get("outcome", "?")
            exceptions[f"outcome={outcome}"] = exceptions.get(f"outcome={outcome}", 0) + 1
            if outcome != "decisive":
                inc += 1
print(f"Total: {total}")
print(f"Decisive: {dec}")
print(f"Incomplete: {inc}")
print(f"Exceptions/breakdown:")
for e, c in sorted(exceptions.items(), key=lambda x: -x[1]):
    print(f"  {c}x  {e!r}")

# Show sample incomplete records
print(f"\nSample incomplete records:")
count = 0
for bf in batch_files:
    raw = json.loads(bf.read_text(encoding="utf-8"))
    for r in raw["matches"]:
        if r.get("exception") or r.get("original_exception"):
            if count < 5:
                print(f"  key={r['key']}  p0={r['player0_deck']}  p1={r['player1_deck']}")
                print(f"    exception: {r.get('exception') or r.get('original_exception')!r}")
                count += 1
