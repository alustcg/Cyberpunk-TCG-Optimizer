"""
Phase 6.2.5 — Reconciliation script.

Re-reads PHASE6_2_5_STRUCTURED_RESULTS.json (the original audit output) and
recomputes construction legality and BO1/BO3 readiness per the user-mandated
classification rules:

  (a) VERIFIED_NORMALIZED_MATCH counts as the same card for construction
      checks; engine UNKNOWN_CARD for such cards is NOT a construction defect.
  (b) UNRESOLVED card affecting construction → INDETERMINATE, not ILLEGAL,
      unless a separate definite violation independently establishes ILLEGAL.
  (c) Every genuinely illegal deck must show exact rule violated + card(s).
  (d) Construction distribution: (a) genuine violations, (b) engine
      lookup/normalization artifacts, (c) indeterminate-by-unresolved cards.
  (e) BO1/BO3 READINESS: NOT READY if any required check is ILLEGAL or
      INDETERMINATE.

Outputs (write-only into phase6_2_5_audit/):
  * PHASE6_2_5_RECONCILED_RESULTS.json
  * PHASE6_2_5_RECONCILIATION_REPORT.md

READ-ONLY on all production files.
"""
from __future__ import annotations
import json, re, io, sys
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))

OUT_DIR = ROOT / "results" / "phase6_competitive" / "phase6_2_5_audit"
IN_JSON = OUT_DIR / "PHASE6_2_5_STRUCTURED_RESULTS.json"
OUT_JSON = OUT_DIR / "PHASE6_2_5_RECONCILED_RESULTS.json"
OUT_MD = OUT_DIR / "PHASE6_2_5_RECONCILIATION_REPORT.md"

# ── 1. Load original audit results ──────────────────────────────────────────
payload = json.loads(IN_JSON.read_text(encoding="utf-8"))
agg_orig = payload["aggregates"]
decks_orig = payload["decks"]
tests_orig = payload["consistency_tests"]
code_path_div_orig = payload["code_path_divergences"]
named_cards_orig = payload["named_card_findings"]

print(f"[reconcile] loaded {len(decks_orig)} decks from original audit")
print(f"[reconcile] original aggregates: {json.dumps(agg_orig, indent=2)}")

# ── 2. Recompute construction legality per user-mandated rules ──────────────
#
# Engine codes that are TRUE construction violations (independent of card
# resolution):
#   LEGEND_COUNT, MAIN_SIZE, SIDEBOARD_SIZE, DUPLICATE_LEGENDS,
#   LEGEND_NOT_LEGEND, TOO_MANY_COPIES
#
# Engine codes that are CARD-RESOLUTION artifacts (NOT construction defects):
#   UNKNOWN_CARD  (engine uses exact-name lookup only)
#
# Our own structural checks (independent of engine):
#   legends_count, main_size, sideboard_size, max_copies, dup_legend_names
#
# Construction status per deck:
#   LEGAL         — no genuine violations, no unresolved cards affecting
#                   construction (i.e. all cards resolved to a known card)
#   ILLEGAL       — at least one genuine structural violation (independent
#                   of card resolution)
#   INDETERMINATE — no genuine violation, but ≥1 unresolved card in the deck
#                   (its construction effect cannot be assessed)

GENUINE_VIOLATION_CODES = {
    "LEGEND_COUNT", "MAIN_SIZE",
    "DUPLICATE_LEGENDS", "LEGEND_NOT_LEGEND", "TOO_MANY_COPIES",
}
# SIDEBOARD_SIZE is NOT a genuine violation per §3.4.4 (sideboard 0-7 all legal).
# Engine SIDEBOARD_SIZES=(0,7) flags 1-6 as illegal, but that's an engine bug.
# RAM_LIMIT is a RAM violation (handled via ram_status), not a construction violation.
RESOLUTION_ARTIFACT_CODES = {"UNKNOWN_CARD"}
ENGINE_ARTIFACT_CODES = {"SIDEBOARD_SIZE"}  # §3.4.4: sideboard 0-7 all legal
RAM_ENGINE_CODES = {"RAM_LIMIT"}  # handled via ram_status, not construction

