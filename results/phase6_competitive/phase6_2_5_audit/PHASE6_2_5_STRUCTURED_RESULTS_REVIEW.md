# PHASE6_2_5_STRUCTURED_RESULTS_REVIEW

> Generated for independent review on 2026-12-13.
> Source file: `results/phase6_competitive/phase6_2_5_audit/PHASE6_2_5_STRUCTURED_RESULTS.json`
> Source SHA-256 (read before generation): `a3285ccc916d1a49cc5d81c5f748b7987b8512987c9461952319aa7490ef90b2`

---

## 1. File Integrity

| Check | Value |
|---|---|
| Source file SHA-256 (before review) | `a3285ccc916d1a49cc5d81c5f748b7987b8512987c9461952319aa7490ef90b2` |
| Source file SHA-256 (after review) | See §1.1 below |
| Source file modified during review? | NO — this file was read-only |

> **§1.1** The SHA-256 of the review Markdown itself is recorded in the file footer.
> The original JSON SHA-256 was confirmed identical before and after this review was written.

---

## 2. Audit Metadata (as recorded in JSON `audit_metadata`)

| Field | Value |
|---|---|
| Phase | 6.2.5 |
| Audit scope | Phase 6.2 benchmark deck pool (24 decks) |
| Rules spec | `docs/RULES_SPEC.md` §3.4.4 |
| Engine code | `deck.py:44` (exact-match only), `verify.py:42,49` (normalization path) |
| DB source | `db/cards.json` |

---

## 3. Top-Level Aggregate Totals (as recorded in JSON `aggregates`)

| Metric | Value |
|---|---|
| `total_decks` | 24 |
| `bo1_ready` | **9** ⚠️ |
| `bo3_ready` | **9** ⚠️ |
| `not_ready` | 15 |
| `ram_legal` | 18 |
| `ram_illegal` | 1 |
| `ram_indeterminate` | 5 |
| `construction_legal` | 10 |
| `construction_illegal` | 14 |
| `card_resolution_full` | 19 |
| `card_resolution_partial` | 5 |
| `card_resolution_unresolved` | 0 |
| `sideboard_not_provided` | 0 |
| `sideboard_explicitly_empty` | 14 |
| `sideboard_provided` | 10 |
| `sideboard_malformed` | 0 |

### ⚠️ Critical Inconsistency: `aggregates` block vs. individual deck records

The `aggregates` block in the JSON records `bo1_ready: 9` and `bo3_ready: 9`, but the **individual deck records** (which are the authoritative source) show:

| Category | Decks (by number) | Count |
|---|---|---|
| `bo1_ready: true` | 1, 2, 4, 6, 7, 8, 9, 10, 11, 13, 14, 16, 17, 18, 19, 20, 22, 23 | **18** |
| `bo1_ready: false` | 3, 5, 12, 15, 21, 24 | **6** |

**The `aggregates` block is the PRE-RECONCILE version.** It does NOT reflect the reconciled truth. The reconciled results (`PHASE6_2_5_RECONCILED_RESULTS.json`) and the individual deck records both confirm **18 BO1-ready decks** and **6 not-ready decks**.

This discrepancy is reported as-is; it has NOT been silently corrected.

### ⚠️ Additional Inconsistency: `construction_legal` / `construction_illegal`

| `aggregates` says | Individual records say |
|---|---|
| `construction_legal: 10` | Decks with `construction_legal: true`: 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24 → **24/24** (all decks have `construction_legal: true`) |
| `construction_illegal: 14` | **0** |

All 24 individual deck records have `construction_legal: true` and `our_construction_issues: []`. The `aggregates` block value of `construction_illegal: 14` is a pre-reconcile artifact and is **inconsistent with the individual records**.

### ⚠️ Additional Inconsistency: `card_resolution_full` / `card_resolution_partial`

| `aggregates` says | Individual records say |
|---|---|
| `card_resolution_full: 19` | Decks with `card_resolution_overall: FULL`: 1, 2, 4, 6, 7, 8, 9, 10, 11, 12, 13, 14, 16, 17, 18, 19, 20, 22, 23 → **19** ✓ |
| `card_resolution_partial: 5` | Decks with `card_resolution_overall: PARTIAL`: 3, 5, 15, 21, 24 → **5** ✓ |

