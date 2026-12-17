# Phase 6.2.5 — Reconciliation Report

**Date:** 2026-12-13  
**Source:** `PHASE6_2_5_STRUCTURED_RESULTS.json`  
**Decks:** 24  

## 1. Original vs Reconciled Aggregates

| Metric | Original | Reconciled |
|--------|----------|------------|
| bo1_ready | 9 | 18 ← CHANGED |
| bo3_ready | 9 | 18 ← CHANGED |
| card_resolution_full | 19 | 19 |
| card_resolution_partial | 5 | 5 |
| card_resolution_unresolved | 0 | 0 |
| construction_illegal | 14 | 1 ← CHANGED |
| construction_indeterminate | — | 5 ← CHANGED |
| construction_legal | 10 | 18 ← CHANGED |
| not_ready | 15 | 6 ← CHANGED |
| ram_illegal | 1 | 1 |
| ram_indeterminate | 5 | 5 |
| ram_legal | 18 | 18 |
| sideboard_explicitly_empty | 14 | 14 |
| sideboard_malformed | 0 | 0 |
| sideboard_not_provided | 0 | 0 |
| sideboard_provided | 10 | 10 |
| total_decks | 24 | 24 |

## 2. Construction Distribution (Reconciled)

- **(a) Genuine violations (ILLEGAL):** 1  
- **(b) Engine artifacts, now LEGAL:** 9  
- **(c) Indeterminate by unresolved cards:** 5  
- **Clean (no issues at all):** 9  

## 3. Classification Changes (Audit Trail)

