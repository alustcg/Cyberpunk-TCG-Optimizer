"""What the optimiser has learned about card-vs-Legend matchups, and the sideboard policies built on it."""
from __future__ import annotations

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
    """Never swaps: plays the registered main deck every time."""
    def plan(self, db: CardDB, deck: Deck, opp_legends: list[str]) -> Deck:
        return deck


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

    def plan(self, db: CardDB, deck: Deck, opp_legends: list[str]) -> Deck:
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
