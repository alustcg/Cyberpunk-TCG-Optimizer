from __future__ import annotations
import random

from ..engine import Game, Action


class RandomAgent:
    def __init__(self, seed: int = 0) -> None:
        self.rng = random.Random(seed)

    def choose(self, game: Game, actions: list[Action]) -> Action:
        return self.rng.choice(actions)
