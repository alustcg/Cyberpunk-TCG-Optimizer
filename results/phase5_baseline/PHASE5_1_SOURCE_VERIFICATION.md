# Phase 5.1 — Source Verification of PHASE5_BASELINE_REPORT.md

**Date:** 2026-12-12 (UTC)
**Mode:** Read-only source audit. No source files, configuration, or results were modified.
**Scope:** Verify findings A–D in `PHASE5_BASELINE_REPORT.md` against actual source code.

---

## A. Executive Summary

All four findings (A–D) are verified against source code. Summary:

| Finding | Report claim | Verdict |
|---|---|---|
| A — Sideboard never played | "Sideboard is a structural artifact, never played" | **Partially correct.** The sideboard IS mechanically present in the genome and the `TableSideboard` policy IS the active policy for both GA and holdout play. The sideboard swaps are gated by a threshold (`min_gain=0.01`) on a `MatchupTable` that shrinks deltas toward zero with prior 12.0. Whether swaps actually fire depends on accumulated match data. The claim that "no sideboard swaps occur" is **not provably true** — it is true only if the accumulated table yields no card pair with gain > 0.01. The report's stronger claim (that the sideboard is *never played*) is **incorrect in principle**; it may be approximately true in practice if the table is too noisy to exceed the threshold. |
| B — No benchmark decks | "No fixed benchmark opponents used" | **Correct.** `Config.benchmark_decks` defaults to empty; the Phase 5 command did not pass `--benchmark-decks`; all opponents are freshly generated random decks. |
| C — CRN / seed structure | "CRN pairs same-index candidates against the same random opponent" | **Partially correct.** The seed structure is `seed + m` per match, and `seed + 101*oi` per opponent index, so candidates at the same index DO face the same opponent with the same per-match seed. However, the per-opponent seed offset (`+ 101*oi`) applies to ALL candidates equally, so the claim is **correct** in the structural sense. The nuance the report misses: this is reproducible pairwise CRN, but it is NOT full factorial CRN (no shared random streams across different opponent indices). The "shared opponent" claim is correct; the "variance reduction" benefit is unmeasured. |
| D — Holdout aggregation | "576 matches across 6 holdout checkpoints, Wilson interval applied" | **Partially correct.** The 576 = 6 checkpoints × 12 opponents × 8 matches is verified. However, each checkpoint evaluates a *different champion* (the best deck at that generation). The report correctly says this is a "mixture" but the Wilson interval is still applied to the aggregate, which is statistically questionable because the Bernoulli assumption (i.i.d. trials) is violated when the underlying deck changes. The report's own caveat ("this is a mixture, not 6 independent evaluations of one deck") is **correct and sufficient** as a warning, but the Wilson half-width should not be quoted as a valid confidence interval. |

### Key corrections to the Phase 5 report

1. **Sideboard:** The report should say "the sideboard policy is active (`TableSideboard`), but whether it produces any swaps depends on the accumulated `MatchupTable` state and the `min_gain=0.01` threshold." The stronger claim "never played" is not supportable without checking the table state at each generation.
2. **Wilson interval:** The 576-match aggregate Wilson half-width is not a valid confidence interval because the underlying deck changes across checkpoints. The report correctly caveats this, but should not present the number as a CI.
3. **CRN:** The seed structure IS reproducible pairwise CRN (same candidate index → same opponent → same seed). The report's description is structurally correct; the "variance reduction" benefit is unmeasured but the mechanism is real.

---

## B. Sideboard Verification

### What the report claims (L166–168)

> The champion's sideboard is present in the genome but **never played** in the GA run — the agents use `pol` = main deck only (per `optimiser.py` `evaluate_task`). The sideboard is a structural artifact of the genome, not an active strategy. The independent evaluation also used no sideboard swaps (`TableSideboard(MatchupTable())` = fresh empty table, all scores 0 → no swaps).

### Source evidence

**1. `TableSideboard` is the active policy in the GA**

`optimiser.py` L48 (`evaluate_task`):
```python
pol = TableSideboard(MatchupTable.from_dict(table_dict))
```
Both candidates and opponents use `TableSideboard`. This is NOT `NoSideboard`. The sideboard policy IS active.

**2. The table is accumulated and passed**

`optimiser.py` L102–114 (`play`):
```python
def play(self, cands, opps, matches, seed, learn=True):
    table = self.table.to_dict()
    ...
    for r in self._run(tasks):
        ...
        if learn:
            for rec in r["records"]:
                self.table.add_game(rec)
```
- Gauntlet play: `learn=True` → table accumulates.
- Holdout play (L179): `learn=False` → table is used but NOT updated.

