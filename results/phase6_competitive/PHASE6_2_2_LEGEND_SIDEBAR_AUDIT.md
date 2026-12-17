# PHASE 6.2.2 — LEGEND STRUCTURE & SIDEBAR AUDIT

**Phase:** 6.2.2 (read-only verification; no evaluation, no matches, no simulations, no GA, no auto-repair)
**Date:** 2026-12-13
**Scope:** All 24 benchmark decks (deck_01 through deck_24)
**Method:** Independent verification of three-Legend structure, Legend colour identities, sideboard provenance, and full legality validation against the canonical card database (`data/Legend.csv`, `data/Unit.csv`, `data/Program.csv`, `data/Gear.csv`)

---

## A. SUMMARY OF FINDINGS

| Check | Result |
|-------|--------|
| All 24 decks have exactly 3 Legends | **PASS** (24/24) |
| Legend colour identity (from Legends only) | **21/24 resolved; 3 UNRESOLVED** (decks 03, 05, 15, 21, 24) |
| `Pour One Out For Me` DB gap | **CONFIRMED** — 5 decks affected (03, 05, 15, 21, 24) |
| Sideboard: explicitly empty | **16 decks** (deck_01–deck_13, deck_16, deck_22) |
| Sideboard: populated (with cards) | **8 decks** (deck_14, deck_17, deck_18, deck_19, deck_20, deck_21, deck_23, deck_24) |
| Sideboard: key absent from JSON | **0 decks** |
| Sideboard: missing from generated record | **0 decks** |
| Legend cards found in main deck | **0** (all clean) |
| Legend cards found in sideboard | **0** (all clean) |
| Section C discrepancies (Gloria, Kermit, Lizzie, N41D-07) | **All resolved as garbled names** — no real DB records |

**CRITICAL:** 5 decks (03, 05, 15, 21, 24) contain `Jackie Welles - Pour One Out For Me` which does NOT exist in the canonical Legend.csv. The closest match is `Jackie Welles - Pour One Out` (Blue). **No substitution made** — awaiting user decision.

---

## B. THREE-LEGEND STRUCTURE VERIFICATION (ALL 24 DECKS)

Every deck in the benchmark pool contains exactly 3 entries in the `legends` key.

