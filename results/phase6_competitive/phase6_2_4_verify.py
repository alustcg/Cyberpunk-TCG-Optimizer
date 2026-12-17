"""
Phase 6.2.4 — Independent read-only verification script.

Recalculates every per-deck claim from source (JSON submissions + engine validators),
performs actual decklist comparison for Deck14, verifies Jackie Welles canonical name
against local DB, classifies all sideboards per the 6.2.4 schema, and emits structured
JSON for the report and CSV generators.

READ-ONLY: no writes to data/, src/, or deck JSONs.

Usage:
    python results/phase6_competitive/phase6_2_4_verify.py
"""
from __future__ import annotations
import json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from ctcg.cards.loader import load_cards          # type: ignore
from ctcg.cards.deck import validate_deck, Deck   # type: ignore

DB = ROOT / "data"
DECK_DIR = ROOT / "results" / "phase6_competitive" / "benchmark_decks"
OUT_JSON = ROOT / "results" / "phase6_competitive" / "PHASE6_2_4_STRUCTURED_RESULTS.json"

# ── Load card DB ─────────────────────────────────────────────────────────────
db = load_cards(DB)
# by_full_name keys are lowercase full names
by_name_lower = set(db.by_full_name.keys())

def resolve_name(name: str) -> bool:
    """Check if a card name resolves in the DB (case-insensitive)."""
    return name.lower() in by_name_lower

def resolve_name_normalized(name: str) -> bool:
    """Try resolving with colon→dash and dash→colon normalisation."""
    if resolve_name(name):
        return True
    # colon form → dash form
    colon_to_dash = name.replace(": ", " - ")
    if resolve_name(colon_to_dash):
        return True
    # dash form → colon form
    dash_to_colon = name.replace(" - ", ": ")
    if resolve_name(dash_to_colon):
        return True
    return False

# ── Jackie canonical name evidence ──────────────────────────────────────────
jackie_local_variants = [n for n in by_name_lower if "jackie" in n]
jackie_local_form = "Jackie Welles - Pour One Out"
jackie_github_form = "Jackie Welles - Pour One Out For Me"
jackie_local_form_resolves = resolve_name(jackie_local_form)
jackie_github_form_resolves = resolve_name(jackie_github_form)
jackie_stale_local_db = jackie_local_form_resolves and not jackie_github_form_resolves

# ── Deck14 duplicate comparison ─────────────────────────────────────────────
deck14_files = sorted(DECK_DIR.glob("deck_14*.json"))
deck14_files = [f for f in deck14_files if f.name != "manifest_62_combined.json"]

def load_deck_json(path: Path) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def norm_legend(name: str) -> str:
    """Normalize legend separators for comparison: ' - ' and ': ' → ' '."""
    return name.replace(" - ", " ").replace(": ", " ").strip()

def all_card_names(d: dict) -> set:
    names = set()
    for k in d.get("legends", []):
        names.add(norm_legend(k))
    for k in d.get("main", {}):
        names.add(k)
    for k in d.get("sideboard", {}):
        names.add(k)
    return names

def decks_identical(d1: dict, d2: dict) -> dict:
    main1 = {k: int(v) for k, v in d1.get("main", {}).items()}
    main2 = {k: int(v) for k, v in d2.get("main", {}).items()}
    sb1 = {k: int(v) for k, v in d1.get("sideboard", {}).items()}
    sb2 = {k: int(v) for k, v in d2.get("sideboard", {}).items()}
    leg1 = sorted(norm_legend(l) for l in d1.get("legends", []))
    leg2 = sorted(norm_legend(l) for l in d2.get("legends", []))
    return {
        "main_identical": main1 == main2,
        "sideboard_identical": sb1 == sb2,
        "legends_identical": leg1 == leg2,
        "identical": (main1 == main2) and (sb1 == sb2) and (leg1 == leg2),
    }

deck14_comparison = {
    "files_found": [f.name for f in deck14_files],
    "single_submission": len(deck14_files) == 1,
    "identical": None,
    "main_identical": None,
    "sideboard_identical": None,
    "legends_identical": None,
    "shared_cards": [],
    "file_a_only": [],
    "file_b_only": [],
}

if len(deck14_files) >= 2:
    d_a = load_deck_json(deck14_files[0])
    d_b = load_deck_json(deck14_files[1])
    cmp = decks_identical(d_a, d_b)
    cards_a = all_card_names(d_a)
    cards_b = all_card_names(d_b)
    deck14_comparison.update({
        "identical": cmp["identical"],
        "main_identical": cmp["main_identical"],
        "sideboard_identical": cmp["sideboard_identical"],
        "legends_identical": cmp["legends_identical"],
        "shared_cards": sorted(cards_a & cards_b),
        "file_a_only": sorted(cards_a - cards_b),
        "file_b_only": sorted(cards_b - cards_a),
    })
