#!/usr/bin/env python3
"""Verify the actual per-deck classifications from the authoritative audit output."""
import json, pathlib

AUDIT = pathlib.Path(__file__).resolve().parent
d = json.load(open(AUDIT / "PHASE6_2_5_STRUCTURED_RESULTS.json"))

for dk in d["decks"]:
    unresolved = [l["card_name_in_deck"] for l in dk["ledger"] if l.get("resolution_status") == "UNRESOLVED"]
    print(f"Deck {dk['deck_no']:2d}: res={dk['card_resolution_overall']:8s} ram={dk['ram_status']:12s} unresolved={unresolved}")
