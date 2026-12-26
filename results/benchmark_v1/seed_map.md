# Seed Map — benchmark_v1 (G2)

All seed formulas below were verified by direct file inspection at G2 time, at both
revisions (HEAD `47fdd4ea`, base `a632c62`). No simulations were run to derive them.

## Revision references

| Role | Commit | Worktree |
|------|--------|----------|
| HEAD | `47fdd4ea3463393f3c14a6c9bca8631135959da9` (main) | `C:/source/CyberpunkTCGOptimizer` |
| base | `a632c6232f93fab0b3bef9842f13a3c942c06489` (detached) | `C:/source/CPTCG-a632c62` |

## 1. Tournament (round-robin) — `src/ctcg/sim/tournament.py`

Per-pair task seed, both revisions (HEAD L150 / base L140):

    pair_seed = seed + 1000 * (i * n + j)        # i < j, n = deck count

Per game within a pair, both revisions (task worker, HEAD ~L42-44 / base twin):

    game_seed    = pair_seed + k                 # k in 0..games-1
    agent_seed_1 = pair_seed + 2 * k
    agent_seed_2 = pair_seed + 2 * k + 1

CLI `--seed` default: `0` in HEAD `run_tournament(...)` signature (L139); base CLI `--seed` default is `1`.

### E3 band — spec-locked 720-BO3 matrix

The approved E3 schedule is **720 BO3 matches** over the shared pool (9 decks → 36
distinct pairings p=0..35 in lexicographic (i<j) order; each pairing played in both
orientations o ∈ {0,1} for m = 0..9 matches: 36 × 2 × 10 = 720 BO3). The spec-locked
seed formula (authoritative; document as-is) is:

    E3_seed(p, o, m) = 1,000,000 + 10,000 * p + 1,000 * o + 10 * m
    p = pair ordinal, 0-based, 0..35 (lexicographic i<j over the 9 pool decks)
    o = 0: deck0=P[i], deck1=P[j];  1: seat-swapped
    m = match index within (p, o), 0..9
    injective across all 720 (p, o, m) slots

- p range 0..35 → pair offset 0..350,000
- o ∈ {0, 1} → +0 or +1,000
- m ∈ 0..9 → +0 .. +90
- **Actual maximum E3 seed = 1,351,090** (p=35, o=1, m=9 → 1,000,000 + 350,000 + 1,000 + 90)

> Minor spec-text note: the locked spec's range annotation prints `[1,000,000 .. 1,359,090]`,
> but the formula with m ∈ 0..9 yields a maximum of **1,351,090**, which is the locked
> "actual maximum" figure. Use 1,351,090.

Each match is one BO3 via `play_match(db, deck0, deck1, fmt="bo3", agent="greedy",
seed=S, policy0=NoSideboard(), policy1=NoSideboard())` — `NoSideboard` exists in both
revisions (`src/ctcg/optim/matchup.py`), giving a clean, identical, fixed protocol.
This band (1,000,000+) is distinct from the SideboardPlanner 9,000,000+ probe band and
from `BASE_SEED` (20,261,213).

## 2. Optimiser — `src/ctcg/optim/optimiser.py`

### HEAD (`47fdd4ea`)

| Formula | Location | Meaning |
|---------|----------|---------|
| `seed + m` | L56 | Per-match seed inside a generation (m = match index) |
| `seed + 101 * oi` | (task seed derivation) | Per-offspring seed offset (oi = offspring index) |

### base (`a632c62`)

| Formula | Location | Meaning |
|---------|----------|---------|
| `cfg.seed * 7919 + i` | L97 | Per-evaluation seed (i = eval index) |
| `seed + 101 * oi` | L106 | Per-offspring seed offset (same as HEAD) |
| `c.seed * 104729 + gen` | L120 | Per-generation seed (mutation/crossover RNG) |
| `c.seed * 1_000_003 + gen * 10_007` | L160 | Per-generation holdout seed |
| `c.seed * 31 + gen` | L180 | Per-generation selection RNG |
| `seed * 977 + 5` / `seed * 977 + 6` | L210 / L217 | Two fixed sub-seeds (e.g. two deck slots) |

