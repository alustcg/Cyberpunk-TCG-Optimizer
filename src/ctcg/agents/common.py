"""Shared pieces for the AI players: evaluation, hidden-information handling, quick policies."""
from __future__ import annotations
import math
import random
from collections import Counter

from ..cards import CardType
from ..cards.deckgen import legal_pool
from ..engine import (Action, Attack, Block, Call, Choose, EndReact, Game, Mulligan, Pass, Phase, Play, PlayLegend,
                      RollGig, Sell, StealGig, Activate)


# ------------------------------------------------------------------ evaluation
DEFAULT_WEIGHTS = {"gig": 40.0, "win_bonus": 400.0, "unit_base": 2.0, "unit_power": 1.2, "spent_factor": 0.6,
                   "hand": 2.0, "eddy_first5": 2.5, "eddy_extra": 1.0, "legend_area": 0.2, "legend_up": 1.0,
                   "deckout": 3.0,
                   # Features added by the audit. Default 0: they change nothing until a weight is set (by hand or
                   # with agents.tune), so the original behaviour is preserved exactly.
                   "ready_eddy": 0.0,       # an Eddie still ready can pay for a reaction on the rival's turn
                   "ready_legend": 0.0,     # a ready Legend can be spent or Called in reaction
                   "blocker": 0.0,          # a ready Unit with BLOCKER can redirect an attack
                   "adrenaline": 0.0,       # a Unit with ADRENALINE can attack the turn it is played
                   "gear": 0.0,             # each Gear attached to a Unit or Legend (beyond its power)
                   "fixer_die": 0.0}        # a die still in the fixer is a Gig still to come


class WeightedEval:
    """Position evaluation as a weighted sum. The default weights are the original hand-tuned ones; `agents.tune`
    searches for better weights by playing games. Terminal states are decisive (+/-1e4)."""
    name = "weights"

    def __init__(self, weights: dict | None = None) -> None:
        self.w = {**DEFAULT_WEIGHTS, **(weights or {})}
        self.pass_cost = 0.5 * self.w["gig"] / 40.0      # tie-break: ending the turn must beat "no change"

    def _side(self, g: Game, ps) -> float:
        w = self.w
        gigs = len(ps.gigs)
        s = w["gig"] * gigs + (w["win_bonus"] if gigs >= 7 else 0.0)
        for u in ps.field:
            s += (w["unit_base"] + w["unit_power"] * g.unit_power(u)) * (w["spent_factor"] if u.spent else 1.0)
        if w["blocker"] or w["adrenaline"] or w["gear"]:
            for u in ps.field:
                if not u.spent and "Blocker" in u.keywords:
                    s += w["blocker"]
                if "Adrenaline" in u.keywords:
                    s += w["adrenaline"]
                s += w["gear"] * len(u.gear)
            s += w["gear"] * sum(len(sl.gear) for sl in ps.legends)
        s += w["ready_eddy"] * sum(1 for e in ps.eddies if not e.spent)
        s += w["ready_legend"] * sum(1 for sl in ps.legends if not sl.spent)
        s += w["fixer_die"] * len(ps.fixer)
        s += w["hand"] * len(ps.hand)
        e = len(ps.eddies)
        s += w["eddy_first5"] * min(e, 5) + w["eddy_extra"] * max(0, e - 5)
        s += w["legend_area"] * len(ps.legends) + w["legend_up"] * sum(1 for sl in ps.legends if sl.face_up)
        if len(ps.deck) < 6:
            s -= (6 - len(ps.deck)) * w["deckout"]
        return s

    def score(self, g: Game, p: int) -> float:
        if g.done:
            return 0.0 if g.winner is None else (1e4 if g.winner == p else -1e4)
        return self._side(g, g.players[p]) - self._side(g, g.players[1 - p])

    def prob(self, g: Game, p: int) -> float:
        v = self.score(g, p)
        if abs(v) >= 1e4:
            return 1.0 if v > 0 else 0.0
        return 1.0 / (1.0 + math.exp(-v / (self.w["gig"])))


HAND_EVAL = WeightedEval()
HandEval = WeightedEval


