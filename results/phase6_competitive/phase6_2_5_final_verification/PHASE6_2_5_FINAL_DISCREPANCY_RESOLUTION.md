# PHASE 6.2.5 — FINAL DISCREPANCY RESOLUTION REPORT

**Status:** FINAL
**Date:** 2026-12-13
**Scope:** Resolution of the four discrepancies identified during final
verification of the Phase 6.2.5 deliverables set.

---

## Executive Summary

All four discrepancies are resolved:

1. **Deck 12 Legend Identity:** The original submission JSON unambiguously lists
   `Goro Takemura - Vengeful Bodyguard` (not "Hands Unclean"). The ILLEGAL_RAM
   verdict is **confirmed unchanged** — both Goro DB variants are GREEN/2, and
   Deck 12's 4× Zetatech Berserk exceeds the 2-GREEN RAM limit by 2.

2. **Engine Divergence Classification:** All 72 legend slots reclassified into 4
   mutually exclusive categories. The 30 "case-sensitivity" matches are corrected
   to **separator normalization** (`": "` → `" - "` + lowercase). The 5 Jackie
   entries are category 3 (candidate exists, not resolved). Category 4 is empty.

3. **BO3 Readiness (SUPERSEDED by Discrepancy 4):** Independently verified
   against `deck.py` and `match.py`. The engine implements complete BO3
   sideboarding. However, 6 of the 18 "LEGAL" decks have sideboard sizes 1–6
   which **fail** `validate_deck()` — see Discrepancy 4.

4. **BO3 Sideboard Size Contradiction (CORRECTED):** `SIDEBOARD_SIZES = (0, 7)`
   is a tuple membership test (exactly 0 or exactly 7), NOT a range. 6 decks
   (14,17,18,20,22,23) have sideboard sizes 1–6 and are **engine-rejected**.
   Corrected engine-ready count: **12** (not 18). The rules-based 18/5/1
   classification is preserved unchanged.

**Final classification: 18 LEGAL / 5 INDETERMINATE / 1 ILLEGAL_RAM — CONFIRMED (rules-based, preserved).**
**Engine-ready: 12 decks (corrected from 18).**

---

## Discrepancy 1: Deck 12 Legend Identity

### Finding

An earlier report draft referenced "Goro Takemura - Hands Unclean" for Deck 12.
This was an error in the report, not in the underlying data.

### Evidence

Original submission `deck_12_Blue-Green-Yellow.json`:
```json
"legends": [
    "Evelyn Parker - Beautiful Enigma",
    "Goro Takemura - Vengeful Bodyguard",
    "Muamar Reyes - El Capitán"
]
```

DB records (`data/Legend.csv`):
| Legend | Colour | RAM |
|--------|--------|-----|
| `Goro Takemura - Vengeful Bodyguard` | GREEN | 2 |
| `Goro Takemura - Hands Unclean` | GREEN | 2 |

### RAM Recalculation (using verified submitted legend)

- Evelyn Parker - Beautiful Enigma: BLUE/2 → limits[BLUE] = 2
- **Goro Takemura - Vengeful Bodyguard: GREEN/2** → limits[GREEN] = 2
- Muamar Reyes - El Capitán: YELLOW/2 → limits[YELLOW] = 2

Zetatech Berserk (4 copies × GREEN) requires 4 GREEN RAM.
Limit: 2. **Deficit: 2. VERDICT: ILLEGAL.**

Deck 12 has **zero unresolved legends** — all three resolve to DB records.
The verdict is **definitive**, not indeterminate.

### Disposition

- The report's Deck 12 section is corrected to cite `Vengeful Bodyguard`.
- The ILLEGAL_RAM verdict is **confirmed unchanged**.
- `PHASE6_2_5_FINAL_DECK_CLASSIFICATION.csv` row 13 already correctly lists
  `Vengeful Bodyguard` — no correction needed there.

---

## Discrepancy 2: Engine Divergence Classification

### Finding

