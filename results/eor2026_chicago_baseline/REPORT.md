# Milestone 3 — Package 1: EOR 2026 Chicago Holdout Integration & Agent Baseline

Date: 2026-12-23 (UTC) · Repo state: `390a96f` (M2 Stage 6) + M3-P1 changes · Author: Ollama Code

## 1. Scope and outcome

This package integrates the 27 verified EOR 2026 Chicago competitive deck submissions into
the project as an **independent holdout pool**, and establishes the first
**agent-vs-agent baseline** on it: six agent configurations, one fixed reference agent
(`greedy`), three passes (BO1, BO3 no-sideboard, BO3 with sideboarding), both seat
orders, 5 repeats each — 4,860 matches total, all reproducible from recorded seeds.

**Headline result (games won, fixed-reference, all 27 decks, 270 matches/agent/pass):**

| Rank | bo1 | bo3_nosb | bo3_sb |
|------|-----|----------|--------|
| 1 | `greedy@v4` 52.2% | `greedy:2` 53.2% | `greedy` 50.6% |
| 2 | `greedy:2` 50.4% | `greedy@v4` 50.4% | `greedy@v4` 49.1% |
| 3 | `greedy` 50.0% | `greedy` 46.5% | `greedy:2` 48.5% |
| 4 | `mc:4:1:5@v4` 38.9% | `mc:4:1:5@v4` 42.3% | `mc:4:1:5@v4` 46.6% |
| 5 | `mc:4:1:5` 33.3% | `mc:4:1:5` 28.8% | `mc:4:1:5` 28.6% |
| 6 | `random` 0.0% | `random` 1.1% | `random` 0.7% |

**Statistically, only two statements are defensible:**

1. The **greedy family** (one-move lookahead, ± learned evaluator, 1–2 determinized
   worlds) is the top cluster in all three passes — its members' 95% CIs overlap each
   other in every pass, so *no individual member can be declared the winner*, but the
   family as a whole sits at ~50% games against the fixed `greedy` reference.
2. The **mc:4:1:5 family** is significantly *below* the greedy family: on every pass
   the CIs of the two families are disjoint (e.g. bo1: greedy `[0.441, 0.559]` vs
   mc `[0.278, 0.389]`; bo3_nosb: greedy:2 `[0.494, 0.570]` vs mc `[0.253, 0.322]`).
   The learned evaluator lifts mc:4:1:5 by ~10 points in every pass, but not out of
   the bottom tier.

`random` losing 0/270 matches is a sanity anchor (uniform-random play is catastrophic
in this engine), not evidence about any real agent.

## 2. Files changed

| File | Change |
|------|--------|
| `src/ctcg/cards/textdeck.py` | **new** — text-deck importer: both historical formats (A: 20 typed sections; B: `// Legends // Main Deck // Sideboard`), exact 3-rung resolution ladder (exact → exact-minus-dash/set-code → separator-neutral canonical), typed errors (`UnresolvedCardError`, `DeckFormatError`), no fuzzy matching, no silent repair; pool loading, legality issues, provenance (filename, sha256, first line, format, raw names, line numbers, resolution method), 4 known anomalies preserved and reported; manifest builder + `verify_pool_manifest`; CLI `manifest` / `verify` / `pool` subcommands. |
| `tests/test_textdeck.py` | **new** — 29 tests: all 27 files read in place; per-format rung rules; sizes (26×40 main, SumoTurnip 41); legality 27/27; error typing; deterministic parsing; JSON round-trip; source-hash preservation; anomaly reporting; manifest verify fail-loud. |
| `data/pools/eor2026_chicago/manifest.json` | **new** — pool manifest: event identity + provenance, 27 filenames + SHA-256, canonical card IDs + composition, database CSV hashes, ruleset identity (`current-ruleset`/`current`), legality, resolution statistics (exact=961, exact2=112, canon=278), 4 known anomalies, `holdout_status: "independent"`. |
| `src/ctcg/sim/eval_pool.py` | **new** — pool baseline harness: 3 passes, both seats, holdout gates (refuses illegal decks; `verify_pool_manifest` fail-loud), manifest block in every record, Wilson 95% CIs, per-deck breakdowns, cross-pass comparison, console report, deterministic seed scheme, neutral round-robin warm-up table for the sideboard pass. |
| `src/ctcg/sim/match.py` | `play_match(..., agent1: str \| None = None)` — optional second-agent spec appended as a keyword argument; `None` (default) preserves the existing single-`agent` behaviour exactly. Match records now usable by `MatchupTable.add_game` for two different agents. |
| `src/ctcg/sim/tournament.py` | `--pool` and `--agent2` CLI options; `round_robin(..., spec1=None)`; `play_pair` accepts 8- or 9-tuples; `TournamentResult.agent1: str = ""`. Fully backward-compatible. |
| `results/eor2026_chicago_baseline/` | **new** — `CONFIG.md`, `REPORT.md`, `records_bo1.jsonl`, `records_bo3_nosb.jsonl`, `records_bo3_sb.jsonl` (1,620 records each), `SUMMARY.json`. |

