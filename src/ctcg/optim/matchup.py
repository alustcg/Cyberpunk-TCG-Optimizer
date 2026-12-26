"""What the optimiser has learned about card-vs-Legend matchups, and the sideboard policies built on it."""
from __future__ import annotations

import inspect

from ..cards import CardDB, Deck
from .genome import copy_deck

MAIN_MIN, MAIN_MAX, SIDEBOARD_MAX = 40, 50, 7


class MatchupTable:
    """For every (card in my deck, Legend in the opponent's deck): how my games went, relative to how
    my games against that Legend went on average. Shrunk toward zero, so little data means 'no opinion'."""

    def __init__(self, prior: float = 12.0) -> None:
        self.prior = prior
        self.card: dict[str, list[float]] = {}      # "card||legend" -> [points, games]
        self.base: dict[str, list[float]] = {}      # legend -> [points, games]
        self.games = 0

    @staticmethod
    def _k(card: str, legend: str) -> str:
        return f"{card}||{legend}"

    def add_side(self, cards, opp_legends, points: float) -> None:
        for lg in opp_legends:
            b = self.base.setdefault(lg, [0.0, 0.0])
            b[0] += points; b[1] += 1
            for c in cards:
                e = self.card.setdefault(self._k(c, lg), [0.0, 0.0])
                e[0] += points; e[1] += 1

    def add_game(self, rec: dict) -> None:
        """rec: {'a': card names, 'la': legends, 'b': ..., 'lb': ..., 'winner': 0/1/None}"""
        w = rec["winner"]
        pa = 0.5 if w is None else float(w == 0)
        self.add_side(rec["a"], rec["lb"], pa)
        self.add_side(rec["b"], rec["la"], 1.0 - pa)
        self.games += 1

    def delta(self, card: str, opp_legend: str) -> float:
        e, b = self.card.get(self._k(card, opp_legend)), self.base.get(opp_legend)
        if not e or not b or b[1] == 0:
            return 0.0
        base = b[0] / b[1]
        return (e[0] + self.prior * base) / (e[1] + self.prior) - base

    def score(self, card: str, opp_legends) -> float:
        return sum(self.delta(card, lg) for lg in opp_legends)

    def to_dict(self) -> dict:
        return {"prior": self.prior, "card": self.card, "base": self.base, "games": self.games}

    @classmethod
    def from_dict(cls, d: dict | None) -> "MatchupTable":
        t = cls((d or {}).get("prior", 12.0))
        if d:
            t.card, t.base, t.games = d["card"], d["base"], d["games"]
        return t


class NoSideboard:
    """Never swaps: plays the registered main deck every time.

    ``pick_first`` implements Tournament Rule 3.4.1 for a player with no strategy: the loser plays first
    themselves (the historical default, preserved for backward compatibility).

    ``plan`` optionally accepts a keyword-only ``match_state`` (a dict with the current game number and
    scoreline). ``NoSideboard`` ignores it, so behaviour is identical for BO1 and every BO3 game — the
    registered deck is always played.
    """
    def plan(self, db: CardDB, deck: Deck, opp_legends: list[str], *, match_state: dict | None = None) -> Deck:
        return deck

    def pick_first(self, game_no: int, my_score: int, opp_score: int) -> int:
        """The losing player (self) goes first in the next game."""
        return 0  # 0 = "I (the loser) start"