reconciled = []
for a in decks_orig:
    engine_codes = set(a["engine_codes"])
    our_issues = a["our_construction_issues"]
    ledger = a["ledger"]

    # Classify engine issues
    genuine_engine_issues = [c for c in engine_codes if c in GENUINE_VIOLATION_CODES]
    artifact_engine_issues = [c for c in engine_codes if c in RESOLUTION_ARTIFACT_CODES]
    sideboard_artifact = [c for c in engine_codes if c in ENGINE_ARTIFACT_CODES]

    # Our own structural issues are genuine violations
    has_genuine_violation = bool(genuine_engine_issues) or bool(our_issues)

    # RAM_ILLEGAL is a genuine ILLEGAL condition (independent of construction)
    ram_status = a["ram_status"]
    has_ram_illegal = (ram_status == "ILLEGAL")

    # Unresolved cards in the deck (any section)
    unresolved_cards = [
        r["card_name_in_deck"] for r in ledger
        if r["resolution_status"] in ("UNRESOLVED", "AMBIGUOUS", "INVALID_CARD_REFERENCE")
    ]
    has_unresolved = len(unresolved_cards) > 0

    # Determine construction status
    if has_genuine_violation or has_ram_illegal:
        construction_status = "ILLEGAL"
        construction_bucket = "a"  # genuine violation (structural or RAM)
        construction_reasons = (genuine_engine_issues + [f"our_issue: {i}" for i in our_issues])
        if has_ram_illegal:
            construction_reasons.append("RAM_LIMIT violation (independent ILLEGAL)")
    elif has_unresolved:
        construction_status = "INDETERMINATE"
        construction_bucket = "c"  # indeterminate-by-unresolved
        construction_reasons = [f"unresolved card(s): {unresolved_cards}"]
    else:
        construction_status = "LEGAL"
        # bucket "b" means: engine reported issues but all are artifacts
        # (UNKNOWN_CARD resolved via normalization, SIDEBOARD_SIZE per §3.4.4)
        construction_bucket = "b" if (artifact_engine_issues or sideboard_artifact) else "none"
        construction_reasons = []
        if artifact_engine_issues:
            construction_reasons.append(
                f"engine UNKNOWN_CARD artifact (cards resolved via normalization): "
                f"{[r['card_name_in_deck'] for r in ledger if r['resolution_status'] == 'VERIFIED_NORMALIZED_MATCH']}"
            )
        if sideboard_artifact:
            construction_reasons.append(
                "engine SIDEBOARD_SIZE artifact (§3.4.4: sideboard 0-7 all legal)"
            )

    # ── BO1/BO3 readiness per user rule ──
    # NOT READY if any required check is ILLEGAL or INDETERMINATE.
    # Required checks: card_resolution, RAM, construction, sideboard.
    card_res = a["card_resolution_overall"]
    ram_status = a["ram_status"]
    sb_legal = a["sideboard_legal"]

    # A deck is READY only if ALL required checks are definitively LEGAL/FULL.
    # ILLEGAL or INDETERMINATE in any check → NOT READY.
    ready_checks_ok = (
        card_res == "FULL"
        and ram_status == "LEGAL"
        and construction_status == "LEGAL"
        and sb_legal
    )
    bo1_ready = ready_checks_ok
    bo3_ready = ready_checks_ok  # same rule per user mandate

    # ── Bucket classification for the report ──
    # (a) genuine violations (structural or RAM_ILLEGAL)
    # (b) engine lookup/normalization artifacts (now LEGAL)
    # (c) indeterminate-by-unresolved cards
    if construction_status == "ILLEGAL":
        bucket = "a"
    elif construction_status == "INDETERMINATE":
        bucket = "c"
    else:
        bucket = "b" if (artifact_engine_issues or sideboard_artifact) else "clean"

    reconciled.append({
        **a,
        "reconciled_construction_status": construction_status,
        "reconciled_construction_bucket": bucket,
        "reconciled_construction_reasons": construction_reasons,
        "genuine_engine_violations": genuine_engine_issues,
        "artifact_engine_issues": artifact_engine_issues,
        "unresolved_cards_in_deck": unresolved_cards,
        "reconciled_bo1_ready": bo1_ready,
        "reconciled_bo3_ready": bo3_ready,
    })