Note: the base revision uses **multiplicative** seeds for generation-level RNG (7919,
104729, 1_000_003, 31, 977), while HEAD uses **additive** per-match seeds (`seed + m`).
This is a meaningful revision difference that affects reproducibility across revisions.

## 3. Paired report — `src/ctcg/optim/paired_report.py`

Both revisions (identical in this region):

| Constant | Value | Location |
|----------|-------|----------|
| `PAIRINGS` | 6 | L30 |
| `MATCHES_PER_PAIRING` | 4 | L31 |
| `TOTAL_ROUNDS` | 24 | L32 |
| `BOOTSTRAP_ITERATIONS` | 2000 | L33 |
| `BASE_SEED` | 20261213 | L34 |

### Pairing decks (`_deck_pair`, L42-48) — revision-specific

    deck = random_deck(db, random.Random(BASE_SEED * 100 + index), 40, 7)
    opp  = random_deck(db, random.Random(BASE_SEED * 100 + 500 + index), 40, 7)
    index = 0..5

Because the decks are drawn from the revision's card DB (DBs differ), the 6 pairing
decks are **revision-specific** — the paired report is within-revision only.

### Paired-round seeds (`_round_seed`, L51-53) — evaluation

    round_seed(p, r) = BASE_SEED + 10,000 * (p + 1) + (r + 1)
    p = 0..5, r = 0..3
    → range 20,271,214 .. 20,321,217

One seed is shared by BOTH conditions (NoSideboard vs TableSideboard) in a
(p, r) round — the paired comparison. 6 pairings × 4 rounds × 2 conditions = **48
evaluation BO1 games**.

### Learning-match seeds (`_table_policy`, L78-80)

    learning_seed = BASE_SEED + 20000 + 100 * (p_index + 1) + i
    p_index = 0..5, i = 0..2 (3 learning matches per pairing)
    → range 20,281,213 .. 20,286,215

6 pairings × 3 learning matches = **18 learning BO1 games** (the difference between
510 and 528). Distinct from the paired-round seeds.

### Bootstrap CI seed

`_lift_ci(..., seed=BASE_SEED)` — `random.Random(20261213)` for the 2000 bootstrap
iterations (L86-102).

### Entry point

`run_paired_report(db)` (L147-149) — callable standalone from a driver; also runs
inside `finish()` at optimiser completion (default ON; both revisions).

## 4. SideboardPlanner probes — `src/ctcg/optim/sideboard_plan.py`

| Constant | Formula | Location |
|----------|---------|----------|
| `SEED(key_index, seat)` | `9_000_000 + key_index * 100_000 + seat` | L110 |
| `PROBE_BASE` | `9_000_000` | L106 |
| `KEY_INDEX_SPACING` | `100_000` | L107 |

These are the **E5b probe seeds** and are deliberately in a different band (9,000,000+)
from the E3 band (1,000,000–1,351,090) and from `BASE_SEED` (20,261,213). Do not
conflate them.

## 5. Shared seed — user-authorised only

**1,010,010** appears in no spec file, no `s15_*.txt`, and in no source file in either
worktree (verified by grep at G2 time). It is recorded here as **user-authorised only**,
with zero spec or repo provenance. See `unresolved.md` for the full note.

## 6. Seed-band summary

| Band | Range | Source |
|------|-------|--------|
| E3 | 1,000,000 – 1,351,090 | Spec-locked (flat-index reading) |
| SideboardPlanner (E5b) | 9,000,000+ | `sideboard_plan.py` L106-110 |
| Paired report | 20,261,213+ | `paired_report.py` L34, L78-80 |
| Optimiser (base, multiplicative) | revision-specific | `optimiser.py` L97-217 |
| Shared seed (user-authorised) | 1,010,010 | No repo/spec source |
| E6 (spec-only, G3-gated) | 40,000,002 – 40,600,002 | Spec-locked (specs/E6.md; §7 below) |
| E7 (spec-only, G3-gated) | 50,000,002 – 50,600,002 | Spec-locked (specs/E7.md; §8 below) |

## 7. E6 band — spec-locked (authored 2026-12-26)