The prior classification (a/b/c/d) was imprecise. The "case-sensitivity" label
was **incorrect** — the 30 normalized matches are caused by **separator format**
difference, not case.

### Corrected 4-Category Classification

| Category | Count | Description |
|----------|-------|-------------|
| 1. EXACT_MATCH | 37 | Byte-identical to DB key |
| 2. VERIFIED_NORMALIZED_MATCH | 30 | `": "` → `" - "` + lowercase |
| 3. NO_EXACT_OR_NORMALIZED_MATCH_CANDIDATE_EXISTS | 5 | Jackie × 5 |
| 4. NO_CREDIBLE_CANDIDATE | 0 | (empty) |

**Total: 37 + 30 + 5 + 0 = 72 slots. Fully reconciled.**

### Normalization Procedure (byte-level verified)

```python
normalized = legend.replace(': ', ' - ').lower()
```

- Decks 01–13: submit `Name - Subtitle` (hyphen) → exact match to DB keys.
- Decks 14–24: submit `Name: Subtitle` (colon) → normalized to hyphen → unique match.
- Naive `replace(':', ' - ')` FAILS (produces double space). Must be `replace(': ', ' - ')`.
- Accented characters (e.g., `el capitán`, `les élémens`) use precomposed U+00E1
  in both DB and submissions — no accent decomposition needed.

### Jackie Welles (Category 3)

The 5 UNRESOLVED entries use the separator form as submitted in each deck:
- Decks 03, 05: `Jackie Welles - Pour One Out For Me` (dash separator)
- Decks 15, 21, 24: `Jackie Welles: Pour One Out For Me` (colon separator)

Both forms normalize to `jackie welles - pour one out for me`, which has no DB match.

- Normalized form `jackie welles - pour one out for me` → **no DB match**.
- Candidate `Jackie Welles - Pour One Out` (BLUE/2) exists but was **NOT resolved**
  per directive.
- These 5 decks remain **INDETERMINATE**.
- Sensitivity: if Jackie = BLUE/2, decks 03/05 transition to LEGAL;
  decks 15/21/24 may or may not (depending on other violations).

### Disposition

- `PHASE6_2_5_FINAL_ENGINE_DIVERGENCES.csv` **REWRITTEN** with 4-category structure.
- `PHASE6_2_5_FINAL_VERIFICATION_REPORT.md` §7 **CORRECTED** to match.
- `PHASE6_2_5_FINAL_LEGEND_LEDGER.csv` unchanged (already correct).

---

## Discrepancy 3: BO3 Readiness

### Finding

The prior report stated "BO3 readiness = same as BO1 (no additional constraints
beyond BO1)" without citing evidence. This is **corrected**: BO3 readiness was
independently verified against the engine implementation.

### Evidence

| Requirement | Source | Status |
|-------------|--------|--------|
| Sideboard size 0 or 7 | `deck.py:33` `SIDEBOARD_SIZES = (0, 7)` | ✓ |
| Legends cannot be sideboarded | `deck.py:96–98` | ✓ |
| No new cards (union ⊆ original decklist) | `deck.py:102–106` | ✓ |
| Post-sideboard main size 40–50 | `deck.py:99–100` | ✓ |
| Between-game sideboarding | `match.py:48–72` | ✓ |
| Re-sideboard from original decklist before game 3 | `match.py:53–57` | ✓ |
| Loser picks who starts game 3 | `match.py:38` | ✓ |

### Disposition

- `PHASE6_2_5_FINAL_VERIFICATION_REPORT.md` §8 **CORRECTED** with concrete evidence table.
- ⚠️ **SUPERSEDED by Discrepancy 4:** The conclusion "All 18 legal decks pass
  both BO1 and BO3 constraints" is **INCORRECT**. 6 of the 18 have sideboard
  sizes 1–6 which fail `validate_deck()`. Corrected count: **12 engine-ready decks**.

---

## Final Classification (CONFIRMED)