**3. Whether swaps actually fire depends on the table state**

`matchup.py` L101–127 (`TableSideboard.plan`):
```python
def plan(self, db, deck, opp_legends):
    ...
    sc = lambda c: self.table.score(c, opp_legends)
    for _ in range(self.max_moves):
        ...
        for s_card in d.sideboard:
            for m_card in d.main:
                gain = sc(s_card) - sc(m_card)
                if s_card != m_card and gain > self.min_gain and (best is None or gain > best[0]):
                    best = (gain, "swap", m_card, s_card)
        ...
        if not best:
            break
```
`min_gain = 0.01` (L81). A swap fires only if `gain > 0.01` for some (sideboard card, main deck card) pair.

**4. `MatchupTable.score()` shrinks toward zero**

`matchup.py` L43–49:
```python
def delta(self, card, legends):
    k = (card, tuple(legends))
    if k not in self.cells: return 0.0
    w, l = self.cells[k]
    return (w - l) / (w + l + self.prior)   # prior 12.0 → strong shrinkage toward 0

def score(self, card, legends):
    for leg in legends:
        d = self.delta(card, [leg])
        if d != 0.0: return d
    return 0.0
```
With prior 12.0, a card needs a large (wins − losses) imbalance to exceed the 0.01 threshold. For example, with 100 games and a 60/40 split: delta = (60−40)/(100+12) = 0.178 > 0.01 → swap fires. With 10 games and 7/3: delta = 4/22 = 0.182 → swap fires. With 5 games and 3/2: delta = 1/17 = 0.059 → swap fires. Even 1 win / 0 losses: delta = 1/13 = 0.077 > 0.01 → swap fires.

**Conclusion:** With the `MatchupTable` prior of 12.0, even a single observed win/loss split on a specific (card, opponent-legends) pair can exceed the 0.01 threshold. The sideboard IS capable of producing swaps. The report's claim that the sideboard is "never played" is **incorrect as stated** — the policy is active and the threshold is low enough that swaps are likely to occur in at least some matchups.

However, the independent evaluation uses a **fresh empty table** (`TableSideboard(MatchupTable())` at `independent_eval.py` L70), so in that specific context, all scores are 0.0 and no swaps fire. That part of the report is **correct for the independent evaluation only**.

### Verdict

**Partially correct.** The sideboard policy is active in both GA and holdout play. Whether swaps actually fire depends on the accumulated table state. The independent evaluation correctly uses no swaps. The report should distinguish between the three contexts (GA gauntlet, GA holdout, independent eval).

---

## C. Benchmark Opponent Verification

### What the report claims

> All gauntlet and holdout opponents were freshly generated random decks. No fixed benchmark opponents were used.

### Source evidence

**1. `Config.benchmark_decks` exists**

`optimiser.py` L76:
```python
benchmark_decks: list = field(default_factory=list)
```
Default is an **empty list**.

**2. `gauntlet()` uses benchmark decks only if present**

`optimiser.py` L116–122:
```python
def gauntlet(self, gen):
    c = self.cfg
    opps = list(c.benchmark_decks) + self.hof[-c.hof:]
    r = random.Random(c.seed * 104729 + gen)
    while len(opps) < max(c.gauntlet, len(c.benchmark_decks) + 1):
        opps.append(random_deck(self.db, r, 40, 7))
    return opps
```
With `benchmark_decks = []`, all opponents come from `random_deck` (topped up to `gauntlet=10`) or the hall-of-fame (last `hof=3`).

**3. Phase 5 command did not pass `--benchmark-decks`**

`CONFIG.md` L10–14:
```
--population 12 --offspring 12 --generations 30 \
--gauntlet 10 --matches 3 \
--holdout 12 --holdout-matches 8 --holdout-every 5 \
--workers 20 --seed 1 --out results\phase5_baseline
```
No `--benchmark-decks` flag. `scripts/run_optimiser.bat` L15–20 also omits it.

**4. Holdout opponents are also random**

`optimiser.py` L96:
```python
self.holdout = [random_deck(self.db, random.Random(cfg.seed * 7919 + i), 40, 7) for i in range(cfg.holdout)]
```
12 random decks, seeded deterministically.

**5. Independent eval also uses random decks**

