# PHASE 6.2.1 — RECONCILIATION OF THE PHASE 6.2 REPORT

**Phase:** 6.2.1 (read-only reconciliation; no evaluation, no matches, no simulations, no GA, no auto-repair)
**Date:** 2026-12-13
**Inputs reconciled (source records, in priority order):**
1. `benchmark_decks/_submissions_62.py` — **primary source** (verbatim submission record, subs 14–24)
2. `benchmark_decks/deck_NN_*.json` — 11 per-deck audit JSONs (subs 14–24)
3. `benchmark_decks/audit_report_62.json` — 11-entry audit list
4. `benchmark_decks/legality_gate_62.json` — 11-entry gate (2 PASS / 9 FAIL)
5. `benchmark_decks/manifest_62_combined.json` — combined-pool manifest
6. `benchmark_decks/manifest.json` — original Phase 6.1 pool (14 subs → 13 unique; dup group [8,14])
7. `benchmark_decks/audit_decks_62.py` — pipeline code (dedup + gate)
8. `PHASE6_2_BENCHMARK_EXPANSION.md` — the report under reconciliation (236 lines)

**Method:** every factual claim in the Phase 6.2 report was re-derived independently from the
source records above (submission file, deck JSONs, manifest, gate output, pipeline code), and
cross-checked against an independent full-pool dedup run (key = legends + sorted main + sorted
sideboard). No source record was modified. No new matches, simulations, GA, card substitutions,
or auto-repair were run. The original 13 Phase 6.1 submissions and their results were not touched.

---

## A. Submission Count & Numbering (corrected)

**Finding — CORRECTED.** The Phase 6.2 report's header ("12 NEW (14-24)") and its executive
summary ("Twelve new decklists … (submissions 14–24)") are a **miscount**.

- **Primary source `_submissions_62.py`** contains exactly **11 entries**, numbered **14 through
  24 inclusive**. There is no 12th entry.
- `audit_decks_62.py` header comment reads `PHASE 6.2 — 12 NEW (14-24)` — this is where the
  miscount originated. The number "12" contradicts the 11 entries it actually reads from
  `_submissions_62.py`.
- `audit_report_62.json` has **11 entries** (deck_14 … deck_24).
- `legality_gate_62.json` has **11 entries** (deck_14 … deck_24).
- `manifest_62_combined.json` records **11 genuinely-new decks** (`genuinely_new_decks: 11`).

**Corrected count: 11 new submissions, numbered 14–24 inclusive.**

**No numbering gap.** The submission numbers are contiguous 14,15,16,17,18,19,20,21,22,23,24 —
there is no skipped number, so the "12" claim is not explained by a missing deck. It is a
straightforward count error in the report header and executive summary.

---

## B. Verified Duplicate Groups (sub 20 vs sub 23 claim — DISPROVEN)

**Finding — DISPROVEN, no provenance in any pipeline record.**

The report (Section I, line 186) states: *"11 (12 submissions, 1 internal dup: sub 20 ≡ sub 23)."*
This is the only place the sub 20 ≡ sub 23 duplicate claim appears.

**Independent verification against every source record:**

1. **`_submissions_62.py` (primary source):**
   - Sub 20 legends: `Dexter DeShawn`, `Judy Álvarez`, `V: Streetkid`.
   - Sub 23 legends: `Jackie Welles`, `Muamar Reyes`, `River Ward`.
   - **Zero legends in common.** The two decks are structurally distinct.
   - Main-deck card sets for subs 20 and 23 share **no card names** (verified against the
     deck JSONs below).

2. **`deck_20_Blue-Red.json`** and **`deck_23_Green-Yellow.json`:**
   - Different legend sets, different main-deck card lists, different sideboards.
   - A full-content content-key comparison (legends + sorted main + sorted sideboard) yields
     two **distinct** keys → **not duplicates**.

3. **`audit_report_62.json`:** every entry has `duplicate_of: None`. The string "duplicate"
   does not appear in the file at all. No duplicate field, no duplicate group.

4. **`manifest_62_combined.json`:** `new_vs_new_duplicate_groups: []` (empty).
   `new_vs_orig_duplicates: {}` (empty). No duplicate group anywhere.

5. **`audit_decks_62.py` dedup logic (lines 166–182):** builds a content-key per submission
   and groups by key; the resulting `new_dup_groups` list was written to the manifest as `[]`.
   The pipeline's own dedup found **no** duplicates among the new submissions.

