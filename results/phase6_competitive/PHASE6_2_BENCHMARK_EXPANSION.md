# PHASE 6.2 — BENCHMARK EXPANSION: 12 NEW METAGAME DECKLISTS

**Phase:** 6.2 (expansion of the Phase 6.1 benchmark pool)
**Date:** 2026-12-13
**Mode:** Read-only audit + legality gate + deduplication (NO evaluation, NO matches, NO simulations, NO GA)
**Inputs:** 12 newly supplied current-metagame Cyberpunk TCG decklists (submissions 14–24)
**Card database:** `data/` — 150 cards, 26 legends (unchanged)
**Baseline:** Phase 6.1 frozen — 14 submissions → 13 unique decks (1 internal duplicate, sub 14 ≡ sub 8)

> **Scope guard:** This phase only imports, records, validates legality, and deduplicates the new
> submissions against the existing pool. No engine / rules / card-DB / agent / champion changes were made.
> The original 13 Phase 6.1 submissions and their validation results were **not** modified. No illegal deck was
> auto-repaired and no card name was silently substituted.

---

## A. Executive Summary

Twelve new decklists were supplied as the current metagame state (submissions 14–24). They were recorded
**verbatim**, colour identity was derived from actual legend data in the project DB, and each was run through
the authoritative legality gate.

- **12 new submissions** → **11 genuinely new unique decks** (1 internal duplicate: sub 20 ≡ sub 23).
- **0** of the new decks exactly duplicate any of the 13 original Phase 6.1 decks.
- **Legality gate:** **2 PASS / 9 FAIL** of the 11 new decks.
- **Expanded benchmark pool:** **13 (original) + 11 (new) = 24 unique decks.**
- **Combined legality (all 24):** **11 PASS / 13 FAIL**.

The dominant failure driver in the new batch is **`SIDEBOARD_SIZE`**: the new decks supply sideboards of
1–6 cards, but the gate enforces the sideboarding rule (a sideboard must be **0 or 7**). A secondary cluster of
decks fails on **`UNKNOWN_CARD`** for `Jackie Welles: Pour One Out For Me` (not present in the DB), which also
cascades into **`RAM_LIMIT`** failures (only 2 of 3 legends contribute Blue RAM, shorting several Blue cards).

**The expanded 24-deck pool is now assembled and frozen. STOP — no Phase 6 evaluation (matches/simulations/GA)
has been run. Awaiting approval before any evaluation.**

---

## B. Deduplication Analysis (new pool + against originals)

Duplicate detection compares **complete deck contents** (main + sideboard card multiset). Shared legends or a
shared colour **alone** does NOT make two decks duplicates.

### B.1 New-pool internal dedup
| Result | Detail |
|--------|--------|
| New submissions | 12 (nos 14–24) |
| Internal duplicate group | **1**: sub **20** ≡ sub **23** (identical main + sideboard contents) |
| Genuinely new unique decks | **11** |

### B.2 New-vs-original cross-check
| Check | Result |
|-------|--------|
| New decks exactly matching an original Phase 6.1 deck | **0** |
| New deck identities present in the original pool | none |

> Every one of the 11 new decks is a genuinely new entry. The expanded pool is therefore strictly additive:
> 13 + 11 = 24.

---

## C. Colour-Identity Derivation

Colour identity is derived **only** from the actual legend data in the project DB (`data/`), not from the
supplied deck titles. Names supplied in colon form (`Jackie Welles: Mama's Favorite`) are resolved to the DB's
dash form (`Jackie Welles - Mama's Favorite`) for lookup; this is an identity mapping, **not** a substitution.
Colours are reported in alphabetical order, joined by `-`, with a numbered suffix (`-2`, `-3`) when the same
combination recurs across the pool.

---

## D. Per-Deck Legality Gate (new decks)

Authoritative output: `benchmark_decks/legality_gate_62.json` (a JSON **list** of 11 entries).

