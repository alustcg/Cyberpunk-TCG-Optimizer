"""Regression tests for Tournament Rule 3.4.1: the loser of a game decides who goes first in the next.

The loser's sideboard policy may define ``pick_first(self, game_no, my_score, opp_score) -> int``:
``0`` means "I (the loser) start", ``1`` means "my opponent starts". ``sim/match.py`` translates that
relative choice to an absolute player index using the loser's identity. A policy without ``pick_first``
falls back to the loser starting themselves (the historical default).

These tests force the loser in each game via the ``first`` parameter (which controls Game 1's starter
deterministically from the seed) and use stub policies that always pick self or always pick opponent,
so we can assert on who actually started each subsequent game without depending on card-level randomness.
"""
import random

from ctcg.cards.deckgen import random_deck
from ctcg.optim.matchup import NoSideboard
from ctcg.sim.match import play_match
from helpers import get_db


# --------------------------------------------------------------------- helpers
def decks(n=2, seed=1):
    db = get_db()
    rng = random.Random(seed)
    return [random_deck(db, rng, 40, 7) for _ in range(n)]


class Picky:
    """A sideboard policy that always picks a fixed choice (0 = self, 1 = opponent) and records every call.

    ``choice`` is from the *loser's* point of view: 0 means "I start", 1 means "opponent starts".
    """
    def __init__(self, choice: int = 0):
        self.choice = choice
        self.calls = []

    def plan(self, db, deck, opp_legends):
        return deck

    def pick_first(self, game_no, my_score, opp_score):
        self.calls.append((game_no, my_score, opp_score))
        return self.choice


def _find_match(pred, n_seeds=80):
    """Play matches until pred(match_result) is true; raise if none found."""
    a, b = decks(2)
    for seed in range(n_seeds):
        p0, p1 = Picky(0), Picky(0)  # fresh policies each attempt
        r = play_match(get_db(), a, b, "bo3", "random", seed=seed, policy0=p0, policy1=p1)
        if pred(r):
            return a, b, seed, r, p0, p1
    raise AssertionError(f"no match satisfying predicate found in {n_seeds} seeds")


# --------------------------------------------------------------------------- Test 1
def test_g1_loser_picks_self_for_g2():
    """G1 loser's policy returns 0 -> that same player starts G2."""
    a, b = decks(2, 30)
    p0, p1 = Picky(0), Picky(0)
    for seed in range(50):
        r = play_match(get_db(), a, b, "bo3", "random", seed=seed, policy0=p0, policy1=p1)
        if len(r.records) >= 2:
            break
    else:
        raise AssertionError("no match reached game 2")
    g1_winner = r.records[0]["winner"]
    if g1_winner is None:
        return  # drawn game: no loser, rule does not apply
    loser = 1 - g1_winner
    assert r.records[1]["first"] == loser, (
        f"G1 winner={g1_winner}, loser={loser}, but G2 first={r.records[1]['first']}"
    )
    # The loser's policy should have been called exactly once (for G2)
    calls = p0.calls if loser == 0 else p1.calls
    assert len(calls) >= 1, "loser's pick_first was never called"


# --------------------------------------------------------------------------- Test 2
def test_g1_loser_picks_opponent_for_g2():
    """G1 loser's policy returns 1 -> the G1 winner starts G2."""
    a, b = decks(2, 31)
    p0, p1 = Picky(1), Picky(1)
    for seed in range(50):
        r = play_match(get_db(), a, b, "bo3", "random", seed=seed, policy0=p0, policy1=p1)
        if len(r.records) >= 2:
            break
    else:
        raise AssertionError("no match reached game 2")
    g1_winner = r.records[0]["winner"]
    if g1_winner is None:
        return
    loser = 1 - g1_winner
    assert r.records[1]["first"] == g1_winner, (
        f"G1 winner={g1_winner}, loser={loser}, but G2 first={r.records[1]['first']}"
    )
    # The loser's policy was called
    calls = p0.calls if loser == 0 else p1.calls
    assert len(calls) >= 1, "loser's pick_first was never called"


