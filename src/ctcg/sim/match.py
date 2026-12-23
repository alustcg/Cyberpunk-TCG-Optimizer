"""A full tournament match (best-of-1 or best-of-3) with the real information rules.

Best-of-1: both players' Legends are revealed first and each may pre-sideboard (Tournament Rules C.2).
Best-of-3: game 1 is played with the registered decks and the Legends hidden. Sideboarding is only possible
after game 1, and each player reveals all their Legends to their opponent at the end of game 1. The loser of a
game decides who goes first in the next one, and players may re-sideboard from their original decklist
before game 3 (Tournament Rules 3.4.1, 3.4.4, C.1).

The loser's choice of who starts the next game is explicit. A sideboard policy may define
``pick_first(self, game_no: int, my_score: int, opp_score: int) -> int``; the *loser's* policy is called
with their own score in ``my_score`` and the opponent's in ``opp_score``. The return value is interpreted
from the loser's point of view: ``0`` means "I start the next game" and ``1`` means "my opponent starts".
``match.py`` translates that to an absolute player index using the loser's identity. A policy without that
method falls back to the loser starting themselves (the historical behaviour), so every existing policy
keeps working unchanged.
"""
from __future__ import annotations
import inspect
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
    run_identity: object | None = None  # Stage 5 (R28): the resolved RunContext this match was scored under; None for direct plays

    @property
    def points(self) -> float:
        return 0.5 if self.winner is None else float(self.winner == 0)


def _differs(a: Deck, b: Deck) -> bool:
    return a.main != b.main


def _plan_supports_match_state(policy) -> bool:
    """True if the policy's ``plan`` accepts a ``match_state`` keyword (1A-compatible policies do).

    ``inspect``-based, so a policy without the parameter is called the historical three-arg way and
    never sees a TypeError. This is the *only* way ``match.py`` distinguishes state-aware from
    state-unaware policies.
    """
    plan = getattr(policy, "plan", None)
    if plan is None:
        return False
    try:
        return "match_state" in inspect.signature(plan).parameters
    except (TypeError, ValueError):
        return False


def _gate_decks(run_context, db: CardDB, decks: list[Deck]) -> None:
    """Stage 3 (R15/F13): gate both decks through the service's context-aware
    rejection check before the first game.  A rejected deck raises
    ``DeckRejectedError`` (typed, R22d — never a silent repair); a tournament
    context with a missing policy / contradictory rulings propagates
    ``TournamentPolicyMissingError`` / ``PolicyConflictError`` (F13)."""
    from ..legality import DeckRejectedError
    for deck in decks:
        rejection = run_context.classify_rejection(deck, db=db)
        if rejection is not None:
            raise DeckRejectedError(rejection)


def play_match(db: CardDB, deck0: Deck, deck1: Deck, fmt: str = "bo3", agent: str = "greedy",
               seed: int = 0,
               policy0=None, policy1=None, first: int | None = None,
               reveal_legends_after_game1: bool = True, run_context=None,
               coverage_ctx=None, run_identity=None,
               agent1: str | None = None) -> MatchResult:
    """Play one match between two registered decklists. Player 0 is `deck0`.

    ``agent`` is the ``make_agent`` spec for player 0.  ``agent1`` (Milestone 3,
    Package 1) is an *optional* spec for player 1, letting a candidate agent be
    pitted against a fixed reference agent (or a different one) in the same
    match.  With ``agent1=None`` both players use ``agent`` — the historical
    behaviour, unchanged.  It is appended to the signature (keyword form) so
    existing positional callers are unaffected.

    ``run_context`` (Stage 3, R15/F13; plan §3.6 naming — backward-compatible
    optional parameter): an optional ``LegalityService``.  When given, both
    registered decks must pass the service's context-aware legality gate before
    any game is played.  With no gate the historical behaviour is unchanged.

    ``coverage_ctx`` (Stage 4, R24/F14; a **separate** optional parameter, never
    overloaded onto ``run_context``): an optional ``CoverageContext`` execution
    gate.  When given, every game it spawns enforces the fail-loud gate on the
    target cards — a competitive context blocks an unverified target with a typed
    error; a casual context proceeds and discloses.  With no context the
    historical behaviour is unchanged.

    ``run_identity`` (Stage 5, R28): the resolved run identity
    (a :class:`~ctcg.runs.RunContext`) to stamp onto the returned
    :class:`MatchResult`.  It is provenance only — it never changes play;
    with no identity the historical behaviour is unchanged (the result's
    ``run_identity`` stays ``None``).
    """
    if run_context is not None:
        _gate_decks(run_context, db, [deck0, deck1])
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
            state = {"game_no": game_no, "my_score": wins[0], "opp_score": wins[1],
                     "opp_legends_known": legends_known}
            used = []
            for p in (0, 1):
                if _plan_supports_match_state(pol[p]):
                    used.append(pol[p].plan(db, decks[p], decks[1 - p].legends,
                                           match_state={**state, "my_score": wins[p], "opp_score": wins[1 - p]}))
                else:
                    used.append(pol[p].plan(db, decks[p], decks[1 - p].legends))
            for p in (0, 1):                                  # Tournament Rule 3.4.4
                bad = sideboarding_problems(decks[p], used[p])
                if bad:
                    raise IllegalSideboarding(f"player {p}: " + "; ".join(bad))
        else:
            used = [decks[0], decks[1]]
        res.sideboarded.append((_differs(used[0], decks[0]), _differs(used[1], decks[1])))
        res_records_first = first_player                        # record who actually started this game (for tests)
        g = Game.new(db, used[0], used[1], seed=seed * 7 + game_no, first=first_player, reveal_legends=legends_known,
                     coverage_ctx=coverage_ctx)
        spec1 = agent if agent1 is None else agent1
        play_game(g, [make_agent(agent, seed * 31 + game_no), make_agent(spec1, seed * 31 + game_no + 1000)])
        w = g.winner
        if w is not None:
            wins[w] += 1
        res.records.append({"a": tuple(sorted(used[0].main)), "la": tuple(used[0].legends),
                            "b": tuple(sorted(used[1].main)), "lb": tuple(used[1].legends),
                            "winner": w, "first": res_records_first, "turns": g.turn_number,
                            "played_a": tuple(sorted(g.played[0])), "played_b": tuple(sorted(g.played[1]))})
        if wins[0] >= need or wins[1] >= need:
            break
        if fmt == "bo3" and game_no == 1 and reveal_legends_after_game1:
            legends_known = True                              # both players reveal all Legends after game 1
            res.reveals.append("after game 1")
        # Tournament Rule 3.4.1: the loser of the game decides who goes first in the next one.
        # The loser's policy, if it defines pick_first(...), returns 0 for "I start" or 1 for "opponent
        # starts" (relative to the loser). Without that method we fall back to "loser goes first".
        if w is None:                                          # tie: no loser; keep the same player who started
            pass
        else:
            loser = 1 - w
            picker = getattr(pol[loser], "pick_first", None)
            if picker is not None:
                choice = int(picker(game_no, wins[loser], wins[w]))     # 0 = loser starts, 1 = opponent starts
                first_player = loser if choice == 0 else w
            else:
                first_player = loser
    res.score = (wins[0], wins[1])
    res.winner = 0 if wins[0] > wins[1] else 1 if wins[1] > wins[0] else None
    if run_identity is not None:
        res.run_identity = run_identity
    return res
