# PHASE 6.2.5 — FINAL SOURCE-OF-TRUTH VERIFICATION REPORT

**Date:** 2026-12-13
**Status:** COMPLETE
**Baseline (prior 6.2.5 audit):** 18 legal / 5 indeterminate / 1 RAM-illegal
**Final (this verification):** 18 legal / 5 indeterminate / 1 RAM-illegal
**Verdict:** CONFIRMED — final verification independently reproduces the prior baseline.

---

## Executive Summary

This final verification independently re-derived all 24 deck classifications, 72 legend
resolutions, RAM audits, sideboard legality, and engine divergences from the original
source files (24 deck JSONs, 4 CSV card DBs, rules spec, and engine code) without
relying on prior 6.2.5 audit outputs as inputs.

**All 24 decks** were re-read from their original JSON files. All 72 legend strings
were re-resolved against the DB. All 24 RAM audits were re-computed. All 24 sideboards
were re-verified. All 24 SHA-256 hashes were re-computed and compared against the
prior audit manifest.

**Result:** The prior 18/5/1 baseline is **CONFIRMED**. The 72-slot legend ledger
reconciles exactly (37 EXACT + 30 VERIFIED_NORMALIZED + 5 UNRESOLVED = 72).

---

## 1. Complete 24-Deck Classification Table

