# Deck optimiser

    python -m ctcg.optim.optimiser --fmt bo3 --agent greedy --generations 20 --population 12 --offspring 12 \\
        --gauntlet 10 --matches 2 --holdout 12 --workers 8 --out results/optim1
    # resume after an interruption:  add --resume
    # start from your own decks:     --seed-decks mydecks.json      keep fixed opponents: --benchmark-decks meta.json

## What it does
1. **Population.** Decks are 3 Legends + 40-50 main cards + a 7-card sideboard (at most 3 copies of a card across both, every card within the Legends' RAM). Start from random legal decks and/or your own.
2. **Breeding.** Children come from mutation (swap a main card, swap a sideboard card, move a card between main and sideboard, resize the main deck, occasionally replace a Legend) and crossover. `optim/genome.py` repairs every child so it is always legal (tests check this over hundreds of mutations).
3. **Evaluation.** Every deck plays full Bo1 or Bo3 matches against the same **gauntlet** of opponents. The gauntlet is rebuilt every generation from your *benchmark decks* (if any), the last few generation champions (so the search must keep beating its own past), and fresh random decks (so it cannot overfit to one opponent).
4. **Selection.** The best decks survive (duplicates removed) and the cycle repeats. Each generation logs how many children beat the parent they came from.
5. **Generalisation check.** A fixed *holdout* set of decks is never used for selection. The champion is tested on it every few generations and at the end; the report shows win rate with a 95% interval.

## Match rules modelled (`sim/match.py`)
- **Bo1:** both players' Legends are revealed before the game and each may sideboard (swap cards between main and the 7-card sideboard) with that knowledge.
- **Bo3:** game 1 is played with the registered main decks and the Legends hidden. Sideboarding is only possible after game 1, and **each player reveals all their Legends at the end of game 1** (setting `reveal_legends_after_game1`). Players re-sideboard from their original decklist before game 3. The loser of a game chooses who goes first in the next. Decklists are always restored afterwards.
- Not modelled: the round time limit (a match always finishes) and sideboard choices based on what was seen in game 1 beyond the revealed Legends. (The E7 harness, `StateAwareSideboard` in `ctcg/optim/matchup.py`, is the scaffolding for that increment: it already receives the match score, game number and opponent-Legend knowledge via `match_state`, and the identity rule proves it does not alter base-policy behaviour. The state-aware decision logic itself remains unimplemented — `results/benchmark_v1/specs/E7.md` §11.)
- Note: the written Tournament Rules text I was given only requires the Legend reveal at the end of the match; the game-1 reveal follows your description of the rules.

## How sideboarding is decided
Tournament Rule 3.4.4 is enforced as code (`ctcg.cards.sideboarding_problems`, checked before every game; a policy that breaks it raises `IllegalSideboarding`): sideboarding only moves cards between the main deck and the sideboard, so no new cards and no Legend changes; the main deck keeps at least 40 and at most 50 cards; the sideboard keeps at most 7. After every game the deck returns to its registered list (each game's configuration is built from the original decklist). The 3-minute time limit is not modelled.

The optimiser learns a **matchup table** from every game it plays: for each (card in my deck, Legend in the opponent's deck) how my games went compared with my average against that Legend, shrunk toward zero while data is thin. The table is saved in the checkpoint.

**Sideboard policies, by role (Step 5):** each policy is a distinct, named thing — `NoSideboard` (baseline: never swaps), and two score-based policies that use the table to make moves the rule allows (swap a main card for a sideboard card, bring a sideboard card in — main up to 50 — or put a main-deck card out — sideboard up to 7, main never below 40; adding or cutting needs a clearer signal than swapping):

- **`TableSideboard`** — the *competitive* policy (phase-6.3 scripts, the paired report, the baseline harnesses). Behaviour unchanged by Step 5.
- **`FastSideboard`** — the *named fast inner-loop policy*: what the optimiser's evaluation loop passes to every match. It plans with exactly the same table-score algorithm (no probe games, no measurement — thousands of inner-loop evaluations must stay cheap), but it records its identity (`FastSideboard.identity`: policy name, `min_gain`, `max_moves`, table prior and games) so a run can state exactly which policy evaluated a deck, and it stays distinguishable from the competitive `TableSideboard`.
- **`SideboardPlanner`** (the Step 5 package, `optim/sideboard_plan.py`) — the *measured* tournament policy: instead of trusting table scores it actually plays bounded probe games (one shared baseline game per seat, then one game per candidate move; budget `2 + 2 × min(8, candidates)` games, capped at 18 per probe) to measure each candidate move's gain, then applies the single best move only if its measured gain is ≥ 0.5. Round 2 (re-sideboard before game 3) is opt-in (`round2=True`); `max_moves` is kept for source compatibility but the planner applies at most one move per round. On budget exhaustion it raises `SideboardBudgetError` explicitly — no silent fallback, no partial selection. `plan_reported()` returns the status (`planned` / `no_legal_swaps` / `no_improvement`), the measured gain, the move, games played, and provenance (pinned reference-suite identity, opponent deck filename + SHA-256).

Early in a run the table is empty and no score-based moves happen; it fills as games are played, so sideboards start to matter after the first few generations.

## Output (`--out`)
`best_deck.json` (champion + holdout result), `report.md` (champion list, generation table, per-card diagnostics), `history.csv`, `gen_NNN.json` (population, fitness, what changed vs the previous champion), `checkpoint.json` (resume).

## Reading the results honestly
- Fitness is a win rate over few matches and is noisy; compare holdout numbers with their intervals, not single generations.
- Card diagnostics show play rate and win rate when played vs not played. They are descriptive (cards played are also drawn in good games), not proof a card is good.
- Strength depends on the agent. The greedy agent plays sensibly but not like an expert, so results show what is strong *for that player*. Better agents (Monte Carlo, learned) should be used for final decisions.
- Scaling: a generation costs (population + offspring) x gauntlet x matches x ~1.8 games x ~0.5 s of CPU. Use `--workers` equal to your core count.

## Measured so far (read this before trusting any deck)
- **Quick agents (`--agent random`), 40 generations, 8 parents + 8 children, 8-deck gauntlet x 3 Bo3 matches:** the champion won **59.2% +/- 6.2** over 240 matches against 12 held-out decks, while the starting decks won **41.9% +/- 3.1** over 960 matches against the same held-out decks. That is a clear improvement, so the search machinery works: it finds decks that generalise to opponents it never played during selection. It took about 5 minutes on one core and was resumed from its checkpoint partway through.
- **Greedy agent, 6 generations of 4 + 4 decks, 3 opponents x 1 match:** far too small to say anything (champion 41.7% +/- 18 over 24 matches). Greedy games are about 20 times slower than quick-agent games, so a meaningful greedy run needs many cores or hours. Treat greedy-agent results as unproven until you have run something like 30+ generations with a gauntlet of 8-10 and 3+ matches per pair.
- The quick-agent result shows the optimiser improves decks *for random-ish play*; it does not yet show those decks are strong for a skilled player.
