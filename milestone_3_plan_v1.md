# Milestone 3 — Sideboarding Scope (Corrected Capability List)

**Date:** 2026-12-25
**Status:** APPROVED by the user (2026-12-25). This document replaces the earlier
conversation-only A–E reconstruction, which has been audited against the source and
corrected. The count of capabilities is not predetermined; no replacements were
invented to retain a count.
**Reconciliation:** reconciled with the final R1 statistical audit, accepted as a read-only finding 2026-12-25 (record: §5.4). Documentation-only; no scope or approval-gate change.
**Method:** read-only code audit (no source, test, CSV, card-data, docs, or benchmark
edits were made to produce this list). Every code fact below was verified against the
committed sources on 2026-12-25 and is tagged **confirmed**, **inferred**, or **unknown**.

## 1. Corrected capability list

| ID | Item | Type | Brief-derived? | Status |
|----|------|------|----------------|--------|
| **R1** | **State-aware sideboarding** — `§10.3` requires the decision to use "current match score / game number." Plumbing exists (`match_state` dict, `match.py:50–63`, `match.py:129–135`) and `legends_known` gates *whether* to sideboard — but **no policy reads score or game number**: `matchup.py:98–101` documents the deliberate non-use; `TableSideboard.plan` ignores `my_score`/`opp_score` (confirmed). | **Investigation complete** (read-only) | **Yes — §10.3** | **UNRESOLVED requirement**; finding **accepted 2026-12-25** (read-only) — record §5.4 |
| **R2** | **Broader sideboard-effect isolation + table-quality measurement** — `REPORT.md §13` (L268–269): same table, sideboard on/off, both policy families; leave-one-deck-out warm-up vs current. `paired_report.py` covers the `§10.5` core (confirmed: fixed `NoSideboard` opponent in both arms `:56–64`, identical seeds `:116–118`, paired bootstrap CI `:86–102`); the wider isolation does not exist. | **Benchmark** (G3 execution) | Yes — `§10.5` "isolate that variable" + REPORT §13 | Core ✓; extended isolation ✗; **blocked on G3 execution approval** (driver stubs under `results/benchmark_v1/drivers/` throw by design) |
| **R3** | **`SideboardPlanner` selectable in a competitive path** — fully implemented and tested (15 tests, `test_optim.py:1222–1493`) but API-incompatible with the match protocol (`plan(deck)` at `sideboard_plan.py:237` vs `plan(db, deck, opp_legends, *, match_state)` at `match.py:134–137`; no `pick_first`), and Chicago-scoped (requires `ReferenceSuite` + suite key, fail-closed `verify_identity()` at `:247–248`). Referenced nowhere outside tests/docstrings (confirmed by grep). | **Integration option** (adapter) | **No** — `§10.6` defines it as delivered architecture; no path requires it | Implemented ✓; selectable ✗ (by design) |

### Removed items (with evidence)

- **Prior D — score-aware `pick_first`: NOT a requirement.** Confirmed: all three
  policies return `0` unconditionally (`NoSideboard.pick_first` `matchup.py:74–76`,
  `TableSideboard.pick_first` `matchup.py:95–103`, `FastSideboard.pick_first`
  `matchup.py:190–192`). The non-strategic default is **deliberate and documented**:
  `matchup.py:98–101` — the optimiser's search must not be biased by an unmodelled
  starting-player heuristic. `eval_pool.py:354` records the spec: "loser starts … no
  unmodelled heuristic." The brief's only `pick_first` mention is `§10.6 L1061`
  (describing the rule-compliant default); `§10.3`'s score/game-number inputs apply to
  the *sideboarding decision* (`plan`), not to first-player selection. `pick_first(1-0)
  != pick_first(0-1)` is **not** a valid requirement.
  The R1 finding retains loser-starts `pick_first` and claims no causal seat advantage (pooled starter-win 0.4586 is confounded by loser-starts; §5.4) and no universal take-second policy.
- **Prior B — observed-information-driven sideboarding: NOT a brief requirement**
  (optional extension). Confirmed: `g.played[a/b]` is retained per game
  (`match.py:153–156`), but `MatchupTable.add_game` (`matchup.py:32–38`) consumes only
  `a`, `la`, `b`, `lb`, `winner` — not `played_a`/`played_b` — and `plan()` is called
  without per-game played-card history (`match.py:129–137`). `§10.3`'s input list does
  not include played cards. If ever wanted, the injection point already exists:
  `match_state` is an open dict (`match.py:129–130`) — no signature or protocol change
  needed.
