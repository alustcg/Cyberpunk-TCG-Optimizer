"""Quick check: compare header totals vs actual line-item sums for each submission."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from _submissions import SUBMISSIONS

for s in SUBMISSIONS:
    n = s['submission_no']
    u = sum(q for _, q in s['units'])
    g = sum(q for _, q in s['gears'])
    p = sum(q for _, q in s['programs'])
    leg = len(s['legends'])
    main_actual = u + g + p + leg
    ht = s['header_totals']
    print(f"sub {n:>2}: units={u:>2} gears={g:>2} programs={p:>2} legends={leg} -> main_actual={main_actual}")
    print(f"         header: {ht}")
    for k, v in ht.items():
        if k == 'main':
            if v != main_actual:
                print(f"         MISMATCH: header main={v} != actual {main_actual}")
        elif k == 'legends':
            if v != leg:
                print(f"         MISMATCH: header legends={v} != actual {leg}")
        elif k == 'units':
            if v != u:
                print(f"         MISMATCH: header units={v} != actual {u}")
        elif k == 'gears':
            if v != g:
                print(f"         MISMATCH: header gears={v} != actual {g}")
        elif k == 'programs':
            if v != p:
                print(f"         MISMATCH: header programs={v} != actual {p}")