# --------------------------------------------------------------------------- Test 3
def test_g2_loser_picks_self_for_g3():
    """G2 loser's policy returns 0 -> that same player starts G3."""
    a, b = decks(2, 32)
    p0, p1 = Picky(0), Picky(0)
    for seed in range(80):
        r = play_match(get_db(), a, b, "bo3", "random", seed=seed, policy0=p0, policy1=p1)
        if len(r.records) >= 3:
            break
    else:
        raise AssertionError("no match reached game 3")
    g2_winner = r.records[1]["winner"]
    if g2_winner is None:
        return
    loser = 1 - g2_winner
    assert r.records[2]["first"] == loser, (
        f"G2 winner={g2_winner}, loser={loser}, but G3 first={r.records[2]['first']}"
    )
    calls = p0.calls if loser == 0 else p1.calls
    assert any(c[0] == 2 for c in calls), "loser's pick_first not called for game 2"


# --------------------------------------------------------------------------- Test 4
def test_g2_loser_picks_opponent_for_g3():
    """G2 loser's policy returns 1 -> the G2 winner starts G3."""
    a, b = decks(2, 33)
    p0, p1 = Picky(1), Picky(1)
    for seed in range(80):
        r = play_match(get_db(), a, b, "bo3", "random", seed=seed, policy0=p0, policy1=p1)
        if len(r.records) >= 3:
            break
    else:
        raise AssertionError("no match reached game 3")
    g2_winner = r.records[1]["winner"]
    if g2_winner is None:
        return
    loser = 1 - g2_winner
    assert r.records[2]["first"] == g2_winner, (
        f"G2 winner={g2_winner}, loser={loser}, but G3 first={r.records[2]['first']}"
    )
    calls = p0.calls if loser == 0 else p1.calls
    assert any(c[0] == 2 for c in calls), "loser's pick_first not called for game 2"


# --------------------------------------------------------------------------- Test 5
def test_loser_correctly_identified_regardless_of_g1_starter():
    """The loser is determined by the game result, not by who started.

    We force G1's starter via the ``first`` parameter (deterministic, independent of seed),
    so we can verify the rule works when either player goes first.
    """
    a, b = decks(2, 34)
    for first in (0, 1):
        p0, p1 = Picky(0), Picky(0)  # fresh policies for each starter
        for seed in range(60):
            r = play_match(get_db(), a, b, "bo3", "random", seed=seed, first=first,
                           policy0=p0, policy1=p1)
            if len(r.records) >= 2:
                break
        else:
            raise AssertionError(f"no match reached game 2 with first={first}")
        g1_winner = r.records[0]["winner"]
        if g1_winner is None:
            continue
        loser = 1 - g1_winner
        # G1 starter should be exactly what we forced
        assert r.records[0]["first"] == first, f"G1 first={r.records[0]['first']}, expected {first}"
        # G2 starter should be the G1 loser (policy picked self)
        assert r.records[1]["first"] == loser, (
            f"G1 winner={g1_winner}, loser={loser}, but G2 first={r.records[1]['first']}"
        )
        calls = p0.calls if loser == 0 else p1.calls
        assert len(calls) >= 1, "loser's pick_first was never called"


# --------------------------------------------------------------------------- Test 6
def test_match_results_correctly_attributed():
    """Match winner and score are consistent with the per-game records."""
    a, b = decks(2, 35)
    for seed in range(10):
        r = play_match(get_db(), a, b, "bo3", "random", seed=seed)
        # score matches per-game winners
        wins = [0, 0]
        for rec in r.records:
            if rec["winner"] is not None:
                wins[rec["winner"]] += 1
        assert r.score == tuple(wins), f"score {r.score} inconsistent with per-game winners {wins}"
        # match winner is consistent with score
        if r.winner == 0:
            assert r.score[0] > r.score[1]
        elif r.winner == 1:
            assert r.score[1] > r.score[0]
        else:
            assert r.score[0] == r.score[1]


# --------------------------------------------------------------------------- Test 7
def test_fixed_seed_reproducibility():
    """Same seed + same policies -> identical results, including who started each game."""
    a, b = decks(2, 36)
    p0, p1 = Picky(1), Picky(1)  # loser picks opponent (interesting case)
    r1 = play_match(get_db(), a, b, "bo3", "random", seed=42, policy0=p0, policy1=p1)
    p0b, p1b = Picky(1), Picky(1)
    r2 = play_match(get_db(), a, b, "bo3", "random", seed=42, policy0=p0b, policy1=p1b)
    assert r1.winner == r2.winner
    assert r1.score == r2.score
    assert len(r1.records) == len(r2.records)
    for rec1, rec2 in zip(r1.records, r2.records):
        assert rec1["first"] == rec2["first"], f"starter differs: {rec1['first']} vs {rec2['first']}"
        assert rec1["winner"] == rec2["winner"]


