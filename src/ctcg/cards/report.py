"""python -m ctcg.cards.report [data_dir]  -> data-quality report."""
from __future__ import annotations
import sys
from collections import Counter
from pathlib import Path

from .loader import load_cards
from .validate import validate_cards


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    data_dir = Path(argv[0]) if argv else Path(__file__).resolve().parents[3] / "data"
    db = load_cards(data_dir)
    print(f"Loaded {len(db)} cards from {data_dir}")
    for t, n in Counter(c.card_type.value for c in db.cards.values()).items():
        print(f"  {t:8} {n}")
    exp_file = data_dir / "eddie_expectations.json"
    issues = validate_cards(db, data_dir.parent, exp_file if exp_file.is_file() else None)
    for sev in ("error", "warning", "info"):
        for i in (x for x in issues if x.severity == sev):
            print(i)
    errs = sum(i.severity == "error" for i in issues)
    print(f"\n{errs} error(s), {sum(i.severity == 'warning' for i in issues)} warning(s)")
    return 1 if errs else 0


if __name__ == "__main__":
    raise SystemExit(main())