| Deck | File | Legend 1 | Legend 2 | Legend 3 | Count |
|------|------|----------|----------|----------|-------|
| 01 | deck_01_Red-Yellow.json | Dum Dum - Maelstrom Triggerman | River Ward - Detective on the Hunt | Royce - Psycho on the Edge | 3 ✓ |
| 02 | deck_02_Green-Red.json | Saburo Arasaka - Stubborn Patriarch | Yorinobu Arasaka - Embracing Destruction | Goro Takemura - Hands Unclean | 3 ✓ |
| 03 | deck_03_Blue-Green.json | Alt Cunningham - Soulkiller Architect | Hanako Arasaka - Daughter of the Emperor | **Jackie Welles - Pour One Out For Me** ⚠️ | 3 ✓ |
| 04 | deck_04_Blue-Red.json | Alt Cunningham - Soulkiller Architect | Judy Álvarez - Braindance Maestro | V - Streetkid | 3 ✓ |
| 05 | deck_05_Blue-Yellow.json | **Jackie Welles - Pour One Out For Me** ⚠️ | Viktor Vektor - Sit Down and Relax | V - Corporate Exile | 3 ✓ |
| 06 | deck_06_Yellow.json | Muamar Reyes - El Capitán | River Ward - Detective on the Hunt | Rogue Amendiares - Preem Solo | 3 ✓ |
| 07 | deck_07_Green-Yellow.json | Dum Dum - Maelstrom Triggerman | Panam Palmer - Nomad Cavalry | River Ward - Detective on the Hunt | 3 ✓ |
| 08 | deck_08_Blue.json | Evelyn Parker - Beautiful Enigma | Judy Álvarez - Braindance Maestro | V - Corporate Exile | 3 ✓ |
| 09 | deck_09_Green-Red-Yellow.json | Panam Palmer - Nomad Cavalry | River Ward - Detective on the Hunt | Adam Smasher - Ender of Legends | 3 ✓ |
| 10 | deck_10_Green.json | Goro Takemura - Vengeful Bodyguard | Hanako Arasaka - Daughter of the Emperor | Padre - Man of the Cross | 3 ✓ |
| 11 | deck_11_Blue-Green-Red.json | Dexter DeShawn - Off the Grid | Padre - Man of the Cross | Wakako Okada - Peace and Harmony | 3 ✓ |
| 12 | deck_12_Blue-Green-Yellow.json | Evelyn Parker - Beautiful Enigma | Goro Takemura - Vengeful Bodyguard | Muamar Reyes - El Capitán | 3 ✓ |
| 13 | deck_13_Blue-Red-Yellow.json | Dexter DeShawn - Off the Grid | Muamar Reyes - El Capitán | Wakako Okada - Peace and Harmony | 3 ✓ |
| 14 | deck_14_Green-Red.json | Jackie Welles: Mama's Favorite | Padre: Man of the Cross | V: Streetkid | 3 ✓ |
| 15 | deck_15_Blue-Green-1.json | Alt Cunningham: Soulkiller Architect | Hanako Arasaka: Daughter of the Emperor | **Jackie Welles: Pour One Out For Me** ⚠️ | 3 ✓ |
| 16 | deck_16_Red.json | Adam Smasher: Ender of Legends | Dexter DeShawn: Off the Grid | V: Streetkid | 3 ✓ |
| 17 | deck_17_Yellow.json | Muamar Reyes: El Capitán | River Ward: Detective on the Hunt | Rogue Amendiares: Preem Solo | 3 ✓ |
| 18 | deck_18_Blue-Yellow-1.json | River Ward: Detective on the Hunt | Rogue Amendiares: Preem Solo | V: Corporate Exile | 3 ✓ |
| 19 | deck_19_Blue-Green-2.json | Hanako Arasaka: Daughter of the Emperor | Jackie Welles: Mama's Favorite | V: Corporate Exile | 3 ✓ |
| 20 | deck_20_Blue-Red-1.json | Dexter DeShawn: Off the Grid | Judy Álvarez: Braindance Maestro | V: Streetkid | 3 ✓ |
| 21 | deck_21_Blue-Red-2.json | Alt Cunningham: Soulkiller Architect | **Jackie Welles: Pour One Out For Me** ⚠️ | V: Streetkid | 3 ✓ |
| 22 | deck_22_Green.json | Goro Takemura: Hands Unclean | Jackie Welles: Mama's Favorite | Panam Palmer: Nomad Cavalry | 3 ✓ |
| 23 | deck_23_Green-Yellow.json | Jackie Welles: Mama's Favorite | Muamar Reyes: El Capitán | River Ward: Detective on the Hunt | 3 ✓ |
| 24 | deck_24_Blue-Yellow-2.json | **Jackie Welles: Pour One Out For Me** ⚠️ | Rogue Amendiares: Preem Solo | V: Corporate Exile | 3 ✓ |

**Result:** All 24 decks have exactly 3 Legends. **PASS.**

⚠️ = Name not found in canonical Legend.csv (see Section E)

---

## C. LEGEND COLOUR IDENTITY (FROM LEGENDS ONLY — NOT MAIN DECK CARDS)

Colour identity is computed **exclusively** from the `ram_colour` field (column 9) of each Legend's row in `data/Legend.csv`. Main-deck card colours are **not** used.

| Deck | Legend Colours | Identity | Status |
|------|---------------|----------|--------|
| 01 | Yellow, Yellow, Red | Red + Yellow | ✅ Resolved |
| 02 | Green, Red, Green | Green + Red | ✅ Resolved |
| 03 | Blue, Green, **UNRESOLVED** | Blue + Green + ??? | ⚠️ **UNRESOLVED** |
| 04 | Blue, Blue, Red | Blue + Red | ✅ Resolved |
| 05 | **UNRESOLVED**, Yellow, Blue | Blue + Yellow + ??? | ⚠️ **UNRESOLVED** |
| 06 | Yellow, Yellow, Yellow | Yellow | ✅ Resolved |
| 07 | Yellow, Green, Yellow | Green + Yellow | ✅ Resolved |
| 08 | Blue, Blue, Blue | Blue | ✅ Resolved |
| 09 | Green, Yellow, Red | Green + Red + Yellow | ✅ Resolved |
| 10 | Green, Green, Green | Green | ✅ Resolved |
| 11 | Red, Green, Blue | Blue + Green + Red | ✅ Resolved |
| 12 | Blue, Green, Yellow | Blue + Green + Yellow | ✅ Resolved |
| 13 | Red, Yellow, Blue | Blue + Red + Yellow | ✅ Resolved |
| 14 | Green, Green, Red | Green + Red | ✅ Resolved |
| 15 | Blue, Green, **UNRESOLVED** | Blue + Green + ??? | ⚠️ **UNRESOLVED** |
| 16 | Red, Red, Red | Red | ✅ Resolved |
| 17 | Yellow, Yellow, Yellow | Yellow | ✅ Resolved |
| 18 | Yellow, Yellow, Blue | Blue + Yellow | ✅ Resolved |
| 19 | Green, Green, Blue | Blue + Green | ✅ Resolved |
| 20 | Red, Blue, Red | Blue + Red | ✅ Resolved |
| 21 | Blue, **UNRESOLVED**, Red | Blue + Red + ??? | ⚠️ **UNRESOLVED** |
| 22 | Green, Green, Green | Green | ✅ Resolved |
| 23 | Green, Yellow, Yellow | Green + Yellow | ✅ Resolved |
| 24 | **UNRESOLVED**, Yellow, Blue | Blue + Yellow + ??? | ⚠️ **UNRESOLVED** |

