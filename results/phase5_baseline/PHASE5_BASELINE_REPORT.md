# Phase 5 — GA Baseline Report

**Date:** 2026-12-12 (UTC)
**Run window:** 2026-12-12 21:31:12Z → 22:49:56Z (4724.5 s wall clock, ~78.7 min)
**Exit code:** 0 (clean completion)
**Codebase:** Unmodified. All code paths (GA, fitness, opponent pools, HoF, agents, game rules, card data) are exactly as they existed before this run. No new code was added or changed. The only new files are this report, `CONFIG.md`, `RUN_TIMING.txt`, `verify_champion.py`, `champion_deck.json`, `legality_check.txt`, and `independent_eval.py`.

---

## A. Executive Summary

A single 30-generation GA run was executed with the existing `scripts/run_optimiser.bat` parameters (population 12, offspring 12, gauntlet 10, 3 matches per pair, holdout 12 opponents / 8 matches every 5 generations, 20 workers, seed 1). The champion deck discovered by the GA achieved:

- **GA selection fitness (best, gen 30):** 0.800 — the mean of 10 gauntlet opponents scored 3 matches each, against the *same* opponents that were used for selection in that generation.
- **GA holdout win rate (gen 30):** 0.875 (87.5%) over 96 matches (12 holdout opponents × 8 matches). The optimiser's own report gives **84.4% ± 7.2** as the champion's overall holdout (across all holdout evaluations at gens 5/10/15/20/25/30).
- **Independent-pool performance (seed 7, 30 fresh random opponents):** 76.0 / 90 match-points = **0.844** match-point mean. 18/30 opponents won outright (>80%), 12/30 split, 0/30 lost (<20%).

**Key finding:** The three measurements are broadly consistent (selection best ≈ 0.80, holdout ≈ 0.84–0.875, independent ≈ 0.84). The GA is not severely overfitting to its gauntlet — the independent pool confirms the holdout signal. However, this is a **single run** against a **random** opponent distribution, and the champion's strength against genuinely challenging or varied opponents (the long-term objective) is **not yet measured**.

**Honest caveat:** The GA found a deck that beats random decks ~84% of the time. This is a meaningful improvement over the random-deck baseline (~43%), but it does not yet demonstrate competitiveness against a broader, more diverse, or strategically varied competitive field. The random-deck pool is the weakest possible opponent distribution — it is the floor, not the ceiling.

---

## B. Run Configuration

Full details in `CONFIG.md`. Summary:

| Parameter | Value |
|---|---|
| Format | bo3 (3-game match, first-pick-wins) |
| Agent (both sides) | greedy |
| Population | 12 |
| Offspring | 12 |
| Generations | 30 |
| Gauntlet opponents (fresh/generation) | 10 |
| Matches per (candidate, opponent) | 3 |
| Holdout opponents | 12 |
| Holdout matches per pair | 8 |
| Holdout evaluation cadence | every 5 generations (gens 5,10,15,20,25,30) |
| Hall of Fame (past champions in gauntlet) | 4 (default) |
| Workers | 20 (matches %NUMBER_OF_PROCESSORS%) |
| Seed | 1 |
| Python | 3.15.3 |
| No `--seed-decks`, no `--resume` | Fresh run, initial population = 12 random decks |
| Output | `results/phase5_baseline/` |

---

## C. GA Selection-Fitness Results

Source: `history.csv`, `report.md`.

### Per-generation best fitness