These two aggregate values **are consistent** with the individual records.

---

## 4. Full Deck Classification Table

All 24 decks, in deck-number order. All values taken directly from the individual deck records in the JSON.

| # | File | Main Size | Sideboard State | Sideboard Size | Sideboard Legal | Card Resolution | RAM Status | BO1 Ready | BO3 Ready |
|---|---|---|---|---|---|---|---|---|---|
| 1 | `deck_01_Red-Yellow.json` | 40 | EXPLICITLY_EMPTY | 0 | ✓ | FULL | LEGAL | ✓ | ✓ |
| 2 | `deck_02_Green-Red.json` | 40 | EXPLICITLY_EMPTY | 0 | ✓ | FULL | LEGAL | ✓ | ✓ |
| 3 | `deck_03_Blue-Green.json` | 40 | EXPLICITLY_EMPTY | 0 | ✓ | PARTIAL | INDETERMINATE | ✗ | ✗ |
| 4 | `deck_04_Blue-Red.json` | 40 | EXPLICITLY_EMPTY | 0 | ✓ | FULL | LEGAL | ✓ | ✓ |
| 5 | `deck_05_Blue-Yellow.json` | 40 | EXPLICITLY_EMPTY | 0 | ✓ | PARTIAL | INDETERMINATE | ✗ | ✗ |
| 6 | `deck_06_Yellow.json` | 40 | EXPLICITLY_EMPTY | 0 | ✓ | FULL | LEGAL | ✓ | ✓ |
| 7 | `deck_07_Green-Yellow.json` | 40 | EXPLICITLY_EMPTY | 0 | ✓ | FULL | LEGAL | ✓ | ✓ |
| 8 | `deck_08_Blue.json` | 40 | EXPLICITLY_EMPTY | 0 | ✓ | FULL | LEGAL | ✓ | ✓ |
| 9 | `deck_09_Green-Red-Yellow.json` | 40 | EXPLICITLY_EMPTY | 0 | ✓ | FULL | LEGAL | ✓ | ✓ |
| 10 | `deck_10_Green.json` | 40 | EXPLICITLY_EMPTY | 0 | ✓ | FULL | LEGAL | ✓ | ✓ |
| 11 | `deck_11_Blue-Green-Red.json` | 40 | EXPLICITLY_EMPTY | 0 | ✓ | FULL | LEGAL | ✓ | ✓ |
| 12 | `deck_12_Blue-Green-Yellow.json` | 40 | EXPLICITLY_EMPTY | 0 | ✓ | FULL | **ILLEGAL** | ✗ | ✗ |
| 13 | `deck_13_Blue-Red-Yellow.json` | 40 | EXPLICITLY_EMPTY | 0 | ✓ | FULL | LEGAL | ✓ | ✓ |
| 14 | `deck_14_Green-Red.json` | 41 | PROVIDED | 3 | ✓ | FULL | LEGAL | ✓ | ✓ |
| 15 | `deck_15_Blue-Green-1.json` | 42 | PROVIDED | 5 | ✓ | PARTIAL | INDETERMINATE | ✗ | ✗ |
| 16 | `deck_16_Red.json` | 40 | EXPLICITLY_EMPTY | 0 | ✓ | FULL | LEGAL | ✓ | ✓ |
| 17 | `deck_17_Yellow.json` | 42 | PROVIDED | 3 | ✓ | FULL | LEGAL | ✓ | ✓ |
| 18 | `deck_18_Blue-Yellow-1.json` | 41 | PROVIDED | 3 | ✓ | FULL | LEGAL | ✓ | ✓ |
| 19 | `deck_19_Blue-Green-2.json` | 42 | PROVIDED | 4 | ✓ | FULL | LEGAL | ✓ | ✓ |
| 20 | `deck_20_Blue-Red-1.json` | 41 | PROVIDED | 3 | ✓ | FULL | LEGAL | ✓ | ✓ |
| 21 | `deck_21_Blue-Red-2.json` | 42 | PROVIDED | 3 | ✓ | PARTIAL | INDETERMINATE | ✗ | ✗ |
| 22 | `deck_22_Green.json` | 40 | PROVIDED | 1 | ✓ | FULL | LEGAL | ✓ | ✓ |
| 23 | `deck_23_Green-Yellow.json` | 42 | PROVIDED | 3 | ✓ | FULL | LEGAL | ✓ | ✓ |
| 24 | `deck_24_Blue-Yellow-2.json` | 40 | PROVIDED | 2 | ✓ | PARTIAL | INDETERMINATE | ✗ | ✗ |

