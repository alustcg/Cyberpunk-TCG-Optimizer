from __future__ import annotations
import random
from collections import Counter

from ..engine import Action, Game, Mulligan, Pass, Phase, RollGig
from .common import HAND_EVAL, RolloutPolicy, determinize, mulligan_choice, prune, rollin_choice
from .greedy import GreedyAgent


class MonteCarloAgent:
    """Determinized Monte Carlo search. Candidate actions (pre-selected by the greedy lookahead) are each played out on
    the same re-dealt worlds, with fast policies for both players, until the start of the agent's own next turn
    (`horizon_turns` turn starts of its own), and the resulting positions are scored. The same random stream is used
    for every candidate in a world, so candidates are compared on equal luck.

    A rollout that does not reach its horizon (it ran out of steps) is counted in `stats['truncated']`; such rollouts
    are scored where they stopped, and the count lets callers see how often that happens."""

    MAX_ROLLOUT_STEPS = 800

    def __init__(self, seed: int = 0, n_det: int = 6, horizon_turns: int = 1, top_k: int = 6, ev=HAND_EVAL) -> None:
        self.rng = random.Random(seed)
        self.n_det, self.horizon, self.top_k, self.ev = n_det, horizon_turns, top_k, ev
        self.greedy = GreedyAgent(seed + 7, n_det=1, max_cands=60, ev=ev)
        self.policy = RolloutPolicy(seed + 3)
        self.stats: Counter = Counter()

    def _rollout(self, g: Game, me: int) -> float:
        """Play on until the start of my `horizon`-th next turn (first Main decision of that turn) or the game ends."""
        start = g.turn_number
        seen: set[int] = set()
        steps = 0
        while not g.done:
            if g.phase == Phase.MAIN and g.active == me and g.turn_player == me and g.turn_number > start \
                    and g.turn_number not in seen:
                seen.add(g.turn_number)
                if len(seen) >= self.horizon:
                    break                                   # a clean boundary: my turn has just begun
            if steps >= self.MAX_ROLLOUT_STEPS:
                self.stats["truncated"] += 1
                break
            g.step(self.policy.choose(g, g.legal_actions()))
            steps += 1
        self.stats["rollouts"] += 1
        return self.ev.prob(g, me)

    def choose(self, game: Game, actions: list[Action]) -> Action:
        if len(actions) == 1:
            return actions[0]
        if isinstance(actions[0], Mulligan):
            return mulligan_choice(game, actions)
        if isinstance(actions[0], RollGig):
            return rollin_choice(game, actions)
        me = game.active
        worlds = [determinize(game, me, random.Random(self.rng.random())) for _ in range(self.n_det)]
        pre = sorted(self.greedy.score_actions(game, prune(actions, 60, self.rng), worlds=worlds[:1]), key=lambda t: -t[0])
        cands = [a for _, a in pre[: self.top_k]]
        if not any(isinstance(a, Pass) for a in cands):
            cands += [a for a in actions if isinstance(a, Pass)][:1]
        base = self.rng.randrange(10**9)
        best, best_v = cands[0], -1.0
        for a in cands:
            v = 0.0
            for k, w in enumerate(worlds):
                g = w.clone()
                g.step(a)
                self.policy.rng.seed(base + k)             # the same luck for every candidate in world k
                v += self._rollout(g, me)
            v /= len(worlds)
            if v > best_v:
                best, best_v = a, v
        self.stats["decisions"] += 1
        return best