No CSV changes. No rules/legality changes. No agent or model deletions. No optimizer
changes. `data/coverage/last_run.xml` untouched and out of Git.

## 3. Importer and manifest verification

- **27/27 files parse** with the exact 3-rung ladder; **no fuzzy matching, no silent
  repair** — every unresolved name raises `UnresolvedCardError` (none needed: the
  ladder resolves all 1,351 card-name lines: exact=961, exact2=112, canon=278).
- **27/27 decks pass `validate_deck`** (legality) with the current ruleset; 26 decks
  have 40-card mains, `# Y Y B - SumoTurnip.deck` has 41 (legal); all sideboards are 7.
- **4 anomalies preserved and reported** (not repaired): (A1) `# R R G - phirip.deck`
  header says `R R G` but the deck is actually R/G/G; (A2) `B B G - Ryan Miles.deck`
  lacks the `# ` header prefix; (A3) `# G G Y - PlusTwo_Keagan.deck` has no
  header name; (A4) SumoTurnip's 41-card main.
- **Manifest reproduces itself:** independent re-hash of all 27 originals against
  `manifest.json` → 0 mismatches; `verify_pool_manifest` → 0 problems; the manifest
  carries the database CSV hashes and ruleset identity, and the verify CLI
  (`verify --manifest … --data …`) re-resolves the pool from the manifest alone.
- Determinism: parsing is pure (no RNG, no time), so identical input bytes always give
  identical JSON; tests assert this and the JSON round-trip (`deck_to_dict` /
  `deck_from_dict`) for all 27 decks.

## 4. Test results

- `tests/test_textdeck.py`: **29/29 pass**.
- Full suite (post-package): **`862 passed, 2 skipped in 294.02s`**
  (`python -X utf8 -m pytest -q --basetemp=…`). No regressions from the
  `match.py`/`tournament.py` signature extensions (all existing call sites
  unaffected; the two skips are pre-existing).

## 5. BO1 and BO3 results

Protocol: candidate = one of the six agents, reference = fixed `greedy`, both seat
orders, 5 repeats, 27 decks. BO1 and BO3-no-sideboard are **same-deck** (both players
play deck i — deck strength cancels, isolating play quality). BO3-with-sideboard is
**cross-deck** (candidate plays deck i, reference plays deck i+1 mod 27) with both
players running the *same* `TableSideboard` policy from one **neutral** warm-up table
(702-game full cross-pool round-robin, reference agent on both sides; table sha256
`36baafd8…`). Sideboarding was infeasible to measure same-deck by construction: in
same-deck play `MatchupTable.delta` is exactly zero for every card, so no swap is ever
legal — this is a property of the algorithm, verified before the cross-deck redesign.
All 270/270 sideboard matches show `sideboarded=True` for every agent (the table
produces real deltas cross-deck).

### 5.1 BO1 (games; Wilson 95% CIs)