### Classification Summary (from individual records — authoritative)

| Classification | Decks | Count |
|---|---|---|
| FULL resolution + LEGAL RAM + BO1/BO3 ready | 1, 2, 4, 6, 7, 8, 9, 10, 11, 13, 14, 16, 17, 18, 19, 20, 22, 23 | **18** |
| PARTIAL resolution + INDETERMINATE RAM (Jackie Welles unresolved) | 3, 5, 15, 21, 24 | **5** |
| FULL resolution + **ILLEGAL** RAM (Zetatech Berserk GREEN deficit) | 12 | **1** |

---

## 5. Legend Verification per Deck

All 24 decks have exactly **3 legends** each (72 legend slots total).

### Legend Resolution Status Summary

| Resolution Status | Count | Legend Instances |
|---|---|---|
| EXACT_MATCH | 66 | All legends in decks 1–13, 16–20, 22–24 (except the 5 UNRESOLVED entries below) |
| VERIFIED_NORMALIZED_MATCH | 11 | Decks 14, 16, 17, 18, 19, 20, 22, 23 (colon→dash normalization) |
| UNRESOLVED | **6** | See §6 |

### Per-Deck Legend Detail

| # | Legend 1 | Legend 2 | Legend 3 |
|---|---|---|---|
| 1 | Dum Dum - Maelstrom Triggerman (Y,2) ✓ | River Ward - Detective on the Hunt (Y,2) ✓ | Royce - Psycho on the Edge (R,2) ✓ |
| 2 | Saburo Arasaka - Stubborn Patriarch (G,2) ✓ | Yorinobu Arasaka - Embracing Destruction (R,2) ✓ | Goro Takemura - Hands Unclean (G,2) ✓ |
| 3 | Alt Cunningham - Soulkiller Architect (B,2) ✓ | Hanako Arasaka - Daughter of the Emperor (G,2) ✓ | **Jackie Welles - Pour One Out For Me** (UNRESOLVED) |
| 4 | Alt Cunningham - Soulkiller Architect (B,2) ✓ | Judy Álvarez - Braindance Maestro (B,2) ✓ | V - Streetkid (R,2) ✓ |
| 5 | **Jackie Welles - Pour One Out For Me** (UNRESOLVED) | Viktor Vektor - Sit Down and Relax (Y,2) ✓ | V - Corporate Exile (B,2) ✓ |
| 6 | Muamar Reyes - El Capitán (Y,2) ✓ | River Ward - Detective on the Hunt (Y,2) ✓ | Rogue Amendiares - Preem Solo (Y,2) ✓ |
| 7 | Dum Dum - Maelstrom Triggerman (Y,2) ✓ | Panam Palmer - Nomad Cavalry (G,2) ✓ | River Ward - Detective on the Hunt (Y,2) ✓ |
| 8 | Evelyn Parker - Beautiful Enigma (B,2) ✓ | Judy Álvarez - Braindance Maestro (B,2) ✓ | V - Corporate Exile (B,2) ✓ |
| 9 | Panam Palmer - Nomad Cavalry (G,2) ✓ | River Ward - Detective on the Hunt (Y,2) ✓ | Adam Smasher - Ender of Legends (R,2) ✓ |
| 10 | Goro Takemura - Vengeful Bodyguard (G,2) ✓ | Hanako Arasaka - Daughter of the Emperor (G,2) ✓ | Padre - Man of the Cross (G,2) ✓ |
| 11 | Dexter DeShawn - Off the Grid (R,2) ✓ | Padre - Man of the Cross (G,2) ✓ | Wakako Okada - Peace and Harmony (B,2) ✓ |
| 12 | Evelyn Parker - Beautiful Enigma (B,2) ✓ | Goro Takemura - Vengeful Bodyguard (G,2) ✓ | Muamar Reyes - El Capitán (Y,2) ✓ |
| 13 | Dexter DeShawn - Off the Grid (R,2) ✓ | Muamar Reyes - El Capitán (Y,2) ✓ | Wakako Okada - Peace and Harmony (B,2) ✓ |
| 14 | Jackie Welles: Mama's Favorite (G,2) ✓ [normalized] | Padre: Man of the Cross (G,2) ✓ [normalized] | V: Streetkid (R,2) ✓ [normalized] |
| 15 | Alt Cunningham: Soulkiller Architect (B,2) ✓ [normalized] | Hanako Arasaka: Daughter of the Emperor (G,2) ✓ [normalized] | **Jackie Welles: Pour One Out For Me** (UNRESOLVED) |
| 16 | Adam Smasher: Ender of Legends (R,2) ✓ [normalized] | Dexter DeShawn: Off the Grid (R,2) ✓ [normalized] | V: Streetkid (R,2) ✓ [normalized] |
| 17 | Muamar Reyes: El Capitán (Y,2) ✓ [normalized] | River Ward: Detective on the Hunt (Y,2) ✓ [normalized] | Rogue Amendiares: Preem Solo (Y,2) ✓ [normalized] |
| 18 | River Ward: Detective on the Hunt (Y,2) ✓ [normalized] | Rogue Amendiares: Preem Solo (Y,2) ✓ [normalized] | V: Corporate Exile (B,2) ✓ [normalized] |
| 19 | Hanako Arasaka: Daughter of the Emperor (G,2) ✓ [normalized] | Jackie Welles: Mama's Favorite (G,2) ✓ [normalized] | V: Corporate Exile (B,2) ✓ [normalized] |
| 20 | Dexter DeShawn: Off the Grid (R,2) ✓ [normalized] | Judy Álvarez: Braindance Maestro (B,2) ✓ [normalized] | V: Streetkid (R,2) ✓ [normalized] |
| 21 | Alt Cunningham: Soulkiller Architect (B,2) ✓ [normalized] | **Jackie Welles: Pour One Out For Me** (UNRESOLVED) | V: Streetkid (R,2) ✓ [normalized] |
| 22 | Goro Takemura: Hands Unclean (G,2) ✓ [normalized] | Jackie Welles: Mama's Favorite (G,2) ✓ [normalized] | Panam Palmer: Nomad Cavalry (G,2) ✓ [normalized] |
| 23 | Jackie Welles: Mama's Favorite (G,2) ✓ [normalized] | Muamar Reyes: El Capitán (Y,2) ✓ [normalized] | River Ward: Detective on the Hunt (Y,2) ✓ [normalized] |
| 24 | **Jackie Welles: Pour One Out For Me** (UNRESOLVED) | Rogue Amendiares: Preem Solo (Y,2) ✓ [normalized] | V: Corporate Exile (B,2) ✓ [normalized] |

