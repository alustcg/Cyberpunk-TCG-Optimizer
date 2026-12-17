#!/usr/bin/env python3
"""Check which decks are in each bucket of the reconciliation output."""
import json, pathlib

AUDIT = pathlib.Path(__file__).resolve().parent
d = json.load(open(AUDIT / "PHASE6_2_5_RECONCILED_RESULTS.json"))

for cc in d["classification_changes"]:
    bucket = "?"
    if cc["reconciled_construction"] == "ILLEGAL" and cc.get("genuine_violations"):
        bucket = "a (genuine)"
    elif cc["reconciled_construction"] == "LEGAL" and cc.get("artifact_issues"):
        bucket = "b (artifact)"
    elif cc["reconciled_construction"] == "INDETERMINATE":
        bucket = "c (indeterminate)"
    else:
        bucket = "clean"
    print(f"Deck {cc['deck_no']:2d}: {bucket:20s} artifacts={cc.get('artifact_issues', [])} unresolved={cc.get('unresolved_cards', [])}")