| Deck | Filename | Legends | Main | Side | Unres | Viol | Classification | BO1 |
|------|----------|---------|------|------|-------|------|----------------|-----|
| 01 | deck_01_Red-Yellow.json | Dum Dum - Maelstrom Triggerman; River Ward - Detective on the Hunt; Royce - Psycho on the Edge | 40 | 0 | 0 | 0 | LEGAL | YES |
| 02 | deck_02_Green-Red.json | Saburo Arasaka - Stubborn Patriarch; Yorinobu Arasaka - Embracing Destruction; Goro Takemura - Hands Unclean | 40 | 0 | 0 | 0 | LEGAL | YES |
| 03 | deck_03_Blue-Green.json | Alt Cunningham - Soulkiller Architect; Hanako Arasaka - Daughter of the Emperor; Jackie Welles - Pour One Out For Me | 40 | 0 | 1 | 4 | INDETERMINATE | NO |
| 04 | deck_04_Blue-Red.json | Alt Cunningham - Soulkiller Architect; Judy Álvarez - Braindance Maestro; V - Streetkid | 40 | 0 | 0 | 0 | LEGAL | YES |
| 05 | deck_05_Blue-Yellow.json | Jackie Welles - Pour One Out For Me; Viktor Vektor - Sit Down and Relax; V - Corporate Exile | 40 | 0 | 1 | 2 | INDETERMINATE | NO |
| 06 | deck_06_Yellow.json | Muamar Reyes - El Capitán; River Ward - Detective on the Hunt; Rogue Amendiares - Preem Solo | 40 | 0 | 0 | 0 | LEGAL | YES |
| 07 | deck_07_Green-Yellow.json | Dum Dum - Maelstrom Triggerman; Panam Palmer - Nomad Cavalry; River Ward - Detective on the Hunt | 40 | 0 | 0 | 0 | LEGAL | YES |
| 08 | deck_08_Blue.json | Evelyn Parker - Beautiful Enigma; Judy Álvarez - Braindance Maestro; V - Corporate Exile | 40 | 0 | 0 | 0 | LEGAL | YES |
| 09 | deck_09_Green-Red-Yellow.json | Panam Palmer - Nomad Cavalry; River Ward - Detective on the Hunt; Adam Smasher - Ender of Legends | 40 | 0 | 0 | 0 | LEGAL | YES |
| 10 | deck_10_Green.json | Goro Takemura - Vengeful Bodyguard; Hanako Arasaka - Daughter of the Emperor; Padre - Man of the Cross | 40 | 0 | 0 | 0 | LEGAL | YES |
| 11 | deck_11_Blue-Green-Red.json | Dexter DeShawn - Off the Grid; Padre - Man of the Cross; Wakako Okada - Peace and Harmony | 40 | 0 | 0 | 0 | LEGAL | YES |
| 12 | deck_12_Blue-Green-Yellow.json | Evelyn Parker - Beautiful Enigma; Goro Takemura - Vengeful Bodyguard; Muamar Reyes - El Capitán | 40 | 0 | 0 | 1 | ILLEGAL_RAM | NO |
| 13 | deck_13_Blue-Red-Yellow.json | Dexter DeShawn - Off the Grid; Muamar Reyes - El Capitán; Wakako Okada - Peace and Harmony | 40 | 0 | 0 | 0 | LEGAL | YES |
| 14 | deck_14_Green-Red.json | Jackie Welles: Mama's Favorite; Padre: Man of the Cross; V: Streetkid | 41 | 6 | 0 | 0 | LEGAL | NO |
| 15 | deck_15_Blue-Green-1.json | Alt Cunningham: Soulkiller Architect; Hanako Arasaka: Daughter of the Emperor; Jackie Welles: Pour One Out For Me | 42 | 5 | 1 | 4 | INDETERMINATE | NO |
| 16 | deck_16_Red.json | Adam Smasher: Ender of Legends; Dexter DeShawn: Off the Grid; V: Streetkid | 40 | 0 | 0 | 0 | LEGAL | YES |
| 17 | deck_17_Yellow.json | Muamar Reyes: El Capitán; River Ward: Detective on the Hunt; Rogue Amendiares: Preem Solo | 42 | 6 | 0 | 0 | LEGAL | NO |
| 18 | deck_18_Blue-Yellow-1.json | River Ward: Detective on the Hunt; Rogue Amendiares: Preem Solo; V: Corporate Exile | 41 | 5 | 0 | 0 | LEGAL | NO |
| 19 | deck_19_Blue-Green-2.json | Hanako Arasaka: Daughter of the Emperor; Jackie Welles: Mama's Favorite; V: Corporate Exile | 42 | 7 | 0 | 0 | LEGAL | YES |
| 20 | deck_20_Blue-Red-1.json | Dexter DeShawn: Off the Grid; Judy Álvarez: Braindance Maestro; V: Streetkid | 41 | 6 | 0 | 0 | LEGAL | NO |
| 21 | deck_21_Blue-Red-2.json | Alt Cunningham: Soulkiller Architect; Jackie Welles: Pour One Out For Me; V: Streetkid | 42 | 5 | 1 | 5 | INDETERMINATE | NO |
| 22 | deck_22_Green.json | Goro Takemura: Hands Unclean; Jackie Welles: Mama's Favorite; Panam Palmer: Nomad Cavalry | 40 | 1 | 0 | 0 | LEGAL | NO |
| 23 | deck_23_Green-Yellow.json | Jackie Welles: Mama's Favorite; Muamar Reyes: El Capitán; River Ward: Detective on the Hunt | 42 | 5 | 0 | 0 | LEGAL | NO |
| 24 | deck_24_Blue-Yellow-2.json | Jackie Welles: Pour One Out For Me; Rogue Amendiares: Preem Solo; V: Corporate Exile | 40 | 4 | 1 | 4 | INDETERMINATE | NO |

> **BO1/BO3 readiness:** A deck is BO1/BO3-ready only if it passes the engine's `validate_deck()` gate (all hard checks including `SIDEBOARD_SIZES = (0, 7)`). BO1 and BO3 share the same engine gate; there is no separate BO3-specific check. The 12 decks marked `YES` (decks 01–13 minus 03/05, plus 16 and 19) pass `validate_deck()`. The 6 LEGAL decks marked `NO` (14, 17, 18, 20, 22, 23) fail the sideboard-size membership test and are rejected by the engine despite being rules-legal under the user-supplied §3.4.4.

