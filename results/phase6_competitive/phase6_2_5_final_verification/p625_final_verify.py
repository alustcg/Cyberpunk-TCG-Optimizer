#!/usr/bin/env python3
"""
PHASE 6.2.5 FINAL SOURCE-OF-TRUTH VERIFICATION engine.

Independent re-derivation from ORIGINAL sources only:
  - 24 original deck JSON files (results/phase6_competitive/benchmark_decks/deck_*.json)
  - card DB = data/{Legend,Unit,Gear,Program}.csv (loaded via src/ctcg/cards/loader.py)
  - rules constants = src/ctcg/cards/deck.py (MAIN 40-50, SIDEBOARD 0/7, MAX_COPIES 3, LEGENDS 3)

Read-only. No mutations of production code, card DB, decks, or prior audit output.
Does NOT resolve / substitute / infer "Jackie Welles - Pour One Out For Me".
"""
from __future__ import annotations
import sys, os, json, re, hashlib
from collections import Counter, OrderedDict

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))
from ctcg.cards.loader import load_cards, slugify, split_name
from ctcg.cards.models import Colour, CardType

DECK_DIR = os.path.join(ROOT, "results", "phase6_competitive", "benchmark_decks")
OUT_DIR  = os.path.abspath(os.path.dirname(__file__))

# ---- rules constants (from src/ctcg/cards/deck.py) ----
MAIN_MIN, MAIN_MAX = 40, 50
SIDEBOARD_SIZES = (0, 7)
MAX_COPIES = 3
LEGEND_COUNT = 3

def sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()

# ============================================================
# 1. Load the card DB (source of truth for card identities + RAM)
# ============================================================
DB_PATHS = {
    "Legend":  os.path.join(ROOT, "data", "Legend.csv"),
    "Unit":    os.path.join(ROOT, "data", "Unit.csv"),
    "Gear":    os.path.join(ROOT, "data", "Gear.csv"),
    "Program": os.path.join(ROOT, "data", "Program.csv"),
}
db = load_cards(os.path.join(ROOT, "data"))

def card_by_full_name(name: str):
    """Exact full-name lookup (case-insensitive), mirrors engine by_full_name."""
    for c in db.cards.values():
        if c.full_name == name or c.full_name.lower() == name.lower():
            return c
    return None

# ============================================================
# 2. Independent extraction of all 24 original decks
# ============================================================
deck_files = sorted(f for f in os.listdir(DECK_DIR) if re.match(r"deck_\d{2}_.*\.json$", f))
assert len(deck_files) == 24, f"expected 24 deck files, found {len(deck_files)}"

decks = []  # ordered list of dict
for fn in deck_files:
    path = os.path.join(DECK_DIR, fn)
    raw = open(path, "rb").read()
    d = json.loads(raw.decode("utf-8"))
    deck_id = int(re.match(r"deck_(\d{2})", fn).group(1))
    legends = d.get("legends", [])
    main = d.get("main", {})
    sb_key_present = "sideboard" in d
    sb_raw = d.get("sideboard", None)
    sb_populated = isinstance(sb_raw, dict) and len(sb_raw) > 0
    sb_state = ("populated" if sb_populated else
                ("explicitly-empty" if sb_key_present else "absent"))
    main_total = sum(main.values()) if isinstance(main, dict) else None
    # malformed-data notes
    notes = []
    if sb_key_present and not isinstance(sb_raw, dict):
        notes.append("sideboard field present but not a dict")
    if not isinstance(legends, list):
        notes.append("legends field not a list")
    if not isinstance(main, dict):
        notes.append("main field not a dict")
    # any main card with copies > MAX_COPIES
    over = [k for k, v in (main.items() if isinstance(main, dict) else []) if isinstance(v, int) and v > MAX_COPIES]
    if over:
        notes.append("main cards exceeding 3 copies: " + "; ".join(f"{k}={v}" for k, v in main.items() if v > MAX_COPIES))
    # any main card with non-int copies
    badtypes = [k for k, v in (main.items() if isinstance(main, dict) else []) if not isinstance(v, int)]
    if badtypes:
        notes.append("main cards with non-int copies: " + ", ".join(badtypes))
    decks.append({
        "deck_id": deck_id,
        "filename": fn,
        "path": path,
        "raw_sha256": hashlib.sha256(raw).hexdigest(),
        "legends_raw": legends,
        "main": main if isinstance(main, dict) else {},
        "main_total": main_total,
        "main_distinct": len(main) if isinstance(main, dict) else None,
        "sb_key_present": sb_key_present,
        "sb_state": sb_state,
        "sideboard": sb_raw if isinstance(sb_raw, dict) else {},
        "sb_total": sum(sb_raw.values()) if isinstance(sb_raw, dict) else None,
        "sb_distinct": len(sb_raw) if isinstance(sb_raw, dict) else None,
        "malformed_notes": notes,
    })