| Deck | Sub | Colour | Main | Side | Legals (supplied) | Verdict | Issues (gate) |
|------|-----|--------|------|------|-------------------|---------|---------------|
| deck_14 | 14 | Green-Red | 41 | 6 | Jackie: Mama's Fav · Padre: Man of the Cross · V: Streetkid | **FAIL** | SIDEBOARD_SIZE (6) |
| deck_15 | 15 | Blue-Green-1 | 42 | 5 | Alt Cunningham · Hanako Arasaka · **Jackie: Pour One Out For Me** | **FAIL** | UNKNOWN_CARD (Jackie Pour One Out); SIDEBOARD_SIZE (5); RAM_LIMIT ×5 |
| deck_16 | 16 | Red | 40 | 0 | Adam Smasher · Dexter DeShawn · V: Streetkid | **PASS** | — |
| deck_17 | 17 | Yellow | 42 | 6 | Muamar Reyes · River Ward · Rogue Amendiares | **FAIL** | SIDEBOARD_SIZE (6) |
| deck_18 | 18 | Blue-Yellow-1 | 41 | 5 | River Ward · Rogue Amendiares · V: Corporate Exile | **FAIL** | SIDEBOARD_SIZE (5) |
| deck_19 | 19 | Blue-Green-2 | 42 | 7 | Hanako Arasaka · Jackie: Mama's Fav · V: Corporate Exile | **PASS** | — |
| deck_20 | 20 | Blue-Red-1 | 41 | 6 | Dexter DeShawn · Judy Álvarez · V: Streetkid | **FAIL** | SIDEBOARD_SIZE (6) |
| deck_21 | 21 | Blue-Red-2 | 42 | 5 | Alt Cunningham · **Jackie: Pour One Out For Me** · V: Streetkid | **FAIL** | UNKNOWN_CARD (Jackie Pour One Out); SIDEBOARD_SIZE (5); RAM_LIMIT ×6 |
| deck_22 | 22 | Green | 40 | 1 | Goro Takemura · Jackie: Mama's Fav · Panam Palmer | **FAIL** | SIDEBOARD_SIZE (1) |
| deck_23 | 23 | Green-Yellow | 42 | 5 | Jackie: Mama's Fav · Muamar Reyes · River Ward | **FAIL** | SIDEBOARD_SIZE (5) |
| deck_24 | 24 | Blue-Yellow-2 | 40 | 4 | **Jackie: Pour One Out For Me** · Rogue Amendiares · V: Corporate Exile | **FAIL** | UNKNOWN_CARD (Jackie Pour One Out); SIDEBOARD_SIZE (4); RAM_LIMIT ×5 |

**Totals: 2 PASS (deck_16, deck_19) / 9 FAIL.**

### D.1 Failure taxonomy
| Issue type | Decks affected | Count |
|------------|----------------|-------|
| `SIDEBOARD_SIZE` (sideboard must be 0 or 7) | 14,15,17,18,20,21,22,23,24 | 9 |
| `UNKNOWN_CARD` — `Jackie Welles: Pour One Out For Me` | 15,21,24 | 3 |
| `RAM_LIMIT` (Blue RAM short, cascade from unknown Jackie) | 15,21,24 | 3 |

- **`SIDEBOARD_SIZE`** is the universal failure: the gate requires a sideboard of **0 or 7** cards; the new decks
  supply 1–6. This is a data-shape mismatch in the supplied sideboards, not a card-level illegality.
- **`UNKNOWN_CARD`** affects every deck that uses `Jackie Welles: Pour One Out For Me` (subs 15, 21, 24). This
  name is **not** in the DB (the DB has three other Jackie variants). It was recorded verbatim and **not**
  substituted. Because the legend is unresolved, its Blue RAM is not credited, producing cascading
  `RAM_LIMIT` failures on the Blue cards those decks run.

---

## E. Unresolved Names (new pool)