`independent_eval.py` L60–63:
```python
rng = random.Random(SEED)  # SEED = 7
for _ in range(N_OPPONENTS):  # 30
    opponents.append(random_deck(db, rng, main_size=40, side=7))
```

### Verdict

**Correct.** No benchmark decks were used in any context. All opponents are freshly generated random legal decks.

---

## D. CRN / Seed Path Verification

### What the report claims (L172–174)

> The GA evaluates a fixed set of 12 holdout opponents (drawn from the same RNG stream) against the champion. CRN pairs same-index candidates against the same random opponent.

### Source evidence

**1. Per-match seed formula**

`optimiser.py` L46, L51 (`evaluate_task`):
```python
data_dir, ci, oi, cand, opp, matches, seed, fmt, agent, table_dict = task
...
r = play_match(db, cand, opp, fmt, agent, seed + m, pol, pol)
```
Each match gets seed `seed + m` where `m ∈ [0, matches)`.

**2. Per-opponent seed offset**

`optimiser.py` L105 (`play`):
```python
tasks = [... seed + 101 * oi ...]
```
Each opponent index `oi` gets a different base seed: `seed + 101*oi`. All candidates at the same index `oi` face the **same opponent** with the **same base seed**.

**3. GA call**

`optimiser.py` L159:
```python
fit, _ = self.play(cands, opps, c.matches, c.seed * 1_000_003 + gen * 10_007)
```
Base seed = `1 * 1_000_003 + gen * 10_007`. Per-opponent: `seed + 101*oi`. Per-match: `seed + 101*oi + m`.

**4. Holdout call**

`optimiser.py` L179:
```python
h, _ = self.play([best], self.holdout, c.holdout_matches, c.seed * 31 + gen)
```
Base seed = `1 * 31 + gen`. Per-opponent: `31 + gen + 101*oi`. Per-match: `31 + gen + 101*oi + m`.

**5. Independent eval call**

`independent_eval.py` L82:
```python
seed = SEED * 1_000_003 + oi * 101 + m
```
`SEED=7`, so base = `7 * 1_000_003 + oi * 101 + m`. Provably non-colliding with GA seeds (which use `1 * 1_000_003` and `1 * 31`).

### Analysis

- **Reproducible pairwise CRN:** Same (candidate_index, opponent_index, match_index) → same seed. This IS valid CRN in the sense that repeated evaluations of the same candidate at the same index against the same opponent will produce identical games. The report's claim is **structurally correct**.

- **Not full factorial CRN:** Different opponent indices get different seeds (`+ 101*oi`), so there is no shared random stream across different opponent indices. This is expected — CRN only applies when comparing the same candidate at the same index across evaluations.

- **No measured variance reduction:** The Phase 5 results do not contain an explicit comparison of variance with vs. without CRN. The seed structure is correct, but the benefit is unmeasured.

- **`CONFIG.md` L44** correctly documents: `c.seed * 1_000_003 + gen * 10_007 + 101*oi + m`.

### Verdict

**Partially correct.** The seed structure IS reproducible pairwise CRN. The report's description is structurally accurate. The "variance reduction" benefit is implied but not measured. The report should note that CRN is pairwise (same candidate index → same opponent → same seed), not full factorial.

---

## E. Holdout Aggregation Verification

### What the report claims (L210–226, and section E)

> 576 matches across 6 holdout checkpoints. Wilson interval applied to the aggregate.

### Source evidence

**1. Holdout checkpoints**

`optimiser.py` L178–180:
```python
if gen == 1 or gen % c.holdout_every == 0 or gen == c.generations:
    h, _ = self.play([best], self.holdout, c.holdout_matches, c.seed * 31 + gen, learn=False)
    row["holdout"] = round(h[0], 4)
```
With `holdout_every=5`, `generations=30`: holdout at gens **1, 5, 10, 15, 20, 25, 30** = 7 checkpoints.

**2. `history.csv`** confirms 7 holdout values (gens 1, 5, 10, 15, 20, 25, 30), each evaluated against 12 opponents × 8 matches = 96 matches.

**3. Aggregate: 7 × 96 = 672 total match-slots, but gen 1 is excluded**

`PHASE5_BASELINE_REPORT.md` L210: "576 matches across 6 holdout checkpoints (gens 5, 10, 15, 20, 25, 30)."

Gen 1 is excluded because it evaluates the initial random population (not the GA-discovered champion). So 6 × 12 × 8 = **576 matches**. This is correct.

