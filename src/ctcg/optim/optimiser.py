"""Evolutionary deck optimiser.

    python -m ctcg.optim.optimiser --fmt bo3 --agent greedy --generations 20 --population 12 --workers 8

Each generation: breed children from the best decks (mutation and crossover, always legal), play every deck
against the same gauntlet of opponents (a mix of past champions and fresh random decks, so the search cannot
overfit to one opponent) using full Bo1/Bo3 matches with sideboarding, keep the strongest, and periodically
test the champion against a held-out set of decks that never influenced selection.
"""
from __future__ import annotations
import argparse
import csv
import json
import os
import random
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

from ..cards import Card, CardType, CardDB, Deck, load_cards, validate_deck
from ..cards.deck import LEGEND_COUNT, MAIN_MAX, MAX_COPIES
from ..cards.deckgen import legal_pool, random_deck
from ..cards.deckio import deck_from_dict, deck_to_dict, load_decks
from ..engine.errors import AbilityNotImplementedError, AllUnevaluableError, CoverageFailureError
from ..runs import build_run_record, resolve_run_context, validate_run_record
from ..sim.match import play_match
from ..sim.tournament import wilson
from . import InfeasibleDeckError, CheckpointIdentityError
from .genome import _add, _random_card, copy_deck, crossover, diff, key, mutate, repair
from .matchup import FastSideboard, MatchupTable, TableSideboard

_DB_CACHE: dict[str, CardDB] = {}


def _db(data_dir: str) -> CardDB:
    if data_dir not in _DB_CACHE:
        _DB_CACHE[data_dir] = load_cards(data_dir)
    return _DB_CACHE[data_dir]


def _gate_deck(run_context, db: CardDB, deck: Deck) -> None:
    """Stage 3 (R15/F13): gate one deck through the service's context-aware
    rejection check.  Rejected ⇒ ``DeckRejectedError`` (typed, never a silent
    repair); tournament context with a missing policy propagates
    ``TournamentPolicyMissingError`` (F13)."""
    from ..legality import DeckRejectedError
    rejection = run_context.classify_rejection(deck, db=db)
    if rejection is not None:
        raise DeckRejectedError(rejection)


def evaluate_task(task: tuple) -> dict:
    """Candidate vs one opponent over `matches` matches. Runs in a worker.

    Game 1 starter is decided by ``seed + m`` inside ``play_match`` (deterministic per match).
    Games 2–3 follow Tournament Rule 3.4.1: the loser of the previous game picks who starts
    (via the ``FastSideboard``/``NoSideboard`` policy's ``pick_first`` method). No alternating
    ``first=m % 2`` heuristic is used here.

    The task tuple is the historical 10 elements; Stage 3 (R15/F13) optionally appends
    an 11th — a ``LegalityService`` run-context that gates both decks before any
    match is scored (rejected ⇒ ``DeckRejectedError``; a tournament context with a
    missing policy propagates ``TournamentPolicyMissingError``); Stage 4 (R24/F14)
    optionally appends a 12th — a ``CoverageContext`` execution gate (a **separate**
    symbol, never overloaded onto ``run_context``) forwarded to every
    :func:`play_match`, so competitive evaluation blocks unverified target cards with
    a typed error while casual evaluation proceeds and discloses; Stage 5 (R28/D2)
    optionally appends a 13th — the resolved run identity (a
    :class:`~ctcg.runs.RunContext`) forwarded to every :func:`play_match` and
    stamped onto each :class:`~ctcg.sim.match.MatchResult`.  10-, 11- and
    12-element tasks keep the historical behaviour exactly (the identity is
    never invented or back-filled for them).
    """
    if len(task) == 13:
        (data_dir, ci, oi, cand, opp, matches, seed, fmt, agent, table_dict,
         run_context, coverage_ctx, run_identity) = task
    elif len(task) == 12:
        (data_dir, ci, oi, cand, opp, matches, seed, fmt, agent, table_dict,
         run_context, coverage_ctx) = task
        run_identity = None
    elif len(task) == 11:
        data_dir, ci, oi, cand, opp, matches, seed, fmt, agent, table_dict, run_context = task
        coverage_ctx = None
        run_identity = None
    else:
        data_dir, ci, oi, cand, opp, matches, seed, fmt, agent, table_dict = task
        run_context = None
        coverage_ctx = None
        run_identity = None
    db = _db(data_dir)
    if run_context is not None:
        _gate_deck(run_context, db, cand)
        _gate_deck(run_context, db, opp)
    pol = FastSideboard(MatchupTable.from_dict(table_dict))
    points, records = 0.0, []
    n_before = len(coverage_ctx.disclosures) if coverage_ctx is not None else 0
    for m in range(matches):
        if run_identity is not None:
            # Stage 5 (R28): identity threaded to the match and stamped onto the
            # result.  The historical call shape (no ``run_identity`` argument)
            # is preserved for 10-/11-/12-element tasks.
            r = play_match(db, cand, opp, fmt, agent, seed + m, pol, pol,
                           coverage_ctx=coverage_ctx, run_identity=run_identity)
        else:
            r = play_match(db, cand, opp, fmt, agent, seed + m, pol, pol,
                           coverage_ctx=coverage_ctx)
        points += r.points
        records += r.records
    result = {"ci": ci, "oi": oi, "points": points, "matches": matches, "records": records}
    if coverage_ctx is not None:
        # Stage 5 (R28): the F14 disclosures this task produced (casual mode)
        # ride back to the parent, where the run record lists them.  The key
        # exists ONLY when a coverage gate is in play — a gate-less task
        # returns exactly the historical five keys (test_ability_coverage.py).
        # Step 2 (COVERAGE_FAILURE): per-task attribution — only the
        # (card, state, player) triples appended while THIS task's matches
        # ran, not the shared context's cumulative backlog (which spans every
        # task in the process).  A candidate is un-evaluable only on the
        # strength of its OWN disclosures (player 0); opponent (player 1)
        # disclosures are retained in the context for reporting but never
        # invalidate the candidate.
        result["disclosures"] = [d for d in coverage_ctx.disclosures[n_before:] if d[2] == 0]
    return result


