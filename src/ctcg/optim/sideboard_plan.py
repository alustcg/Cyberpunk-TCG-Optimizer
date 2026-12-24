"""Step 5 — measured sideboard planning (Tournament Rule 3.4.4).

A *plan* is one atomic move — a transfer of whole copies of a single card between the
main deck and the sideboard — chosen because it was measured to improve the deck's
expected points against the opponent's Legends (see `plan_reported`).

This module owns the move algebra, the status vocabulary, and the probe budget.
`Move` is the unit of Rule 3.4.4: sideboarding may only move cards between the main
deck and the sideboard — no new cards, no Legend changes, main 40-50, sideboard 0-7.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from ..cards import Deck, sideboarding_problems
from . import SideboardBudgetError
from .genome import copy_deck
from .matchup import MAIN_MAX, SIDEBOARD_MAX, MatchupTable

# Canonical direction labels (kept as plain strings so a move serialises verbatim).
TO_SIDE = "side"    # main deck -> sideboard
TO_MAIN = "main"    # sideboard -> main deck


@dataclass(frozen=True, order=True)
class Move:
    """One atomic Rule 3.4.4 transfer: move `copies` of `card` between zones.

    `to == TO_SIDE` means main -> sideboard; `to == TO_MAIN` means sideboard -> main.
    Orderable (card, to, copies) so candidate lists have a deterministic canonical order."""
    card: str
    to: str
    copies: int = 1

    def __str__(self) -> str:
        verb = "to sideboard" if self.to == TO_SIDE else "to main"
        return f"{self.copies}x {self.card} {verb}"


def _enumerate_moves(original: Deck) -> list[Move]:
    """Every single-card transfer that keeps both zones legal (main 40-50, sideboard 0-7).

    Exhaustive and deterministic: returned in canonical (card, to, copies) order, which is
    also the tie-break order used by later selection stages. A transfer conserves card
    totals, so the only Rule 3.4.4 constraints that can bind are the zone sizes; each
    candidate is bounded by the free space in its target zone."""
    main_n, side_n = sum(original.main.values()), sum(original.sideboard.values())
    moves: list[Move] = []
    for card in sorted(original.main):
        room = SIDEBOARD_MAX - side_n
        for n in range(1, min(original.main[card], room) + 1):
            moves.append(Move(card, TO_SIDE, n))
    for card in sorted(original.sideboard):
        room = MAIN_MAX - main_n
        for n in range(1, min(original.sideboard[card], room) + 1):
            moves.append(Move(card, TO_MAIN, n))
    return sorted(moves)


def apply_move(original: Deck, move: Move) -> Deck:
    """Return a new Deck with `move` applied (the input is not mutated).

    Raises `AssertionError` if the result violates Rule 3.4.4 — this should be unreachable
    for moves produced by `_enumerate_moves` (which is its exhaustiveness guarantee)."""
    d = copy_deck(original)
    if move.to == TO_SIDE:
        d.main[move.card] = d.main.get(move.card, 0) - move.copies
        d.sideboard[move.card] = d.sideboard.get(move.card, 0) + move.copies
    else:
        d.sideboard[move.card] = d.sideboard.get(move.card, 0) - move.copies
        d.main[move.card] = d.main.get(move.card, 0) + move.copies
    for zone in (d.main, d.sideboard):
        if zone.get(move.card, 0) <= 0:
            del zone[move.card]
    problems = sideboarding_problems(original, d)
    assert not problems, f"move {move!s} violates Rule 3.4.4: {problems}"
    return d


def _rank(moves: list[Move], table: MatchupTable, opp_legends: list[str]) -> list[Move]:
    """Stage-2 ranking: the table's opinion on the moved card vs the opponent's Legends,
    strongest first (`delta` desc via `table.score`), ties broken by canonical move order
    (card, to, copies).

    Zero-prior hook: a table with no data has no opinion — every score is 0.0, so the
    ranking degrades to the stable canonical order rather than an arbitrary one."""
    return sorted(moves, key=lambda m: (-table.score(m.card, opp_legends), m))


class SideboardStatus(Enum):
    """Outcome of a planning round (see `SideboardPlanner.plan_reported`).

    Exactly three values (pinned by test_sideboard_status_vocabulary): a round either
    applied a measured move (PLANNED), had no legal move at all (NO_LEGAL_SWAPS, 0 games),
    or probed candidates but none cleared the gain gate (NO_IMPROVEMENT). Round 2 does not
    introduce a new status — when it is enabled it simply runs another round that resolves
    to one of these three."""

    PLANNED = "planned"                    # a move was measured, gated, applied
    NO_LEGAL_SWAPS = "no_legal_swaps"      # zero candidate moves (0 games consumed)
    NO_IMPROVEMENT = "no_improvement"      # candidates existed but none cleared the gain gate


# -- probe seeding (D4) ----------------------------------------------------------
PROBE_BASE = 9_000_000
KEY_INDEX_SPACING = 100_000


def SEED(key_index: int, seat: int) -> int:
    """Deterministic probe seed: 9_000_000 + key_index * 100_000 + seat.

    `seat` is who plays first (`play_match` uses `seed % 2` when `first` is None), and the
    100_000 spacing keeps the 18 keys of the reference suite in disjoint seed bands."""
    if not (0 <= key_index <= 17):
        raise ValueError(f"key_index must be 0..17 (reference suite has 18 keys), got {key_index}")
    if seat not in (0, 1):
        raise ValueError(f"seat must be 0 or 1, got {seat}")
    return PROBE_BASE + key_index * KEY_INDEX_SPACING + seat


@dataclass(frozen=True)
class CandidateResult:
    """One measured candidate: its per-seat points, per-seat delta vs the shared baseline,
    and the paired gain (mean of the two per-seat deltas — expected points vs the key)."""

    move: Move
    gain: float
    seat_gain: tuple[float, float]         # (seat 0 Δ, seat 1 Δ)
    candidate_pts: tuple[float, float]     # (seat 0 pts, seat 1 pts)


@dataclass(frozen=True)
class ProbeResult:
    """The full measured probe for one key: shared baseline, candidates (rank order kept),
    exact game accounting and the D9 identity under which every game was played."""

    key_index: int
    baseline: tuple[float, float]          # baseline points, (seat 0, seat 1)
    candidates: tuple[CandidateResult, ...]
    games_played: int
    identity: dict                         # D9: agents, eval, model, opponent policy, seeds


def _probe_pts(db, key_index: int, deck: Deck, opp_deck: Deck, moves: list[Move]) -> ProbeResult:
    """Play the shared-baseline probe (D8) and measure every candidate against it.

    One baseline game per seat (the deck as-is vs the opponent's canonical deck), then one
    game per seat per candidate move (top `moves` in rank order). Same seed for baseline and
    candidate at each seat, so the per-seat delta is a paired comparison — not two unrelated
    samples. Identity (D9): greedy vs greedy (HAND_EVAL evaluation), no model, BO1, the
    opponent runs `NoSideboard`.

    Game count: exactly 2 + 2 * len(moves) (≤ 18 for the planner's ≤ 8 candidates).
    """
    from ..sim.match import play_match      # D12: deferred — importing match.py first would
    from .matchup import NoSideboard        # enter a partially initialised ctcg.optim

    def points_at_seat(d: Deck, seat: int) -> float:
        seed = SEED(key_index, seat)
        r = play_match(db, d, opp_deck, "bo1", "greedy", seed=seed, agent1="greedy",
                       policy0=NoSideboard(), policy1=NoSideboard())
        return r.points                      # player 0's points (0.0 / 0.5 / 1.0)

    baseline = (points_at_seat(deck, 0), points_at_seat(deck, 1))
    candidates = []
    for m in moves:
        pts = (points_at_seat(apply_move(deck, m), 0), points_at_seat(apply_move(deck, m), 1))
        seat_gain = (pts[0] - baseline[0], pts[1] - baseline[1])
        gain = (seat_gain[0] + seat_gain[1]) / 2.0
        candidates.append(CandidateResult(move=m, gain=gain, seat_gain=seat_gain, candidate_pts=pts))
    identity = {
        "policy": "SideboardPlanner",
        "fmt": "bo1",
        "agents": {"0": "greedy", "1": "greedy"},
        "eval": "HAND_EVAL",
        "model": None,
        "opponent_policy": "NoSideboard",
        "seats": {str(s): SEED(key_index, s) for s in (0, 1)},
    }
    return ProbeResult(key_index, baseline, tuple(candidates), 2 + 2 * len(candidates), identity)


def _select(candidates: tuple[CandidateResult, ...], gate: float = 0.5) -> CandidateResult | None:
    """Stage-3 selection: partial-exclusion (drop every candidate under the gain gate),
    then best measured gain desc, canonical move order asc. Returns None when nothing
    survives the gate — the caller reports NO_IMPROVEMENT rather than forcing a move."""
    eligible = [c for c in candidates if c.gain >= gate]
    if not eligible:
        return None
    return min(eligible, key=lambda c: (-c.gain, c.move))


class SideboardPlanner:
    """Measured sideboard planning (Step 5): probe candidates with real matches, keep the
    one that was measured best against the opponent's reference key, apply at most one
    move per round.

    The planner is scoped to one registered deck against one reference-suite Legend key:
    `key_index` selects the deterministic seed band (D4) and `opponent_key` selects the
    canonical opponent deck (resolved fail-closed by `ReferenceSuite.selected`). Every game
    is played under the pinned D9 identity (greedy/greedy, HAND_EVAL, no model, BO1,
    `NoSideboard` opponent) inside the shared-baseline probe (D8).

    Budget: `2 + 2 * min(8, legal_candidate_count)` games per probe, at most 18. The probe
    is refused — `SideboardBudgetError` from `plan` / `plan_reported` — when the full
    candidate set does not fit the budget: no silent fallback, no partial selection.

    Round 2 (opt-in, `round2=True`, default off): when enabled, a second planning round
    runs on the deck after round 1's move (the re-sideboard before game 3 in a Bo3 flow).
    It has its own per-probe budget and resolves to one of the three `SideboardStatus`
    values — it introduces no new status.

    `max_moves` is accepted for source compatibility with the historical
    `TableSideboard(..., max_moves=...)` call shape only (D6): it is stored for
    introspection but has no effect — this planner applies at most one move per round
    regardless (item 5, "apply ≤ 1 move").
    """

    CANDIDATE_CAP = 8            # budget: 2 + 2 * min(8, legal candidates) ≤ 18 games per probe
    DEFAULT_BUDGET = 18
    DEFAULT_GATE = 0.5           # D10: the gain gate is independent of any min_gain

    def __init__(self, db, reference_suite, key_index: int, opponent_key: str,
                 round2: bool = False, max_moves: int | None = None,
                 gate: float = DEFAULT_GATE, budget: int = DEFAULT_BUDGET) -> None:
        self.db = db
        self.reference_suite = reference_suite
        self.key_index = key_index
        self.opponent_key = opponent_key
        self.round2 = round2                          # opt-in second round (D6)
        self.max_moves = max_moves                    # source compatibility only (D6): no effect
        self.gate = gate
        self.budget = budget

    # -- public API ------------------------------------------------------------
    def plan(self, deck: Deck) -> Deck:
        """The deck to play for the next game: `deck` with at most one measured, gated
        move applied per round. Raises `SideboardBudgetError` on budget exhaustion."""
        return self.plan_reported(deck)["deck"]

    def plan_reported(self, deck: Deck) -> dict:
        """Plan and report. The report carries the final status (one of the three
        `SideboardStatus` values, from the last round run), the final deck, the move
        and gain last applied, exact game accounting, the per-round probe detail
        (baseline, candidates, D9 identity) and the suite provenance."""
        self.reference_suite.verify_identity()        # fail-closed (D11): never plan on a stale suite
        opp_deck = self.reference_suite.selected(self.opponent_key)
        opp_legends = list(opp_deck.legends)

        current = deck
        rounds = []
        for round_no in ((1, 2) if self.round2 else (1,)):
            r = self._plan_round(current, round_no, opp_deck, opp_legends)
            rounds.append(r)
            current = r["deck"]

        last = rounds[-1]
        canonical = self.reference_suite.data["keys"][self.opponent_key]["canonical"]
        return {
            "status": last["status"],
            "deck": current,
            "move": last["move"],
            "gain": last["gain"],
            "rounds": rounds,
            "games_played": sum(r["games_played"] for r in rounds),
            "budget": self.budget,
            "key_index": self.key_index,
            "opponent_key": self.opponent_key,
            "provenance": {
                "reference_suite": str(self.reference_suite.suite_path),
                "opponent_key": self.opponent_key,
                "opponent_deck": dict(canonical),          # {filename, sha256}
                "identity_verified": True,                  # verify_identity() passed above
            },
        }

    # -- internals ---------------------------------------------------------------
    def _plan_round(self, deck: Deck, round_no: int, opp_deck: Deck,
                    opp_legends: list[str]) -> dict:
        legal = _enumerate_moves(deck)
        if not legal:
            return {"round": round_no, "status": SideboardStatus.NO_LEGAL_SWAPS.value,
                    "deck": deck, "move": None, "gain": None, "games_played": 0,
                    "baseline": None, "candidates": (), "identity": None}

        n_probe = min(self.CANDIDATE_CAP, len(legal))
        needed = 2 + 2 * n_probe
        if needed > self.budget:
            # Refusing to probe a partial candidate set (item 5: no partial selection).
            raise SideboardBudgetError(
                f"sideboard probe (round {round_no}, key index {self.key_index}) needs "
                f"{needed} games ({n_probe} candidates + shared baseline) but the budget "
                f"is only {self.budget}; refusing to probe a partial candidate set",
                games_played=0, budget=self.budget, key=self.opponent_key,
                candidates=n_probe)

        # Stage 2: the planner has no learned table, so the ranking runs on a zero-prior
        # table (D2) and degrades to the stable canonical order — the first `n_probe`
        # legal moves are the ones measured.
        ranked = _rank(legal, MatchupTable.from_dict(None), opp_legends)
        probe = _probe_pts(self.db, self.key_index, deck, opp_deck, ranked[:n_probe])

        best = _select(probe.candidates, gate=self.gate)
        if best is None:
            status, new_deck, move, gain = (SideboardStatus.NO_IMPROVEMENT.value,
                                            deck, None, None)
        else:
            status, new_deck = SideboardStatus.PLANNED.value, apply_move(deck, best.move)
            move, gain = best.move, best.gain
        return {"round": round_no, "status": status, "deck": new_deck, "move": move,
                "gain": gain, "games_played": probe.games_played,
                "baseline": probe.baseline, "candidates": probe.candidates,
                "identity": probe.identity}