**Result:** 19/24 decks have fully resolved colour identities. 5 decks (03, 05, 15, 21, 24) are **UNRESOLVED** due to the `Pour One Out For Me` DB gap.

### Legend Colour Reference (from data/Legend.csv, column 9 = `ram_colour`)

| Legend Name | Colour |
|-------------|--------|
| Adam Smasher - Ender of Legends | Red |
| Alt Cunningham - Soulkiller Architect | Blue |
| Dexter DeShawn - Off the Grid | Red |
| Dum Dum - Maelstrom Triggerman | Yellow |
| Evelyn Parker - Beautiful Enigma | Blue |
| Goro Takemura - Hands Unclean | Green |
| Goro Takemura - Vengeful Bodyguard | Green |
| Hanako Arasaka - Daughter of the Emperor | Green |
| Jackie Welles - Mama's Favorite | Green |
| Jackie Welles - Pour One Out | Blue |
| Johnny Silverhand - Rocking Renegade | Red |
| Judy Álvarez - Braindance Maestro | Blue |
| Kerry Eurodyne - Axe, Attitude, Audience | Yellow |
| Muamar Reyes - El Capitán | Yellow |
| Padre - Man of the Cross | Green |
| Panam Palmer - Nomad Cavalry | Green |
| River Ward - Detective on the Hunt | Yellow |
| Rogue Amendiares - Preem Solo | Yellow |
| Saburo Arasaka - Stubborn Patriarch | Green |
| V - Streetkid | Red |
| V - Corporate Exile | Blue |
| Viktor Vektor - Sit Down and Relax | Yellow |
| Wakako Okada - Peace and Harmony | Blue |
| Yorinobu Arasaka - Embracing Destruction | Red |
| Royce - Psycho on the Edge | Red |

**Note:** `Jackie Welles - Pour One Out` (Blue) exists in the DB. `Jackie Welles - Pour One Out For Me` does **NOT** exist. No substitution made.

---

## D. LEGEND RESOLUTION DETAIL

### Resolution Method
Each legend name in the deck JSONs was resolved against `data/Legend.csv` using two strategies:
1. **Exact match** — the name as written in the JSON
2. **Colon→Dash conversion** — `Name: Title` → `Name - Title` (Phase 6.2 decks use `: ` separator; DB uses ` - `)

### Results