def mutate_constrained(deck: Deck, db: CardDB, rng: random.Random,
                       mandatory: list[str]) -> Deck:
    """Constrained mutation: 1-2 operations via rng.randint(1, 2).

    Operations:
      - "body": swap one main card, swap one sideboard card, or move a card between main and
        sideboard (size-preserving; the same op types as mutate(), restricted to legal cards).
      - "free_legend": replace one FREE Legend with another legal Legend (deduplicated by Card.name,
        distinct Card.name against the other two Legends, not a mandatory Card.name).

    Mandatory Legends are never touched. repair() is called with explicit targets (main_target,
    side_target) to preserve the deck's current zone sizes.
    """
    d = copy_deck(deck)
    mand_names = {db.get(m).name for m in mandatory}
    mand_fullnames = set(mandatory)
    body_ops = ["swap_main", "swap_side", "main_side"]

    k = rng.randint(1, 2)          # 1 or 2 operations (v37: randint, not random()<0.25)
    for _ in range(k):
        # Recompute free_indices each iteration: a prior free_legend op may have changed
        # which indices are free (v37: indices depend on current d.legends, not the original).
        free_indices = [i for i, l in enumerate(d.legends) if l not in mand_fullnames]
        can_body = (d.main or d.sideboard)
        can_free = bool(free_indices)
        if can_body and can_free:
            op = rng.choice(["body", "free_legend"])
        elif can_body:
            op = "body"
        elif can_free:
            op = "free_legend"
        else:
            break                   # no legal operation available (should not happen for a valid deck)

        if op == "body":
            sub_ops = [o for o in body_ops
                       if (o != "main_side" or (d.main and d.sideboard))]
            sub = rng.choice(sorted(sub_ops))     # sorted for determinism (v37 §12)
            if sub == "swap_main" and d.main:
                out = rng.choice(sorted(d.main))   # sorted for determinism
                new = _random_card(d, legal_pool(db, d.legends), rng, exclude=out)
                if new:
                    _add(d.main, out, -1); _add(d.main, new)
            elif sub == "swap_side" and d.sideboard:
                out = rng.choice(sorted(d.sideboard))
                new = _random_card(d, legal_pool(db, d.legends), rng, exclude=out)
                if new:
                    _add(d.sideboard, out, -1); _add(d.sideboard, new)
            elif sub == "main_side" and d.main and d.sideboard:
                m, s = rng.choice(sorted(d.main)), rng.choice(sorted(d.sideboard))
                if m != s:
                    _add(d.main, m, -1); _add(d.sideboard, m)
                    _add(d.sideboard, s, -1); _add(d.main, s)
        else:  # free_legend
            i = rng.choice(free_indices)
            names = {db.get(l).name for j, l in enumerate(d.legends) if j != i}
            # Deduplicate by Card.name before selection (v37 §1): the db.legends pool contains
            # collision groups (Goro Takemura, Jackie Welles, V) — keep the first occurrence
            # of each Card.name in db.legends order (deterministic).
            options: list[str] = []
            seen_opt_names: set[str] = set()
            for lg in db.legends:
                if lg.name in names or lg.full_name in mand_fullnames:
                    continue
                if lg.name in seen_opt_names:
                    continue        # duplicate Card.name: dedup
                seen_opt_names.add(lg.name)
                options.append(lg.full_name)
            if options:
                d.legends[i] = rng.choice(options)

    # v46 (F1): pre-`repair()` capacity check — computed on the POST-removal deck state.
    # repair() removes BEFORE it refills (genome.py:41–56): (a) out-of-pool cards are deleted
    # from both zones (L41–44), (b) over-3 copies are trimmed, main zone first (L45–49), and
    # (c) main is trimmed to MAIN_MAX then both zones to their targets (L52–56). Only then does
    # it refill (L57–62), adding a card only while _total(d, c) < 3 (L61), guarded at 5000.
    # So the refill demand is `target − (zone size after removals)` — NOT `target − pre-removal
    # size` (the v42-F5/v45 defect), and addable copies must be counted on the post-removal state.
    # v45's over-MAX_COPIES raise is removed: repair() trims over-3 deterministically (L45–49),
    # so an over-3 child is repairable, not infeasible.
    main_target = sum(deck.main.values())          # parent's zone sizes (v37 §4.3)
    side_target = sum(deck.sideboard.values())

    if len(d.legends) != LEGEND_COUNT:             # repair() never touches d.legends
        raise InfeasibleDeckError(
            f"mutation produced {len(d.legends)} legends (expected {LEGEND_COUNT})",
            reason="pool_insufficient",
        )

    pool = legal_pool(db, d.legends)
    allowed = {c.full_name for c in pool}

    # v49 (F1): model repair()'s removals in their EXACT order (genome.py:41–56):
    #   (a) out-of-pool deletion from both zones                    (L41–44)
    #   (b) over-3 trim, main zone first, then sideboard            (L45–49)
    #   (c) main trimmed to MAIN_MAX, then to main_target;
    #       sideboard trimmed to side_target                        (L52–56)
    # (a)–(b) are deterministic. Step (c) removes copies one at a time via rng.choice
    # (L53, L55), so WHICH cards it removes is random — but after (b) every card's total
    # is <= MAX_COPIES and the refill gate is _total < 3 (L61), so EACH copy removed by
    # (c) releases exactly one addable copy (headroom 3 -> 2 -> 1 -> 0), independent of
    # which card. The deterministic pre-check therefore needs only the COUNT of copies (c)
    # removes, not their identities. v47 folded (c) into the `required` bound via
    # min(S0, MAIN_MAX, target) WITHOUT adding back the copies (c) frees, so a zone ABOVE
    # its target while the other is BELOW it (reachable in crossover, §4.2) was rejected
    # although repair() would have refilled it.
    def _post_removal(main: dict[str, int], side: dict[str, int]):
        m = {n: c for n, c in main.items() if n in allowed}          # (a) genome.py:41–44
        s = {n: c for n, c in side.items() if n in allowed}          # (a) genome.py:41–44
        for name in list(m):                        # (b) main zone trimmed first (L45–49)
            over = m[name] + s.get(name, 0) - MAX_COPIES
            if over > 0:
                m[name] -= min(over, m[name])
                if m[name] <= 0:
                    del m[name]
        for name in list(s):                        # (b) sideboard zone second
            over = m.get(name, 0) + s[name] - MAX_COPIES
            if over > 0:
                s[name] -= min(over, s[name])
                if s[name] <= 0:
                    del s[name]
        return m, s

    main_after, side_after = _post_removal(d.main, d.sideboard)
    s0_main = sum(main_after.values())
    s0_side = sum(side_after.values())

    # (c) final zone sizes after the MAIN_MAX/target trims (genome.py:52–56, in order:
    # main to MAIN_MAX, then main to main_target, then sideboard to side_target —
    # the composition of successive "trim to X" steps is min(S0, ...) regardless of order).
    s_main_final = min(s0_main, MAIN_MAX, main_target)
    s_side_final = min(s0_side, side_target)
    required_main = max(0, main_target - s_main_final)
    required_side = max(0, side_target - s_side_final)
    required = required_main + required_side
    freed_by_trim = (s0_main - s_main_final) + (s0_side - s_side_final)   # copies (c) removes

    # addable copies under the shared 3-copy limit: pool cards with post-(a)+(b) total < 3
    # contribute (3 - total) each (the exact refill gate, genome.py:61), PLUS one addable
    # copy released per copy removed by the (c) trims (freed_by_trim above).
    addable = 0
    for c in pool:
        t = main_after.get(c.full_name, 0) + side_after.get(c.full_name, 0)
        if t < MAX_COPIES:
            addable += MAX_COPIES - t

    # v51 (M1C Defect A): repair() trims AND refills the MAIN zone before it ever
    # touches the sideboard (genome.py:54–62, zone-loop order), so the copies (c)
    # releases from the sideboard are NOT yet available to the main refill. Exact
    # sequential feasibility: the main refill sees `addable + (s0_main - s_main_final)`
    # copies, and only afterwards does the sideboard refill see the remaining
    # headroom — i.e. both inequalities must hold. The old single sum
    # (`addable + freed_by_trim < required`) let sideboard-freed copies count toward
    # the main refill, a state repair() completes by landing short in main
    # (genome.py:63 assert).
    if (addable + (s0_main - s_main_final) < required_main) or (addable + freed_by_trim < required):
        raise InfeasibleDeckError(
            f"post-removal main/side sizes {s0_main}/{s0_side} (final {s_main_final}/"
            f"{s_side_final}) cannot be refilled to targets {main_target}/{side_target}: "
            f"need {required} copies, pool ({len(pool)} cards) offers {addable} addable "
            f"plus {freed_by_trim} freed by the MAIN_MAX/target trims (main-first refill: "
            f"main needs {required_main} but sees only {addable + (s0_main - s_main_final)})",
            reason="pool_insufficient",
            required_copies=required,
            addable_copies=addable,
            pool_size=len(pool),
            main_after=s0_main,
            side_after=s0_side,
            main_target=main_target,
            side_target=side_target,
            freed_by_trim=freed_by_trim,
        )

    # repair with explicit targets to preserve zone sizes (v37 §4.3).
    return repair(d, db, rng, main_target=main_target, side_target=side_target)