def evaluate(g: Game, p: int) -> float:
    """The default hand-tuned evaluation of the position for player p (higher is better)."""
    return HAND_EVAL.score(g, p)


def win_prob(g: Game, p: int) -> float:
    return HAND_EVAL.prob(g, p)


# ------------------------------------------------------- hidden information
def _rival_seen(g: Game, rv) -> Counter:
    """Copies of each card the rival has already shown: field (with Gear), trash, removed, face-up Legends, Eddies."""
    seen: Counter = Counter()
    for c in list(rv.trash) + list(rv.removed) + [e.inst for e in rv.eddies if e.revealed]:
        seen[c.card.full_name] += 1
    for u in rv.field:
        seen[u.inst.card.full_name] += 1
        for gi in u.gear:
            seen[gi.card.full_name] += 1
    for sl in rv.legends:
        if sl.face_up:
            seen[sl.inst.card.full_name] += 1
            for gi in sl.gear:
                seen[gi.card.full_name] += 1
    return seen


def determinize(game: Game, me: int, rng: random.Random) -> Game:
    """A copy of the game consistent with everything `me` legitimately knows, with everything else re-sampled.

    Kept as it really is: public zones, my own hand, my own deck's *contents* (I know my own decklist; only the order
    is unknown, except a top card I know), Legends I have looked at, and Legends the rival has revealed.
    Re-sampled: the order of my own deck; which of my face-down Legends is which; the rival's unrevealed Legends; and the
    rival's hand and deck, drawn from cards that are legal for their Legends (at most three copies of a card, counting
    those already seen). The rival's actual hand and deck are never used."""
    g = game.clone()
    g.validate = False
    db = game.db
    mine, rv = g.players[me], g.players[1 - me]
    # --- my deck: contents known, order not (a top card I know stays on top)
    if g.phase != Phase.CHOICE or g.decision.player != me:
        keep = 1 if mine.deck and mine.known_top_uid == mine.deck[0].uid else 0
        rest = mine.deck[keep:]
        rng.shuffle(rest)
        mine.deck = mine.deck[:keep] + rest
    # --- my face-down Legends: I know the three I registered, not which slot holds which
    slots = [s for s in mine.legends if not s.face_up and not s.known]
    insts = [s.inst for s in slots]
    rng.shuffle(insts)
    for s, i in zip(slots, insts):
        s.inst = i
    # --- the rival's unrevealed Legends
    if db is not None:
        hidden = [s for s in rv.legends if not s.face_up and not s.revealed]
        if hidden:
            known_names = {s.inst.card.name for s in rv.legends if s.face_up or s.revealed}
            known_names |= {u.inst.card.name for u in rv.field if u.is_legend}
            known_names |= {c.card.name for c in rv.removed + rv.trash if c.card.card_type.value == "Legend"}
            options = [lg for lg in db.legends if lg.name not in known_names]
            rng.shuffle(options)
            picked, used = [], set(known_names)
            for lg in options:
                if lg.name not in used and len(picked) < len(hidden):
                    picked.append(lg)
                    used.add(lg.name)
            for s, lg in zip(hidden, picked):
                s.inst = g._inst(lg, 1 - me)
        # --- the rival's hand and deck: unseen cards drawn from what their Legends allow
        legend_names = [s.inst.card.full_name for s in rv.legends] + [u.inst.card.full_name for u in rv.field if u.is_legend]
        legend_names = legend_names[:3] if len(legend_names) >= 3 else legend_names
        pool = legal_pool(db, legend_names) if len(legend_names) == 3 else [
            c for c in db.cards.values() if c.card_type != CardType.LEGEND]
        seen = _rival_seen(g, rv)
        allowance = {c.full_name: max(0, 3 - seen[c.full_name]) for c in pool}
        n_hand, n_total = len(rv.hand), len(rv.hand) + len(rv.deck)
        names = [n for n, k in allowance.items() for _ in range(k)]
        rng.shuffle(names)
        by_name = {c.full_name: c for c in pool}
        cards = [g._inst(by_name[n], 1 - me) for n in names[:n_total]]
        while len(cards) < n_total:                       # tiny pools: allow repeats rather than fail
            cards.append(g._inst(rng.choice(pool), 1 - me))
        rng.shuffle(cards)
        rv.hand, rv.deck = cards[:n_hand], cards[n_hand:]
        rv.known_top_uid = None
    g.rng = random.Random(rng.random())
    return g


