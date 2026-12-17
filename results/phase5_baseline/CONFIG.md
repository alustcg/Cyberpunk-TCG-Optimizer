# Phase 5 Baseline — Effective Run Configuration

Recorded 2026-12-12 (UTC). This is the EXACT configuration of the single baseline GA run.
Source of the parameter values: `scripts/run_optimiser.bat` (verified against
`src/ctcg/optim/optimiser.py` `Config` dataclass and `build_parser()`), with only
`--out` changed to `results\phase5_baseline` and `--resume` removed (fresh directory).

## Command (as executed)

```
set PYTHONPATH=%CD%\src
python -m ctcg.optim.optimiser --fmt bo3 --agent greedy --population 12 --offspring 12 ^
  --generations 30 --gauntlet 10 --matches 3 --holdout 12 --holdout-matches 8 ^
  --holdout-every 5 --workers 20 --seed 1 --out results\phase5_baseline
```

- `%NUMBER_OF_PROCESSORS%` on this machine = 20.
- Python 3.15.3.
- No `--seed-decks`, no `--resume` (fresh run, no checkpoint).
- `data_dir` default `data` (unchanged).

## Parameter summary

| Parameter          | Value | Notes |
|--------------------|-------|-------|
| fmt                | bo3   | 3-game matches, first-pick-wins (per `sim/match.py` `play_match`) |
| agent              | greedy | hand-written evaluator for both sides of every game (`evaluator_side`) |
| population         | 12    | candidate decks per generation |
| offspring          | 12    | mutated copies per generation |
| generations        | 30    | total GA generations |
| gauntlet           | 10    | fresh random opponents per generation (`random_deck(db, self.rng, 40, 7)`) |
| matches            | 3     | matches per (candidate, opponent) pair |
| holdout            | 12    | held-out opponents (generated with same rng, kept fixed in `self.holdout`) |
| holdout_matches    | 8     | matches per (candidate, holdout opponent) on holdout generations |
| holdout_every      | 5     | holdout evaluated at generations 5,10,15,20,25,30 |
| hof (default)      | 4     | past champions kept in every gauntlet |
| seed               | 1     | single `random.Random(cfg.seed)` for ALL GA decisions (gauntlet, mutation, holdout draw) |
| workers            | 20    | process pool |
| out                | results\phase5_baseline | |

## Seed derivation facts (from source)

- GA-internal RNG: `random.Random(1)`; used for gauntlet/holdout deck generation and mutation.
- Per-(candidate, opponent) match seed: `c.seed * 1_000_003 + gen * 10_007 + 101*oi + m` (same `c.seed=1` for ALL candidates; no per-candidate CRN stream).
- Holdout match seed: `c.seed * 31 + gen`.
- Within a match: per-game seeds `seed*7+game_no`, `seed*7+game_no+1`, `seed*7+game_no+2` (`play_match`, fmt bo3).
- Agents: both sides `greedy`, seeded as above; no learned model.

## What is NOT in this configuration

- `benchmark_decks` empty (no fixed "benchmark" opponents in the gauntlet).
- `seed_decks` empty (initial population is 12 fresh random decks).
- No sideboard usage by agents (`pol` = deck's main deck passed to `play_match`; sideboards present on genomes but not played).
- No learned/ML agent.

## Run envelope (as executed)

- Start (UTC): **2026-12-12 21:31:12Z**
- End (UTC): **2026-12-12 22:49:56Z**
- Wall-clock duration: **4724.5 s** (≈ 78.7 min)
- Exit code: **0** (success)
- Warnings/errors in log: none observed (`run.stdout.log` contains the per-generation progress lines and the final holdout summary only; no tracebacks, no warnings, no exceptions).

Per-generation wall time ranged **115 s to 177 s** (median ≈ 145 s), consistent with the per-generation `seconds` column in `history.csv`.

Total simulated matchup games: **46,044** (cumulative `matchup_games` at generation 30), of which **576** were baseline-deck holdout matches and **96** were champion holdout matches.

## Independent-evaluation envelope (post-GA, separate process)

Invoked after the GA run completed:

```
set PYTHONPATH=%CD%\src
python results\phase5_baseline\independent_eval.py
```

- Start (UTC): **2026-12-12 22:54:28Z**, End (UTC): **2026-12-12 22:58:36Z**
- Wall-clock duration: **248.5 s** (≈ 4.1 min), 90 simulated match-points
- Exit code: **0** (success)
- Opponents: 30 freshly generated random legal decks (seed 7), each played 3 bo3 matches against the frozen champion (greedy agent, no sideboard swaps)
- Result: **76.0 / 90** match-points (aggregate 0.844); 18 opponents won (>=80%), 12 split, 0 lost. See `independent_eval.json` for the per-opponent breakdown.
- Seeds used: `7 * 1_000_003 + oi * 101 + m` for oi in 0..29, m in 0..2 — provably non-colliding with any GA-selection or GA-holdout seed (see `PHASE5_BASELINE_REPORT.md` section 5.3).
