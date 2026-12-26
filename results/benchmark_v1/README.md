# benchmark_v1 — G2 infrastructure & documentation

Authored 2026-12-25. This directory is the complete G2 deliverable: benchmark
infrastructure (shared deck pool, manifest, seed map, experiment specs, driver stubs,
output stubs, conventions) for the Stage 1.5 controlled comparison between the two
code revisions. **G2 is authoring only — no simulations, tests, training, timing runs,
or benchmark executions were performed, and none of the driver stubs are approved or
executable as-is.**

## Revisions under comparison

| Role | Commit | Worktree |
|------|--------|----------|
| HEAD | `47fdd4ea3463393f3c14a6c9bca8631135959da9` (main) | `C:/source/CyberpunkTCGOptimizer` |
| base | `a632c6232f93fab0b3bef9842f13a3c942c06489` (detached) | `C:/source/CPTCG-a632c62` |

## File map

| Path | Purpose |
|------|---------|
| `shared_pool.json` | Shared 9-deck pool (JSON array), loadable via `ctcg.cards.deckio.load_decks`; per-deck `source_file` + `source_sha256` provenance keys (ignored by the loader). |
| `manifest.json` | Deck provenance table (9 decks, SHA-256, byte-identical across both worktrees), revision pins, revision-relevant differences, output layout. |
| `seed_map.md` | Every verified seed formula at both revisions (tournament, optimiser, paired report, SideboardPlanner), the spec-locked E3 band (max 1,351,090), the user-authorised shared seed 1,010,010, and a seed-band summary. |
| `specs/E0.md` | E0: determinism anchor (E3 driver, single pairing set, matches=1; 17 BO3 per revision; anchor deck pool_01/deck_01). |
| `specs/E2.md` | E2: seeded 9-deck pool optimiser protocol (population=9, 1 generation, paired report on) at both revisions; **510/528 discrepancy note**. |
| `specs/E3.md` | E3: 720-BO3 full-pool pairwise matrix at both revisions. |
| `specs/E4.md` | E4: paired sideboard report (66 BO1 mechanics, `BASE_SEED` 20261213). |
| `specs/E5.md` | E5a: static champion-vs-Chicago-pool overlap (HEAD-only inputs, zero compute) + E5b: `abdw` agent round-robin (HEAD-only). |
| `specs/E6.md` | E6: sideboard-policy separation + leave-one-deck-out (LODO) table quality, 12-deck HEAD-only pool, BO1; arms X (C0 `NoSideboard`), C1_F (`TableSideboard`/T_full), C1_L (`TableSideboard`/T_lodo(k)) at shared seeds; `FastSideboard` equivalence gate only. **Spec-only — G3-gated, execution not authorised.** |
| `drivers/` | Driver stubs (e0, e2, e3, e5b, e6) — all throwing, not approved or executable as-is; `e6.ps1` is spec-only / G3-gated (throws `E6 not yet implemented — see specs/E6.md`); logging + watchdog conventions per `conventions.md`. |
| `outputs/{e0,e2,e3,e4}_{base,head}/`, `outputs/e5b_head/` | Output stubs (empty directories). No `outputs/e5b_base` — E5b is HEAD-only. |
| `conventions.md` | Logging, output naming, and watchdog conventions for G3 execution. |
| `unresolved.md` | Explicit list of unresolved items and caveats. |

## The 510 / 528 figures (E2 resolution)

- **510** = the historical evaluation-only subtotal, carried forward in all existing
  references: **462 BO3** (270 GA evaluation + 16 holdout + 32 champion-finish +
  144 initial-finish) **+ 48 paired-evaluation BO1** (24 paired rounds = 6 pairings ×
  4 matches, each round played under both policies: 24 × 2 = 48 evaluation games).
- **528** = the corrected full E2 total: 462 BO3 + **66 BO1** (48 evaluation +
  18 table-learning).
- The extra **18 BO1** are the 3 learning matches played per pairing by
  `_table_policy()` inside `_sampled_report()` (`paired_report.py` L78-83; 6 pairings
  × 3 = 18). They are excluded from the historical 510 subtotal (evidence:
  `s15_510msg.txt` line 79) and included in the corrected 528 total.
- All pre-existing 510 references are preserved as historical; 528 is documented
  as the corrected total where E2 is discussed (see `specs/E2.md`).

## Key constraints carried into G3 (do not violate)

1. E3 stays at **720 BO3**; spec-locked seed formula `1,000,000 + 10,000*p + 1,000*o + 10*m`,
   actual maximum **1,351,090**.
2. Shared seed **1,010,010** is **user-authorised only** — zero spec/repo provenance
   (see `unresolved.md`).
3. **E5b** (`abdw`) is **HEAD-only** (`ABDWAgent`, spec `abdw[:depth[:n_det[:max_cands]]]`,
   defaults depth=2, n_det=2, max_cands=60; hard gate `abdw:1:2:60` ≡ `greedy` for same
   seed). base has no `abdw.py` — no E5b run at base, no `outputs/e5b_base`.
4. E5b probe seeds (SideboardPlanner `9,000,000` band) must not be conflated with the
   E3 `1,000,000` band (see `seed_map.md` §6).
5. No simulations, tests, or timing runs are part of G2.

## Verification performed (G2, read-only)

- 9 source deck files SHA-256 verified byte-identical across both worktrees (hashes in
  `manifest.json` / `shared_pool.json`).
- `shared_pool.json` load-checked with `ctcg.cards.deckio.load_decks` (Python 3.15.3):
  9 decks, names `pool_01…pool_13`, 40-card mains, 0 sideboard. This is a loader
  self-test, not a benchmark run.
- All seed formulas verified by direct inspection (file:line) in both worktrees.
- `paired_report.py` nine-line E2 comment block revert (authorised) confirmed: file
  matches HEAD; git status clean except pre-existing untracked `data/coverage/last_run.xml`.
