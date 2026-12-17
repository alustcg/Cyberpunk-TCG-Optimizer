"""Phase 5 baseline — legality verification of the champion deck (read-only measurement).

Loads results/phase5_baseline/best_deck.json via the project's own `deckio` + `deck`
validators (no project code is modified), verifies:
  1. main deck size is within [40, 50] (MAIN_MIN..MAIN_MAX)
  2. sideboard size is in (0, 7) (SIDEBOARD_SIZES)
  3. all card names resolve to cards in the card DB
  4. no card exceeds MAX_COPIES (3)
  5. three Legends with three distinct first names
  6. every main+sideboard card's RAM colour/value fits the Legends' RAM limits
  7. the project's own validate_deck() reports no issues

Writes:
  results/phase5_baseline/champion_deck.json   — the champion deck in the shared save format
  results/phase5_baseline/legality_check.txt   — human-readable verification result

Exits 0 if the deck is legal, 1 otherwise. Prints everything to stdout.
"""
from __future__ import annotations
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from ctcg.cards.deck import Deck, MAIN_MIN, MAIN_MAX, MAX_COPIES, SIDEBOARD_SIZES, LEGEND_COUNT, validate_deck
from ctcg.cards.deckio import deck_to_dict, save_decks
from ctcg.cards.loader import load_cards

OUT = Path(__file__).resolve().parent
BASE = OUT / "best_deck.json"


def main() -> int:
    data = json.loads(BASE.read_text(encoding="utf-8"))
    d = data["best_deck"]
    deck = Deck(legends=list(d["legends"]), main=dict(d["main"]), sideboard=dict(d.get("sideboard", {})))

    data_dir = (ROOT / "data").resolve()
    missing = [f for f in ("Legend.csv", "Unit.csv", "Gear.csv", "Program.csv") if not (data_dir / f).exists()]
    if missing:
        print(f"ERROR: card database incomplete at {data_dir}: missing {missing}")
        return 1
    db = load_cards(data_dir)

    main_size = sum(deck.main.values())
    side_size = sum(deck.sideboard.values())
    distinct_legends = {n.split(" - ")[0] for n in deck.legends}

    issues = []
    if not (MAIN_MIN <= main_size <= MAIN_MAX):
        issues.append(f"main deck size {main_size} outside [{MAIN_MIN}, {MAIN_MAX}]")
    if side_size not in SIDEBOARD_SIZES:
        issues.append(f"sideboard size {side_size} not in {SIDEBOARD_SIZES}")
    if len(deck.legends) != LEGEND_COUNT:
        issues.append(f"legend count {len(deck.legends)} != {LEGEND_COUNT}")
    if len(distinct_legends) < LEGEND_COUNT:
        issues.append(f"legends not from 3 distinct characters: {sorted(distinct_legends)}")

    for name in deck.legends:
        if db.get(name) is None:
            issues.append(f"legend not in card DB: {name}")

    for name, n in {**deck.main, **deck.sideboard}.items():
        if db.get(name) is None:
            issues.append(f"card not in card DB: {name}")
        if n > MAX_COPIES:
            issues.append(f"card exceeds {MAX_COPIES} copies: {name} x{n}")

    # RAM limit check (Comprehensive Rules 3.20, per deck.ram_limits / deckgen.legal_pool)
    from ctcg.cards.deck import ram_limits
    limits = ram_limits([db.get(n) for n in deck.legends])
    for name, n in {**deck.main, **deck.sideboard}.items():
        c = db.get(name)
        if c is None or c.ram_colour is None or c.ram_value is None:
            continue
        if c.ram_value > limits[c.ram_colour]:
            issues.append(f"RAM overage: {name} ({c.ram_value} {c.ram_colour}) > limit {limits[c.ram_colour]} for {c.ram_colour}")

    # project's own validator (the single source of truth for constructed legality)
    proj_issues = [str(i) for i in validate_deck(deck, db)]

    lines = []
    lines.append("Phase 5 baseline — champion legality verification")
    lines.append("=" * 60)
    lines.append(f"source file            : {BASE}")
    lines.append(f"card database          : {data_dir}")
    lines.append(f"legends ({len(deck.legends)})         :")
    for lg in deck.legends:
        lines.append(f"  - {lg}")
    lines.append(f"main size              : {main_size} copies across {len(deck.main)} distinct cards (allowed {MAIN_MIN}-{MAIN_MAX})")
    lines.append(f"sideboard size         : {side_size} copies across {len(deck.sideboard)} distinct cards (allowed {SIDEBOARD_SIZES})")
    lines.append(f"RAM limits from legends: " + ", ".join(f"{c.name}={v}" for c, v in limits.items()))
    lines.append("")
    if issues:
        lines.append(f"MANUAL CHECK ISSUES ({len(issues)}):")
        lines.extend(f"  ! {i}" for i in issues)
    else:
        lines.append("manual checks (size/side/copies/legends/RAM) : PASS (0 issues)")
    if proj_issues:
        lines.append(f"validate_deck issues ({len(proj_issues)}):")
        lines.extend(f"  ! {i}" for i in proj_issues)
    else:
        lines.append("project validate_deck(deck, db)            : PASS (0 issues)")
    ok = not issues and not proj_issues
    lines.append("")
    lines.append("VERDICT: " + ("LEGAL — deck passes all constructed-legality checks" if ok else "ILLEGAL — see issues above"))
    out = "\n".join(lines) + "\n"
    print(out)
    (OUT / "legality_check.txt").write_text(out, encoding="utf-8")

    # save the champion in the shared deck format (list-of-decks, like save_decks)
    if ok:
        save_decks([deck], OUT / "champion_deck.json", ["champion"])
        print(f"wrote {OUT / 'champion_deck.json'}")

    # also keep a full copy of best_deck.json (incl. its reported holdout numbers) as the champion export
    (OUT / "champion_deck.json.full.json").write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"wrote {OUT / 'champion_deck.json.full.json'} (full best_deck.json incl. reported metrics)")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