class TableSideboard:
    """Reconfigures the deck for a matchup when the table says it helps. Moves allowed by Tournament Rule 3.4.4:
    swap a main-deck card for a sideboard card, bring a sideboard card in (main up to 50), or put a main-deck card
    out (sideboard up to 7, main never below 40). Adding or cutting needs a clearer signal than swapping."""

    def __init__(self, table: MatchupTable, min_gain: float = 0.01, max_moves: int = 7) -> None:
        self.table, self.min_gain, self.max_moves = table, min_gain, max_moves

    @staticmethod
    def _move(zone_from: dict, zone_to: dict, name: str) -> None:
        zone_from[name] -= 1
        if zone_from[name] == 0:
            del zone_from[name]
        zone_to[name] = zone_to.get(name, 0) + 1

    def pick_first(self, game_no: int, my_score: int, opp_score: int) -> int:
        """The losing player (self) goes first in the next game — the historical default.

        A strategic policy could use the scoreline here (e.g. pick the side that has the
        stronger opening on the matchup table) and return 0 for "I start" or 1 for
        "opponent starts". This implementation deliberately does not, so the optimiser's
        search is not biased by an unmodelled starting-player heuristic.
        """
        return 0  # 0 = "I (the loser) start"

    def plan(self, db: CardDB, deck: Deck, opp_legends: list[str], *, match_state: dict | None = None) -> Deck:
        """Choose the deck to play, from `deck`'s registered (original) list.

        ``match_state`` (keyword-only, optional) carries the situation when it is given:
        ``game_no`` (1-based), ``my_score``/``opp_score`` and ``opp_legends_known``. A policy called
        the historical three-arg way (no ``match_state``) still works unchanged. The state does not
        alter the table lookup itself (card-vs-Legend strength is the only signal this policy has);
        it exists so a policy may *choose* to sideboard, which is what `match.py` gates on via
        `sideboarding_problems`. The returned deck is always legal against `deck`'s registered list,
        per Tournament Rule 3.4.4.
        """
        if not deck.sideboard:
            return deck
        d = copy_deck(deck)
        sc = lambda c: self.table.score(c, opp_legends)
        for _ in range(self.max_moves):
            main, side = sum(d.main.values()), sum(d.sideboard.values())
            best = None                                            # (gain, kind, main card, side card)
            for s_card in d.sideboard:
                for m_card in d.main:
                    gain = sc(s_card) - sc(m_card)
                    if s_card != m_card and gain > self.min_gain and (best is None or gain > best[0]):
                        best = (gain, "swap", m_card, s_card)
                if main < MAIN_MAX and sc(s_card) > 3 * self.min_gain and (best is None or sc(s_card) > best[0]):
                    best = (sc(s_card), "add", None, s_card)
            if side < SIDEBOARD_MAX and main > MAIN_MIN:
                for m_card in d.main:
                    if -sc(m_card) > 3 * self.min_gain and (best is None or -sc(m_card) > best[0]):
                        best = (-sc(m_card), "cut", m_card, None)
            if not best:
                break
            _, kind, m_card, s_card = best
            if kind in ("swap", "cut"):
                self._move(d.main, d.sideboard, m_card)
            if kind in ("swap", "add"):
                self._move(d.sideboard, d.main, s_card)
        return d


