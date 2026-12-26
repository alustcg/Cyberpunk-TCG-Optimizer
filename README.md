# Cyberpunk TCG Optimizer

Local Cyberpunk TCG deck-building, rules-engine simulation and competitive optimisation platform (Python).

The project aims to provide genuinely rule-correct deck construction, AI-vs-AI game simulation, matchup analysis and evolutionary deck optimisation using the Cyberpunk TCG card database, authoritative rules and tournament policies.

The long-term objective is not simply to generate legal decks, but to identify, evaluate and explain competitive strategies while accurately modelling card interactions, abilities, game rules and tournament restrictions.

## Setup (Windows)

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev,learn]"
pytest
python -m ctcg.cards.report
python -m ctcg.ui
```

Alternatively, launch the application using `scripts\run_app.bat`.

## Other Useful Commands

```powershell
python -m ctcg.sim.benchmark
scripts\run_optimiser.bat
python -m ctcg.sim.tournament
```

- `ctcg.cards.report` — card database quality and validation report.
- `ctcg.sim.benchmark` — estimates simulation performance on the current PC.
- `run_optimiser.bat` — recommended evolutionary optimisation workflow.
- `ctcg.sim.tournament` — round-robin tournament simulations.

## Quick Start (Simulation)

```python
from ctcg.cards import load_cards
from ctcg.cards.deckgen import random_deck
from ctcg.agents.basic import RandomAgent
from ctcg.sim.runner import run_many