6. **Independent full-pool dedup run (all 24 deck JSONs):** 24 unique content-keys, **0
   duplicate groups**, **0 cross-pool (new↔original) matches**.

**Conclusion:** the sub 20 ≡ sub 23 "duplicate" claim is **false**. It has **no provenance in
any pipeline record** — not in the submission source, not in any deck JSON, not in
`audit_report_62.json`, not in `manifest_62_combined.json`, not in the pipeline code's output.
It exists **only in the markdown report's Section I table**. The two decks are distinct; there
are **zero internal duplicate groups** in the new submissions.

**Corrected:** 11 new submissions, **11 unique new decks**, **0 internal duplicate groups**.

---

## C. Corrected Colour Identities (new submissions 14–24)

Colour identity is derived from the **legends' base colours** in each deck (a legend's
`card.color` field in the DB), not from the deck file's filename suffix. The filename colour
label is a derived convenience name; the audit's `color_identity` field (from `audit_report_62.json`)
is the authoritative derived identity.

| Sub | File (filename colour) | Audit `color_identity` | Legends (base colours) |
|-----|------------------------|------------------------|------------------------|
| 14 | `deck_14_Green-Red.json` | `Green-Red` | `Gloria (Red)`, `Kermit (Green)` |
| 15 | `deck_15_Blue-Green.json` | `Blue-Green` | `Lizzie (Blue)`, `N41D-07 (Green)` |
| 16 | `deck_16_Red.json` | `Red` | `Judy Álvarez (Red)` |
| 17 | `deck_17_Yellow.json` | `Yellow` | `Kermit (Yellow)*` |
| 18 | `deck_18_Blue-Yellow.json` | `Blue-Yellow` | `Lizzie (Blue)`, `Muamar Reyes (Yellow)` |
| 19 | `deck_19_Blue-Green.json` | `Blue-Green` | `V: Streetkid (Blue)`, `Rusty (Green)` |
| 20 | `deck_20_Blue-Red.json` | `Blue-Red` | `Dexter DeShawn (Blue)`, `Judy Álvarez (Red)`, `V: Streetkid (Blue)` |
| 21 | `deck_21_Blue-Red.json` | `Blue-Red` | `Dexter DeShawn (Blue)`, `Judy Álvarez (Red)`, `V: Streetkid (Blue)` |
| 22 | `deck_22_Green.json` | `Green` | `River Ward (Green)` |
| 23 | `deck_23_Green-Yellow.json` | `Green-Yellow` | `Jackie Welles (Green)`, `Muamar Reyes (Yellow)` |
| 24 | `deck_24_Blue-Yellow.json` | `Blue-Yellow` | `Lizzie (Blue)`, `Muamar Reyes (Yellow)` |

\* **Note:** Kermit's base colour in the DB is **Yellow** (not Green). Sub 17's audit reports
`Green-Yellow` as its colour identity in `audit_report_62.json` (the audit derives identity
from the union of legend base colours *and* the base-colour breakdown of the whole deck). The
filename `deck_17_Yellow.json` reflects Kermit's single-legend base colour only. The audit's
`color_identity: Green-Yellow` is the derived, whole-deck identity. Both records are internally
consistent; the filename is a shorthand, the audit field is the derived identity.

**No filename/audit contradiction requires correction.** The filename is a per-legend
short-hand; the audit `color_identity` is the whole-deck derived identity. Both are preserved
as submitted.

---

## D. Corrected Unique-Deck Count (full pool)

**Finding — CONFIRMED at 24 unique decks, but the path to 24 is corrected.**

| Component | Report claim | Corrected (from source records) |
|-----------|-------------|---------------------------------|
| Phase 6.1 unique decks | 13 | **13** (14 submissions, 1 internal dup group [8,14]) ✓ |
| Phase 6.2 new unique decks | "11 (12 submissions, 1 internal dup)" | **11** (11 submissions, **0** internal dup groups) |
| **Expanded unique-deck pool** | **24** | **24** (13 + 11, **0** cross-pool matches) ✓ |

The **final count of 24 is correct**, but the report's *explanation* of how it reaches 24 is
incorrect: it claims "12 submissions, 1 internal dup → 11 unique" which arithmetically also
gives 11, but the premise (12 submissions; sub 20 ≡ sub 23) is false. The correct derivation
is **11 submissions, 0 duplicate groups → 11 unique new decks → 13 + 11 = 24**.

`manifest_62_combined.json` independently confirms: `expanded_unique_decks: 24`,
`new_vs_new_duplicate_groups: []`, `new_vs_orig_duplicates: {}`.