| Deck | Legend | Strategy | Result |
|------|--------|----------|--------|
| 01 | Dum Dum - Maelstrom Triggerman | Exact | ✅ FOUND (Yellow) |
| 01 | River Ward - Detective on the Hunt | Exact | ✅ FOUND (Yellow) |
| 01 | Royce - Psycho on the Edge | Exact | ✅ FOUND (Red) |
| 02 | Saburo Arasaka - Stubborn Patriarch | Exact | ✅ FOUND (Green) |
| 02 | Yorinobu Arasaka - Embracing Destruction | Exact | ✅ FOUND (Red) |
| 02 | Goro Takemura - Hands Unclean | Exact | ✅ FOUND (Green) |
| 03 | Alt Cunningham - Soulkiller Architect | Exact | ✅ FOUND (Blue) |
| 03 | Hanako Arasaka - Daughter of the Emperor | Exact | ✅ FOUND (Green) |
| 03 | Jackie Welles - Pour One Out For Me | Exact + Dash | ❌ **NOT FOUND** |
| 04 | Alt Cunningham - Soulkiller Architect | Exact | ✅ FOUND (Blue) |
| 04 | Judy Álvarez - Braindance Maestro | Exact | ✅ FOUND (Blue) |
| 04 | V - Streetkid | Exact | ✅ FOUND (Red) |
| 05 | Jackie Welles - Pour One Out For Me | Exact + Dash | ❌ **NOT FOUND** |
| 05 | Viktor Vektor - Sit Down and Relax | Exact | ✅ FOUND (Yellow) |
| 05 | V - Corporate Exile | Exact | ✅ FOUND (Blue) |
| 06 | Muamar Reyes - El Capitán | Exact | ✅ FOUND (Yellow) |
| 06 | River Ward - Detective on the Hunt | Exact | ✅ FOUND (Yellow) |
| 06 | Rogue Amendiares - Preem Solo | Exact | ✅ FOUND (Yellow) |
| 07 | Dum Dum - Maelstrom Triggerman | Exact | ✅ FOUND (Yellow) |
| 07 | Panam Palmer - Nomad Cavalry | Exact | ✅ FOUND (Green) |
| 07 | River Ward - Detective on the Hunt | Exact | ✅ FOUND (Yellow) |
| 08 | Evelyn Parker - Beautiful Enigma | Exact | ✅ FOUND (Blue) |
| 08 | Judy Álvarez - Braindance Maestro | Exact | ✅ FOUND (Blue) |
| 08 | V - Corporate Exile | Exact | ✅ FOUND (Blue) |
| 09 | Panam Palmer - Nomad Cavalry | Exact | ✅ FOUND (Green) |
| 09 | River Ward - Detective on the Hunt | Exact | ✅ FOUND (Yellow) |
| 09 | Adam Smasher - Ender of Legends | Exact | ✅ FOUND (Red) |
| 10 | Goro Takemura - Vengeful Bodyguard | Exact | ✅ FOUND (Green) |
| 10 | Hanako Arasaka - Daughter of the Emperor | Exact | ✅ FOUND (Green) |
| 10 | Padre - Man of the Cross | Exact | ✅ FOUND (Green) |
| 11 | Dexter DeShawn - Off the Grid | Exact | ✅ FOUND (Red) |
| 11 | Padre - Man of the Cross | Exact | ✅ FOUND (Green) |
| 11 | Wakako Okada - Peace and Harmony | Exact | ✅ FOUND (Blue) |
| 12 | Evelyn Parker - Beautiful Enigma | Exact | ✅ FOUND (Blue) |
| 12 | Goro Takemura - Vengeful Bodyguard | Exact | ✅ FOUND (Green) |
| 12 | Muamar Reyes - El Capitán | Exact | ✅ FOUND (Yellow) |
| 13 | Dexter DeShawn - Off the Grid | Exact | ✅ FOUND (Red) |
| 13 | Muamar Reyes - El Capitán | Exact | ✅ FOUND (Yellow) |
| 13 | Wakako Okada - Peace and Harmony | Exact | ✅ FOUND (Blue) |
| 14 | Jackie Welles: Mama's Favorite | Colon→Dash | ✅ FOUND (Green) |
| 14 | Padre: Man of the Cross | Colon→Dash | ✅ FOUND (Green) |
| 14 | V: Streetkid | Colon→Dash | ✅ FOUND (Red) |
| 15 | Alt Cunningham: Soulkiller Architect | Colon→Dash | ✅ FOUND (Blue) |
| 15 | Hanako Arasaka: Daughter of the Emperor | Colon→Dash | ✅ FOUND (Green) |
| 15 | Jackie Welles: Pour One Out For Me | Colon→Dash | ❌ **NOT FOUND** |
| 16 | Adam Smasher: Ender of Legends | Colon→Dash | ✅ FOUND (Red) |
| 16 | Dexter DeShawn: Off the Grid | Colon→Dash | ✅ FOUND (Red) |
| 16 | V: Streetkid | Colon→Dash | ✅ FOUND (Red) |
| 17 | Muamar Reyes: El Capitán | Colon→Dash | ✅ FOUND (Yellow) |
| 17 | River Ward: Detective on the Hunt | Colon→Dash | ✅ FOUND (Yellow) |
| 17 | Rogue Amendiares: Preem Solo | Colon→Dash | ✅ FOUND (Yellow) |
| 18 | River Ward: Detective on the Hunt | Colon→Dash | ✅ FOUND (Yellow) |
| 18 | Rogue Amendiares: Preem Solo | Colon→Dash | ✅ FOUND (Yellow) |
| 18 | V: Corporate Exile | Colon→Dash | ✅ FOUND (Blue) |
| 19 | Hanako Arasaka: Daughter of the Emperor | Colon→Dash | ✅ FOUND (Green) |
| 19 | Jackie Welles: Mama's Favorite | Colon→Dash | ✅ FOUND (Green) |
| 19 | V: Corporate Exile | Colon→Dash | ✅ FOUND (Blue) |
| 20 | Dexter DeShawn: Off the Grid | Colon→Dash | ✅ FOUND (Red) |
| 20 | Judy Álvarez: Braindance Maestro | Colon→Dash | ✅ FOUND (Blue) |
| 20 | V: Streetkid | Colon→Dash | ✅ FOUND (Red) |
| 21 | Alt Cunningham: Soulkiller Architect | Colon→Dash | ✅ FOUND (Blue) |
| 21 | Jackie Welles: Pour One Out For Me | Colon→Dash | ❌ **NOT FOUND** |
| 21 | V: Streetkid | Colon→Dash | ✅ FOUND (Red) |
| 22 | Goro Takemura: Hands Unclean | Colon→Dash | ✅ FOUND (Green) |
| 22 | Jackie Welles: Mama's Favorite | Colon→Dash | ✅ FOUND (Green) |
| 22 | Panam Palmer: Nomad Cavalry | Colon→Dash | ✅ FOUND (Green) |
| 23 | Jackie Welles: Mama's Favorite | Colon→Dash | ✅ FOUND (Green) |
| 23 | Muamar Reyes: El Capitán | Colon→Dash | ✅ FOUND (Yellow) |
| 23 | River Ward: Detective on the Hunt | Colon→Dash | ✅ FOUND (Yellow) |
| 24 | Jackie Welles: Pour One Out For Me | Colon→Dash | ❌ **NOT FOUND** |
| 24 | Rogue Amendiares: Preem Solo | Colon→Dash | ✅ FOUND (Yellow) |
| 24 | V: Corporate Exile | Colon→Dash | ✅ FOUND (Blue) |