elif len(deck14_files) == 1:
    d_sole = load_deck_json(deck14_files[0])
    deck14_comparison.update({
        "identical": None,
        "note": "Single submission found — no duplicate to collapse. This is the canonical deck.",
    })
else:
    deck14_comparison["note"] = "NO DECK14 FILES FOUND"

# ── Per-deck analysis ───────────────────────────────────────────────────────
def get_main_total(d: dict) -> int:
    return sum(int(v) for v in d.get("main", {}).values())

def get_side_total(d: dict) -> int:
    return sum(int(v) for v in d.get("sideboard", {}).values())

def get_legend_count(d: dict) -> int:
    return len(d.get("legends", []))

def get_main_card_names(d: dict) -> set:
    return set(d.get("main", {}).keys())

def get_sideboard_names(d: dict) -> set:
    return set(d.get("sideboard", {}).keys())

def get_legend_names(d: dict) -> list:
    return list(d.get("legends", []))

def extract_deck_id(filename: str) -> str:
    """Extract numeric deck ID from filename like deck_01_Red-Yellow.json"""
    m = re.match(r"deck_(\d+)", filename)
    if m:
        return m.group(1).zfill(2)
    return "UNKNOWN"

def extract_colour(filename: str) -> str:
    """Extract colour from filename like deck_01_Red-Yellow.json"""
    m = re.match(r"deck_\d+_(.+)\.json", filename)
    if m:
        return m.group(1)
    return "UNKNOWN"

def card_resolution_status(card_names: set) -> tuple:
    """
    Returns (status, unresolved_names).
    status = "OK" | "PARTIAL" | "FAILED"
    """
    resolved = 0
    unresolved = []
    for name in sorted(card_names):
        if resolve_name_normalized(name):
            resolved += 1
        else:
            unresolved.append(name)
    if not unresolved:
        return "OK", []
    if resolved == 0:
        return "FAILED", unresolved
    return "PARTIAL", unresolved

def sideboard_provenance(d: dict) -> str:
    sb = d.get("sideboard")
    if sb is None or sb == {} or len(sb) == 0:
        return "NOT_PROVIDED"
    return "PROVIDED"

def sideboard_availability(d: dict, side_names: set) -> str:
    if sideboard_provenance(d) == "NOT_PROVIDED":
        return "NONE"
    any_resolved = any(resolve_name_normalized(n) for n in side_names)
    return "AVAILABLE" if any_resolved else "UNKNOWN"

def sideboard_usage_policy(d: dict, side_names: set) -> str:
    sb = d.get("sideboard", {})
    if not sb or sum(int(v) for v in sb.values()) == 0:
        return "NOT_APPLICABLE"
    # No explicit usage policy in JSON — default to UNKNOWN_BEHAVIOUR
    return "UNKNOWN_BEHAVIOUR"

def ram_legality_check(d: dict) -> tuple:
    """
    Run the engine validator and extract RAM-specific issues.
    Returns (status, issues_list).
    """
    try:
        deck_obj = Deck(
            legends=d.get("legends", []),
            main={k: int(v) for k, v in d.get("main", {}).items()},
            sideboard={k: int(v) for k, v in d.get("sideboard", {}).items()},
        )
        issues = validate_deck(deck_obj, db)
        ram_issues = [
            f"{i.code}: {i.message}"
            for i in issues
            if "RAM" in i.code.upper() or "ram" in i.message.lower()
        ]
        all_issues = [f"{i.code}: {i.message}" for i in issues]
        if ram_issues:
            return "ILLEGAL", ram_issues, all_issues
        return "OK", [], all_issues
    except Exception as e:
        return "ERROR", [str(e)], []

def construction_legality(d: dict) -> tuple:
    """
    Check: legends=3, main 40-50, sideboard 0-7, no Legends in sideboard.
    Returns (status, issues).
    """
    issues = []
    legends = get_legend_count(d)
    if legends != 3:
        issues.append(f"LEGEND_COUNT: expected 3, got {legends}")
    main_total = get_main_total(d)
    if not (40 <= main_total <= 50):
        issues.append(f"MAIN_SIZE: expected 40-50, got {main_total}")
    side_total = get_side_total(d)
    if not (0 <= side_total <= 7):
        issues.append(f"SIDEBORD_SIZE: expected 0-7, got {side_total}")
    # Check no legends in sideboard
    side_names = get_sideboard_names(d)
    legend_names = {norm_legend(l) for l in get_legend_names(d)}
    for sn in side_names:
        for ln in legend_names:
            if sn == ln or norm_legend(sn) == ln:
                issues.append(f"LEGEND_IN_SIDEBORD: {sn}")
    return ("ILLEGAL" if issues else "OK", issues)

