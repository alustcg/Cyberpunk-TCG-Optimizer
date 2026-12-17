# Milestone 1B — Functional Sideboarding (GA-integrated match state + bounded paired report)

## What was implemented

### 1. Match-state-aware sideboarding in `play_match`

`NoSideboard` and `TableSideboard` now accept an **optional keyword-only** `match_state` argument on `plan()`. The existing 3-argument call (`plan(db, deck, opp_legends)`) continues to work with zero changes to callers.

`play_match` (`src/ctcg/sim/match.py`) builds a per-game state dict and passes it to `plan()` via `inspect`-gated detection:

```python
state = {
    "game_no": game_no,
    "my_score": wins[p],
    "opp_score": wins[1 - p],
    "opp_legends_known": not (bo3 and game_no == 1 and not self.reveal),
}
```

The gate (`_plan_supports_match_state`) uses `inspect.signature` to check whether the policy's `plan` accepts `match_state`. Policies that don't (older third-party code) are called with the plain 3-arg form — no TypeError fallback.

### 2. BO3 rules enforced

- **Game 1**: `opp_legends_known = False` (Legends hidden by default). No plan invocation while hidden.
- **Game 2**: `opp_legends_known = True`, `my_score` / `opp_score` reflect game 1 result. Policy invoked with the known Legends list.
- **Game 3**: Fresh decision from the **original registered deck** (not the game-2 deck) with updated score.
- **2–0 match**: No game 3 decision invoked (the `while` loop exits before the third iteration).
- **`reveal_legends_after_game1=False`** (BO1-style, single game): `opp_legends_known` is True even in game 1.

### 3. `IllegalSideboarding` gate preserved

`sideboarding_problems(configured, original, opp_legends)` is called **after** `plan()` returns, **before** the game starts. A policy returning an illegal deck raises `IllegalSideboarding` — the game does not start. The `IllegalSideboarding` exception class lives in `ctcg.sim.match` (not `ctcg.cards.deck`). Tests in `tests/test_match.py` verify the illegal path raises.

### 4. Bounded paired sideboarding report (`src/ctcg/optim/paired_report.py`)

A new additive module `paired_report.py` provides a **bounded, deterministic, paired** evaluation of sideboarding policy lift:

**Methodology (documented in module docstring):**
- **Pairings**: 6 fixed (deck, opponent) pairs, chosen from a small representative sample of the card pool.
- **Matches per pairing**: 4 (BO1 format for speed; each ~0.38 s).
- **Total paired rounds**: 6 × 4 = **24 matches**.
- **Seeds**: identical per pairing across both conditions (`TableSideboard` vs `NoSideboard`), using `BASE_SEED + 10000*(pairing_index+1) + (round_index+1)`.
- **Conditions**:
  - Condition A: `TableSideboard` (our sideboarding policy) vs `NoSideboard` (opponent, fixed).
  - Condition B: `NoSideboard` vs `NoSideboard` (baseline, no sideboarding).
- **Bootstrap CI**: 2000 resamples of the 24 paired per-round lift values → 95% CI on mean lift.
- **Label**: explicitly stated as a **sampled evaluation**, not definitive tournament-wide evidence.

**Report structure** (returned by `run_paired_report(db)`):

```python
{
    "label": "Sampled evaluation — not definitive tournament-wide evidence.",
    "method": "paired_bootstrap",
    "pairings": 6,
    "matches_per_pairing": 4,
    "total_rounds": 24,
    "base_seed": 20261213,
    "bootstrap_iterations": 2000,
    "lift_mean": float,
    "ci95": [lower, upper],
    "per_pairing": [
        {"pairing_index": int, "deck_key": str, "opp_key": str,
         "lift_mean": float, "ci95": [lo, hi], "wins_a": int, "wins_b": int},
        ...
    ]
}
```

### 5. Optimiser wiring (`src/ctcg/optim/optimiser.py`)

- `evaluate_task` (`:48`) builds `TableSideboard(MatchupTable.from_dict(table_dict))` and passes it to both players at `:51` (GA fitness path, unchanged).
- `Config` gains `paired_report: bool = True` (default ON for CLI runs).
- `finish()` emits `sideboard_paired_report` in the output dict when `cfg.paired_report` is True (lazy import of `paired_report`).
- CLI: `--no-paired-report` flag to skip.
- UI: `optim_start` in `server.py` passes `--no-paired-report` so the UI subprocess isn't slowed down.

### 6. Files changed

| File | Change |
|---|---|
| `src/ctcg/optim/matchup.py` | `NoSideboard.plan` and `TableSideboard.plan` accept keyword-only `match_state=None`; table lookup logic unchanged |
| `src/ctcg/sim/match.py` | Added `import inspect`; `_plan_supports_match_state()` helper; per-game state dict; gated `plan()` call; `IllegalSideboarding` gate preserved |
| `src/ctcg/optim/paired_report.py` | **New** — bounded paired sideboarding report module |
| `src/ctcg/optim/optimiser.py` | `Config.paired_report: bool = True`; `finish()` emits `sideboard_paired_report`; `_paired_report()` lazy-imports `paired_report`; `--no-paired-report` CLI flag |
| `src/ctcg/ui/server.py` | `optim_start` passes `--no-paired-report` to subprocess |
| `tests/test_match.py` | BO1/BO3 match-state tests, illegal-policy raise test, 13 tests total |
| `tests/test_optim.py` | 2 paired-report tests (determinism + landing in `finish()` output) |

## Test results

**Full suite** (`python -m pytest tests/ -q --tb=short`):

```
1 failed, 288 passed, 1 skipped in 406.65s
```

- The 1 failure is the **pre-existing** `test_ui.py::test_http_routes_and_errors` — a Windows Volume permission error (`PermissionError [Errno 13]` on `\\?\Volume{...}\virtual_file.log`) that predates this milestone and is unrelated to sideboarding.
- All 13 new/updated match tests pass.
- Both paired-report tests pass.
- `test_optimiser_can_be_started_from_the_app` passes (UI path uses `--no-paired-report`).

## Paired report sample size and seed methodology

| Parameter | Value |
|---|---|
| Pairings | 6 fixed (deck, opponent) pairs |
| Matches per pairing | 4 (BO1, ~0.38 s each) |
| **Total paired rounds** | **24** |
| Bootstrap resamples | 2000 |
| Base seed | `20261213` |
| Round seed | `20261213 + 10000*(pairing+1) + (round+1)` |
| Table-learning seeds | `20261213 + 20000 + 100*(p_index+1) + i`, i ∈ {0,1,2} |

The paired report is a **sampled evaluation**: it compares `TableSideboard` vs `NoSideboard` at **identical seeds** across a small fixed pairing set. It is **not** a full holdout, population-wide, or large-simulation test. It is labelled as such in the report output.

## What was **not** done (out of scope for 1B)

- Phase 6.2.5 / 6.3 files, results, checksums: **untouched**
- Phase 6.3 rerun: **not performed**
- Phase 7 / UI / LearnedEval / Legend-centred work: **not started**
- GA fitness behaviour / selection logic: **unchanged**
- Match scoring, game sequencing, starter selection, `Game.new` seeding: **unchanged**