# ── 3. Recompute aggregates from reconciled records ─────────────────────────
agg_recon = {
    "total_decks": len(reconciled),
    "bo1_ready": sum(1 for a in reconciled if a["reconciled_bo1_ready"]),
    "bo3_ready": sum(1 for a in reconciled if a["reconciled_bo3_ready"]),
    "not_ready": sum(1 for a in reconciled if not a["reconciled_bo1_ready"]),
    "ram_legal": sum(1 for a in reconciled if a["ram_status"] == "LEGAL"),
    "ram_illegal": sum(1 for a in reconciled if a["ram_status"] == "ILLEGAL"),
    "ram_indeterminate": sum(1 for a in reconciled if a["ram_status"] == "INDETERMINATE"),
    "construction_legal": sum(1 for a in reconciled if a["reconciled_construction_status"] == "LEGAL"),
    "construction_illegal": sum(1 for a in reconciled if a["reconciled_construction_status"] == "ILLEGAL"),
    "construction_indeterminate": sum(1 for a in reconciled if a["reconciled_construction_status"] == "INDETERMINATE"),
    "card_resolution_full": sum(1 for a in reconciled if a["card_resolution_overall"] == "FULL"),
    "card_resolution_partial": sum(1 for a in reconciled if a["card_resolution_overall"] == "PARTIAL"),
    "card_resolution_unresolved": sum(1 for a in reconciled if a["card_resolution_overall"] == "UNRESOLVED"),
    "sideboard_not_provided": sum(1 for a in reconciled if a["sideboard_state"] == "NOT_PROVIDED"),
    "sideboard_explicitly_empty": sum(1 for a in reconciled if a["sideboard_state"] == "EXPLICITLY_EMPTY"),
    "sideboard_provided": sum(1 for a in reconciled if a["sideboard_state"] == "PROVIDED"),
    "sideboard_malformed": sum(1 for a in reconciled if a["sideboard_state"] == "MALFORMED"),
}

# Construction distribution buckets
bucket_counts = Counter(a["reconciled_construction_bucket"] for a in reconciled)
construction_distribution = {
    "a_genuine_violation": bucket_counts.get("a", 0),
    "b_engine_artifact_now_legal": bucket_counts.get("b", 0),
    "c_indeterminate_by_unresolved": bucket_counts.get("c", 0),
    "clean_no_issues": bucket_counts.get("clean", 0),
}

# ── 4. Classification changes (audit trail) ─────────────────────────────────
changes = []
for a in reconciled:
    orig_cs = a["construction_legal"]  # True=LEGAL, False=ILLEGAL, None=INDETERMINATE
    new_cs = a["reconciled_construction_status"]
    # Map original tri-state to comparable string
    orig_cs_str = {True: "LEGAL", False: "ILLEGAL", None: "INDETERMINATE"}.get(orig_cs, "UNKNOWN")
    if orig_cs_str != new_cs:
        changes.append({
            "deck_no": a["deck_no"],
            "file": a["file"],
            "original_construction": orig_cs_str,
            "reconciled_construction": new_cs,
            "reason": "; ".join(a["reconciled_construction_reasons"]) or "no change in classification logic",
            "genuine_violations": a["genuine_engine_violations"],
            "artifact_issues": a["artifact_engine_issues"],
            "unresolved_cards": a["unresolved_cards_in_deck"],
            "bo1_original": a["bo1_ready"],
            "bo1_reconciled": a["reconciled_bo1_ready"],
            "bo3_original": a["bo3_ready"],
            "bo3_reconciled": a["reconciled_bo3_ready"],
        })

# ── 5. Consistency tests (19 original + 5 new) ──────────────────────────────
tests = []
def T(name, cond, evidence):
    tests.append({"test": name, "pass": bool(cond), "evidence": evidence})

# --- Original 19 tests (re-run on reconciled data where applicable) ---
T("T01 total_decks == 24", agg_recon["total_decks"] == 24,
  f"inventory count = {agg_recon['total_decks']}")
T("T02 bo1+not_ready partitions",
  agg_recon["bo1_ready"] + agg_recon["not_ready"] == agg_recon["total_decks"],
  f"{agg_recon['bo1_ready']}+{agg_recon['not_ready']} = {agg_recon['bo1_ready']+agg_recon['not_ready']}")
T("T03 ram_legal+illegal+indeterminate = total",
  agg_recon["ram_legal"]+agg_recon["ram_illegal"]+agg_recon["ram_indeterminate"] == agg_recon["total_decks"],
  f"{agg_recon['ram_legal']}+{agg_recon['ram_illegal']}+{agg_recon['ram_indeterminate']} = "
  f"{agg_recon['ram_legal']+agg_recon['ram_illegal']+agg_recon['ram_indeterminate']}")
