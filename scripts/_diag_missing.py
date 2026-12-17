"""Read-only: for every missing card name in decks 08/16/19, check if the
hyphen-variant exists in the DB. Also dump the exact DB rows."""
import csv, json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

DATA = os.path.join(os.path.dirname(__file__), "..", "data")
DECKS = os.path.join(os.path.dirname(__file__), "..", "results", "phase6_competitive", "benchmark_decks")

# Load all DB names -> (file, row)
db = {}
for fname in ["Legend.csv", "Unit.csv", "Gear.csv", "Program.csv"]:
    path = os.path.join(DATA, fname)
    with open(path, encoding="utf-8-sig", newline="") as fh:
        for row in csv.DictReader(fh):
            name = (row.get("card_name") or "").strip()
            if name:
                db[name.lower()] = (fname, row)

print(f"Total card names in DB: {len(db)}")
print()

for decknum in (8, 16, 19):
    # find the deck file
    deckfile = None
    for f in sorted(os.listdir(DECKS)):
        if f.startswith(f"deck_{decknum:02d}_"):
            deckfile = f
            break
    if not deckfile:
        print(f"deck {decknum:02d}: NOT FOUND")
        continue

    with open(os.path.join(DECKS, deckfile), encoding="utf-8") as fh:
        d = json.load(fh)

    names = set(d.get("legends", []))
    names.update(d.get("main", {}).keys())
    names.update(d.get("sideboard", {}).keys())

    missing = [n for n in sorted(names) if n.lower() not in db]
    if not missing:
        print(f"deck {decknum:02d} ({deckfile}): all {len(names)} names found in DB")
        continue

    print(f"deck {decknum:02d} ({deckfile}): {len(missing)} missing name(s)")
    for name in missing:
        print(f"\n  MISSING: {name!r}")
        # try hyphen variant
        hyphen = name.replace(": ", " - ")
        if hyphen.lower() in db:
            fname, row = db[hyphen.lower()]
            print(f"  HYPHEN VARIANT FOUND: {hyphen!r}")
            print(f"    File: {fname}")
            for k in ("card_name", "card_type", "card_colour", "cost", "power", "hp", "keywords", "text"):
                v = (row.get(k) or "").strip()
                if v:
                    print(f"    {k}: {v}")
        else:
            print(f"  HYPHEN VARIANT NOT FOUND: {hyphen!r}")
            # try fuzzy
            frag = name.split(":")[0].strip().lower()
            candidates = [n for n in db if frag in n]
            if candidates:
                print(f"  FUZZY MATCHES (fragment {frag!r}):")
                for c in candidates:
                    fname, row = db[c]
                    print(f"    {c!r} ({fname})")
    print()
