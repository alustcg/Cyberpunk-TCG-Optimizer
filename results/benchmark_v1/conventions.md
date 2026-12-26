# Conventions — logging, output naming, watchdog (G3 execution)

**Status:** G2 authored. Applies to G3 execution only. Nothing here runs anything.

## Scope

- All benchmark outputs land under `results/benchmark_v1/outputs/<exp>_<rev>/`.
- `<exp>` ∈ {`e0`, `e2`, `e3`, `e4`, `e5b`}; `<rev>` ∈ {`base`, `head`} (no `e5b_base` — E5b is HEAD-only).
- Drivers live in `drivers/` and are stubs until G3 approval. Every stub throws
  `... not approved for execution ...` when invoked. G3 approval replaces the stub
  body; the stub header (spec link, shape, seed formula) must be preserved as the
  source of truth.

## Revision binding

| Rev | Worktree | Commit |
|-----|----------|--------|
| base | `C:/source/CPTCG-a632c62` | `a632c6232f93fab0b3bef9842f13a3c942c06489` |
| head | `C:/source/CyberpunkTCGOptimizer` | `47fdd4ea3463393f3c14a6c9bca8631135959da9` |

Each run executes inside its own revision's worktree, with that revision's Python
environment and card DB. `shared_pool.json` is read from the main worktree
(`results/benchmark_v1/shared_pool.json`) or a byte-identical copy (SHA-256
verified against `manifest.json` before every run). Never modify `source/` or
`data/` in either worktree.

## Logging conventions

1. **One run, one log file**: `outputs/<exp>_<rev>/run.log` (UTF-8, no ANSI codes).
2. **Log header (first lines of every run):**
   - UTC timestamp (ISO 8601, `YYYY-MM-DDTHH:MM:SSZ`)
   - experiment id + revision + commit SHA
   - Python version, OS, worker count, seed or seed-range
   - exact command line (verbatim)
   - SHA-256 of `shared_pool.json` and of the 9 source deck files (where decks are inputs)
3. **Per-match/per-game lines** (E0/E3/E5b): `match <n>/<total>  p=<p> o=<o> m=<m>  seed=<S>  <deck0> vs <deck1>  first=<seat>  result=<W0|W1|D>  games=<g>  wall_ms=<t>`
   - `result=D` means a drawn BO3 (no winner); recorded as a gate-relevant outcome.
   - INCOMPLETE: `match <n>  INCOMPLETE  seed=<S>  reason=<...>  card=<...>` — always logged, never dropped.
4. **Timestamping:** one monotonic wall-clock anchor per run; per-line `t+<sec>`
   relative offset (avoids NTP jumps mid-run).
5. **Progress:** every 50 matches (or 25 seconds, whichever is first) emit
   `progress <n>/<total>  <rate> matches/s  eta=<sec>` so a hung run is visible
   in the log even without a console.
6. **Final line:** `done  total=<n>  incomplete=<k>  wall_s=<t>` — the single line
   the watchdog checks for run completion.

## Output artifact naming (per experiment dir)

| File | Meaning |
|------|---------|
| `run.log` | Full run log (above) |
| `matches.json` | Per-match records (E0/E3/E5b): seed, decks+seats, per-game outcomes, result, wall time |
| `summary.json` | Aggregate: matrix / win rates / CIs / seat effects / gate results |
| `matrix.csv` | E3 only: 9×9 win-rate matrix (both orientations in `summary.json`) |
| `incomplete.json` | INCOMPLETE records (expected `[]`) |
| `run_meta.json` | Command, env, hashes, durations — the machine-readable twin of the log header |

E2/E4 artifacts are the optimiser's own outputs (`gen_001.json`, `history.csv`,
paired-report block) plus `run.log`/`run_meta.json` written by the driver.

## Watchdog conventions

1. **Per-experiment budget (hard):**
   - E0: 10 min per revision (expected < 2 min; anchor 11.6 games/s @ 20 workers)
   - E2: 30 min per revision (expected 5–10 min incl. sequential 66-BO1 paired report)
   - E3: 30 min per revision (expected 3–5 min)
   - E4: 10 min per revision (66 BO1 sequential ≈ 2 min)
   - E5b: 30 min head (720 BO1)
   Budgets are 3–5× the anchored estimate; a run exceeding budget is killed and
   recorded as a budget violation (not a silent retry).
2. **Liveness check:** if no new log line for 120 s during the active phase
   (match playing, not between phases), treat as hung → kill, log `watchdog:
   no_progress_120s`, mark run INCOMPLETE-HUNG.
3. **Kill semantics:** terminate the process group; capture the last 50 log lines
   into `run_meta.json.watchdog`; never delete partial `matches.json` — partial
   runs are retained for forensics and never mixed into gate arithmetic.
4. **Gate independence:** the watchdog kills runs; it does not alter gate
   pass/fail. A killed run is a FAILED run for gate purposes.

## Environment conventions

- `PYTHONHASHSEED=0` for every Python process (Chicago precedent; hash-order
  determinism).
- CPU only; worker count recorded in the log header; do not change mid-run.
- No GPU, no network. Card DB loads are local-file only.
- One experiment at a time per worktree (avoid CPU contention distorting the
  anchored throughput estimates).
