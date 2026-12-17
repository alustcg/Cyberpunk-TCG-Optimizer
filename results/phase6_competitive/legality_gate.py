"""Phase 6 Step One — legality gate for every candidate benchmark deck.

READ-ONLY on the engine: this only *loads* decks and runs the project's own
``validate_deck`` + ``sideboarding_problems`` (against the original registered
deck, so the main/sideboard split is checked). No games, no optimiser, no
deck modification.

Usage:  python legality_gate.py
Output: legality_gate.txt  (human-readable) + legality_gate.json (machine-readable)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from ctcg.cards import Deck, validate_deck  # noqa: E402
from ctcg.cards.loader import load_cards  # noqa: E402

DATA_DIR = ROOT / "data"
DB = load_cards(DATA_DIR)

# (label, path, provenance)
CANDIDATES = [
    ("phase5-champion", "results/phase5_baseline/champion_deck.json",
     "This project's Phase 5 GA champion (not a benchmark — the deck under test)"),
    ("data/opt-champion", "data/decks/opt-champion.json", "GA-generated (data/decks)"),
    ("data/newrun-champion", "data/decks/newrun-champion.json", "GA-generated (data/decks)"),
    ("data/bob3-champion", "data/decks/bob3-champion.json", "GA-generated (data/decks)"),
]


def load_deck(path: Path) -> Deck:
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, list):
        data = data[0]
    return Deck(legends=list(data["legends"]),
                main=dict(data.get("main", {})),
                sideboard=dict(data.get("sideboard", {})))


def main() -> None:
    rows = []
    for label, rel, provenance in CANDIDATES:
        path = ROOT / rel
        row = {"label": label, "file": rel, "provenance": provenance, "exists": path.exists()}
        if not path.exists():
            row.update({"legal": None, "issues": ["file not found"]})
            rows.append(row)
            continue
        try:
            deck = load_deck(path)
        except Exception as exc:  # noqa: BLE001
            row.update({"legal": False, "issues": [f"load error: {exc!r}"]})
            rows.append(row)
            continue

        main_total = sum(deck.main.values())
        side_total = sum(deck.sideboard.values())
        issues = [str(i) for i in validate_deck(deck, DB)]
        # sideboard cards must be a subset of the registered deck (Tournament Rule 3.4.4)
        from ctcg.cards.deck import sideboarding_problems
        issues += sideboarding_problems(deck, deck)
        row.update({
            "legal": not issues,
            "main_total": main_total,
            "side_total": side_total,
            "legends": deck.legends,
            "issues": issues,
        })
        rows.append(row)

    out_txt = ROOT / "results" / "phase6_competitive" / "legality_gate.txt"
    out_json = ROOT / "results" / "phase6_competitive" / "legality_gate.json"
    with out_json.open("w", encoding="utf-8") as f:
        json.dump(rows, f, indent=1, ensure_ascii=False)
    lines = []
    for row in rows:
        status = "PASS" if row.get("legal") else "FAIL"
        lines.append(f"{status:4}  {row['label']:24}  main={row.get('main_total')} side={row.get('side_total')}  {row['file']}")
        for iss in row.get("issues", []):
            lines.append(f"        issue: {iss}")
        lines.append(f"        provenance: {row['provenance']}")
        lines.append("")
    lines.append(f"card DB: {len(DB.cards)} cards from {DATA_DIR}")
    text = "\n".join(lines)
    out_txt.write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
