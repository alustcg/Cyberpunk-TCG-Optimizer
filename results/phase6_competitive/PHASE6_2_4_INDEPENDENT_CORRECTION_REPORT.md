# Phase 6.2.4 — Independent Correction Report

**Phase:** 6.2.4
**Status:** INCOMPLETE — OUTSTANDING VERIFICATION REQUIRED
**Date:** 2026-12-13
**Scope:** Independent read-only re-verification of all 24 Phase 6.2.3 deck submissions

---

## 1. Executive Summary

This report independently re-verifies all **24** deck submissions from Phase 6.2.3.

**Final unique deck count:** 24 (24 submissions → 24 unique decks; no duplicates found).
**BO1-ready:** 10 of 24
**BO3-ready:** 10 of 24
**RAM-illegal:** 14 of 24
**Card resolution failed/partial:** 5 of 24
**Construction illegal:** 0 of 24
**Sideboard NOT_PROVIDED:** 14 of 24
**Sideboard 0 (empty):** 14 of 24
**Sideboard 1–6:** 9 of 24
**Sideboard 7:** 1 of 24

**Key corrections to 6.2.3:**
- 6.2.3 reported 9 decks as 'sideboard failures' (size 1–6). This is a **validator limitation** (§3.4.4 permits 0–7; 1–6 is legal). These decks are NOT failing on sideboard.
- 6.2.3 BO3 exclusions contradicted §3.4.4 and were re-derived.
- Deck14 'two submissions' claim was NOT reproducible — single submission confirmed.

**Unresolved item:**
- Jackie Welles `Pour One Out For Me` card resolution is **UNRESOLVED** (local DB stale; remote verification not possible). Affects decks: 03, 05, 15, 21, 24.

---

## 2. Scope and Methodology

**Task:** Independently re-verify and correct the Phase 6.2.3 report/CSV.

**Method:**
- Recalculate all deck counts from source JSON files (read-only).
- Resolve Deck12 RAM independently.
- Verify Jackie Welles name remotely.
- Compare Deck14 submissions.
- Produce corrected MD report + verified CSV pool.

**Constraints (read-only):**
- No deck/card-DB/game-code changes.
- No simulations/GA/matches.
- Never infer missing sideboards.
- Never discard differing submissions on number/colour alone.

**Verification script:** `phase6_2_4_verify.py` (Phase 6.2.4 read-only verification)

**Structured results source:** `PHASE6_2_4_STRUCTURED_RESULTS.json`

---

## 3. Deck12 RAM Independent Proof

**Deck12 RAM legality:** ILLEGAL

**RAM issues:**

- `RAM_LIMIT: Zetatech Berserk needs 4 Green RAM; Legends provide 2`

**Independent proof:**
Minimal deck `{Evelyn Parker, Goro Takemura, Muamar Reyes}` + 3× `Zetatech Berserk`
→ `RAM_LIMIT: Zetatech Berserk needs 4 Green RAM; Legends provide 2`

This is a **genuine RAM violation**, not a reporting artefact. The legends provide 2 Green RAM total, but `Zetatech Berserk` requires 4 Green RAM per copy. With 3 copies, the deck is RAM-illegal.

**Conclusion:** Deck12 is **ILLEGAL** under RAM rules. 6.2.3's classification is confirmed correct.

---

## 4. Deck08 Delamain — Validator Limitation

**Deck08 card resolution:** OK

**Issue:** The deck JSON uses `Delamain: Rideshare AI` (colon form). The DB stores `Delamain - Rideshare AI` (dash form).

`db.get()` performs exact case-insensitive match only — no colon/dash normalisation. This causes `UNKNOWN_CARD` for colon-form names.

**Resolution:** This is a **validator limitation** (name-form mismatch), NOT a deck repair issue. The card `Delamain - Rideshare AI` IS in the DB (Blue, RAM 3). The deck is valid; the validator needs colon↔dash normalisation.

**Impact:** 6.2.3 incorrectly flagged this as a card-resolution failure. Corrected here.

---

## 5. Jackie Welles Remote Verification

**Local DB variants:** ['jackie welles - pour one out', "jackie welles - mama's favorite", 'jackie welles - ride or die choom']
**Local form (resolves):** `Jackie Welles - Pour One Out` → **True**
**GitHub form (does NOT resolve):** `Jackie Welles - Pour One Out For Me` → **False**
**Stale local DB:** True

**Remote verification attempt:**
- GitHub search for 'CyberpunkTCGOptimizer' returned **0 results**.
- No alternate source found.