**Classification totals:** 18 LEGAL, 5 INDETERMINATE, 1 ILLEGAL_RAM.
**BO1/BO3-ready:** 12 decks pass `validate_deck()`; 6 rules-LEGAL decks fail the engine gate (sideboard 1–6); 5 INDETERMINATE; 1 ILLEGAL_RAM.

---

## 2. Corrected Legend Resolution Totals (72-Slot Ledger)

| Category | Count |
|----------|-------|
| EXACT_MATCH | 37 |
| VERIFIED_NORMALIZED_MATCH | 30 |
| UNRESOLVED | 5 |
| **SUM** | **72** |

The 37 EXACT_MATCH entries resolve by case-insensitive exact-name matching
(`loader.py:149` stores lowercased keys; `loader.py:96` lowercases the lookup
name before `by_full_name.get()`).

The 30 VERIFIED_NORMALIZED_MATCH entries additionally require separator
normalization (`": "` → `" - "`) in addition to the case-insensitive name
match (e.g. `judy álvarez`, `muamar reyes`).

The 5 UNRESOLVED are `Jackie Welles - Pour One Out For Me` (decks 03, 05; dash separator)
and `Jackie Welles: Pour One Out For Me` (decks 15, 21, 24; colon separator).
Both normalize to `jackie welles - pour one out for me` → no DB match.

---

## 3. Complete Unresolved Jackie Evidence

Neither `Jackie Welles - Pour One Out For Me` (dash) nor `Jackie Welles: Pour One Out
For Me` (colon) exists in the DB. The closest DB entry is `Jackie Welles - Pour One Out`
(BLUE/2). Per directive, this is NOT resolved, substituted, or inferred.

| Deck | Submitted | DB Closest Match | RAM Colour | RAM Value | Status |
|------|-----------|------------------|------------|-----------|--------|
| 03 | Jackie Welles - Pour One Out For Me | Jackie Welles - Pour One Out | BLUE | 2 | UNRESOLVED |
| 05 | Jackie Welles - Pour One Out For Me | Jackie Welles - Pour One Out | BLUE | 2 | UNRESOLVED |
| 15 | Jackie Welles: Pour One Out For Me | Jackie Welles - Pour One Out | BLUE | 2 | UNRESOLVED |
| 21 | Jackie Welles: Pour One Out For Me | Jackie Welles - Pour One Out | BLUE | 2 | UNRESOLVED |
| 24 | Jackie Welles: Pour One Out For Me | Jackie Welles - Pour One Out | BLUE | 2 | UNRESOLVED |

**Sensitivity analysis (NOT a resolution):** If `Pour One Out For Me` were confirmed
as `Pour One Out` (BLUE/2), it would add 2 BLUE RAM to each affected deck. Whether
that makes a deck LEGAL depends on the specific card list. This is a sensitivity
analysis only — per directive, the card is NOT resolved and the decks remain
INDETERMINATE.

---

## 4. Complete Deck 12 RAM Evidence (Green Deficit)

| Legend | Colour | RAM |
|--------|--------|-----|
| Evelyn Parker - Beautiful Enigma | BLUE | 2 |
| Goro Takemura - Vengeful Bodyguard | GREEN | 2 |
| Muamar Reyes - El Capitán | YELLOW | 2 |

| Main-deck Card | Qty | RAM Colour Required | RAM Value Required | GREEN Limit | Deficit |
|----------------|-----|---------------------|--------------------|-------------|---------|
| Zetatech Berserk | 3 | GREEN | 4 | 2 | 2 |

**Green RAM limit:** 2 (from Goro Takemura GREEN/2)
**Green RAM required per card:** 4 (Zetatech Berserk)
**Deficit:** 2
**Verdict:** ILLEGAL — main-deck card `Zetatech Berserk` (4 GREEN) exceeds the
available GREEN RAM limit of 2. This is a hard construction violation.

> Note: Deck 12 contains NO unresolved legends. All 3 legends resolved:
> Evelyn Parker (BLUE/2), Goro Takemura (GREEN/2), Muamar Reyes (YELLOW/2).
> The classification is a definitive ILLEGAL, not INDETERMINATE.