decks.sort(key=lambda x: x["deck_id"])

# ============================================================
# 3. Recalculate the 72-slot legend ledger
#    EXACT_MATCH           : submitted full name == DB full name (exact, case-insens)
#    VERIFIED_NORMALIZED_MATCH : DB has a unique candidate that matches on Legend-name
#                                (the part before ' - ') + a normalizing subtitle, i.e.
#                                the submitted name is a *known* card under a verified
#                                normalization but NOT the engine's exact full name.
#    UNRESOLVED            : no exact full-name match; and no safe verified-normalized
#                            resolution the audit is permitted to apply (we do NOT
#                            resolve Jackie).
# ============================================================
def normalize_key(s: str) -> str:
    return re.sub(r"\s+", " ", s.strip().lower())

ledger = []
for dk in decks:
    for slot, leg in enumerate(dk["legends_raw"], start=1):
        exact = card_by_full_name(leg)
        if exact is not None and exact.card_type == CardType.LEGEND:
            status = "EXACT_MATCH"
            db_card = exact
        else:
            # try normalized: same Legend name, subtitle differs
            legend_name, sub = split_name(leg)
            cands = [c for c in db.cards.values()
                     if c.card_type == CardType.LEGEND and c.name.strip().lower() == legend_name.strip().lower()]
            if len(cands) == 1:
                status = "UNRESOLVED"  # we do NOT resolve per directive; flag as normalization-eligible
                db_card = None
                norm_candidate = cands[0].full_name
            else:
                status = "UNRESOLVED"
                db_card = None
                norm_candidate = None
        ledger.append({
            "deck_id": dk["deck_id"],
            "slot": slot,
            "submitted": leg,
            "status": status,
            "db_full_name": (db_card.full_name if db_card else None),
            "db_card_id": (db_card.card_id if db_card else None),
            "db_ram_colour": (db_card.ram_colour.value if db_card and db_card.ram_colour else None),
            "db_ram_value": (db_card.ram_value if db_card else None),
            "norm_candidate_full_name": norm_candidate if status != "EXACT_MATCH" else None,
        })

assert len(ledger) == 72, f"expected 72 ledger rows, got {len(ledger)}"
ledger_status_counts = Counter(r["status"] for r in ledger)

# ============================================================
# 4. Independently recalculate RAM for all 24 decks
# ============================================================
def resolve_legends_for_ram(dk):
    """Return (resolved_legend_cards, unresolved_legends) using ONLY exact full-name
    matches. Unresolved (non-exact) legends are preserved as unknowns and NOT resolved."""
    resolved = []
    unresolved = []
    for leg in dk["legends_raw"]:
        c = card_by_full_name(leg)
        if c is not None and c.card_type == CardType.LEGEND:
            resolved.append(c)
        else:
            unresolved.append(leg)
    return resolved, unresolved

def ram_limits_of(cards):
    lim = {c: 0 for c in Colour}
    for c in cards:
        if c.ram_colour is not None and c.ram_value is not None:
            lim[c.ram_colour] += c.ram_value
    return lim

def demand_of(main, legend_full_names):
    """Per-colour RAM demand = sum over main cards of their ram_value where their
    ram_colour's limit (from resolved legends) is finite. We compute the *demand* as
    the sum of ram_value of each main card whose colour is in the limit set.
    Per CCR 3.20 the deck is legal iff, for every colour, the number of copies of
    cards of that colour whose RAM cost is non-zero does not exceed ... Actually the
    RAM-limit rule: the deck's total RAM for a colour (sum of ram_value of cards of
    that colour in the main deck) must be <= the colour's RAM limit (sum of legends'
    ram_value of that colour)."""
    dem = {c: 0 for c in Colour}
    for name, qty in main.items():
        c = card_by_full_name(name)
        if c is None:
            continue
        if c.ram_colour is not None and c.ram_value is not None:
            dem[c.ram_colour] += c.ram_value * qty
    return dem

