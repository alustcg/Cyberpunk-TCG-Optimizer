import json

with open("results/phase6_competitive/phase6_2_5_audit/PHASE6_2_5_STRUCTURED_RESULTS.json") as f:
    data = json.load(f)

for d in data["decks"]:
    n = d["deck_no"]
    if n in (21, 24, 18):
        print(f"--- Deck {n} ---")
        print(f"  engine_codes: {d['engine_codes']}")
        print(f"  our_issues:   {d['our_construction_issues']}")
        print(f"  ledger:")
        for c in d["ledger"]:
            legend_tag = " [LEGEND]" if c.get("card_type") == "Legend" else ""
            print(f"    {c['card_name_in_deck'][:55]:55s} {c['copies']:3d}x {c['resolution_status']}{legend_tag}")
        unres = [c for c in d["ledger"] if c["resolution_status"] == "UNRESOLVED"]
        unres_leg = [c for c in unres if c.get("card_type") == "Legend"]
        print(f"  unresolved total: {len(unres)}, unresolved legends: {len(unres_leg)}")
        print()
