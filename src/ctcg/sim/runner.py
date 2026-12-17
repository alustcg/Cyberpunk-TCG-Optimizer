from __future__ import annotations
from collections import Counter

from ..cards import CardDB
from ..cards.deck import Deck
from ..engine import Game


def play_game(game: Game, agents, max_steps: int = 20000, check: bool = False) -> Game:
    game.validate = False
    steps = 0
    while not game.done:
        acts = game.legal_actions()
        game.step(agents[game.active].choose(game, acts))
        if check:
            game.check_invariants()
        steps += 1
        if steps > max_steps:
            raise RuntimeError("game did not terminate")
    return game


def run_many(db: CardDB, make_deck, make_agent, n: int, seed: int = 0, check: bool = False) -> Counter:
    import random
    rng = random.Random(seed)
    stats: Counter = Counter()
    for i in range(n):
        d0, d1 = make_deck(db, rng), make_deck(db, rng)
        g = Game.new(db, d0, d1, seed=rng.randrange(2**31))
        play_game(g, [make_agent(i * 2), make_agent(i * 2 + 1)], check=check)
        stats["games"] += 1
        stats[f"result:{g.result}"] += 1
        stats["turns"] += g.turn_number
        if g.winner is not None:
            stats["first_player_wins" if g.winner == g.first else "second_player_wins"] += 1
        stats["overtime"] += g.overtime
    return stats