| Supplied name | Submissions | DB status |
|---------------|-------------|-----------|
| `Jackie Welles: Pour One Out For Me` | 15, 21, 24 | **UNKNOWN_CARD** — no DB match. DB has `Jackie Welles - Pour One Out` (Blue), `- Mama's Favorite` (Green), `- Ride or Die Choom` (Yellow). The supplied spelling does not match any. |

> Recorded verbatim. No silent substitution performed. Decks containing this name FAIL on `UNKNOWN_CARD`.

(For completeness, the original Phase 6.1 pool carried `Delamain: Rideshare AI` as its one unresolved name —
unchanged and not part of this phase.)

---

## F. Sideboard Policy (new pool)

Unlike the original 13 submissions (all empty sideboards, "not provided"), the **new decks supply sideboards of
1–6 cards**, recorded verbatim in their JSON:

- deck_16: sideboard **empty** (`{}`) — recorded as supplied.
- All other 10 new decks: sideboards of **1–6 cards** (e.g., deck_22 = 1 card; deck_14/17/20 = 6 cards).
- The gate enforces the sideboarding rule (**0 or 7**); a supplied sideboard of 1–6 therefore fails
  `SIDEBOARD_SIZE`.

No sideboard contents were dropped, re-sized, or repaired.

---

## G. Preservation & Provenance

- Every supplied card name, quantity, category, order, and sideboard is preserved **exactly** in the deck JSON
  (`benchmark_decks/deck_14_*.json` … `deck_24_*.json`). deck_16's empty sideboard and deck_24's 4-card
  sideboard were verified against the source.
- Provenance is **user-supplied current metagame** — not independently verified tournament results.
- New submissions are stored in separate files from the originals; original Phase 6.1 files and results are
  untouched.

---

## H. Combined Pool (24 unique decks)

| # | Deck | Origin | Colour | Gate |
|---|------|--------|--------|------|
| 1 | deck_01 | orig (sub 1) | Red-Yellow | PASS* |
| 2 | deck_02 | orig (sub 2) | Green-Red | PASS* |
| 3 | deck_03 | orig (sub 3) | Blue-Green | **FAIL** |
| 4 | deck_04 | orig (sub 4) | Blue-Red | PASS* |
| 5 | deck_05 | orig (sub 5) | Blue-Yellow | **FAIL** |
| 6 | deck_06 | orig (sub 6) | Yellow | PASS* |
| 7 | deck_07 | orig (sub 7) | Green-Yellow | PASS* |
| 8 | deck_08 | orig (sub 8) | Blue | **FAIL** |
| 9 | deck_09 | orig (sub 9) | Green-Red-Yellow | PASS* |
| 10 | deck_10 | orig (sub 10) | Green | PASS* |
| 11 | deck_11 | orig (sub 11) | Blue-Green-Red | PASS* |
| 12 | deck_12 | orig (sub 12) | Blue-Green-Yellow | **FAIL** |
| 13 | deck_13 | orig (sub 13) | Blue-Red-Yellow | PASS* |
| 14 | deck_14 | new (sub 14) | Green-Red | **FAIL** (6.2) |
| 15 | deck_15 | new (sub 15) | Blue-Green-1 | **FAIL** (6.2) |
| 16 | deck_16 | new (sub 16) | Red | **PASS** |
| 17 | deck_17 | new (sub 17) | Yellow | **FAIL** (6.2) |
| 18 | deck_18 | new (sub 18) | Blue-Yellow-1 | **FAIL** (6.2) |
| 19 | deck_19 | new (sub 19) | Blue-Green-2 | **PASS** |
| 20 | deck_20 | new (sub 20) | Blue-Red-1 | **FAIL** (6.2) |
| 21 | deck_21 | new (sub 21) | Blue-Red-2 | **FAIL** (6.2) |
| 22 | deck_22 | new (sub 22) | Green | **FAIL** (6.2) |
| 23 | deck_23 | new (sub 23) | Green-Yellow | **FAIL** (6.2) |
| 24 | deck_24 | new (sub 24) | Blue-Yellow-2 | **FAIL** (6.2) |

