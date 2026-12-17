"""Phase 6.1 — legality gate for the 13 unique benchmark decks.

READ-ONLY on the engine: this only *loads* decks and runs the project's own
``validate_deck`` + ``sideboarding_problems`` (against the original registered
deck, so the main/sideboard split is checked). No games, no optimiser, no
deck modification.

Usage:  python legality_gate_61.py
Output: legality_gate_61.txt  (human-readable) + legality_gate_61.json (machine-readable)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]  # .../results/phase6_competitive/benchmark_decks -> repo root
sys.path.insert(0, str(ROOT / "src"))

from ctcg.cards import Deck, validate_deck  # noqa: E402
from ctcg.cards.loader import load_cards  # noqa: E402
from ctcg.cards.deck import sideboarding_problems  # noqa: E402

DATA_DIR = ROOT / "data"
DB = load_cards(DATA_DIR)

def load_deck(path: Path) -> Deck:
    data = json.loads(path.read_text(encoding="utf-8"))
    return Deck(legends=list(data["legends"]),
                main=dict(data.get("main", {})),
                sideboard=dict(data.get("sideboard", {})))


def main() -> None:
    deck_files = sorted(HERE.glob("deck_*.json"))
    rows = []
    for path in deck_files:
        rel = path.name
        try:
            deck = load_deck(path)
        except Exception as exc:  # noqa: BLE001
            rows.append({"label": rel, "file": rel, "legal": False,
                         "issues": [f"load error: {exc!r}"]})
            continue

        main_total = sum(deck.main.values())
        side_total = sum(deck.sideboard.values())
        issues = [str(i) for i in validate_deck(deck, DB)]
        issues += sideboarding_problems(deck, deck)
        rows.append({
            "label": rel,
            "file": rel,
            "legal": not issues,
            "main_total": main_total,
            "side_total": side_total,
            "legends": deck.legends,
            "issues": issues,
        })

    out_txt = HERE / "legality_gate_61.txt"
    out_json = HERE / "legality_gate_61.json"
    out_json.write_text(json.dumps(rows, indent=1, ensure_ascii=False), encoding="utf-8")

    lines = []
    for row in rows:
        status = "PASS" if row.get("legal") else "FAIL"
        lines.append(f"{status:4}  {row['label']:40}  main={row.get('main_total')} side={row.get('side_total')}")
        for iss in row.get("issues", []):
            lines.append(f"        issue: {iss}")
    lines.append("")
    lines.append(f"card DB: {len(DB.cards)} cards from {DATA_DIR}")
    lines.append(f"decks checked: {len(rows)}")
    text = "\n".join(lines)
    out_txt.write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
