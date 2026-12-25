# Milestone 3 — R1 Observation Programme Report (v1)

**Date:** 2026-12-26
**Status:** DRAFT — **NOT APPROVAL-READY** (see §7 Verdict). This report records the
corrected R1 statistical audit (C1–C4) and the proposed observation programme. It
**does not** approve, schedule, or record execution of any simulation, bootstrap, or
back-test. Nothing in this document implies that back-testing, implementation, or
execution has been approved or completed.

**Grounding rule:** every factual claim below is tagged:

- **[V]** — verified against the source material listed in §9 on 2026-12-25/26
  (plan doc, `CONFIG.md`, `SUMMARY.json`, committed `src/` code, record files).
- **[I]** — inference; an explicit assumption, not verified by source.
- **[P]** — proposed design choice; a recommendation pending approval, not a fact.

No simulation, bootstrap, or back-test was run to produce this report. No plan,
source, test, CSV, data, or simulator-configuration file was modified.

## 1. Executive summary

The R1 finding (recorded read-only in `milestone_3_plan_v1.md` §5.1–5.4, accepted
2026-12-25) is a **statistical-correctness audit**, not an implementation change. Its
corrected conclusions, carried into this report:

1. **C1 — directional diagnostic.** The 27-pair sideboard lift is summarized by an
   exact one-sided sign test (critical value K ≥ 19 of n = 27 non-zero contrasts;
   exact p = 0.026119) used **descriptively**. It is a null test on P(positive
   estimated contrast), **not** evidence about a latent population median, and its
   directional-consistency rate (DCR) is model-dependent (§2).
2. **C2 — variance structure.** Super-population and fixed-pool estimators are
   distinct and **must never be added together** (§3).
3. **C3 — coverage.** A 27-pair percentile bootstrap is **not** automatically a
   calibrated 95% CI. Pseudo-coverage must be established by an outer loop of
   **B = 10,000 pseudo-experiments × M = 2,000 inner bootstrap replicates**, with
   reference truth defined as finite-population pseudo-truth (§4).
4. **C3 — compatibility.** No existing historical record file is an **EXACT**
   configuration match for the C0/C1 arms: every arm/file combination is
   **PARTIAL** or **INCOMPATIBLE** (§5).
5. **C3 — paired contrast.** The paired C1−C0 contrast **cannot be performed with
   the existing historical records**; the sb-frame and nosb-frame occupy disjoint
   cell sets (§6).
6. **C4 — new design.** Design A (27 pairs × 8 cells = 216 cells; T1 = 432,
   T2 = 1,728, T3 = 10,584 matches) is the proposed observation design; Design B is
   a weaker alternative, demoted (§8).
7. **Verdict.** The corrected design is sufficient in principle, but the programme
   is **not approval-ready** pending the six open items in §9 (§10).

## 2. C1 — Directional diagnostic on the 27 paired contrasts

### 2.1 Data structure [V]

The EOR 2026 Chicago holdout pool contains **27 decks** (27 distinct deck
identities / 27 `deck_sha256` values in each record file) [V — `CONFIG.md`,
`SUMMARY.json`, record characterization]. The historical baseline records each
candidate in both seat orders against the fixed reference agent `greedy`, with
**5 repeats per (deck, opponent-deck, seat) cell per agent**, i.e. 1,620 matches
per file, 6 candidate agents × 270 matches each [V — `c3_agents.py`
characterization of `records_bo3_sb.jsonl` / `records_bo3_nosb.jsonl`; `CONFIG.md`
`--repeats 5`].

The paired contrast under discussion pairs, for each of the **27 deck-pairs**, the
candidate outcome under the C1-sideboard arm against the C0 no-sideboard arm,
yielding **27 pair-level contrasts** on a **54-cell** (27 pairs × 2 arms) layout,
each cell comprising whole BO3 matches (5 historical repeats) [V — structure per
plan §5 and record characterization].

### 2.2 Exact sign test — corrected specification [V]

- Test statistic: K = number of **positive** estimated pair contrasts, n = 27
  non-zero contrasts.
- Null: P(positive estimated contrast) = 1/2 (symmetry of the estimation
  procedure under the null); **not** a claim about a latent population median.