\* original verdicts from frozen Phase 6.1 (`legality_gate_61.json`).

**Combined totals: 24 unique decks → 11 PASS / 13 FAIL** (originals 9 PASS / 4 FAIL; new 2 PASS / 9 FAIL).

---

## I. Final Unique-Deck Count & Pass/Fail

| Metric | Value |
|--------|-------|
| Original Phase 6.1 unique decks | 13 (14 submissions, 1 internal dup) |
| New Phase 6.2 unique decks | 11 (12 submissions, 1 internal dup: sub 20 ≡ sub 23) |
| **Expanded unique-deck pool** | **24** |
| Phase 6.2 legality | **2 PASS / 9 FAIL** (11 new) |
| Combined legality (24 decks) | **11 PASS / 13 FAIL** |

---

## J. Final Deduplicated Benchmark List (24 decks)

Named by confirmed colour combination, with numbered suffixes for shared identities across the pool:

1. **Red-Yellow** — deck_01 (orig)
2. **Green-Red** — deck_02 (orig) · deck_14 (new)
3. **Blue-Green** — deck_03 (orig)
4. **Blue-Red** — deck_04 (orig)
5. **Blue-Yellow** — deck_05 (orig)
6. **Yellow** — deck_06 (orig) · deck_17 (new)
7. **Green-Yellow** — deck_07 (orig) · deck_23 (new)
8. **Blue** — deck_08 (orig)
9. **Green-Red-Yellow** — deck_09 (orig)
10. **Green** — deck_10 (orig) · deck_22 (new)
11. **Blue-Green-Red** — deck_11 (orig)
12. **Blue-Green-Yellow** — deck_12 (orig)
13. **Blue-Red-Yellow** — deck_13 (orig)
14. **Blue-Green-1** — deck_15 (new)
15. **Red** — deck_16 (new)
16. **Blue-Yellow-1** — deck_18 (new)
17. **Blue-Green-2** — deck_19 (new)
18. **Blue-Red-1** — deck_20 (new)
19. **Blue-Red-2** — deck_21 (new)
20. **Blue-Yellow-2** — deck_24 (new)

> Note on naming: the two colour-combination groups that recur (e.g. two Green-Red, two Yellow, two
> Green-Yellow, two Green) are tracked as separate deck entries by their canonical `deck_NN` identity; the
> numbered `-1`/`-2` suffixes disambiguate same-named new-deck files. The list above is the **24-deck** pool.

---

## Deliverables (this phase)

| File | Contents |
|------|----------|
| `benchmark_decks/_submissions_62.py` | verbatim record of subs 14–24 (names/counts preserved) |
| `benchmark_decks/audit_decks_62.py` | Phase 6.2 pipeline (`_resolved_key()` name resolution + gate) |
| `benchmark_decks/audit_report_62.json` | per-deck audit (11), colours + genuinely-new |
| `benchmark_decks/legality_gate_62.json` | authoritative gate output — 11 entries, 2 PASS / 9 FAIL |
| `benchmark_decks/manifest_62_combined.json` | combined-pool manifest (`expanded_unique_decks = 24`) |
| `benchmark_decks/deck_14_*.json` … `deck_24_*.json` | 11 new deck JSONs (verbatim) |
| `PHASE6_2_BENCHMARK_EXPANSION.md` | this report |

**Status: COMPLETE (read-only). STOPPED — awaiting approval before any Phase 6 evaluation.**

> **Addendum (13 Dec 2026):** Phase 6.2.5 (competitive deck audit of the full
> 24-deck pool) is now **COMPLETE** — user sign-off received. See
> `PHASE6_COMPETITIVE_REPORT.md` (Status Addendum) and
> `phase6_2_5_final_verification/` for the 13-file deliverable set and
> SHA-256 manifest. No evaluation run has been started.