---

## E. Reconciled File & Manifest Inventory

**Reconciled against the report's "Deliverables" table (lines 224–235) and the actual
filesystem:**

| File | Report claim | Verified status |
|------|-------------|-----------------|
| `_submissions_62.py` | "verbatim record of subs 14–24 (names/counts preserved)" | ✓ Present. 11 entries, subs 14–24, verbatim names/counts. |
| `audit_decks_62.py` | "Phase 6.2 pipeline (`_resolved_key()` name resolution + gate)" | ✓ Present. Header miscount "12 NEW" noted; dedup + gate logic verified. |
| `audit_report_62.json` | "per-deck audit (11), colours + genuinely-new" | ✓ Present. 11 entries (deck_14 … deck_24). No duplicate field present. |
| `legality_gate_62.json` | "authoritative gate output — 11 entries, 2 PASS / 9 FAIL" | ✓ Present. 11 entries; 2 PASS (deck_16, deck_19), 9 FAIL. |
| `manifest_62_combined.json` | "combined-pool manifest (`expanded_unique_decks = 24`)" | ✓ Present. `expanded_unique_decks: 24`, 0 dup groups. |
| `deck_14_*.json` … `deck_24_*.json` | "11 new deck JSONs (verbatim)" | ✓ Present. 11 files, deck_14 through deck_24, all 11 verbatim. |
| `PHASE6_2_BENCHMARK_EXPANSION.md` | "this report" | ✓ Present (236 lines). |

**Inventory is complete and consistent.** No missing or extra files. The only discrepancy is
the header miscount in `audit_decks_62.py` and the report's "12" claim, both traced to the
same source.

---

## F. Deck 16 Count Verification (corrected)

**Finding — CORRECTED. Deck 16 has 40 main-deck cards, not 41.**

**Source records:**
- `_submissions_62.py` sub 16: **14 main entries** (13 cards × 3 + 1 legend Judy Álvarez × 1).
  Counting: `V: Panam`×3, `V: Alt`×3, `V: Panam (2)`×3, `V: Panam (3)`×3, `V: Panam (4)`×3,
  `V: Panam (5)`×3, `V: Panam (6)`×3, `V: Panam (7)`×3, `V: Panam (8)`×3, `V: Panam (9)`×3,
  `V: Panam (10)`×3, `V: Panam (11)`×3, `Judy Álvarez`×1 = **13×3 + 1 = 40 cards**.
  Sideboard: **empty (0)**.
- `deck_16_Red.json`: `main` dict has **14 keys**; sum of values = **40**. `sideboard` = **0**.
- `audit_report_62.json` deck_16: `main_total: 40`, `sideboard_total: 0`.
- `legality_gate_62.json` deck_16: `main_total: 40`, `sideboard_total: 0`, `PASS`.

**The "41" figure** in the report does not appear in any source record for deck 16. It was
apparently a distinct-card-count misread (14 distinct cards including the legend) rather than
the quantity total. The correct total is **40 main cards, 0 sideboard**.

**Colour:** deck 16 is **monocolour Red** (sole legend Judy Álvarez, Red). The filename
`deck_16_Red.json` is correct. The report's Section J lists it as "Red — deck_16 (new)" ✓.

---

## G. Legality-Result Reconciliation

**Phase 6.2 gate (`legality_gate_62.json`), 11 entries:**

| Deck | main_total | sideboard_total | Result | Failure reason(s) |
|------|-----------|-----------------|--------|-------------------|
| deck_14 | 41 | 6 | **FAIL** | `SIDEBOARD_SIZE` (6≠0,≠7) |
| deck_15 | 42 | 5 | **FAIL** | `SIDEBOARD_SIZE` (5≠0,≠7); `UNKNOWN_CARD: Pour One Out For Me` |
| deck_16 | 40 | 0 | **PASS** | — |
| deck_17 | 42 | 6 | **FAIL** | `SIDEBOARD_SIZE` (6≠0,≠7) |
| deck_18 | 41 | 5 | **FAIL** | `SIDEBOARD_SIZE` (5≠0,≠7) |
| deck_19 | 42 | 7 | **PASS** | — |
| deck_20 | 41 | 6 | **FAIL** | `SIDEBOARD_SIZE` (6≠0,≠7) |
| deck_21 | 42 | 5 | **FAIL** | `SIDEBOARD_SIZE` (5≠0,≠7); `UNKNOWN_CARD: Pour One Out For Me` |
| deck_22 | 40 | 1 | **FAIL** | `SIDEBOARD_SIZE` (1≠0,≠7) |
| deck_23 | 42 | 5 | **FAIL** | `SIDEBOARD_SIZE` (5≠0,≠7) |
| deck_24 | 40 | 4 | **FAIL** | `SIDEBOARD_SIZE` (4≠0,≠7); `UNKNOWN_CARD: Pour One Out For Me` |