class FastSideboard:
    """The named *fast* sideboard policy for the optimiser's inner evaluation loop (Step 5, item 7).

    Step 5 separates the policies by role, so each is a distinct, *named* thing:

    - ``NoSideboard``      — the baseline: never swaps.
    - ``TableSideboard``   — the *competitive* policy (phase-6.3 scripts, the paired report,
      the baseline harnesses). Unchanged by Step 5.
    - ``SideboardPlanner`` — the *measured* tournament policy (probe budget, Rule 3.4.4).
    - ``FastSideboard``    — this class: the *fast inner-loop* policy the optimiser uses to
      evaluate decks.

    ``FastSideboard`` is deliberately fast: it plans from the table scores only — no probe
    games, no budget, no measurement — so the optimiser's thousands of inner-loop evaluations
    stay cheap. Its planning behaviour is identical to the competitive ``TableSideboard``
    (delegated to the same score-based algorithm), but it is a separate, named policy that
    *records its identity* (``FastSideboard.identity``), so a run can state exactly which
    policy produced an evaluation and it stays distinguishable from both the competitive
    ``TableSideboard`` and the measured ``SideboardPlanner``.
    """

    def __init__(self, table: MatchupTable, min_gain: float = 0.01, max_moves: int = 7) -> None:
        self.table, self.min_gain, self.max_moves = table, min_gain, max_moves
        self._impl = TableSideboard(table, min_gain=min_gain, max_moves=max_moves)

    @property
    def identity(self) -> dict:
        """A serialisable record of which fast policy this is and how it is configured.

        The "recorded identity" the Step 5 inner loop carries: the policy name, its move
        bounds, and the table prior it scores against — enough for a run record to name the
        exact policy that evaluated a deck, and to tell it apart from the competitive
        ``TableSideboard`` (which carries no such identity) and the measured ``SideboardPlanner``.
        """
        return {
            "policy": type(self).__name__,
            "min_gain": self.min_gain,
            "max_moves": self.max_moves,
            "table_prior": self.table.prior,
            "table_games": self.table.games,
        }

    def plan(self, db: CardDB, deck: Deck, opp_legends: list[str], *, match_state: dict | None = None) -> Deck:
        """Plan from the table scores (fast, no measurement); see ``TableSideboard.plan``."""
        return self._impl.plan(db, deck, opp_legends, match_state=match_state)

    def pick_first(self, game_no: int, my_score: int, opp_score: int) -> int:
        """The loser (self) starts — the same conservative default as ``TableSideboard``."""
        return self._impl.pick_first(game_no, my_score, opp_score)


# =============================================================================
# E7 state-aware sideboard harness (v1)
#
# A *named wrapper* around a base sideboard policy. In v1 the only rule is the
# identity rule ID, under which the wrapper is behaviourally transparent to its
# base (it delegates plan/pick_first unchanged). An optional, caller-owned
# auditor can record a frozen DecisionRecord per audited plan() call so a run
# can say exactly what the state-aware policy saw and decided. This is the
# *harness* for brief §10.3 state-aware BO3 sideboarding; the *non-identity*
# state-aware decision logic is a deferred, T6-blocked increment and is NOT
# implemented here (see results/benchmark_v1/specs/E7.md §0 / §11).
# =============================================================================

ID = "ID"
"""The identity rule: delegate the base policy's decision unchanged.

This is the only rule shipped in E7 v1. A non-identity rule (using match score,
game number, and — once T6 lands — played-card history to choose *which*
sideboard) is deliberately **not** implemented: it is the T6-blocked v2
increment, and shipping it would turn the §6 identity gate (a non-interference
proof) into a competitive claim that v1 does not make.
"""

_REASONS = {
    ID: "identity: delegated to the base policy unchanged (E7 v1 non-interference rule)",
}


def _canonical_deck(deck: Deck) -> dict:
    """A deterministic, order-insensitive representation of a Deck's card loadout.

    Card multisets are sorted ``(name, count)`` tuples (so insertion order never
    matters) and Legends are sorted. This is the single sanctioned deck form the
    :class:`DecisionRecord` comparison uses (see specs/E7.md §0, clarification 2),
    so auditor lifecycle can never introduce a false difference.
    """
    return {
        "main": tuple(sorted((name, int(count)) for name, count in deck.main.items())),
        "sideboard": tuple(sorted((name, int(count)) for name, count in deck.sideboard.items())),
        "legends": tuple(sorted(deck.legends)),
    }


def _accepts_match_state(plan) -> bool:
    """True if ``plan`` accepts a ``match_state`` keyword (state-capable policies do).

    Mirrors ``sim/match.py::_plan_supports_match_state`` so the wrapper only
    forwards ``match_state`` to base policies that understand it (never a
    ``TypeError`` otherwise).
    """
    if plan is None:
        return False
    try:
        return "match_state" in inspect.signature(plan).parameters
    except (TypeError, ValueError):
        return False


