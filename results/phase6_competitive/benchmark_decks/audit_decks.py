"""Read-only audit of the 14 user-supplied benchmark submissions against the card DB.

Checks (per spec §6.1):
  1. Exact card-name resolution against data/*.csv (no substitutions).
  2. Header totals vs actual line-item sums.
  3. Per-card count caps (Legends 1, other 3) and total card count.
  4. Colour combination per deck, derived from the DB only.
  5. Duplicate detection across submissions (identical card multisets).

Output: benchmark_decks/audit_report.json  (consumed by the Phase 6.1 report)
Exit codes: 0 = all resolved & internally consistent, 1 = hard failures found.
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(HERE))

from ctcg.cards.loader import load_cards  # noqa: E402
from _submissions import SUBMISSIONS  # noqa: E402

LEGEND_MAX = 1
OTHER_MAX = 3

db = load_cards(REPO / "data")
by_name = db.by_full_name  # keys are lowercase full names

unknown: dict[int, list[dict]] = {}
totals_mismatch: dict[int, list[dict]] = {}
overcap: dict[int, list[str]] = {}
decks: list[dict] = []

def deck_cards(sub: dict) -> list[dict]:
    cards = []
    for name in sub["legends"]:
        cards.append({"name": name, "qty": 1, "category": "legend"})
    for name, qty in sub["units"]:
        cards.append({"name": name, "qty": qty, "category": "unit"})
    for name, qty in sub["gears"]:
        cards.append({"name": name, "qty": qty, "category": "gear"})
    for name, qty in sub["programs"]:
        cards.append({"name": name, "qty": qty, "category": "program"})
    return cards


for sub in SUBMISSIONS:
    n = sub["submission_no"]
    cards = deck_cards(sub)
    hard = []

    # 1. exact name resolution
    unresolved = []
    for c in cards:
        card = by_name.get(c["name"].lower())
        if card is None:
            unresolved.append({"name": c["name"], "qty": c["qty"], "category": c["category"]})
        else:
            c["db_type"] = card.card_type.value
            c["ram_colour"] = card.ram_colour.value if card.ram_colour else None
            # cross-check submitted category vs DB card type
            expected = {"legend": "Legend", "unit": "Unit", "gear": "Gear", "program": "Program"}[c["category"]]
            if card.card_type.value != expected:
                unresolved.append({"name": c["name"], "issue": f"DB type {card.card_type.value}, submitted as {c['category']}"})
    if unresolved:
        unknown[n] = unresolved
        hard.append("unresolved names")

    # 2. header totals vs line-item sums
    actual = {
        "legends": len(sub["legends"]),
        "units": sum(q for _, q in sub["units"]),
        "gears": sum(q for _, q in sub["gears"]),
        "programs": sum(q for _, q in sub["programs"]),
    }
    actual["main"] = sum(actual.values())
    htm = []
    for k, v in sub["header_totals"].items():
        if actual.get(k) != v:
            htm.append({"field": k, "header": v, "actual": actual.get(k)})
    if htm:
        totals_mismatch[n] = htm
        hard.append("header totals mismatch")

    # 3. count caps
    for c in cards:
        cap = LEGEND_MAX if c["category"] == "legend" else OTHER_MAX
        if c["qty"] > cap:
            overcap.setdefault(n, []).append(f"{c['name']} x{c['qty']} (max {cap})")
    main_total = sum(c["qty"] for c in cards)
    if not (40 <= main_total <= 50):
        hard.append(f"main total {main_total} outside 40-50")

    # 4. colours (DB-derived only)
    colours = set()
    for c in cards:
        if c.get("ram_colour"):
            colours.add(c["ram_colour"])

    decks.append({
        "submission_no": n,
        "user_title": sub["user_title"],
        "duplicate_of_submission": sub.get("duplicate_of_submission"),
        "legends": sub["legends"],
        "cards": cards,
        "colours": sorted(colours),
        "main_total": main_total,
        "header_totals": sub["header_totals"],
        "hard_failures": hard,
    })

# 5. duplicates: identical full multisets (ignoring order)
def fingerprint(d: dict) -> str:
    key = Counter((c["name"], c["qty"]) for c in d["cards"])
    return "|".join(f"{name}x{qty}" for name, qty in sorted(key.items()))

fps: dict[str, list[int]] = {}
for d in decks:
    fps.setdefault(fingerprint(d), []).append(d["submission_no"])
for d in decks:
    dup = fps[fingerprint(d)]
    d["duplicate_group"] = dup if len(dup) > 1 else None

report = {
    "db_card_count": len(db.cards),
    "submissions": len(SUBMISSIONS),
    "unique_decks": len(fps),
    "duplicate_groups": {k: v for k, v in fps.items() if len(v) > 1},
    "unknown_names": unknown,
    "totals_mismatch": totals_mismatch,
    "overcap": overcap,
    "decks": [
        {k: v for k, v in d.items() if k != "cards"} | {"card_count": len(d["cards"])}
        for d in decks
    ],
}

out = HERE / "audit_report.json"
out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"decks audited: {len(decks)} | unique: {len(fps)}")
print(f"unknown names in submissions: {len(unknown)} -> {list(unknown.keys()) if unknown else 'none'}")
print(f"totals mismatches: {list(totals_mismatch.keys()) if totals_mismatch else 'none'}")
print(f"overcap: {list(overcap.keys()) if overcap else 'none'}")
for d in decks:
    print(f"  sub {d['submission_no']:>2} [{d['user_title']}] colours={d['colours']} main={d['main_total']} "
          f"hard={d['hard_failures'] or '-'} dup={d['duplicate_group']}")
print(f"report -> {out}")
sys.exit(1 if (unknown or totals_mismatch or overcap) else 0)
