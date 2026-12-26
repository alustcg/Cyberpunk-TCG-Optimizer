# Unresolved items & caveats — benchmark_v1 (G2)

Authored 2026-12-25. Each item below is open at the end of G2. Nothing here was
resolved by G2 authoring; no simulations, tests, or runs were performed.

## U1 — Shared seed 1,010,010 has zero spec/repo provenance (user-authorised only)

- `1,010,010` does not appear in any spec file (`s15_spec12`, `s15_e3lock`,
  `s15_510msg`), in `paired_report.py`, `tournament.py`, `optimiser.py`, or any
  other source file in either worktree (verified by exhaustive grep at G2 time).
- It is **user-authorised only**. It is NOT a spec-locked constant, NOT the E3
  band (1,000,000 + 10,000*p + 1,000*o + 10*m), NOT the SideboardPlanner band
  (9,000,000+), NOT `BASE_SEED` (20261213), and NOT the learning band
  (BASE_SEED + 20000).
- **Action for G3:** if a run is to use 1,010,010, the approval must explicitly
  state its purpose and scope (e.g. "shared seed for experiment X across both
  revisions"). Do not assume it applies to E0/E2/E3/E4/E5b.
- **Collision caveat (verified):** 1,010,010 **IS** of the form
  `1,000,000 + 10,000*p + 1,000*o + 10*m` — it is exactly the E3 slot
  **(p=1, o=0, m=1)** (pairing (0,2) = pool_01 vs pool_04, orientation 0, match
  index 1; verified arithmetically: 1,000,000 + 10,000 + 0 + 10 = 1,010,010).
  If 1,010,010 is used as a `play_match` seed for the same agent/policy
  combination as E3, it will reproduce **exactly the same game** as that E3
  slot. G3 must either (a) scope 1,010,010 to a context that does not overlap
  the E3 schedule, or (b) accept the overlap as intended. Do not silently
  assume separation.

## U2 — `data/pools/eor2026_chicago/` is HEAD-only

- `data/pools/eor2026_chicago/{manifest.json, reference_suite_v1.json}` exists
  only at HEAD (`47fdd4ea`). The base worktree `C:/source/CPTCG-a632c62` does
  not ship these files (they arrived after `a632c62`).
- **Impact:** E5a (champion-vs-Chicago overlap) inputs are physically HEAD-only.
  At base, the same files can be copied read-only from the HEAD worktree to
  compute the base-champion overlap — record the copy provenance in the run log.
- `competitive_holdout_v1` is empty by construction at both revisions — no
  genuine independent holdout exists. Do not frame E5a overlap as holdout
  performance.

## U3 — E1-A is a protocol re-execution, not a bit-identical reproduction

- Phase 5 (2026-12-12 21:31Z) predates `a632c62` (2026-12-17) and
  `47fdd4ea` (2026-12-25). Phase 5's code state is not in the repo's history
  and is not one of the two revisions.
- Therefore, E1-A at either revision is a **re-execution of the Phase 5 protocol**
  (same command, same flags), not a reproduction of Phase 5's results. Phase 5
  numbers (4,724.5 s, 54.9k games, 11.6 games/s @ 20 workers) are a throughput
  anchor only, not a comparable baseline.
- The Phase 5 command did NOT include `--seed-decks`, `--benchmark-decks`, or
  `--no-paired-report`. Whether the Phase 5 code state had a paired-report flag
  is unknown. The paired report may or may not have run at Phase 5's finish —
  this is an unknown that cannot be resolved without the Phase 5 code.
- **Non-claim:** do not report E1-A results as "reproducing Phase 5".

## U4 — `paired_report.py` differs between revisions as a full file

- `paired_report.py` is present in both revisions but the files are not
  byte-identical (revision drift, expected). The critical regions (constants
  L30–34, `_table_policy` L78–80, `_round_seed` L51–53, `_deck_pair` L42–48,
  `run_paired_report` L147–149) were verified identical in this region at G2
  time, but the **full file** differs.
- The G2 authoring pass reverted a nine-line E2 comment block from
  `paired_report.py` in the main worktree (authorised revert). After that revert,
  the main worktree file matches HEAD. The base worktree file is unchanged.
- **Caveat:** do not claim whole-file byte-identity of `paired_report.py`
  between the revisions.

## U5 — E3 seed formula is spec-locked but derived from a flat-index reading

- The locked spec's E3 seed formula is `1,000,000 + 10,000*p + 1,000*o + 10*m`
  with p=0..35 (flat pair ordinal), o=0/1, m=0..9. Actual max = 1,351,090.
- The spec's range annotation prints `[1,000,000 .. 1,359,090]`, which is
  inconsistent with the formula's actual max of 1,351,090. The "actual maximum
  1,351,090" is the locked figure; use it.
- The tournament CLI's per-pair seed formula (`seed + 1000*(i*n+j)`,
  `tournament.py` L150 HEAD / L140 base) is a **different** formula. E3 does
  NOT use the tournament CLI's `--seed` flag; it uses the spec-locked formula
  directly as the `seed` argument to `play_match`. The two formulas produce
  different seed values for the same logical (pair, game) slot. This is by
  design (the spec-locked formula is the canonical one) but is a discrepancy
  between the CLI's internal formula and the E3 spec that should not be
  conflated.