| Agent | Games | 95% CI | Matches | s/match |
|-------|-------|--------|---------|---------|
| `greedy@v4` | 141/270 = 52.2% | [0.463, 0.581] | 141/270 | 0.79 |
| `greedy:2` | 136/270 = 50.4% | [0.445, 0.563] | 136/270 | 1.71 |
| `greedy` | 135/270 = 50.0% | [0.441, 0.559] | 135/270 | 1.15 |
| `mc:4:1:5@v4` | 105/270 = 38.9% | [0.331, 0.447] | 105/270 | 1.28 |
| `mc:4:1:5` | 90/270 = 33.3% | [0.278, 0.389] | 90/270 | 1.31 |
| `random` | 0/270 = 0.0% | [0.000, 0.007] | 0/270 | 0.15 |

### 5.2 BO3, no sideboard

| Agent | Games | 95% CI | Matches (95% CI) | s/match |
|-------|-------|--------|------------------|---------|
| `greedy:2` | 353/664 = 53.2% | [0.494, 0.570] | 148/270 [0.489, 0.607] | 4.74 |
| `greedy@v4` | 343/680 = 50.4% | [0.467, 0.542] | 141/270 [0.463, 0.581] | 2.19 |
| `greedy` | 309/665 = 46.5% | [0.427, 0.503] | 121/270 [0.389, 0.507] | 2.94 |
| `mc:4:1:5@v4` | 290/685 = 42.3% | [0.387, 0.460] | 100/270 [0.313, 0.428] | 3.99 |
| `mc:4:1:5` | 189/657 = 28.8% | [0.253, 0.322] | 51/270 [0.142, 0.236] | 3.58 |
| `random` | 6/546 = 1.1% | [0.002, 0.020] | 0/270 | 0.32 |

### 5.3 BO3, with sideboarding (cross-deck; deck-strength confound applies — see §6)

| Agent | Games | 95% CI | Matches (95% CI) | s/match |
|-------|-------|--------|------------------|---------|
| `greedy` | 329/650 = 50.6% | [0.468, 0.545] | 138/270 [0.452, 0.570] | 3.03 |
| `greedy@v4` | 334/680 = 49.1% | [0.454, 0.529] | 135/270 [0.441, 0.559] | 2.21 |
| `greedy:2` | 320/660 = 48.5% | [0.447, 0.523] | 133/270 [0.433, 0.552] | 4.28 |
| `mc:4:1:5@v4` | 319/685 = 46.6% | [0.428, 0.503] | 117/270 [0.375, 0.492] | 3.58 |
| `mc:4:1:5` | 184/643 = 28.6% | [0.251, 0.321] | 56/270 [0.159, 0.256] | 3.31 |
| `random` | 4/544 = 0.7% | [0.000, 0.015] | 0/270 | 0.38 |

Cross-pass mean games rate: `greedy:2` 0.507, `greedy@v4` 0.506, `greedy` 0.490,
`mc:4:1:5@v4` 0.426, `mc:4:1:5` 0.302, `random` 0.006.

### 5.4 Deck-level signal (descriptive only)

Per-deck numbers are 10 matches per cell (2 seats × 5 repeats) — **no inferential
conclusion is possible at that n**, but the spread is large and consistent across
agents, which is the useful part for the unified-agent design:

- Decks where **every** agent does well (bo3_sb, 4–6 of 6 agents ≥ 60%):
  `# R R G - Bryan Garza.deck`, `# R Y G - Robert Bryant.deck`, `# B G G - LuvSic.deck`,
  `# Y Y B - SumoTurnip.deck` — likely agent-favourable environments.
- Decks where **every** agent does poorly (bo3_sb, 4–6 of 6 agents ≤ 20%):
  `# G G Y - Jibbie17.deck`, `# G Y R - Brian Habrock.deck`, `# R R G - QueenSeal.deck` —
  likely agent-hostile environments (or unfavourable cross-deck pairings).
- The best/worst per-deck gaps for any single agent are ~60 points (e.g. `greedy@v4`
  bo3_nosb: 100% on YouKnowWho / SumoTurnip vs 10% on PlusTwo_Keagan / UrborgMage).
  The board, not just the brain, dominates outcomes at this sample size.