- Critical value: **K ≥ 19** (one-sided), exact p = **0.026119**
  (= Σ_{k=19}^{27} C(27,k) / 2^27), verified by direct computation
  [V — `final_verify.py`: p(K≥17) = 0.123894, p(K≥18) = 0.061039,
  p(K≥19) = 0.026119].
- Interpretation: **descriptive directional-consistency diagnostic** for this
  fixed pool only. No inference to an unobserved deck population is made. [P]

### 2.3 Directional-consistency rate (DCR) — model-dependent [I]

DCR = P(Bin(27, φ) ≥ 19) where φ = Φ(δ/σ_eff); it depends on the assumed
signal-to-noise ratio δ/σ_eff and is therefore **not a property of the data
alone** [I — `final_verify.py` table]:

| δ/σ_eff | φ | DCR |
|---------|--------|---------|
| 0.00    | 0.5000 | 0.02612 |
| 0.25    | 0.5987 | 0.18034 |
| 0.50    | 0.6915 | 0.53876 |
| 1.00    | 0.8413 | 0.98042 |
| 2.00    | 0.9772 | 1.00000 |

The DCR is reported only as a model-conditional sensitivity, never as an
estimated property of the real deck population. [P]

## 3. C2 — Variance structure (corrected)

### 3.1 The two estimators are distinct; never add both [V]

Let n = 27 pairs, r = repeats per cell. The two valid estimators of the variance
of the mean pair-contrast estimator are:

- **Super-population:** V̂_super = s²_D / n, where s²_D is the sample variance of
  the n pair-level effects. Unbiased for the population variance of pair effects
  under the super-population model. [V — derivation verified in `final_verify.py`]
- **Fixed-pool:** V̂_fixed = (1/n²) Σᵢ v̂ᵢ, with per-cell v̂ᵢ = s²_{d,i} / r.
  Conditional on the 27 realized pairs being the entire population of interest.
  [V — derivation verified in `final_verify.py`]

These answer **different questions** and apply under **different resampling
models**. The earlier (pre-correction) error was adding both terms; the corrected
rule is: **exactly one, chosen by the resampling model in use** (§4.1). [V]

### 3.2 Independent arms vs. common random numbers [I]

- **Default:** treat the C1 and C0 arms as **independent** within a pair.
- **CRN pairing** (identical seeds across arms within a cell) is permissible only
  when **explicitly specified in the run configuration AND validated** for the
  particular contrast, because:
  Var_crn − Var_ind = −(2/n²) Σᵢ Cov(C1ᵢ, C0ᵢ), i.e. CRN is better iff the
  mean within-pair covariance is positive and **worse** if it is negative. There
  is no fixed ordering. [I — algebra verified in `final_verify.py`]
- Working assumptions (explicit, unverified): intra-pair ICC ρ ≈ 0.5 and
  per-pair contrast SD σ_pair ≈ 0.3. [I]

## 4. C3 — Bootstrap coverage and back-test design (corrected)

### 4.1 Resampling hierarchy [V/P]

Two resampling models are defined; each fixes which variance estimator (§3.1) is
appropriate and what the CI targets:

1. **Super-population model.** Resample the **27 complete pairs** with
   replacement (pair-only resampling). CI target: the population of deck-pair
   effects that generated the observed pairs. Variance: V̂_super. [P — proposed
   as the primary inference target for the sideboard lift]
2. **Fixed-pool model.** Retain **all 54 cells**; resample **whole BO3 matches**
   within cells (5 historical repeats per agent/cell; for a single agent,
   r = 5). **Never split games** within a BO3 match — games are dependent
   (loser-starts rule, revealed Legends, sideboard state), so a match is the
   atomic unit. CI target: the 27 fixed realized pairs only. Variance:
   V̂_fixed. [P — supported by the match mechanics in `src/ctcg/sim/match.py`
   (loser of each game chooses the next starter via `pick_first`; no unmodelled
   heuristic in the historical runs, `SUMMARY.json` `pick_first`)]

Additionally: **leave-one-pair-out** sensitivity is retained as a diagnostic for
both models. [P]

