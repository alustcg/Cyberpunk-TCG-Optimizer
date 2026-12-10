"""A full tournament match (best-of-1 or best-of-3) with the real information rules.

Best-of-1: both players' Legends are revealed first and each may pre-sideboard (Tournament Rules C.2).
Best-of-3: game 1 is played with the registered decks and the Legends hidden. Sideboarding is only possible
after game 1, and each player reveals all their Legends to their opponent at the end of game 1. The loser of a
game decides who goes first in the next one, and players may re-sideboard from their original decklist
before game 3 (Tournament Rules 3.4.1, 3.4.4, C.1).
"""
from __future__ import annotations
from dataclasses import dataclass, field

from ..agents import make_agent
from ..cards import CardDB, Deck, sideboarding_problems
from ..engine import Game
from ..optim.matchup import NoSideboard
from .runner import play_game


class IllegalSideboarding(ValueError):
    """A sideboard policy produced a deck configuration that Tournament Rule 3.4.4 does not allow."""


@dataclass
class MatchResult:
    winner: int | None                 # 0, 1 or None (drawn match)
    score: tuple[int, int]             # games won by player 0 / player 1
    records: list[dict] = field(default_factory=list)      # one per game, for statistics
    sideboarded: list[tuple[bool, bool]] = field(default_factory=list)   # per game: did each side swap cards?
    reveals: list[str] = field(default_factory=list)       # when the Legends became known (for tests/audit)

    @property
    def points(self) -> float:
        return 0.5 if self.winner is None else float(self.winner == 0)


def _differs(a: Deck, b: Deck) -> bool:
    return a.main != b.main


def play_match(db: CardDB, deck0: Deck, deck1: Deck, fmt: str = "bo3", agent: str = "greedy", seed: int = 0,
               policy0=None, policy1=None, first: int | None = None,
               reveal_legends_after_game1: bool = True) -> MatchResult:
    """Play one match between two registered decklists. Player 0 is `deck0`."""
    pol = [policy0 or NoSideboard(), policy1 or NoSideboard()]
    decks = [deck0, deck1]
    res = MatchResult(None, (0, 0))
    wins = [0, 0]
    max_games = 1 if fmt == "bo1" else 3
    need = 1 if fmt == "bo1" else 2
    first_player = (seed % 2) if first is None else first
    legends_known = False

    for game_no in range(1, max_games + 1):
        if fmt == "bo1" and game_no == 1:
            legends_known = True                              # Bo1: Legends are shown before the game
            res.reveals.append("before game 1")
        # Sideboarding: Bo1 before the game; Bo3 only once a game has been played (and from the original lists)
        if legends_known:
            used = [pol[p].plan(db, decks[p], decks[1 - p].legends) for p in (0, 1)]
            for p in (0, 1):                                  # Tournament Rule 3.4.4
                bad = sideboarding_problems(decks[p], used[p])
                if bad:
                    raise IllegalSideboarding(f"player {p}: " + "; ".join(bad))
        else:
            used = [decks[0], decks[1]]
        res.sideboarded.append((_differs(used[0], decks[0]), _differs(used[1], decks[1])))
        g = Game.new(db, used[0], used[1], seed=seed * 7 + game_no, first=first_player, reveal_legends=legends_known)
        play_game(g, [make_agent(agent, seed * 31 + game_no), make_agent(agent, seed * 31 + game_no + 1000)])
        w = g.winner
        if w is not None:
            wins[w] += 1
        res.records.append({"a": tuple(sorted(used[0].main)), "la": tuple(used[0].legends),
                            "b": tuple(sorted(used[1].main)), "lb": tuple(used[1].legends),
                            "winner": w, "turns": g.turn_number,
                            "played_a": tuple(sorted(g.played[0])), "played_b": tuple(sorted(g.played[1]))})
        if wins[0] >= need or wins[1] >= need:
            break
        if fmt == "bo3" and game_no == 1 and reveal_legends_after_game1:
            legends_known = True                              # both players reveal all Legends after game 1
            res.reveals.append("after game 1")
        loser = (1 - w) if w is not None else first_player
        first_player = loser                                   # the loser of the game chooses to go first
    res.score = (wins[0], wins[1])
    res.winner = 0 if wins[0] > wins[1] else 1 if wins[1] > wins[0] else None
    return res