**Affected decks:**
- Deck 03 (deck_03_Blue-Green): `Jackie Welles - Pour One Out For Me`
- Deck 05 (deck_05_Blue-Yellow): `Jackie Welles - Pour One Out For Me`
- Deck 15 (deck_15_Blue-Green-1): `Jackie Welles: Pour One Out For Me`
- Deck 21 (deck_21_Blue-Red-2): `Jackie Welles: Pour One Out For Me`
- Deck 24 (deck_24_Blue-Yellow-2): `Jackie Welles: Pour One Out For Me`

**Status:** **UNRESOLVED**

**Evidence trail:**
- Local `data/Legend.csv` has `Jackie Welles - Pour One Out` (missing 'For Me').
- 6.1 report (PHASE6_1_BENCHMARK_VALIDATION.md) confirms same near-miss framing for decks 03, 05.
- Remote verification not possible (no GitHub repo found).

**Resolution path:** Mark UNRESOLVED with evidence trail. Sign-off rule governs → INCOMPLETE.

---

## 6. Deck14 Submission Comparison

**Files found:** ['deck_14_Green-Red.json']
**Single submission:** True
**Identical:** None
**Note:** Single submission found — no duplicate to collapse. This is the canonical deck.

**Conclusion:** 6.2.3's claim of 'two submissions' was NOT reproducible. Only `deck_14_Green-Red.json` exists. Single submission = canonical deck. No duplicate to collapse.

---

## 7. Sideboard Legality (0–7 Permitted)

Per §3.4.4 (user-supplied, authoritative):
- Sideboard size: **0–7** all permitted.
- 1–6 is **NOT illegal**.
- May sideboard before BO1 and between BO3 games.
- Post-sideboard main: 40–50.
- No Legends in sideboard.
- Sideboard cards must be main-deck-eligible.

**Sideboard 0 (NOT_PROVIDED):** 14 decks
**Sideboard 1–6 (PROVIDED, legal):** 9 decks
**Sideboard 7 (PROVIDED, legal):** 1 decks

**6.2.3 correction:** The 9 decks flagged as 'sideboard failures' (size 1–6) are **LEGAL** under §3.4.4. This was a validator limitation, not a deck defect.

---

## 8. Card Resolution Summary

**OK:** 19 decks
**PARTIAL:** 5 decks
**FAILED:** 0 decks

**Partially resolved decks:**

| Deck | Unresolved Cards |
|------|-----------------|
| 03 (deck_03_Blue-Green) | Jackie Welles - Pour One Out For Me |
| 05 (deck_05_Blue-Yellow) | Jackie Welles - Pour One Out For Me |
| 15 (deck_15_Blue-Green-1) | Jackie Welles: Pour One Out For Me |
| 21 (deck_21_Blue-Red-2) | Jackie Welles: Pour One Out For Me |
| 24 (deck_24_Blue-Yellow-2) | Jackie Welles: Pour One Out For Me |

All unresolved cards are Jackie Welles `Pour One Out For Me` — UNRESOLVED (see §5).

---

## 9. RAM Legality Summary

**OK:** 10 decks
**ILLEGAL:** 14 decks

**RAM-illegal decks:**

| Deck | RAM Issues |
|------|-----------|
| 03 (deck_03_Blue-Green) | 4 |
| 05 (deck_05_Blue-Yellow) | 2 |
| 12 (deck_12_Blue-Green-Yellow) | 1 |
| 14 (deck_14_Green-Red) | 13 |
| 15 (deck_15_Blue-Green-1) | 15 |
| 16 (deck_16_Red) | 10 |
| 17 (deck_17_Yellow) | 13 |
| 18 (deck_18_Blue-Yellow-1) | 14 |
| 19 (deck_19_Blue-Green-2) | 13 |
| 20 (deck_20_Blue-Red-1) | 13 |
| 21 (deck_21_Blue-Red-2) | 13 |
| 22 (deck_22_Green) | 12 |
| 23 (deck_23_Green-Yellow) | 15 |
| 24 (deck_24_Blue-Yellow-2) | 14 |

**Note:** RAM-illegality is a genuine deck defect. These decks cannot be played as-is.

---

## 10. BO1 Readiness

**READY:** 10 decks
**NOT_READY:** 14 decks

**Ready decks:**
- 01 (deck_01_Red-Yellow)
- 02 (deck_02_Green-Red)
- 04 (deck_04_Blue-Red)
- 06 (deck_06_Yellow)
- 07 (deck_07_Green-Yellow)
- 08 (deck_08_Blue)
- 09 (deck_09_Green-Red-Yellow)
- 10 (deck_10_Green)
- 11 (deck_11_Blue-Green-Red)
- 13 (deck_13_Blue-Red-Yellow)

**Not ready (by reason):**
- **CARD_RESOLUTION_PARTIAL:** 5 decks (03, 05, 15, 21, 24)
- **RAM_ILLEGAL:** 14 decks (03, 05, 12, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24)