print(
    run_many(
        load_cards("data"),
        random_deck,
        lambda i: RandomAgent(i),
        1000,
    )
)
```

## Project Layout

- `data/` — card CSVs and structured game data. CSV files are the source of truth for card attributes and current card text.
  - `data/card_images/` — card images. Filenames come from the CSV `image_file` field (for example, `image_58.png`). The old `../../raw/` folder component is ignored.
  - Card images should be 733 × 1024 pixels, 96 dpi, 24-bit PNG. The data report checks image dimensions and reports deviations.
  - `data/rulesets/` — ruleset versioning, legality and related structured data.
  - `data/training_data/` — competitive reference and research material. Contents are not automatically treated as optimiser training data or seed decks.
- `src/ctcg/cards/` — card models, CSV loading, data validation, deck legality validation and random deck generation.
- `src/ctcg/versioning/` — card printing identity, source provenance, ruleset versioning, errata and effective-text resolution.
- `src/ctcg/engine/` — deterministic rules engine: game state, legal actions, turn flow, payment, attack, reaction, fight, steal, overtime, effects, programs, abilities and game steps.
- `src/ctcg/agents/` — AI players, including random, greedy and Monte Carlo approaches. See `docs/AI.md`.
- `src/ctcg/optim/` — deck genomes, mutation, crossover, constrained repair, matchup evaluation, sideboard policy and evolutionary optimisation. See `docs/OPTIMISER.md`.
- `src/ctcg/sim/` — BO1/BO3 match simulation, game runner, batch statistics and round-robin tournaments.
- `src/ctcg/ui/` — local web application. See `docs/UI.md`.
- `scripts/` — Windows launchers for the application, optimiser and benchmark.
- `docs/AUDIT.md` — technical audit, known defects, open rules questions and measurements.
- `docs/RULES_SPEC.md` — engine-oriented rules specification and modelling decisions.
- `docs/reference/CYBERPUNK_TCG_OPTIMIZER_COMPLETE_PROJECT_BRIEF.md` — controlling project brief and functional requirements.
- `milestone_2_plan_v1.md` — staged rule-correctness and data-integrity development plan.
- `milestone_3_plan_v1.md` — approved Milestone 3 scope (2026-12-25): corrected sideboarding capability list (R1–R3), the `§10.4` GA-sideboarding determination, the `§10.6` `SideboardPlanner`/`ReferenceSuite` traceability table, and the accepted read-only R1 finding record (plan §5).
- `milestone_3_r1_observation_programme_report_v1.md` — R1 statistical audit and proposed observation programme. **DRAFT, not approval-ready**: it approves, schedules, and records no simulation, bootstrap, or back-test.
- `results/` — recorded outputs and benchmark infrastructure:
  - `results/eor2026_chicago_baseline/` — EOR 2026 Chicago competitive holdout baseline and match records.
  - `results/benchmark_v1/` — G2 Stage 1.5 benchmark infrastructure: experiment specs (E0–E6), shared 9-deck pool, provenance manifest, seed map, driver stubs and G3 execution conventions. **Authoring only** — no simulations, tests, training, timing runs, or benchmark executions were performed, and the driver stubs throw by design. See `results/benchmark_v1/README.md`, `results/benchmark_v1/conventions.md`, `results/benchmark_v1/seed_map.md` and `results/benchmark_v1/specs/` (including the specification-only `specs/E6.md`).

## Rules and Card Data

The optimiser must distinguish between:

- Card identity and individual physical printings.
- Original printed card text and currently effective rules text.
- Card payment symbols (`eddie_symbol`) and sale eligibility (`sell_tag`).
- Current tournament legality and historical or future-dated legality records.

Card printing identity includes set identification and the exact printed card number. Numbering may restart within different sets, so card numbers must be interpreted alongside their set identity.

Ruleset, errata and legality records carry source provenance and effective dates. Unverified or conflicting information must not silently become authoritative.

New rules and expansions are normally added when they become effective or are released. A complete expansion card list may be added earlier once it is fully confirmed and publicly available. Speculative, incomplete or unconfirmed information must not be introduced into the active card database.

Tournament legality is versioned and effective-dated. The system must distinguish sanctioned tournament restrictions from the mechanical functionality of cards, allowing appropriate casual and historical analysis without weakening current tournament validation.

## Deck Construction and Tournament Data

The system supports deck generation, optimisation, matchup evaluation and sideboard analysis.

Tournament deck submissions must be resolved against the card database rather than accepted solely on matching card-name text. Ambiguous or unknown card identities must be reported explicitly.

Imported decklists and canonical tournament exports are separate from the original submitted files. Original submissions must be preserved unchanged.

Import must accommodate supported human-submitted decklist formats, while export uses a consistent canonical format with database-resolved card names and categorisation.

Sideboards support 0–7 cards, subject to the applicable tournament rules. Legends cannot be placed in the sideboard. Main-deck composition and other construction restrictions must be validated against the applicable ruleset.

Competitive reference decklists are not automatically considered validated strategies, optimiser seeds or training targets. Training and independent validation data must remain appropriately separated.

## Optimisation and Competitive Evaluation

The optimiser is intended to support:

- Generating new decks from the legal card pool.
- Optimising existing decks.
- Building and optimising decks around one, two or three selected Legends.
- Comparing decks, strategies and opponents.
- Evaluating BO1 and BO3 performance.
- Evaluating matchup-specific sideboard strategies.
- Identifying card synergies, interactions, combinations and potential win conditions.
- Explaining why a deck performs well or poorly.

Selected Legends are hard constraints throughout the optimisation process, not merely preferences or initial-generation suggestions.

Legal construction and competitive strength are separate evaluation dimensions. Results must distinguish between impossible or illegal combinations, legal but weak strategies, promising strategies and strategies whose strength has been independently demonstrated.

## Rules Engine and Ability Correctness

The rules engine and AI agents must use the same legal-action system. Agents must not bypass game rules or gain access to actions unavailable to a legal player.

Card abilities and keyword mechanics must be evaluated against authoritative card text and the Comprehensive Rules.

Ability implementation coverage is a separate concern from card registration. A registered ability or handler does not establish that its behaviour is correct.

The coverage system is intended to distinguish:

- Unregistered abilities.
- Registered but empty or stub abilities.
- Incomplete implementations.
- Behaviourally verified abilities.

Behavioural verification requires tests demonstrating every declared required behaviour. Missing or unsupported behaviour must be reported explicitly.

Competitive execution must not silently ignore unsupported abilities. Where required card behaviour is incomplete or unverified, the limitation must be surfaced and handled by the applicable execution gate.

## Development and Verification

Development is organised into explicit milestones and stages.

Each stage has defined scope, tests, regression gates and review requirements. Passing tests alone does not establish that a feature is rules-correct: implementation and test behaviour must also be checked against the controlling project brief, approved design and authoritative rules sources.

The optimiser must not silently repair illegal submissions, invent missing card data or treat unimplemented card abilities as successfully simulated.

Changes to rules, card data or engine behaviour must be evaluated for their effects on existing interactions, synergies, combinations and previously valid game lines. Newly enabled and invalidated interactions must be identified rather than assumed to remain unchanged.

Implementation, verification, independent review and acceptance are distinct steps. A feature must not be described as accepted merely because its code has been written or its tests pass.

## Current Development Status

The statuses below deliberately distinguish implementation, verification, committed/pushed state and acceptance: a feature that is committed and whose tests pass is not thereby accepted.

Milestone 1 — Original Optimiser Development:

The original optimiser and its subsequent competitive optimisation work established the project's initial deck-generation, simulation and optimisation foundations.

Milestone 2 — Rule-Correctness & Data-Integrity Foundation:

- Stages 0–5 — baseline and provenance; Eddie and sell-tag correctness; card identity, printing, ruleset versioning and errata; tournament legality and Night City's Most Wanted legality policy; ability coverage and execution correctness (R23–R27); simulation run records and version compatibility (R28–R29): implemented, verified against each stage's gates, committed and pushed.
- Stage 6 — Full integration and regression: work complete and verified against all listed gates (`milestone_2_stage6_report.md`), committed and pushed (`390a96f`).

Milestone 2 as a whole is **not yet accepted**. Implementation, verification, independent review and acceptance are distinct steps under the controlling project brief; the committed and verified state of Stages 0–6 is not an acceptance of the milestone. Acceptance is pending the full-milestone acceptance review, and no such acceptance is recorded in the repository.

Milestone 3 — Sideboarding and competitive-evaluation infrastructure:

Implemented and committed (all pushed to `main`):

- Package 1 — EOR 2026 Chicago competitive holdout integration and agent baseline (`9e8dda1`); outputs under `results/eor2026_chicago_baseline/`.
- Package 2 — pool status vocabulary with split/usage gating and run-record provenance (`1b688e8`); `COVERAGE_FAILURE` and all-unevaluable semantics (`24a0f5f`); candidate-attributed disclosure ownership and pool shutdown on every exit (`87ff1f1`); explanation safety with net-zero live RNG/state side effects (`7d6f025`); ABDW adversarial-search agent (`0179cf0`); `SideboardPlanner` and `ReferenceSuite` with their 15-test reference suite (`97bfcbe`).

Approved scope and outstanding work (`milestone_3_plan_v1.md`, approved 2026-12-25, committed `513dcb2`):

- **§10.4** (genome-level sideboarding by the GA): determination confirmed — satisfied by the GA's own search space and fitness; no work required.
- **R1 — state-aware sideboarding (brief §10.3): unresolved finding.** The read-only investigation is complete; the final statistical audit is recorded in plan §5.4 and accepted as a **read-only finding** (2026-12-25), which is not implementation authorization. No source, schema, test, CSV, or benchmark change is authorised by R1. The R1 observation programme report (`milestone_3_r1_observation_programme_report_v1.md`, committed `dc7eef6`) is a **draft, not approval-ready**; no simulation, bootstrap, or back-test has been run, scheduled, or approved.
- **R2 — extended sideboard-effect isolation experiments:** specified for G3 and **blocked on a separate G3 execution approval**. Cross-suite competitive validation of the `§10.6` architecture is not yet demonstrated for the same reason.
- **R3 — making `SideboardPlanner` selectable in a competitive path** (protocol adapter): **not implemented** (by design); optional, unscheduled, and subject to a separate user decision. `TableSideboard` remains the standing competitive evaluation and reporting policy, and `SideboardPlanner` must not silently replace it.
- **G2 — Stage 1.5 benchmark infrastructure:** complete as authored (the 17 files under `results/benchmark_v1/`, committed `b860d64`, pushed). **Authoring only** — no simulations, tests, training, timing runs, or benchmark executions were performed, and the driver stubs throw by design.
- **E6 — specification only** (`results/benchmark_v1/specs/E6.md`); not executed. **G3 execution has not been authorised.**

Milestone 3 has not been declared accepted; acceptance is a separate, explicit step.

Stage completion and acceptance are tracked separately from implementation and test results. Future milestones and workstreams will address the remaining competitive intelligence, advanced AI, validation, user interface and reporting requirements defined by the controlling project brief.