- **Prior C — matchup intelligence: MET; not a gap.** Confirmed: `plan()` receives my
  full registered deck and the opponent's revealed legends (`match.py:124–126`,
  `:159–161`); the knowledge model is `card||legend` with shrunk prior
  (`matchup.py:14–16`, `:40–48`). The brief's archetype/colour requirements
  (L642/736/751/834) live in the deck-building section, not `§10`. No key change
  required or recommended.

## 2. `§10.4` determination — genome-level, satisfied by the GA

Brief `§10.4` (L1030–1040): "The genetic optimizer must be able to discover useful
sideboard compositions and select decks whose sideboards improve competitive
performance." **Determination (confirmed by code read):** this is a **genome-level +
fitness-level requirement on the GA itself**, not a planner requirement. The GA never
calls `SideboardPlanner`.

Verified satisfaction chain:

1. **Sideboard in the search space** (confirmed): seed/holdout decks carry a 7-card
   sideboard (`optimiser.py:586`); mutation includes `swap_side` (`:170–174`) and
   `main_side` moves (`:175–178`), restricted to legal cards (`:132–133`).
2. **Fitness reflects sideboarding** (confirmed): `Config.fmt` defaults to `"bo3"`
   (`optimiser.py:468`, CLI `:1217`); `evaluate_task` plays with
   `pol = FastSideboard(MatchupTable.from_dict(table_dict))` as both policy0 and
   policy1 (`:95`, `:103`, `:106`); in BO3 the sideboard applies after game 1.
3. **Per-swap matchup evaluation** (confirmed): `TableSideboard.plan` (delegated by
   `FastSideboard`) scores swaps/adds/cuts against per-card vs per-legend table scores
   with a `min_gain` gate (`matchup.py:116–141`).
4. **Table learned across the run** (confirmed update; **inferred bootstrap**):
   `play()` snapshots `self.table.to_dict()` per round (`:597`) and updates
   `self.table.add_game(rec)` when `learn=True` (`:622–624`). *Inferred:* at run start
   the table is empty, so plans are no-ops; sideboard selection pressure bootstraps as
   experience accumulates.
5. **Legality** (confirmed): mutations restricted to legal cards;
   `sideboarding_problems` gate at match level (`match.py:138–141`).

**No work is required on `§10.4`.** It is not satisfied "merely because
`SideboardPlanner` exists" — the planner contributes nothing to it.

## 3. M3 work items, dependencies, order

1. **R1 — UNRESOLVED (finding, not implementation).** Investigation completed
   2026-12-25; full record in **§5**. `§10.3` requires the sideboarding decision to use
   current match score / game number, but the state is plumbed and then *ignored* by the
   policy (`TableSideboard.plan`, `matchup.py:105–141`; `FastSideboard` delegates to it,
   `matchup.py:186–188`). No defensible state-dependent policy can be implemented from the
   current `MatchupTable` data, so **R1 is recorded as an unresolved finding and is NOT
   marked complete.** **No source, schema, or test change is authorised by R1.**
   - *Order:* n/a — no implementation. The draw-aware finding (§5) supersedes the earlier
     "tighten `min_gain` when leading / relax when trailing" idea, which assumed binary
     outcomes and a `risk_sigma` gate — both now rejected.
   - *Dependencies:* nothing to build; a genuine fix is separately approved future research
     (§5, "Future research dependency").
   - *Final statistical audit (accepted 2026-12-25):* record in §5.4 (T1–T6). R1 remains an accepted read-only finding — **not** implementation authorization; R2/G3 unapproved; R3 gated.
2. **R2 — benchmark (G3).** Add the REPORT §13 isolation experiments (sideboard on/off
   with the same table, both policy families; leave-one-deck-out warm-up vs current) as
   G3 benchmark tasks — new specs, new stub drivers, same pattern as E0–E5b.
   - *Order:* independent of R1 — R1 is now an unresolved finding (not an implementation),
      so it produces no state-aware behaviour for the isolation to cover. R2's scope and
      G3-execution block are unchanged.
   - *Dependencies:* **separate G3 execution approval** (still pending; driver stubs
     throw by design); G2 locked specs remain unchanged.