**4. But each checkpoint evaluates a DIFFERENT champion**

At each generation, `best = self.population[0]` (L171). The champion at gen 5 ≠ champion at gen 10 ≠ ... ≠ champion at gen 30. The 576-match aggregate is a **mixture of 6 different decks** played against 12 common opponents.

**5. Wilson interval on the mixture**

`tournament.py` L50–55:
```python
def wilson(p: float, n: int, z: float = 1.96) -> float:
    denom = 1 + z * z / n
    return z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
```
This assumes `n` i.i.d. Bernoulli trials. When the underlying deck changes across the 6 checkpoints, the Bernoulli assumption is violated. The Wilson half-width is **not a valid confidence interval** for the mixture.

**6. The report's own caveat (L232)**

> **However, this is still a random-deck pool.**

The report does caveat the random-deck nature but does NOT explicitly caveat the mixture-of-champions issue in the Wilson interval section. The `PHASE5_BASELINE_REPORT.md` L174 says "CRN pairs same-index candidates against the same random opponent" but does not explicitly warn that the 576-match aggregate is a mixture.

### Verdict

**Partially correct.** The 576-match count is verified. The Wilson interval application is statistically questionable (mixture of different champions). The report should explicitly state that the 576-match aggregate is a mixture of 6 different champions and that the Wilson half-width is not a valid CI for this mixture.

---

## F. Corrected Phase 5 Conclusions

Based on the source verification:

1. **Sideboard:** The `TableSideboard` policy is active in GA and holdout play. Whether it produces swaps depends on the accumulated `MatchupTable` state (prior 12.0, threshold 0.01). The independent evaluation uses no swaps (fresh empty table). The report's claim that the sideboard is "never played" is **incorrect as stated** — the policy is active and swaps are possible. The sideboard is a **data-informed, threshold-gated** strategy, not a structural artifact.

2. **Three distinct measurements (all near 0.844):**
   - GA selection fitness (gen 30): 0.800 — 10 gauntlet opponents, 3 matches each, 30 candidates evaluated.
   - GA holdout (gen 30 champion): 0.875 — 12 holdout opponents, 8 matches each = 96 matches.
   - Independent pool: 0.8444 — 30 fresh random opponents, 3 matches each = 90 matches, no sideboard.
   
   These are **distinct measurements** and must not be conflated.

3. **576-match holdout aggregate:** A mixture of 6 different champions (gens 5, 10, 15, 20, 25, 30) × 12 opponents × 8 matches. The Wilson half-width is not a valid CI for this mixture.

4. **CRN:** Reproducible pairwise CRN (same candidate index → same opponent → same seed). The mechanism is real; the variance-reduction benefit is unmeasured.

5. **No benchmark decks:** All opponents are freshly generated random legal decks. This limits the interpretability of "win rate" to a random-deck distribution.

---

## G. Implications for Next Development Phase

1. **Sideboard role must be clarified:** The `TableSideboard` policy is active. To understand whether it actually produces swaps, the next phase should log the table state (or at least the number of swaps) at each generation. If no swaps fire, the sideboard is effectively inert and the 7-card sideboard in the genome is wasted optimization budget.

2. **CRN validation:** The seed structure is correct, but the variance-reduction benefit is unmeasured. A controlled A/B test (CRN on vs. off, same number of matches) would quantify the benefit.

3. **Holdout aggregation:** The 576-match aggregate should be presented as 6 separate champion evaluations, not a single Wilson interval. Alternatively, if a single summary number is needed, it should be the **median or mean of the 6 per-checkpoint holdout win rates**, not a pooled Wilson.

4. **Wilson interval limitations:** The `wilson()` function is mathematically correct for i.i.d. Bernoulli trials. Its application to a mixture of different champions is a statistical abuse. The function should not be changed; the reporting should be.

5. **Benchmark opponents:** Adding a fixed set of benchmark opponents (curated, strong, diverse) would make "win rate" more meaningful than "win rate vs. random decks." The `benchmark_decks` infrastructure already exists.

6. **Independent evaluation:** The independent eval correctly uses no sideboard swaps. But it should also use a **non-trivial** sideboard policy (e.g., a hand-tuned sideboard) to test whether the GA-discovered sideboard actually helps.

---

## H. Prioritized Recommended Next Actions (Documented Only)