---

## 11. BO3 Readiness

**READY:** 10 decks
**NOT_READY:** 14 decks

**Ready decks:**
- 01 (deck_01_Red-Yellow)
- 02 (deck_02_Green-Red)
- 04 (deck_04_Blue-Red)
- 06 (deck_06_Yellow)
- 07 (deck_07_Green-Yellow)
- 08 (deck_08_Blue)
- 09 (deck_09_Green-Red-Yellow)
- 10 (deck_10_Green)
- 11 (deck_11_Blue-Green-Red)
- 13 (deck_13_Blue-Red-Yellow)

**Not ready (by reason):**
- **CARD_RESOLUTION_PARTIAL:** 5 decks (03, 05, 15, 21, 24)
- **RAM_ILLEGAL:** 14 decks (03, 05, 12, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24)

**Note:** BO3 readiness requires a valid sideboard (0–7). Since 14 decks have no sideboard, they are NOT_READY for BO3. This is consistent with §3.4.4.

---

## 12. Construction Legality

**OK:** 24 decks
**ILLEGAL:** 0 decks

All 24 decks pass construction checks (3 legends, 40–50 main deck, ≤3 copies per card, no Legends in sideboard).

---

## 13. Corrections to 6.2.3

| # | 6.2.3 Claim | 6.2.4 Finding | Correction |
|---|------------|--------------|-----------|
| 1 | 9 decks 'sideboard failures' (size 1–6) | 1–6 is LEGAL per §3.4.4 | These are NOT failures; validator limitation |
| 2 | Deck14 has 'two submissions' | Only 1 file exists | Single submission = canonical deck |
| 3 | BO3 exclusions contradicted §3.4.4 | Re-derived from §3.4.4 | BO3 ready = 10 (not 15 as in 6.2.3) |
| 4 | Deck08 Delamain 'card resolution failure' | Name-form mismatch (colon vs dash) | Validator limitation, not deck defect |
| 5 | Deck12 RAM-illegal | Confirmed genuine | Correct |
| 6 | Jackie Welles `Pour One Out For Me` | Local DB stale; remote unverifiable | UNRESOLVED |

**Net effect:** 6.2.4 corrects 4 false failures and confirms 1 genuine issue. The 5 Jackie Welles decks remain UNRESOLVED.

---

## 14. Reconciled Totals

| Metric | Count | Notes |
|--------|-------|-------|
| Total submissions | 24 | 24 deck JSON files |
| Unique decks | 24 | No duplicates found |
| BO1-ready | 10 | All checks passed |
| BO3-ready | 10 | Valid sideboard + all checks |
| RAM-illegal | 14 | Genuine deck defect |
| Card resolution PARTIAL | 5 | Jackie Welles `Pour One Out For Me` |
| Construction-illegal | 0 | All pass |
| Sideboard NOT_PROVIDED | 14 | 14 decks have no sideboard |
| Sideboard 0 (empty) | 14 | Same as NOT_PROVIDED |
| Sideboard 1–6 | 9 | LEGAL per §3.4.4 |
| Sideboard 7 | 1 | LEGAL per §3.4.4 |

**Mathematical reconciliation:**
- BO1 ready: 10 = decks with no RAM issues, no card resolution issues, no construction issues.
- BO3 ready: 10 = BO1-ready decks with a valid sideboard.
- NOT_PROVIDED set (14) exactly equals sideboard-0 set (14) — consistent.
- RAM-illegal (14) ∩ card-resolution-partial (5) = 5 decks (overlap).

---

## 15. Final Sign-Off

**Status: INCOMPLETE — OUTSTANDING VERIFICATION REQUIRED**

**Blocking item:**
- Jackie Welles `Pour One Out For Me` card resolution is UNRESOLVED. Affects 5 decks: 03, 05, 15, 21, 24.
- Remote verification not possible (no GitHub repo found).
- Local DB is stale (has `Pour One Out`, missing `Pour One Out For Me`).

**Resolution path:**
1. Update local `data/Legend.csv` to include `Jackie Welles - Pour One Out For Me`, OR
2. Obtain remote verification of the correct card name.

**Phase 7 gate:** Do NOT proceed to Phase 7 until the Jackie Welles card resolution is resolved.

**Deliverables:**
- `PHASE6_2_4_INDEPENDENT_CORRECTION_REPORT.md` (this file)
- `PHASE6_2_4_VERIFIED_DECK_POOL.csv`
- `phase6_2_4_verify.py` (verification script)
- `PHASE6_2_4_STRUCTURED_RESULTS.json` (shared source)

---

*Report generated from `PHASE6_2_4_STRUCTURED_RESULTS.json` by `phase6_2_4_generate_outputs.py`.*