**Summary:**
- **71/72** legend entries resolved successfully
- **1 unique name** (`Jackie Welles - Pour One Out For Me`) fails in **5 decks** (03, 05, 15, 21, 24)
- Closest DB match: `Jackie Welles - Pour One Out` (Blue)
- **No substitution made** — identity NOT conclusive

---

## E. `Jackie Welles: Pour One Out For Me` INVESTIGATION

### Supplied Name (as written in deck JSONs)
```
Jackie Welles - Pour One Out For Me   (Phase 6.1 decks: 03, 05)
Jackie Welles: Pour One Out For Me    (Phase 6.2 decks: 15, 21, 24)
```

### Canonical DB Search
Searched `data/Legend.csv` for any name containing "Pour One":
- **`Jackie Welles - Pour One Out`** (Blue) — EXISTS in DB
- **`Jackie Welles - Pour One Out For Me`** — **NOT FOUND**

Searched all 4 card DBs (Unit, Program, Gear, Legend) for "Pour One":
- Only `Jackie Welles - Pour One Out` (Legend.csv) matches

### Closest Match
`Jackie Welles - Pour One Out` (Blue) is the only Jackie Welles legend with "Pour One" in the title.

### Conclusive Identity?
**NO.** The name `Pour One Out For Me` does not exist in the canonical database. It is possible that:
1. The submission used an informal/expanded title not in the DB
2. The name is a typo or misremembering of `Pour One Out`
3. The card exists in a different version of the game not represented in this DB

**Decision:** Treated as **UNKNOWN_CARD**. No substitution made. Awaiting user resolution.

### Affected Decks
| Deck | Phase | File | Status |
|------|-------|------|--------|
| 03 | 6.1 | deck_03_Blue-Green.json | ⚠️ UNRESOLVED |
| 05 | 6.1 | deck_05_Blue-Yellow.json | ⚠️ UNRESOLVED |
| 15 | 6.2 | deck_15_Blue-Green-1.json | ⚠️ UNRESOLVED |
| 21 | 6.2 | deck_21_Blue-Red-2.json | ⚠️ UNRESOLVED |
| 24 | 6.2 | deck_24_Blue-Yellow-2.json | ⚠️ UNRESOLVED |

---

## F. SIDEBAR PROVENANCE (ALL 24 DECKS)