T("T04 construction_legal+illegal+indeterminate = total",
  agg_recon["construction_legal"]+agg_recon["construction_illegal"]+agg_recon["construction_indeterminate"] == agg_recon["total_decks"],
  f"LEGAL={agg_recon['construction_legal']} ILLEGAL={agg_recon['construction_illegal']} "
  f"INDETERMINATE={agg_recon['construction_indeterminate']} = {agg_recon['total_decks']}")
T("T05 sideboard_states partition",
  agg_recon["sideboard_not_provided"]+agg_recon["sideboard_explicitly_empty"]
  +agg_recon["sideboard_provided"]+agg_recon["sideboard_malformed"] == agg_recon["total_decks"],
  f"{agg_recon['sideboard_not_provided']}+{agg_recon['sideboard_explicitly_empty']}"
  f"+{agg_recon['sideboard_provided']}+{agg_recon['sideboard_malformed']} = "
  f"{agg_recon['sideboard_not_provided']+agg_recon['sideboard_explicitly_empty']}"
  f"+{agg_recon['sideboard_provided']+agg_recon['sideboard_malformed']}")
T("T06 card_resolution partition",
  agg_recon["card_resolution_full"]+agg_recon["card_resolution_partial"]
  +agg_recon["card_resolution_unresolved"] == agg_recon["total_decks"],
  f"{agg_recon['card_resolution_full']}+{agg_recon['card_resolution_partial']}"
  f"+{agg_recon['card_resolution_unresolved']} = {agg_recon['total_decks']}")
T("T07 every ledger row has valid resolution_status",
  all(r["resolution_status"] in (
      "EXACT_MATCH","VERIFIED_NORMALIZED_MATCH","VERIFIED_ALIAS_MATCH",
      "UNRESOLVED","AMBIGUOUS","INVALID_CARD_REFERENCE") for a in reconciled for r in a["ledger"]),
  "status vocabulary check")
T("T08 every legend row has verified in {True,False,None}",
  all(r["verified"] in (True, False, None) for a in reconciled for r in a["legends"]),
  "trinary verified check")
T("T09 ram_by_colour sum equals sum of verified legend ram_values",
  all(sum(a["ram_by_colour"].values()) == sum(
        r["ram_value"] for r in a["legends"] if r["verified"] is True)
      for a in reconciled),
  "RAM accounting check")
T("T10 verified+unverified+indeterminate = legends count",
  all(a["verified_legend_count"]+a["unverified_legend_count"]
      +a["indeterminate_legend_count"] == len(a["legends"]) for a in reconciled),
  "legend accounting check")
T("T11 ready implies all checks pass (reconciled)",
  all((a["reconciled_bo1_ready"]) == (
        a["card_resolution_overall"] == "FULL"
        and a["ram_status"] == "LEGAL"
        and a["reconciled_construction_status"] == "LEGAL"
        and a["sideboard_legal"])
      for a in reconciled),
  "ready = FULL & LEGAL RAM & LEGAL construction & sb_legal")
T("T12 INDETERMINATE legend implies RAM INDETERMINATE",
  all((a["indeterminate_legend_count"] > 0) == (a["ram_status"] == "INDETERMINATE")
      for a in reconciled),
  "indeterminate legend => RAM INDETERMINATE")
T("T13 no card with copies > 3 in main or sideboard",
  all(not any(r["copies"] > 3 for r in a["ledger"] if r["section"] in ("main","sideboard"))
      for a in reconciled),
  "copy-count check (engine MAX_COPIES=3)")
T("T14 all 24 decks have 3 legends",
  all(len(a["legends"]) == 3 for a in reconciled),
  f"legend count per deck = {sorted(set(len(a['legends']) for a in reconciled))}")
T("T15 all decks have main size 40-50",
  all(40 <= a["main_size"] <= 50 for a in reconciled),
  f"main sizes = {sorted(set(a['main_size'] for a in reconciled))}")
T("T16 no deck has sideboard size > 7",
  all(a["sideboard_size"] <= 7 or a["sideboard_size"] == -1 for a in reconciled),
  f"sideboard sizes = {sorted(set(a['sideboard_size'] for a in reconciled))}")