| Deck | File | Original | Reconciled | Reason | BO1 (orig→recon) | BO3 (orig→recon) |
|------|------|----------|------------|--------|-------------------|-------------------|
| 3 | deck_03_Blue-Green.json | ILLEGAL | INDETERMINATE | unresolved card(s): ['Jackie Welles - Pour One Out For Me'] | False→False | False→False |
| 5 | deck_05_Blue-Yellow.json | ILLEGAL | INDETERMINATE | unresolved card(s): ['Jackie Welles - Pour One Out For Me'] | False→False | False→False |
| 8 | deck_08_Blue.json | ILLEGAL | LEGAL | engine UNKNOWN_CARD artifact (cards resolved via normalization): ['Delamain: Rideshare AI'] | False→True | False→True |
| 12 | deck_12_Blue-Green-Yellow.json | LEGAL | ILLEGAL | RAM_LIMIT violation (independent ILLEGAL) | False→False | False→False |
| 14 | deck_14_Green-Red.json | ILLEGAL | LEGAL | engine UNKNOWN_CARD artifact (cards resolved via normalization): ["Jackie Welles: Mama's Favorite", 'Padre: Man of the Cross', 'V: Streetkid', 'Meredith Stout: Stone Cold Corpo', "Overwatch: Panam's Gift", 'Johnny Silverhand: Never Stop Fighting', 'Pepe Najarro: Working Doubles', 'Satori: Sword of Saburo', "Royce: Don't Call Me Simon"]; engine SIDEBOARD_SIZE artifact (§3.4.4: sideboard 0-7 all legal) | False→True | False→True |
| 15 | deck_15_Blue-Green-1.json | ILLEGAL | INDETERMINATE | unresolved card(s): ['Jackie Welles: Pour One Out For Me'] | False→False | False→False |
| 16 | deck_16_Red.json | ILLEGAL | LEGAL | engine UNKNOWN_CARD artifact (cards resolved via normalization): ['Adam Smasher: Ender of Legends', 'Dexter DeShawn: Off the Grid', 'V: Streetkid', 'Meredith Stout: Stone Cold Corpo', 'Satori: Sword of Saburo', 'Yorinobu Arasaka: Steel Dragon', 'Johnny Silverhand: Never Stop Fighting'] | False→True | False→True |
| 17 | deck_17_Yellow.json | ILLEGAL | LEGAL | engine UNKNOWN_CARD artifact (cards resolved via normalization): ['Muamar Reyes: El Capitán', 'River Ward: Detective on the Hunt', 'Rogue Amendiares: Preem Solo', 'Adam Smasher: Metal Over Meat', 'Dexter DeShawn: One Last Chance', 'The Relic: Experimental Biochip', "Caliber: Totentanz's Top Dog", "Caliber: Totentanz's Top Dog", 'Jackie Welles: Ride or Die Choom']; engine SIDEBOARD_SIZE artifact (§3.4.4: sideboard 0-7 all legal) | False→True | False→True |
| 18 | deck_18_Blue-Yellow-1.json | ILLEGAL | LEGAL | engine UNKNOWN_CARD artifact (cards resolved via normalization): ['River Ward: Detective on the Hunt', 'Rogue Amendiares: Preem Solo', 'V: Corporate Exile', 'Dexter DeShawn: One Last Chance', 'Placide: Voodoo Sentinel', 'Lizzy Wizzy: Delicate Weapon', "Caliber: Totentanz's Top Dog"]; engine SIDEBOARD_SIZE artifact (§3.4.4: sideboard 0-7 all legal) | False→True | False→True |
| 19 | deck_19_Blue-Green-2.json | ILLEGAL | LEGAL | engine UNKNOWN_CARD artifact (cards resolved via normalization): ['Hanako Arasaka: Daughter of the Emperor', "Jackie Welles: Mama's Favorite", 'V: Corporate Exile', "Dying Night: V's Pistol", "Overwatch: Panam's Gift", 'Pepe Najarro: Working Doubles', 'Panam Palmer: Strength Through Family', 'Placide: Voodoo Sentinel', 'Nadia: Fighting Through Grief'] | False→True | False→True |
| 20 | deck_20_Blue-Red-1.json | ILLEGAL | LEGAL | engine UNKNOWN_CARD artifact (cards resolved via normalization): ['Dexter DeShawn: Off the Grid', 'Judy Álvarez: Braindance Maestro', 'V: Streetkid', 'Meredith Stout: Stone Cold Corpo', 'Yorinobu Arasaka: Steel Dragon', 'Lizzy Wizzy: Delicate Weapon', 'Placide: Voodoo Sentinel', "Royce: Don't Call Me Simon"]; engine SIDEBOARD_SIZE artifact (§3.4.4: sideboard 0-7 all legal) | False→True | False→True |
| 21 | deck_21_Blue-Red-2.json | ILLEGAL | INDETERMINATE | unresolved card(s): ['Jackie Welles: Pour One Out For Me'] | False→False | False→False |
| 22 | deck_22_Green.json | ILLEGAL | LEGAL | engine UNKNOWN_CARD artifact (cards resolved via normalization): ['Goro Takemura: Hands Unclean', "Jackie Welles: Mama's Favorite", 'Panam Palmer: Nomad Cavalry', "Overwatch: Panam's Gift", 'Pepe Najarro: Working Doubles', 'Saul Bright: Stormrider']; engine SIDEBOARD_SIZE artifact (§3.4.4: sideboard 0-7 all legal) | False→True | False→True |
| 23 | deck_23_Green-Yellow.json | ILLEGAL | LEGAL | engine UNKNOWN_CARD artifact (cards resolved via normalization): ["Jackie Welles: Mama's Favorite", 'Muamar Reyes: El Capitán', 'River Ward: Detective on the Hunt', 'Saul Bright: Stormrider', 'Nadia: Fighting Through Grief', "Caliber: Totentanz's Top Dog", 'Nadia: Fighting Through Grief']; engine SIDEBOARD_SIZE artifact (§3.4.4: sideboard 0-7 all legal) | False→True | False→True |
| 24 | deck_24_Blue-Yellow-2.json | ILLEGAL | INDETERMINATE | unresolved card(s): ['Jackie Welles: Pour One Out For Me'] | False→False | False→False |

## 4. Per-Deck Reconciled Status

