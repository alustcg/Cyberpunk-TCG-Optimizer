# Phase 6.1 — Benchmark Deck Validation Report

**Date:** 2026-12-13
**Phase:** 6.1 (import, deduplicate, validate — no evaluation)
**Status:** **READ-ONLY validation complete. STOPPED here per user instruction — no evaluation, no games, no champion-vs-benchmark matches.**

---

## A. Executive Summary

- **14 decklists** were supplied by the user as "current meta" Cyberpunk TCG decks.
- **13 unique decks** were written after deduplication (submissions 08 and 14 are the same deck).
- **Card database:** 150 cards, 26 legends (verified from `data/`).
- **Legality gate:** **9 of 13 decks pass** (`deck_01`, `deck_02`, `deck_04`, `deck_06`, `deck_07`, `deck_09`, `deck_10`, `deck_11`, `deck_13`). **4 of 13 fail**, due to unresolved card names and/or RAM limit violations.
- **Unresolved card names (2 distinct):**
  - `Jackie Welles - Pour One Out For Me` (DB has: `Jackie Welles - Pour One Out`) — affects `deck_03`, `deck_05`
  - `Delamain: Rideshare AI` (DB has: `Delamain - Rideshare AI`) — affects `deck_08`
- **RAM limit failures (3 decks):** `deck_03` (4 Blue RAM violations), `deck_05` (2 Blue RAM violations), `deck_12` (1 Green RAM violation)
- **Colour identity (from resolved legend colours):** diverse coverage — Red/Yellow, Green/Red, Blue/Green, Blue/Red, Blue/Yellow, Yellow, Green/Yellow, Blue, Green/Red/Yellow, Green, Blue/Green/Red, Blue/Green/Yellow, Blue/Red/Yellow
- **Duplicate pair:** submissions 08 and 14 are the identical deck (`deck_08_Blue.json`).
- **Sideboards:** none provided by the user; recorded as `not provided` (empty in JSON). This is legal — the engine supports empty sideboards.
- **Phase 5 champion unchanged:** 43-card main (3 legends + 40) + 7-card sideboard.
- **BO3 engine readiness:** the existing engine fully supports BO3 with sideboarding. **No code changes required.**
- **STOPPED here.** No simulations, matches, or evaluations were performed.

---

## B. Deck Inventory

| # | Submission #s | Deck file | Colours | Legends | Main | Side | Legal? |
|---|---|---|---|---|---|---|---|
| 1 | 1 | `deck_01_Red-Yellow.json` | Red, Yellow | Dum Dum, River Ward, Royce | 40 | 0 | PASS |
| 2 | 2 | `deck_02_Green-Red.json` | Green, Red | Saburo Arasaka, Yorinobu Arasaka, Goro Takemura | 40 | 0 | PASS |
| 3 | 3 | `deck_03_Blue-Green.json` | Blue, Green | Alt Cunningham, Hanako Arasaka, Jackie Welles* | 40 | 0 | **FAIL** (UNKNOWN_CARD, RAM_LIMIT ×4) |
| 4 | 4 | `deck_04_Blue-Red.json` | Blue, Red | Alt Cunningham, Judy Álvarez, V | 40 | 0 | PASS |
| 5 | 5 | `deck_05_Blue-Yellow.json` | Blue, Yellow | Jackie Welles*, Viktor Vektor, V | 40 | 0 | **FAIL** (UNKNOWN_CARD, RAM_LIMIT ×2) |
| 6 | 6 | `deck_06_Yellow.json` | Yellow | Muamar Reyes, River Ward, Rogue Amendiares | 40 | 0 | PASS |
| 7 | 7 | `deck_07_Green-Yellow.json` | Green, Yellow | Dum Dum, Panam Palmer, River Ward | 40 | 0 | PASS |
| 8 | 8, 14 | `deck_08_Blue.json` | Blue | Evelyn Parker, Judy Álvarez, V | 40 | 0 | **FAIL** (UNKNOWN_CARD: Delamain) |
| 9 | 9 | `deck_09_Green-Red-Yellow.json` | Green, Red, Yellow | Panam Palmer, River Ward, Adam Smasher | 40 | 0 | PASS |
| 10 | 10 | `deck_10_Green.json` | Green | Goro Takemura, Hanako Arasaka, Padre | 40 | 0 | PASS |
| 11 | 11 | `deck_11_Blue-Green-Red.json` | Blue, Green, Red | Dexter DeShawn, Padre, Wakako Okada | 40 | 0 | PASS |
| 12 | 12 | `deck_12_Blue-Green-Yellow.json` | Blue, Green, Yellow | Evelyn Parker, Goro Takemura, Muamar Reyes | 40 | 0 | **FAIL** (RAM_LIMIT: Zetatech Berserk needs 4 Green, legends provide 2) |
| 13 | 13 | `deck_13_Blue-Red-Yellow.json` | Blue, Red, Yellow | Dexter DeShawn, Muamar Reyes, Wakako Okada | 40 | 0 | PASS |

