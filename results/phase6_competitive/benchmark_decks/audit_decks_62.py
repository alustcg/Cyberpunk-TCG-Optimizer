"""Phase 6.2 — audit, deduplicate, write, and gate the 12 NEW submissions (14-24).

Read-only with respect to the ENGINE and to the frozen Phase 6.1 pool files:
  * never touches _submissions.py, the original deck_01..deck_13 JSONs,
    manifest.json, audit_report.json, or legality_gate_61.*
  * writes only NEW files: deck_14..deck_24 JSONs (genuinely-new decks),
    audit_report_62.json, legality_gate_62.json, manifest_62_combined.json

Checks per new submission:
  1. Exact card-name resolution against data/*.csv (NO substitutions).
     Near-miss candidates (e.g. colon->dash legend variants) are reported
     explicitly so identity decisions are auditable.
  2. Main/sideboard line-item counts and copy caps (legends 1, other 3).
  3. Colour combination per deck, derived from the DB legend data ONLY.
  4. Duplicate detection:
       a) NEW vs NEW   on full content (legends + main + sideboard)
       b) NEW vs ORIGINAL on full content
     Shared legends or colours alone do NOT make decks duplicates.

Then:
  5. Write each genuinely-new deck to deck_<sub>_<ColourCombo>.json.
  6. Run the authoritative legality gate (ctcg.cards.Deck.validate_deck +
     sideboarding_problems) on each genuinely-new deck -> legality_gate_62.json.
  7. Write the combined pool manifest (original 13 + genuinely-new) as
     manifest_62_combined.json.  manifest.json is left untouched.

Exit codes: 0 = ran clean (regardless of deck legality), 1 = unexpected error.
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(HERE))

from ctcg.cards.loader import load_cards, Card  # noqa: E402
from ctcg.cards.deck import Deck, validate_deck, sideboarding_problems  # noqa: E402
from _submissions_62 import SUBMISSIONS_62  # noqa: E402

LEGEND_MAX = 1
OTHER_MAX = 3

# ---------------------------------------------------------------------------
# DB + original pool
# ---------------------------------------------------------------------------
db = load_cards(REPO / "data")
by_name = db.by_full_name  # keys are LOWERCASE full names


def resolve(name: str):
    """Resolve a card name against the DB. Returns Card or None. No repair.

    Normalises separators: the DB uses `` - `` between legend name and
    subtitle; supplied names use `` : `` (or sometimes `` - ``).  We try
    the verbatim name first, then the colon->dash variant, so both forms
    resolve to the same Card.  No card is ever *substituted* — this is
    purely a separator normalisation for identity matching.
    """
    n = name.strip().lower()
    card = by_name.get(n)
    if card is not None:
        return card
    # try colon -> dash (normalise whitespace to single spaces)
    if ":" in n:
        candidate = re.sub(r"\s+", " ", n.replace(":", " - ", 1)).strip()
        card = by_name.get(candidate)
        if card is not None:
            return card
    return None


def near_misses(name: str, limit: int = 5) -> list[tuple[str, int]]:
    """Cheap fuzzy candidates for an unresolved name (for explicit reporting)."""
    tokens = [t for t in re.split(r"[:\- ]+", name.lower()) if len(t) >= 3]
    if not tokens:
        return []
    scored = []
    for full, card in by_name.items():
        hits = sum(1 for t in tokens if t in full)
        if hits:
            scored.append((full, hits * 10 + len(full)))
    scored.sort(key=lambda x: -x[1])
    return scored[:limit]


# Original pool: 13 deck JSONs (legends + main + sideboard)
orig_decks: dict[int, dict] = {}
for f in sorted(HERE.glob("deck_*.json")):
    m = re.match(r"deck_(\d{2})_", f.name)
    if not m:
        continue
    sub_no = int(m.group(1))
    if sub_no > 13:
        continue  # only the frozen Phase 6.1 pool here
    orig_decks[sub_no] = json.loads(f.read_text(encoding="utf-8"))

orig_manifest = json.loads((HERE / "manifest.json").read_text(encoding="utf-8"))
orig_gate = json.loads((HERE / "legality_gate_61.json").read_text(encoding="utf-8"))

# ---------------------------------------------------------------------------
# Per-submission audit
# ---------------------------------------------------------------------------
audit: list[dict] = []
for s in SUBMISSIONS_62:
    no = s["submission_no"]
    legends = list(s["legends"])
    main: Counter[str] = Counter()
    side: Counter[str] = Counter()
    for name, qty in s["main"]:
        main[name] += qty
    for name, qty in s["sideboard"]:
        side[name] += qty

    main_total = sum(main.values())
    side_total = sum(side.values())

    # --- resolution + copy caps (legends 1, other cards 3) ---
    unresolved: list[str] = []
    for name in legends:
        if resolve(name) is None:
            unresolved.append(name)
    for name, qty in main.items():
        if qty > OTHER_MAX:
            unresolved.append(f"{name} x{qty} (copy cap {OTHER_MAX})")
    for name, qty in side.items():
        if qty > OTHER_MAX:
            unresolved.append(f"sideboard: {name} x{qty} (copy cap {OTHER_MAX})")

    # near-miss report for every unresolved name (explicit, not silent)
    near: dict[str, list[str]] = {}
    for name in legends + list(main) + list(side):
        if resolve(name) is None:
            cands = near_misses(name)
            near[name] = [c for c, _ in cands]

    # --- colour identity from DB legend data only ---
    colours: set[str] = set()
    for name in legends:
        c = resolve(name)
        if c is not None and c.card_type.value == "Legend" and c.ram_colour:
            colours.add(c.ram_colour.value)
    colours = sorted(colours)

    audit.append({
        "submission_no": no,
        "legends": legends,
        "main_total": main_total,
        "sideboard_total": side_total,
        "sideboard_card_count": len(side),
        "unresolved_names": unresolved,
        "near_misses": near,
        "colours": colours,
        "main": dict(main),
        "sideboard": dict(side),
    })

# ---------------------------------------------------------------------------
# Duplicate detection — full content: legends (set) + main + sideboard
# ---------------------------------------------------------------------------
def content_key(legends: list[str], main: dict, side: dict):
    return (tuple(sorted(legends)),
            tuple(sorted((k, v) for k, v in main.items())),
            tuple(sorted((k, v) for k, v in side.items())))


new_keys = {a["submission_no"]: content_key(a["legends"], a["main"], a["sideboard"])
            for a in audit}

# a) new vs new
new_dup_groups: list[list[int]] = []
seen: dict[object, list[int]] = {}
for no, key in sorted(new_keys.items()):
    seen.setdefault(key, []).append(no)
for key, nos in seen.items():
    if len(nos) > 1:
        new_dup_groups.append(sorted(nos))

# b) new vs original (original sideboards are all empty)
new_vs_orig: dict[int, list[int]] = {}
orig_keys = {no: content_key(d["legends"], d["main"], d.get("sideboard", {}))
             for no, d in orig_decks.items()}
for no, key in sorted(new_keys.items()):
    hits = [ono for ono, okey in orig_keys.items() if okey == key]
    if hits:
        new_vs_orig[no] = sorted(hits)

# representatives: one new sub per duplicate group; subs matching an original
# are excluded from the "genuinely new" set
genuinely_new: list[int] = []
duplicated_new: dict[int, str] = {}
group_rep: dict[int, int] = {}
for group in new_dup_groups:
    group_rep[group[0]] = group[0]
    for extra in group[1:]:
        group_rep[extra] = group[0]
for no in sorted(new_keys):
    if no in new_vs_orig:
        duplicated_new[no] = f"identical to original submission {new_vs_orig[no][0]}"
    elif group_rep.get(no) is not None and group_rep[no] != no:
        duplicated_new[no] = f"identical to new submission {group_rep[no]}"
    else:
        genuinely_new.append(no)

# ---------------------------------------------------------------------------
# Write genuinely-new deck JSONs, named by colour combination
# ---------------------------------------------------------------------------
def combo_name(colours: list[str]) -> str:
    return "-".join(sorted(colours))


def deck_payload(no: int) -> dict:
    a = next(x for x in audit if x["submission_no"] == no)
    return {
        "legends": a["legends"],          # supplied order preserved
        "main": a["main"],                # supplied order preserved (insertion order)
        "sideboard": a["sideboard"],      # supplied order preserved; {} if empty
        "_provenance": {
            "submission_no": no,
            "phase": "6.2",
            "colours": a["colours"],
            "unresolved_names": a["unresolved_names"],
        },
    }


written: dict[int, str] = {}
counts_by_combo: Counter[str] = Counter()
for no in genuinely_new:
    a = next(x for x in audit if x["submission_no"] == no)
    cb = combo_name(a["colours"]) if a["colours"] else "Unresolved"
    counts_by_combo[cb] += 1

# assign numbered suffixes when several genuinely-new decks share a combo
suffix: dict[int, str] = {}
for no in sorted(genuinely_new):
    a = next(x for x in audit if x["submission_no"] == no)
    cb = combo_name(a["colours"]) if a["colours"] else "Unresolved"
    if counts_by_combo[cb] == 1:
        tag = cb
    else:
        # order genuinely-new decks by submission number within the combo
        idx = 1
        for m in sorted(genuinely_new):
            am = next(x for x in audit if x["submission_no"] == m)
            cmb = combo_name(am["colours"]) if am["colours"] else "Unresolved"
            if cmb == cb:
                if m == no:
                    break
                idx += 1
        tag = f"{cb}-{idx}"
    suffix[no] = tag

for no in genuinely_new:
    fname = f"deck_{no:02d}_{suffix[no]}.json"
    path = HERE / fname
    path.write_text(json.dumps(deck_payload(no), ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")
    written[no] = fname
    print(f"wrote {fname}  (submission {no}, {suffix[no]})")

# ---------------------------------------------------------------------------
# Legality gate on genuinely-new decks (authoritative, engine-backed)
# ---------------------------------------------------------------------------
def _resolved_key(name: str) -> str:
    """Map a supplied card name to its dash-form DB key (identity mapping,
    NO card substitution). Resolved names -> dash form (what db.get expects);
    unresolved names -> lowercased verbatim so validate_deck reports
    UNKNOWN_CARD for them instead of crashing."""
    card = resolve(name)
    if card is not None:
        return " ".join(card.full_name.split()).lower()
    return " ".join(name.split()).lower()


def build_deck(no: int) -> Deck:
    """Build the engine Deck keyed by RESOLVED dash-form names so that
    validate_deck's db.get(key) resolves legends and cards (exactly as
    Phase 6.1's decks, which were stored in dash form). Genuinely-missing
    cards are kept verbatim so they surface as UNKNOWN_CARD."""
    a = next(x for x in audit if x["submission_no"] == no)
    legends, seen = [], set()
    for name in a["legends"]:
        key = _resolved_key(name)
        if key not in seen:
            seen.add(key)
            legends.append(key)
    main: dict[str, int] = {}
    for name, qty in a["main"].items():
        key = _resolved_key(name)
        main[key] = main.get(key, 0) + qty
    side: dict[str, int] = {}
    for name, qty in a["sideboard"].items():
        key = _resolved_key(name)
        side[key] = side.get(key, 0) + qty
    return Deck(legends=legends, main=main, sideboard=side)


gate: list[dict] = []
for no in genuinely_new:
    a = next(x for x in audit if x["submission_no"] == no)
    try:
        deck = build_deck(no)
        problems = [str(i) for i in validate_deck(deck, db)] + sideboarding_problems(deck, deck)
        legal = not problems
    except Exception as exc:  # unresolved legends etc. -> hard fail, recorded
        problems = [f"GATE ERROR: {exc}"]
        legal = False
    # also record unresolved names so the report can attribute UNKNOWN_CARD fails
    gate.append({
        "label": f"deck_{no:02d}",
        "file": written.get(no),
        "submission_no": no,
        "legal": legal,
        "main_total": a["main_total"],
        "side_total": a["sideboard_total"],
        "legends": a["legends"],
        "unresolved_names": a["unresolved_names"],
        "issues": problems,
    })
    print(f"gate deck_{no:02d}: {'PASS' if legal else 'FAIL'} "
          f"({len(a['unresolved_names'])} unresolved names, {len(problems)} issues)")

(HERE / "audit_report_62.json").write_text(
    json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
(HERE / "legality_gate_62.json").write_text(
    json.dumps(gate, ensure_ascii=False, indent=2), encoding="utf-8")

# ---------------------------------------------------------------------------
# Combined pool manifest (original 13 + genuinely-new). manifest.json untouched.
# ---------------------------------------------------------------------------
new_sub_entries = []
for a in audit:
    no = a["submission_no"]
    entry = {
        "submission_no": no,
        "phase": "6.2",
        "colours": a["colours"],
        "legends": a["legends"],
        "main_card_count": a["main_total"],
        "sideboard": f"{a['sideboard_card_count']} cards / {a['sideboard_total']} lines"
                     if a["sideboard"] else "empty (as supplied)",
        "unresolved_names": a["unresolved_names"],
        "duplicate_of_submission": None,
        "duplicate_of_original_submission": new_vs_orig.get(no),
        "duplicate_of_new_submission": group_rep.get(no) if group_rep.get(no) != no else None,
        "deck_file": written.get(no),
    }
    new_sub_entries.append(entry)

combined = {
    "phase": "6.2 (combined pool: 6.1 originals + 6.2 new)",
    "purpose": "Expanded validated benchmark pool (no evaluation)",
    "provenance": "user-supplied current meta (not independently verified tournament results)",
    "card_database": {
        "source": "data/",
        "card_count": len(db.by_full_name),
        "legend_count": sum(1 for c in db.by_full_name.values() if c.card_type == "LEGEND"),
    },
    "original_pool": {
        "submissions_total": orig_manifest.get("submissions_total"),
        "unique_decks": orig_manifest.get("unique_decks"),
        "deck_files": orig_manifest.get("deck_files", {}),
        "manifest": "manifest.json (unchanged, Phase 6.1)",
        "gate": "legality_gate_61.json (9 PASS / 4 FAIL)",
    },
    "new_pool": {
        "submissions_total": len(SUBMISSIONS_62),
        "genuinely_new_decks": len(genuinely_new),
        "new_vs_new_duplicate_groups": new_dup_groups,
        "new_matching_original": {str(k): v for k, v in new_vs_orig.items()},
        "deck_files": {str(no): fname for no, fname in sorted(written.items())},
        "manifest": "manifest_62_combined.json (this file)",
        "gate": "legality_gate_62.json",
    },
    "expanded_unique_decks": len(orig_manifest.get("deck_files", {})) + len(genuinely_new),
    "submissions": [
        *orig_manifest.get("submissions", []),
        *new_sub_entries,
    ],
}
(HERE / "manifest_62_combined.json").write_text(
    json.dumps(combined, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

# ---------------------------------------------------------------------------
# Summary
# ---------------------------------------------------------------------------
passes = sum(1 for g in gate if g["legal"])
fails = len(gate) - passes
print("\n=== Phase 6.2 summary ===")
print(f"new submissions:            {len(SUBMISSIONS_62)}")
print(f"new-vs-new duplicate groups:{new_dup_groups}")
print(f"new matching an original:   {new_vs_orig}")
print(f"genuinely new decks:        {genuinely_new}")
print(f"expanded unique decks:      {combined['expanded_unique_decks']} "
      f"(13 original + {len(genuinely_new)} new)")
print(f"legality gate (new only):   {passes} PASS / {fails} FAIL")
print("\nwritten files:")
for no, fname in sorted(written.items()):
    print(f"  deck_{no:02d}: {fname}")
print("  audit_report_62.json")
print("  legality_gate_62.json")
print("  manifest_62_combined.json")