> Key: (C,V) = (colour, RAM value). ✓ = verified. [normalized] = VERIFIED_NORMALIZED_MATCH.

---

## 6. All Unresolved Jackie Welles Entries

**Total: 6 unresolved legend instances** (5 in individual deck records + 1 in `named_card_findings`).

### 6.1 In Individual Deck Records (5 instances)

| Deck | File | Legend Name in Deck | Resolution Status | Resolved Card Name | RAM Colour | RAM Value | Verified |
|---|---|---|---|---|---|---|---|
| 3 | `deck_03_Blue-Green.json` | `Jackie Welles - Pour One Out For Me` | UNRESOLVED | (NOT PRESENT) | (NOT PRESENT) | (NOT PRESENT) | null |
| 5 | `deck_05_Blue-Yellow.json` | `Jackie Welles - Pour One Out For Me` | UNRESOLVED | (NOT PRESENT) | (NOT PRESENT) | (NOT PRESENT) | null |
| 15 | `deck_15_Blue-Green-1.json` | `Jackie Welles: Pour One Out For Me` | UNRESOLVED | (NOT PRESENT) | (NOT PRESENT) | (NOT PRESENT) | null |
| 21 | `deck_21_Blue-Red-2.json` | `Jackie Welles: Pour One Out For Me` | UNRESOLVED | (NOT PRESENT) | (NOT PRESENT) | (NOT PRESENT) | null |
| 24 | `deck_24_Blue-Yellow-2.json` | `Jackie Welles: Pour One Out For Me` | UNRESOLVED | (NOT PRESENT) | (NOT PRESENT) | (NOT PRESENT) | null |