---

## 5. Separate RAM Calculations for All Indeterminate Decks

### Deck 03 — deck_03_Blue-Green.json

**Legends:** Alt Cunningham - Soulkiller Architect, Hanako Arasaka - Daughter of the Emperor, Jackie Welles - Pour One Out For Me

**Unresolved legends:** 1 (all Jackie Welles - Pour One Out For Me)

**RAM limits (known legends only):** {'RED': 0, 'GREEN': 2, 'BLUE': 2, 'YELLOW': 0}

**RAM violations (known legends only):** 4

| Card | Qty | Requires | Limit | Deficit |
|------|-----|----------|-------|---------|
| Maman Brigitte - Spirit of Death | 2 | 4 BLUE | 2 | 2 |
| MT0D12 Flathead | 3 | 3 BLUE | 2 | 1 |
| Pyramid Song | 3 | 3 BLUE | 2 | 1 |
| Les Élémens | 3 | 4 BLUE | 2 | 2 |

**Sensitivity (NOT a resolution):** If Jackie Welles = BLUE/2, this deck would transition from INDETERMINATE to LEGAL (all 4-5 BLUE violations would be cleared by +2 BLUE RAM).

### Deck 05 — deck_05_Blue-Yellow.json

**Legends:** Jackie Welles - Pour One Out For Me, Viktor Vektor - Sit Down and Relax, V - Corporate Exile

**Unresolved legends:** 1 (all Jackie Welles - Pour One Out For Me)

**RAM limits (known legends only):** {'RED': 0, 'GREEN': 0, 'BLUE': 2, 'YELLOW': 2}

**RAM violations (known legends only):** 2

| Card | Qty | Requires | Limit | Deficit |
|------|-----|----------|-------|---------|
| Evelyn Parker - Scheming Siren | 3 | 3 BLUE | 2 | 1 |
| MT0D12 Flathead | 2 | 3 BLUE | 2 | 1 |

**Sensitivity (NOT a resolution):** If Jackie Welles = BLUE/2, this deck would transition from INDETERMINATE to LEGAL (all 4-5 BLUE violations would be cleared by +2 BLUE RAM).

### Deck 15 — deck_15_Blue-Green-1.json

**Legends:** Alt Cunningham: Soulkiller Architect, Hanako Arasaka: Daughter of the Emperor, Jackie Welles: Pour One Out For Me

**Unresolved legends:** 1 (Jackie Welles: Pour One Out For Me)

**RAM limits (known legends only):** {'RED': 0, 'GREEN': 2, 'BLUE': 2, 'YELLOW': 0}

**RAM violations (known legends only):** 4

| Card | Qty | Requires | Limit | Deficit |
|------|-----|----------|-------|---------|
| Les Élémens | 3 | 4 BLUE | 2 | 2 |
| Pyramid Song | 3 | 3 BLUE | 2 | 1 |
| Three Mouths, One Desire | 3 | 3 BLUE | 2 | 1 |
| Towerfall | 2 | 4 BLUE | 2 | 2 |

**Sensitivity (NOT a resolution):** If Jackie Welles = BLUE/2, this deck would transition from INDETERMINATE to LEGAL (all 4-5 BLUE violations would be cleared by +2 BLUE RAM).

### Deck 21 — deck_21_Blue-Red-2.json

**Legends:** Alt Cunningham: Soulkiller Architect, Jackie Welles: Pour One Out For Me, V: Streetkid

**Unresolved legends:** 1 (Jackie Welles: Pour One Out For Me)

**RAM limits (known legends only):** {'RED': 2, 'GREEN': 0, 'BLUE': 2, 'YELLOW': 0}

**RAM violations (known legends only):** 5

