"""ABDW: a shallow adversarial search layered on top of the greedy lookahead.

``ABDWAgent`` extends :class:`GreedyAgent` so that, at its own decision nodes it proposes the
same candidate actions, and at the rival's nodes it answers with **Model C** — a *clairvoyant
best response*. Model C sees the full determinized world (it plays on sampled worlds, never on
the live hidden game), enumerates every legal opponent action with no opponent-side pruning, and
on ties breaks them deterministically in the canonical order returned by ``legal_actions()``.

Depth is the number of decision plies searched (our move, the rival's best response, ...).

- **Depth 1 is a compatibility mode**, not a literal one-ply minimax. It delegates exactly to
  ``GreedyAgent`` (shared RNG, policy, pruning, tie-breaks and scores), so ``abdw:1`` is the same
  agent as ``greedy`` for the same seed. This is the hard gate: ``abdw:1:2:60`` must equal
  ``greedy:2`` decision-for-decision.
- **Depth 2 and up** is the genuine adversarial search.

Root boundary. At the root the candidate actions are the *supplied* legal actions (the live
game's view for us); they are never derived from hidden live-game information. Hidden information
is only sampled to build the determinized worlds, and Model C's full information is confined to
opponent nodes operating on those worlds. The root/own nodes always see only our own view.

Information and determinism. The game is determinized once per decision node into ``n_det`` full
worlds; every candidate is judged on the same sampled worlds (equal luck). The search itself is
deterministic (canonical-order tie-breaks, no RNG) and alpha-beta bounds are local to each
determinized world (never reused across worlds). ``n_det``/``max_cands`` prune *our* root
candidates only — Model C is never pruned or weakened for speed.

What this measures. ABDW is a **clairvoyant best-response stress test**: a **heuristic
evaluation under a clairvoyant opponent model**. It is **not an estimate of ordinary opponent
play**, and it is **not a guaranteed lower bound on real-world win rate**. The internal search
opponent (Model C vs. Greedy settle) is distinct from the external match opponent; the two must
stay separate in any comparison record.
"""
from __future__ import annotations

from ..engine import Action, Game, Mulligan, RollGig
from .common import HAND_EVAL, mulligan_choice, prune, rollin_choice
from .greedy import GreedyAgent

NEG_INF = float("-inf")
POS_INF = float("inf")


class ABDWAgent(GreedyAgent):
    """Greedy lookahead plus a shallow adversarial search over a clairvoyant opponent model (Model C).

    See the module docstring for what depth means, the root/information boundary, and the mandatory
    terminology. At depth 1 this is exactly ``GreedyAgent``; deeper depths add the Model C response.
    """

    def __init__(self, seed: int = 0, depth: int = 2, n_det: int = 2, max_cands: int = 60, ev=HAND_EVAL) -> None:
        # Depth 1 must be byte-for-byte GreedyAgent: identical RNG, policy, n_det, max_cands, ev.
        super().__init__(seed, n_det, max_cands, ev=ev)
        self.depth = depth

    # ------------------------------------------------------------- public API
    def choose(self, game: Game, actions: list[Action]) -> Action:
        if self.depth == 1:
            # Compatibility mode: exact delegation. Same RNG, prune order, scores, tie-break and
            # settle behaviour as GreedyAgent.choose — structurally identical.
            return super().choose(game, actions)
        # Non-branching setup decisions are handled exactly as Greedy handles them (deterministic,
        # no hidden-information dependence), so only genuine branching decisions enter the search.
        if len(actions) == 1:
            return actions[0]
        if isinstance(actions[0], Mulligan):
            return mulligan_choice(game, actions)
        if isinstance(actions[0], RollGig):
            return rollin_choice(game, actions)
        return self._root(game, actions)

    def score_actions(self, game: Game, actions: list[Action], worlds: list[Game] | None = None) -> list[tuple[float, Action]]:
        """Candidate-action scores, for explanation.

        Depth 1: exactly Greedy's scores (compatibility mode — they *are* Greedy's). Depth 2+: genuine
        ABDW search values (the clairvoyant best-response value of each candidate), *not* the inherited
        greedy lookahead. Every failure is a server error, never a fallback to another evaluator."""
        if self.depth == 1:
            return super().score_actions(game, actions, worlds)
        me = game.active
        worlds = worlds if worlds is not None else self.worlds(game)
        return [(self._value_of(game, a, me, worlds), a) for a in actions]

    # ------------------------------------------------------------- search
    def _value_of(self, game: Game, a: Action, me: int, worlds: list[Game]) -> float:
        """Average, over the sampled worlds, of the minimax value after playing candidate ``a``."""
        total = 0.0
        for w in worlds:
            g = w.clone()
            g.step(a)
            total += self._search(g, me, self.depth - 1, NEG_INF, POS_INF)   # fresh world-local bounds
        return total / len(worlds)

    def _search(self, g: Game, me: int, depth: int, alpha: float, beta: float) -> float:
        """Minimax value of ``g`` (a determinized world) for player ``me``, over ``depth`` more plies.

        Our nodes are max, Model C's nodes are min (every legal action, canonical order, no pruning).
        Alpha-beta bounds are local to this world and never reused across worlds. Deterministic."""
        self.stats["abdw_nodes"] += 1
        if g.done or depth == 0:
            return self.ev.score(g, me)
        acts = g.legal_actions()
        if not acts:                                   # defensive: treat an actionless non-done node as a leaf
            return self.ev.score(g, me)
        if g.active == me:                             # our node (max)
            best = NEG_INF
            for a in acts:
                g2 = g.clone()
                g2.step(a)
                v = self._search(g2, me, depth - 1, alpha, beta)
                if v > best:
                    best = v
                if best > alpha:
                    alpha = best
                if alpha >= beta:
                    self.stats["abdw_cutoffs"] += 1
                    break
            return best
        # Model C node (min): enumerate EVERY legal action, canonical order, no opponent-side pruning (C2).
        # The opponent model is never cut off or weakened for speed: every legal reply is explored. We still
        # tighten ``beta`` so our (max) side above can prune its own candidates, but we never break here.
        best = POS_INF
        for a in acts:
            g2 = g.clone()
            g2.step(a)
            v = self._search(g2, me, depth - 1, alpha, beta)
            if v < best:
                best = v
            if best < beta:
                beta = best
        return best

    def _root(self, game: Game, actions: list[Action]) -> Action:
        me = game.active
        self.stats["decisions"] += 1
        cands = prune(actions, self.max_cands, self.rng)              # our-side root candidate limit only
        if len(cands) < len(actions):
            self.stats["pruned_decisions"] += 1
        worlds = self.worlds(game)                                    # determinize once, shared by all candidates
        best, best_v = cands[0], None
        for a in cands:
            v = self._value_of(game, a, me, worlds)
            if best_v is None or v > best_v:
                best, best_v = a, v
        return best