### 4.2 A 27-pair percentile bootstrap is NOT automatically a 95% CI [V]

With n = 27 pairs, the 27-pair percentile bootstrap is an approximation whose
actual (pseudo-)coverage depends on the resampling model, the pair-effect
distribution, and n. It **cannot be assumed calibrated**. Calibration must be
**back-tested** per arm before any CI from this procedure is relied on
(§4.3). [V — audit conclusion C3]

### 4.3 Back-test specification (coverage) [P]

- **Reference truth:** for each pseudo-experiment, the truth is the
  **finite-population pseudo-truth** — the contrast computed on the finite pool
  (or its resampled super-population) under the specified resampling model —
  **not** an independently known population parameter. This is a stated
  limitation: pseudo-coverage is model-internal. [V — audit conclusion C3]
- **Outer loop:** B = **10,000** pseudo-experiments, each generated from the
  specified empirical resampling model (one of §4.1).
- **Inner loop:** M = **2,000** bootstrap replicates within each pseudo-experiment
  to build the CI that is then checked against the pseudo-truth.
- **Metric:** empirical pseudo-coverage = fraction of the B CIs containing the
  pseudo-truth, with a Monte-Carlo SE of ≈ √(0.25/B) ≈ 0.005 at 95% coverage.
  Nominal target 95%; **pre-registered pass band to be set at approval** (open
  item, §10). [P]
- **Explicit rejection:** the claim "10,000 bootstrap replicates on **one**
  dataset ⇒ a 95% CI" is **rejected**. Inner replicates approximate one
  procedure's CI; coverage is a property of the whole procedure evaluated over
  repeated pseudo-experiments. [V — audit conclusion C3]

**C3.3 — Outer-loop scope (final, exact wording):**

> Empirical pseudo-coverage is estimated by the outer loop over B pseudo-experiments. This evaluates the procedure's behaviour under the specified empirical resampling model; it does not independently establish nominal 95% coverage under the unknown real-world data-generating process.

### 4.4 Determinism and seed scheme (context) [V]

Historical seeds: `seed = 100_000 + pass_idx·1_000_000 + agent_idx·100_000 +
pair_idx·1_000 + seat·10 + repeat` (warm-up base `5_000_000`), with
`PYTHONHASHSEED=0` fixed for the run [V — `src/ctcg/sim/eval_pool.py`
`SEED_BASE = 100_000`, `WU_BASE = 5_000_000`, `_seed()`; `SUMMARY.json`
`seeds`; `CONFIG.md` command block]. Observed seed ranges in the record files:
nosb-frame ≈ 1.1M–1.626M, sb-frame ≈ 2.1M–2.626M [V — record characterization].

## 5. C3 — Configuration compatibility (corrected classification)

### 5.1 Arm definitions under audit [V]

Per the bounded paired evaluation contract (`src/ctcg/optim/paired_report.py`;
plan §10.5), the two arms being compared are:

- **C0:** candidate plays **NoSideboard** vs. an opponent that plays
  **NoSideboard** (fixed opponent policy).
- **C1:** candidate plays **TableSideboard** vs. an opponent that plays
  **NoSideboard** (fixed opponent policy — the opponent does *not* sideboard).

Sideboard policies available in the codebase: `NoSideboard` and
`TableSideboard` (matchup table with prior = 12.0 shrinkage)
[V — `src/ctcg/optim/matchup.py`].

### 5.2 Historical frames vs. arms [V]

| Frame | File | Deck geometry | Policy (both players) | Compatibility vs C0 | Compatibility vs C1 |
|-------|------|---------------|------------------------|---------------------|---------------------|
| nosb | `records_bo3_nosb.jsonl` | **same-deck** (0 cross-deck matches) | NoSideboard / NoSideboard | **PARTIAL** — correct policies, wrong deck geometry; on same-deck play every matchup delta is exactly zero and no swap is ever legal, so the C0 cell is not a valid arm instance in the cross-deck sense | **INCOMPATIBLE** — candidate does not sideboard |
| sb | `records_bo3_sb.jsonl` | **cross-deck** (1,620/1,620) | TableSideboard / TableSideboard | **INCOMPATIBLE** — both arms require the opponent fixed at NoSideboard; here the opponent sideboards | **INCOMPATIBLE** — opponent policy is TableSideboard, not the fixed NoSideboard the C1 arm requires |