class DecisionRecord:
    """A frozen, audited record of one :meth:`StateAwareSideboard.plan` call.

    Captures the four §10.3 inputs (known opponent Legends, match score, game
    number, and — as "relevant matchup information" — the base policy's decision
    and its final deck), plus the rule applied and its reason. It is **frozen**:
    any field reassignment after construction raises ``AttributeError``.

    **Comparison is by canonical serialisation only** (``canonical()`` / ``key()``):
    decks are stored as sorted ``(name, count)`` tuples, ``opp_legends`` as a
    sorted tuple, and ``rule``/``reason`` as strings — a pure function of the
    audited inputs. Two records are equivalent iff their ``canonical()`` forms
    equal, so a **fresh** vs **reused** wrapper instance (same table state, same
    inputs) yields identical serialisations regardless of how many records the
    auditor has accumulated. This is the only sanctioned equality (specs/E7.md
    §4, clarification 2).
    """

    __slots__ = ("game_no", "my_score", "opp_score", "opp_legends",
                 "opp_legends_known", "base_decision", "rule", "reason",
                 "final_deck", "_frozen")

    def __init__(self, *, game_no, my_score, opp_score, opp_legends,
                 opp_legends_known, base_decision, rule, reason, final_deck) -> None:
        self.game_no = game_no
        self.my_score = my_score
        self.opp_score = opp_score
        self.opp_legends = tuple(sorted(opp_legends)) if opp_legends else ()
        self.opp_legends_known = opp_legends_known
        self.base_decision = _canonical_deck(base_decision)
        self.rule = str(rule)
        self.reason = str(reason)
        self.final_deck = _canonical_deck(final_deck)
        object.__setattr__(self, "_frozen", True)

    def __setattr__(self, name: str, value) -> None:
        if getattr(self, "_frozen", False):
            raise AttributeError("DecisionRecord is frozen; cannot set %r" % (name,))
        object.__setattr__(self, name, value)

    def __delattr__(self, name: str) -> None:
        raise AttributeError("DecisionRecord is frozen")

    def canonical(self) -> tuple:
        """The fixed-order, order-insensitive canonical serialisation (see class doc)."""
        return (
            self.game_no,
            self.my_score,
            self.opp_score,
            self.opp_legends,
            self.opp_legends_known,
            self.base_decision,
            self.rule,
            self.reason,
            self.final_deck,
        )

    def key(self) -> tuple:
        """Cheap equality/hashing key — the same tuple as :meth:`canonical`."""
        return self.canonical()

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, DecisionRecord):
            return NotImplemented
        return self.canonical() == other.canonical()

    def __ne__(self, other: object) -> bool:
        result = self.__eq__(other)
        if result is NotImplemented:
            return result
        return not result

    def __hash__(self) -> int:
        # canonical() contains unhashable deck dicts; project to hashable,
        # order-insensitive tuples first (same canonical content, hashable form).
        def _h(v):
            if isinstance(v, dict):
                return tuple(sorted((k, _h(x)) for k, x in v.items()))
            if isinstance(v, (tuple, list)):
                return tuple(_h(x) for x in v)
            return v
        return hash(tuple(_h(x) for x in self.canonical()))

    def __repr__(self) -> str:
        return (f"DecisionRecord(game_no={self.game_no!r}, my_score={self.my_score!r}, "
                f"opp_score={self.opp_score!r}, opp_legends={list(self.opp_legends)}, "
                f"opp_legends_known={self.opp_legends_known!r}, rule={self.rule!r}, "
                f"reason={self.reason!r})")