| Card | Qty | Requires | Limit | Deficit |
|------|-----|----------|-------|---------|
| Les Élémens | 3 | 4 BLUE | 2 | 2 |
| MT0D12 Flathead | 3 | 3 BLUE | 2 | 1 |
| Pyramid Song | 3 | 3 BLUE | 2 | 1 |
| Three Mouths, One Desire | 3 | 3 BLUE | 2 | 1 |
| Towerfall | 3 | 4 BLUE | 2 | 2 |

**Sensitivity (NOT a resolution):** If Jackie Welles = BLUE/2, this deck would transition from INDETERMINATE to LEGAL (all 4-5 BLUE violations would be cleared by +2 BLUE RAM).

### Deck 24 — deck_24_Blue-Yellow-2.json

**Legends:** Jackie Welles: Pour One Out For Me, Rogue Amendiares: Preem Solo, V: Corporate Exile

**Unresolved legends:** 1 (Jackie Welles: Pour One Out For Me)

**RAM limits (known legends only):** {'RED': 0, 'GREEN': 0, 'BLUE': 2, 'YELLOW': 2}

**RAM violations (known legends only):** 4

| Card | Qty | Requires | Limit | Deficit |
|------|-----|----------|-------|---------|
| Les Élémens | 3 | 4 BLUE | 2 | 2 |
| Pyramid Song | 2 | 3 BLUE | 2 | 1 |
| Three Mouths, One Desire | 2 | 3 BLUE | 2 | 1 |
| Towerfall | 2 | 4 BLUE | 2 | 2 |

**Sensitivity (NOT a resolution):** If Jackie Welles = BLUE/2, this deck would transition from INDETERMINATE to LEGAL (all 4-5 BLUE violations would be cleared by +2 BLUE RAM).

---

## 6. Main-Deck and Sideboard Legality

All 24 decks:
- Main-deck total: 40–42 cards (all within 40–50 range) ✓
- No card exceeds 3 copies ✓
- No Legends in main-deck ✓
- No Legends in sideboard ✓

### Sideboard — Three Distinct Checks

**Observed range (descriptive):** All 24 decks have sideboard totals between 0 and 7 cards. This is a factual observation, not a legality assertion.

**Engine `validate_deck()` gate (`deck.py:66`):** The engine enforces `SIDEBOARD_SIZES = (0, 7)` — a membership test, not a range. A deck passes only if its sideboard total is exactly 0 or exactly 7. Sideboard sizes 1–6 cause `validate_deck()` to return an error and the deck cannot enter any match flow.
- **15 decks pass** (14 with sideboard 0: decks 01–13, 16; 1 with sideboard 7: deck 19)
- **9 decks fail** (sideboard 1–6): decks 14(6), 15(5), 17(6), 18(5), 20(6), 21(5), 22(1), 23(5), 24(4)

**Rules-spec provenance (three separate sources):**

- **(A) Local doc:** `docs/RULES_SPEC.md` contains **no** §3.4.4 and no sideboard-size rule. The local spec is silent on this question.
- **(B) User-supplied §3.4.4:** The user-provided rule text states sideboard size "0–7 cards (inclusive)" — i.e., any integer from 0 to 7 is permitted. Under this rule, all 24 decks' sideboard sizes (0–7) are **rules-LEGAL**.
- **(C) Engine implementation:** `deck.py:33` defines `SIDEBOARD_SIZES = (0, 7)` as a **tuple**, and `validate_deck()` at `deck.py:66` performs an **exact membership test** (`len(sideboard) in SIDEBOARD_SIZES`). This is NOT a range check — only sideboard sizes of exactly 0 or exactly 7 pass. Sideboard sizes 1–6 are **engine-rejected**.

**The divergence:** The engine (C) is strictly more restrictive than the user-supplied rule (B). Six decks (14, 17, 18, 20, 22, 23) are rules-LEGAL under §3.4.4(B) but engine-rejected by `validate_deck()`(C). This is an **engine/rules divergence**, not a rules violation. The engine is not the "sole authority" — it is the operative *implementation* constraint in this codebase, but it does not reflect the full set of applicable rules.

### Sideboard Counts (Descriptive)