\* `Jackie Welles - Pour One Out For Me` is not in the card database (DB: `Jackie Welles - Pour One Out`). Colours listed are from resolved legends only.

All 13 decks have exactly 40 non-legend main cards. All sideboards are empty (not provided by the user).

---

## C. Colour Coverage

Colours are determined from the **resolved** legend cards in the card database:

| Colour | Decks containing it | Count |
|---|---|---|
| Red | 01, 02, 04, 09, 11, 13 | 6 |
| Green | 02, 03, 07, 09, 10, 11, 12 | 7 |
| Yellow | 01, 05, 06, 07, 09, 12, 13 | 7 |
| Blue | 03, 04, 05, 08, 11, 12, 13 | 7 |

### Colour identity distribution

| Identity | Decks |
|---|---|
| Red/Yellow | 01 |
| Green/Red | 02 |
| Blue/Green | 03 |
| Blue/Red | 04 |
| Blue/Yellow | 05 |
| Yellow | 06 |
| Green/Yellow | 07 |
| Blue | 08 |
| Green/Red/Yellow | 09 |
| Green | 10 |
| Blue/Green/Red | 11 |
| Blue/Green/Yellow | 12 |
| Blue/Red/Yellow | 13 |

---

## D. Strategic Themes

| Deck | Legends | Likely theme |
|---|---|---|
| 01 Red/Yellow | Dum Dum (gun), River Ward (detective), Royce (edge) | Aggressive gun + tech tempo |
| 02 Green/Red | Saburo (patriarch), Yorinobu (destruction), Goro (hands) | Arasaka family corporate aggression |
| 03 Blue/Green | Alt (architect), Hanako (emperor), Jackie* (netrunner) | Netrunner / tech control |
| 04 Blue/Red | Alt (architect), Judy (detective), V (runner) | Tech + street synergy |
| 05 Blue/Yellow | Jackie* (netrunner), Viktor (fixer), V (runner) | Netrunner / fixer tempo |
| 06 Yellow | Muamar (corpo), River Ward (detective), Rogue (tech) | Pure tech / corporate |
| 07 Green/Yellow | Dum Dum (gun), Panam (street), River Ward (detective) | Street / gun aggression |
| 08 Blue | Evelyn (tech), Judy (detective), V (runner) | Blue tech / netrunner |
| 09 Green/Red/Yellow | Panam (street), River Ward (detective), Smasher (edge) | Tricolour all-rounder |
| 10 Green | Goro (hands), Hanako (emperor), Padre (netrunner) | Green corporate + netrunner |
| 11 Blue/Green/Red | Dexter (street), Padre (netrunner), Wakako (edge) | Tricolour street + tech |
| 12 Blue/Green/Yellow | Evelyn (tech), Goro (hands), Muamar (corpo) | Corpo / tech control |
| 13 Blue/Red/Yellow | Dexter (street), Muamar (corpo), Wakako (edge) | Tricolour street + corpo synergy |

---

## E. Per-Deck Legality (from `legality_gate_61.json`)

### PASS (9 decks)

| Deck | Legends | Notes |
|---|---|---|
| **01 Red/Yellow** | Dum Dum, River Ward, Royce | All 3 legends resolve cleanly. 40 main, 0 side. |
| **02 Green/Red** | Saburo Arasaka, Yorinobu Arasaka, Goro Takemura | All 3 legends resolve cleanly. 40 main, 0 side. |
| **04 Blue/Red** | Alt Cunningham, Judy Álvarez, V | All 3 legends resolve cleanly. 40 main, 0 side. |
| **06 Yellow** | Muamar Reyes, River Ward, Rogue Amendiares | All 3 legends resolve cleanly. 40 main, 0 side. |
| **07 Green/Yellow** | Dum Dum, Panam Palmer, River Ward | All 3 legends resolve cleanly. 40 main, 0 side. |
| **09 Green/Red/Yellow** | Panam Palmer, River Ward, Adam Smasher | All 3 legends resolve cleanly. 40 main, 0 side. |
| **10 Green** | Goro Takemura, Hanako Arasaka, Padre | All 3 legends resolve cleanly. 40 main, 0 side. |
| **11 Blue/Green/Red** | Dexter DeShawn, Padre, Wakako Okada | All 3 legends resolve cleanly. 40 main, 0 side. |
| **13 Blue/Red/Yellow** | Dexter DeShawn, Muamar Reyes, Wakako Okada | All 3 legends resolve cleanly. 40 main, 0 side. |