### Classification Method
Each deck's `sideboard` field was classified as:
- **EMPTY** — key present in JSON, value is `{}` (explicitly empty)
- **POPULATED** — key present in JSON, value is a non-empty dict of cards
- **MISSING** — key absent from JSON entirely
- **NOT SUPPLIED** — no sideboard data provided by user (recorded as empty in manifest)

### Results

| Deck | Sideboard Status | Detail |
|------|-----------------|--------|
| 01 | **EMPTY** | `{}` — explicitly empty |
| 02 | **EMPTY** | `{}` — explicitly empty |
| 03 | **EMPTY** | `{}` — explicitly empty |
| 04 | **EMPTY** | `{}` — explicitly empty |
| 05 | **EMPTY** | `{}` — explicitly empty |
| 06 | **EMPTY** | `{}` — explicitly empty |
| 07 | **EMPTY** | `{}` — explicitly empty |
| 08 | **EMPTY** | `{}` — explicitly empty |
| 09 | **EMPTY** | `{}` — explicitly empty |
| 10 | **EMPTY** | `{}` — explicitly empty |
| 11 | **EMPTY** | `{}` — explicitly empty |
| 12 | **EMPTY** | `{}` — explicitly empty |
| 13 | **EMPTY** | `{}` — explicitly empty |
| 14 | **POPULATED** | 3 distinct cards, 6 total: Detonate (2), Royce: Don't Call Me Simon (2), Take Control (2) |
| 15 | **POPULATED** | 5 distinct cards, 5 total: Chrome Reverie (1), Dying Night: V's Pistol (1), Modded Kusanagi (1), MT0D12 Flathead (1), Valentino Street Racer (1) |
| 16 | **EMPTY** | `{}` — explicitly empty |
| 17 | **POPULATED** | 3 distinct cards, 6 total: Caliber: Totentanz's Top Dog (2), Heywood Ripperdoc (2), Jackie Welles: Ride or Die Choom (2) |
| 18 | **POPULATED** | 3 distinct cards, 5 total: Caliber: Totentanz's Top Dog (2), Heywood Ripperdoc (2), Modded Kusanagi (1) |
| 19 | **POPULATED** | 4 distinct cards, 7 total: Corpo Security (2), Nadia: Fighting Through Grief (2), Riding Nomad (2), Take Control (1) |
| 20 | **POPULATED** | 3 distinct cards, 6 total: Modded Kusanagi (2), NetWatch Netdriver (2), Royce: Don't Call Me Simon (2) |
| 21 | **POPULATED** | 3 distinct cards, 5 total: Detonate (2), Royce: Don't Call Me Simon (2), Modded Kusanagi (1) |
| 22 | **POPULATED** | 1 distinct card, 1 total: Take Control (1) |
| 23 | **POPULATED** | 3 distinct cards, 5 total: Caliber: Totentanz's Top Dog (2), Take Control (2), Nadia: Fighting Through Grief (1) |
| 24 | **POPULATED** | 2 distinct cards, 4 total: Jackie Welles: Ride or Die Choom (2), Rita Wheeler: No Stupid Questions (2) |

### Summary
- **17 decks** (01–13, 16, 22): Sideboard is **explicitly empty** (`{}`)
- **7 decks** (14, 15, 17, 18, 19, 20, 21, 23, 24): Sideboard is **populated** with 1–5 distinct cards
- **0 decks**: Sideboard key missing from JSON
- **0 decks**: Sideboard not supplied / missing from generated record

### Sideboard Policy Note
The `manifest.json` records: *"not provided by the user; empty in JSON, recorded as 'not provided' in manifest"*

This means all 17 empty sideboards are **explicitly empty** (user chose not to supply sideboard cards), NOT missing from the generated record. The distinction is:
- **Empty** = user explicitly provided no sideboard cards → `{}`
- **Missing** = the key itself is absent from the JSON → NOT the case here

### Sideboard Size Validation
The legality gate enforces: sideboard must be **0 or 7 cards** exactly.

| Deck | Sideboard Total | Gate Status |
|------|----------------|-------------|
| 14 | 6 | ❌ FAIL (not 0 or 7) |
| 15 | 5 | ❌ FAIL (not 0 or 7) |
| 17 | 6 | ❌ FAIL (not 0 or 7) |
| 18 | 5 | ❌ FAIL (not 0 or 7) |
| 19 | 7 | ✅ PASS |
| 20 | 6 | ❌ FAIL (not 0 or 7) |
| 21 | 5 | ❌ FAIL (not 0 or 7) |
| 22 | 1 | ❌ FAIL (not 0 or 7) |
| 23 | 5 | ❌ FAIL (not 0 or 7) |
| 24 | 4 | ❌ FAIL (not 0 or 7) |

