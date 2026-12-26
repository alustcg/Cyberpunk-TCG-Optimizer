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

## U12 — Dangling `R1` / `DR-3` references in `specs/E6.md`

- `specs/E6.md` references an item **"R1"** and deferred decision **"DR-3"** in
  two places: §12 item 2 ("**BO3** (DR-3) — R1-dependent", L253) and the §1
  scope text (L24, which defers BO3 under the same decision label). Neither
  **R1** nor **DR-3** is defined anywhere in `specs/E6.md`, `unresolved.md`,
  `seed_map.md`, `conventions.md`, or any other `results/benchmark_v1` file
  (verified by grep at this authoring pass).
- **What we know by cross-reference:** the project brief's BO3 sideboarding
  requirement is §10.3 (`docs/reference/..._BRIEF.md` L1020-1028), and the
  E7 work (this pass) is the state-aware BO3 harness. Its **non-identity v2
  increment is split** (E7.md §11): **v2a** (rules over the four existing
  §10.3 inputs) is **NOT blocked by T6** — infrastructure-ready,
  evidence-pending — while **v2b** (rules requiring played-card history or
  the opponent's revealed game-1 deck) **IS BLOCKED by T6** (played-card
  observability). "R1" is most plausibly the shorthand for that
  BO3/prerequisite item and "DR-3" the associated deferred decision, but
  **neither label has a canonical definition in the repo**, so they are
  treated here as **unresolved labels**.
- **Action:** before any G3 execution of E6 §12-2 (BO3) or E7 §11, the
  approval must name the concrete prerequisite for the *specific* increment:
  for **v2a**, the evidence basis (first-pick / scoreline-conditioned card
  outcomes) and the proposed rule; for **v2b**, the T6 observation contract
  being established. Do not infer scope from the bare "R1"/"DR-3" labels.
- This does **not** block E7 v1 authoring (which is spec/stub/seed-band only);
  it blocks the *deferred* BO3/non-identity work that E6 §12 and E7 §11 point
  at (v2a pending its evidence basis, v2b pending T6).
- **Amended 2026-12-26 (M-1):** the v2a/v2b distinction above added per
  E7.md §11; the earlier blanket "non-identity increment is BLOCKED by T6"
  wording applied T6 to all non-identity logic and is superseded.

## U13 — E2 × E3 12-exact-collision (seed overlap)

- The E2 warm-up band (see §6 / U14) and the E3 band (`1,000,000 + 10,000*p +
  1,000*o + 10*m`, §1) share **12 exact seed values** for the 12 deck pairs
  where the E2 index tuple happens to line up on the E3 lattice. This is an
  **observed overlap**, not a verified collision in outcomes: the two protocols
  use the seed as an RNG input to *different* code paths (E2 `eval_pool.py`
  `_seed(...)` vs E3 `tournament.py` `pair_seed`), so the same integer does not
  by itself imply the same simulated match.
- **Why it matters:** if E2 and E3 are later run in the same harness and their
  results are pooled or diffed, a reader could mis-attribute a shared integer to
  "same match". It is not.
- **Action:** when E2 and E3 outputs are ever reconciled, treat the 12 shared
  integers as **coincidental RNG seed overlap**, not shared provenance. No code
  change is required by this note; it is a reconciliation caveat. (E7's band,
  `50,000,002+`, is disjoint from both — see §8.)

## U14 — E2 candidate-pass bands absent from `seed_map.md` §6

- The **E2 candidate-pass / warm-up seed bands** (the per-candidate
  candidate-pass seeds used by `eval_pool.py`, base `5,000,000` via
  `_seed(5_000_000, i, j, 0, 0)`) are only partially captured in the §6
  summary table: §6 lists "E2 warm-up (WU_BASE) 5,001,000 – 5,807,000" but does
  **not** list the E2 **candidate-pass** sub-bands (the additional seed family
  E2 uses for its candidate passes, distinct from the warm-up pair seeds).
- **Impact:** a reader relying on §6 for a complete E2 seed map will miss the
  candidate-pass family. This authoring pass does **not** derive or assert those
  values (no file-inspection was performed for them in this pass); they remain
  to be captured by direct inspection of `eval_pool.py` at G3.
- **Action:** at G3, extend `seed_map.md` §6 with the full E2 candidate-pass
  band table (formula + computed range + count + source line) derived from
  `eval_pool.py`, and re-run the collision check of §8 to confirm the E7 band
  (`50,000,002+`) stays disjoint once the E2 candidate-pass ranges are known.