### FAIL (4 decks)

#### deck_03_Blue-Green.json
- **Legends:** Alt Cunningham, Hanako Arasaka, `Jackie Welles - Pour One Out For Me` *(unresolved)*
- **Issues (5):**
  1. `UNKNOWN_CARD: 'Jackie Welles - Pour One Out For Me' is not in the card database`
  2. `RAM_LIMIT: Maman Brigitte - Spirit of Death needs 4 Blue RAM; Legends provide 2`
  3. `RAM_LIMIT: MT0D12 Flathead needs 3 Blue RAM; Legends provide 2`
  4. `RAM_LIMIT: Pyramid Song needs 3 Blue RAM; Legends provide 2`
  5. `RAM_LIMIT: Les Élémens needs 4 Blue RAM; Legends provide 2`
- **Analysis:** The legend name is a near-miss of `Jackie Welles - Pour One Out` (DB). Because the name doesn't resolve, the validator cannot determine its colour. The 4 RAM_LIMIT violations are all Blue — cards in the deck require more Blue RAM than the resolved legends (Alt Cunningham + Hanako) can provide. If the Jackie Welles legend were resolved, it might add Blue RAM, potentially resolving some or all of these.

#### deck_05_Blue-Yellow.json
- **Legends:** `Jackie Welles - Pour One Out For Me` *(unresolved)*, Viktor Vektor, V
- **Issues (3):**
  1. `UNKNOWN_CARD: 'Jackie Welles - Pour One Out For Me' is not in the card database`
  2. `RAM_LIMIT: Evelyn Parker - Scheming Siren needs 3 Blue RAM; Legends provide 2`
  3. `RAM_LIMIT: MT0D12 Flathead needs 3 Blue RAM; Legends provide 2`
- **Analysis:** Same unresolved legend as deck_03. The 2 RAM_LIMIT violations are Blue — cards require more Blue RAM than the resolved legends (Viktor + V) can provide.

#### deck_08_Blue.json
- **Legends:** Evelyn Parker, Judy Álvarez, V
- **Issues (1):**
  1. `UNKNOWN_CARD: 'Delamain: Rideshare AI' is not in the card database`
- **Analysis:** The card name uses a colon separator (`Delamain:`) but the DB uses a dash (`Delamain - Rideshare AI`). This is a formatting mismatch, not a genuinely invented card. The deck is otherwise a pure Blue identity (Evelyn, Judy, V are all Blue legends).

#### deck_12_Blue-Green-Yellow.json
- **Legends:** Evelyn Parker, Goro Takemura, Muamar Reyes
- **Issues (1):**
  1. `RAM_LIMIT: Zetatech Berserk needs 4 Green RAM; Legends provide 2`
- **Analysis:** The card `Zetatech Berserk` (a non-legend) requires 4 Green RAM. The legends Evelyn (Blue), Goro (Green), and Muamar (Yellow) provide only 2 Green. This is a genuine legality issue — the deck as constructed cannot provide the Green RAM required by a non-legend card.

---

## F. Duplicate Handling

- **Submissions 08 and 14** are the identical deck (card-for-card match, verified by SHA-256 in `audit_report.json`).
- Recorded once in the pool as `deck_08_Blue.json`.
- The manifest records both submission numbers: `"8": "deck_08_Blue.json"` and `"14": "deck_08_Blue.json"`.
- `_submissions.py` links them: submission 14 has `duplicate_of_submission: 8`.

---

## G. Unresolved Issues

### G1. Unresolved card names (2)

| Name in deck | DB equivalent | Affected decks | Type |
|---|---|---|---|
| `Jackie Welles - Pour One Out For Me` | `Jackie Welles - Pour One Out` | 03, 05 | Near-miss name (extra " For Me") |
| `Delamain: Rideshare AI` | `Delamain - Rideshare AI` | 08 | Separator mismatch (colon vs dash) |

Both are **formatting/naming mismatches**, not genuinely invented cards. However, per the read-only constraint, **no substitutions were made** — the decks were validated exactly as supplied.

### G2. RAM limit failures (3 decks, 7 total violations)

