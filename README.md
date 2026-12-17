# Cyberpunk TCG Optimizer
Local deck-building, simulation and optimisation platform (Python).

## Setup (Windows)
    python -m venv .venv && .venv\Scripts\activate
    pip install -e .[dev,learn]
    pytest
    python -m ctcg.cards.report        # data-quality report
    python -m ctcg.ui                  # the app (or double-click scripts\run_app.bat)
    python -m ctcg.sim.benchmark       # how long will an optimisation take on this PC?
    scripts\run_optimiser.bat          # the recommended real optimisation run

## Quick start (simulation)
    from ctcg.cards import load_cards
    from ctcg.cards.deckgen import random_deck
    from ctcg.agents.basic import RandomAgent
    from ctcg.sim.runner import run_many
    print(run_many(load_cards("data"), random_deck, lambda i: RandomAgent(i), 1000))

## Layout
- data/        card CSVs (source of truth for card stats); card images go in data/card_images/ (file names come from the CSV `image_file`, e.g. image_58.png; its old ../../raw/ folder part is ignored). Images are 733x1024, 96 dpi, 24-bit PNG; the data report warns about any other size
- src/ctcg/cards/   models, CSV loader, data validator, deck legality validator, random deck generator
- src/ctcg/engine/  deterministic rules engine: state, actions, game (turn flow, payment, attack/react/fight/steal, overtime), fx.py (decisions, modifiers, step interpreter), programs.py (all 34 Programs), abilities.py + abilities_units.py + abilities_legends.py + steps.py (all 17 Gear, 73 Units and 26 Legends)
- src/ctcg/agents/  random, greedy lookahead and Monte Carlo players (see docs/AI.md)
- src/ctcg/optim/   deck genome (mutation, crossover, repair), matchup table + sideboard policy, evolutionary optimiser (see docs/OPTIMISER.md)
- src/ctcg/sim/     Bo1/Bo3 match simulator (sim/match.py), game runner, batch statistics and round-robin tournaments (python -m ctcg.sim.tournament)
- src/ctcg/ui/      the local web app (docs/UI.md)
- scripts/         Windows launchers (app, optimiser, benchmark)
- docs/AUDIT.md     technical audit: defects found and fixed, open rules questions, measurements
- docs/RULES_SPEC.md  engine-oriented restatement of the rules plus v0 modelling decisions

## Assumptions to confirm
- Copy limit (3) is counted by name + subtitle across main + sideboard.
- Sideboard must be 0 or 7 cards (Tournament Rules 2.1.3); 40-50 main.