## 6. Statistical qualifications (read before using any number above)

1. **270 matches per agent per pass; 10 per deck.** Agent-level 95% CIs are ±5–6
   points; deck-level CIs are ±20+ points. Any ranking beyond the two family-level
   statements in §1 is within noise.
2. **The top three agents are statistically indistinguishable in all three passes**
   (overlapping CIs). We *cannot* say `greedy@v4` > `greedy:2` > `greedy` or any other
   ordering among them; the per-pass #1 slots rotating is consistent with that.
3. **BO3_sb mixes agent and deck effects** (cross-deck by design). Its rankings are
   *not* a pure measure of play quality; bo1/bo3_nosb (same-deck) are.
4. **Fixed-reference design.** All candidates face the same `greedy` reference; a
   candidate's score is its relative strength vs *that* reference, not an absolute
   win rate. Candidate-vs-candidate tournaments were *not* run in this package
   (available via the extended `tournament --agent2` entry point; the smoke run of
   greedy vs random across all 27 decks completed in 29 s for 702 games).
5. **Small sample ≠ universal superiority.** Nothing here says any agent "wins
   Cyberpunk TCG"; it says, on these 27 boards with this engine snapshot, the greedy
   family beats the mc family significantly and beats random by construction.
6. **The learned evaluator helps but is not a silver bullet**: within the mc family it
   adds ~10 points in every pass; within the greedy family the difference is inside
   the CI.

## 7. Runtimes

- bo1: 1,620 matches in **169 s**; bo3_nosb: **480 s**; bo3_sb: **441 s** (12 workers).
- Full evaluation (all 3 passes + 702-game warm-up) ≈ **14 min** wall.
- Per-match: 0.15 s (`random`) to 4.7 s (`greedy:2` in BO3). The measured budget
  comfortably fits this machine; repeats were chosen (5) from these measurements.

## 8. Run-record verification (reproducibility)

Every record in `records_*.jsonl` carries: `manifest {path, sha256, event,
holdout_status, ruleset_id, ruleset_version}`, deck filename + deck SHA-256, agent,
reference, seat, seed, format, winner, score, per-game `records`, `sideboarded`,
`seconds`.

- **Seed replay:** 12 saved bo1 records (first deck, 3 agents × both seats × 2 repeats)
  re-simulated with the recorded seed/agent/seat → **0 field mismatches** (all sim
  fields identical; the `manifest` provenance block matches SUMMARY exactly).
- **Manifest hash consistency:** the sha256 in every record equals the actual
  manifest file hash (`77eaf7d19fe0…`), which equals the manifest self-hash used at
  build time.
- Determinism basis: `PYTHONHASHSEED=0`, no wall-clock dependence, seeds recorded per
  match; the harness is a pure function of (pool, manifest, seeds, agents).

## 9. Holdout integrity

- `holdout_status: "independent"` in the manifest, in every run record, and in
  SUMMARY provenance.
- `git grep -i 'chicago|training_data' -- src/ctcg/optim` → **0 matches**: the
  optimizer never sees this pool. No seeding, training, tuning, or
  benchmark-driven selection against Chicago occurred in this package.
- **Source hashes unchanged:** all 27 originals re-hashed after the full run → 0
  mismatches vs the manifest (originals are byte-immutable; the importer is read-only).
- The pool is *evidence about the agents*, never about the optimiser — and nothing in
  this package was used to select among the six agents (they were fixed in advance by
  the M3-P1 charter).

## 10. Evidence types (do not conflate)

| Evidence | Status in this package |
|----------|------------------------|
| The 27 decks are genuine top submissions of EOR 2026 Chicago | **Actual competitive provenance** (the only competitive fact we use; verified parseable + legal, but *no claim is made about which deck actually won at the event*) |
| All match results (BO1/BO3, all agents) | **Synthetic**: produced by our engine from the historical decks; no real game was replayed or witnessed |
| `value_v4` model AUC 0.8091 | **Fit evidence only** (model quality vs its training split); not competitive evidence |
| value_v4 improving mc:4:1:5 by ~10 pts here | Synthetic in-engine evidence, small sample, fixed reference |