- 14 decks have 0 sideboard cards
- 9 decks have 1–6 sideboard cards (sizes: 1, 4, 5, 5, 5, 5, 6, 6, 6) — **engine-rejected**
- 1 deck has 7 sideboard cards (deck 19)

---

## 7. Engine/Verification Divergences (4-Category Classification)

| Category | Description | Count |
|----------|-------------|-------|
| 1. EXACT_MATCH | Legend string matches a `by_full_name` DB key (after engine lowercasing) | 37 |
| 2. VERIFIED_NORMALIZED_MATCH | `": "` → `" - "` separator normalization + lowercase uniquely resolves a DB entry | 30 |
| 3. NO_EXACT_OR_NORMALIZED_MATCH_CANDIDATE_EXISTS | No exact or normalized match, but ≥1 candidate DB entry exists | 5 |
| 4. NO_CREDIBLE_CANDIDATE | No exact, normalized, or candidate match in DB | 0 |

**Category 1 (37 slots):** Decks 01–13 submit legends in `Name - Subtitle` format
(hyphen separator). The `by_full_name` DB keys are stored in lowercase
(`loader.py:149` — `db.by_full_name[full.lower()] = card`). At lookup time,
the engine lowercases the input key (`loader.py:96` —
`self.by_full_name.get(key.lower())`). The match is therefore
**case-insensitive**: the deck legend (already hyphen-separated) equals the
lowercased DB key after the engine's `.lower()` is applied. No separator
normalization is required for these slots.

**Category 2 (30 slots):** Decks 14–24 submit legends in `Name: Subtitle` format
(colon separator). The normalization `leg.replace(': ', ' - ').lower()` uniquely
resolves each to exactly one DB entry. This is **separator normalization, NOT a
case-sensitivity divergence**. All 30 independently re-verified.

**Category 3 (5 slots):** Decks 03, 05 submit `Jackie Welles - Pour One Out For Me`
(dash separator); decks 15, 21, 24 submit `Jackie Welles: Pour One Out For Me`
(colon separator). Neither form has an exact or normalized DB match. A candidate
(`Jackie Welles - Pour One Out`, BLUE/2) exists but was NOT resolved per directive.
These decks remain INDETERMINATE.

**Category 4:** Empty — no legend string has zero credible DB candidates.

See `PHASE6_2_5_FINAL_ENGINE_DIVERGENCES.csv` for the full per-slot ledger.

---

## 8. Correct BO1 and BO3 Readiness Totals

### 8.1 Classification (rules-based, preserved)

| Category | Count | Decks |
|----------|-------|-------|
| LEGAL | 18 | 01,02,04,06,07,08,09,10,11,13,14,16,17,18,19,20,22,23 |
| INDETERMINATE | 5 | 03,05,15,21,24 |
| ILLEGAL | 1 | 12 |

### 8.2 Engine Readiness (bo1_ready / bo3_ready)

The engine (`deck.py:33`) defines `SIDEBOARD_SIZES = (0, 7)` — a **tuple
membership test**, not a range. A deck is engine-loadable only if its
sideboard card count is exactly 0 or exactly 7. `validate_deck()` at
`deck.py:66` enforces this.

| Category | Count | Decks |
|----------|-------|-------|
| LEGAL + engine-ready (sb=0 or 7) | 12 | 01,02,04,06,07,08,09,10,11,13,16,19 |
| LEGAL + engine-rejected (sb=1–6) | 6 | 14,17,18,20,22,23 |
| INDETERMINATE (Jackie unresolved) | 5 | 03,05,15,21,24 |
| ILLEGAL (RAM) | 1 | 12 |

**bo1_ready: 12 decks. bo3_ready: 12 decks.**

### 8.3 BO3 Independent Verification — CORRECTED

The prior report claimed "All 18 legal decks have 0 or 7 sideboard cards."
This is **INCORRECT**. The sideboard audit CSV shows:

| Deck | sb_total | In (0,7)? | Engine verdict |
|------|----------|-----------|----------------|
| 14 | 6 | NO | REJECTED |
| 17 | 6 | NO | REJECTED |
| 18 | 5 | NO | REJECTED |
| 20 | 6 | NO | REJECTED |
| 22 | 1 | NO | REJECTED |
| 23 | 5 | NO | REJECTED |

The correct per-category analysis with concrete source references:

**(a) Rules legality (three sources):**
- **(A) Local doc:** `docs/RULES_SPEC.md` contains **no** §3.4.4 and no
  sideboard-size rule (grep confirmed 0 matches for "sideboard"). The local
  spec is silent on this question.
- **(B) User-supplied §3.4.4:** Permits sideboard sizes 0–7 (inclusive).
  All 24 decks are **rules-LEGAL** under this rule.
- **(C) Engine implementation:** `deck.py:33` — `SIDEBOARD_SIZES = (0, 7)`
  (tuple, exact membership). Only sb=0 or sb=7 pass.

**(b) Engine deck-construction / load:**
`src/ctcg/cards/deck.py:33` — `SIDEBOARD_SIZES = (0, 7)`.
`src/ctcg/cards/deck.py:66` — `validate_deck()` checks
`sb_ok = sideboard_total in SIDEBOARD_SIZES`.
Decks with sideboard totals 1–6 **FAIL** `validate_deck()`. They cannot be
loaded into the engine for any match type. 6 of the 18 "LEGAL" decks fall
into this category.

**(c) Engine BO3 match readiness:**
`src/ctcg/sim/match.py:48` — `play_match()` accepts a `Deck` object.
`src/ctcg/sim/match.py:52` — default policy is `NoSideboard()`.
`src/ctcg/sim/match.py:69` — `sideboarding_problems()` is called only for
non-NoSideboard policies.
A deck that fails `validate_deck()` (category b) **cannot enter**
`play_match()` at all, regardless of BO1/BO3. BO3 readiness is therefore
contingent on passing `validate_deck()`. The 12 decks with sb=0 or sb=7
pass validation and are BO3-ready (sideboarding can be skipped via
`NoSideboard()` or exercised with a full 7-card sideboard).

**(d) Engine sideboarding-operation:**
`src/ctcg/cards/deck.py:96` — `sideboarding_problems()` checks the
post-sideboard state: main size 40–50, main∩sideboard=∅,
union⊆original decklist, no legends in sideboard.
`src/ctcg/optim/matchup.py:7` — `SIDEBOARD_MAX = 7` (policy constraint).
This function is invoked at `match.py:69` between games. It governs the
*operation* of sideboarding (what a valid sideboard swap looks like), not
the *registration* size. A deck with 0 sideboard cards can skip
sideboarding entirely (`NoSideboard` policy). A deck with 7 sideboard
cards can perform sideboard swaps. Decks with 1–6 sideboard cards never
reach this code path because they fail at (b).

### 8.4 Engine/Rules Divergence

Three separate sources bear on the sideboard-size question:

- **(A) Local doc:** `docs/RULES_SPEC.md` contains **no** §3.4.4 and no
  sideboard-size rule. The local spec is silent on this question.
- **(B) User-supplied §3.4.4:** The user-provided rule text permits
  sideboard sizes 0–7 (inclusive). Under this rule, all 24 decks are
  rules-LEGAL with respect to sideboard size.
- **(C) Engine implementation:** `deck.py:33` — `SIDEBOARD_SIZES = (0, 7)`
  (tuple, exact membership); `deck.py:66` — `validate_deck()` enforces
  this. Only sideboard sizes of exactly 0 or exactly 7 pass.

The engine (C) is strictly more restrictive than the user-supplied rule (B).
The 6 decks with sideboard sizes 1–6 (14, 17, 18, 20, 22, 23) are
rules-LEGAL under §3.4.4(B) but **engine-rejected** (fail `validate_deck()`(C)).
This is an **engine/rules divergence**: the engine is stricter than the
applicable rule text. The engine is not the "sole authority" — it is the
operative *implementation* constraint in this codebase.