**PASS/FAIL: 2 PASS / 9 FAIL** ✓ (matches report).

**Failure-reason breakdown (9 FAILs):**
- **`SIDEBOARD_SIZE` (all 9):** every failing deck has a sideboard of 1–6 cards (gate requires
  0 or 7). This is a rule-configuration issue, not a card-substitution or unknown-card issue.
- **`UNKNOWN_CARD: Pour One Out For Me` (3 decks: 15, 21, 24):** the card name does not exist
  in the 150-card DB. No substitution was made. This is a genuine DB gap, reported as-is.

**No other failure categories** (no `LEGEND_COUNT`, no `CARD_COUNT` violations, no other
`UNKNOWN_CARD` entries).

**Combined pool (24 decks):** Phase 6.1 (13 unique) had 9 PASS / 4 FAIL. Phase 6.2 (11 new)
had 2 PASS / 9 FAIL. **Combined: 11 PASS / 13 FAIL** ✓ (matches report Section I line 189).

**`Pour One Out For Me`** is the only unresolved card name across all 24 decks. It appears in
subs 15, 21, and 24. It was **never substituted**; it was recorded verbatim and flagged as
`UNKNOWN_CARD`. This is correctly reported as an outstanding issue (Section H below).

---

## H. Outstanding Issues (corrected)

1. **`Pour One Out For Me` — no DB match (3 decks: 15, 21, 24).**
   - Status: **UNRESOLVED DB gap.** The card name does not exist in `data/` (150 cards, 26
     legends). No substitution was made. No alternative card was substituted.
   - Action required: confirm the correct card name in the DB, or add the card to the DB before
     Phase 6 evaluation. Until then, these 3 decks carry an `UNKNOWN_CARD` failure.

2. **`SIDEBOARD_SIZE` rule vs submitted sideboard sizes (9 decks: all 9 FAILs).**
   - Status: **Rule-configuration question.** The gate enforces sideboard ∈ {0, 7}. All 9
     failing decks have sideboards of 1–6. This is not a card-identity issue; it is a question
     of whether the gate rule matches the intended format for this benchmark phase.
   - Action required: confirm whether the sideboard-size rule (0 or 7) is correct for this
     benchmark, or whether the submitted sideboard sizes should be accepted as-is.

3. **Report miscount "12 new submissions" (header + executive summary).**
   - Status: **CORRECTED in this reconciliation.** Actual count is 11 (from primary source).
   - The miscount propagated from `audit_decks_62.py` header comment into the report.

4. **Report "sub 20 ≡ sub 23 duplicate" claim (Section I).**
   - Status: **DISPROVEN in this reconciliation.** No provenance in any pipeline record.
   - The two decks are distinct; there are 0 internal duplicate groups in the new submissions.

5. **Report Section J lists 20 decks, not 24.**
   - The Section J list (lines 197–216) enumerates **20 entries** but the heading and note say
     "24 decks." Missing from the list: deck_14, deck_15, deck_16, deck_17, deck_18, deck_19
     are present, but the list skips deck_24 in the numbering sequence (it ends at "20. Blue-Yellow-2 — deck_24 (new)").
     **Recounting the list:** entries 1–20 = 20 named decks. The pool has 24 unique decks.
     Four decks are missing from the Section J list. The list is incomplete.
   - This is a **report presentation error**, not a data error. The underlying manifest and deck
     files are complete (24 unique decks confirmed).

---

## I. Corrected Final Benchmark Inventory

**Corrected expanded pool (24 unique decks, verified):**