def crossover_constrained(a: Deck, b: Deck, db: CardDB, rng: random.Random,
                          mandatory: list[str]) -> Deck:
    """Constrained crossover: body cards from union of both parents (sorted), free Legends from a
    deduplicated-by-Card.name union pool, mandatory Legends inherited from parent a (deterministic).

    repair() is called with main_target=sum(a.main.values()) and side_target=sum(a.sideboard.values())
    (v37 §4.3).
    """
    mand_fullnames = set(mandatory)
    mand_names = {db.get(m).name for m in mandatory}

    # --- Legends: mandatory from parent a (deterministic), free from a deduplicated union pool.
    #     v37: free-Legend pool is deduplicated by Card.name before sampling (v37 §1).
    free_pool: list[Card] = []
    seen_names: set[str] = set()
    for lg in (list(a.legends) + list(b.legends)):
        card = db.get(lg)
        if card is None or card.card_type != CardType.LEGEND:
            continue
        if card.full_name in mand_fullnames:
            continue                     # mandatory: already fixed
        if card.name in mand_names:
            continue                     # mandatory's Card.name: exclude
        if card.name in seen_names:
            continue                     # duplicate Card.name: dedup (v37 §1)
        seen_names.add(card.name)
        free_pool.append(card)

    k = 3 - len(mandatory)
    if k == 0:
        legends = list(mandatory)
    else:
        if len(free_pool) < k:
            raise ValueError(
                f"crossover: only {len(free_pool)} distinct-name free Legends available, "
                f"need {k}")
        # Sort pool by full_name before sampling (v37 §12 determinism audit).
        pool_sorted = sorted(free_pool, key=lambda c: c.full_name)
        if len(free_pool) == k:
            chosen = pool_sorted          # no stochasticity needed (only one way to choose)
        else:
            chosen = rng.sample(pool_sorted, k)   # deterministic for fixed seed
        legends = list(mandatory) + [c.full_name for c in chosen]

    d = Deck(legends=legends, main={}, sideboard={})

    # --- Body cards: union of both parents, sorted for determinism (v37 §12).
    for zone_name in ("main", "sideboard"):
        pa, pb = getattr(a, zone_name), getattr(b, zone_name)
        out = getattr(d, zone_name)
        for name in sorted(set(pa) | set(pb)):     # v37: sorted (was set(...) in v36)
            n = pa.get(name, 0) if rng.random() < 0.5 else pb.get(name, 0)
            if n:
                out[name] = n

    # v46 (F1): pre-`repair()` capacity check — computed on the POST-removal deck state.
    # repair() removes BEFORE it refills (genome.py:41–56): (a) out-of-pool cards are deleted
    # from both zones (L41–44), (b) over-3 copies are trimmed, main zone first (L45–49), and
    # (c) main is trimmed to MAIN_MAX then both zones to their targets (L52–56). Only then does
    # it refill (L57–62), adding a card only while _total(d, c) < 3 (L61), guarded at 5000.
    # So the refill demand is `target − (zone size after removals)` — NOT `target − pre-removal
    # size` (the v42-F5/v45 defect), and addable copies must be counted on the post-removal state.
    # v45's over-MAX_COPIES raise is removed: repair() trims over-3 deterministically (L45–49),
    # so an over-3 child is repairable, not infeasible.
    main_target = sum(a.main.values())              # parent a's zone sizes (v37 §4.3)
    side_target = sum(a.sideboard.values())

    if len(d.legends) != LEGEND_COUNT:             # repair() never touches d.legends
        raise InfeasibleDeckError(
            f"crossover produced {len(d.legends)} legends (expected {LEGEND_COUNT})",
            reason="pool_insufficient",
        )

    pool = legal_pool(db, d.legends)
    allowed = {c.full_name for c in pool}

    # v49 (F1): model repair()'s removals in their EXACT order (genome.py:41–56):
    #   (a) out-of-pool deletion from both zones                    (L41–44)
    #   (b) over-3 trim, main zone first, then sideboard            (L45–49)
    #   (c) main trimmed to MAIN_MAX, then to main_target;
    #       sideboard trimmed to side_target                        (L52–56)
    # (a)–(b) are deterministic. Step (c) removes copies one at a time via rng.choice
    # (L53, L55), so WHICH cards it removes is random — but after (b) every card's total
    # is <= MAX_COPIES and the refill gate is _total < 3 (L61), so EACH copy removed by
    # (c) releases exactly one addable copy (headroom 3 -> 2 -> 1 -> 0), independent of
    # which card. The deterministic pre-check therefore needs only the COUNT of copies (c)
    # removes, not their identities. v47 folded (c) into the `required` bound via
    # min(S0, MAIN_MAX, target) WITHOUT adding back the copies (c) frees, so a zone ABOVE
    # its target while the other is BELOW it (reachable in crossover, §4.2) was rejected
    # although repair() would have refilled it.
    def _post_removal(main: dict[str, int], side: dict[str, int]):
        m = {n: c for n, c in main.items() if n in allowed}          # (a) genome.py:41–44
        s = {n: c for n, c in side.items() if n in allowed}          # (a) genome.py:41–44
        for name in list(m):                        # (b) main zone trimmed first (L45–49)
            over = m[name] + s.get(name, 0) - MAX_COPIES
            if over > 0:
                m[name] -= min(over, m[name])
                if m[name] <= 0:
                    del m[name]
        for name in list(s):                        # (b) sideboard zone second
            over = m.get(name, 0) + s[name] - MAX_COPIES
            if over > 0:
                s[name] -= min(over, s[name])
                if s[name] <= 0:
                    del s[name]
        return m, s

    main_after, side_after = _post_removal(d.main, d.sideboard)
    s0_main = sum(main_after.values())
    s0_side = sum(side_after.values())

    # (c) final zone sizes after the MAIN_MAX/target trims (genome.py:52–56, in order:
    # main to MAIN_MAX, then main to main_target, then sideboard to side_target —
    # the composition of successive "trim to X" steps is min(S0, ...) regardless of order).
    s_main_final = min(s0_main, MAIN_MAX, main_target)
    s_side_final = min(s0_side, side_target)
    required_main = max(0, main_target - s_main_final)
    required_side = max(0, side_target - s_side_final)
    required = required_main + required_side
    freed_by_trim = (s0_main - s_main_final) + (s0_side - s_side_final)   # copies (c) removes

    # addable copies under the shared 3-copy limit: pool cards with post-(a)+(b) total < 3
    # contribute (3 - total) each (the exact refill gate, genome.py:61), PLUS one addable
    # copy released per copy removed by the (c) trims (freed_by_trim above).
    addable = 0
    for c in pool:
        t = main_after.get(c.full_name, 0) + side_after.get(c.full_name, 0)
        if t < MAX_COPIES:
            addable += MAX_COPIES - t

    # v51 (M1C Defect A): repair() trims AND refills the MAIN zone before it ever
    # touches the sideboard (genome.py:54–62, zone-loop order), so the copies (c)
    # releases from the sideboard are NOT yet available to the main refill. Exact
    # sequential feasibility: the main refill sees `addable + (s0_main - s_main_final)`
    # copies, and only afterwards does the sideboard refill see the remaining
    # headroom — i.e. both inequalities must hold. The old single sum
    # (`addable + freed_by_trim < required`) let sideboard-freed copies count toward
    # the main refill, a state repair() completes by landing short in main
    # (genome.py:63 assert).
    if (addable + (s0_main - s_main_final) < required_main) or (addable + freed_by_trim < required):
        raise InfeasibleDeckError(
            f"post-removal main/side sizes {s0_main}/{s0_side} (final {s_main_final}/"
            f"{s_side_final}) cannot be refilled to targets {main_target}/{side_target}: "
            f"need {required} copies, pool ({len(pool)} cards) offers {addable} addable "
            f"plus {freed_by_trim} freed by the MAIN_MAX/target trims after crossover "
            f"(main-first refill: main needs {required_main} but sees only {addable + (s0_main - s_main_final)})",
            reason="pool_insufficient",
            required_copies=required,
            addable_copies=addable,
            pool_size=len(pool),
            main_after=s0_main,
            side_after=s0_side,
            main_target=main_target,
            side_target=side_target,
            freed_by_trim=freed_by_trim,
        )

    # repair with explicit targets (v37 §4.3).
    return repair(d, db, rng, main_target=main_target, side_target=side_target)