| Deck | File | Resolution | RAM | Construction (orig→recon) | Bucket | BO1 | BO3 |
|------|------|------------|-----|---------------------------|--------|-----|-----|
| 1 | deck_01_Red-Yellow.json | FULL | LEGAL | LEGAL→LEGAL | clean | ✓ | ✓ |
| 2 | deck_02_Green-Red.json | FULL | LEGAL | LEGAL→LEGAL | clean | ✓ | ✓ |
| 3 | deck_03_Blue-Green.json | PARTIAL | INDETERMINATE | ILLEGAL→INDETERMINATE | c | ✗ | ✗ |
| 4 | deck_04_Blue-Red.json | FULL | LEGAL | LEGAL→LEGAL | clean | ✓ | ✓ |
| 5 | deck_05_Blue-Yellow.json | PARTIAL | INDETERMINATE | ILLEGAL→INDETERMINATE | c | ✗ | ✗ |
| 6 | deck_06_Yellow.json | FULL | LEGAL | LEGAL→LEGAL | clean | ✓ | ✓ |
| 7 | deck_07_Green-Yellow.json | FULL | LEGAL | LEGAL→LEGAL | clean | ✓ | ✓ |
| 8 | deck_08_Blue.json | FULL | LEGAL | ILLEGAL→LEGAL | b | ✓ | ✓ |
| 9 | deck_09_Green-Red-Yellow.json | FULL | LEGAL | LEGAL→LEGAL | clean | ✓ | ✓ |
| 10 | deck_10_Green.json | FULL | LEGAL | LEGAL→LEGAL | clean | ✓ | ✓ |
| 11 | deck_11_Blue-Green-Red.json | FULL | LEGAL | LEGAL→LEGAL | clean | ✓ | ✓ |
| 12 | deck_12_Blue-Green-Yellow.json | FULL | ILLEGAL | LEGAL→ILLEGAL | a | ✗ | ✗ |
| 13 | deck_13_Blue-Red-Yellow.json | FULL | LEGAL | LEGAL→LEGAL | clean | ✓ | ✓ |
| 14 | deck_14_Green-Red.json | FULL | LEGAL | ILLEGAL→LEGAL | b | ✓ | ✓ |
| 15 | deck_15_Blue-Green-1.json | PARTIAL | INDETERMINATE | ILLEGAL→INDETERMINATE | c | ✗ | ✗ |
| 16 | deck_16_Red.json | FULL | LEGAL | ILLEGAL→LEGAL | b | ✓ | ✓ |
| 17 | deck_17_Yellow.json | FULL | LEGAL | ILLEGAL→LEGAL | b | ✓ | ✓ |
| 18 | deck_18_Blue-Yellow-1.json | FULL | LEGAL | ILLEGAL→LEGAL | b | ✓ | ✓ |
| 19 | deck_19_Blue-Green-2.json | FULL | LEGAL | ILLEGAL→LEGAL | b | ✓ | ✓ |
| 20 | deck_20_Blue-Red-1.json | FULL | LEGAL | ILLEGAL→LEGAL | b | ✓ | ✓ |
| 21 | deck_21_Blue-Red-2.json | PARTIAL | INDETERMINATE | ILLEGAL→INDETERMINATE | c | ✗ | ✗ |
| 22 | deck_22_Green.json | FULL | LEGAL | ILLEGAL→LEGAL | b | ✓ | ✓ |
| 23 | deck_23_Green-Yellow.json | FULL | LEGAL | ILLEGAL→LEGAL | b | ✓ | ✓ |
| 24 | deck_24_Blue-Yellow-2.json | PARTIAL | INDETERMINATE | ILLEGAL→INDETERMINATE | c | ✗ | ✗ |

## 5. Consistency Test Results

**Passed:** 24/24  
**Failed:** 0/24  