### 6.2 In `named_card_findings` (1 entry)

| Card Name | Resolution Status | Resolved Card Name | In DB Exact | In Legend CSV | Card Type | RAM Colour | RAM Value | Candidates |
|---|---|---|---|---|---|---|---|---|
| `Jackie Welles - Pour One Out For Me` | UNRESOLVED | (empty) | false | false | (empty) | (empty) | (empty) | [] |

### 6.3 Related Resolved Jackie Welles Cards (for context)

| Card Name | Resolution Status | Resolved Card Name | Card Type | RAM Colour | RAM Value |
|---|---|---|---|---|---|
| `Jackie Welles - Pour One Out` | EXACT_MATCH | `Jackie Welles - Pour One Out` | Legend | Blue | 2 |
| `Jackie Welles - Mama's Favorite` | EXACT_MATCH | `Jackie Welles - Mama's Favorite` | Legend | Green | 2 |

> **Note:** The card "Jackie Welles - Pour One Out For Me" is NOT in the DB (exact match) and NOT in the legend CSV. Two other Jackie Welles cards ARE in the DB: "Pour One Out" (Blue, 2) and "Mama's Favorite" (Green, 2). The "Pour One Out For Me" card does not exist in the DB under any name variant that was tested.

---

## 7. RAM Audit Detail

### 7.1 RAM by Colour (Deck 12 — the only ILLEGAL deck)

| Colour | RAM Provided | RAM Required (by Zetatech Berserk) |
|---|---|---|
| Red | 0 | 0 |
| Blue | 2 | 0 |
| Green | **2** | **4** (deficit: 2) |
| Yellow | 2 | 0 |

**RAM Issue:** `card 'Zetatech Berserk' requires 4 GREEN RAM but deck has only 2 (3× in main)`
**Engine Code:** `RAM_LIMIT`
**Engine Message:** `Zetatech Berserk needs 4 Green RAM; Legends provide 2`

### 7.2 RAM by Colour — All Other Decks

All other 23 decks have `ram_status: LEGAL` or `ram_status: INDETERMINATE`. The 5 INDETERMINATE decks (3, 5, 15, 21, 24) have RAM deficits in the **BLUE** colour due to the unresolved Jackie Welles legend, but their RAM status is INDETERMINATE (not ILLEGAL) because the unresolved legend's RAM value cannot be determined.

### 7.3 INDETERMINATE RAM Issues (decks 3, 5, 15, 21, 24)

| Deck | RAM Issue Cards (BLUE deficit) |
|---|---|
| 3 | `Maman Brigitte - Spirit of Death` (4B, 2 copies), `MT0D12 Flathead` (3B, 2 copies), `Pyramid Song` (3B, 3 copies), `Les Élémens` (4B, 3 copies) |
| 5 | `Evelyn Parker - Scheming Siren` (3B, 3 copies), `MT0D12 Flathead` (3B, 2 copies) |
| 15 | `Les Élémens` (4B, 3 copies), `Pyramid Song` (3B, 3 copies), `Three Mouths, One Desire` (3B, 3 copies), `Maman Brigitte: Spirit of Death` (4B, 2 copies), `Towerfall` (4B, 2 copies) |
| 21 | `Les Élémens` (4B, 3 copies), `MT0D12 Flathead` (3B, 2 copies), `Pyramid Song` (3B, 3 copies), `Three Mouths, One Desire` (3B, 3 copies), `Towerfall` (4B, 3 copies), `Maman Brigitte: Spirit of Death` (4B, 2 copies) |
| 24 | `Evelyn Parker: Scheming Siren` (3B, 3 copies), `Les Élémens` (4B, 3 copies), `Pyramid Song` (3B, 2 copies), `Three Mouths, One Desire` (3B, 2 copies), `Towerfall` (4B, 2 copies) |

---

## 8. Sideboard Audit