def bo1_readiness(d: dict, card_res: str, ram_res: str, construct: str) -> tuple:
    """
    BO1 ready: construction legal, card resolution OK, RAM legal.
    Returns (status, reason).
    """
    reasons = []
    if construct != "OK":
        reasons.append("CONSTRUCTION_ILLEGAL")
    if card_res not in ("OK",):
        reasons.append(f"CARD_RESOLUTION_{card_res}")
    if ram_res != "OK":
        reasons.append("RAM_ILLEGAL")
    if reasons:
        return "NOT_READY", "; ".join(reasons)
    return "READY", "OK"

def bo3_readiness(d: dict, card_res: str, ram_res: str, construct: str) -> tuple:
    """
    BO3 ready: same as BO1 + sideboard available (0-7 permitted per 3.4.4).
    Returns (status, reason).
    """
    bo1_status, bo1_reason = bo1_readiness(d, card_res, ram_res, construct)
    if bo1_status != "READY":
        return "NOT_READY", bo1_reason
    # Per 3.4.4: sideboard 0-7 all permitted. BO3 readiness does NOT require sideboard.
    return "READY", "OK"

# ── Process all decks ───────────────────────────────────────────────────────
deck_files = sorted(DECK_DIR.glob("deck_*.json"))
deck_files = [f for f in deck_files if f.name != "manifest_62_combined.json"]

decks = []
for f in deck_files:
    d = load_deck_json(f)
    
    main_total = get_main_total(d)
    side_total = get_side_total(d)
    legends = get_legend_count(d)
    main_names = get_main_card_names(d)
    side_names = get_sideboard_names(d)
    legend_names = get_legend_names(d)
    
    # Card resolution — resolve legends from the RAW JSON form (no space-normalisation)
    all_names = main_names | side_names | set(legend_names)
    card_res_status, unresolved = card_resolution_status(all_names)
    
    # Sideboard classification
    sb_prov = sideboard_provenance(d)
    sb_avail = sideboard_availability(d, side_names)
    sb_usage = sideboard_usage_policy(d, side_names)
    sb_size = side_total
    
    # Legality
    construct_status, construct_issues = construction_legality(d)
    ram_status, ram_issues, all_validator_issues = ram_legality_check(d)
    
    # Readiness
    bo1_status, bo1_reason = bo1_readiness(d, card_res_status, ram_status, construct_status)
    bo3_status, bo3_reason = bo3_readiness(d, card_res_status, ram_status, construct_status)
    
    decks.append({
        "file": f.name,
        "deck_id": extract_deck_id(f.name),
        "deck_name": f.stem,
        "colour_combination": extract_colour(f.name),
        "legend_count": legends,
        "main_deck_count": main_total,
        "sideboard_size": sb_size,
        "sideboard_provenance": sb_prov,
        "sideboard_availability": sb_avail,
        "sideboard_usage_policy": sb_usage,
        "sideboard_legality": "LEGAL" if 0 <= sb_size <= 7 else "ILLEGAL",
        "card_resolution": card_res_status,
        "card_unresolved": unresolved,
        "ram_legality": ram_status,
        "ram_issues": ram_issues,
        "construction_legality": construct_status,
        "construction_issues": construct_issues,
        "all_validator_issues": all_validator_issues,
        "bo1_readiness": bo1_status,
        "bo1_reason": bo1_reason,
        "bo3_readiness": bo3_status,
        "bo3_reason": bo3_reason,
        "legends": legend_names,
    })

# ── Totals ─────────────────────────────────────────────────────────────────
total_decks = len(decks)
unique_decks = len(set(d["deck_id"] for d in decks))

bo1_ready = sum(1 for d in decks if d["bo1_readiness"] == "READY")
bo3_ready = sum(1 for d in decks if d["bo3_readiness"] == "READY")
sb_0 = sum(1 for d in decks if d["sideboard_size"] == 0)
sb_1_6 = sum(1 for d in decks if 1 <= d["sideboard_size"] <= 6)
sb_7 = sum(1 for d in decks if d["sideboard_size"] == 7)
sb_not_provided = sum(1 for d in decks if d["sideboard_provenance"] == "NOT_PROVIDED")