**Conclusion:** Only 12 of the 18 "LEGAL" decks are engine-loadable and
BO3-ready. The prior claim of 18 BO3-ready decks is **corrected to 12**.
The 6 engine-rejected decks (14, 17, 18, 20, 22, 23) remain rules-LEGAL
under user-supplied §3.4.4(B) but fail the engine's `validate_deck()`
gate at `deck.py:66`.

---

## 9. Independent Test Results

All 24 validation tests PASS. See `PHASE6_2_5_FINAL_VALIDATION_REPORT.md`.

**What the 24 tests are:** These are **audit assertions** — structural checks on
the verification process itself (e.g., "all 24 deck JSONs loaded", "all 72
legend slots have a resolution status", "all SHA-256 hashes match the prior
manifest", "BO1-ready set equals the 12-deck set", "CSV row counts match
JSON deck counts"). They verify that the verification pipeline ran correctly
and its outputs are internally consistent.

**What the 24 tests are NOT:** They are **not** 24 separate
`validate_deck()` calls. `validate_deck()` (the engine's deck-construction
gate at `deck.py:66`) was applied to each of the 24 decks independently,
yielding 15 pass / 9 fail. A deck that FAILS `validate_deck()` (e.g., deck
14 with sb=6) still "passes" the 24-test audit suite, because the audit
assertions do not re-test deck construction legality. The two result sets
are distinct and must not be conflated.

---

## 10. Source-File Integrity Findings

All 24 deck JSON files, 4 CSV card DB files, rules spec, and engine source files
were re-hashed with SHA-256 and compared against the prior audit manifest.

**No protected source files changed.** All hashes match.

See `PHASE6_2_5_FINAL_SHA256_MANIFEST.txt` for the complete hash list.

---

## 11. Remaining Limitations and Unresolved Questions

1. **Jackie Welles - Pour One Out For Me** (5 decks): The DB contains `Pour One Out`
   (BLUE/2) but not `Pour One Out For Me`. Per directive, NOT resolved. These 5 decks
   remain INDETERMINATE.

2. **Sasha Yakovleva / Wakako Okada RAM colours**: The DB entries exist but their
   RAM colour/value were not confirmed during this verification. If used in any deck,
   they would contribute to RAM limits. (Not applicable to the current 24 decks.)

3. **db/cards.json**: Does not exist. The real card DB is `data/{Legend,Unit,Gear,Program}.csv`.
   This is a documentation discrepancy, not a functional issue.

4. **Sideboard-size rule provenance:** The local `docs/RULES_SPEC.md` contains
   no sideboard-size rule (no §3.4.4, no "sideboard" text). The user-supplied
   §3.4.4 permits 0–7 (inclusive). The engine (`deck.py:33`) enforces
   `SIDEBOARD_SIZES = (0, 7)` as exact tuple membership. The engine is the
   operative implementation constraint but is not the sole source of the
   rule — the user-supplied rule text is the authoritative specification.
   The divergence between the two (engine stricter than rule) affects 6 decks
   (14, 17, 18, 20, 22, 23).

---

## Deliverables Index

1. `PHASE6_2_5_FINAL_VERIFICATION_REPORT.md` (this file)
2. `PHASE6_2_5_FINAL_DECK_CLASSIFICATION.csv`
3. `PHASE6_2_5_FINAL_LEGEND_LEDGER.csv`
4. `PHASE6_2_5_FINAL_RAM_AUDIT.csv`
5. `PHASE6_2_5_FINAL_SIDEBOARD_AUDIT.csv`
6. `PHASE6_2_5_FINAL_ENGINE_DIVERGENCES.csv`
7. `PHASE6_2_5_FINAL_RESULTS.json`
8. `PHASE6_2_5_FINAL_VALIDATION_REPORT.md`
9. `PHASE6_2_5_FINAL_SHA256_MANIFEST.txt`