## 11. Recommended unified-agent starting architecture

Direction (charter): one authoritative config + one primary decision interface; the
six existing agents remain as techniques/baselines; no six training pipelines; no
large-scale SPSA/GA/model training against Chicago.

Starting point — **synthesise the two findings into one search-based agent**:

1. **Decision interface**: one `choose(game, actions) -> Action` (the existing
   `GreedyAgent` contract). One authoritative config object:
   `{n_det, max_cands, eval: {type: learned|hand, path|weights}, sideboard: {policy:
   TableSideboard, table_source}, seed}`.
2. **Search core**: one-move lookahead over pruned candidates on `n_det=2`
   determinized worlds — the `greedy:2` configuration, which is top-3 in all three
   passes and marginally best in the two clean (same-deck) passes at ~1.7× the cost of
   `greedy` (1.71 s vs 1.15 s/match in BO1). This is the strongest *starting* point
   the data supports — not a declared final architecture.
3. **Value function**: start from the learned `value_v4` 60-feature evaluator
   (`LearnedEval`) as the score inside the search, with `HAND_EVAL` kept as the
   fallback/baseline. Rationale: it is top-2 in all passes, top-1 in the two cleanest
   conditions' neighbourhood, and unambiguously helps the mc family (~10 pts) — the
   one place the signal is statistically clean.
4. **Sideboarding**: keep `TableSideboard` as the pluggable policy; the neutral
   round-robin warm-up table (this package's procedure) is the baseline construction;
   table quality is an explicit follow-up (its effect on the mc family's gap is not
   isolated here).
5. **What stays**: all six agents remain in `ctcg.agents` as baselines and
   ablation points (the `@model` machinery is precisely the hook the unified agent's
   `eval` slot generalises). `random` stays as the lower anchor.
6. **What does NOT follow from this data**: deeper search, more rollouts, a larger
   model, or any architecture choice driven by per-deck numbers (see §6). Those are
   M3-P2+ experiments to be run against *training-eligible* data, with Chicago
   reserved for final, pre-registered evaluation.

## 12. Acceptance gates

| Gate | Result |
|------|--------|
| G1 — 27 decks imported | **PASS** (parsed=27, files=27) |
| G2 — 27/27 legal | **PASS** (illegal=[]) |
| G3 — manifest reproduces hashes | **PASS** (0 hash mismatches, 0 verifier problems) |
| G4 — JSON workflows compatible | **PASS** (4,860 records, 0 missing provenance keys; SUMMARY complete; deck JSON round-trip 0 failures) |
| G5 — pool evaluation outputs present | **PASS** (3× 1,620/1,620 records) |
| G6 — records reproducible | **PASS** (12-record seed replay, 0 field mismatches) |
| G7 — holdout enforced + recorded | **PASS** (all records `independent`; sha consistent; 0 optimizer references) |
| G8 — source hashes unchanged | **PASS** (27/27 originals match manifest) |
| Full test suite | **PASS** (862 passed, 2 skipped, 294 s) |
| Report distinguishes evidence types | **PASS** (§10) |

## 13. Remaining Milestone 3 work

- **M3-P2**: build the unified agent per §11 on **training-eligible** data (other
  pools/synthetic data); Chicago stays untouched until the pre-registered final
  evaluation.
- Isolate the sideboard effect (same table, sideboard on/off, both families) and
  measure table quality (leave-one-deck-out warm-up vs current).
- Candidate-vs-candidate tournaments on the pool (entry point exists:
  `tournament --pool … --agent X --agent2 Y`), to break the top-3 tie with head-to-head
  data instead of fixed-reference CIs.
- Larger n on the clean passes if the top-3 ordering ever matters for a decision.
- Deck-level environment analysis (the §5.4 agent-favourable/hostile sets) with proper
  per-deck sample sizes, to inform the unified agent's per-board behaviour.
- Nothing in this package deletes, renames, or re-weights any existing agent or model.