| Deck | Card | Required | Provided | Cause |
|---|---|---|---|---|
| 03 | Maman Brigitte - Spirit of Death | 4 Blue | 2 Blue | Blue RAM insufficient |
| 03 | MT0D12 Flathead | 3 Blue | 2 Blue | Blue RAM insufficient |
| 03 | Pyramid Song | 3 Blue | 2 Blue | Blue RAM insufficient |
| 03 | Les Élémens | 4 Blue | 2 Blue | Blue RAM insufficient |
| 05 | Evelyn Parker - Scheming Siren | 3 Blue | 2 Blue | Blue RAM insufficient |
| 05 | MT0D12 Flathead | 3 Blue | 2 Blue | Blue RAM insufficient |
| 12 | Zetatech Berserk | 4 Green | 2 Green | Green RAM insufficient |

These are **genuine legality issues** in the supplied decks. The decks as constructed cannot satisfy their own RAM requirements. No corrections were made per the read-only constraint.

### G3. No sideboards

All 13 decks have empty sideboards. This was explicitly "not provided" by the user (not an empty competitive sideboard). The engine supports this — `TableSideboard.plan()` returns the deck unchanged when `deck.sideboard` is empty, and `sideboarding_problems()` passes for empty sideboards.

---

## H. Phase 6 Readiness

### H1. BO3 engine support (confirmed — no code changes needed)

Verified in `src/ctcg/sim/match.py`:
- `best_of_n` parameter (default 1, can be 3)
- `TableSideboard.plan()` handles empty sideboards (returns deck unchanged)
- Sideboarding is applied after game 1, before game 2
- Starter policy (`starter_policy` parameter, default `"random"`)
- `MatchResult` tracks per-game winners, scores, and sideboard state

### H2. Champion deck (unchanged)

- File: `results/phase5_baseline/champion_deck.json`
- Main: 40 non-legend cards + 3 legends = 43 total
- Sideboard: 7 cards
- Legends: Kerry Eurodyne (Yellow), Dexter DeShawn (Red), Royce (Red)

### H3. Legal benchmark decks available for evaluation

Of the 13 unique decks, **9 pass the legality gate** and could serve as valid Phase 6 benchmarks:

| Deck | Identity | Legends |
|---|---|---|
| 01 | Red/Yellow | Dum Dum, River Ward, Royce |
| 02 | Green/Red | Saburo, Yorinobu, Goro |
| 04 | Blue/Red | Alt, Judy, V |
| 06 | Yellow | Muamar, River Ward, Rogue |
| 07 | Green/Yellow | Dum Dum, Panam, River Ward |
| 09 | Green/Red/Yellow | Panam, River Ward, Smasher |
| 10 | Green | Goro, Hanako, Padre |
| 11 | Blue/Green/Red | Dexter, Padre, Wakako |
| 13 | Blue/Red/Yellow | Dexter, Muamar, Wakako |

The 4 failing decks could potentially be made legal by correcting the unresolved card names and/or adjusting legends to satisfy RAM requirements, but **no changes were made** per the read-only constraint.

### H4. Evaluation protocol (planned, not executed)

- **Format:** BO3 (best of 3 games)
- **Matches per pair:** 10
- **Starter policy:** same as Phase 5 (random)
- **Sideboard tracking:** engine tracks sideboard state per match
- **Champion:** Phase 5 champion (43-card main + 7 sideboard)
- **Benchmarks:** 9 legal decks (01, 02, 04, 06, 07, 09, 10, 11, 13)

---

## I. What Was NOT Done

Per the user's explicit STOP instruction:
- **No simulations or matches were run.**
- **No champion-vs-benchmark evaluations were performed.**
- **No deck corrections or auto-repairs were made.**
- **No code changes were made to the engine, rules, card DB, optimizer, or agent.**

---

## J. Final Recommendation

1. **The 9 legal decks** (01, 02, 04, 06, 07, 09, 10, 11, 13) are ready to serve as Phase 6 benchmarks.
2. **The 4 failing decks** have clear, specific issues:
   - Decks 03, 05: unresolved legend name (fix: use `Jackie Welles - Pour One Out`) + Blue RAM limit violations
   - Deck 08: unresolved card name (fix: use `Delamain - Rideshare AI`)
   - Deck 12: RAM limit failure (non-legend card requires 4 Green RAM, deck has only 2)
3. **If the user wants all 13 decks in the benchmark pool**, the unresolved names can be corrected and the RAM issues can be addressed. Otherwise, the 9 legal decks form a valid benchmark set.
4. **When ready to proceed to Phase 6 evaluation**, the engine is fully prepared — no code changes needed. The evaluation will be:
   - 10 BO3 matches per champion-vs-benchmark pair
   - Same starter policy as Phase 5
   - Sideboard tracking enabled
   - 9 pairs × 10 matches = 90 matches total
5. **Await user decision** on: (a) whether to correct the 4 failing decks, (b) when to begin Phase 6 evaluation.

---

*Report generated: 2026-12-13. Phase 6.1 validation complete. No evaluation performed.*