| Category | Count | Decks |
|----------|-------|-------|
| LEGAL (rules-based, preserved) | 18 | 01,02,04,06,07,08,09,10,11,13,14,16,17,18,19,20,22,23 |
| INDETERMINATE | 5 | 03,05,15,21,24 |
| ILLEGAL_RAM | 1 | 12 |

**18/5/1 rules-based baseline is CONFIRMED and preserved.**

### Engine-Readiness Split (see Discrepancy 4)

| Sub-category | Count | Decks |
|--------------|-------|-------|
| LEGAL + engine-ready (sb=0 or 7) | 12 | 01,02,04,06,07,08,09,10,11,13,16,19 |
| LEGAL + engine-rejected (sb=1–6) | 6 | 14,17,18,20,22,23 |

**bo1_ready: 12. bo3_ready: 12.**

---

## Changed Deliverables

| File | Change |
|------|--------|
| `PHASE6_2_5_FINAL_ENGINE_DIVERGENCES.csv` | REWRITTEN (4 categories, corrected normalization description) |
| `PHASE6_2_5_FINAL_VERIFICATION_REPORT.md` | CORRECTED (§7 divergences, §8 BO3 evidence) |
| `PHASE6_2_5_FINAL_DISCREPANCY_RESOLUTION.md` | CREATED (this file) |
| `PHASE6_2_5_FINAL_SHA256_MANIFEST.txt` | UPDATED (new hashes + this file) |

## Unchanged Deliverables (confirmed)

| File | Status |
|------|--------|
| `PHASE6_2_5_FINAL_DECK_CLASSIFICATION.csv` | **CORRECTED** (deck 12 row unchanged; 6 decks `bo1_ready` YES→NO per Discrepancy 4) |
| `PHASE6_2_5_FINAL_LEGEND_LEDGER.csv` | Unchanged |
| `PHASE6_2_5_FINAL_RAM_AUDIT.csv` | Unchanged |
| `PHASE6_2_5_FINAL_SIDEBOARD_AUDIT.csv` | Unchanged |
| `PHASE6_2_5_FINAL_RESULTS.json` | Unchanged |
| `PHASE6_2_5_FINAL_VALIDATION_REPORT.md` | Unchanged |
| `p625_results_raw.json` | Unchanged |
| `_verify_result.json` | Unchanged |

## Protected Sources (CONFIRMED UNCHANGED)

- All 24 deck JSON files
- All 4 CSV card DB files (Legend, Unit, Gear, Program)
- `src/ctcg/` engine source
- `docs/RULES_SPEC.md`
- All Phase 6.2.4 deliverables

**No production code, card DB, deck submission, rules document, or prior-phase
output was modified during this discrepancy resolution.**

---

## Discrepancy 4: BO3 Sideboard Size Contradiction (CORRECTED)

### Finding

The prior Discrepancy 3 conclusion stated "All 18 legal decks pass both BO1
and BO3 constraints" and cited `deck.py:33` `SIDEBOARD_SIZES = (0, 7)` as
evidence. This is a **self-contradiction**: `SIDEBOARD_SIZES = (0, 7)` is a
tuple membership test (exactly 0 or exactly 7), NOT a range. The sideboard
audit CSV shows 6 of the 18 "LEGAL" decks have sideboard sizes 1–6, which
**fail** `validate_deck()` at `deck.py:66`.

### Affected Decks

| Deck | Sideboard Size | In (0,7)? | Engine Verdict |
|------|---------------|-----------|----------------|
| 14 | 6 | NO | REJECTED by `validate_deck()` |
| 17 | 6 | NO | REJECTED by `validate_deck()` |
| 18 | 5 | NO | REJECTED by `validate_deck()` |
| 20 | 6 | NO | REJECTED by `validate_deck()` |
| 22 | 1 | NO | REJECTED by `validate_deck()` |
| 23 | 5 | NO | REJECTED by `validate_deck()` |

### Corrected 4-Category Analysis