@dataclass
class Config:
    data_dir: str = "data"
    fmt: str = "bo3"
    agent: str = "greedy"
    population: int = 8
    offspring: int = 8
    generations: int = 5
    gauntlet: int = 6              # opponents per generation
    matches: int = 2               # matches per (deck, opponent) pair
    holdout: int = 8               # held-out opponents (never used for selection)
    holdout_matches: int = 2
    holdout_every: int = 2
    hof: int = 4                   # past champions kept in the gauntlet
    seed: int = 1
    workers: int | None = None
    out: str = "results/optim"
    resume: bool = False
    seed_decks: list = field(default_factory=list)        # decks to start from
    benchmark_decks: list = field(default_factory=list)   # decks that stay in every gauntlet
    paired_report: bool = True                            # include the bounded paired sideboarding report in finish()
    mandatory_legends: list[str] | None = None    # 1-3 mandatory Legends (card ids or full names)
    max_init_attempts: int = 200                  # finite attempt budget for constrained initialisation

    def __post_init__(self) -> None:
        # Structural validation only — no DB access here (Config holds no DB reference).
        if self.population < 1:
            raise ValueError("population must be >= 1")
        if self.max_init_attempts < 1:
            raise ValueError("max_init_attempts must be >= 1")
        ml = self.mandatory_legends
        if ml is not None:
            if not isinstance(ml, (list, tuple)) or not 1 <= len(ml) <= 3:
                raise ValueError("mandatory_legends must be a list of 1, 2, or 3 Legends")
            names = []
            for entry in ml:
                if not isinstance(entry, str) or not entry.strip():
                    raise ValueError("each mandatory Legend must be a non-empty string")
                names.append(entry.strip().split(" - ")[0].strip())   # Card.name portion (models.py:24)
            if len(set(names)) != len(names):
                raise ValueError("mandatory Legends must have distinct Card.name values")