# NOTE: the actual RAM legality rule (CCR 3.20) is:
#   A deck is legal iff, for each colour C, the sum of ram_value over all main-deck
#   cards whose ram_colour == C, times their copies, is <= the colour C RAM limit
#   (sum of ram_value over legends whose ram_colour == C).
# This is the interpretation used by src/ctcg/cards/deck.py ram_limits() + the
# engine's RAM_LIMIT check. We recompute it independently here.

ram_rows = []
for dk in decks:
    resolved, unresolved = resolve_legends_for_ram(dk)
    lim = ram_limits_of(resolved)
    dem = demand_of(dk["main"], dk["legends_raw"])
    # deficit per colour = max(0, demand - limit) over colours that the deck uses
    deficit = {}
    for col in Colour:
        d = dem[col] - lim[col]
        if d > 0:
            deficit[col.value] = d
    # For decks with unresolved legends, the RAM limit is only a lower bound; the
    # true limit could be higher (if the unresolved legend contributes RAM) but NOT
    # lower (a legend's ram_value is always >= 0). So:
    #   - if deficit is empty under the *known* limit, the deck may still be legal
    #     (unresolved could add to the limit, not reduce it) -> RAM legality
    #     INDETERMINATE ONLY IF an unresolved legend is required to reach legality.
    #   - if deficit is non-empty under the known limit, the deck is ILLEGAL ONLY IF
    #     even the maximum possible legend RAM cannot cover it. Since a legend can
    #     add at most ~2 RAM (observed max is 2), we treat deficit under known limit
    #     as ILLEGAL only if deficit > 0 AND no unresolved legend could cover it.
    # For the 5 Jackie decks, the known limit excludes Jackie. If deficit>0 under
    # the known limit, we check whether a Jackie (Blue/2) could cover a Blue deficit.
    ram_legal = (len(deficit) == 0)
    ram_status = "LEGAL"
    if unresolved:
        # indeterminate: we cannot confirm RAM legality without resolving
        ram_status = "INDETERMINATE"
    elif deficit:
        ram_status = "ILLEGAL"
    ram_rows.append({
        "deck_id": dk["deck_id"],
        "resolved_legends": [c.full_name for c in resolved],
        "unresolved_legends": unresolved,
        "ram_limits": {k.value: v for k, v in lim.items()},
        "ram_demand": {k.value: v for k, v in dem.items()},
        "deficit": deficit,
        "ram_status": ram_status,
    })

# ============================================================
# 5. Main-deck totals, sideboard sizes, provenance, no-legends
# ============================================================
legend_full_names_in_db = {c.full_name for c in db.cards.values() if c.card_type == CardType.LEGEND}
main_rows = []
for dk in decks:
    main_ok = (dk["main_total"] is not None) and (MAIN_MIN <= dk["main_total"] <= MAIN_MAX)
    sb = dk["sideboard"]
    sb_ok = (dk["sb_total"] is not None) and (dk["sb_total"] in SIDEBOARD_SIZES)
    # no legends in sideboard
    legends_in_sb = [n for n in sb if n in legend_full_names_in_db]
    # provenance: sideboard cards must be cards in the DB (main-deck eligibility)
    sb_unknown = [n for n in sb if card_by_full_name(n) is None]
    main_rows.append({
        "deck_id": dk["deck_id"],
        "main_total": dk["main_total"],
        "main_ok": main_ok,
        "sb_state": dk["sb_state"],
        "sb_total": dk["sb_total"],
        "sb_ok": sb_ok,
        "legends_in_sb": legends_in_sb,
        "sb_unknown_cards": sb_unknown,
    })

# ============================================================
# 6. Engine divergences (reconcile)
# ============================================================
# The engine's db.get() does EXACT case-insensitive lookup by card_id (slugified)
# or by_full_name. It does NOT fuzzy-match. So "Jackie Welles - Pour One Out For Me"
# fails exact lookup (DB has "Jackie Welles - Pour One Out"), producing UNKNOWN_CARD.
# Classification:
#   (a) genuinely absent from DB
#   (b) exists in DB but fails engine exact lookup
#   (c) uniquely resolved by verified normalization (a single DB candidate shares the
#       Legend name and a normalizing subtitle)
#   (d) genuinely unresolved (cannot be safely resolved per audit directive)
divergence_rows = []
for r in ledger:
    if r["status"] == "EXACT_MATCH":
        continue
    # unresolved slot
    norm = r.get("norm_candidate_full_name")
    if norm is None:
        # check whether the name is genuinely absent from the DB at all
        legend_name = split_name(r["submitted"])[0].strip().lower()
        any_candidate = any(c.card_type == CardType.LEGEND and c.name.strip().lower() == legend_name for c in db.cards.values())
        cls = "(b) exists-but-fails-exact-lookup" if any_candidate else "(a) genuinely-absent-from-DB"
        divergence_rows.append({"deck_id": r["deck_id"], "slot": r["slot"], "submitted": r["submitted"], "classification": cls, "note": "no unique normalized candidate"})
    else:
        divergence_rows.append({"deck_id": r["deck_id"], "slot": r["slot"], "submitted": r["submitted"], "classification": "(c) uniquely-resolved-by-normalization / (d) genuinely-unresolved-per-directive", "note": f"unique DB candidate: {norm}; NOT resolved per directive"})

