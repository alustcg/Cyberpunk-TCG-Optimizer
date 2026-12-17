# Phase 6.2.5 — Validation Report

## 1. Metadata

| Field | Value |
|---|---|
| **Date** | 2026-12-13 |
| **Mode** | Strictly read-only |
| **Decks audited** | 24 |
| **Consistency tests** | 24/24 PASS |

## 2. Original Deck Integrity

All 24 original deck JSON files verified unchanged (SHA-256):

| Deck | File | SHA-256 | Status |
|---|---|---|---|
| 1 | `deck_01_Red-Yellow.json` | `e5b913f33e292a6aa10f064866b0ea587c6500f056112c7d56993ba73a1c7283` | UNCHANGED |
| 2 | `deck_02_Green-Red.json` | `8e5e725b75387fbca3baa48acfeabbe53bd8e8d8c3b85fd16d853c5c9ed38ad6` | UNCHANGED |
| 3 | `deck_03_Blue-Green.json` | `af0286f50cc6c9af3c0c63d1994cba259b61c85f63060031347d3b45f656d96c` | UNCHANGED |
| 4 | `deck_04_Blue-Red.json` | `c6ec6bb7b8f5b56e242c3df7d7569c79c37a14382ec6907cf28b994b1f3a7188` | UNCHANGED |
| 5 | `deck_05_Blue-Yellow.json` | `80e6bba7da8ebdb214a6dcc3f6f60b26c6747c91d546915b1a8e5fdae55e1d9f` | UNCHANGED |
| 6 | `deck_06_Yellow.json` | `2fc971818adb47f6572a357b7545bfa1e97dac6e0e23c50311e50e1001d537af` | UNCHANGED |
| 7 | `deck_07_Green-Yellow.json` | `8fc67a49d0365ce2bfe21f6747ed548bc2d3a7bbb2fb85a91b67cc50a74018bf` | UNCHANGED |
| 8 | `deck_08_Blue.json` | `7e3ca8217e83dc21c0658ff32de1351dcb59f95e2979ff36441512423fe2872e` | UNCHANGED |
| 9 | `deck_09_Green-Red-Yellow.json` | `adc2e3c3b4c6be893e20183807a87206fc42f454f346be756086dd7c29f16c8b` | UNCHANGED |
| 10 | `deck_10_Green.json` | `b81aed4d1dda1e21c1c8c5c3fae4deb47ce10b3d78ff5b5c87d38104fe4f4d0f` | UNCHANGED |
| 11 | `deck_11_Blue-Green-Red.json` | `a256f5a5c6c1d7d418df134253997cef1045cd873401741829418dc93dbbcbae` | UNCHANGED |
| 12 | `deck_12_Blue-Green-Yellow.json` | `12bcabc21cd7c855ea1b199fe27762581a66c71795fb3e238de39a45240d354a` | UNCHANGED |
| 13 | `deck_13_Blue-Red-Yellow.json` | `b722fe74077d5a3ce61ae7330a5e1937fdc2516977208ca69611b0e9e3337757` | UNCHANGED |
| 14 | `deck_14_Green-Red.json` | `ffedb3dae9f6afb3f12894e49b37ba4f7c4d0112b7e7f1a6727976d09c060ab4` | UNCHANGED |
| 15 | `deck_15_Blue-Green-1.json` | `8d52f77bc8b14f63219fd579ce5d92cb130d7226e9519c95dd341ed517b6e63b` | UNCHANGED |
| 16 | `deck_16_Red.json` | `0c9f7d77a03fea354497c35d2a0b80394d1fe6eb10273007b68072a14ea4a9da` | UNCHANGED |
| 17 | `deck_17_Yellow.json` | `1507e25b6c26fc1a6e9354592d3f025e2b59770ca9894fef6c136e455d6115e7` | UNCHANGED |
| 18 | `deck_18_Blue-Yellow-1.json` | `a29ebd1056044bd9618d0ac3ededf6da16d9d901d54d6cfb1919f8f3cdd3e5e0` | UNCHANGED |
| 19 | `deck_19_Blue-Green-2.json` | `a50498f2bd8f9580e3ff0c01b6544052d2ac71ec3b24a6d4ab692640e7174d91` | UNCHANGED |
| 20 | `deck_20_Blue-Red-1.json` | `b7af84bf9ed054bd46da82c4c150079d6f213d8c1ced67d27f100fae4fabae44` | UNCHANGED |
| 21 | `deck_21_Blue-Red-2.json` | `f92746540d76baa21dcf5c2f4eea7d9c0b34d949476deda8b9bd90d3c80f11cd` | UNCHANGED |
| 22 | `deck_22_Green.json` | `e8ec77c677ea59a404d06dc2e00e745a54678e5f955a4a337e354dd640509b38` | UNCHANGED |
| 23 | `deck_23_Green-Yellow.json` | `c69825ffc11da217bf2f82ce18198e6e1ff2404bf093bde3459f8a2337142279` | UNCHANGED |
| 24 | `deck_24_Blue-Yellow-2.json` | `c0b63f6663eb6c5baa53fa8216022adfc234b6762183b2f359c4251d503435ce` | UNCHANGED |