# --------------------------------------------------------------- quick policy
class RolloutPolicy:
    """Fast weighted-random play used inside simulations. Mostly sensible, never clever."""
    W = {Pass: 0.15, EndReact: 1.0, Attack: 2.0, Play: 2.0, PlayLegend: 1.5, Sell: 0.7, Call: 0.7, Activate: 1.0,
         Block: 1.0, Choose: 1.0, RollGig: 1.0, StealGig: 1.0}

    def __init__(self, seed: int = 0) -> None:
        self.rng = random.Random(seed)

    def choose(self, game: Game, actions: list[Action]) -> Action:
        if len(actions) == 1:
            return actions[0]
        if isinstance(actions[0], Mulligan):
            return mulligan_choice(game, actions)
        w = [self.W.get(type(a), 1.0) for a in actions]
        return self.rng.choices(actions, weights=w)[0]


def mulligan_choice(game: Game, actions: list[Action]) -> Action:
    """Keep a hand with at least two cards that can become Eddies and one cheap Unit."""
    hand = game.players[game.active].hand
    sellable = sum(1 for i in hand if i.card.can_be_sold_from_hand)
    cheap_unit = any(i.card.card_type == CardType.UNIT and (i.card.cost or 99) <= 4 for i in hand)
    keep = sellable >= 2 and cheap_unit
    want = Mulligan(not keep)
    return want if want in actions else actions[0]


def rollin_choice(game: Game, actions: list[Action]) -> Action:
    return max(actions, key=lambda a: a.sides)


def pick_by_eval(g: Game, me: int, actions: list[Action], maximize: bool, rng: random.Random,
                 limit: int = 8, ev=HAND_EVAL) -> Action:
    """One-move lookahead for small follow-up decisions (which Gig to steal, how to react, ...)."""
    if len(actions) == 1:
        return actions[0]
    cands = actions if len(actions) <= limit else rng.sample(actions, limit)
    best, best_v = cands[0], None
    for a in cands:
        c = g.clone()
        c.validate = False
        c.step(a)
        v = ev.score(c, me)
        v = v if maximize else -v
        if best_v is None or v > best_v:
            best, best_v = a, v
    return best


def settle(g: Game, me: int, policy: RolloutPolicy, max_steps: int = 60, ev=HAND_EVAL) -> bool:
    """After my action, play on until I am at a fresh Main/Rollin decision: my own follow-up choices
    (e.g. which Gig to steal) are made greedily, and the rival reacts as a sensible defender would
    (the option that is worst for me)."""
    steps = 0
    while not g.done and steps < max_steps:
        if g.active == me and g.phase in (Phase.MAIN, Phase.ROLLIN, Phase.MULLIGAN):
            return True
        acts = g.legal_actions()
        if isinstance(acts[0], (Mulligan, RollGig)):
            g.step(policy.choose(g, acts))
        else:
            g.step(pick_by_eval(g, me, acts, maximize=(g.active == me), rng=policy.rng, ev=ev))
        steps += 1
    return g.done                       # False: ran out of steps before reaching a decision point of mine


_PRIORITY = {Attack: 0, Play: 1, PlayLegend: 1, Activate: 2, Block: 2, Call: 3, Sell: 4, Choose: 1, StealGig: 1}


def prune(actions: list[Action], limit: int, rng: random.Random) -> list[Action]:
    """Keep at most `limit` candidates. Nothing is dropped unless there are more than `limit`; then the do-nothing
    options (Pass, EndReact) are always kept and the rest are ordered by how much they can change the game
    (attacks, plays, activations, then calls and sales) instead of at random."""
    if len(actions) <= limit:
        return actions
    keep = [a for a in actions if isinstance(a, (Pass, EndReact))]
    rest = [a for a in actions if not isinstance(a, (Pass, EndReact))]
    rng.shuffle(rest)                                     # ties within a priority class are broken at random
    rest.sort(key=lambda a: _PRIORITY.get(type(a), 5))
    return keep + rest[: limit - len(keep)]