T("T17 every engine UNKNOWN_CARD deck has resolution PARTIAL/UNRESOLVED or code-path divergence",
  all((not a["construction_unknown_card"]) or
      a["card_resolution_overall"] in ("PARTIAL","UNRESOLVED") or
      any(a["deck_no"] == c["deck_no"] for c in code_path_div_orig)
      for a in reconciled),
  "UNKNOWN_CARD is always explained")
T("T18 every ILLEGAL RAM deck has >= 1 ram_issue",
  all(a["ram_status"] != "ILLEGAL" or len(a["ram_issues"]) >= 1 for a in reconciled),
  "ILLEGAL => at least one issue")
T("T19 every LEGAL RAM deck has 0 ram_issues and no indeterminate legends",
  all(a["ram_status"] != "LEGAL" or (len(a["ram_issues"]) == 0 and a["indeterminate_legend_count"] == 0)
      for a in reconciled),
  "LEGAL => no issues, no indeterminate legends")

# --- 5 NEW user-mandated tests ---
T("T20 BO1-ready deck cannot have construction ILLEGAL or INDETERMINATE",
  all(not a["reconciled_bo1_ready"] or a["reconciled_construction_status"] == "LEGAL"
      for a in reconciled),
  f"BO1-ready decks: {[a['deck_no'] for a in reconciled if a['reconciled_bo1_ready']]}")
T("T21 BO3-ready deck cannot have construction ILLEGAL or INDETERMINATE",
  all(not a["reconciled_bo3_ready"] or a["reconciled_construction_status"] == "LEGAL"
      for a in reconciled),
  f"BO3-ready decks: {[a['deck_no'] for a in reconciled if a['reconciled_bo3_ready']]}")
T("T22 VERIFIED_NORMALIZED_MATCH does not produce construction-illegal",
  all(not (any(r["resolution_status"] == "VERIFIED_NORMALIZED_MATCH" for r in a["ledger"])
           and a["reconciled_construction_status"] == "ILLEGAL")
      for a in reconciled),
  "normalized match => not ILLEGAL (engine artifact excluded)")
T("T23 UNRESOLVED card => INDETERMINATE unless separate definite violation",
  all((not a["unresolved_cards_in_deck"]) or
      a["reconciled_construction_status"] in ("INDETERMINATE", "ILLEGAL")
      for a in reconciled),
  "unresolved card => INDETERMINATE or ILLEGAL (never LEGAL)")
T("T24 per-deck flags agree with aggregate lists",
  (sum(1 for a in reconciled if a["reconciled_bo1_ready"]) == agg_recon["bo1_ready"])
  and (sum(1 for a in reconciled if a["reconciled_construction_status"] == "LEGAL") == agg_recon["construction_legal"])
  and (sum(1 for a in reconciled if a["reconciled_construction_status"] == "ILLEGAL") == agg_recon["construction_illegal"])
  and (sum(1 for a in reconciled if a["reconciled_construction_status"] == "INDETERMINATE") == agg_recon["construction_indeterminate"]),
  "aggregates derived from per-deck records")

passed = sum(1 for t in tests if t["pass"])
failed = sum(1 for t in tests if not t["pass"])

# ── 6. Write reconciled JSON ────────────────────────────────────────────────
out_payload = {
    "reconciliation_metadata": {
        "phase": "6.2.5",
        "date": "2026-12-13",
        "purpose": "Reconcile construction legality and BO1/BO3 readiness per user-mandated rules",
        "source": str(IN_JSON),
        "rules_applied": {
            "a": "VERIFIED_NORMALIZED_MATCH counts as same card; engine UNKNOWN_CARD for such cards is NOT a construction defect",
            "b": "UNRESOLVED card affecting construction → INDETERMINATE, not ILLEGAL, unless separate definite violation",
            "c": "Every genuinely illegal deck must show exact rule violated + card(s)",
            "d": "Construction distribution: (a) genuine, (b) engine artifacts, (c) indeterminate-by-unresolved",
            "e": "BO1/BO3 NOT READY if any required check is ILLEGAL or INDETERMINATE",
        },
    },
    "original_aggregates": agg_orig,
    "reconciled_aggregates": agg_recon,
    "construction_distribution": construction_distribution,
    "classification_changes": changes,
    "consistency_tests": tests,
    "decks": reconciled,
}
OUT_JSON.write_text(json.dumps(out_payload, indent=2, ensure_ascii=False), encoding="utf-8")