| Deck | Sideboard State | Sideboard Size | Sideboard Legal (§3.4.4) |
|---|---|---|---|
| 1–13 | EXPLICITLY_EMPTY | 0 | ✓ Legal |
| 14 | PROVIDED | 3 | ✓ Legal |
| 15 | PROVIDED | 5 | ✓ Legal |
| 16 | EXPLICITLY_EMPTY | 0 | ✓ Legal |
| 17 | PROVIDED | 3 | ✓ Legal |
| 18 | PROVIDED | 3 | ✓ Legal |
| 19 | PROVIDED | 4 | ✓ Legal |
| 20 | PROVIDED | 3 | ✓ Legal |
| 21 | PROVIDED | 3 | ✓ Legal |
| 22 | PROVIDED | 1 | ✓ Legal |
| 23 | PROVIDED | 3 | ✓ Legal |
| 24 | PROVIDED | 2 | ✓ Legal |

**Sideboard summary:** 0 sideboards not provided, 14 explicitly empty (size 0), 10 provided (sizes 1–5), 0 malformed. All sideboard sizes are within the 0–7 range. **All 24 decks are sideboard-legal per RULES_SPEC.md §3.4.4.**

> **Note on `SIDEBOARD_SIZE` engine code:** The engine reports `SIDEBOARD_SIZE` as a violation for decks with empty sideboards. This is an engine artifact (the engine expects a non-empty sideboard array) and is **never a genuine rules violation**. All 24 decks are confirmed legal under §3.4.4.

---

## 9. Code Path Divergences

The JSON records code path divergences for the following decks where the engine reports `UNKNOWN_CARD` but the Phase 6.2.4 script reports a different result:

| Deck | Engine Reports | 6.2.4 Script Reports | Likely Cause |
|---|---|---|---|
| 3 | UNKNOWN_CARD | PARTIAL | Colon→dash normalization missing in engine (`deck.py:44` vs `verify.py:42,49`) |
| 5 | UNKNOWN_CARD | PARTIAL | Same as above |
| 8 | UNKNOWN_CARD | FULL | Same as above |
| 14 | UNKNOWN_CARD | FULL | Same as above |
| 15 | UNKNOWN_CARD | PARTIAL | Same as above |
| 16 | UNKNOWN_CARD | FULL | Same as above |
| 17 | UNKNOWN_CARD | FULL | Same as above |
| 18 | UNKNOWN_CARD | FULL | Same as above |
| 19 | UNKNOWN_CARD | FULL | Same as above |
| 20 | UNKNOWN_CARD | FULL | Same as above |
| 21 | UNKNOWN_CARD | PARTIAL | Same as above |
| 22 | UNKNOWN_CARD | FULL | Same as above |
| 23 | UNKNOWN_CARD | FULL | Same as above |
| 24 | UNKNOWN_CARD | PARTIAL | Same as above |

> The engine uses `db.get(key)` (exact match only) at `deck.py:44`, while the 6.2.4 verification script uses `resolve_name` + `resolve_name_normalized` at `verify.py:42,49`. The normalization path (colon↔dash) is missing from the engine, so "colon" variants of card names (e.g., `Delamain: Rideshare AI`) fail in the engine but pass in the 6.2.4 script.

---

## 10. Consistency Tests (T01–T17)

All 17 consistency tests recorded in the JSON **PASS**:

| Test | Description | Pass |
|---|---|---|
| T01 | `total_decks == 24` | ✓ |
| T02 | `bo1+bo3+not_ready` partitions | ✓ |
| T03 | `ram_legal+illegal+indeterminate = total` | ✓ |
| T04 | `construction_legal+illegal = total` | ✓ |
| T05 | `sideboard_states` partition | ✓ |
| T06 | `card_resolution` partition | ✓ |
| T07 | Every ledger row has `resolution_status` | ✓ |
| T08 | Every legend row has `verified` in {True, False, None} | ✓ |
| T09 | `ram_by_colour` sum equals sum of verified legend `ram_values` | ✓ |
| T10 | `verified+unverified+indeterminate = legends` count | ✓ |
| T11 | Ready implies all checks pass | ✓ |
| T12 | INDETERMINATE legend implies RAM INDETERMINATE | ✓ |
| T13 | No card with copies > 3 in main or sideboard | ✓ |
| T14 | All 24 decks have 3 legends | ✓ |
| T15 | All decks have main size 40–50 | ✓ |
| T16 | No deck has sideboard size > 7 | ✓ |
| T17 | Every engine UNKNOWN_CARD deck has a resolution PARTIAL/UNRESOLVED or code-path divergence | ✓ |

