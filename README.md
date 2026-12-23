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

Milestone 1 — Original Optimiser Development:

The original optimiser and its subsequent competitive optimisation work established the project's initial deck-generation, simulation and optimisation foundations.

Milestone 2 — Rule-Correctness & Data-Integrity Foundation:

- Stage 0 — Baseline and provenance: complete, accepted, committed and pushed.
- Stage 1 — Eddie and sell-tag correctness: complete, accepted, committed and pushed.
- Stage 2 — Card identity, printing, ruleset versioning and errata: complete, accepted, committed and pushed.
- Stage 3 — Tournament legality and Night City's Most Wanted legality policy: complete, accepted, committed and pushed.
- Stage 4 — Ability coverage and execution correctness (R23–R27): complete and committed.
- Stage 5 — Simulation run records and version compatibility (R28–R29): complete and committed.
- Stage 6 — Full integration and final acceptance: in progress.

Milestone 2 is **not yet accepted**. Stages 0–5 are implemented and committed; their committed state is not an acceptance of the Milestone 2 milestone as a whole. Acceptance is pending completion of Stage 6 and the full-milestone acceptance review described in the controlling project brief.

Stage completion and acceptance are tracked separately from implementation and test results. Future milestones and workstreams will address the remaining competitive intelligence, advanced AI, validation, user interface and reporting requirements defined by the controlling project brief.