- [PASS] **T01 total_decks == 24** — `inventory count = 24`
- [PASS] **T02 bo1+not_ready partitions** — `18+6 = 24`
- [PASS] **T03 ram_legal+illegal+indeterminate = total** — `18+1+5 = 24`
- [PASS] **T04 construction_legal+illegal+indeterminate = total** — `LEGAL=18 ILLEGAL=1 INDETERMINATE=5 = 24`
- [PASS] **T05 sideboard_states partition** — `0+14+10+0 = 14+10`
- [PASS] **T06 card_resolution partition** — `19+5+0 = 24`
- [PASS] **T07 every ledger row has valid resolution_status** — `status vocabulary check`
- [PASS] **T08 every legend row has verified in {True,False,None}** — `trinary verified check`
- [PASS] **T09 ram_by_colour sum equals sum of verified legend ram_values** — `RAM accounting check`
- [PASS] **T10 verified+unverified+indeterminate = legends count** — `legend accounting check`
- [PASS] **T11 ready implies all checks pass (reconciled)** — `ready = FULL & LEGAL RAM & LEGAL construction & sb_legal`
- [PASS] **T12 INDETERMINATE legend implies RAM INDETERMINATE** — `indeterminate legend => RAM INDETERMINATE`
- [PASS] **T13 no card with copies > 3 in main or sideboard** — `copy-count check (engine MAX_COPIES=3)`
- [PASS] **T14 all 24 decks have 3 legends** — `legend count per deck = [3]`
- [PASS] **T15 all decks have main size 40-50** — `main sizes = [40, 41, 42]`
- [PASS] **T16 no deck has sideboard size > 7** — `sideboard sizes = [0, 1, 2, 3, 4, 5]`
- [PASS] **T17 every engine UNKNOWN_CARD deck has resolution PARTIAL/UNRESOLVED or code-path divergence** — `UNKNOWN_CARD is always explained`
- [PASS] **T18 every ILLEGAL RAM deck has >= 1 ram_issue** — `ILLEGAL => at least one issue`
- [PASS] **T19 every LEGAL RAM deck has 0 ram_issues and no indeterminate legends** — `LEGAL => no issues, no indeterminate legends`
- [PASS] **T20 BO1-ready deck cannot have construction ILLEGAL or INDETERMINATE** — `BO1-ready decks: [1, 2, 4, 6, 7, 8, 9, 10, 11, 13, 14, 16, 17, 18, 19, 20, 22, 23]`
- [PASS] **T21 BO3-ready deck cannot have construction ILLEGAL or INDETERMINATE** — `BO3-ready decks: [1, 2, 4, 6, 7, 8, 9, 10, 11, 13, 14, 16, 17, 18, 19, 20, 22, 23]`
- [PASS] **T22 VERIFIED_NORMALIZED_MATCH does not produce construction-illegal** — `normalized match => not ILLEGAL (engine artifact excluded)`
- [PASS] **T23 UNRESOLVED card => INDETERMINATE unless separate definite violation** — `unresolved card => INDETERMINATE or ILLEGAL (never LEGAL)`
- [PASS] **T24 per-deck flags agree with aggregate lists** — `aggregates derived from per-deck records`

## 6. Genuinely Illegal Decks (Bucket a)

### Deck 12 — deck_12_Blue-Green-Yellow.json

- **Genuine engine violations:** []  
- **Our structural issues:** []  
- **RAM status:** ILLEGAL (independent violation)  
- **Reconciled reasons:** ['RAM_LIMIT violation (independent ILLEGAL)']  
- **Engine messages:** ['Zetatech Berserk needs 4 Green RAM; Legends provide 2']  

## 7. Indeterminate Decks (Bucket c)

### Deck 3 — deck_03_Blue-Green.json

- **Unresolved cards:** ['Jackie Welles - Pour One Out For Me']  
- **RAM status:** INDETERMINATE  
- **Card resolution:** PARTIAL  

### Deck 5 — deck_05_Blue-Yellow.json

- **Unresolved cards:** ['Jackie Welles - Pour One Out For Me']  
- **RAM status:** INDETERMINATE  
- **Card resolution:** PARTIAL  

### Deck 15 — deck_15_Blue-Green-1.json

- **Unresolved cards:** ['Jackie Welles: Pour One Out For Me']  
- **RAM status:** INDETERMINATE  
- **Card resolution:** PARTIAL  

### Deck 21 — deck_21_Blue-Red-2.json

- **Unresolved cards:** ['Jackie Welles: Pour One Out For Me']  
- **RAM status:** INDETERMINATE  
- **Card resolution:** PARTIAL  

### Deck 24 — deck_24_Blue-Yellow-2.json

- **Unresolved cards:** ['Jackie Welles: Pour One Out For Me']  
- **RAM status:** INDETERMINATE  
- **Card resolution:** PARTIAL  

## 8. Engine Artifact Decks (Bucket b)

These decks had engine issues (`UNKNOWN_CARD` and/or `SIDEBOARD_SIZE`) that are documented engine artifacts, not genuine construction defects. `UNKNOWN_CARD`: cards resolved via normalization/alias (engine exact-name lookup is the artifact). `SIDEBOARD_SIZE`: §3.4.4 states sideboard 0-7 all legal (engine `SIDEBOARD_SIZES=(0,7)` is a discrepancy).