3. **R3 — optional integration (user's call, not scheduled).** Protocol adapter making
   `SideboardPlanner` selectable (map opponent legends → suite key, call
   `plan_reported`, surface status/budget), or a signature change. No brief mandate.
   - *`§10.6` policy boundary — preserved:* `TableSideboard` remains the standing competitive
     evaluation and reporting policy.
   - `SideboardPlanner` must **not** silently replace it or become the automatic default.
   - Any future selectable planner integration must preserve explicit **policy identity and
     provenance**.
   - Results from a different policy must **not** be presented as competitive validation
     without the required evidence.
   - *Dependencies:* none; blocked only on the decision to build it; remains optional,
     unscheduled and subject to a separate user decision.
4. **Documentation.** This file records the corrected list; `results/eor2026_chicago_baseline/REPORT.md
   §13` remains the historical pointer.

## 4. Boundaries (unchanged)

- G2 locked specs (`results/benchmark_v1/specs/E0–E5`, `seed_map.md`,
  `conventions.md`) are **not modified** by R1–R3; the 510/528 arithmetic and the
  E2/E3/E0/E5b parameters stand.
- G3 execution awaits separate user approval; nothing under `results/benchmark_v1/`
  changes.
- Hidden opponent information is never exposed by R1 (only scoreline and game number —
  already public match state — plus the legends, which are revealed at game 1 by rule).
- No progress-graph file is kept in this repository (maintained separately in ChatGPT).
- The R1 finding and its §5.4 statistical record authorize no implementation: no source, test, CSV, card-data, benchmark, or schema change, and no change to the R2/G3 or R3 gates.
- All "proposed amendments" from the conversation prior to the user's approval of this
  list are void; this document is the record of approval.

## 5. R1 — State-Aware Sideboarding: Unresolved Finding (recorded 2026-12-25)

**Disposition — R1 is UNRESOLVED (a finding, not an implementation).** It is **not**
marked complete. The read-only investigation established that:

- `TableSideboard.plan()` ignores `match_state` (`matchup.py:105–141`; the docstring at
  `matchup.py:110–111` states the state "does not alter the table lookup itself").
- `FastSideboard` delegates to that same state-blind policy (`matchup.py:186–188`).
- Passing match state through the match protocol does **not** satisfy `§10.3`: the state is
  available at the call site but unused, so the sideboarding decision still does **not**
  use the current match score or game number.
- No defensible state-dependent policy can be implemented from the current `MatchupTable`
  data (see §5.1 below).

### 5.1 Draw-aware mathematical finding

Let `p` = P(win game), `d` = P(draw game), `r` = P(lose game), with `p + d + r = 1`.

- **Expected game points** `m = p + 0.5·d` — the single quantity `MatchupTable` identifies
  per (card, legend). `add_game` stores 1 / 0.5 / 0 per game (`matchup.py:32–38`), and the
  shrunken `delta` / `score` estimate is `m` (`matchup.py:40–48`).
- **Expected match points** — a state-dependent function of *both* `p` and `d`, **not** of
  `m` alone.

Verified utilities, under the explicitly stated **IID win/draw/loss modelling assumption**
(per remaining game; stopping per `match.py:118–119` and the early break at
`match.py:157`; a drawn game increments neither score, `match.py:150–152`; the final match
winner is decided by score comparison, `match.py:175–176`):

**BO1:**
- `U = p + 0.5d`

**BO3, before game 2 (after game 1, two games remain):**
- Leading 1–0: `U = 2p + d − p² − pd`
- Trailing 0–1: `U = p² + pd`
- Tied 0–0: `U = p + pd + 0.5d²`

**BO3, before game 3 (after game 2, one game remains):**
- Tied 1–1: `U = p + 0.5d`
- Leading 1–0: `U = 0.5 + 0.5p + 0.5d`
- Trailing 0–1: `U = 0.5p`
- Tied 0–0: `U = p + 0.5d`

The existing table identifies only expected game points `m`, **not** separate win and draw
probabilities. Consequently, several reachable BO3 match utilities (e.g. the "trailing 0–1"
states and the nonlinear "before game 2" states) **cannot be evaluated from the existing
data**, because they are not affine in `m`. The table can establish expected match utility
from `m` alone only for BO1 and the BO3 game-3 states from 1–1 and 0–0. In the other states,
the available data cannot establish whether the current `m`-based ranking is correct.

### 5.2 Interpretation and limitations

- The current policy is **not** claimed to be necessarily suboptimal in the unidentified
  states; its correctness **cannot be established** from the available information.
- **No** absolute BO1 or deck-level optimality is claimed. The table's additive per-card
  estimates are **not** necessarily exact deck-level performance estimates.
- IID game outcomes are a **modelling assumption**, not a proven fact.
- The earlier **Beta–Binomial** reading of the shrinkage and the **`risk_sigma`** risk-gate
  proposal are **rejected** and are **not** retained as an implementation recommendation.
  (The audit's pair estimator is `μ̂ = (6+k)/(12+n)` — ridge shrinkage toward 0.5, strength `w₀=12` (= `MatchupTable.prior`, `matchup.py:14`) — **not** a Beta–Binomial posterior; games are ternary, `matchup.py:32–38`. The 0.5 center is justified by neutrality + bounded impact at small `n`, **not** self-mirror fairness. Note: the code's `delta()` shrinks the per-card rate toward the per-legend base rate (`matchup.py:40–45`), a relative object; the audit's pair estimator is the absolute 0.5-centered object. Both share the strength-12 shrinkage.)
- **No** covariance schema is prescribed, and collecting win/draw/loss counts is **not**
  assumed to by itself solve deck-level interaction problems.

### 5.3 Future research dependency (separately approved work — not authorised implementation)

A genuine solution requires **separately approved research** into:

- **Deck/configuration-level observations** (the table currently stores only per
  (card, legend) points/games — `matchup.py:14–18`).
- **Separate win, draw and loss outcomes** per game (currently collapsed to points —
  `matchup.py:32–38`).
- A **defensible statistical model** for expected match utility.
- The **observation requirements** for card interactions and deck-level effects.
- **Validation and benchmark methodology**.

This is future work, not authorised implementation. No source, schema, test, CSV, or
benchmark change is made by R1; `results/benchmark_v1/` and its specifications are
untouched.

### 5.4 Final statistical audit — record (accepted 2026-12-25; read-only finding)

Read-only audit of the Chicago baseline data against the table's estimator. **Not** implementation authorization.

**[FIX 3 — Provenance.]** Source data is in-repository: `results/eor2026_chicago_baseline/records_bo3_sb.jsonl` (with `records_bo3_nosb.jsonl`, `records_bo1.jsonl`); the T3 counts can be independently checked from this committed data. The analysis scripts (`r1_cal_correct.py`, `r1_final.py`, `r1_issue2.py`, `r1_structure.py`) are stored **outside** the repository (`C:\Users\spenc\AppData\Local\Temp\opencode\`), and the complete calibration pipeline (T1, T2, T4, T5) is **not yet preserved in the repository**. No files are added by, or proposed in, this reconciliation.

- **T1 — Estimator identity.** `μ̂ = (6+k)/(12+n)`: ridge shrinkage toward 0.5, `w₀=12` (= `MatchupTable.prior`). Not a Beta–Binomial posterior (rejection in §5.2 stands); the algebraic coincidence with the Beta(6,6) posterior mean — and the "Beta(6,6)" label in the evidence scripts — is notational only. 0.5 center: neutrality + bounded impact at small `n`, not self-mirror fairness.
- **[FIX 1] T2 — Uncertainty structure.** Per-pair SE `√(μ̂(1−μ̂)/n)`. Within an ordered pair, each match contributes exactly one game (0 violations verified), so the within-pair cluster size is 1 and the binomial SE equals the cluster-robust SE **for that pair**. The opposite orientations of the same unordered pair share matches, so their estimators are **dependent (not independent)**, and any joint comparison of them **requires covariance-aware inference**. The CIs reported in T4 use matchup-level (27-cluster) cluster-robust SEs — a covariance-aware choice for that specific calibration — and this is **not** a claim that matchup-level clustering is universally sufficient for every joint analysis. Hierarchical and ESS-based SE approaches: **rejected**.
- **[FIX 2] T3 — Exact accounting** (`records_bo3_sb.jsonl`): 1,620 matches = 27 matchups × 60; 3,862 games (998×2 + 622×3); 0 draws; 54 unordered list-pairs (27 base / 27 sideboard-variant), each in exactly 60 matches; 108 ordered pairs (both orientations of each unordered pair; 23–58 matches each). Identity `54 × 60 = 3,240 = 1,620 × 2`: each match has exactly 2 unordered card-list states (pre-/post-sideboard) — an **exact reconciliation, not a discrepancy**. This is **configuration-state accounting** — not evidence that sideboard variants have been validated as a treatment, and not evidence that their causal effects are identified. (nosb: 1,620 / 3,897 / 0; bo1: 1,620 / 1,620.)
- **T4 — Ordered 3-fold match-level OOF calibration.** Estimator vs realized starter-win rate per ordered pair: slope **1.0281 [0.888, 1.168]**, intercept **−0.0224 [−0.031, −0.014]** (±1.96 SE; SEs cluster-robust at matchup level, 27 clusters — the covariance-aware choice for this calibration, see T2). Agreement **295/324 (91.0%)** = `|r_ho − μ̂| ≤ 2·√(se_tr²+se_ho²)` with `se_tr = √(μ̂(1−μ̂)/(n_tr+12))`, `se_ho = √(r_ho(1−r_ho)/n_ho)` — i.e. **uncertainty-interval overlap**, a consistency check, **not predictive accuracy**. Folds: round-robin `hash((20261225, match_id))`; 0 train/holdout match overlap (verified). **No sideboard-variant validation claim.**
- **T5 — Supersession (explicit).** Withdrawn: agreement 154/162, slope 1.0555 [0.989, 1.122], intercept −0.0295 [−0.0359, −0.0230] — computed on the **unordered (orientation-pooled) estimand** (`r1_final.py`); reproducible but the wrong estimand; **not citable as evidence**. The ±0.0000 SE (broken computation) is also withdrawn.
- **T6 — Model scope.** `d=0` (0 draws in the data) is used **only as an empirical approximation**; the general W/D/L model and utility identities of §5.1 are retained (not superseded). Passing verification identities: 0 fold-overlap violations; 0 matches contributing >1 game to an ordered pair; `1,620×2 = 54×60 = 3,240`.

**Verdict and gates.** R1 = accepted read-only finding, **not** implementation authorization. Loser-starts `pick_first` (`matchup.py:74–76`, `:95–103`, `:190–192`) retained; no causal seat-advantage claim (nosb g1 0.5235, n=1,620, seed-first; g2 0.4056, n=1,620, loser-starts; g3 0.4962 — the starter is rule-determined, so the rate is confounded) and no universal take-second policy. R2/G3 unapproved (G3 execution still awaits separate approval; driver stubs still throw by design). R3 remains optional and unscheduled. All §4 boundaries stand unchanged.

## 6. Master-brief `§10.6` implementation traceability (recorded 2026-12-25)

Read-only source + test audit of the delivered `§10.6` architecture
(`src/ctcg/optim/sideboard_plan.py`, `src/ctcg/optim/reference_suite.py`; tests in
`tests/test_optim.py`). Each item is classified on its **own** direct evidence — the mere
existence of `SideboardPlanner` and its 15 tests does **not** by itself prove any
requirement. Categories: **confirmed, tested** = the source mechanism is present (read in
full) and a test body directly asserts it (read, not name-only); **confirmed, untested** =
the source mechanism is present but no direct test assertion was found; **inferred** =
follows from the implementation but is not directly established; **unknown** = no direct
evidence found; **not implemented** = inspection establishes the capability is absent.
Compound requirements (3, 5, 6, 8) are split into independently classified sub-requirements
(3a–3e, 5a–5e, 6a–6e, 8a–8d); a passing test or cited line never asserts more than it
literally checks. No sub-requirement is promoted beyond its cited source lines and test
bodies.

| # | `§10.6` requirement | Classification | Evidence (source / test) |
|---|---------------------|----------------|--------------------------|
| 1 | Exhaustive legal move enumeration | **confirmed, tested** | `_enumerate_moves` `sideboard_plan.py:41–58` (zone-bounded, canonical order); `apply_move` legality assert `:76–77`. Tests `:1094`, `:1103`, `:1134`, `:269`, `:299` |
| 2 | Deterministic ranking + zero-default strategic prior | **confirmed, tested** | `Move` orderable canonical order `:31`; `_rank` zero-prior fallback `:81–88`; `from_dict(None)` in `_plan_round` `:301`. Tests `:1167`, `:1158`, `:1087` |
| 3a | **Controlled top-K:** measure only the top K (≤ `CANDIDATE_CAP`=8) ranked candidates | **confirmed, tested** | `CANDIDATE_CAP=8` `sideboard_plan.py:220`; `n_probe=min(CANDIDATE_CAP,len(legal))` `:287`; `ranked[:n_probe]` `:302`. Test `:1346` (`calls==[n_probe]`), `:1406` |
| 3b | **Both seats:** each candidate measured in seat 0 and seat 1 | **confirmed, tested** | `points_at_seat(...,0)`/`(...,1)` `sideboard_plan.py:165`, `:168`. Test `:1312` (`for seat in (0,1)`), `:1309` (`games_played==4`) |
| 3c | **Paired per-seat accounting:** candidate delta vs the unmodified-deck baseline; gain = mean of the two seat deltas | **confirmed, tested** | baseline `sideboard_plan.py:165`; `seat_gain` `:169`; `gain` `:170`; docstring `:146–152`. Test `:1312–1314` |
| 3d | **Matched conditions:** baseline and candidate share seed, agents, eval, opponent policy | **confirmed, tested** | single shared code path `points_at_seat` `sideboard_plan.py:159–163`; identity dict `:172–180`. Test `:1315–1323` (identity pinned verbatim). *Note:* the matched-conditions guarantee is the single code path (source); the test pins the identity record |
| 3e | **Exact probe game count** 2 + 2×(candidates) | **confirmed, tested** | `sideboard_plan.py:154`, `:181`. Test `:1309` (`==4`), `:1355` (`2+2*n_probe`), `:1296` (`==2` zero-candidate) |
| 4 | Acceptance threshold, ≤1 move/round, legality validation | **confirmed, tested** | `_select` gate `:184–191`; `DEFAULT_GATE=0.5` `:222`; one-move `:214–217`, `:238–239`; `apply_move` assert `:76–77`. Tests `:1276`, `:1443`, `:1337`, `:1115` |
| 5a | **Missing suite file** fails closed (`ReferenceSuiteError`) | **confirmed, untested** | `reference_suite.py:41–43`. No test: all 6 suite tests (`:1191`, `:1212`, `:1222`, `:1229`, `:1237`, `:1249`) load the real suite or an *existing* fake file |
| 5b | **Unknown key** fails closed | **confirmed, tested** | `_require_key` `reference_suite.py:91–95` (called from `:66`, `:74`). Test `:1229` (`"unknown reference key"`, 18 known keys) |
| 5c | **Tampered pinned identity** fails closed (`verify_identity`) | **confirmed, tested** (hash-change); the missing-file branch `:56–57` is confirmed, untested | `reference_suite.py:52–62`. Tests `:1237` (tampered pin, `details["file"]`), `:1476` (planner-level refusal) |
| 5d | **Missing pool file** fails closed (canonical deck absent) | **confirmed, tested** (file-absent); the missing-directory branch `:102–104` is confirmed, untested | `_resolve_by_sha` `reference_suite.py:108–112` (file absent), `:102–104` (dir absent). Test `:1249` (`match="not present"`) |
| 5e | **Planner-level refusal** on a stale identity — never plans on a stale suite | **confirmed, tested** | `sideboard_plan.py:247` (`verify_identity()` at the head of `plan_reported`). Test `:1476` |
| 6a | **Legend-key construction** (sorted full names, `|`-joined, order-insensitive) | **confirmed, tested** | `key_from_legends` `reference_suite.py:27–29`. Test `:1218` (round-trips for all 18 keys); key-set equality `:1199–1200` |
| 6b | **Suite shape:** 18 keys / 27 decks / 12 pins; canonical = lexicographically-first filename | **confirmed, tested** | `keys` `reference_suite.py:47–50`; `reference_suite_v1.json`. Test `:1191` (18/27/12; per-key canonical == `matching[0]`) |
| 6c | **Selected deck resolved by content hash** and validated (hash + key match) | **confirmed, tested** (success path, all 18 keys) | `selected` `reference_suite.py:69–88` (resolve `:97–113`; hash check `:78–81`; key check `:83–87`). Test `:1212` (`validate_deck == []`, canonical filename) |
| 6d | **Pinned-file identity actually hashed** against disk | **confirmed, tested** | `verify_identity` `reference_suite.py:52–62`; `_sha256` `:23–24`. Test `:1222` (all 12 pins re-hashed) |
| 6e | **Planner report carries the suite provenance** | **confirmed, tested** | `sideboard_plan.py:259–275` (suite path, opponent key, canonical deck {filename, sha256}, `identity_verified`). Test `:1458` (provenance asserted field-by-field) |
| 7 | Seed derivation, evaluator identity, reproducibility | **confirmed, tested** (seed + identity); **inferred** (repeated-run reproducibility) | `SEED` `:110–119`; pinned D9 identity `:172–180`. Tests `:1265` (seed formula), `:1302` (identity verbatim), `:1290` (seats). No dedicated repeated-run-equality test exists; reproducibility follows from deterministic seed + pinned identity + canonical tie-breaking |
| 8a | **Budget exhaustion is fail-loud** — `SideboardBudgetError` before any game; no partial / best-effort plan | **confirmed, tested** | `sideboard_plan.py:287–296`. Tests `:1394` (`calls == []`, `games_played == 0`), `:1145` (error accounting) |
| 8b | **No partial selection** — terminal states never force a move (NO_LEGAL_SWAPS → 0 games; NO_IMPROVEMENT → deck unchanged) | **confirmed, tested** | `sideboard_plan.py:184–191` (gate), `:282–285` (NO_LEGAL_SWAPS), `:304–307` (NO_IMPROVEMENT). Tests `:1276` (gate/ordering), `:1375` (0 games), `:1359` (deck unchanged) |
| 8c | **Source-compat shims:** `max_moves` accepted but no effect; round 2 opt-in (default off) | **confirmed, tested** | `sideboard_plan.py:214–217` (docstring), `:231–232` (stored, no effect), `:253` (`(1, 2) if round2 else (1,)`). Tests `:1443` (max_moves), `:1431` (default off), `:1410` (opt-in runs on updated deck) |
| 8d | **Full match-protocol compatibility** — `plan(db, deck, opp_legends, *, match_state)` + `pick_first` | **not implemented** (by design; the adapter is R3, unscheduled) | `SideboardPlanner.plan(self, deck)` `sideboard_plan.py:237`; no `pick_first` (grep: only `plan`/`plan_reported`); `match.py:50–63` `_plan_supports_match_state` requires `match_state` in the signature. See R3, §1/§3 |

**What is and is not demonstrated (caveats):**

- **The "confirmed, untested" cells are narrow.** The only fully untested sub-requirement is
  **5a** (missing suite file, `reference_suite.py:41–43`) — present in source, named in the brief
  (L1081), but never exercised (all 6 suite tests load an existing file). Two sibling branches are
  also source-confirmed but untested: the missing-pinned-file branch (`:56–57`) and the
  missing-pool-directory branch (`:102–104`); their *tested* siblings are the hash-change branch
  (`:1237`) and the file-absent branch (`:1249`). No other sub-requirement in §6 is untested.
- **Planner-level tests are plumbing tests.** The `test_planner_*` cases (`test_optim.py:1337–1485`)
  substitute a scripted `_probe_pts` (`:1326`), so they validate selection, budget, status and
  round logic — not real match play. Real-match verification of both seats / matched conditions /
  paired accounting is carried only by the two `_probe_pts` integration tests (`:1290`, `:1302`),
  which play real games for a single key.
- **Cross-suite competitive validation is not yet demonstrated.** The full 18-key real-match run
  is the G3 benchmark (R2), **blocked** on separate execution approval. `§10.6` is therefore
  **confirmed + tested at the mechanism level**, not shown to be competitively validated across
  the whole suite.
- **Reproducibility (item 7 sub-requirement)** is established by the deterministic seed
  (`SEED`) plus the pinned D9 identity plus canonical tie-breaking; however, there is
  **no dedicated repeated-run-equality test** for the probe. This sub-requirement is
  therefore classified **inferred**, not confirmed+tested.
- **`§10.6` item 8d (full match-protocol compatibility) is not implemented.** `SideboardPlanner`
  exposes only `plan(deck)` / `plan_reported(deck)` (`sideboard_plan.py:237`, `:242`) and has no
  `pick_first`. The compatibility contract is demonstrated at the source-shim (`max_moves`, 8c) +
  probe-budget (8a) level only. The protocol adapter
  (`plan(db, deck, opp_legends, *, match_state)` + `pick_first`) is R3 (unscheduled).