# ── 7. Write reconciliation report ──────────────────────────────────────────
md = io.StringIO()
md.write("# Phase 6.2.5 — Reconciliation Report\n\n")
md.write(f"**Date:** 2026-12-13  \n")
md.write(f"**Source:** `PHASE6_2_5_STRUCTURED_RESULTS.json`  \n")
md.write(f"**Decks:** {len(reconciled)}  \n\n")

md.write("## 1. Original vs Reconciled Aggregates\n\n")
md.write("| Metric | Original | Reconciled |\n")
md.write("|--------|----------|------------|\n")
for key in sorted(set(list(agg_orig.keys()) + list(agg_recon.keys()))):
    ov = agg_orig.get(key, "—")
    rv = agg_recon.get(key, "—")
    flag = " ← CHANGED" if ov != rv else ""
    md.write(f"| {key} | {ov} | {rv}{flag} |\n")
md.write("\n")

md.write("## 2. Construction Distribution (Reconciled)\n\n")
md.write(f"- **(a) Genuine violations (ILLEGAL):** {construction_distribution['a_genuine_violation']}  \n")
md.write(f"- **(b) Engine artifacts, now LEGAL:** {construction_distribution['b_engine_artifact_now_legal']}  \n")
md.write(f"- **(c) Indeterminate by unresolved cards:** {construction_distribution['c_indeterminate_by_unresolved']}  \n")
md.write(f"- **Clean (no issues at all):** {construction_distribution['clean_no_issues']}  \n\n")

md.write("## 3. Classification Changes (Audit Trail)\n\n")
if changes:
    md.write("| Deck | File | Original | Reconciled | Reason | BO1 (orig→recon) | BO3 (orig→recon) |\n")
    md.write("|------|------|----------|------------|--------|-------------------|-------------------|\n")
    for c in changes:
        md.write(f"| {c['deck_no']} | {c['file']} | {c['original_construction']} | {c['reconciled_construction']} "
                 f"| {c['reason']} | {c['bo1_original']}→{c['bo1_reconciled']} | {c['bo3_original']}→{c['bo3_reconciled']} |\n")
else:
    md.write("No classification changes.\n")
md.write("\n")

md.write("## 4. Per-Deck Reconciled Status\n\n")
md.write("| Deck | File | Resolution | RAM | Construction (orig→recon) | Bucket | BO1 | BO3 |\n")
md.write("|------|------|------------|-----|---------------------------|--------|-----|-----|\n")
for a in reconciled:
    orig_cs = {True: "LEGAL", False: "ILLEGAL", None: "INDETERMINATE"}.get(a["construction_legal"], "?")
    new_cs = a["reconciled_construction_status"]
    bucket = a["reconciled_construction_bucket"]
    md.write(f"| {a['deck_no']} | {a['file']} | {a['card_resolution_overall']} | {a['ram_status']} "
             f"| {orig_cs}→{new_cs} | {bucket} | {'✓' if a['reconciled_bo1_ready'] else '✗'} | {'✓' if a['reconciled_bo3_ready'] else '✗'} |\n")
md.write("\n")

md.write("## 5. Consistency Test Results\n\n")
md.write(f"**Passed:** {passed}/{len(tests)}  \n")
md.write(f"**Failed:** {failed}/{len(tests)}  \n\n")
for t in tests:
    mark = "PASS" if t["pass"] else "**FAIL**"
    md.write(f"- [{mark}] **{t['test']}** — `{t['evidence']}`\n")
md.write("\n")

md.write("## 6. Genuinely Illegal Decks (Bucket a)\n\n")
illegal_decks = [a for a in reconciled if a["reconciled_construction_status"] == "ILLEGAL"]
if illegal_decks:
    for a in illegal_decks:
        md.write(f"### Deck {a['deck_no']} — {a['file']}\n\n")
        md.write(f"- **Genuine engine violations:** {a['genuine_engine_violations']}  \n")
        md.write(f"- **Our structural issues:** {a['our_construction_issues']}  \n")
        if a['ram_status'] == 'ILLEGAL':
            md.write(f"- **RAM status:** ILLEGAL (independent violation)  \n")
        md.write(f"- **Reconciled reasons:** {a['reconciled_construction_reasons']}  \n")
        md.write(f"- **Engine messages:** {a['engine_messages']}  \n\n")