E6 (`specs/E6.md`) is single-revision (HEAD) and spec-only until G3 approval
(`drivers/e6.ps1` is a throwing stub). `E6_BASE = 40,000,000`.
Indices: k = candidate 0..11, j = opponent 0..11 with j ≠ k, i = warm-up
first deck 0..11 with i ≠ j, r = repetition 1..10. Pool order is the locked
enumeration of specs/E6.md §4 (k = 0..9: deck_14, 15, 17, 18, 19, 20, 21, 22,
23, 24; k = 10: deck_16; k = 11: pool_01).

| Sub-band | Formula | Computed range | Count |
|----------|---------|----------------|-------|
| WU — T_full warm-up | `40,000,000 + 1000*i + (j+1)`, i ≠ j | 40,000,002 (i=0,j=1) – 40,011,011 (i=11,j=10) | 132 |
| EV — X / C1_F / C1_L (all three arms share the same seed per (k,j,r)) | `40,200,000 + 10000*(k+1) + 100*(j+1) + r`, j ≠ k, r 1..10 | 40,210,201 (k=0,j=1,r=1) – 40,321,110 (k=11,j=10,r=10) | 1,320 |
| GATE — C2 equivalence check (reserved) | `40,400,000 + 100*(k+1) + (j+1)`, j ≠ k | 40,400,102 (k=0,j=1) – 40,401,211 (k=11,j=10) | 132 |
| BOOT — bootstrap | `40,600,002` (single deterministic seed; 2,000 iterations) | 40,600,002 | 1 |

Injectivity (within sub-band): WU inner term `j+1` ≤ 12 < 1000; EV inner term
`100*(j+1)+r` ≤ 1,210 < 10,000 (and r ≤ 10 < 100); GATE inner term `j+1` ≤ 12
< 100 — so each sub-band's values are distinct for distinct index tuples.

### Collision check (E6 band vs every existing band, verified from actual files)

| Existing band | Range | Source (file:line / section) | Relationship to E6 |
|---------------|-------|------------------------------|--------------------|
| Shared seed (user-authorised) | 1,010,010 | §5 (no repo source) | disjoint, below |
| E3 / E0 (spec-locked) | 1,000,000 – 1,351,090 | §1 (max 1,351,090) | disjoint, below |
| Tournament CLI defaults | seed + 1000*(i*n+j); seed 0 (HEAD) / 1 (base) | `tournament.py` L150/L140, §1 | disjoint, below (≤ ~90,001 for a 9-deck pool) |
| E2 warm-up (WU_BASE) | 5,001,000 – 5,807,000 (9-deck pool) | `eval_pool.py:68,96-98,200` (`_seed(5_000_000, i, j, 0, 0)`) | disjoint, below. **Absent from the §6 summary above; captured here by direct inspection.** |
| SideboardPlanner probes (E5b) | 9,000,000 – 10,700,001 (key_index 0..17, seat 0..1) | `sideboard_plan.py:106-118` | disjoint, below |
| Paired report (E4) | 20,261,213 – 20,321,217 (round/learning sub-bands) | `paired_report.py` L34, L51-53, L78-80; §3 | disjoint, below |
| Optimiser (base, multiplicative) | unbounded family (seed × 7919 / 104729 / 1,000,003 / 31 / 977) | `optimiser.py` L97-217; §2 | different namespace: E2-internal optimiser RNGs, not protocol match seeds |
| Deck-construction RNGs | ≈ 2.026×10⁹ (BASE_SEED×100 + index) | `paired_report.py` L42-48; §3 | different namespace: RNG seeds for `random_deck`, not match seeds |

E6 sub-bands vs each other (mutually disjoint, computed above):

- WU max **40,011,011** < EV min **40,210,201** (gap 199,190)
- EV max **40,321,110** < GATE min **40,400,102** (gap 78,992)
- GATE max **40,401,211** < BOOT **40,600,002** (gap 198,791)

Conclusion: the E6 band (40,000,002 – 40,600,002) is disjoint from every
existing protocol seed band and the four E6 sub-bands are mutually disjoint.

## 8. E7 band — spec-locked (authored 2026-12-26)

E7 (`specs/E7.md`) is single-revision (HEAD) and **spec-only until G3 approval**
(`drivers/e7.ps1` is a throwing stub). `E7_BASE = 50,000,000`. All E7 bands are
**[P] (pending G-E)** — E7 v1 is authoring-only; no execution is authorised.