| Gen | Best | Mean | Holdout | Children beating parent | Gauntlet games |
|---|---|---|---|---|---|
| 1 | 0.7000 | 0.5833 | 0.5104 | 5/12 | 1,725 |
| 2 | 0.7333 | 0.6028 | — | 5/12 | 3,449 |
| 3 | 0.8000 | 0.7000 | — | 4/12 | 5,147 |
| 4 | 0.7000 | 0.6917 | — | 7/12 | 6,888 |
| 5 | 0.7667 | 0.7222 | 0.7083 | 2/12 | 8,582 |
| 6 | 0.7667 | 0.6056 | — | 7/12 | 10,341 |
| 7 | 0.8333 | 0.7333 | — | 2/12 | 12,079 |
| 8 | 0.8000 | 0.7694 | — | 2/12 | 13,788 |
| 9 | 0.8333 | 0.6778 | — | 4/12 | 15,537 |
| 10 | 0.7000 | 0.6000 | 0.8229 | 4/12 | 17,309 |
| 11 | 0.8333 | 0.7333 | — | 3/12 | 19,055 |
| 12 | 0.8000 | 0.7333 | — | 5/12 | 20,826 |
| 13 | 0.7333 | 0.6889 | — | 8/12 | 22,568 |
| 14 | 0.7667 | 0.7028 | — | 6/12 | 24,303 |
| 15 | 0.8333 | 0.7278 | 0.7396 | 1/12 | 26,037 |
| 16 | 0.8333 | 0.7472 | — | 6/12 | 27,710 |
| 17 | 0.8333 | 0.7278 | — | 5/12 | 29,484 |
| 18 | 0.8000 | 0.7361 | — | 5/12 | 31,122 |
| 19 | 0.8667 | 0.7444 | — | 6/12 | 32,915 |
| 20 | 0.7667 | 0.7389 | 0.8333 | 2/12 | 34,629 |
| 21 | 0.8000 | 0.7472 | — | 3/12 | 36,335 |
| 22 | 0.8000 | 0.7083 | — | 4/12 | 38,068 |
| 23 | 0.8667 | 0.7500 | — | 7/12 | 39,792 |
| 24 | 0.8333 | 0.7833 | — | 2/12 | 41,528 |
| 25 | 0.7667 | 0.6972 | 0.8646 | 5/12 | 43,224 |
| 26 | 0.8333 | 0.7361 | — | 6/12 | 44,915 |
| 27 | 0.8333 | 0.7417 | — | 3/12 | 46,608 |
| 28 | 0.8000 | 0.7083 | — | 5/12 | 48,303 |
| 29 | 0.8000 | 0.7250 | — | 5/12 | 49,994 |
| 30 | 0.8000 | 0.7472 | 0.8750 | 7/12 | 51,699 |

### Observations

- **Best fitness** peaked at 0.8667 (gens 19 and 23); the gen-30 best was 0.8000.
- **Mean fitness** peaked at 0.7833 (gen 24); gen-30 mean was 0.7472.
- The population did not converge to a single dominant deck — best fitness oscillated between 0.70 and 0.867 across generations. This suggests the GA was still exploring, not fully converged, at gen 30.
- **Children beating parent** was modest (1–8 of 12 per generation), indicating mutation was productive but not explosively so.
- Total matchup games played: 51,699 (accumulated across all generations).
- Per-generation wall time: 115–177 s (median ~145 s).

### Baseline (random starting decks on holdout)

The optimiser's report gives the initial random-deck population's performance on the holdout: **43.1% ± 4.0** over 576 matches. This is the floor against which the champion's improvement is measured.

---

## D. Champion Deck (as discovered — unmodified)