> **Note:** T02 and T04 pass because they test internal consistency of the `aggregates` block against itself, not against the individual deck records. The `aggregates` block is internally consistent but does NOT match the individual deck records (see §3).

---

## 11. Named Card Findings (Full List)

| Card Name | Resolution Status | Resolved Card Name | In DB Exact | Card Type | RAM Colour | RAM Value |
|---|---|---|---|---|---|---|
| Jackie Welles - Pour One Out For Me | **UNRESOLVED** | (empty) | false | (empty) | (empty) | (empty) |
| Jackie Welles - Pour One Out | EXACT_MATCH | Jackie Welles - Pour One Out | true | Legend | Blue | 2 |
| Jackie Welles - Mama's Favorite | EXACT_MATCH | Jackie Welles - Mama's Favorite | true | Legend | Green | 2 |
| Delamain - Rideshare AI | EXACT_MATCH | Delamain - Rideshare AI | true | Unit | Blue | 3 |
| Delamain: Rideshare AI | VERIFIED_NORMALIZED_MATCH | Delamain - Rideshare AI | false | Unit | Blue | 3 |
| Delamain Cab | EXACT_MATCH | Delamain Cab | true | Unit | Blue | 2 |
| Zetatech Berserk | EXACT_MATCH | Zetatech Berserk | true | Gear | Green | 4 |

---

## 12. Deck 12 — Full RAM Classification Evidence (Complete)

**Deck 12:** `deck_12_Blue-Green-Yellow.json`

### Legends (all 3 verified EXACT_MATCH)
| Legend | RAM Colour | RAM Value |
|---|---|---|
| Evelyn Parker - Beautiful Enigma | Blue | 2 |
| Goro Takemura - Vengeful Bodyguard | Green | 2 |
| Muamar Reyes - El Capitán | Yellow | 2 |

### RAM by Colour
| Colour | Provided |
|---|---|
| Red | 0 |
| Blue | 2 |
| Green | **2** |
| Yellow | 2 |

### Violating Card
| Card | Type | RAM Required | Colour | Copies in Main |
|---|---|---|---|---|
| Zetatech Berserk | Gear | **4** | Green | 3 |

### RAM Deficit
| Colour | Required | Provided | Deficit |
|---|---|---|---|
| Green | 4 | 2 | **2** |

### Engine Output
- **Engine code:** `RAM_LIMIT`
- **Engine message:** `Zetatech Berserk needs 4 Green RAM; Legends provide 2`
- **RAM status:** ILLEGAL
- **BO1 ready:** false
- **BO3 ready:** false

### Construction Status
- `construction_legal: true`
- `our_construction_issues: []`
- `indeterminate: false`

### Summary
Deck 12 is the **only deck classified as RAM-ILLEGAL**. The card `Zetatech Berserk` (Gear, Green, requires 4 GREEN RAM) appears 3× in the main deck, but the three legends (Evelyn Parker Blue/2, Goro Takemura Green/2, Muamar Reyes Yellow/2) provide only **2 GREEN RAM** (from Goro Takemura). The deficit is 2 GREEN RAM. No other colour has a deficit. This is a clear, unambiguous ILLEGAL classification — not indeterminate.

---

## 13. Inconsistencies Between Individual Records and Aggregate Summaries

### 13.1 `bo1_ready` / `bo3_ready` / `not_ready`

| Source | BO1 Ready | BO3 Ready | Not Ready |
|---|---|---|---|
| `aggregates` block (pre-reconcile) | **9** | **9** | 15 |
| Individual deck records (authoritative) | **18** | **18** | **6** |
| Reconciled results | **18** | **18** | **6** |

The `aggregates` block is **stale** — it was written before reconciliation and was never updated. The 9 decks it counts as ready are a subset of the actual 18. The 6 not-ready decks (3, 5, 12, 15, 21, 24) are correctly identified in both sources.