class Optimiser:
    def __init__(self, cfg: Config, run_context=None, coverage_ctx=None, run_identity=None) -> None:
        """``run_context`` (Stage 3, R15/F12): an optional ``LegalityService``.
        When given, the **ban/restriction scope is applied to the CardDB the GA
        receives** — every selection path (``legal_pool`` pool selection, the
        unfiltered ``genome.mutate`` Legend op, ``genome.repair`` refill,
        crossover) then reads only legal cards, and ``genome.py`` stays
        byte-identical.  A tournament context with a missing policy raises
        ``TournamentPolicyMissingError`` here (F13 — never degrades).  Without
        a run-context the historical behaviour is unchanged.

        ``coverage_ctx`` (Stage 4, R24/F14; a **separate** optional parameter,
        never overloaded onto ``run_context``): an optional ``CoverageContext``
        execution gate.  When given it is appended (as the task's 12th element,
        with ``run_context`` occupying the 11th) to every evaluation task so
        competitive evaluation blocks unverified target cards with a typed error
        while casual evaluation proceeds and discloses.  Without a coverage
        context the historical behaviour is unchanged.

        ``run_identity`` (Stage 5, R28/D2): a pre-resolved
        :class:`~ctcg.runs.RunContext` (explicit injection; default ``None``).
        When ``None`` it is resolved **exactly once** at :meth:`run` start via
        ``resolve_run_context`` — the single frozen identity every
        :func:`play_match` is stamped with and every run record carries (R29).
        Direct ``play()``/``finish()`` calls without a resolved identity keep
        the historical behaviour unchanged.
        """
        self.cfg = cfg
        self.db = _db(str(cfg.data_dir))
        self.run_context = run_context
        self.coverage_ctx = coverage_ctx
        self.run_identity = run_identity
        if run_context is not None:
            self.db = run_context.scoped_card_db(self.db)
        # Stage 2: resolve mandatory Legends against the DB (db.get returns Card | None; it never raises).
        # Identity: each resolved Card's full_name is the canonical mandatory identity (models.py:24).
        # Distinctness: Card.name must be distinct (validate_deck LEGEND_DUPLICATE_NAME, deck.py:56-59).
        # A different row with the same Card.name (e.g. "V - Streetkid" vs "V - Corporate Exile")
        # does NOT satisfy a mandatory pin — only the exact full_name match counts.
        if cfg.mandatory_legends is None:
            self.mandatory: list[str] | None = None
        else:
            resolved: list[str] = []
            seen_names: set[str] = set()
            seen_fullnames: set[str] = set()
            for entry in cfg.mandatory_legends:
                card = self.db.get(entry.strip())
                if card is None:
                    raise InfeasibleDeckError(f"mandatory Legend not found in DB: {entry!r}",
                                              reason="infeasible")
                if card.card_type != CardType.LEGEND:
                    raise InfeasibleDeckError(f"{card.full_name!r} is not a Legend", reason="infeasible")
                if card.name in seen_names:
                    raise InfeasibleDeckError(
                        f"duplicate mandatory Legend name {card.name!r} "
                        f"({card.full_name!r} conflicts with an earlier entry)",
                        reason="infeasible")
                if card.full_name in seen_fullnames:
                    raise InfeasibleDeckError(
                        f"duplicate mandatory Legend {card.full_name!r}",
                        reason="infeasible")
                seen_names.add(card.name)
                seen_fullnames.add(card.full_name)
                resolved.append(card.full_name)          # canonical identity (models.py:24)
            self.mandatory = resolved
        self.rng = random.Random(cfg.seed)
        self.out = Path(cfg.out)
        self.out.mkdir(parents=True, exist_ok=True)
        self.table = MatchupTable()
        self.population: list[Deck] = []
        self.fitness: list[float] = []
        self.hof: list[Deck] = []
        self.generation = 0
        self.initial: list[Deck] = []                      # the starting population (baseline for the report)
        self.history: list[dict] = []
        self.records: list[tuple[Deck, list]] = []        # (candidate deck, its game records) for diagnostics
        workers = cfg.workers or os.cpu_count() or 1
        self.pool = ProcessPoolExecutor(max_workers=workers) if workers > 1 else None
        self.holdout = [random_deck(self.db, random.Random(cfg.seed * 7919 + i), 40, 7) for i in range(cfg.holdout)]

    # ---------------------------------------------------------------- evaluation
    def _run(self, tasks: list[tuple]) -> list[dict]:
        return list(self.pool.map(evaluate_task, tasks)) if self.pool else [evaluate_task(t) for t in tasks]

    def play(self, cands: list[Deck], opps: list[Deck], matches: int, seed: int, learn: bool = True):
        """Fitness of every candidate against every opponent.

        Returns (fitness list, per-opponent points, per-candidate disclosures).
        """
        table = self.table.to_dict()
        tasks = [(str(self.cfg.data_dir), ci, oi, c, o, matches, seed + 101 * oi, self.cfg.fmt, self.cfg.agent, table)
                 for ci, c in enumerate(cands) for oi, o in enumerate(opps)]
        if self.run_context is not None or self.coverage_ctx is not None:
            # Stage 3 (R15/F13) / Stage 4 (R24/F14): thread the gates through the
            # pipeline.  Positions are fixed: ``run_context`` always occupies the
            # 11th slot and ``coverage_ctx`` the 12th (``evaluate_task`` unpacks
            # by position), even when either gate is absent.
            tasks = [t + (self.run_context, self.coverage_ctx) for t in tasks]
        if self.run_identity is not None:
            # Stage 5 (R28/D2): the resolved run identity ALWAYS occupies the
            # 13th slot (appended last), forwarded to every ``play_match`` and
            # stamped onto every ``MatchResult``.  When the Stage-3/4 gates
            # are absent the 10-slot task would otherwise gain the identity as
            # an 11th element — which ``evaluate_task`` unpacks as the
            # Stage-3 ``run_context`` — so slots 11/12 are explicitly padded
            # with ``None`` (a ``None`` gate is a no-op in ``evaluate_task``).
            if self.run_context is not None or self.coverage_ctx is not None:
                tasks = [t + (self.run_identity,) for t in tasks]
            else:
                tasks = [t + (None, None, self.run_identity) for t in tasks]
        pts = [[0.0] * len(opps) for _ in cands]
        cand_disclosures: list[list] = [[] for _ in cands]
        for r in self._run(tasks):
            pts[r["ci"]][r["oi"]] = r["points"] / r["matches"]
            if learn:
                for rec in r["records"]:
                    self.table.add_game(rec)
            self.records.append((cands[r["ci"]], r["records"]))
            if "disclosures" in r:
                cand_disclosures[r["ci"]] += r["disclosures"]
        return [sum(p) / len(p) for p in pts], pts, cand_disclosures

    def gauntlet(self, gen: int) -> list[Deck]:
        c = self.cfg
        opps = list(c.benchmark_decks) + self.hof[-c.hof:]
        r = random.Random(c.seed * 104729 + gen)
        while len(opps) < max(c.gauntlet, len(c.benchmark_decks) + 1):
            opps.append(random_deck(self.db, r, 40, 7))
        return opps

    # ------------------------------------------------------------------ search
    def _init_population(self) -> None:
        if self.mandatory is None:
            self._init_population_unconstrained()       # original loop, unchanged RNG call order
        else:
            self._init_population_constrained()

    def _init_population_unconstrained(self) -> None:
        c = self.cfg
        self.population = [d for d in c.seed_decks if not validate_deck(d, self.db)]
        while len(self.population) < c.population:
            self.population.append(random_deck(self.db, self.rng, 40, 7))
        self.initial = list(self.population)

    def _init_population_constrained(self) -> dict:
        c = self.cfg
        assert c.mandatory_legends is not None and self.mandatory is not None
        diag = {"requested": c.population, "accepted": 0, "generated": 0,
                "duplicate_rejections": 0, "infeasible_combinations": 0, "attempts": 0,
                "free_slot_count": 3 - len(self.mandatory)}
        seen: set[tuple] = set()                          # shared key() set for seeds AND generated decks

        # 1) seed decks: must already contain the full mandatory set (exact full_name identity)
        #    and be structurally legal; deduplicated by key(); capped at c.population.
        for sd in c.seed_decks:
            if len(self.population) >= c.population:
                break                                     # never accept more than c.population
            if validate_deck(sd, self.db):
                continue                                  # illegal seed: skip
            if not self._deck_mandatory_ok(sd):
                diag["infeasible_combinations"] += 1      # seed lacks mandatory Legends
                continue
            k = key(sd)
            if k in seen:
                diag["duplicate_rejections"] += 1         # seed duplicates an earlier seed or gen deck
                continue
            seen.add(k)
            self.population.append(sd)
            diag["accepted"] += 1

        # 2) bounded generation loop (replaces the unbounded while-loop of v35/v36).
        budget = c.max_init_attempts
        while len(self.population) < c.population and diag["attempts"] < budget:
            diag["attempts"] += 1
            legends = self._random_free_legends()
            if legends is None:
                diag["infeasible_combinations"] += 1
                continue
            try:
                d = random_deck(self.db, self.rng, 40, 7, legends=legends)
            except ValueError:
                # Proven structural infeasibility of THIS combination (deckgen.py:28-31).
                diag["infeasible_combinations"] += 1
                continue
            diag["generated"] += 1
            k = key(d)
            if k in seen:
                diag["duplicate_rejections"] += 1
                continue
            seen.add(k)
            self.population.append(d)
            diag["accepted"] += 1

        if len(self.population) < c.population:
            # v41: `reason` is a KEYWORD-ONLY argument of InfeasibleDeckError
            # (signature pinned in §2.1: __init__(self, message, *, reason="infeasible", **details)).
            # The `*` barrier forbids passing `reason` positionally (TypeError); call sites must use
            # reason="...". **diag binds into **details and is stored as exc.details.
            if diag["generated"] == 0 and diag["infeasible_combinations"] == diag["attempts"]:
                raise InfeasibleDeckError(
                    f"every mandatory-Legend combination sampled is structurally infeasible "
                    f"({diag['infeasible_combinations']} of {diag['attempts']} attempts raised "
                    f"'not enough legal cards for these Legends')",
                    reason="infeasible", **diag)
            raise InfeasibleDeckError(
                f"could not build a population of {c.population}: {len(self.population)} accepted "
                f"within the {budget}-attempt budget (legal candidates may exist)",
                reason="budget_exhausted", **diag)
        self.initial = list(self.population)
        self.init_diagnostics = diag
        return diag

    def _deck_mandatory_ok(self, deck: Deck) -> bool:
        """True iff deck.legends contain the exact canonical full_name of every mandatory Legend.

        v37: compares full_name (exact identity), not Card.name. A different row with the same
        Card.name (e.g. 'V - Streetkid' when 'V - Corporate Exile' is mandatory) does NOT satisfy
        the pin. Also requires exactly three distinct Card.name values (validate_deck LEGEND rule).
        """
        got_fullnames: set[str] = set()
        got_names: set[str] = set()
        for entry in deck.legends:
            card = self.db.get(entry)
            if card is None or card.card_type != CardType.LEGEND:
                return False
            got_fullnames.add(card.full_name)
            got_names.add(card.name)
        # Exact mandatory identity (full_name match).
        need_fullnames = set(self.mandatory)
        if not need_fullnames <= got_fullnames:
            return False
        # Three distinct Card.name (validate_deck LEGEND_DUPLICATE_NAME, deck.py:56-59).
        if len(got_names) != 3:
            return False
        return True

    def _random_free_legends(self) -> list[str] | None:
        """Sample (3 - len(mandatory)) free Legends, deduplicated by Card.name before sampling.

        v37: the pool is deduplicated by Card.name (known collision groups: Goro Takemura,
        Jackie Welles, V). rng.sample then selects k distinct-by-name candidates. Returns None
        when fewer than k distinct-name candidates exist (caller counts it infeasible).
        """
        k = 3 - len(self.mandatory)
        mand_fullnames = set(self.mandatory)
        mand_names = {self.db.get(m).name for m in self.mandatory}
        # Deduplicate by Card.name: keep the first occurrence (deterministic order from db.cards).
        pool: list[Card] = []
        seen_names: set[str] = set()
        for lg in self.db.legends:                        # db.legends: list, loader.py:108-110
            if lg.name in mand_names:
                continue                                  # mandatory: exclude
            if lg.full_name in mand_fullnames:
                continue                                  # exact mandatory row: exclude
            if lg.name in seen_names:
                continue                                  # duplicate Card.name: dedup
            seen_names.add(lg.name)
            pool.append(lg)
        if k == 0:
            return list(self.mandatory)
        if len(pool) < k:
            return None
        chosen = self.rng.sample(pool, k)          # k distinct-by-name candidates (pool already deduped)
        return list(self.mandatory) + [lg.full_name for lg in chosen]

    def _breed(self) -> list[tuple[Deck, Deck | None]]:
        kids = []

        def pick():
            cands = self.rng.sample(range(len(self.population)), min(3, len(self.population)))
            return self.population[max(cands, key=lambda i: self.fitness[i] if self.fitness else 0)]

        max_attempts = self.cfg.offspring * 3   # v41: finite budget (stated maximum)
        attempts = 0
        while len(kids) < self.cfg.offspring:
            if self.mandatory is not None:
                # Constrained: bounded attempt budget (v41).
                # Check BEFORE incrementing so the stated maximum is never exceeded and
                # attempts_used reports the exact number of attempts actually performed.
                # v42 (F6): the check also runs BEFORE parent selection (`a = pick()`)
                # so an exhausted budget consumes NO RNG state — `pick()`'s
                # `self.rng.sample` is never reached once the budget is spent.
                # (v41 placed the check AFTER `a = pick()`, so the final iteration
                # still consumed RNG state for an attempt that is never performed.)
                if attempts >= max_attempts:
                    raise InfeasibleDeckError(
                        f"constrained breeding failed after {attempts} attempts",
                        reason="breeding_exhausted",
                        offspring_requested=self.cfg.offspring,
                        attempts_used=attempts,
                    )
            a = pick()
            if self.mandatory is not None:
                attempts += 1
                try:
                    if self.rng.random() < 0.25 and len(self.population) > 1:
                        kid = crossover_constrained(a, pick(), self.db, self.rng, self.mandatory)
                    else:
                        kid = mutate_constrained(a, self.db, self.rng, self.mandatory)
                except AssertionError:
                    # v41: AssertionError from constrained operators = unhandled defect.
                    # Do NOT convert to InfeasibleDeckError; let it propagate.
                    raise
                if not validate_deck(kid, self.db):   # v41: accept only a LEGAL child
                    if key(kid) != key(a):
                        kids.append((kid, a))
                # else: child invalid — retry (budget already incremented above)
            else:
                # Unconstrained: original code, unchanged (genome.py:75-111, 114-124).
                if self.rng.random() < 0.25 and len(self.population) > 1:
                    kid = crossover(a, pick(), self.db, self.rng)
                else:
                    kid = mutate(a, self.db, self.rng)
                if key(kid) != key(a):
                    kids.append((kid, a))
        return kids

    def step(self) -> dict:
        c = self.cfg
        self.generation += 1
        gen = self.generation
        t0 = time.time()
        opps = self.gauntlet(gen)
        if not self.fitness or len(self.fitness) != len(self.population):
            self.fitness = [0.0] * len(self.population)
        kids = self._breed() if gen > 1 or self.fitness else []
        cands = self.population + [k for k, _ in kids]
        fit, _, cand_disclosures = self.play(cands, opps, c.matches, c.seed * 1_000_003 + gen * 10_007)
        # Step 2 (Milestone 3 / v3.2, COVERAGE_FAILURE): a candidate that
        # disclosed an unverified target ability while it was evaluated (casual
        # F14 — the gate proceeded and disclosed) is UN-evaluable under the
        # coverage policy: its fitness is ``None`` — no loss, no penalty, no
        # zero, no substitute score — and it is excluded from ranking,
        # selection and the hall of fame.  Rules/simulation errors and
        # competitive blocked plays NEVER arrive here: they are fatal
        # infrastructure errors that propagate out of ``play`` (the gate
        # raises / the match raises) — only the disclosed casual path lands in
        # ``cand_disclosures``.
        for i, disc in enumerate(cand_disclosures):
            if disc:
                fit[i] = None
        if all(f is None for f in fit):
            # Step 2: an all-unevaluable generation is a typed HARD failure —
            # the run FAILS (never a silent skip, never a zero score).  Every
            # candidate's identity and its offending (card, state, player)
            # entries ride on the exception so the failed run record lists
            # them (the filter to the candidate's OWN disclosures happened in
            # ``evaluate_task`` — opponent disclosures never invalidate here).
            raise AllUnevaluableError(
                [CoverageFailureError(cands[i], cand_disclosures[i])
                 for i in range(len(cands)) if fit[i] is None])
        n_par = len(self.population)
        # Unevaluable candidates (fitness ``None``) are excluded from every
        # comparison: a child is "beating its parent" only when BOTH are
        # evaluable, and only evaluable candidates enter the ranking.
        parent_fit = {key(cands[i]): f for i, f in enumerate(fit[:n_par]) if f is not None}
        improved = sum(1 for (k, p), f in zip(kids, fit[n_par:])
                       if f is not None and parent_fit.get(key(p)) is not None
                       and f > parent_fit[key(p)])
        ranked, seen = [], set()
        for d, f in sorted(((d, f) for d, f in zip(cands, fit) if f is not None),
                           key=lambda t: -t[1]):
            if key(d) not in seen:
                seen.add(key(d))
                ranked.append((d, f))
        prev_best = self.population[0] if self.population and self.fitness and gen > 1 else None
        self.population = [d for d, _ in ranked[:c.population]]
        # Invariant: after step() the population/fitness hold SURVIVORS only —
        # every fitness value is a float (``None`` never persists into
        # ``self.fitness``, so selection's ``max(..., key=...)`` in ``_breed``
        # and every comparison below stays total-ordered).
        self.fitness = [f for _, f in ranked[:c.population]]
        best = self.population[0]
        if not self.hof or key(self.hof[-1]) != key(best):
            self.hof.append(best)
        row = {"generation": gen, "best": round(self.fitness[0], 4),
               "mean": round(sum(self.fitness) / len(self.fitness), 4), "children": len(kids),
               "children_beating_parent": improved, "gauntlet": len(opps),
               "matchup_games": self.table.games, "seconds": round(time.time() - t0, 1)}
        if gen == 1 or gen % c.holdout_every == 0 or gen == c.generations:
            h, _, _ = self.play([best], self.holdout, c.holdout_matches, c.seed * 31 + gen, learn=False)
            row["holdout"] = round(h[0], 4)
        self.history.append(row)
        self._save_generation(gen, row, best, prev_best)
        return row

    def run(self, progress: bool = True) -> dict:
        c = self.cfg
        if c.resume and (self.out / "checkpoint.json").exists():
            self._load()
        if not self.population:
            self._init_population()
        # Stage 5 (R28/D2): the run identity is resolved EXACTLY ONCE here —
        # the single frozen :class:`~ctcg.runs.RunContext` every ``play_match``
        # is stamped with and every run record carries (R29).  An explicitly
        # injected identity (``Optimiser(..., run_identity=...)``) is used as
        # is — one code path, explicit ≡ auto.
        if self.run_identity is None:
            self.run_identity = resolve_run_context(self.cfg, run_service=self.run_context,
                                                    coverage_ctx=self.coverage_ctx, db=self.db)
        baseline = None
        try:
            while self.generation < c.generations:
                row = self.step()
                if baseline is None and self.generation == 1:
                    baseline = row.get("holdout")
                if progress:
                    print("  gen {generation:>3}: best {best:.3f}  mean {mean:.3f}  "
                          "children beating parent {children_beating_parent}/{children}  "
                          "holdout {h}  ({seconds}s)".format(h=row.get("holdout", "-"), **row), flush=True)
            final = self.finish()
        except AbilityNotImplementedError as exc:
            # Stage 5 (R28): F14 failed loud — a blocked play under competitive
            # evaluation.  A failed run is still a run: record its identity and
            # the blocked play (card, state, missing behaviour), then re-raise
            # the ORIGINAL exception (same object — never swallowed, never
            # downgraded).
            self._write_failed_record(exc)
            raise
        except AllUnevaluableError as exc:
            # Step 2 (Milestone 3 / v3.2, COVERAGE_FAILURE): every candidate
            # in the generation was un-evaluable — the run is a typed HARD
            # failure.  A failed run is still a run: record its identity, the
            # unevaluable candidates and their offending (card, state) pairs,
            # and retain the casual disclosure backlog, then re-raise the
            # ORIGINAL exception (same object — never swallowed, never
            # downgraded to a score or a skipped generation).
            self._write_all_unevaluable_record(exc)
            raise
        finally:
            # Step 2 (Fix 2): guarantee pool shutdown on EVERY exit path —
            # success, AllUnevaluableError, AbilityNotImplementedError, and
            # any other propagated exception.  The finally block never masks
            # the original exception (pool.shutdown() is a no-raise signal).
            if self.pool:
                self.pool.shutdown()
        return final

    def _write_failed_record(self, exc: AbilityNotImplementedError) -> None:
        """Stage 5 (R28): write ``run_record.json`` for a failed run — the
        resolved identity (which stamps R29) plus the F14 blocked-play detail —
        and re-raise is the caller's job.  The exception's exact payload
        survives the worker-pool boundary via its ``__reduce__`` (D6); a
        message-only exception would still record ``card``/``state``/``missing``
        as ``None`` rather than guessing."""
        record = build_run_record(
            self.run_identity,
            failure={"type": "AbilityNotImplementedError",
                     "card": getattr(exc, "card", None),
                     "state": getattr(exc, "state", None),
                     "missing": getattr(exc, "missing", None),
                     "generation": self.generation},
        )
        (self.out / "run_record.json").write_text(json.dumps(record, indent=1, ensure_ascii=False),
                                                  encoding="utf-8")

    def _write_all_unevaluable_record(self, exc: AllUnevaluableError) -> None:
        """Step 2 (Milestone 3 / v3.2): write ``run_record.json`` for a
        hard-failed run — every candidate un-evaluable (COVERAGE_FAILURE).

        The failed record lists the generation, the identity of EVERY
        unevaluable candidate (its deck) and the offending entries (the
        candidate's OWN ``(card, state, player)`` disclosures), and retains the
        casual disclosure backlog (``disclosures`` — candidate AND opponent,
        the S4 missing-card/coverage-frequency record) unchanged.  Re-raising
        is the caller's job (the original exception is never swallowed).
        """
        record = build_run_record(
            self.run_identity,
            failure={"type": "AllUnevaluableError",
                     "generation": self.generation,
                     "candidates": [
                         {"deck": deck_to_dict(f.candidate),
                          "offending": [list(pair) for pair in f.offending]}
                         for f in exc.failures]},
            disclosures=list(self.coverage_ctx.disclosures)
                         if self.coverage_ctx is not None else [],
        )
        (self.out / "run_record.json").write_text(json.dumps(record, indent=1, ensure_ascii=False),
                                                  encoding="utf-8")

    # --------------------------------------------------------------- reporting
    def finish(self) -> dict:
        best = self.population[0]
        fin_matches = max(self.cfg.holdout_matches, 4)
        h, per, _ = self.play([best], self.holdout, fin_matches, self.cfg.seed * 977 + 5, learn=False)
        n = len(self.holdout) * fin_matches
        out = {"best_deck": deck_to_dict(best), "holdout_winrate": round(h[0], 4),
               "holdout_ci95": round(wilson(h[0], n), 4), "holdout_matches": n,
               "generations": self.generation}
        if self.initial:                       # how did the starting decks do on the same held-out opponents?
            base_matches = max(2, fin_matches // 2)
            bh, _, _ = self.play(self.initial, self.holdout, base_matches, self.cfg.seed * 977 + 6, learn=False)
            bn = len(self.initial) * len(self.holdout) * base_matches
            out["baseline_winrate"] = round(sum(bh) / len(bh), 4)
            out["baseline_ci95"] = round(wilson(out["baseline_winrate"], bn), 4)
            out["baseline_matches"] = bn
        if self.cfg.paired_report:
            out["sideboard_paired_report"] = self._paired_report()
        self._write_run_record(out)
        (self.out / "best_deck.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
        self._write_report(best, out)
        return out

    def _write_run_record(self, out: dict) -> None:
        """Stage 5 (R28/D3): assemble and write ``run_record.json`` — the
        resolved identity, the evaluation results, and the F14 disclosures —
        and add the identity stamp to the returned ``out`` dict.  ``finish()``
        called without a resolved identity (direct calls, historical tests)
        keeps the behaviour exactly unchanged: no record, no new key."""
        if self.run_identity is None:
            return
        disclosures = list(self.coverage_ctx.disclosures) if self.coverage_ctx is not None else []
        record = build_run_record(self.run_identity, evaluation=out, disclosures=disclosures)
        validate_run_record(record)      # R29: the record must pass full validation
        out["run_identity_stamp"] = self.run_identity.stamp
        (self.out / "run_record.json").write_text(json.dumps(record, indent=1, ensure_ascii=False),
                                                  encoding="utf-8")

    def _paired_report(self) -> dict:
        """Bounded, fixed pairing-set comparison: TableSideboard (GA condition) vs NoSideboard (baseline).

        A **sampled evaluation** — NOT definitive tournament-wide evidence. Runs in-process, purely
        additive (does not alter GA fitness or selection). See ``paired_report.run_paired_report``.
        """
        from .paired_report import run_paired_report
        return run_paired_report(self.db)

    def _save_generation(self, gen: int, row: dict, best: Deck, prev_best: Deck | None) -> None:
        rec = {**row, "best_deck": deck_to_dict(best),
               "change_vs_previous_best": diff(prev_best, best) if prev_best else None,
               "population": [{"fitness": round(f, 4), **deck_to_dict(d)}
                              for d, f in zip(self.population, self.fitness)]}
        (self.out / f"gen_{gen:03d}.json").write_text(json.dumps(rec, indent=1, ensure_ascii=False), encoding="utf-8")
        with open(self.out / "history.csv", "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=["generation", "best", "mean", "holdout", "children",
                                                "children_beating_parent", "gauntlet", "matchup_games", "seconds"])
            w.writeheader()
            for r in self.history:
                w.writerow({k: r.get(k, "") for k in w.fieldnames})
        ck = {"generation": gen,
              "population": [deck_to_dict(d) for d in self.population],
              "fitness": self.fitness,
              "hof": [deck_to_dict(d) for d in self.hof],
              "table": self.table.to_dict(),
              "history": self.history,
              "initial": [deck_to_dict(d) for d in self.initial]}
        # v37: constrained checkpoint carries the mandatory Legends (sorted full_name).
        if self.mandatory is not None:
            ck["legends"] = sorted(self.mandatory)
        (self.out / "checkpoint.json").write_text(json.dumps(ck, ensure_ascii=False), encoding="utf-8")

    def _load(self) -> None:
        ck = json.loads((self.out / "checkpoint.json").read_text(encoding="utf-8"))
        self.generation = ck["generation"]
        self.population = [deck_from_dict(d) for d in ck["population"]]
        self.fitness = ck["fitness"]
        self.hof = [deck_from_dict(d) for d in ck["hof"]]
        self.table = MatchupTable.from_dict(ck["table"])
        self.history = ck["history"]
        self.initial = [deck_from_dict(d) for d in ck.get("initial", [])]

        # v39: constrained checkpoint verification (population, HOF, initial).
        if self.mandatory is not None:
            # v58 (F5): the 'initial' key is REQUIRED on constrained checkpoints.
            # _save_generation() ALWAYS writes it (optimiser.py:247–251), so a missing key
            # means a hand-built or foreign checkpoint: reject loudly with the typed
            # CheckpointIdentityError — never default to [] (which would silently verify an
            # empty initial collection). The unconstrained path keeps its tolerant
            # ck.get("initial", []) read (legacy checkpoints).
            if "initial" not in ck:
                raise CheckpointIdentityError(
                    "constrained checkpoint must carry the 'initial' key "
                    "(the initial population snapshot)",
                    reason="missing_initial_key",
                    requested=sorted(self.mandatory))
            saved_legends = ck.get("legends")
            if saved_legends is None:
                raise CheckpointIdentityError(
                    "constrained checkpoint must carry the 'legends' key (mandatory set)",
                    reason="missing_legends_key",
                    requested=sorted(self.mandatory))
            saved_fullnames = set(saved_legends)
            if saved_fullnames != set(self.mandatory):
                raise CheckpointIdentityError(
                    f"checkpoint identity mismatch: requested={sorted(self.mandatory)}, saved={sorted(saved_legends)}",
                    reason="legends_mismatch",
                    requested=sorted(self.mandatory), saved=sorted(saved_legends))
            # Verify every deck in population, HOF, and initial.
            for label, decks in (("population", self.population),
                                  ("hall-of-fame", self.hof),
                                  ("initial", self.initial)):
                for i, deck in enumerate(decks):
                    self._verify_checkpoint_deck(deck, label, i)
        else:
            # Unconstrained: reject a checkpoint that carries the 'legends' key.
            if "legends" in ck:
                raise CheckpointIdentityError(
                    "unconstrained optimiser received a constrained checkpoint (has 'legends' key)",
                    reason="stray_legends_key",
                    saved=ck["legends"])

    def _verify_checkpoint_deck(self, deck: Deck, label: str, index: int) -> None:
        """Verify a single checkpoint deck against the mandatory set and structural legality."""
        mand_fullnames = set(self.mandatory)
        got_fullnames: set[str] = set()
        got_names: set[str] = set()
        for entry in deck.legends:
            card = self.db.get(entry)
            if card is None:
                raise CheckpointIdentityError(
                    f"{label}[{index}]: Legend {entry!r} not found in DB",
                    reason="legend_not_in_db",
                    label=label, index=index, entry=entry)
            if card.card_type != CardType.LEGEND:
                raise CheckpointIdentityError(
                    f"{label}[{index}]: {entry!r} is not a Legend (card_type={card.card_type.value})",
                    reason="legend_not_a_legend",
                    label=label, index=index, entry=entry, card_type=card.card_type.value)
            got_fullnames.add(card.full_name)
            got_names.add(card.name)
        # Exact mandatory membership (full_name identity).
        missing = mand_fullnames - got_fullnames
        if missing:
            raise CheckpointIdentityError(
                f"{label}[{index}]: missing mandatory Legends {sorted(missing)}",
                reason="missing_mandatory",
                label=label, index=index, missing=sorted(missing))
        # Three distinct Card.name.
        if len(got_names) != 3:
            raise CheckpointIdentityError(
                f"{label}[{index}]: expected 3 distinct Card.name, got {len(got_names)}: {sorted(got_names)}",
                reason="not_three_distinct_names",
                label=label, index=index, got_names=sorted(got_names))
        # Structural legality.
        problems = validate_deck(deck, self.db)
        if problems:
            raise CheckpointIdentityError(
                f"{label}[{index}]: structurally illegal: {problems}",
                reason="structurally_illegal",
                label=label, index=index, problems=[str(p) for p in problems])

    def card_diagnostics(self, deck: Deck, min_games: int = 4) -> list[dict]:
        """Per card in the deck: how often it was played and how games went when it was / wasn't played.
        (A diagnostic, not a causal measure: cards that get played are also drawn in good games.)"""
        stats: dict[str, dict] = {}
        for cand, recs in self.records:
            if key(cand) != key(deck):
                continue
            for r in recs:
                for card in r["a"]:
                    s = stats.setdefault(card, {"in_deck": 0, "played": 0, "w_played": 0.0, "w_unplayed": 0.0})
                    pts = 0.5 if r["winner"] is None else float(r["winner"] == 0)
                    s["in_deck"] += 1
                    if card in r["played_a"]:
                        s["played"] += 1; s["w_played"] += pts
                    else:
                        s["w_unplayed"] += pts
        out = []
        for card, s in stats.items():
            if s["in_deck"] >= min_games:
                un = s["in_deck"] - s["played"]
                out.append({"card": card, "copies": deck.main.get(card, 0), "games": s["in_deck"],
                            "play_rate": round(s["played"] / s["in_deck"], 3),
                            "winrate_played": round(s["w_played"] / s["played"], 3) if s["played"] else None,
                            "winrate_unplayed": round(s["w_unplayed"] / un, 3) if un else None})
        return sorted(out, key=lambda r: (r["winrate_played"] is None, r["winrate_played"] or 0))

    def _write_report(self, best: Deck, final: dict) -> None:
        lines = [f"# Optimiser report ({self.cfg.fmt}, agent '{self.cfg.agent}', {self.generation} generations)", "",
                 f"Holdout win rate of the champion: **{final['holdout_winrate'] * 100:.1f}%** "
                 f"±{final['holdout_ci95'] * 100:.1f} over {final['holdout_matches']} matches vs decks that never "
                 "influenced selection."]
        if "baseline_winrate" in final:
            lines += [f"Starting decks on the same holdout: {final['baseline_winrate'] * 100:.1f}% "
                      f"±{final['baseline_ci95'] * 100:.1f} over {final['baseline_matches']} matches."]
        if self.run_identity is not None:
            # Stage 5 (R28): the run identity header — the resolvable versions this
            # run was executed under (full record in run_record.json).
            rs, lp = self.run_identity.ruleset, self.run_identity.legality_policy
            lines += ["", "## Run identity (R28)",
                      f"- stamp: `{self.run_identity.stamp}`",
                      f"- format `{self.run_identity.format}`, seed {self.run_identity.seed}, "
                      f"evaluation date {self.run_identity.evaluation_date}",
                      f"- ruleset {rs['ruleset_id']} {rs['version']} (effective {rs['effective_date']}, "
                      f"content `{rs['content_id']}`)",
                      f"- legality policy {lp['record_id']} (effective {lp['effective_date']}, "
                      f"content `{lp['content_id']}`)",
                      "- full record: `run_record.json`"]
        lines += ["", "## Champion", "Legends: " + ", ".join(best.legends), "", "Main deck:"]
        lines += [f"- {n} x{c}" for n, c in sorted(best.main.items())]
        lines += ["", "Sideboard:"] + [f"- {n} x{c}" for n, c in sorted(best.sideboard.items())]
        lines += ["", "## Generations", "| gen | best | mean | holdout | children beating parent |", "|---|---|---|---|---|"]
        for r in self.history:
            lines.append(f"| {r['generation']} | {r['best']} | {r['mean']} | {r.get('holdout', '')} | "
                         f"{r['children_beating_parent']}/{r['children']} |")
        diag = self.card_diagnostics(best)
        if diag:
            lines += ["", "## Card diagnostics (weakest first)", "| card | copies | games | played | win% played | win% not played |",
                      "|---|---|---|---|---|---|"]
            for d in diag[:12]:
                lines.append(f"| {d['card']} | {d['copies']} | {d['games']} | {d['play_rate']} | "
                             f"{d['winrate_played']} | {d['winrate_unplayed']} |")
        (self.out / "report.md").write_text("\n".join(lines), encoding="utf-8")


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="Evolve strong Cyberpunk TCG decks")
    ap.add_argument("--data", default=str(Path(__file__).resolve().parents[3] / "data"))
    ap.add_argument("--fmt", choices=["bo1", "bo3"], default="bo3")
    ap.add_argument("--agent", default="greedy")
    ap.add_argument("--population", type=int, default=8)
    ap.add_argument("--offspring", type=int, default=8)
    ap.add_argument("--generations", type=int, default=5)
    ap.add_argument("--gauntlet", type=int, default=6)
    ap.add_argument("--matches", type=int, default=2)
    ap.add_argument("--holdout", type=int, default=8)
    ap.add_argument("--holdout-every", type=int, default=2)
    ap.add_argument("--holdout-matches", type=int, default=2, help="matches per holdout opponent (final test uses at least 4)")
    ap.add_argument("--hof", type=int, default=4)
    ap.add_argument("--workers", type=int, default=None)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--out", default="results/optim")
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--seed-decks", help="JSON file of starting decks (see ctcg.cards.deckio)")
    ap.add_argument("--benchmark-decks", help="JSON file of decks that stay in every gauntlet")
    ap.add_argument("--no-paired-report", action="store_true", help="skip the bounded paired sideboarding report in finish()")
    ap.add_argument("--legends", nargs="+", default=None, help="1-3 mandatory Legends (card ids or full names)")
    a = ap.parse_args(argv)
    cfg = Config(data_dir=a.data, fmt=a.fmt, agent=a.agent, population=a.population, offspring=a.offspring,
                 generations=a.generations, gauntlet=a.gauntlet, matches=a.matches, holdout=a.holdout,
                 holdout_matches=a.holdout_matches, holdout_every=a.holdout_every, hof=a.hof, seed=a.seed, workers=a.workers, out=a.out, resume=a.resume,
                 seed_decks=load_decks(a.seed_decks)[0] if a.seed_decks else [],
                 benchmark_decks=load_decks(a.benchmark_decks)[0] if a.benchmark_decks else [],
                 paired_report=not a.no_paired_report,
                 mandatory_legends=a.legends)
    res = Optimiser(cfg).run()
    print(f"\nChampion holdout win rate {res['holdout_winrate'] * 100:.1f}% ±{res['holdout_ci95'] * 100:.1f}  "
          f"-> {cfg.out}/best_deck.json, report.md")


if __name__ == "__main__":
    main()