[V — `SUMMARY.json` protocol block; `eval_pool.py` pass descriptions; record
characterization (same/cross counts)]

### 5.3 Classification result [V]

- **No EXACT configuration match** exists between any arm and any existing
  file. Every arm/file combination is **PARTIAL** or **INCOMPATIBLE**.
- **Five missing-evidence items** preventing an EXACT classification:
  1. **Candidate agent identity** for the audited arm (the historical files
     contain 6 different candidate agents; an arm must name one).
  2. **Opponent agent + policy** (historical opponent is always `greedy`;
     policy fixed to TableSideboard in sb-frame — must be stated per arm).
  3. **Opponent deck identity** (historical opponent deck = (i+1) mod n of the
     pool; an arm must fix the opponent deck per pair).
  4. **Ruleset pin** — record bodies carry **no ruleset field**; the manifest
     records `ruleset_version: "current"` (unpinned) [V — `SUMMARY.json`
     provenance/manifest, record-key sweep `rec_keys.py`].
  5. **Seed formula** for the new run (the historical formula is known, §4.4,
     but a new arm run must state its own). [P]

## 6. C3 — Paired C1−C0 contrast is NOT observable in the existing data

**Finding (corrected, load-bearing):** the paired C1−C0 contrast **cannot be
performed** using the existing historical records, because the two arms live in
**disjoint cell sets**:

- nosb-frame = same-deck / NoSideboard / NoSideboard (C0 policy pair, but
  **same-deck** — not a valid sideboard-relevant cell);
- sb-frame = cross-deck / TableSideboard / TableSideboard (**cross-deck**, but
  **wrong opponent policy** for both arms);
- the sb-frame opponent is `TableSideboard`, whereas the C1 arm requires the
  opponent to remain `NoSideboard`; the nosb-frame opponent geometry is
  same-deck, where the C1 arm's sideboard is vacuous.

There is **no file** containing cross-deck, candidate-sideboard vs.
NoSideboard-opponent matches, and **no file** containing the C0 arm under the
same deck geometry as such C1 matches. Hence no common cell exists on which
C1−C0 could be paired. **Consequence:** the paired contrast and its back-test
require **newly generated common-cell data** (C4, §8). [V — derived from §5.2
facts; audit conclusion C3]

## 7. C4 — New observation design (corrected)

### 7.1 Design A (primary) [P]

- **Unit:** 27 deck-pairs × **8 cells/pair** = **216 cells**. The 8-cell
  factorization (arms × seats × deck ordering) is part of the **Phase 1 arm
  spec** and must be confirmed before execution (open item 1, §10). [P]
- **Arms per cell:** C0 and C1 as defined in §5.1, under an identical opponent
  (agent + policy fixed per arm spec), identical deck ordering, and identical
  seed formula — so that the paired C1−C0 contrast is defined on a **common
  cell** (resolving §6). [P]
- **Whole BO3 matches only**; never split games (§4.1). [P]
- **Tiers** (total matches = 216 × r):

  | Tier | r (matches/cell) | Total matches |
  |------|------------------|---------------|
  | T1 | 2 | **432** |
  | T2 | 8 | **1,728** |
  | T3 | 49 | **10,584** |

  [V — arithmetic verified in `final_verify.py`: 216 × 2 = 432, 216 × 8 =
  1,728, 216 × 49 = 10,584]

- **Design B** (fewer cells/arms, weaker identification of the paired
  contrast) is **demoted to a weaker alternative**, not the primary design. [P]

### 7.2 Design constraints carried into approval [V/P]

- **Same-configuration reference is NOT assumed.** The historical sb-frame is
  not a same-configuration reference for either arm (both players sideboard);
  **sb-frame ≠ nosb-frame** in every audited dimension. [V]
- **A/B pass band and reference for the arm comparison remain open** and must
  be **pre-registered at approval** (open items 4–5, §10). [P]
- Compute cost: baseline cost-per-match must be confirmed before tier
  selection (open item 6, §10). [I]

