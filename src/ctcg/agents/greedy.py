from __future__ import annotations
import random
from collections import Counter

from ..engine import Action, EndReact, Game, Mulligan, Pass, RollGig
from .common import HAND_EVAL, RolloutPolicy, determinize, mulligan_choice, prune, rollin_choice, settle


class GreedyAgent:
    """One-move lookahead: try every candidate action on re-dealt copies of the game, let the rival respond, and keep
    the action that leaves the best position. Every candidate is judged on the *same* sampled worlds, so differences
    between candidates are not just differences in luck.

    Candidates are only pruned when there are more than `max_cands` (rare: the busiest turns have about 50 options);
    pruning is by how much an action can change the game, never random, and Pass/EndReact are always kept."""

    def __init__(self, seed: int = 0, n_det: int = 1, max_cands: int = 60, ev=HAND_EVAL) -> None:
        self.rng = random.Random(seed)
        self.policy = RolloutPolicy(seed + 1)
        self.n_det = n_det
        self.max_cands = max_cands
        self.ev = ev
        self.stats: Counter = Counter()

    def worlds(self, game: Game) -> list[Game]:
        me = game.active
        return [determinize(game, me, random.Random(self.rng.random())) for _ in range(self.n_det)]

    def score_actions(self, game: Game, actions: list[Action], worlds: list[Game] | None = None) -> list[tuple[float, Action]]:
        me = game.active
        worlds = worlds if worlds is not None else self.worlds(game)
        scored = []
        for a in actions:
            if isinstance(a, Pass):
                scored.append((self.ev.score(game, me) - self.ev.pass_cost, a))   # nothing changes, small tie-break cost
                continue
            total = 0.0
            for w in worlds:
                g = w.clone()
                g.step(a)
                if not settle(g, me, self.policy, ev=self.ev):
                    self.stats["settle_truncated"] += 1
                total += self.ev.score(g, me)
            scored.append((total / len(worlds), a))
        return scored

    def choose(self, game: Game, actions: list[Action]) -> Action:
        if len(actions) == 1:
            return actions[0]
        if isinstance(actions[0], Mulligan):
            return mulligan_choice(game, actions)
        if isinstance(actions[0], RollGig):
            return rollin_choice(game, actions)
        self.stats["decisions"] += 1
        cands = prune(actions, self.max_cands, self.rng)
        if len(cands) < len(actions):
            self.stats["pruned_decisions"] += 1
        scored = self.score_actions(game, cands)
        best = max(s for s, _ in scored)
        return self.rng.choice([a for s, a in scored if s >= best - 1e-9])