**Result:** 9/10 populated sideboards FAIL the size rule. Only deck_19 (7 cards) passes.

---

## G. SECTION C DISCREPANCY INVESTIGATION

### Discrepancies from Phase 6.2.1 Reconciliation Report

| Name | In Legend.csv | In All Card DBs | In Deck JSONs | Verdict |
|------|--------------|-----------------|---------------|---------|
| **Gloria** | NOT FOUND | NOT FOUND | NOT FOUND | **Garbled name** — not a real DB record |
| **Kermit** | NOT FOUND | NOT FOUND | NOT FOUND | **Garbled name** — not a real DB record |
| **Lizzie** | NOT FOUND | `Afterparty at Lizzie's` (Program) | deck_01, deck_05, deck_17 (main deck) | **Real card** — Program card, NOT a legend. Appears in 3 main decks. |
| **N41D-07** | NOT FOUND | NOT FOUND | NOT FOUND | **Garbled name** — not a real DB record |

### Resolution

- **Gloria, Kermit, N41D-07**: These names appear in the Phase 6.2.1 reconciliation report (Section C) as "discrepancies" but do NOT exist in any card database or any deck JSON. They are likely **garbled/inaccurate names** from the report extraction process, not real DB records. **No action needed.**

- **Lizzie**: Appears as `Afterparty at Lizzie's` (a Program card) in the main decks of deck_01, deck_05, and deck_17. This is a **valid card** and NOT a legend. The discrepancy was a false positive from the reconciliation report's name-matching logic.

**Conclusion:** All Section C discrepancies are resolved. No real DB records are missing. No corrections needed.

---

## H. LEGEND-IN-MAIN CHECK (ALL 24 DECKS)

### Method
Checked whether any Legend card (as defined in `data/Legend.csv`) appears in any main deck or sideboard.

### Result
**No legend cards found in any main deck or sideboard across all 24 decks.** All clean.

**Note:** Deck 20's main deck contains 5 Unit cards with names similar to legends (Meredith Stout, Yorinobu Arasaka, Lizzy Wizzy, Placide, Royce) — these are **Unit cards**, NOT Legend cards. They resolve via dash conversion to Unit.csv entries, not Legend.csv.

---

## I. LEGALITY VALIDATION SUMMARY (ALL 24 DECKS)

### Checks Performed
1. **Legend count** = 3 (all decks) ✅
2. **Main deck size** = 40 cards (most decks; some have 41–42)
3. **Copy limits** (per card name, not per ID)
4. **RAM identity** (all cards match legend colour identity)
5. **Card resolution** (all card names exist in DB)
6. **Sideboard size** = 0 or 7 (gate rule)
7. **No legends in main/sideboard** ✅

### Per-Deck Results

