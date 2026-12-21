
# Cyberpunk TCG Optimizer

Local Cyberpunk TCG deck-building, rules-engine simulation and competitive optimisation platform (Python).

The project aims to provide rule-correct deck construction, AI-vs-AI game simulation, matchup analysis and evolutionary deck optimisation using the Cyberpunk TCG card database and tournament rules.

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
  - `data/rulesets/` — ruleset versioning data.
  - `data/training_data/` — competitive reference and research material. Its contents are not automatically treated as optimiser training data or seed decks.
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

Ruleset and errata records carry source provenance and effective dates. Unverified or conflicting information must not silently become authoritative.

New rules and expansions are normally added when they become effective or are released. A complete expansion card list may be added earlier once it is fully confirmed and publicly available. Speculative, incomplete or unconfirmed information must not be introduced into the active card database.

## Deck Construction and Tournament Data

The system supports deck generation, optimisation, matchup evaluation and sideboard analysis.

Tournament deck submissions must be resolved against the card database rather than accepted solely on matching card-name text. Ambiguous or unknown card identities must be reported explicitly.

Imported decklists and canonical tournament exports are separate from the original submitted files. Original submissions must be preserved unchanged.

Sideboards support 0–7 cards, subject to the applicable tournament rules. Legends cannot be placed in the sideboard. Main-deck composition and other construction restrictions must be validated against the applicable ruleset.

Competitive reference decklists are not automatically considered validated strategies, optimiser seeds or training targets.

## Development and Verification

Development is organised into explicit milestones and stages.

Each stage has defined scope, tests, regression gates and review requirements. Passing tests alone does not establish that a feature is rules-correct: implementation and test behaviour must also be checked against the controlling project brief, approved design and authoritative rules sources.

The optimiser must not silently repair illegal submissions, invent missing card data or treat unimplemented card abilities as successfully simulated.

Competitive evaluation must account for ability implementation coverage. Where required card behaviour is missing, incomplete or unverified, the limitation must be surfaced rather than silently ignored.

## Current Development Status

Milestone 2 — Rule-Correctness & Data-Integrity Foundation:

- Stage 0 — Baseline and provenance: accepted, committed and pushed.
- Stage 1 — Eddie and sell-tag correctness: accepted, committed and pushed.
- Stage 2 — Card identity, printing, ruleset versioning and errata: implementation undergoing independent review and correction.
- Stages 3–6: not yet completed.

Stage completion and acceptance are tracked separately from implementation and test results. An implemented feature must not be described as accepted until its review and acceptance criteria are satisfied.