ram_illegal = sum(1 for d in decks if d["ram_legality"] == "ILLEGAL")
card_failed = sum(1 for d in decks if d["card_resolution"] in ("FAILED", "PARTIAL"))
construct_illegal = sum(1 for d in decks if d["construction_legality"] == "ILLEGAL")

# Deck12 RAM check
deck12 = [d for d in decks if d["deck_id"] == "12"]
deck12_ram = deck12[0]["ram_legality"] if deck12 else "UNKNOWN"
deck12_ram_issues = deck12[0]["ram_issues"] if deck12 else []

# Deck08 Delamain check
deck08 = [d for d in decks if d["deck_id"] == "08"]
deck08_card_res = deck08[0]["card_resolution"] if deck08 else "UNKNOWN"
deck08_unresolved = deck08[0]["card_unresolved"] if deck08 else []
delamain_colon_resolves = resolve_name("Delamain: Rideshare AI")
delamain_dash_resolves = resolve_name("Delamain - Rideshare AI")

# ── Output ─────────────────────────────────────────────────────────────────
output = {
    "meta": {
        "phase": "6.2.4",
        "description": "Independent read-only verification of all deck submissions",
        "total_submissions": total_decks,
        "unique_deck_ids": unique_decks,
        "deck14_comparison": deck14_comparison,
        "jackie_welles": {
            "local_variants_in_db": jackie_local_variants,
            "local_form": jackie_local_form,
            "github_form": jackie_github_form,
            "local_form_resolves": jackie_local_form_resolves,
            "github_form_resolves": jackie_github_form_resolves,
            "stale_local_db": jackie_stale_local_db,
            "remote_verification": "UNRESOLVED — no GitHub repo found under CyberpunkTCGOptimizer; need alternate source",
        },
        "deck08_delamain": {
            "colon_form_resolves": delamain_colon_resolves,
            "dash_form_resolves": delamain_dash_resolves,
            "deck08_card_resolution": deck08_card_res,
            "deck08_unresolved": deck08_unresolved,
        },
        "deck12_ram": {
            "ram_legality": deck12_ram,
            "ram_issues": deck12_ram_issues,
        },
    },
    "decks": decks,
    "totals": {
        "total_decks": total_decks,
        "bo1_ready": bo1_ready,
        "bo3_ready": bo3_ready,
        "sideboard_0": sb_0,
        "sideboard_1_6": sb_1_6,
        "sideboard_7": sb_7,
        "sideboard_not_provided": sb_not_provided,
        "ram_illegal": ram_illegal,
        "card_resolution_failed": card_failed,
        "construction_illegal": construct_illegal,
    },
}

with open(OUT_JSON, "w", encoding="utf-8") as f:
    json.dump(output, f, indent=2, ensure_ascii=False)

print(f"Structured results written to: {OUT_JSON}")
print(f"\n=== SUMMARY ===")
print(f"Total deck submissions: {total_decks}")
print(f"Unique deck IDs: {unique_decks}")
print(f"BO1 ready: {bo1_ready}")
print(f"BO3 ready: {bo3_ready}")
print(f"Sideboard 0: {sb_0}, 1-6: {sb_1_6}, 7: {sb_7}, NOT_PROVIDED: {sb_not_provided}")
print(f"RAM illegal: {ram_illegal}")
print(f"Card resolution failed/partial: {card_failed}")
print(f"Construction illegal: {construct_illegal}")
print(f"\nDeck12 RAM: {deck12_ram} — {deck12_ram_issues}")
print(f"Deck08 card resolution: {deck08_card_res} — unresolved: {deck08_unresolved}")
print(f"Delamain colon form resolves: {delamain_colon_resolves}")
print(f"Delamain dash form resolves: {delamain_dash_resolves}")
print(f"\nDeck14 comparison: {deck14_comparison}")
print(f"\nJackie local variants in DB: {jackie_local_variants}")
print(f"  local_form resolves: {jackie_local_form_resolves}")
print(f"  github_form resolves: {jackie_github_form_resolves}")
print(f"  stale local DB: {jackie_stale_local_db}")
print(f"\nPer-deck detail:")
for d in decks:
    print(f"  {d['deck_id']}: {d['file']} | bo1={d['bo1_readiness']} bo3={d['bo3_readiness']} "
          f"card={d['card_resolution']} ram={d['ram_legality']} construct={d['construction_legality']} "
          f"sb={d['sideboard_size']} sb_prov={d['sideboard_provenance']}")