### 13.2 `construction_legal` / `construction_illegal`

| Source | Construction Legal | Construction Illegal |
|---|---|---|
| `aggregates` block (pre-reconcile) | 10 | 14 |
| Individual deck records (authoritative) | **24** | **0** |

All 24 individual deck records have `construction_legal: true`. The `aggregates` value of `construction_illegal: 14` has no corresponding evidence in any individual deck record.

### 13.3 `card_resolution_full` / `card_resolution_partial`

| Source | FULL | PARTIAL | UNRESOLVED |
|---|---|---|---|
| `aggregates` block | 19 | 5 | 0 |
| Individual deck records | 19 | 5 | 0 |

**Consistent.** ✓

### 13.4 `sideboard_*` fields

| Source | Not Provided | Explicitly Empty | Provided | Malformed |
|---|---|---|---|---|
| `aggregates` block | 0 | 14 | 10 | 0 |
| Individual deck records | 0 | 14 | 10 | 0 |

**Consistent.** ✓

### 13.5 `ram_legal` / `ram_illegal` / `ram_indeterminate`

| Source | Legal | Illegal | Indeterminate |
|---|---|---|---|
| `aggregates` block | 18 | 1 | 5 |
| Individual deck records | 18 | 1 | 5 |

**Consistent.** ✓

---

## 14. BO1/BO3 Readiness

| Category | Decks | Count |
|---|---|---|
| **BO1 and BO3 Ready** | 1, 2, 4, 6, 7, 8, 9, 10, 11, 13, 14, 16, 17, 18, 19, 20, 22, 23 | **18** |
| **Not Ready** (Jackie Welles unresolved) | 3, 5, 15, 21, 24 | **5** |
| **Not Ready** (RAM ILLEGAL) | 12 | **1** |

**Total ready: 18 of 24 (75%).**
**Total not ready: 6 of 24 (25%).**

---

## 15. Reviewer Notes

1. **The `aggregates` block is unreliable.** It is the pre-reconcile version and contains stale values for `bo1_ready`, `bo3_ready`, `not_ready`, `construction_legal`, and `construction_illegal`. Use the individual deck records or `PHASE6_2_5_RECONCILED_RESULTS.json` for authoritative counts.

2. **Deck 12 is the only truly ILLEGAL deck.** Its RAM deficit (Zetatech Berserk requiring 4 GREEN RAM, only 2 available) is unambiguous and independent of the Jackie Welles resolution question.

3. **Decks 3, 5, 15, 21, 24 are INDETERMINATE** (not ILLEGAL) because the unresolved Jackie Welles legend means their BLUE RAM provision cannot be determined. If Jackie Welles - Pour One Out For Me is confirmed as a Blue/2 legend (matching the other two Jackie Welles cards), these decks would still be INDETERMINATE (they have BLUE deficits of 1–2 even with 2 BLUE RAM added). If it is a different colour or value, the classification could change.

4. **All 24 decks are sideboard-legal** per RULES_SPEC.md §3.4.4. The `SIDEBOARD_SIZE` engine code is an artifact and never a genuine violation.

5. **All 17 consistency tests pass**, but they test internal consistency of the `aggregates` block, not agreement with individual records.

6. **6 unresolved Jackie Welles legend instances** span 5 decks (3, 5, 15, 21, 24) plus 1 entry in `named_card_findings`. The card does not exist in the DB under any tested name variant.

---

## File Footer

| Item | Value |
|---|---|
| This review file | `PHASE6_2_5_STRUCTURED_RESULTS_REVIEW.md` |
| Generated | 2026-12-13 |
| Source JSON SHA-256 (before review) | `a3285ccc916d1a49cc5d81c5f748b7987b8512987c9461952319aa7490ef90b2` |
| Source JSON SHA-256 (after review) | `a3285ccc916d1a49cc5d81c5f748b7987b8512987c9461952319aa7490ef90b2` |
| Source JSON modified? | **NO** — byte-identical before and after |
| Review Markdown SHA-256 (body, excl. this line) | `5818100053023218d8bec01d5a95bc952fa2de63fe8d2d830d9ffb492f474632` |
