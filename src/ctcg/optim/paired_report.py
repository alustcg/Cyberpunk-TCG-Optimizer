"""Bounded, paired sideboarding evaluation (Milestone 1B).

This is a *sampled evaluation*, not a population or tournament-wide measurement. It fixes a small,
representative set of deck/opponent pairings and a fixed number of matches per pairing, then plays each
pairing under identical seeds and conditions with two sideboarding policies (``NoSideboard`` vs
``TableSideboard``) and reports the paired lift with a bootstrap 95% CI.

Bounded by design (no full population, no large simulation):
  * a fixed pairing set (small, documented in this module);
  * a fixed number of matches per pairing;
  * identical seeds and conditions for both conditions in each (pairing, round);
  * paired bootstrap CI on the per-round lift, so a pair that wins under one policy
    and loses under the other cancels out exactly.

It is deliberately cheap and deterministic: the same input always yields the same report.
"""
from __future__ import annotations

import random

from ..cards import CardDB
from ..cards.deckgen import random_deck
from .matchup import MatchupTable, NoSideboard, TableSideboard
from ..sim.match import play_match

# ---- Bounded, documented sampling set ------------------------------------------
# BO1 (best-of-1) is used for speed: one game per "match", so each match is a single
# game rather than a BO3. This is sufficient for a sampled evaluation of sideboarding
# policy lift — the comparison is policy-vs-policy at identical seeds, not format depth.
PAIRINGS = 6          # fixed (deck, opponent) pairings
MATCHES_PER_PAIRING = 4   # fixed matches (single games) per pairing
TOTAL_ROUNDS = PAIRINGS * MATCHES_PER_PAIRING
BOOTSTRAP_ITERATIONS = 2000
BASE_SEED = 20261213      # documented base seed for the entire sample
MATCH_FORMAT = "bo1"     # single-game matches for speed (documented choice)

_LABEL = ("SAMPLED EVALUATION -- not a population or tournament-wide estimate. "
          f"Fixed bounded pairing set ({PAIRINGS} pairings x {MATCHES_PER_PAIRING} matches) "
          "with identical seeds and conditions under both policies. See paired_report.py.")


def _deck_pair(db: CardDB, index: int):
    """A fixed (deck, opponent) pairing: a seed-derived mainline deck and a seed-derived opponent."""
    rng = random.Random(BASE_SEED * 100 + index)
    deck = random_deck(db, rng, 40, 7)
    rng2 = random.Random(BASE_SEED * 100 + 500 + index)
    opp = random_deck(db, rng2, 40, 7)
    return deck, opp


def _round_seed(pairing_index: int, round_index: int) -> int:
    """A single deterministic seed shared by BOTH conditions in a (pairing, round) -- the paired condition."""
    return BASE_SEED + 10000 * (pairing_index + 1) + (round_index + 1)


def _one_condition(db: CardDB, policy, deck, opp, seed: int) -> float:
    """Points our policy (player 0) scores against a NoSideboard baseline (player 1) in one match.

    The opponent policy is fixed to ``NoSideboard`` in both conditions, so the *only* thing that
    differs between the NoSideboard and TableSideboard runs is our own sideboarding policy -- the
    paired comparison is therefore exactly that difference, at an identical seed.
    """
    r = play_match(db, deck, opp, MATCH_FORMAT, "greedy", seed=seed, policy0=policy, policy1=NoSideboard())
    return float(r.points)


def _table_policy(db: CardDB, deck, opp, p_index: int = 0) -> TableSideboard:
    """A TableSideboard whose table has learned *this specific pairing's* outcomes.

    The table is populated from a fixed, documented set of seeds that play `deck` against `opp`, so
    ``TableSideboard`` holds a genuine, if sampled, view of this matchup (the same construction
    ``Optimiser._table_policy`` uses, from a populated table).

    Seeds are derived per pairing (``BASE_SEED + 20000 + 100*(p_index+1) + i``) so each pairing learns
    from its own deterministic matches, distinct from the paired-round seeds.
    """
    table = MatchupTable()
    for i in range(3):
        seed = BASE_SEED + 20000 + 100 * (p_index + 1) + i
        r = play_match(db, deck, opp, MATCH_FORMAT, "greedy", seed=seed)
        for rec in r.records:
            table.add_game(rec)
    return TableSideboard(table)


def _lift_ci(lifts: list[float], iters: int = BOOTSTRAP_ITERATIONS, seed: int = BASE_SEED) -> tuple[float, float, float]:
    """Paired bootstrap 95% CI on the mean of the per-round lifts. Returns (mean, lo, hi)."""
    if not lifts:
        return (0.0, 0.0, 0.0)
    rng = random.Random(seed)
    n = len(lifts)
    mean = sum(lifts) / n
    if n == 1:
        return (mean, mean, mean)
    samples = []
    for _ in range(iters):
        idx = [rng.randrange(n) for _ in range(n)]
        samples.append(sum(lifts[i] for i in idx) / n)
    samples.sort()
    lo = samples[int(0.025 * (iters - 1))]
    hi = samples[int(0.975 * (iters - 1))]
    return (mean, lo, hi)


def _sampled_report(db: CardDB) -> dict:
    """Play the fixed bounded pairing set under both policies and compute the paired lift + CI."""
    total_rounds = 0
    lifts = []  # per-(pairing, round) lift = table_points - noside_points (paired)
    per_pairing = []
    for p in range(PAIRINGS):
        deck, opp = _deck_pair(db, p)
        no_side = NoSideboard()
        table_side = _table_policy(db, deck, opp, p_index=p)
        p_lifts = []
        for r in range(MATCHES_PER_PAIRING):
            seed = _round_seed(p, r)
            pts_no = _one_condition(db, no_side, deck, opp, seed)
            pts_tb = _one_condition(db, table_side, deck, opp, seed)
            lift = pts_tb - pts_no
            p_lifts.append(lift)
            lifts.append(lift)
            total_rounds += 1
        p_mean, p_lo, p_hi = _lift_ci(p_lifts)
        per_pairing.append({
            "pairing": p,
            "deck": str(deck.legends),
            "opponent": str(opp.legends),
            "rounds": len(p_lifts),
            "lift_mean": p_mean,
            "ci": [p_lo, p_hi],
        })
    mean, lo, hi = _lift_ci(lifts)
    return {
        "label": _LABEL,
        "method": "paired bootstrap on per-round lift, identical seeds & conditions per (pairing, round)",
        "pairings": PAIRINGS,
        "matches_per_pairing": MATCHES_PER_PAIRING,
        "total_rounds": total_rounds,
        "base_seed": BASE_SEED,
        "bootstrap_iterations": BOOTSTRAP_ITERATIONS,
        "lift_mean": mean,
        "ci95": [lo, hi],
        "per_pairing": per_pairing,
    }


def run_paired_report(db: CardDB) -> dict:
    """Entry point: return the bounded paired sideboarding report dict for the given CardDB."""
    return _sampled_report(db)
