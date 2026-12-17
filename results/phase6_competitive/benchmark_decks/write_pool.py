"""Phase 6.1 — build the validated benchmark-deck pool (read-only on the engine).

Takes the frozen, verbatim ``_submissions.py`` and writes:
  * one JSON per *unique* deck (13) in the project's canonical schema
    (``legends`` / ``main`` / ``sideboard``), named by colour combination
  * ``manifest.json`` — all 14 submissions, the duplicate pair linked,
    titles, colours, unresolved-name flags

Rules honoured:
  * card names, quantities, and order are preserved EXACTLY as submitted
    (JSON dict key order == submission line order)
  * near-miss names are written verbatim and only flagged — never substituted
  * the duplicate deck (sub 14) is recorded ONCE in the pool and linked to
    sub 08 in the manifest
  * sideboards are empty in the JSON (not provided by the user); the manifest
    records ``"sideboard": "not provided"`` — never an invented 7-card board

Usage:  python write_pool.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import _submissions as SUB  # noqa: E402

# Colours per submission, derived from the card DB (see audit_report.json).
COLOURS: dict[int, list[str]] = {
    1: ["Red", "Yellow"],
    2: ["Green", "Red"],
    3: ["Blue", "Green"],
    4: ["Blue", "Red"],
    5: ["Blue", "Yellow"],
    6: ["Yellow"],
    7: ["Green", "Yellow"],
    8: ["Blue"],
    14: ["Blue"],  # duplicate of 8
    9: ["Green", "Red", "Yellow"],
    10: ["Green"],
    11: ["Blue", "Green", "Red"],
    12: ["Blue", "Green", "Yellow"],
    13: ["Blue", "Red", "Yellow"],
}

# Near-miss names that are NOT in the card DB (verbatim, NOT substituted).
UNKNOWN = {
    "Jackie Welles - Pour One Out For Me",
    "Delamain: Rideshare AI",
}


def combo(colours: list[str]) -> str:
    """Canonical colour combination, e.g. "Blue/Red"."""
    return "/".join(sorted(colours))


def main_dict(sub: dict) -> dict[str, int]:
    """Flatten units + gears + programs into a single {name: copies} dict,
    preserving the exact submission order (units first, then gears, then programs)."""
    d: dict[str, int] = {}
    for name, qty in sub["units"]:
        d[name] = d.get(name, 0) + qty
    for name, qty in sub["gears"]:
        d[name] = d.get(name, 0) + qty
    for name, qty in sub["programs"]:
        d[name] = d.get(name, 0) + qty
    return d


def deck_payload(sub: dict) -> dict:
    """Canonical deck JSON for one submission, verbatim card data."""
    return {
        "legends": list(sub["legends"]),
        "main": main_dict(sub),
        "sideboard": {},   # empty: not provided by the user
    }


def main() -> None:
    subs = SUB.SUBMISSIONS

    # --- build unique decks, keyed by fingerprint (card names + counts) ---
    groups: dict[tuple, list[int]] = {}
    for s in subs:
        m = main_dict(s)
        fp = tuple((k, v) for k, v in m.items()) + (tuple(s["legends"]),)
        groups.setdefault(fp, []).append(s["submission_no"])

    assert len(groups) == 13, f"expected 13 unique decks, got {len(groups)}"
    dup = [v for v in groups.values() if len(v) > 1]
    assert dup == [[8, 14]], f"unexpected duplicate groups: {dup}"

    # representative submission number for each unique deck (smallest)
    unique_reps: dict[tuple, int] = {fp: min(members) for fp, members in groups.items()}

    # --- write one JSON per unique deck, numbered by representative sub ---
    written: dict[int, str] = {}     # rep sub no -> filename
    for rep in sorted(unique_reps.values()):
        s = next(x for x in subs if x["submission_no"] == rep)
        cb = combo(COLOURS[rep])
        fname = f"deck_{rep:02d}_{cb.replace('/', '-')}.json"
        payload = deck_payload(s)
        path = HERE / fname
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        written[rep] = fname
        print(f"wrote {fname}  (submission {rep}, {cb})")

    # --- manifest ---
    def sub_entry(no: int) -> dict:
        s = next(x for x in subs if x["submission_no"] == no)
        m = main_dict(s)
        unresolved = [k for k in list(s["legends"]) + list(m) if k in UNKNOWN]
        return {
            "submission_no": no,
            "title": s["user_title"],
            "colours": COLOURS[no],
            "legends": list(s["legends"]),
            "main_card_count": sum(m.values()),
            "sideboard": "not provided",
            "unresolved_names": unresolved,
            "duplicate_of_submission": s.get("duplicate_of_submission"),
        }

    manifest = {
        "phase": "6.1",
        "purpose": "Imported user-supplied current-meta Cyberpunk TCG decklists — validated benchmark pool (no evaluation)",
        "provenance": "user-supplied current meta (not independently verified tournament results)",
        "card_database": {
            "source": "data/",
            "card_count": 150,
            "legend_count": 26,
        },
        "submissions_total": len(subs),
        "unique_decks": len(unique_reps),
        "duplicate_groups": [[8, 14]],
        "sideboard_policy": "not provided by the user; empty in JSON, recorded as 'not provided' in manifest",
        "unresolved_name_set": sorted(UNKNOWN),
        "deck_files": {str(rep): written[rep] for rep in sorted(written)},
        "submissions": [sub_entry(s["submission_no"]) for s in subs],
    }
    mp = HERE / "manifest.json"
    mp.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote manifest.json  ({len(subs)} submissions, {len(unique_reps)} unique decks)")
    print(f"unresolved names flagged: {sorted(UNKNOWN)}")


if __name__ == "__main__":
    main()