## 8. Verdict

**The v1 observation programme is NOT approval-ready.**

Specifically:

- No back-test has been approved or executed; the B = 10,000 × M = 2,000
  specification in §4.3 is a **proposal**.
- No new simulations have been approved or executed; Design A tiers are
  **proposed** and require the Phase 1 arm spec (5 dimensions, §5.3).
- The paired C1−C0 back-test **cannot proceed** without new common-cell data
  (§6), whose generation is itself subject to approval.
- The pre-registered pass band, the same-configuration reference, and the
  per-match cost confirmation are unresolved (§10).
- The corrected statistical design (C1 diagnostic, C2 variance, C3 coverage)
  is **sufficient in principle** and is the correct basis for a **separate
  approval decision** once the open items below are resolved.

**Nothing in this document constitutes approval of, or a record of execution
of, any simulation, bootstrap, or back-test.**

## 9. Approval checklist (open items)

| # | Item | Status |
|---|------|--------|
| 1 | Phase 1 arm spec confirmation: candidate agent identity; opponent agent + policy; opponent deck identity; ruleset pin; seed formula (5 dimensions, §5.3) | OPEN |
| 2 | Per-arm back-test execution authorization (B = 10,000 × M = 2,000, §4.3) | OPEN |
| 3 | Paired C1−C0 back-test authorization — requires new common-cell data (Design A, §7.1) | OPEN |
| 4 | Pre-registered pass band for pseudo-coverage and arm comparison | OPEN |
| 5 | Same-configuration reference: confirm existence/definition (not assumed, §7.2) | OPEN |
| 6 | D1 cost-per-match confirmation for tier selection (T1/T2/T3) | OPEN |

## 10. Provenance and source material

| Source | Used for |
|--------|----------|
| `milestone_3_plan_v1.md` (§5.1–5.4, §10.5) | R1 audit record, arm contract, approval gates |
| `results/eor2026_chicago_baseline/CONFIG.md` | Exact baseline run configuration, command, `--repeats 5`, `PYTHONHASHSEED=0` |
| `results/eor2026_chicago_baseline/SUMMARY.json` | Provenance (manifest sha256, `ruleset_version: "current"`), protocol (same-deck vs cross-deck, TableSideboard, opponent `greedy`, seed scheme) |
| `results/eor2026_chicago_baseline/records_bo3_sb.jsonl`, `records_bo3_nosb.jsonl` | Record-level characterization (1,620 matches/file; 6 agents × 270; 54 cells × 5 reps; seed ranges; same/cross counts) |
| `src/ctcg/optim/paired_report.py` | C0/C1 paired evaluation contract, bootstrap CI structure |
| `src/ctcg/optim/matchup.py` | `NoSideboard`/`TableSideboard` policies, matchup-table prior 12.0 |
| `src/ctcg/sim/eval_pool.py` | Pass definitions (bo1 / bo3_nosb / bo3_sb), seed formula (`SEED_BASE`, `WU_BASE`, `_seed`) |
| `src/ctcg/sim/match.py` | BO3 loop, loser-starts / `pick_first` mechanics (games are not independent) |
| `C:\Users\spenc\AppData\Local\Temp\opencode\final_verify.py` | Numerical verification: exact sign test, DCR table, Design A tier arithmetic, variance derivations |
| `C:\Users\spenc\AppData\Local\Temp\opencode\c3_char.py`, `c3_agents.py`, `rec_keys.py` | Record-file characterization (read-only) |

**Unresolved source-material gaps (carried as [P]/OPEN, not invented):**
(1) the exact 8-cell/pair factorization of Design A is a proposal pending the
Phase 1 arm spec; (2) the pre-registered pass band does not exist in any source
file; (3) no source file pins the ruleset version (manifest says
`"current"`); (4) cost-per-match figures are not in the audited sources.

## 11. Change-control statement

- Created: `milestone_3_r1_observation_programme_report_v1.md` (this file).
- **Not modified:** `milestone_3_plan_v1.md`, any `src/` or test file, any CSV,
  card data, `results/` records or configuration, simulator configuration.
- **Not executed:** simulations, bootstraps, back-tests, commits, or pushes.


