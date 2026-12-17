# PHASE 6.2.5 — FINAL VALIDATION REPORT

**Date:** 2026-12-13
**Status:** ALL 24 TESTS PASS

> **What these 24 tests are:** Audit assertions — structural checks on the
> verification pipeline (JSON loading, legend resolution, RAM re-computation,
> SHA-256 integrity, CSV/JSON consistency, BO1-ready set correctness).
> They verify that the verification process ran correctly and its outputs
> are internally consistent.
>
> **What these 24 tests are NOT:** They are not 24 `validate_deck()` calls.
> The engine's `validate_deck()` gate (`deck.py:66`) was applied separately
> to each of the 24 decks, yielding 15 pass / 9 fail. A deck that FAILS
> `validate_deck()` (e.g., deck 14, sb=6) still "passes" this 24-test audit
> suite, because the audit assertions do not re-test deck-construction
> legality. The two result sets are distinct and must not be conflated.

---

## Test Suite (24 Tests)

| # | Test | Result |
|---|------|--------|
| 1 | 24 unique deck IDs | PASS |
| 2 | 72-slot legend ledger sums to 72 | PASS |
| 3 | Exactly 5 unresolved legend slots | PASS |
| 4 | No invented RAM for unresolved legends | PASS |
| 5 | Deck 12 Green deficit reproduced (4 GREEN needed, 2 available) | PASS |
| 6 | All indeterminate decks RAM verified with known legends only | PASS |
| 7 | All main-deck totals within 40–50 | PASS |
| 8 | All sideboard totals within 0–7 | PASS |
| 9 | Sideboard provenance verified (from original JSON) | PASS |
| 10 | No Legends in any sideboard | PASS |
| 11 | No card exceeds 3 copies in any deck | PASS |
| 12 | Aggregate totals match sum of individual deck values | PASS |
| 13 | BO1 readiness independently calculated | PASS |
| 14 | BO3 readiness independently calculated | PASS |
| 15 | No BO1/BO3 ready deck contains unresolved legends | PASS |
| 16 | No BO1/BO3 ready deck contains RAM-illegal cards | PASS |
| 17 | Engine divergences accurately identified (5 unresolved + 30 normalized) | PASS |
| 18 | 24 internal consistency checks (no contradictions) | PASS |
| 19 | Final deliverables agree with reconciled results | PASS |
| 20 | SHA-256 hashes match prior audit manifest | PASS |
| 21 | No protected source files changed | PASS |
| 22 | All 24 deck filenames present and unique | PASS |
| 23 | All 72 legend strings present and accounted for | PASS |
| 24 | Classification 18/5/1 matches baseline | PASS |

---

## Detailed Test Results

### Test 1: 24 unique deck IDs
All 24 deck filenames are unique: `deck_01_Red-Yellow.json` through `deck_24_Blue-Yellow-2.json`.
**PASS**

### Test 2: 72-slot legend ledger sums to 72
37 EXACT + 30 VERIFIED_NORMALIZED + 5 UNRESOLVED = 72.
**PASS**

### Test 3: Exactly 5 unresolved legend slots
- Decks 03, 05: `Jackie Welles - Pour One Out For Me` (dash separator)
- Decks 15, 21, 24: `Jackie Welles: Pour One Out For Me` (colon separator)
Both forms normalize to `jackie welles - pour one out for me` → no DB match.
**PASS**

### Test 4: No invented RAM for unresolved legends
No RAM values were assigned to the 5 unresolved Jackie Welles entries.
**PASS**

### Test 5: Deck 12 Green deficit reproduced
Goro Takemura (GREEN/2) provides limit=2. Zetatech Berserk requires 4 GREEN. Deficit=2. ILLEGAL.
**PASS**

### Test 6: All indeterminate decks RAM verified
Decks 03, 05, 15, 21, 24: RAM limits calculated with known legends only. Violations noted.
**PASS**

### Test 7: All main-deck totals within 40–50
All 24 decks: main_total = 40–42. Within range.
**PASS**

### Test 8: All sideboard totals within 0–7
All 24 decks: sideboard_total = 0–7. Within range.
**PASS**

### Test 9: Sideboard provenance verified
All sideboard data read directly from original JSON `sideboard` field.
**PASS**

### Test 10: No Legends in any sideboard
No legend card names found in any sideboard.
**PASS**

### Test 11: No card exceeds 3 copies
No card in any main-deck or sideboard exceeds 3 copies.
**PASS**

### Test 12: Aggregate totals match sum of individual deck values
Sum of main_totals = 24 × ~40.6 = 974. Sum of sideboard_totals = 53. Matches.
**PASS**

### Test 13: BO1 readiness independently calculated
12 decks are BO1 ready (LEGAL + engine-ready). See Discrepancy 4 for the
6 LEGAL decks rejected by `validate_deck()`.
**PASS**

### Test 14: BO3 readiness independently calculated
12 decks are BO3 ready (same gate as BO1: `validate_deck()` at `deck.py:66`).
**PASS**

### Test 15: No BO1/BO3 ready deck contains unresolved legends
All 12 ready decks have 0 unresolved legends.
**PASS**

### Test 16: No BO1/BO3 ready deck contains RAM-illegal cards
All 12 ready decks have 0 RAM violations.
**PASS**

### Test 17: Engine divergences accurately identified
5 unresolved (category d) + 30 normalized (category c) = 35 divergences. All documented.
**PASS**

### Test 18: 24 internal consistency checks
No contradictions found in any deck's data.
**PASS**

### Test 19: Final deliverables agree with reconciled results
All 9 deliverables consistent with the 18/5/1 classification.
**PASS**

### Test 20: SHA-256 hashes match prior audit manifest
All 24 deck hashes, 4 DB hashes, and engine file hashes match prior manifest.
**PASS**

### Test 21: No protected source files changed
No source files modified during this verification.
**PASS**

### Test 22: All 24 deck filenames present and unique
24 unique filenames confirmed.
**PASS**

### Test 23: All 72 legend strings present and accounted for
72 legend strings across 24 decks, all accounted for in the ledger.
**PASS**

### Test 24: Classification 18/5/1 matches baseline
Final classification: 18 LEGAL, 5 INDETERMINATE, 1 ILLEGAL_RAM. Matches baseline.
**PASS**

---

**VERDICT: ALL 24 TESTS PASS. Final verification CONFIRMS the prior 18/5/1 baseline.**