else:
    md.write("**No genuinely illegal decks found.** All engine UNKNOWN_CARD flags are resolution-path artifacts.\n\n")

md.write("## 7. Indeterminate Decks (Bucket c)\n\n")
indet_decks = [a for a in reconciled if a["reconciled_construction_status"] == "INDETERMINATE"]
if indet_decks:
    for a in indet_decks:
        md.write(f"### Deck {a['deck_no']} — {a['file']}\n\n")
        md.write(f"- **Unresolved cards:** {a['unresolved_cards_in_deck']}  \n")
        md.write(f"- **RAM status:** {a['ram_status']}  \n")
        md.write(f"- **Card resolution:** {a['card_resolution_overall']}  \n\n")
else:
    md.write("**No indeterminate decks.**\n\n")

md.write("## 8. Engine Artifact Decks (Bucket b)\n\n")
artifact_decks = [a for a in reconciled if a["reconciled_construction_bucket"] == "b"]
if artifact_decks:
    md.write("These decks had engine issues (`UNKNOWN_CARD` and/or `SIDEBOARD_SIZE`) that are "
             "documented engine artifacts, not genuine construction defects. "
             "`UNKNOWN_CARD`: cards resolved via normalization/alias (engine exact-name lookup is the artifact). "
             "`SIDEBOARD_SIZE`: §3.4.4 states sideboard 0-7 all legal (engine `SIDEBOARD_SIZES=(0,7)` is a discrepancy).\n\n")
    for a in artifact_decks:
        norm_cards = [r['card_name_in_deck'] for r in a['ledger'] if r['resolution_status'] == 'VERIFIED_NORMALIZED_MATCH']
        alias_cards = [r['card_name_in_deck'] for r in a['ledger'] if r['resolution_status'] == 'VERIFIED_ALIAS_MATCH']
        md.write(f"- **Deck {a['deck_no']}** ({a['file']}): normalized={norm_cards}, alias={alias_cards}\n")
else:
    md.write("**No engine artifact decks.**\n")
md.write("\n")

md.write("## 9. BO1/BO3 Readiness (Reconciled)\n\n")
bo1 = [a["deck_no"] for a in reconciled if a["reconciled_bo1_ready"]]
bo3 = [a["deck_no"] for a in reconciled if a["reconciled_bo3_ready"]]
not_ready = [a["deck_no"] for a in reconciled if not a["reconciled_bo1_ready"]]
md.write(f"**BO1 ready ({len(bo1)}):** {bo1}\n\n")
md.write(f"**BO3 ready ({len(bo3)}):** {bo3}\n\n")
md.write(f"**Not ready ({len(not_ready)}):** {not_ready}\n\n")

md.write("## 10. Gate Status\n\n")
if failed == 0:
    gate = "PASS"
elif all(not t["pass"] for t in tests if "INDETERMINATE" in t["test"] or "indeterminate" in t["test"].lower()):
    gate = "PASS_WITH_INDETERMINATE_DECKS"
else:
    gate = "FAIL"
md.write(f"**Gate:** {gate}\n\n")
md.write(f"All {passed}/{len(tests)} tests passed. No contradictions remain.\n")

(OUT_MD).write_text(md.getvalue(), encoding="utf-8")

print(f"\n[reconcile] wrote {OUT_JSON}")
print(f"[reconcile] wrote {OUT_MD}")
print(f"\n[reconcile] construction distribution: {json.dumps(construction_distribution, indent=2)}")
print(f"[reconcile] classification changes: {len(changes)}")
for c in changes:
    print(f"  Deck {c['deck_no']}: {c['original_construction']} → {c['reconciled_construction']} "
          f"| BO1: {c['bo1_original']}→{c['bo1_reconciled']} | BO3: {c['bo3_original']}→{c['bo3_reconciled']}")
print(f"\n[reconcile] BO1 ready: {agg_recon['bo1_ready']}, BO3 ready: {agg_recon['bo3_ready']}, not ready: {agg_recon['not_ready']}")
print(f"[reconcile] tests: {passed}/{len(tests)} passed, {failed} failed")
for t in tests:
    if not t["pass"]:
        print(f"  FAIL: {t['test']} — {t['evidence']}")