- **Deck 8** (deck_08_Blue.json): normalized=['Delamain: Rideshare AI'], alias=[]
- **Deck 14** (deck_14_Green-Red.json): normalized=["Jackie Welles: Mama's Favorite", 'Padre: Man of the Cross', 'V: Streetkid', 'Meredith Stout: Stone Cold Corpo', "Overwatch: Panam's Gift", 'Johnny Silverhand: Never Stop Fighting', 'Pepe Najarro: Working Doubles', 'Satori: Sword of Saburo', "Royce: Don't Call Me Simon"], alias=[]
- **Deck 16** (deck_16_Red.json): normalized=['Adam Smasher: Ender of Legends', 'Dexter DeShawn: Off the Grid', 'V: Streetkid', 'Meredith Stout: Stone Cold Corpo', 'Satori: Sword of Saburo', 'Yorinobu Arasaka: Steel Dragon', 'Johnny Silverhand: Never Stop Fighting'], alias=[]
- **Deck 17** (deck_17_Yellow.json): normalized=['Muamar Reyes: El Capitán', 'River Ward: Detective on the Hunt', 'Rogue Amendiares: Preem Solo', 'Adam Smasher: Metal Over Meat', 'Dexter DeShawn: One Last Chance', 'The Relic: Experimental Biochip', "Caliber: Totentanz's Top Dog", "Caliber: Totentanz's Top Dog", 'Jackie Welles: Ride or Die Choom'], alias=[]
- **Deck 18** (deck_18_Blue-Yellow-1.json): normalized=['River Ward: Detective on the Hunt', 'Rogue Amendiares: Preem Solo', 'V: Corporate Exile', 'Dexter DeShawn: One Last Chance', 'Placide: Voodoo Sentinel', 'Lizzy Wizzy: Delicate Weapon', "Caliber: Totentanz's Top Dog"], alias=[]
- **Deck 19** (deck_19_Blue-Green-2.json): normalized=['Hanako Arasaka: Daughter of the Emperor', "Jackie Welles: Mama's Favorite", 'V: Corporate Exile', "Dying Night: V's Pistol", "Overwatch: Panam's Gift", 'Pepe Najarro: Working Doubles', 'Panam Palmer: Strength Through Family', 'Placide: Voodoo Sentinel', 'Nadia: Fighting Through Grief'], alias=[]
- **Deck 20** (deck_20_Blue-Red-1.json): normalized=['Dexter DeShawn: Off the Grid', 'Judy Álvarez: Braindance Maestro', 'V: Streetkid', 'Meredith Stout: Stone Cold Corpo', 'Yorinobu Arasaka: Steel Dragon', 'Lizzy Wizzy: Delicate Weapon', 'Placide: Voodoo Sentinel', "Royce: Don't Call Me Simon"], alias=[]
- **Deck 22** (deck_22_Green.json): normalized=['Goro Takemura: Hands Unclean', "Jackie Welles: Mama's Favorite", 'Panam Palmer: Nomad Cavalry', "Overwatch: Panam's Gift", 'Pepe Najarro: Working Doubles', 'Saul Bright: Stormrider'], alias=[]
- **Deck 23** (deck_23_Green-Yellow.json): normalized=["Jackie Welles: Mama's Favorite", 'Muamar Reyes: El Capitán', 'River Ward: Detective on the Hunt', 'Saul Bright: Stormrider', 'Nadia: Fighting Through Grief', "Caliber: Totentanz's Top Dog", 'Nadia: Fighting Through Grief'], alias=[]

## 9. BO1/BO3 Readiness (Reconciled)

**BO1 ready (18):** [1, 2, 4, 6, 7, 8, 9, 10, 11, 13, 14, 16, 17, 18, 19, 20, 22, 23]

**BO3 ready (18):** [1, 2, 4, 6, 7, 8, 9, 10, 11, 13, 14, 16, 17, 18, 19, 20, 22, 23]

**Not ready (6):** [3, 5, 12, 15, 21, 24]

## 10. Gate Status

**Gate:** PASS

All 24/24 tests passed. No contradictions remain.
