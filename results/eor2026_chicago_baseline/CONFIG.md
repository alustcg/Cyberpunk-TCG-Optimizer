# M3-P1 Pool Baseline — Effective Run Configuration

Recorded 2026-12-23 (UTC). This is the EXACT configuration of the baseline evaluation of
the EOR 2026 — Chicago holdout pool. The harness is `src/ctcg/sim/eval_pool.py` (new in
Milestone 3, Package 1); there is no optimizer involved — this is an agent-vs-agent
baseline, not an optimiser run.

## Command (as executed)

```
set PYTHONPATH=%CD%\src
set PYTHONHASHSEED=0
python -X utf8 -m ctcg.sim.eval_pool --repeats 5 --workers 12
```

Defaults used: `--pool data/training_data/eor2026/chicago`, `--data data`,
`--reference greedy`, `--decks 0` (all 27), `--out results/eor2026_chicago_baseline`.
`%NUMBER_OF_PROCESSORS%` on this machine = 20 (12 workers chosen).
Python 3.15.3. `PYTHONHASHSEED=0` for deterministic iteration order across workers.

## Parameter summary

| Parameter      | Value        | Notes |
|----------------|--------------|-------|
| pool           | `data/training_data/eor2026/chicago` | 27 original EOR 2026 Chicago submissions (immutable) |
| data           | `data`       | card database + ruleset (unchanged, no CSV edits) |
| agents         | 6            | `random`, `greedy`, `greedy:2`, `mc:4:1:5`, `greedy@data/models/value_v4.json`, `mc:4:1:5@data/models/value_v4.json` |
| reference      | `greedy`     | fixed reference agent (candidate-vs-fixed-reference design) |
| repeats        | 5            | per (deck, agent, seat) |
| passes         | bo1, bo3_nosb, bo3_sb | 1620 matches each (27 decks × 6 agents × 2 seats × 5 repeats) |
| seats          | both orders  | candidate as p0 (agent) and as p1 (agent1) |
| workers        | 12           | ProcessPoolExecutor; each task fully independent |

## Agent spec grammar (unchanged, per `src/ctcg/agents/__init__.py`)

`random` | `greedy[:n_det[:max_cands]]` | `mc[:n_det[:horizon_turns[:top_k]]]`, optionally
followed by `@path/to/model.json` (learned evaluator instead of the hand-written one).

- `random` — uniform random actions.
- `greedy` — one-move lookahead over candidates on 1 determinized world, scored by
  `HAND_EVAL`.
- `greedy:2` — same, on 2 determinized worlds (less sampling noise).
- `mc:4:1:5` — determinized Monte Carlo: greedy-pre-selected candidates, 4 determinized
  rollouts, 1-turn horizon, top 5 candidates, `HAND_EVAL`.
- `greedy@…/value_v4.json`, `mc:4:1:5@…/value_v4.json` — as above, but the learned
  60-feature value model `data/models/value_v4.json` (`LearnedEval`) replaces `HAND_EVAL`.

## Seed scheme (fully deterministic)

- Candidate passes: `seed = 100_000 + pass_idx*1_000_000 + agent_idx*100_000 + pair_idx*1000 + seat*10 + repeat`
- bo3_sb warm-up: `5_000_000 + i*100_000 + j*1000` (ordered round-robin pair, player 0 = deck i, player 1 = deck j).
- First player: `play_match` default (`seed % 2`); it rotates across tasks so no seat
  advantage is baked in.
- Pick first: loser starts (default; no unmodelled heuristic).

## Sideboarding (bo3_sb only)

- bo1 / bo3_nosb: `NoSideboard` for both players (registered decks).
- bo3_sb: CROSS-DECK (candidate plays deck i, reference plays deck (i+1) mod 27); BOTH
  players use the SAME `TableSideboard` policy with one **neutral warm-up table** built
  from a full cross-pool round-robin (702 best-of-1 games, every ordered deck pair,
  reference agent on both sides). A sideboard pass is only meaningful cross-deck: in
  same-deck play every `MatchupTable.delta` is exactly zero, so no swap is ever legal.
- Warm-up table: 702 games, sha256 `36baafd8a3d5bffe26c06a6ed39186d6ab8196c01755339c2e396ee4150839b1`.

## Holdout integrity

- Pool holdout status: **independent** (recorded in manifest and every run record).
- The pool was NOT used for optimizer seeding, training, tuning, or benchmark-driven
  selection in this package; `src/ctcg/optim/` contains zero references to the pool or
  to Chicago.
- Originals are byte-immutable: all 27 source SHA-256 hashes re-verified against the
  manifest after the run (0 mismatches).

## Environment

- git baseline: `390a96f29a8aff704371c3b7e20975bb3ca57812` (Milestone 2 Stage 6).
- Manifest: `data/pools/eor2026_chicago/manifest.json`, sha256
  `77eaf7d19fe003afcb78963c5d6af99da5c726c7a8a319ac5d16fb1b6a2401be`.
- Ruleset: `current-ruleset` / `current` (from `ruleset_versions.json`, expiry `null`).
- Machine: 20 CPU cores, Windows, Python 3.15.3.