**(a) Rules-spec legality:**
`docs/RULES_SPEC.md` contains **no sideboard rule** (grep confirmed 0 matches
for "sideboard"). The rules spec is silent on sideboard size. All 24 decks are
rules-legal with respect to sideboard size — there is no rule to violate.

**(b) Engine deck-construction / load:**
`src/ctcg/cards/deck.py:33` — `SIDEBOARD_SIZES = (0, 7)`.
`src/ctcg/cards/deck.py:66` — `validate_deck()` enforces membership.
Decks with sideboard totals 1–6 **FAIL** validation and cannot be loaded
into the engine for any match type.

**(c) Engine BO3 match readiness:**
`src/ctcg/sim/match.py:48` — `play_match()` requires a valid `Deck` object.
`src/ctcg/sim/match.py:52` — default policy is `NoSideboard()`.
A deck that fails `validate_deck()` (category b) **cannot enter**
`play_match()` at all. BO3 readiness is contingent on passing validation.

**(d) Engine sideboarding-operation:**
`src/ctcg/cards/deck.py:96` — `sideboarding_problems()` checks the
post-sideboard state (main size 40–50, main∩sideboard=∅, union⊆original,
no legends in sideboard). Invoked at `match.py:69` between games.
`src/ctcg/optim/matchup.py:7` — `SIDEBOARD_MAX = 7` (policy constraint).
Decks with 1–6 sideboard cards never reach this code path because they
fail at (b).

### Engine/Rules Divergence

**Three-source sideboard provenance (all consulted, no inference):**

- **(A) `docs/RULES_SPEC.md`** — contains **no sideboard rule** (grep
  confirmed 0 matches for "sideboard"). The rules spec is silent on
  sideboard size.
- **(B) User-supplied §3.4.4 text** — permits sideboard size **0–7
  inclusive** (a range). Under this text, decks with 1–6 sideboard cards
  would be legal.
- **(C) Engine code** — `src/ctcg/cards/deck.py:33`:
  `SIDEBOARD_SIZES = (0, 7)` is a **tuple membership test** (exactly 0 or
  exactly 7 only, NOT a range). `validate_deck()` at `deck.py:66` enforces
  this.

`docs/OPTIMISER.md` and `docs/UI.md` reference "7-card sideboard" but do
not specify the 0-or-7 constraint.

The divergence is between **(B)** (user-supplied text permits 1–6) and
**(C)** (engine code rejects 1–6). The rules spec **(A)** is silent.
No single source is the sole authority; the engine is the
implementation gate.

The 6 affected decks are:
- **Rules-LEGAL** (no sideboard rule violated — spec is silent)
- **Engine-REJECTED** (fail `validate_deck()` at `deck.py:66`)

This is an engine-strictness divergence: the engine is stricter than the
rules spec.

### Corrections Made

| File | Change |
|------|--------|
| `PHASE6_2_5_FINAL_DECK_CLASSIFICATION.csv` | 6 rows: `bo1_ready` YES→NO (decks 14,17,18,20,22,23) |
| `PHASE6_2_5_FINAL_VERIFICATION_REPORT.md` | §8.3(a) and §8.4 **REWRITTEN** with corrected 4-category analysis, engine-ready count 18→12 |
| `PHASE6_2_5_FINAL_DISCREPANCY_RESOLUTION.md` | This section appended |

### Corrected BO1/BO3 Readiness

| Category | Count | Decks |
|----------|-------|-------|
| LEGAL + engine-ready (sb=0 or 7) | 12 | 01,02,04,06,07,08,09,10,11,13,16,19 |
| LEGAL + engine-rejected (sb=1–6) | 6 | 14,17,18,20,22,23 |
| INDETERMINATE | 5 | 03,05,15,21,24 |
| ILLEGAL_RAM | 1 | 12 |

**bo1_ready: 12 decks. bo3_ready: 12 decks.**

The rules-based 18/5/1 classification is **preserved unchanged**.
The engine-readiness count is **corrected from 18 to 12**.