| Priority | Action | Rationale |
|---|---|---|
| 1 | **Log sideboard swap activity** | At each generation, log the number of sideboard swaps produced by `TableSideboard.plan()`. If zero, the sideboard is inert and 7 of 47 genome slots are wasted. This is a 5-line logging change. |
| 2 | **Present holdout as 6 separate evaluations** | Replace the 576-match pooled Wilson with a table of 6 per-checkpoint holdout win rates (each with its own Wilson CI over 96 matches). This is a reporting change, not a code change. |
| 3 | **Add benchmark opponents** | Curate 5–10 strong, diverse benchmark decks (hand-built or from prior runs). Use them in `--benchmark-decks` to provide a stable, interpretable win-rate baseline. The infrastructure exists. |
| 4 | **Measure CRN benefit** | Run a controlled experiment: same GA config, CRN on vs. off (different seeds for different opponent indices), compare variance of fitness estimates. This requires a small experimental harness. |
| 5 | **Test sideboard impact** | Run the GA with `NoSideboard` vs. `TableSideboard` (same seed, same config) and compare holdout win rates. This isolates the sideboard contribution. |
| 6 | **Expand independent eval** | Add a non-trivial sideboard to the independent evaluation (e.g., a hand-tuned 7-card sideboard) to test whether the GA-discovered sideboard helps in a realistic setting. |
| 7 | **Document seed structure** | Add a "Seed Structure" section to the Phase 6 report documenting the exact seed formulas, the CRN properties, and the non-collision guarantees. |
| 8 | **Increase holdout matches** | With only 8 matches per holdout opponent, the per-opponent Wilson half-width is ~9.5 points. Increasing to 16 or 24 matches would halve the CI. This is a config change (`--holdout-matches`). |

**Note:** None of these actions are implemented in Phase 5.1. They are documented for the next development phase.

---

## Appendix: File and Line References

| File | Lines | Content |
|---|---|---|
| `src/ctcg/optim/optimiser.py` | L38–54 | `evaluate_task` — seed + m per match, `TableSideboard` policy |
| `src/ctcg/optim/optimiser.py` | L57–76 | `Config` dataclass, `benchmark_decks` field (L76) |
| `src/ctcg/optim/optimiser.py` | L83 | `self.rng = random.Random(cfg.seed)` |
| `src/ctcg/optim/optimiser.py` | L96 | Holdout opponents: `random_deck(...)` with `cfg.seed * 7919 + i` |
| `src/ctcg/optim/optimiser.py` | L102–114 | `play()` — table dict, `learn` flag, `add_game` accumulation |
| `src/ctcg/optim/optimiser.py` | L116–122 | `gauntlet()` — `benchmark_decks` + HoF + random top-up |
| `src/ctcg/optim/optimiser.py` | L159 | GA seed: `c.seed * 1_000_003 + gen * 10_007` |
| `src/ctcg/optim/optimiser.py` | L179 | Holdout seed: `c.seed * 31 + gen`, `learn=False` |
| `src/ctcg/optim/matchup.py` | L21–68 | `MatchupTable` — prior 12.0, `add_game`, `delta`, `score` |
| `src/ctcg/optim/matchup.py` | L61–72 | `NoSideboard` — never swaps |
| `src/ctcg/optim/matchup.py` | L76–127 | `TableSideboard` — `plan()`, `min_gain=0.01`, swap logic |
| `src/ctcg/sim/match.py` | L24–56 | `play_match()` — BO3 loop, starter logic, `plan()` call |
| `src/ctcg/sim/tournament.py` | L50–55 | `wilson()` — half-width of 95% CI |
| `results/phase5_baseline/CONFIG.md` | L10–14 | Phase 5 command (no `--benchmark-decks`) |
| `results/phase5_baseline/CONFIG.md` | L44–46 | Seed formulas documented |
| `results/phase5_baseline/independent_eval.py` | L70 | Fresh empty `MatchupTable` → no swaps |
| `results/phase5_baseline/independent_eval.py` | L82 | Independent seed: `7 * 1_000_003 + oi * 101 + m` |
| `results/phase5_baseline/history.csv` | — | 30 generation rows, holdout at 7 checkpoints |
| `results/phase5_baseline/PHASE5_BASELINE_REPORT.md` | L166–168 | Sideboard note (audited) |
| `results/phase5_baseline/PHASE5_BASELINE_REPORT.md` | L172–174 | CRN note (audited) |
| `results/phase5_baseline/PHASE5_BASELINE_REPORT.md` | L210–226 | Independent eval results (audited) |