## U6 — E2's 10th opponent is revision-specific

- Under the primary E2 command, the opponent set is 9 shared pool decks + 1
  random fill (drawn from the revision's card DB). The random fill deck is
  **revision-specific** (DBs differ).
- Per-deck fitness in `gen_001.json` is the mean over all 10 opponents. The
  shared-9 subset is **not separately persisted** by the CLI. A driver-variant
  (E2-D) can call `optimiser.play(pop9, pool9, 3, seed)` directly to record
  per-deck × per-shared-opponent points without source changes — this variant
  is not yet approved.
- **Within-revision claims only** for E2 per-deck scores.

## U7 — base worktree has no `results/benchmark_v1/`

- G2 writes are scoped to the main worktree. The base worktree
  `C:/source/CPTCG-a632c62` does not contain `results/benchmark_v1/`.
- For E2 base execution, `shared_pool.json` must be either:
  - copied into the base worktree byte-identical (SHA-256 verified against
    `manifest.json` before the run), or
  - referenced by absolute path from the main worktree (read-only).
- Do not modify either worktree's `source/` or `data/` to accommodate this.

## U8 — E0 completion definition under drawn games (needs G3 clarification)

- The anchor self-match (deck_01 vs deck_01, one BO3) is the identical-deck
  edge case. It is included in the 17-BO3 E0 count and carries no comparative
  weight (both seats are the same deck).
- **Ambiguity:** a BO3 can end without either side reaching 2 game wins if
  games are drawn (a drawn game scores for neither side; after 3 games the
  match can end 1-1, 1-0, or 0-0). E0's completion definition requires "≥ 2
  decisive games and a match winner is produced". A 1-1-after-3-games match
  has 2 decisive games but no match winner (draw, 0.5 points each per the
  E3 aggregation rule). Whether such a match satisfies the completion
  definition — or fails E0 and aborts G5 — is **not resolved** and must be
  clarified at G3 approval before E0 is run.

## U9 — CONFIG.md holdout note vs. current code trigger

- `CONFIG.md` states holdout-every 5 → "holdout evaluated at generations
  5,10,15,20,25,30". The current code's trigger is
  `gen == 1 or gen % holdout_every == 0 or gen == generations`, which also
  fires at gen 1. `gen_001.json` confirms holdout did fire at gen 1
  (`"holdout": 0.5104`).
- The Phase 5 code state is unknown (see U3), so whether gen-1 holdout was
  part of Phase 5's protocol is unresolved.

## U10 — No `outputs/e5b_base/` by design

- E5b is HEAD-only (abdw agent does not exist at base). There is no
  `outputs/e5b_base/` directory and no base run of E5b. This is intentional,
  not an omission. The E0–E5 matrix row for E5b is marked "head only".

## U11 — E5a output location

- E5a has no dedicated output directory in the G2 layout (`outputs/e5a_*` does
  not exist). The overlap matrix artifact should be written to an output
  directory chosen at G3 execution (suggested: `outputs/e5a/` under
  `results/benchmark_v1/`, or alongside the champion artifact it references).
  Record the location in the run log.