Indices: k = candidate 0..11, j = opponent 0..11 with j ≠ k, i = warm-up
first deck 0..11 with i ≠ j, r = repetition 1..10. Pool order is the locked
enumeration of specs/E6.md §4 (k = 0..9: deck_14, 15, 17, 18, 19, 20, 21, 22,
23, 24; k = 10: deck_16; k = 11: pool_01).

| Sub-band | Formula | Computed range | Count |
|----------|---------|----------------|-------|
| WU — T warm-up (shared table) | `50,000,000 + 1000*i + (j+1)`, i ≠ j | 50,000,002 (i=0,j=1) – 50,011,011 (i=11,j=10) | 132 |
| CAL — reserved for v2 (non-identity increment: **v2a** evidence-pending, **not** T6-blocked; **v2b** T6-blocked); **unused in E7 v1** | `50,100,000` – `50,199,999` (reserved block) | 50,100,000 – 50,199,999 | (reserved) |
| EV — C0 / C1 / C2 (all three arms share the same seed per (k,j,r)) | `50,200,000 + 10000*(k+1) + 100*(j+1) + r`, j ≠ k, r 1..10 | 50,210,201 (k=0,j=1,r=1) – 50,321,110 (k=11,j=10,r=10) | 1,320 |
| BOOT — bootstrap (δ10 paired CI) | `50,600,002` (single deterministic seed; 2,000 iterations) | 50,600,002 | 1 |

Injectivity (within sub-band): WU inner term `j+1` ≤ 12 < 1000; EV inner term
`100*(j+1)+r` ≤ 1,210 < 10,000 (and r ≤ 10 < 100) — so each sub-band's values
are distinct for distinct index tuples. CAL is a flat reserved block, not an
indexed formula.

E7 sub-bands vs each other (mutually disjoint, computed above):

- WU max **50,011,011** < CAL min **50,100,000** (gap 88,989)
- CAL max **50,199,999** < EV min **50,210,201** (gap 10,202)
- EV max **50,321,110** < BOOT **50,600,002** (gap 278,892)

### Collision check (E7 band vs every existing band, verified from actual files)

| Existing band | Range | Source (file:line / section) | Relationship to E7 |
|---------------|-------|------------------------------|--------------------|
| Shared seed (user-authorised) | 1,010,010 | §5 (no repo source) | disjoint, below |
| E3 / E0 (spec-locked) | 1,000,000 – 1,351,090 | §1 (max 1,351,090) | disjoint, below |
| Tournament CLI defaults | seed + 1000*(i*n+j); seed 0 (HEAD) / 1 (base) | `tournament.py` L150/L140, §1 | disjoint, below (≤ ~90,001 for a 9-deck pool) |
| E2 warm-up (WU_BASE) | 5,001,000 – 5,807,000 (9-deck pool) | `eval_pool.py:68,96-98,200` (`_seed(5_000_000, i, j, 0, 0)`) | disjoint, below |
| SideboardPlanner probes (E5b) | 9,000,000 – 10,700,001 (key_index 0..17, seat 0..1) | `sideboard_plan.py:106-118` | disjoint, below |
| Paired report (E4) | 20,261,213 – 20,321,217 (round/learning sub-bands) | `paired_report.py` L34, L51-53, L78-80; §3 | disjoint, below (20M band vs 50M band) |
| E6 (spec-only, G3-gated) | 40,000,002 – 40,600,002 | specs/E6.md; §7 | disjoint, below (40M band vs 50M band) |
| Optimiser (base, multiplicative) | unbounded family (seed × 7919 / 104729 / 1,000,003 / 31 / 977) | `optimiser.py` L97-217; §2 | different namespace: optimiser-internal RNGs, not protocol match seeds |
| Deck-construction RNGs | ≈ 2.026×10⁹ (BASE_SEED×100 + index) | `paired_report.py` L42-48; §3 | different namespace: RNG seeds for `random_deck`, not match seeds |

Conclusion: the E7 band (50,000,002 – 50,600,002, with the reserved 50,100,000 –
50,199,999 CAL block) is disjoint from every existing protocol seed band and
from E6, and the four E7 sub-bands (WU / CAL / EV / BOOT) are mutually
disjoint.