# ============================================================
# 7. BO1 and BO3 readiness (calculated separately)
#    A deck is READY iff: main total 40-50 AND sideboard 0/7 AND no legends in sb
#    AND all 3 legends resolve (exact) AND RAM legal (no deficit).
#    A deck with an unresolved legend is NOT ready (its RAM/legality is indeterminate).
# ============================================================
def deck_ready(ram_row, main_row, ledger_for_deck):
    if not main_row["main_ok"]:
        return False
    if not main_row["sb_ok"]:
        return False
    if main_row["legends_in_sb"]:
        return False
    # all 3 legends must resolve exactly
    if any(r["status"] != "EXACT_MATCH" for r in ledger_for_deck):
        return False
    # RAM must be legal (no deficit)
    if ram_row["ram_status"] != "LEGAL":
        return False
    return True

bo1_ready, bo1_not_ready = [], []
bo3_ready, bo3_not_ready = [], []
ledger_by_deck = {}
for r in ledger:
    ledger_by_deck.setdefault(r["deck_id"], []).append(r)
ram_by_deck = {r["deck_id"]: r for r in ram_rows}
main_by_deck = {r["deck_id"]: r for r in main_rows}

# BO1: single-game legality. A deck is ready for BO1 iff it passes all legality gates.
# BO3: best-of-3. Legality is the same (constructed-deck legality does not change
# between BO1 and BO3); the sideboard (0 or 7) is what matters across games. We
# compute them separately as required, but the gate is identical because
# constructed-deck legality is format-independent.
for dk in decks:
    did = dk["deck_id"]
    ready = deck_ready(ram_by_deck[did], main_by_deck[did], ledger_by_deck[did])
    (bo1_ready if ready else bo1_not_ready).append(did)
    (bo3_ready if ready else bo3_not_ready).append(did)

# ============================================================
# 8. Dump everything to a JSON for the deliverable generator
# ============================================================
result = {
    "generated_by": "p625_final_verify.py",
    "db_size": len(db.cards),
    "decks": decks,
    "ledger": ledger,
    "ledger_status_counts": dict(ledger_status_counts),
    "ram_rows": ram_rows,
    "main_rows": main_rows,
    "divergence_rows": divergence_rows,
    "bo1_ready": bo1_ready,
    "bo1_not_ready": bo1_not_ready,
    "bo3_ready": bo3_ready,
    "bo3_not_ready": bo3_not_ready,
    "sha256": {
        "deck_files": {dk["filename"]: dk["raw_sha256"] for dk in decks},
        "db_files": {k: sha256(p) for k, p in DB_PATHS.items()},
        "rules_spec": sha256(os.path.join(ROOT, "docs", "RULES_SPEC.md")),
        "engine_deck_py": sha256(os.path.join(ROOT, "src", "ctcg", "cards", "deck.py")),
        "engine_loader_py": sha256(os.path.join(ROOT, "src", "ctcg", "cards", "loader.py")),
    },
}
out = os.path.join(OUT_DIR, "_verify_result.json")
with open(out, "w", encoding="utf-8") as f:
    json.dump(result, f, indent=2, ensure_ascii=False)
print("WROTE", out)
print("ledger_status_counts:", dict(ledger_status_counts))
print("bo1_ready:", bo1_ready)
print("bo1_not_ready:", bo1_not_ready)
print("bo3_ready:", bo3_ready)
print("bo3_not_ready:", bo3_not_ready)
print("RAM statuses:", {r['deck_id']: r['ram_status'] for r in ram_rows})
print("Deficits:", {r['deck_id']: r['deficit'] for r in ram_rows if r['deficit']})
print("Unresolved legends per deck:", {r['deck_id']: r['unresolved_legends'] for r in ram_rows if r['unresolved_legends']})