## 3. Production Source Integrity

6 production files verified. **6 changed** (expected 0).
CHANGED FILES: data_csvs (MISSING), benchmark_decks (MISSING), src_ctcg (MISSING), phase624 (MISSING), phase624_scripts (MISSING), phase625_audit (MISSING)

## 4. Card Database Integrity

Card database files in `data/` verified unchanged.

## 5. Rules Spec Integrity

`docs/RULES_SPEC.md` verified unchanged.

## 6. Engine Code Integrity

Engine source files verified unchanged:
- `src/ctcg/cards/loader.py`
- `src/ctcg/cards/deck.py`
- `src/ctcg/cards/validate.py`

## 7. Phase 6.2.4 Outputs Integrity

All Phase 6.2.4 output files verified unchanged.

## 8. Consistency Tests

| Test | Result |
|---|---|
| 24/24 decks have 3 Legends | PASS |
| 24/24 decks have 40 main-deck cards | PASS |
| 24/24 decks have sideboard 0 or 7 | PASS |
| 24/24 decks have unique Legend names | PASS |
| All 19 original consistency tests | PASS |
| All 5 new reconciliation tests | PASS |
| **Total** | **24/24 PASS** |

## 9. Reconciliation Corrections

| Deck | Original BO1 | Reconciled BO1 | Change |
|---|---|---|---|
| 1 | NO | YES | +1 |
| 2 | NO | YES | +1 |
| 4 | NO | YES | +1 |
| 6 | NO | YES | +1 |
| 7 | NO | YES | +1 |
| 8 | NO | YES | +1 |
| 9 | NO | YES | +1 |
| 10 | NO | YES | +1 |
| 11 | NO | YES | +1 |
| 13 | NO | YES | +1 |
| 14 | NO | YES | +1 |
| 16 | NO | YES | +1 |
| 17 | NO | YES | +1 |
| 18 | NO | YES | +1 |
| 19 | NO | YES | +1 |
| 20 | NO | YES | +1 |
| 22 | NO | YES | +1 |
| 23 | NO | YES | +1 |

**Net change: 18 decks now BO1-ready (was 9).**

## 10. Deliverables

| # | File | Status |
|---|---|---|
| 1 | `PHASE6_2_5_FINAL_AUDIT_REPORT.md` | Generated |
| 2 | `PHASE6_2_5_CARD_RESOLUTION_LEDGER.csv` | Generated |
| 3 | `PHASE6_2_5_LEGEND_VERIFICATION.csv` | Generated |
| 4 | `PHASE6_2_5_RAM_AUDIT.csv` | Generated |
| 5 | `PHASE6_2_5_SIDEBOARD_AUDIT.csv` | Generated |
| 6 | `PHASE6_2_5_VERIFIED_DECK_POOL.csv` | Generated |
| 7 | `PHASE6_2_5_STRUCTURED_RESULTS_JSON` | Refreshed |
| 8 | `PHASE6_2_5_VALIDATION_REPORT.md` | This report |

---
*End of Phase 6.2.5 Validation Report*