class StateAwareSideboard:
    """A named *state-aware* sideboard wrapper (E7 harness, v1).

    Wraps a base sideboard policy (e.g. ``TableSideboard(T)``) and, under the
    **identity rule** :data:`ID`, delegates ``plan`` and ``pick_first`` to it
    unchanged — a behaviourally transparent wrapper. This is the *harness* for
    brief §10.3 state-aware BO3 sideboarding: it carries the ``match_state``
    keyword (so ``sim/match.py`` routes it through the state-capable path) and
    can record a frozen :class:`DecisionRecord` for each audited ``plan()`` call.

    **v1 scope (specs/E7.md §0, clarification 1):** the identity rule proves the
    wrapper adds *no* behaviour (a non-interference gate). It does **not** prove
    state-aware decision quality and does **not** complete §10.3; the non-identity
    state-aware logic is the T6-blocked v2 increment (specs/E7.md §11).

    Parameters
    ----------
    base:
        A sideboard policy with ``plan`` and (optionally) ``pick_first``.
    rule:
        The decision rule. v1 ships only :data:`ID` (delegate unchanged).
    auditor:
        Optional, **caller-owned** object with ``record(DecisionRecord)``.
        Default ``None`` → no records are made and no per-call state is allocated
        (zero-overhead path).
    """

    def __init__(self, base, rule: str = ID, auditor=None) -> None:
        self.base = base
        self.rule = rule
        self.auditor = auditor

    def plan(self, db: CardDB, deck: Deck, opp_legends: list[str], *, match_state: dict | None = None) -> Deck:
        """Plan by delegating to the base policy (identity rule) and optionally audit.

        The signature carries the ``match_state`` keyword so the match loop
        treats this as a state-capable policy. Under :data:`ID` the returned deck
        is the base policy's decision **unchanged** — no re-ranking, no extra move.

        **Fail-loud (brief L1072; no silent fallback, L1062):** any exception the
        base policy raises propagates unmodified; the audit step is simply skipped
        on failure (there is no decision to record) and the exception is the
        visible outcome. A misbehaving ``auditor.record`` is **not** swallowed.
        """
        state = match_state or {}
        plan = self.base.plan
        if _accepts_match_state(plan):
            base_decision = plan(db, deck, opp_legends, match_state=match_state)
        else:
            base_decision = plan(db, deck, opp_legends)
        final_deck = base_decision  # identity rule: no re-ranking, no extra move
        if self.auditor is not None:
            self.auditor.record(self._make_record(state, opp_legends, base_decision, final_deck))
        return final_deck

    def _make_record(self, state: dict, opp_legends: list[str], base_decision: Deck, final_deck: Deck) -> DecisionRecord:
        return DecisionRecord(
            game_no=state.get("game_no"),
            my_score=state.get("my_score"),
            opp_score=state.get("opp_score"),
            opp_legends=opp_legends,
            opp_legends_known=state.get("opp_legends_known"),
            base_decision=base_decision,
            rule=self.rule,
            reason=_REASONS.get(self.rule, f"rule={self.rule!r}"),
            final_deck=final_deck,
        )

    def pick_first(self, game_no: int, my_score: int, opp_score: int) -> int:
        """Delegate to the base policy's ``pick_first``; fall back to the loser starting.

        Preserves whatever starter strategy the base carries, unmodified (the
        identity wrapper adds none of its own).
        """
        picker = getattr(self.base, "pick_first", None)
        if picker is not None:
            return picker(game_no, my_score, opp_score)
        return 0  # 0 = "I (the loser) start" (historical default)

    @property
    def identity(self) -> dict:
        """A serialisable record of which state-aware wrapper this is and how it is configured.

        Provenance only — never changes play. Reports the wrapper name, the rule
        applied, whether an auditor is attached, the base policy's class, and the
        base policy's own ``identity`` (delegated, e.g. a ``FastSideboard``-style
        identity) when the base exposes one.
        """
        base_identity = getattr(self.base, "identity", None)
        if callable(base_identity):
            try:
                base_identity = base_identity()
            except TypeError:
                pass  # a property-like identity; leave as-is
        return {
            "policy": type(self).__name__,
            "rule": self.rule,
            "auditor_attached": self.auditor is not None,
            "base_policy": type(self.base).__name__,
            "base_identity": base_identity,
        }