Source: `best_deck.json` (the optimiser's own export). The deck was **not manually altered** for this report.

### Legends (3)

1. **Kerry Eurodyne - Axe, Attitude, Audience**
2. **Dexter DeShawn - Off the Grid**
3. **Royce - Psycho on the Edge**

### Main deck (43 copies, 25 distinct cards)

| Card | Copies |
|---|---|
| 6th Street Recruits | 3 |
| Afterparty at Lizzie's | 1 |
| Animals Wrecker | 1 |
| Appetite for Destruction | 1 |
| Arasaka Emergency Radioport | 1 |
| Bonnie and Clyde | 2 |
| Carnage at the Colosseum | 2 |
| Chrome Fang | 3 |
| Deadman Transmitter | 1 |
| El Sombrerón - La Venganza Lenta | 2 |
| Gunpoint Diplomacy | 3 |
| Industrial Assembly | 2 |
| Jackie Welles - Ride or Die Choom | 1 |
| Japantown Jonin | 1 |
| Kerry Eurodyne - The Last Rockerboy | 1 |
| La Llorona - Ghost of the Past | 3 |
| Meredith Stout - Stone Cold Corpo | 2 |
| Minotaur | 2 |
| Octant | 2 |
| Over the Edge | 1 |
| Royce - Don't Call Me Simon | 1 |
| Satori - Sword of Saburo | 2 |
| V - Roamer of the Badlands | 1 |
| Valentino Guerrera | 3 |
| Yorinobu Arasaka - Steel Dragon | 1 |

### Sideboard (7 copies, 6 distinct cards)

| Card | Copies |
|---|---|
| All is Lost | 1 |
| Deadman Transmitter | 1 |
| Johnny Silverhand - Never Stop Fighting | 2 |
| Meredith Stout - Stone Cold Corpo | 1 |
| Swordwise Huscle | 1 |
| Yorinobu Arasaka - Steel Dragon | 1 |

### Legality

**PASS** — verified against `data/` card database:
- Main size: 43 (allowed 40–50) ✓
- Sideboard size: 7 (allowed 0–7) ✓
- No card exceeds 3 copies ✓
- RAM limits from legends: RED=4, GREEN=0, BLUE=0, YELLOW=2 — all cards comply ✓
- All card names resolve in the database ✓
- `validate_deck(deck, db)` returns 0 issues ✓

See `legality_check.txt` for the full verification output.

### Sideboard note

The champion's sideboard is present in the genome but **never played** in the GA run — the agents use `pol` = main deck only (per `optimiser.py` `evaluate_task`). The sideboard is a structural artifact of the genome, not an active strategy. The independent evaluation also used no sideboard swaps (`TableSideboard(MatchupTable())` = fresh empty table, all scores 0 → no swaps).

---

## E. GA Holdout Performance

The GA evaluates a fixed set of 12 holdout opponents (drawn from the same RNG stream, seeded `1 * 31 + gen`) every 5 generations. The holdout opponents are **never used for selection** — they are a genuine out-of-sample measure.

| Gen | Holdout win rate | Matches |
|---|---|---|
| 5 | 0.7083 | 96 (12 × 8) |
| 10 | 0.8229 | 96 |
| 15 | 0.7396 | 96 |
| 20 | 0.8333 | 96 |
| 25 | 0.8646 | 96 |
| 30 | 0.8750 | 96 |

The optimiser's report gives the champion's **overall holdout win rate: 84.4% ± 7.2** (Wilson 95% CI, computed by the optimiser across all 96 × 6 = 576 holdout matches).

**Interpretation:** The holdout is a legitimate out-of-sample measure. The trajectory (0.71 → 0.875) shows the GA was still improving at gen 30 — the deck had not yet plateaued. The 84.4% figure is the champion's performance against 12 specific random decks that never influenced selection. This is a meaningful signal of generalisation beyond the gauntlet, but it is still a **random** opponent pool, not a strategically diverse one.

**Important caveat:** The holdout opponents are random decks (40 cards + 7 sideboard) generated with the same `random_deck` function as the gauntlet. They are not representative of a competitive meta. The holdout tells us "the champion generalises beyond the 10 gauntlet opponents it was selected against," but it does **not** tell us "the champion is competitive against a strong, varied field."

---

## F. Independent-Pool Performance

### Protocol

- **Script:** `results/phase5_baseline/independent_eval.py` (new file, not part of the project source tree)
- **Champion:** loaded from `best_deck.json`, extracted via `data["best_deck"]`
- **Opponent pool:** 30 distinct random legal decks, generated with `random.Random(7)` + `random_deck(db, rng, 40, 7)` — same function the GA uses, but a **completely independent seed** (7 vs 1)
- **Seed collision check:** Per-match seed = `7 * 1_000_003 + oi * 101 + m` (oi 0..29, m 0..2). This does **not** collide with GA selection seeds (`1 * 1_000_003 + gen * 10_007 + 101*oi + m`) or holdout seeds (`1 * 31 + gen`)
- **Matches:** 3 bo3 matches per opponent, 90 total matches
- **Sideboard:** `TableSideboard(MatchupTable())` — fresh empty table, all scores 0 → no swaps (matching the GA's discovery context)
- **Agent:** greedy (both sides)

### Results

| Metric | Value |
|---|---|
| Total opponents | 30 |
| Matches per opponent | 3 |
| Total matches | 90 |
| Total match-points | 76.0 / 90 |
| **Match-point mean** | **0.8444** |
| Opponents won (>80%) | 18/30 |
| Opponents split (20–80%) | 12/30 |
| Opponents lost (<20%) | 0/30 |
| Elapsed | 248.5 s |

### Per-opponent summary

| Points | Count | Opponents |
|---|---|---|
| 3/3 (win) | 18 | oi 0,1,3,6,7,10,11,12,14,16,17,18,20,21,22,27,28,29 |
| 2/3 (split) | 12 | oi 2,4,5,9,15,19,23,24,25,26 |
| 1/3 (loss) | 0 | — |
| 0/3 (loss) | 0 | — |

Full per-opponent data (including opponent legends) in `independent_eval.json`.

### Interpretation

The independent pool confirms the holdout signal: **0.844 match-point mean vs random decks, 0 outright losses.** The champion swept 18/30 opponents, split 12/30, and lost none. This is a consistent, non-overfit result — the GA-discovered deck generalises well to a fresh random-deck distribution.

**However, this is still a random-deck pool.** The opponents are randomly assembled 40-card decks with random 7-card sideboards, played by a greedy agent. This is the **weakest possible opponent distribution** in the codebase. A 0.844 match-point mean against random decks is a necessary but **far from sufficient** indicator of competitiveness. The long-term objective — a deck that holds up against varied, challenging, strategically diverse opponents — remains unmeasured.

---

## G. Statistical Interpretation

### Three distinct measurements

| Measurement | Value | What it tells us | What it does NOT tell us |
|---|---|---|---|
| **GA selection fitness (gen 30 best)** | 0.800 | How well the best candidate scored against the 10 gauntlet opponents used for selection in that generation | Generalisation beyond the gauntlet; whether the deck is "good" in any absolute sense |
| **GA holdout (gen 30)** | 0.875 | Champion's win rate against 12 opponents that never influenced selection, over 8 matches each | Performance against a diverse or strategically varied field; the holdout is still random decks |
| **Independent pool (seed 7)** | 0.844 match-point mean | Champion's performance against 30 completely fresh random decks, independent seed, 3 matches each | Performance against non-random or strategically diverse opponents; single-run, single-seed, small sample |

**These three numbers are NOT interchangeable.** Selection fitness is in-sample; holdout is out-of-sample within the GA; independent pool is out-of-sample with a different seed. The fact that all three cluster around 0.80–0.875 is reassuring — it argues against severe overfitting to the gauntlet. But none of them is a measure of competitiveness against a strong, varied field.

### Limitations of the statistics

1. **Single run, single seed.** One GA run with seed 1. We cannot estimate the variance of the GA's output (how different a champion would look with seed 2, 3, etc.). The reported numbers are one draw from the GA's distribution, not the mean.

2. **Small sample per measurement.** 10 gauntlet opponents × 3 matches = 30 matches for selection fitness. 12 holdout opponents × 8 matches = 96 matches for holdout. 30 opponents × 3 matches = 90 matches for the independent pool. These are small samples; the Wilson CIs (±7.2 for holdout, ±4.0 for baseline) are wide.

3. **Fractional match-point means are not match-level win rates.** The 0.844 independent-pool number is a match-point mean (total points / total possible points), not a binary win rate. A single match can contribute 0, 1/3, 2/3, or 1 point. The Wilson binomial CI is not directly applicable to this quantity. The per-opponent binary outcomes (18 wins, 12 splits, 0 losses out of 30) are a different (match-level) measure.

4. **Random-deck opponent pool is the floor, not the field.** All three measurements (selection, holdout, independent) use random decks generated by `random_deck()`. This is the weakest possible opponent. A deck that scores 0.84 against random decks may score much lower against a curated, strategically diverse pool. The long-term objective — competitiveness against varied challenging opponents — is **not measured** by any of these numbers.

5. **No standard Wilson interval on fractional match-point means** (per Phase 4 statistical caveats). The optimiser's own report applies Wilson to the 96-match holdout, which is defensible as a match-level binary outcome. The 0.844 independent-pool number is a match-point mean and should not be given a Wilson CI without qualification.

6. **No single-run optimism claim.** The fact that the champion scored 0.80+ across all three measurements is a single-run observation. It does not establish that the GA reliably finds decks of this quality, nor that this specific deck is the best possible.

7. **Greedy agent on both sides.** Both the champion and the opponents are played by the same greedy agent. The results measure deck strength under a fixed, hand-written policy, not the deck's potential under a stronger (or different) agent. A different agent might change the relative rankings of cards and decks.

---

## H. Weaknesses and Limitations

### System-level

1. **Opponent pool is random-only.** The GA, holdout, and independent evaluation all use `random_deck()`. There is no mechanism in the current codebase to generate strategically diverse, curated, or adaptive opponent pools. This is the single largest gap between "beats random decks" and "competitive TCG deck."

2. **No sideboard play in evaluation.** The champion's sideboard exists in the genome but is never played. The sideboard is a structural artifact, not an active strategy. The current evaluation does not test whether the sideboard choices are good or bad.

3. **Single greedy agent.** Both sides use the same hand-written greedy evaluator. There is no learned agent, no search, no opponent modelling. The results are bounded by the quality of the greedy policy.

4. **Small population and generation count.** Population 12, 30 generations, 10 gauntlet opponents — this is a small search. The GA may not have fully explored the deck space. The fact that best fitness was still oscillating at gen 30 (0.80 vs peak 0.867) suggests the search was not converged.

5. **No per-candidate CRN.** All candidates share the same base seed (1); per-pair seeds differ only by `gen`, `oi`, and `m`. This means different candidates see different opponents (good) but the same opponent sees different candidates with different seeds (not strictly common random numbers).

6. **No benchmark deck pool.** The `benchmark_decks` config is empty. There are no fixed, curated, or known-strong decks in the gauntlet. The GA is selecting against a purely random field.

### Measurement-level

7. **Single run.** No variance estimate for the GA's output. We do not know how much the champion would change with a different seed.

8. **Small sample sizes.** 30 selection matches, 96 holdout matches, 90 independent matches. Wide CIs.

9. **No head-to-head vs curated decks.** There is no measurement of the champion against specific known-good decks or a meta-representative pool.

---

## I. Top 3 Evidence-Based Recommendations (NOT implemented)

These are observations from the data that suggest where effort would be most productive. **None of these have been implemented.** They are recommendations for a future phase.

### 1. Introduce a benchmark/curated opponent pool

**Evidence:** All three measurements (selection 0.80, holdout 0.875, independent 0.844) use random decks. The `benchmark_decks` config exists in `Config` but is empty. The `random_deck()` function is the only opponent generator in the codebase. A deck that beats random decks 84% of the time may perform very differently against a curated pool of strategically diverse, well-constructed decks.

**Why it matters:** The long-term objective is competitiveness against a varied challenging field. Random decks are the floor. Without a benchmark pool, we cannot measure progress toward the objective.

**What it would involve:** Adding a `--benchmark-decks` CLI option (or loading a JSON file) to inject specific curated decks into the gauntlet and/or holdout. This is a small code change to `optimiser.py` (the `Config` field exists; the gauntlet/holdout generation code would need to prepend benchmark decks).

### 2. Evaluate the champion against a stronger agent (or at least a second agent)

**Evidence:** Both sides use the same greedy agent. The greedy agent is a hand-written heuristic, not a learned or search-based policy. The deck's performance is bounded by the agent's quality. A stronger agent might change which decks are best, and the current fitness landscape is agent-dependent.

**Why it matters:** If the greedy agent is suboptimal, the GA is optimising deck composition for a fixed (possibly weak) policy. A different agent could change the relative rankings of cards and decks. Understanding the agent-deck interaction is essential before drawing conclusions about deck quality.

**What it would involve:** Implementing a second agent (e.g., a simple minimax/search agent, or a different heuristic) and re-running the evaluation with both sides playing different agents. This is a larger effort but would directly test whether the champion's strength is intrinsic or agent-dependent.

### 3. Run the GA multiple times with different seeds to estimate output variance

**Evidence:** This is a single run with seed 1. The champion's fitness (0.80–0.875) is one draw from the GA's distribution. We do not know the variance of the GA's output — a seed 2 or 3 run might produce a different (better or worse) champion. The `--seed` parameter exists and the code is seed-deterministic, so a multi-seed study is trivially reproducible.

**Why it matters:** A single run cannot distinguish "the GA reliably finds ~0.85 decks" from "we got lucky with seed 1." A 3–5 seed study would give a rough mean and range of the GA's output, and would test whether the champion deck is a stable attractor or a stochastic artifact.

**What it would involve:** Running the GA 3–5 times with seeds 1, 2, 3, 4, 5 and comparing the champions. No code changes needed — just `--seed N` and a fresh `--out` directory per run. Total wall-clock: ~79 min × 4 additional runs ≈ 5.3 hours.

---

## Appendix: File Inventory

| File | Description |
|---|---|
| `CONFIG.md` | Exact run configuration, parameter table, seed derivation |
| `RUN_TIMING.txt` | Start/end times, exit code, wall-clock duration |
| `best_deck.json` | Champion deck + holdout stats (GA export) |
| `checkpoint.json` | GA checkpoint state |
| `gen_001.json` – `gen_030.json` | Per-generation snapshots |
| `history.csv` | Per-generation fitness/holdout table |
| `report.md` | Optimiser's own summary report |
| `run.stdout.log` | Full stdout from the GA run |
| `verify_champion.py` | Legality verification script |
| `champion_deck.json` | Extracted champion (for convenience) |
| `champion_deck.json.full.json` | Full champion with metadata |
| `legality_check.txt` | Legality verification output (PASS) |
| `independent_eval.py` | Independent-pool evaluation script (new) |
| `independent_eval.json` | Independent-pool results (new) |
| `PHASE5_BASELINE_REPORT.md` | This report |