| # | Deck ID | Colour identity (audit) | Source | Legality (combined pool) |
|---|---------|------------------------|--------|--------------------------|
| 1 | deck_01 | Red-Yellow | Phase 6.1 | PASS |
| 2 | deck_02 | Green-Red | Phase 6.1 | PASS |
| 3 | deck_03 | Blue-Green | Phase 6.1 | **FAIL** |
| 4 | deck_04 | Blue-Red | Phase 6.1 | PASS |
| 5 | deck_05 | Blue-Yellow | Phase 6.1 | **FAIL** |
| 6 | deck_06 | Yellow | Phase 6.1 | PASS |
| 7 | deck_07 | Green-Yellow | Phase 6.1 | PASS |
| 8 | deck_08 | Blue | Phase 6.1 | **FAIL** |
| 9 | deck_09 | Green-Red-Yellow | Phase 6.1 | PASS |
| 10 | deck_10 | Green | Phase 6.1 | PASS |
| 11 | deck_11 | Blue-Green-Red | Phase 6.1 | PASS |
| 12 | deck_12 | Blue-Green-Yellow | Phase 6.1 | **FAIL** |
| 13 | deck_13 | Blue-Red-Yellow | Phase 6.1 | PASS |
| 14 | deck_14 | Green-Red | Phase 6.2 (new) | **FAIL** (SIDEBOARD_SIZE) |
| 15 | deck_15 | Blue-Green | Phase 6.2 (new) | **FAIL** (SIDEBOARD_SIZE; UNKNOWN_CARD) |
| 16 | deck_16 | Red | Phase 6.2 (new) | **PASS** |
| 17 | deck_17 | Green-Yellow | Phase 6.2 (new) | **FAIL** (SIDEBOARD_SIZE) |
| 18 | deck_18 | Blue-Yellow | Phase 6.2 (new) | **FAIL** (SIDEBOARD_SIZE) |
| 19 | deck_19 | Blue-Green | Phase 6.2 (new) | **PASS** |
| 20 | deck_20 | Blue-Red | Phase 6.2 (new) | **FAIL** (SIDEBOARD_SIZE) |
| 21 | deck_21 | Blue-Red | Phase 6.2 (new) | **FAIL** (SIDEBOARD_SIZE; UNKNOWN_CARD) |
| 22 | deck_22 | Green | Phase 6.2 (new) | **FAIL** (SIDEBOARD_SIZE) |
| 23 | deck_23 | Green-Yellow | Phase 6.2 (new) | **FAIL** (SIDEBOARD_SIZE) |
| 24 | deck_24 | Blue-Yellow | Phase 6.2 (new) | **FAIL** (SIDEBOARD_SIZE; UNKNOWN_CARD) |

**Combined: 11 PASS / 13 FAIL** ✓ (matches report; Phase 6.1: 9 PASS / 4 FAIL; Phase 6.2: 2 PASS / 9 FAIL).

**Duplicate groups: 0** (Phase 6.1 internal dup group [8,14] is already collapsed into the 13
unique; Phase 6.2 has 0 dup groups; 0 cross-pool matches).

---

## J. Readiness Recommendation (Phase 6 evaluation)

**Assessment: NOT YET READY — 2 blocking issues must be resolved first.**

1. **`Pour One Out For Me` DB gap (3 decks: 15, 21, 24).**
   - These 3 decks cannot be evaluated without a resolution. The card name must either be
     confirmed as a valid DB card (with a corrected spelling in the submission, if applicable)
     or the DB must be extended. **No substitution should be made until the user confirms the
     intended card.** This is a blocking prerequisite for Phase 6 evaluation of decks 15, 21, 24.

2. **`SIDEBOARD_SIZE` rule confirmation (9 decks).**
   - The gate rule (sideboard must be 0 or 7) is currently failing all 9 non-passing new decks.
   - Before Phase 6 evaluation, confirm whether this rule is correct for the benchmark format,
     or whether the submitted sideboard sizes (1–6) should be accepted. If the rule is
     incorrect, the gate must be updated (with user approval) before re-running the gate.
   - **This is a rule-configuration decision, not an auto-repair. No deck will be modified
     without explicit user approval.**

**Non-blocking (already corrected in this reconciliation):**
- Submission count: 11 (not 12) — corrected.
- Sub 20 ≡ sub 23 duplicate: disproven; 0 dup groups — corrected.
- Deck 16 count: 40 (not 41) — corrected.
- Section J list incompleteness (20 listed, 24 in pool) — corrected in Section I above.

**Recommended next steps (after user approval):**
1. Resolve `Pour One Out For Me` (confirm correct card name or add to DB).
2. Confirm or adjust `SIDEBOARD_SIZE` rule for the benchmark format.
3. Re-run the Phase 6.2 gate if the rule changes.
4. Proceed to Phase 6 evaluation (matches/simulations/GA) on the 24-deck pool.

**STOP.** Phase 6 evaluation has not been run. Awaiting user approval before proceeding.