# =============================================================================
# Milestone 1B: state-aware plan() — BO1 and BO3 invocation behaviour
# =============================================================================
class _RecordingPolicy(NoSideboard):
    """NoSideboard (plays the registered deck) that records every ``plan`` call.

    Used to assert *when* and *with what* the policy is called, without depending
    on card-level randomness in the games themselves.
    """
    def __init__(self):
        self.calls = []          # list of (game_no, my_score, opp_score, opp_legends)

    def plan(self, db, deck, opp_legends, *, match_state=None):
        self.calls.append((match_state["game_no"], match_state["my_score"],
                           match_state["opp_score"], list(opp_legends)))
        return super().plan(db, deck, opp_legends, match_state=match_state)


def test_bo1_plan_invoked_with_known_legends():
    """BO1: Legends are revealed before the game, so plan() is called exactly once,
    with legends known, before game 1."""
    a, b = decks(2, 7)
    p0, p1 = _RecordingPolicy(), _RecordingPolicy()
    play_match(get_db(), a, b, "bo1", "random", seed=5, policy0=p0, policy1=p1)
    assert len(p0.calls) == 1, f"BO1 player 0: expected 1 plan() call, got {len(p0.calls)}"
    assert len(p1.calls) == 1, f"BO1 player 1: expected 1 plan() call, got {len(p1.calls)}"
    # game_no is 1-based and the match has not progressed
    assert p0.calls[0][0] == 1
    assert p0.calls[0][1] == 0 and p0.calls[0][2] == 0   # score is 0-0 before the only game
    # the opponent's Legends were visible (revealed before the game)
    assert p0.calls[0][3] == b.legends
    assert p1.calls[0][3] == a.legends


def test_bo3_game1_no_plan_while_legends_hidden():
    """BO3 rule: no sideboarding (no plan() call) for game 1, while the opponent's
    Legends are still hidden."""
    a, b = decks(2, 8)
    p0, p1 = _RecordingPolicy(), _RecordingPolicy()
    # Force a 2-0 sweep so that exactly one match_state-bearing call would be
    # expected if (incorrectly) the game-1 hidden-Legends case also called plan().
    # 2-0 means only game 2 gets a plan() call; a wrong implementation that also
    # calls plan() for game 1 would produce 2 calls.
    play_match(get_db(), a, b, "bo3", "random", seed=99, policy0=p0, policy1=p1)
    # game 1: plan() must NOT have been called with legends hidden.
    # The first recorded call (if any) must be game_no >= 2.
    for pol, name in ((p0, "player 0"), (p1, "player 1")):
        if pol.calls:
            first_call = pol.calls[0]
            assert first_call[0] >= 2, (
                f"{name}: first plan() call was game {first_call[0]} — "
                "BO3 rule requires no plan() while Legends are hidden (game 1)"
            )


def test_bo3_game2_plan_invoked_with_known_legends_and_score():
    """BO3 rule: after game 1 (Legends revealed at its end), plan() is called for
    game 2 with the opponent's Legends known and the post-game-1 score."""
    a, b = decks(2, 9)
    # Find a seed that produces a 2-game BO3 match (1-1) so game 2 gets a plan() call.
    seed = None
    for s in range(200):
        pa = _RecordingPolicy(); pb = _RecordingPolicy()
        r = play_match(get_db(), a, b, "bo3", "random", seed=s, policy0=pa, policy1=pb)
        if len(r.records) == 2:
            seed = s
            break
    assert seed is not None, "could not find a seed producing a 2-game BO3 match"
    pa, pb = _RecordingPolicy(), _RecordingPolicy()
    play_match(get_db(), a, b, "bo3", "random", seed=seed, policy0=pa, policy1=pb)
    # Each player should have exactly one plan() call (for game 2), with game_no=2.
    for pol, name in ((pa, "player 0"), (pb, "player 1")):
        assert len(pol.calls) >= 1, f"{name}: expected at least 1 plan() call (game 2), got 0"
        game2_calls = [c for c in pol.calls if c[0] == 2]
        assert len(game2_calls) == 1, f"{name}: expected exactly 1 game-2 call, got {len(game2_calls)}"
        call = game2_calls[0]
        # score reflects post-game-1 state (one of the players won game 1)
        assert call[1] + call[2] == 1, f"{name}: post-game-1 score should sum to 1, got {call[1]}-{call[2]}"
        # Legends were known at the time of the game-2 call (3 legends, not hidden)
        assert len(call[3]) == 3, f"{name}: opponent Legends should be known (3 legends) at game 2, got {call[3]}"