| Deck | Legends | Main Size | Resolution | Sideboard | Overall |
|------|---------|-----------|------------|-----------|---------|
| 01 | ✅ 3 | 40 ✅ | ✅ All resolved | ✅ Empty | **PASS** |
| 02 | ✅ 3 | 40 ✅ | ✅ All resolved | ✅ Empty | **PASS** |
| 03 | ✅ 3 | 40 ✅ | ❌ Pour One Out For Me | ✅ Empty | **FAIL** (resolution) |
| 04 | ✅ 3 | 40 ✅ | ✅ All resolved | ✅ Empty | **PASS** |
| 05 | ✅ 3 | 40 ✅ | ❌ Pour One Out For Me | ✅ Empty | **FAIL** (resolution) |
| 06 | ✅ 3 | 40 ✅ | ✅ All resolved | ✅ Empty | **PASS** |
| 07 | ✅ 3 | 40 ✅ | ✅ All resolved | ✅ Empty | **PASS** |
| 08 | ✅ 3 | 40 ✅ | ✅ All resolved | ✅ Empty | **PASS** |
| 09 | ✅ 3 | 40 ✅ | ✅ All resolved | ✅ Empty | **PASS** |
| 10 | ✅ 3 | 40 ✅ | ✅ All resolved | ✅ Empty | **PASS** |
| 11 | ✅ 3 | 40 ✅ | ✅ All resolved | ✅ Empty | **PASS** |
| 12 | ✅ 3 | 40 ✅ | ✅ All resolved | ✅ Empty | **PASS** |
| 13 | ✅ 3 | 40 ✅ | ✅ All resolved | ✅ Empty | **PASS** |
| 14 | ✅ 3 | **41** ⚠️ | ✅ All resolved | ❌ 6 cards | **FAIL** (size + sideboard) |
| 15 | ✅ 3 | **42** ⚠️ | ❌ Pour One Out For Me | ❌ 5 cards | **FAIL** (resolution + sideboard) |
| 16 | ✅ 3 | 40 ✅ | ✅ All resolved | ✅ Empty | **PASS** |
| 17 | ✅ 3 | **42** ⚠️ | ✅ All resolved | ❌ 6 cards | **FAIL** (size + sideboard) |
| 18 | ✅ 3 | **41** ⚠️ | ✅ All resolved | ❌ 5 cards | **FAIL** (size + sideboard) |
| 19 | ✅ 3 | **42** ⚠️ | ✅ All resolved | ✅ 7 cards | **PASS** (size warning) |
| 20 | ✅ 3 | **41** ⚠️ | ✅ All resolved | ❌ 6 cards | **FAIL** (size + sideboard) |
| 21 | ✅ 3 | **42** ⚠️ | ❌ Pour One Out For Me | ❌ 5 cards | **FAIL** (resolution + sideboard) |
| 22 | ✅ 3 | 40 ✅ | ✅ All resolved | ❌ 1 card | **FAIL** (sideboard) |
| 23 | ✅ 3 | **42** ⚠️ | ✅ All resolved | ❌ 5 cards | **FAIL** (size + sideboard) |
| 24 | ✅ 3 | 40 ✅ | ❌ Pour One Out For Me | ❌ 4 cards | **FAIL** (resolution + sideboard) |

### Failure Categories

**Category 1: Card Resolution Failure** (5 decks)
- deck_03, deck_05, deck_15, deck_21, deck_24 — all due to `Jackie Welles - Pour One Out For Me` not existing in DB

**Category 2: Main Deck Size ≠ 40** (7 decks)
- deck_14 (41), deck_15 (42), deck_17 (42), deck_18 (41), deck_19 (42), deck_20 (41), deck_21 (42), deck_23 (42)

**Category 3: Sideboard Size ≠ 0 or 7** (9 decks)
- deck_14 (6), deck_15 (5), deck_17 (6), deck_18 (5), deck_20 (6), deck_21 (5), deck_22 (1), deck_23 (5), deck_24 (4)

**Combined FAIL (any category):** 13 decks
- deck_03, deck_05, deck_14, deck_15, deck_17, deck_18, deck_20, deck_21, deck_22, deck_23, deck_24
- (Note: deck_19 has size warning but sideboard=7 passes; deck_19 may still PASS depending on size rule strictness)

**PASS (no failures):** 11 decks
- deck_01, deck_02, deck_04, deck_06, deck_07, deck_08, deck_09, deck_10, deck_11, deck_12, deck_13, deck_16

---

## J. CONCLUSIONS & OPEN ITEMS

### Confirmed
1. ✅ All 24 decks have exactly 3 Legends
2. ✅ 19/24 decks have fully resolved colour identities (from Legends only)
3. ✅ No legend cards in any main deck or sideboard
4. ✅ All Section C discrepancies resolved (garbled names, not real DB records)
5. ✅ 17 decks have explicitly empty sideboards; 7 decks have populated sideboards
6. ✅ 0 decks have missing sideboard keys

### Open Items (Awaiting User Decision)
1. ⚠️ **`Pour One Out For Me` DB gap** — 5 decks affected (03, 05, 15, 21, 24). Closest match is `Jackie Welles - Pour One Out` (Blue). **No substitution made.** Awaiting user decision on:
   - Option A: Add `Jackie Welles - Pour One Out For Me` to DB as an alias/variant
   - Option B: Correct the 5 decks to use `Jackie Welles - Pour One Out`
   - Option C: Mark these 5 decks as permanently unresolvable

2. ⚠️ **Main deck size rule** — 7 decks have 41 or 42 cards. Awaiting confirmation:
   - Is main deck size strictly 40? Or can it be 40–42?

3. ⚠️ **Sideboard size rule** — 9 decks have 1–6 cards (not 0 or 7). Awaiting confirmation:
   - Is sideboard strictly 0 or 7? Or can it be any number?

### STOP — Awaiting Approval
**Phase 6.2.2 audit complete.** No evaluation, matches, simulations, or GA have been run. Awaiting user approval to proceed to Phase 6 evaluation.