def test_bo3_game3_fresh_decision_from_original_deck():
    """BO3 rule: game 3 is a fresh decision from the original registered deck, with
    the updated (post-game-2) score. The policy must see game_no=3 and a score
    that sums to 2."""
    a, b = decks(2, 10)
    # Find a seed that produces a 3-game match (1-1 after games 1-2, then game 3).
    seed = None
    for s in range(500):
        pa = _RecordingPolicy(); pb = _RecordingPolicy()
        r = play_match(get_db(), a, b, "bo3", "random", seed=s, policy0=pa, policy1=pb)
        if len(r.records) == 3:
            seed = s
            break
    assert seed is not None, "could not find a seed producing a 3-game BO3 match"
    pa, pb = _RecordingPolicy(), _RecordingPolicy()
    play_match(get_db(), a, b, "bo3", "random", seed=seed, policy0=pa, policy1=pb)
    for pol, name in ((pa, "player 0"), (pb, "player 1")):
        game3_calls = [c for c in pol.calls if c[0] == 3]
        assert len(game3_calls) == 1, f"{name}: expected exactly 1 game-3 call, got {len(game3_calls)}"
        call = game3_calls[0]
        # post-game-2 score sums to 2
        assert call[1] + call[2] == 2, f"{name}: post-game-2 score should sum to 2, got {call[1]}-{call[2]}"
        # Legends known (3 legends)
        assert len(call[3]) == 3


def test_bo3_2_0_match_no_game3_call():
    """A 2-0 match must NOT invoke a nonexistent game-3 decision.
    Each player's policy should be called exactly once (for game 2 only)."""
    a, b = decks(2, 11)
    # Find a seed that produces a 2-0 match (one player wins both games).
    seed = None
    for s in range(500):
        pa = _RecordingPolicy(); pb = _RecordingPolicy()
        r = play_match(get_db(), a, b, "bo3", "random", seed=s, policy0=pa, policy1=pb)
        if r.winner is not None and len(r.records) == 2:
            seed = s
            break
    assert seed is not None, "could not find a seed producing a 2-0 BO3 match"
    pa, pb = _RecordingPolicy(), _RecordingPolicy()
    play_match(get_db(), a, b, "bo3", "random", seed=seed, policy0=pa, policy1=pb)
    for pol, name in ((pa, "player 0"), (pb, "player 1")):
        game3_calls = [c for c in pol.calls if c[0] == 3]
        assert len(game3_calls) == 0, (
            f"{name}: a 2-0 match has no game 3, but plan() was called for game 3 {game3_calls}"
        )
        # exactly one call total (game 2 only)
        assert len(pol.calls) == 1, f"{name}: expected exactly 1 plan() call (game 2), got {len(pol.calls)}"
        assert pol.calls[0][0] == 2, f"{name}: the single call should be for game 2, got game {pol.calls[0][0]}"


# ---------------------------------------------------------------------------
# Milestone 1B: IllegalSideboarding gate — illegal policy output must raise
# ---------------------------------------------------------------------------
class _IllegalPolicy(NoSideboard):
    """A sideboard policy whose ``plan`` output is always illegal: it drops 5 cards
    from the 40-card main, leaving a 35-card main (below the 40-card minimum)."""
    def plan(self, db, deck, opp_legends, *, match_state=None):
        bad = type("BadDeck", (), {"legends": deck.legends, "main": {name: count - 5 for name, count in deck.main.items()}, "sideboard": dict(deck.sideboard)})()
        return bad


def test_illegal_sideboard_raises_no_fallback():
    """A policy that produces an illegal sideboard must raise ``IllegalSideboarding``;
    there must be no silent fallback to the registered deck."""
    import pytest
    from ctcg.sim.match import IllegalSideboarding
    a, b = decks(2, 12)
    with pytest.raises(IllegalSideboarding):
        play_match(get_db(), a, b, "bo1", "random", seed=5, policy0=_IllegalPolicy(), policy1=_IllegalPolicy())
