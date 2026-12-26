import json
import os
import pathlib
import random
import shutil
import subprocess
import sys
import time

import pytest

from ctcg.cards import CardType, Deck, validate_deck
from ctcg.cards.deckgen import legal_pool, random_deck
from ctcg.cards.loader import CardDB
from ctcg.cards.models import Card, Colour
from ctcg.engine import Game
from ctcg.optim import InfeasibleDeckError
from ctcg.optim.genome import copy_deck, crossover, diff, key, mutate, repair
from ctcg.optim.matchup import (
    DecisionRecord,
    FastSideboard,
    ID,
    MatchupTable,
    NoSideboard,
    StateAwareSideboard,
    TableSideboard,
    _canonical_deck,
)
from ctcg.optim.optimiser import Config, Optimiser, crossover_constrained, mutate_constrained
from ctcg.sim.match import play_match
from helpers import get_db


def decks(n=2, seed=1):
    db = get_db()
    rng = random.Random(seed)
    return [random_deck(db, rng, 40, 7) for _ in range(n)]


# ------------------------------------------------------------------------------ genome
def test_random_deck_with_sideboard_is_legal():
    d = decks(1)[0]
    assert sum(d.main.values()) == 40 and sum(d.sideboard.values()) == 7
    assert validate_deck(d, get_db()) == []


def test_mutation_and_crossover_always_produce_legal_decks():
    db = get_db()
    rng = random.Random(5)
    cur = decks(1, 5)[0]
    for i in range(150):
        other = random_deck(db, rng, 40, 7)
        cur = crossover(cur, other, db, rng) if i % 5 == 0 else mutate(cur, db, rng)
        assert validate_deck(cur, db) == []
        assert 40 <= sum(cur.main.values()) <= 50 and 0 <= sum(cur.sideboard.values()) <= 7


@pytest.mark.parametrize("side", list(range(0, 8)))
def test_variable_sideboard_sizes_produce_legal_decks(side):
    db = get_db()
    rng = random.Random(100 + side)
    d = random_deck(db, rng, 40, side)
    assert sum(d.sideboard.values()) == side
    assert validate_deck(d, db) == []


def test_repair_preserves_variable_sideboard_size():
    db = get_db()
    rng = random.Random(11)
    for target_side in range(0, 8):
        d = random_deck(db, rng, 40, target_side)
        # Break main deck legality (add an illegal card), then repair.
        illegal = [c for c in db.cards.values() if c.card_type != CardType.LEGEND
                   and c.ram_colour is not None and c.ram_value is not None
                   and c.full_name not in d.main]
        if not illegal:
            continue
        d.main[illegal[0].full_name] = 1
        fixed = repair(d, db, rng)
        assert validate_deck(fixed, db) == []
        assert sum(fixed.sideboard.values()) == target_side, (
            f"repair should preserve sideboard size {target_side}, got {sum(fixed.sideboard.values())}")


def test_crossover_with_variable_sideboard_sizes_is_legal():
    db = get_db()
    rng = random.Random(12)
    for sa in (0, 3, 7):
        for sb in (0, 3, 7):
            a = random_deck(db, rng, 40, sa)
            b = random_deck(db, rng, 45, sb)
            child = crossover(a, b, db, rng)
            assert validate_deck(child, db) == []
            assert 40 <= sum(child.main.values()) <= 50
            assert 0 <= sum(child.sideboard.values()) <= 7


def test_mutation_with_variable_sideboard_sizes_is_legal():
    db = get_db()
    rng = random.Random(13)
    for side in (0, 2, 5, 7):
        d = random_deck(db, rng, 40, side)
        for i in range(30):
            d = mutate(d, db, rng)
            assert validate_deck(d, db) == []
            assert 40 <= sum(d.main.values()) <= 50
            assert 0 <= sum(d.sideboard.values()) <= 7


def test_mutation_changes_the_deck_and_diff_reports_it():
    db = get_db()
    a = decks(1, 2)[0]
    b = next(m for m in (mutate(a, db, random.Random(i)) for i in range(20)) if key(m) != key(a))
    d = diff(a, b)
    assert d["main"] or d["sideboard"] or d["legends"]


def test_repair_fixes_a_deck_whose_legend_was_replaced():
    db = get_db()
    d = decks(1, 3)[0]
    d.legends[0] = next(l.full_name for l in db.legends if l.full_name not in d.legends
                        and l.name not in {x.split(" - ")[0] for x in d.legends[1:]})
    fixed = repair(d, db, random.Random(1))
    assert validate_deck(fixed, db) == []


# ---------------------------------------------------------------------------- matchups
def test_matchup_table_learns_and_shrinks():
    t = MatchupTable(prior=4)
    for _ in range(30):
        t.add_game({"a": ("Good Card",), "la": ("X",), "b": ("Other",), "lb": ("Target",), "winner": 0})
        t.add_game({"a": ("Bad Card",), "la": ("X",), "b": ("Other",), "lb": ("Target",), "winner": 1})
    assert t.delta("Good Card", "Target") > 0.2 > -0.2 > t.delta("Bad Card", "Target")
    assert t.delta("Unseen", "Target") == 0.0
    t2 = MatchupTable.from_dict(json.loads(json.dumps(t.to_dict())))
    assert t2.delta("Good Card", "Target") == t.delta("Good Card", "Target")


def test_sideboard_policy_swaps_only_when_the_table_prefers_it():
    """Score-based planning (Step 5: pinned for BOTH score policies).

    The competitive policy (`TableSideboard`, unchanged by Step 5) and the named fast
    inner-loop policy (`FastSideboard`, what the optimiser's evaluation loop now uses)
    must make the same table-driven decision: swap when the table clearly prefers the
    sideboard card, and do nothing when the table has no opinion about the opponent."""
    db = get_db()
    d = decks(1, 4)[0]
    main_card, side_card = next(iter(d.main)), next(iter(d.sideboard))
    t = MatchupTable(prior=2)
    for _ in range(40):
        t.add_game({"a": (side_card,), "la": ("Me",), "b": (), "lb": ("Opp",), "winner": 0})
        t.add_game({"a": (main_card,), "la": ("Me",), "b": (), "lb": ("Opp",), "winner": 1})
    for pol in (TableSideboard(t, min_gain=0.05), FastSideboard(t, min_gain=0.05)):
        new = pol.plan(db, d, ["Opp"])
        assert side_card in new.main and new.main.get(main_card, 0) < d.main[main_card]
        assert sum(new.main.values()) == sum(d.main.values()) and validate_deck(new, db) == []
        assert pol.plan(db, d, ["Different Legend"]).main == d.main        # no opinion: no swaps
    assert NoSideboard().plan(db, d, ["Opp"]) is d
    # FastSideboard is the *named* inner-loop policy and records its identity
    assert FastSideboard(t).identity["policy"] == "FastSideboard"


# ------------------------------------------------------------------------ match rules
class Spy:
    """A sideboard policy that records when it is asked to plan and what it was told about the opponent."""
    def __init__(self):
        self.calls = []

    def plan(self, db, deck, opp_legends):
        self.calls.append(list(opp_legends))
        return deck


def test_bo1_legends_are_known_and_sideboarding_happens_before_the_game():
    a, b = decks(2, 6)
    spy0, spy1 = Spy(), Spy()
    r = play_match(get_db(), a, b, "bo1", "random", seed=3, policy0=spy0, policy1=spy1)
    assert len(r.records) == 1 and r.reveals == ["before game 1"]
    assert spy0.calls == [b.legends] and spy1.calls == [a.legends]


def test_bo3_game_one_is_blind_and_legends_are_revealed_after_it():
    a, b = decks(2, 7)
    for seed in range(40):                      # find a match that goes to a second game
        spy0, spy1 = Spy(), Spy()
        r = play_match(get_db(), a, b, "bo3", "random", seed=seed, policy0=spy0, policy1=spy1)
        if len(r.records) >= 2:
            break
    assert len(r.records) >= 2
    assert r.reveals[0] == "after game 1"
    assert len(spy0.calls) == len(r.records) - 1          # no sideboarding before game 1
    assert all(c == b.legends for c in spy0.calls) and all(c == a.legends for c in spy1.calls)


def test_bo3_ends_as_soon_as_a_player_has_two_wins_and_scores_add_up():
    a, b = decks(2, 8)
    for seed in range(15):
        r = play_match(get_db(), a, b, "bo3", "random", seed=seed)
        assert max(r.score) <= 2 and (max(r.score) == 2 or len(r.records) == 3 or r.winner is None)
        assert sum(r.score) <= len(r.records) <= 3


def test_registered_decklists_are_never_changed_by_sideboarding():
    db = get_db()
    a, b = decks(2, 9)
    before = (dict(a.main), dict(a.sideboard))
    t = MatchupTable(prior=1)
    for _ in range(40):
        for c in list(a.sideboard)[:3]:
            t.add_game({"a": (c,), "la": (), "b": (), "lb": tuple(b.legends), "winner": 0})
    pol = TableSideboard(t, min_gain=0.0)
    play_match(db, a, b, "bo1", "random", seed=1, policy0=pol, policy1=pol)
    assert (a.main, a.sideboard) == before


def test_game_records_say_which_cards_were_played():
    a, b = decks(2, 10)
    r = play_match(get_db(), a, b, "bo1", "greedy", seed=2)
    rec = r.records[0]
    assert set(rec["played_a"]) <= set(rec["a"]) | {l for l in a.legends}
    assert rec["winner"] in (0, 1, None)


# ------------------------------------------------------------------------- optimiser
def small_config(tmp_path, **kw):
    base = dict(data_dir=str(get_db().image_dir.parent), fmt="bo3", agent="random", population=4, offspring=4,
                generations=3, gauntlet=3, matches=1, holdout=3, holdout_matches=1, holdout_every=1, workers=1,
                seed=3, out=str(tmp_path / "o"))
    base.update(kw)
    return Config(**base)


def test_optimiser_runs_keeps_legal_decks_and_writes_its_logs(tmp_path):
    cfg = small_config(tmp_path)
    res = Optimiser(cfg).run(progress=False)
    out = tmp_path / "o"
    for f in ("best_deck.json", "checkpoint.json", "history.csv", "report.md", "gen_001.json", "gen_003.json"):
        assert (out / f).exists(), f
    from ctcg.cards.deckio import deck_from_dict
    best = deck_from_dict(res["best_deck"])
    assert validate_deck(best, get_db()) == []
    assert 0.0 <= res["holdout_winrate"] <= 1.0
    gen = json.loads((out / "gen_002.json").read_text())
    assert len(gen["population"]) == 4 and gen["best_deck"] and gen["children"] == 4
    assert all(validate_deck(deck_from_dict(p), get_db()) == [] for p in gen["population"])


def test_optimiser_can_resume_from_a_checkpoint(tmp_path):
    Optimiser(small_config(tmp_path, generations=2)).run(progress=False)
    opt = Optimiser(small_config(tmp_path, generations=4, resume=True))
    opt.run(progress=False)
    assert opt.generation == 4 and len(opt.history) == 4


def test_gauntlet_mixes_champions_benchmarks_and_fresh_decks_and_holdout_is_separate(tmp_path):
    bench = decks(1, 99)
    cfg = small_config(tmp_path, benchmark_decks=bench, hof=2, gauntlet=5)
    opt = Optimiser(cfg)
    opt.hof = decks(3, 50)
    g = opt.gauntlet(2)
    assert len(g) == 5 and key(g[0]) == key(bench[0]) and key(g[1]) == key(opt.hof[-2])
    assert not {key(d) for d in g} & {key(d) for d in opt.holdout}
    assert opt.gauntlet(2) == opt.gauntlet(2) or [key(x) for x in opt.gauntlet(2)] == [key(x) for x in opt.gauntlet(2)]
    assert [key(x) for x in opt.gauntlet(2)] != [key(x) for x in opt.gauntlet(3)]


def test_seed_decks_are_used_and_illegal_ones_are_ignored(tmp_path):
    good = decks(1, 11)[0]
    bad = decks(1, 12)[0]
    bad.main[next(iter(bad.main))] = 9                      # more than 3 copies
    opt = Optimiser(small_config(tmp_path, seed_decks=[good, bad]))
    opt._init_population()
    assert key(opt.population[0]) == key(good) and len(opt.population) == 4
    assert all(validate_deck(d, get_db()) == [] for d in opt.population)


# ------------------------------------------------------------------ Tournament Rule 3.4.4
def test_rule_3_4_4_validator_accepts_swaps_and_rejects_everything_else():
    from ctcg.cards import sideboarding_problems
    from ctcg.optim.genome import copy_deck
    orig = decks(1, 20)[0]
    m, s = next(iter(orig.main)), next(c for c in orig.sideboard if c != next(iter(orig.main)))
    swap = copy_deck(orig)
    swap.main[m] -= 1; swap.sideboard[m] = swap.sideboard.get(m, 0) + 1
    swap.sideboard[s] -= 1; swap.main[s] = swap.main.get(s, 0) + 1
    swap.main = {k: v for k, v in swap.main.items() if v}; swap.sideboard = {k: v for k, v in swap.sideboard.items() if v}
    assert sideboarding_problems(orig, swap) == []
    assert sideboarding_problems(orig, orig) == []

    cheat = copy_deck(orig); cheat.main["A Card From Nowhere"] = 1
    assert any("registered deck" in p for p in sideboarding_problems(orig, cheat))
    legend = copy_deck(orig); legend.legends[0] = "Someone Else"
    assert any("Legends" in p for p in sideboarding_problems(orig, legend))
    small = copy_deck(orig); small.main[m] -= 1; small.sideboard[m] = small.sideboard.get(m, 0) + 1   # 39 main, 8 side
    probs = sideboarding_problems(orig, small)
    assert any("at least 40" in p for p in probs) and any("at most 7" in p for p in probs)
    big = copy_deck(orig)                                    # 41 main / 6 side is fine; 51 main is not
    big.main = dict(orig.main); big.sideboard = dict(orig.sideboard)
    for _ in range(11):
        name = next(iter(big.sideboard)); big.sideboard[name] -= 1
        big.main[name] = big.main.get(name, 0) + 1
        big.sideboard = {k: v for k, v in big.sideboard.items() if v}
        if not big.sideboard:
            break
    assert sum(big.main.values()) <= 47 and sideboarding_problems(orig, big) == []


def test_no_table_can_make_the_planner_break_rule_3_4_4():
    """No score table can make EITHER score policy break Rule 3.4.4 (Step 5: rescoped to
    cover the competitive `TableSideboard` and the named fast inner-loop `FastSideboard`)."""
    from ctcg.cards import sideboarding_problems
    db = get_db()
    rng = random.Random(8)
    deck = decks(1, 21)[0]
    cards = list(deck.main) + list(deck.sideboard)
    for trial in range(25):
        t = MatchupTable(prior=1)
        for _ in range(60):                                    # a random, opinionated table
            c = rng.choice(cards)
            t.add_game({"a": (c,), "la": (), "b": (), "lb": ("Opp",), "winner": rng.choice([0, 1])})
        for min_gain in (0.0, 0.01, 0.05):
            for pol in (TableSideboard(t, min_gain=min_gain), FastSideboard(t, min_gain=min_gain)):
                new = pol.plan(db, deck, ["Opp"])
                assert sideboarding_problems(deck, new) == []


def test_planner_may_add_or_cut_cards_when_the_signal_is_strong():
    """A strong table signal lets BOTH score policies add or cut a card (Step 5: rescoped
    to cover the competitive `TableSideboard` and the named fast inner-loop `FastSideboard`)."""
    db = get_db()
    deck = decks(1, 22)[0]
    s_card = next(iter(deck.sideboard))
    t = MatchupTable(prior=1)
    for _ in range(60):
        t.add_game({"a": (s_card,), "la": (), "b": (), "lb": ("Opp",), "winner": 0})
        t.add_game({"a": ("Filler",), "la": (), "b": (), "lb": ("Opp",), "winner": 1})
    for pol in (TableSideboard(t, min_gain=0.01, max_moves=1), FastSideboard(t, min_gain=0.01, max_moves=1)):
        new = pol.plan(db, deck, ["Opp"])
        assert sum(new.main.values()) in (40, 41)                     # a swap or an extra card, both legal
    # cutting: a clearly bad main-deck card goes to a sideboard that has room
    from ctcg.optim.genome import copy_deck
    roomy = copy_deck(deck)
    last = list(roomy.sideboard)[-1]
    roomy.sideboard[last] -= 1
    if not roomy.sideboard[last]:
        del roomy.sideboard[last]
    roomy.main[last] = roomy.main.get(last, 0) + 1                 # 41 main / 6 side
    bad = next(iter(roomy.main))
    t2 = MatchupTable(prior=1)
    for _ in range(60):
        t2.add_game({"a": (bad,), "la": (), "b": (), "lb": ("Opp",), "winner": 1})
        t2.add_game({"a": ("Filler",), "la": (), "b": (), "lb": ("Opp",), "winner": 0})
    from ctcg.cards import sideboarding_problems
    for pol in (TableSideboard(t2, min_gain=0.01, max_moves=1), FastSideboard(t2, min_gain=0.01, max_moves=1)):
        cut = pol.plan(db, roomy, ["Opp"])
        assert cut.main.get(bad, 0) < roomy.main[bad]                # the bad card came out (swap or cut)
        assert sideboarding_problems(roomy, cut) == []


def test_a_match_refuses_an_illegal_sideboard():
    from ctcg.sim.match import IllegalSideboarding
    from ctcg.optim.genome import copy_deck

    class Cheater:
        def plan(self, db, deck, opp_legends):
            d = copy_deck(deck)
            d.main["Free Extra Card"] = 1
            return d
    a, b = decks(2, 23)
    with pytest.raises(IllegalSideboarding):
        play_match(get_db(), a, b, "bo1", "random", seed=1, policy0=Cheater())


# ------------------------------------------------------------ Tournament Rule 3.4.1
def test_default_policies_declare_pick_first():
    """NoSideboard and TableSideboard both declare pick_first (no silent fallback)."""
    from ctcg.optim.matchup import NoSideboard, TableSideboard
    assert hasattr(NoSideboard, "pick_first")
    assert hasattr(TableSideboard, "pick_first")
    assert NoSideboard().pick_first(1, 0, 1) == 0
    assert NoSideboard().pick_first(2, 1, 1) == 0
    t = MatchupTable(prior=1)
    assert TableSideboard(t).pick_first(1, 0, 1) == 0


def test_nosideboard_pick_first_controls_g2_starter():
    """NoSideboard.pick_first -> 0 means the G1 loser starts G2."""
    a, b = decks(2, 24)
    p0, p1 = NoSideboard(), NoSideboard()
    for seed in range(20):
        r = play_match(get_db(), a, b, "bo3", "random", seed=seed, policy0=p0, policy1=p1)
        if len(r.records) >= 2:
            break
    else:
        pytest.fail("no match reached game 2")
    g1_winner = r.records[0]["winner"]
    if g1_winner is None:
        return
    loser = 1 - g1_winner
    assert r.records[1]["first"] == loser, (
        f"G1 winner={g1_winner}, loser={loser}, but G2 first={r.records[1]['first']}")


def test_policy_without_pick_first_falls_back_to_loser_starts():
    """A policy without pick_first falls back to 'loser goes first' (historical default)."""
    a, b = decks(2, 25)

    class Bare:
        """A minimal policy with no pick_first attribute."""
        def plan(self, db, deck, opp_legends):
            return deck

    for seed in range(20):
        r = play_match(get_db(), a, b, "bo3", "random", seed=seed,
                       policy0=Bare(), policy1=Bare())
        if len(r.records) >= 2:
            break
    else:
        pytest.fail("no match reached game 2")
    g1_winner = r.records[0]["winner"]
    if g1_winner is None:
        return
    loser = 1 - g1_winner
    assert r.records[1]["first"] == loser


# ------------------------------------------------------------------------------ paired report (1B)
def test_paired_report_is_bounded_deterministic_and_labeled():
    from ctcg.optim import paired_report as pr

    db = get_db()

    # Bounded, documented sampling set.
    assert pr.PAIRINGS == 6
    assert pr.MATCHES_PER_PAIRING == 4
    assert pr.TOTAL_ROUNDS == pr.PAIRINGS * pr.MATCHES_PER_PAIRING == 24
    assert pr.BASE_SEED > 0
    assert pr.BOOTSTRAP_ITERATIONS >= 1000

    # Label is explicitly a sampled evaluation, not a population/tournament-wide claim.
    assert "sampled evaluation" in pr._LABEL.lower()
    assert "not a population" in pr._LABEL.lower()

    # Deterministic: the same DB yields an identical report.
    a = pr.run_paired_report(db)
    b = pr.run_paired_report(db)
    assert a == b

    # Shape.
    assert set(a) == {
        "label", "method", "pairings", "matches_per_pairing", "total_rounds",
        "base_seed", "bootstrap_iterations", "lift_mean", "ci95", "per_pairing",
    }
    assert a["total_rounds"] == pr.TOTAL_ROUNDS
    assert isinstance(a["lift_mean"], float)
    assert len(a["ci95"]) == 2
    assert a["ci95"][0] <= a["ci95"][1]
    assert a["label"] == pr._LABEL
    assert len(a["per_pairing"]) == pr.PAIRINGS
    for pp in a["per_pairing"]:
        assert pp["rounds"] == pr.MATCHES_PER_PAIRING
        assert isinstance(pp["lift_mean"], float)
        assert len(pp["ci"]) == 2 and pp["ci"][0] <= pp["ci"][1]


def test_paired_report_lands_in_optimiser_finish_output(tmp_path):
    cfg = small_config(tmp_path, generations=1)
    o = Optimiser(cfg)
    o._init_population()
    o.step()
    rep = o.finish()
    assert "sideboard_paired_report" in rep
    from ctcg.optim import paired_report as pr
    assert rep["sideboard_paired_report"]["label"] == pr._LABEL
    assert rep["sideboard_paired_report"]["total_rounds"] == pr.TOTAL_ROUNDS


# ------------------------------------------------------------------------------ Stage 2: ScriptedRng (v59 §9, verbatim)
class ScriptedRngExhaustedError(RuntimeError):
    """Raised when a scripted queue is exhausted. A silent default would mask a bug where the code
    under test consumes more RNG than the test anticipated; failing loudly is the safe behaviour."""
    def __init__(self, method: str, calls: int):
        super().__init__(
            f"ScriptedRng.{method} exhausted after {calls} scripted value(s); "
            f"add more scripted values or the code under test is consuming unexpected RNG.")


class ScriptedRngUnsupportedMethodError(RuntimeError):
    """Raised when a constrained code path calls an RNG method that ScriptedRng does not support
    (shuffle, or weighted choices). Distinct from ScriptedRngExhaustedError: the method exists in
    the random.Random API but is intentionally unsupported in the constrained test path."""
    def __init__(self, method: str, detail: str = ""):
        super().__init__(
            f"ScriptedRng.{method} is not supported in the constrained test path. {detail}".strip())

class ScriptedRng:
    """Deterministic RNG test double with per-method scripted queues, strict validation, and
    fail-loud exhaustion. Injected into the constrained code paths under test."""

    def __init__(self,
                 randint=None, choice=None, sample=None,
                 random=None, choices=None, randrange=None):
        # Each queue is a list; pop(0) returns the next scripted value.
        self._q = {
            "randint":   list(randint   or []),
            "choice":    list(choice    or []),
            "sample":    list(sample    or []),
            "random":    list(random    or []),
            "choices":   list(choices   or []),
            "randrange": list(randrange or []),
        }
        # v40: separate attempted-call and consumed-value counters for unambiguous
        # exhaustion accounting. _calls[method] = number of times _next was invoked for
        # this method (attempted). _consumed[method] = number of values successfully
        # popped from the queue (consumed).
        self._calls = {k: 0 for k in self._q}
        self._consumed = {k: 0 for k in self._q}

    def _next(self, method: str, expected):
        q = self._q[method]
        self._calls[method] += 1          # attempted
        if not q:
            raise ScriptedRngExhaustedError(method, self._calls[method])
        value = q.pop(0)
        self._consumed[method] += 1       # consumed
        if not expected(value):
            raise ValueError(f"ScriptedRng.{method}: scripted value {value!r} failed validation")
        return value

    def randint(self, a, b):
        # v40: reject booleans (bool is a subclass of int; True/False would otherwise pass
        # isinstance(v, int) and corrupt the randint contract).
        if isinstance(a, bool) or isinstance(b, bool):
            raise TypeError(f"ScriptedRng.randint: bounds a={a!r} b={b!r} must be int, not bool")
        # v47: validate bounds before consuming a scripted value.
        if not isinstance(a, int) or not isinstance(b, int):
            raise TypeError(f"ScriptedRng.randint: bounds a={a!r} b={b!r} must be int")
        if a > b:
            raise ValueError(f"ScriptedRng.randint: a={a} must be <= b={b} (empty range)")
        return self._next("randint", lambda v: isinstance(v, int) and not isinstance(v, bool) and a <= v <= b)

    def choice(self, seq):
        seq = list(seq)
        # v47: validate seq before consuming a scripted value.
        if not seq:
            raise ValueError("ScriptedRng.choice: seq must be non-empty")
        return self._next("choice", lambda v: v in seq)

    def sample(self, seq, k):
        seq = list(seq)
        # v47: validate k before consuming a scripted value. k must be int (not bool),
        # non-negative, and <= len(seq); otherwise the scripted value would be impossible
        # to validate and the error message would be confusing.
        if isinstance(k, bool) or not isinstance(k, int):
            raise TypeError(f"ScriptedRng.sample: k={k!r} must be int, not bool or another type")
        if k < 0:
            raise ValueError(f"ScriptedRng.sample: k={k} must be non-negative")
        if k > len(seq):
            raise ValueError(f"ScriptedRng.sample: k={k} exceeds len(seq)={len(seq)}")
        def ok(v):
            if not (isinstance(v, (list, tuple)) and len(v) == k and all(x in seq for x in v)):
                return False
            # v39: deduplicate by value equality, not id() (id() is unreliable for small ints,
            # strings, and other interned/immutable objects; value equality is the correct check).
            try:
                return len(set(v)) == len(v)
            except TypeError:
                # Unhashable elements: fall back to O(k^2) pairwise comparison.
                for i in range(len(v)):
                    for j in range(i + 1, len(v)):
                        if v[i] == v[j]:
                            return False
                return True
        return list(self._next("sample", ok))

    def random(self):
        return self._next("random", lambda v: isinstance(v, float) and 0.0 <= v < 1.0)

    def choices(self, pop, weights=None, k=1):
        pop = list(pop)
        # v40: reject boolean k (bool is a subclass of int; True/False would otherwise pass
        # isinstance(k, int) and corrupt the choices contract).
        if isinstance(k, bool):
            raise TypeError(f"ScriptedRng.choices: k={k!r} must be int, not bool")
        # v48 (F4): validate k type and non-negativity before consuming a scripted value.
        # choices() samples WITH replacement, so k may EXCEED len(pop); the only lower bound
        # is k >= 0. (v47 incorrectly added a k <= len(pop) check — removed in v48.)
        if not isinstance(k, int):
            raise TypeError(f"ScriptedRng.choices: k={k!r} must be int")
        if k < 0:
            raise ValueError(f"ScriptedRng.choices: k={k} must be non-negative")
        # v39: distinguish weighted-unsupported from exhausted.
        if weights is not None:
            raise ScriptedRngUnsupportedMethodError(
                "choices", "weighted choices are not supported in the constrained test path; "
                          "the constrained path must not use weighted sampling")
        def ok(v):
            return isinstance(v, (list, tuple)) and len(v) == k and all(x in pop for x in v)
        return list(self._next("choices", ok))

    def randrange(self, n):
        # v40: reject booleans (bool is a subclass of int; True/False would otherwise pass
        # isinstance(v, int) and corrupt the randrange contract).
        if isinstance(n, bool):
            raise TypeError(f"ScriptedRng.randrange: bound n={n!r} must be int, not bool")
        # v47: validate bound before consuming a scripted value.
        if not isinstance(n, int):
            raise TypeError(f"ScriptedRng.randrange: bound n={n!r} must be int")
        if n <= 0:
            raise ValueError(f"ScriptedRng.randrange: n={n} must be positive (empty range)")
        return self._next("randrange", lambda v: isinstance(v, int) and not isinstance(v, bool) and 0 <= v < n)

    # API completeness (not used by constrained paths); fail-loud if a constrained path reaches it.
    def shuffle(self, x):
        # v39: raise ScriptedRngUnsupportedMethodError (not ScriptedRngExhaustedError).
        # shuffle() is a valid random.Random method; it is not "exhausted" — it is unsupported.
        raise ScriptedRngUnsupportedMethodError(
            "shuffle", "constrained paths must not call rng.shuffle()")

    def seed(self, value=None):
        pass  # no-op: determinism comes from the scripted queues, not a seed


# ============================================================================
# v59 §10.2 chunk 1 — rows 1-8 (8 functions / 9 cases)
# ============================================================================
VCE = "V - Corporate Exile"
HANAKO = "Hanako Arasaka - Daughter of the Emperor"
GORO = "Goro Takemura - Hands Unclean"
ALT = "Alt Cunningham - Soulkiller Architect"
EVELYN = "Evelyn Parker - Beautiful Enigma"


# -- row 1 ------------------------------------------------------------------
def test_random_free_legends_deduplicates_by_name(tmp_path):
    db = get_db()
    # Guard against a vacuous test: the pool genuinely contains a collision group.
    assert len([lg for lg in db.legends if lg.name == "V"]) >= 2
    opt = Optimiser(small_config(tmp_path, mandatory_legends=[HANAKO]))
    assert len(opt.mandatory) == 1
    for seed in range(25):
        opt.rng = random.Random(seed)
        res = opt._random_free_legends()
        assert res is not None and len(res) == 3
        names = {db.get(n).name for n in res}
        assert len(names) == 3                    # 3 distinct Card.name despite collision groups
        assert "Hanako Arasaka" in names          # the mandatory Legend is always present


# -- row 2 ------------------------------------------------------------------
def test_mandatory_identity_rejects_same_name_different_row(tmp_path):
    db = get_db()
    opt = Optimiser(small_config(tmp_path, mandatory_legends=[VCE]))
    streetkid = random_deck(db, random.Random(1), 40, 7, legends=["V - Streetkid", HANAKO, GORO])
    assert validate_deck(streetkid, db) == []
    assert opt._deck_mandatory_ok(streetkid) is False   # same Card.name "V", different row: reject
    corporate = random_deck(db, random.Random(2), 40, 7, legends=[VCE, HANAKO, GORO])
    assert validate_deck(corporate, db) == []
    assert opt._deck_mandatory_ok(corporate) is True    # exact full_name identity: accept


# -- row 3 ------------------------------------------------------------------
def test_mutation_constrained_uses_randint_1_2():
    db = get_db()
    d = random_deck(db, random.Random(2), 40, 7, legends=[VCE, HANAKO, GORO])
    assert d.main.get("Corporate Surveillance") == 1          # fixture precondition (single-op budget)
    new_name = "Corpo Security"
    assert d.main.get(new_name, 0) + d.sideboard.get(new_name, 0) < 3    # _random_card pick gate
    new_card = db.get(new_name)
    assert new_card is not None
    # The ScriptedRng queue is sized for EXACTLY ONE operation: a second op would exhaust it.
    rng = ScriptedRng(randint=[1], choice=["body", "swap_main", "Corporate Surveillance", new_card])
    child = mutate_constrained(d, db, rng, [VCE])
    assert rng._consumed["randint"] == 1                     # randint(1, 2) called once -> op count 1, not 3
    assert child.legends == d.legends                        # mandatory Legends never touched
    assert sum(child.main.values()) == 40 and sum(child.sideboard.values()) == 7
    assert child.main.get("Corporate Surveillance", 0) == 0
    assert child.main.get(new_name, 0) == 1                  # exactly one op applied: the scripted swap
    assert validate_deck(child, db) == []
    assert key(child) != key(d)


# -- row 4 ------------------------------------------------------------------
def test_mutation_constrained_legend_rotation_in_budget():
    db = get_db()
    d = random_deck(db, random.Random(1), 40, 7, legends=[VCE, ALT, EVELYN])
    # Rotation queue sized for EXACTLY ONE op (rotation is one of the <= 2 ops, not a 3rd):
    # op="free_legend", free slot index 1 (replaces ALT), replacement = HANAKO.
    rng = ScriptedRng(randint=[1], choice=["free_legend", 1, HANAKO])
    child = mutate_constrained(d, db, rng, [VCE])
    assert rng._consumed["randint"] == 1
    assert child.legends == [VCE, HANAKO, EVELYN]
    assert sum(child.main.values()) == 40 and sum(child.sideboard.values()) == 7
    assert validate_deck(child, db) == []                    # zero-removal rotation: body stays legal


# -- rows 5-6 (shared helper) -----------------------------------------------
def _two_subprocess_outputs(script: str, root: pathlib.Path) -> list[bytes]:
    env = os.environ.copy()
    env["PYTHONHASHSEED"] = "0"
    env["PYTHONPATH"] = str(root / "src") + os.pathsep + env.get("PYTHONPATH", "")
    outs = []
    for _ in range(2):
        r = subprocess.run([sys.executable, "-c", script], capture_output=True, env=env, cwd=str(root))
        assert r.returncode == 0, r.stderr.decode(errors="replace")
        outs.append(r.stdout)
    return outs


def test_mutate_constrained_deterministic_across_processes():
    root = pathlib.Path(__file__).resolve().parents[1]
    script = "\n".join([
        "import random, sys",
        "from ctcg.cards import load_cards",
        "from ctcg.cards.deckgen import random_deck",
        "from ctcg.optim.genome import key",
        "from ctcg.optim.optimiser import mutate_constrained",
        f"db = load_cards({str(root / 'data')!r})",
        f'legends = ["{VCE}", "{HANAKO}", "{GORO}"]',
        "d = random_deck(db, random.Random(2), 40, 7, legends=legends)",
        f'child = mutate_constrained(d, db, random.Random(123), ["{VCE}"])',
        "sys.stdout.write(repr(key(child)))",
    ])
    a, b = _two_subprocess_outputs(script, root)
    assert a and a == b                                      # non-empty; byte-for-byte identical key()


def test_crossover_constrained_deterministic_across_processes():
    root = pathlib.Path(__file__).resolve().parents[1]
    script = "\n".join([
        "import random, sys",
        "from ctcg.cards import load_cards",
        "from ctcg.cards.deckgen import random_deck",
        "from ctcg.optim.genome import key",
        "from ctcg.optim.optimiser import crossover_constrained",
        f"db = load_cards({str(root / 'data')!r})",
        f'legA = ["{VCE}", "{HANAKO}", "{GORO}"]',
        f'legB = ["{VCE}", "{ALT}", "{EVELYN}"]',
        "a = random_deck(db, random.Random(2), 40, 7, legends=legA)",
        "b = random_deck(db, random.Random(3), 40, 7, legends=legB)",
        f'child = crossover_constrained(a, b, db, random.Random(42), ["{VCE}"])',
        "sys.stdout.write(repr(key(child)))",
    ])
    a, b = _two_subprocess_outputs(script, root)
    assert a and a == b


# -- row 7 ------------------------------------------------------------------
def test_seed_dedup_and_capping(tmp_path):
    db = get_db()
    triples = [[VCE, HANAKO, GORO], [VCE, HANAKO, ALT], [VCE, EVELYN, GORO], [VCE, EVELYN, ALT]]
    d1, d2, d3, d4 = (random_deck(db, random.Random(1), 40, 7, legends=t) for t in triples)
    assert len({key(d1), key(d2), key(d3), key(d4)}) == 4   # fixture: 4 distinct decks
    # 5 seeds (d1 duplicated) against a population cap of 3: accept d1, d2, d3;
    # reject the d1 duplicate; the cap is reached before d4 is even considered.
    opt = Optimiser(small_config(tmp_path, population=3, mandatory_legends=[VCE],
                                 seed_decks=[d1, d1, d2, d3, d4]))
    opt._init_population_constrained()
    pop = opt.population
    assert len(pop) == 3                                     # capped at cfg.population
    ks = [key(d) for d in pop]
    assert len(set(ks)) == 3                                 # deduplicated by key()
    assert ks.count(key(d1)) == 1                            # duplicate seed rejected exactly once
    assert key(d4) not in set(ks)                            # cap reached before d4
    assert all(validate_deck(d, db) == [] for d in pop)


# -- row 8 ------------------------------------------------------------------
def _synth_card(name, ctype, ram_value=None, ram_colour=None):
    return Card(card_id=name.lower().replace(" ", "_"), full_name=name,
                name=name.split(" - ")[0] if " - " in name else name,
                subtitle="x" if " - " in name else "", card_type=ctype, image_id="", image_file="",
                cost=1, ram_value=ram_value, ram_colour=ram_colour, power=1, traits=(), keywords=(),
                rules_text="", sell_tag=False)


def _synth_db(cards):
    return CardDB(cards={c.card_id: c for c in cards},
                  by_full_name={c.full_name.lower(): c for c in cards})


def _r27_legends(red_limit):
    """Three distinct-name synthetic Legends; only the first carries RAM (RED limit)."""
    return [_synth_card("Lego One - Prime", CardType.LEGEND, red_limit, Colour.RED),
            _synth_card("Lego Two - Prime", CardType.LEGEND, None, None),
            _synth_card("Lego Three - Prime", CardType.LEGEND, None, None)]


def _r27_body(name, ram):
    return _synth_card(name, CardType.UNIT, ram, Colour.RED)


@pytest.mark.parametrize("case", ["infeasible", "budget_exhausted"])
def test_init_infeasible_vs_budget_exhausted(tmp_path, case):
    db = get_db()
    opt = Optimiser(small_config(tmp_path, population=4, mandatory_legends=[VCE],
                                 max_init_attempts=5))
    if case == "infeasible":
        # All three Legends carry no RAM limits -> zero RAM limits -> empty legal pool ->
        # every mandatory-Legend combination is structurally infeasible.
        v = _synth_card("V - Corporate Exile", CardType.LEGEND, None, None)
        g = _synth_card("Goro Takemura - X", CardType.LEGEND, None, None)
        h = _synth_card("Hanako Arasaka - X", CardType.LEGEND, None, None)
        opt.db = _synth_db([v, g, h])
        opt.rng = ScriptedRng(sample=[[g, h]] * 5)
        with pytest.raises(InfeasibleDeckError) as exc:
            opt._init_population_constrained()
        assert exc.value.reason == "infeasible"
        assert exc.value.details == {"requested": 4, "accepted": 0, "generated": 0,
                                     "duplicate_rejections": 0, "infeasible_combinations": 5,
                                     "attempts": 5, "free_slot_count": 2}
        assert opt.population == []
    else:
        # One mandatory Legend + 47 distinct body cards; the 47-card choice cycle makes
        # EVERY attempt generate the SAME deck -> 1 accepted, 4 duplicate rejections,
        # budget exhausted with at least one legal deck generated.
        mand = _synth_card("V - Corporate Exile", CardType.LEGEND, 20, Colour.RED)
        g2 = _synth_card("Goro Takemura - X", CardType.LEGEND, 1, Colour.RED)
        h2 = _synth_card("Hanako Arasaka - X", CardType.LEGEND, 1, Colour.RED)
        body = [_synth_card(f"C{i:02d}", CardType.UNIT, 1, Colour.RED) for i in range(47)]
        opt.db = _synth_db([mand, g2, h2] + body)
        opt.rng = ScriptedRng(sample=[[g2, h2]] * 5, choice=[body[i % 47] for i in range(5 * 47)])
        with pytest.raises(InfeasibleDeckError) as exc:
            opt._init_population_constrained()
        assert exc.value.reason == "budget_exhausted"
        assert exc.value.details == {"requested": 4, "accepted": 1, "generated": 5,
                                     "duplicate_rejections": 4, "infeasible_combinations": 0,
                                     "attempts": 5, "free_slot_count": 2}
        assert len(opt.population) == 1
        assert validate_deck(opt.population[0], opt.db) == []    # the accepted deck is legal


# ============================================================================
# v59 §10.2 chunk 2 — rows 9-23 (15 functions / 17 collected cases:
# 6 harness-verify functions + 9 checkpoint functions of which one ×3)
# ============================================================================
import hashlib

import baseline_harness
from ctcg.cards.deckio import deck_to_dict
from ctcg.optim import CheckpointIdentityError

MAND = [VCE]                                  # the mandatory full_name set for this chunk's fixtures
VALID_TRIPLE = [VCE, HANAKO, GORO]


def _mand_db_deck(seed=7):
    """A legal deck carrying the mandatory set (deterministic)."""
    d = random_deck(get_db(), random.Random(seed), 40, 7, legends=VALID_TRIPLE)
    assert validate_deck(d, get_db()) == []
    return d


def _write_ck(out_dir, ck):
    """Write a hand-built checkpoint JSON (creating the out dir; _load only reads it)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "checkpoint.json").write_text(json.dumps(ck), encoding="utf-8")


def _gen_row():
    return {"generation": 1, "best": 0.5, "mean": 0.5, "holdout": None, "children": 0,
            "children_beating_parent": 0, "gauntlet": 0, "matchup_games": 0, "seconds": 0.0}


def _checkpoint(pop, hof=None, initial=None):
    """A well-formed 7-key checkpoint dict (the pre-constraint shape, optimiser.py:782-788)."""
    return {"generation": 1,
            "population": [deck_to_dict(d) for d in pop],
            "fitness": [0.5] * len(pop),
            "hof": [deck_to_dict(d) for d in (hof or [])],
            "table": MatchupTable().to_dict(),
            "history": [],
            "initial": [deck_to_dict(d) for d in (initial or [])]}


# -- row 9 ------------------------------------------------------------------
def test_harness_stage3_full_collection_verify(tmp_path):
    db = get_db()
    opt = Optimiser(small_config(tmp_path, mandatory_legends=MAND))
    pop = [random_deck(db, random.Random(10 + i), 40, 7, legends=VALID_TRIPLE) for i in range(3)]
    hof = [random_deck(db, random.Random(20), 40, 7, legends=VALID_TRIPLE)]
    initial = [random_deck(db, random.Random(30), 40, 7, legends=VALID_TRIPLE)]
    best = pop[1]
    opt.population, opt.hof, opt.initial = pop, hof, initial
    # Stage 3 verifies the ENTIRE collection (population + HOF + best + initial), not just best:
    decks = [deck_to_dict(d) for d in list(opt.population) + list(opt.hof) + [best] + list(opt.initial)]
    assert len(decks) == len(pop) + len(hof) + 1 + len(initial)
    failures = baseline_harness._verify_constrained_collection(decks, opt.mandatory, db)
    assert failures == []                             # every deck in all four collections verified
    assert sorted(opt.mandatory) == MAND


# -- row 10 -----------------------------------------------------------------
def test_verify_rejects_invalid_deck_in_population():
    deck = deck_to_dict(_mand_db_deck())
    deck["main"]["Not A Real Card (unknown to the DB)"] = 1     # unknown card in main
    failures = baseline_harness._verify_constrained_collection([deck], MAND, get_db())
    assert failures
    assert any("deck[0]" in f for f in failures)               # names the deck index
    assert any("validate_deck" in f for f in failures)         # surfaced as a structural failure


# -- row 11 -----------------------------------------------------------------
def test_verify_rejects_invalid_deck_in_hof():
    deck = deck_to_dict(_mand_db_deck())
    deck["legends"] = [VCE, HANAKO]                            # an HOF deck with only 2 Legends
    failures = baseline_harness._verify_constrained_collection([deck], MAND, get_db())
    assert failures
    assert any("deck[0]" in f and "expected 3 distinct Card.name" in f for f in failures)


# -- row 12 -----------------------------------------------------------------
def test_verify_rejects_invalid_deck_in_initial():
    deck = deck_to_dict(_mand_db_deck())
    deck["main"][VCE] = deck["main"].get(VCE, 0) + 1           # a Legend inside main (illegal)
    failures = baseline_harness._verify_constrained_collection([deck], MAND, get_db())
    assert failures
    assert any("deck[0]" in f and "validate_deck" in f for f in failures)


# -- row 13 -----------------------------------------------------------------
def test_verify_rejects_structurally_legal_deck_missing_mandatory_legend():
    db = get_db()
    d = random_deck(db, random.Random(1), 40, 7, legends=[ALT, EVELYN, GORO])
    assert validate_deck(d, db) == []                          # fixture: structurally legal
    failures = baseline_harness._verify_constrained_collection([deck_to_dict(d)], MAND, db)
    assert failures
    assert any("deck[0]" in f and "missing mandatory Legends" in f for f in failures)


# -- row 14 -----------------------------------------------------------------
def test_verify_catches_unexpected_error_propagation():
    # main is the scalar 42: deckio.py's dict(d["main"]) raises TypeError ('int' object is not
    # iterable). The helper catches ONLY (ValueError, KeyError) — the TypeError propagates.
    with pytest.raises(TypeError):
        baseline_harness._verify_constrained_collection(
            [{"legends": VALID_TRIPLE, "main": 42, "sideboard": {}}], MAND, get_db())


# -- rows 15-23: §8.7 checkpoint suite (9 functions / 11 cases) --------------
def test_checkpoint_constrained_accept_when_legends_match(tmp_path):
    d1, d2 = _mand_db_deck(7), _mand_db_deck(8)
    opt = Optimiser(small_config(tmp_path, mandatory_legends=MAND))
    opt.population, opt.fitness, opt.hof, opt.initial = [d1, d2], [0.5, 0.4], [d1], [d2]
    opt._save_generation(1, _gen_row(), d1, None)
    ck = json.loads((tmp_path / "o" / "checkpoint.json").read_text(encoding="utf-8"))
    assert ck["legends"] == sorted(MAND)
    opt2 = Optimiser(small_config(tmp_path, mandatory_legends=MAND))
    opt2._load()                                    # must be ACCEPTED (no CheckpointIdentityError)
    assert opt2.generation == 1
    assert [key(d) for d in opt2.population] == [key(d1), key(d2)]
    assert [key(d) for d in opt2.hof] == [key(d1)]
    assert [key(d) for d in opt2.initial] == [key(d2)]
    db = get_db()
    for coll in (opt2.population, opt2.hof, opt2.initial):    # population+HOF+initial verified
        for d in coll:
            assert validate_deck(d, db) == []
            assert set(MAND) <= {db.get(l).full_name for l in d.legends}


def test_checkpoint_constrained_reject_missing_legends_key(tmp_path):
    ck = _checkpoint([_mand_db_deck()], initial=[_mand_db_deck()])
    assert "legends" not in ck                            # foreign/hand-built checkpoint
    _write_ck(tmp_path / "o", ck)
    opt = Optimiser(small_config(tmp_path, mandatory_legends=MAND))
    with pytest.raises(CheckpointIdentityError) as exc:
        opt._load()
    assert exc.value.reason == "missing_legends_key"
    assert exc.value.details == {"requested": sorted(MAND)}


def test_checkpoint_constrained_reject_wrong_legends(tmp_path):
    ck = _checkpoint([_mand_db_deck()], initial=[_mand_db_deck()])
    ck["legends"] = [HANAKO, GORO, ALT]                   # present, but != the mandatory set
    _write_ck(tmp_path / "o", ck)
    opt = Optimiser(small_config(tmp_path, mandatory_legends=MAND))
    with pytest.raises(CheckpointIdentityError) as exc:
        opt._load()
    assert exc.value.reason == "legends_mismatch"
    assert exc.value.details == {"requested": sorted(MAND), "saved": sorted([HANAKO, GORO, ALT])}


def test_checkpoint_unconstrained_reject_stray_legends_key(tmp_path):
    ck = _checkpoint([_mand_db_deck()], initial=[_mand_db_deck()])
    ck["legends"] = sorted(MAND)                          # stray key on an unconstrained checkpoint
    _write_ck(tmp_path / "o", ck)
    opt = Optimiser(small_config(tmp_path))               # mandatory_legends=None
    assert opt.mandatory is None
    with pytest.raises(CheckpointIdentityError) as exc:
        opt._load()
    assert exc.value.reason == "stray_legends_key"
    assert exc.value.details == {"saved": sorted(MAND)}


def test_checkpoint_unconstrained_accept_7_key_format(tmp_path):
    ck = _checkpoint([_mand_db_deck()], initial=[_mand_db_deck()])
    assert set(ck) == {"generation", "population", "fitness", "hof", "table", "history", "initial"}
    _write_ck(tmp_path / "o", ck)
    opt = Optimiser(small_config(tmp_path))               # unconstrained: the 7-key form is valid
    opt._load()
    assert len(opt.population) == 1 and key(opt.population[0]) == key(_mand_db_deck())
    assert len(opt.initial) == 1 and key(opt.initial[0]) == key(_mand_db_deck())


def test_checkpoint_verify_all_collections(tmp_path):
    d1, d2, d3 = _mand_db_deck(7), _mand_db_deck(8), _mand_db_deck(9)
    opt = Optimiser(small_config(tmp_path, mandatory_legends=MAND))
    opt.population, opt.fitness, opt.hof, opt.initial = [d1, d2], [0.5, 0.4], [d3], [d1]
    opt._save_generation(1, _gen_row(), d1, None)
    opt2 = Optimiser(small_config(tmp_path, mandatory_legends=MAND))
    calls = []
    real_verify = opt2._verify_checkpoint_deck
    def spy(deck, label, index):
        calls.append((label, index))
        return real_verify(deck, label, index)
    opt2._verify_checkpoint_deck = spy
    opt2._load()
    # population, HOF and initial are EACH verified per-deck — not just one collection:
    assert calls == [("population", 0), ("population", 1), ("hall-of-fame", 0), ("initial", 0)]
    db = get_db()
    for coll in (opt2.population, opt2.hof, opt2.initial):
        for d in coll:
            assert validate_deck(d, db) == []
            assert len({db.get(l).name for l in d.legends}) == 3
            assert set(MAND) <= {db.get(l).full_name for l in d.legends}


def test_checkpoint_save_generation_adds_legends_key_constrained(tmp_path):
    d = _mand_db_deck()
    opt = Optimiser(small_config(tmp_path, mandatory_legends=MAND))
    opt.population, opt.fitness, opt.hof, opt.initial = [d], [0.5], [], [d]
    opt._save_generation(0, _gen_row(), d, None)
    ck = json.loads((tmp_path / "o" / "checkpoint.json").read_text(encoding="utf-8"))
    assert len(ck) == 8                                    # the 7 base keys + the 8th 'legends' key
    assert sorted(ck) == ["fitness", "generation", "history", "hof", "initial",
                          "legends", "population", "table"]
    assert ck["legends"] == sorted(MAND)
    # contrast: an unconstrained save keeps the 7-key shape (no 'legends' key)
    opt_u = Optimiser(small_config(tmp_path, out=str(tmp_path / "u")))
    opt_u.population, opt_u.fitness, opt_u.hof, opt_u.initial = [d], [0.5], [], [d]
    opt_u._save_generation(0, _gen_row(), d, None)
    ck_u = json.loads((tmp_path / "u" / "checkpoint.json").read_text(encoding="utf-8"))
    assert "legends" not in ck_u and len(ck_u) == 7


@pytest.mark.parametrize("direction", ["missing_legends_key", "legends_mismatch", "stray_legends_key"])
def test_checkpoint_rejection_is_not_silent_canonicalisation(tmp_path, direction):
    ck = _checkpoint([_mand_db_deck()], initial=[_mand_db_deck()])
    if direction == "missing_legends_key":
        ck.pop("legends", None)
        expected = ("missing_legends_key", {"requested": sorted(MAND)})
        constrained = True
    elif direction == "legends_mismatch":
        ck["legends"] = [HANAKO, GORO, ALT]
        expected = ("legends_mismatch", {"requested": sorted(MAND), "saved": sorted([HANAKO, GORO, ALT])})
        constrained = True
    else:  # stray_legends_key
        ck["legends"] = sorted(MAND)
        expected = ("stray_legends_key", {"saved": sorted(MAND)})
        constrained = False
    _write_ck(tmp_path / "o", ck)
    before = hashlib.sha256((tmp_path / "o" / "checkpoint.json").read_bytes()).hexdigest()
    opt = Optimiser(small_config(tmp_path, mandatory_legends=MAND if constrained else None))
    with pytest.raises(CheckpointIdentityError) as exc:
        opt._load()
    assert exc.value.reason == expected[0]
    assert exc.value.details == expected[1]                # structured details per §8.8
    assert str(exc.value)                                  # a real message is attached
    # rejection, not canonicalisation: the on-disk checkpoint is byte-identical after the failed load
    after = hashlib.sha256((tmp_path / "o" / "checkpoint.json").read_bytes()).hexdigest()
    assert after == before


def test_checkpoint_constrained_reject_missing_initial_key(tmp_path):
    ck = _checkpoint([_mand_db_deck()], initial=[_mand_db_deck()])
    del ck["initial"]                                      # _save_generation always writes it; missing = foreign
    ck["legends"] = sorted(MAND)
    _write_ck(tmp_path / "o", ck)
    before = hashlib.sha256((tmp_path / "o" / "checkpoint.json").read_bytes()).hexdigest()
    opt = Optimiser(small_config(tmp_path, mandatory_legends=MAND))
    with pytest.raises(CheckpointIdentityError) as exc:
        opt._load()
    assert exc.value.reason == "missing_initial_key"
    assert exc.value.details["requested"] == sorted(MAND)
    assert str(exc.value)
    after = hashlib.sha256((tmp_path / "o" / "checkpoint.json").read_bytes()).hexdigest()
    assert after == before                                 # non-destructive: file untouched


# ------------------------------------------------------------------------------ step 5: sideboard planning
from ctcg.optim import SideboardBudgetError                 # noqa: E402
from ctcg.optim.sideboard_plan import (                     # noqa: E402
    TO_MAIN, TO_SIDE, Move, SideboardStatus, _enumerate_moves, _rank, apply_move)


def test_move_is_frozen_orderable():
    a, b = Move("Card A", TO_SIDE, 2), Move("Card A", TO_MAIN, 1)
    assert b < a and sorted([a, b, b]) == [b, b, a]         # (card, to, copies): "main" < "side"
    with pytest.raises(Exception):
        a.card = "Card B"                                    # frozen


def test_enumerate_moves_exhaustive_when_sideboard_full():
    d = decks(1, 42)[0]                                     # main 40, sideboard 7 (full)
    moves = _enumerate_moves(d)
    expected = []
    for card in sorted(d.sideboard):                         # side -> main, up to 3 copies each
        expected.extend(Move(card, TO_MAIN, n) for n in range(1, d.sideboard[card] + 1))
    assert moves == expected                                 # zero main -> side moves (sideboard full)


def test_enumerate_moves_room_bounded_both_ways():
    d = copy_deck(decks(1, 42)[0])
    card = sorted(d.sideboard)[0]
    d.main[card] = d.main.get(card, 0) + 1
    d.sideboard[card] -= 1
    assert sum(d.sideboard.values()) == 6                    # one slot of room to sideboard
    moves = _enumerate_moves(d)
    assert Move(card, TO_SIDE, 1) in moves
    assert Move(card, TO_SIDE, 2) not in moves               # bounded by free room
    assert moves == sorted(moves)                            # deterministic canonical order


def test_apply_move_preserves_totals_and_legality_and_input():
    d = decks(1, 7)[0]
    card = sorted(d.sideboard)[0]
    m = Move(card, TO_MAIN, 1)
    assert m in _enumerate_moves(d)
    before = (dict(d.main), dict(d.sideboard), sum(d.main.values()), sum(d.sideboard.values()))
    out = apply_move(d, m)
    assert out is not d
    assert (dict(d.main), dict(d.sideboard)) == (before[0], before[1])   # input unmutated
    assert sum(out.main.values()) == before[2] + 1
    assert sum(out.sideboard.values()) == before[3] - 1
    assert sum(out.main.values()) + sum(out.sideboard.values()) == before[2] + before[3]
    assert out.main[card] == d.main.get(card, 0) + 1
    assert out.sideboard.get(card, 0) == d.sideboard[card] - 1
    if out.sideboard.get(card, 0) == 0:
        assert card not in out.sideboard
    assert validate_deck(out, get_db()) == []


def test_apply_move_out_of_enumeration_is_rejected():
    d = decks(1, 7)[0]                                       # sideboard full
    card = sorted(d.main)[0]
    with pytest.raises(AssertionError, match="Rule 3.4.4"):
        apply_move(d, Move(card, TO_SIDE, 1))               # would overflow the sideboard


def test_sideboard_status_vocabulary():
    assert {s.value for s in SideboardStatus} == {"planned", "no_legal_swaps", "no_improvement"}


def test_sideboard_budget_error_carries_accounting():
    err = SideboardBudgetError("out of budget", games_played=18, budget=18, key="A|B|C")
    assert err.games_played == 18 and err.budget == 18
    assert err.details == {"key": "A|B|C"}


def _opinion_table():
    t = MatchupTable()
    t.add_game({"a": ["Good Card"], "la": ["L - A"], "b": ["Filler"], "lb": ["Z - V"], "winner": 0})
    t.add_game({"a": ["Bad Card"], "la": ["L - A"], "b": ["Filler"], "lb": ["Z - V"], "winner": 1})
    return t


def test_rank_orders_by_table_opinion():
    t = _opinion_table()
    assert t.score("Good Card", ["Z - V"]) > 0.0 > t.score("Bad Card", ["Z - V"])
    moves = [Move("Bad Card", TO_SIDE), Move("Neutral Card", TO_MAIN), Move("Good Card", TO_SIDE)]
    ranked = _rank(moves, t, ["Z - V"])
    assert ranked[0].card == "Good Card" and ranked[-1].card == "Bad Card"
    assert ranked == _rank(list(reversed(moves)), t, ["Z - V"])   # input order irrelevant


def test_rank_zero_prior_falls_back_to_canonical_order():
    t = MatchupTable.from_dict(None)                             # no data: no opinion
    moves = [Move("Zed", TO_MAIN), Move("Alpha", TO_SIDE, 2), Move("Alpha", TO_MAIN, 1)]
    assert _rank(moves, t, ["L - A"]) == sorted(moves)


# ------------------------------------------------------------------------------ step 5: reference suite
import json as _json                                          # noqa: E402
import hashlib as _hashlib                                    # noqa: E402

from ctcg.optim import ReferenceSuiteError                    # noqa: E402
from ctcg.optim.reference_suite import (                      # noqa: E402
    DEFAULT_POOL_DIR, ReferenceSuite, key_from_legends)

REPO = pathlib.Path(__file__).resolve().parent.parent
SUITE = REPO / "data" / "pools" / "eor2026_chicago" / "reference_suite_v1.json"
MANIFEST = REPO / "data" / "pools" / "eor2026_chicago" / "manifest.json"
POOL_DIR = REPO / "data" / "training_data" / "eor2026" / "chicago"


def _suite():
    return ReferenceSuite(REPO, POOL_DIR, get_db())


def test_reference_suite_shape_and_canonical_selection():
    data = _json.loads(SUITE.read_text(encoding="utf-8"))
    assert data["suite"] == "eor2026_chicago" and data["version"] == 1
    assert data["key_count"] == 18 and data["deck_count"] == 27
    assert len(data["keys"]) == 18 and sum(len(v["decks"]) for v in data["keys"].values()) == 27
    assert len(data["pinned_files"]) == 12
    # manifest is the source of truth: per-key canonical = lexicographically first filename
    man = _json.loads(MANIFEST.read_text(encoding="utf-8"))
    deck_keys = {"|".join(sorted(l["full_name"] for l in d["legends"])): d for d in man["decks"]}
    assert set(data["keys"]) == set(deck_keys)
    for key, v in data["keys"].items():
        matching = sorted(d["filename"] for d in man["decks"]
                          if "|".join(sorted(l["full_name"] for l in d["legends"])) == key)
        assert matching, key
        assert v["canonical"]["filename"] == matching[0]
        assert v["decks"][0]["filename"] == matching[0]
    # 27 decks over 18 keys: 14 singletons, 3 keys with 3 decks, 1 key (Jackie/Padre/V) with 4
    from collections import Counter
    assert Counter(len(v["decks"]) for v in data["keys"].values()) == Counter({1: 14, 3: 3, 4: 1})


def test_reference_suite_selected_every_key_is_legal():
    s = _suite()
    assert len(s.keys) == 18
    for key in s.keys:
        deck = s.selected(key)
        assert validate_deck(deck, get_db()) == []
        assert key_from_legends(deck.legends, get_db()) == key
        assert s.decks_for(key)[0]["filename"] == s.data["keys"][key]["canonical"]["filename"]


def test_reference_suite_pinned_files_actually_hashed():
    data = _json.loads(SUITE.read_text(encoding="utf-8"))
    for rel, want in data["pinned_files"].items():
        actual = _hashlib.sha256((REPO / rel).read_bytes()).hexdigest()
        assert actual == want, rel


def test_reference_suite_fail_closed_unknown_key():
    s = _suite()
    with pytest.raises(ReferenceSuiteError) as exc:
        s.selected("Nobody - Here|Nobody - There|Nobody - Else")
    assert "unknown reference key" in str(exc.value)
    assert len(exc.value.details["known_keys"]) == 18


def test_reference_suite_fail_closed_identity_change(tmp_path):
    data = _json.loads(SUITE.read_text(encoding="utf-8"))
    victim = sorted(data["pinned_files"])[0]
    data["pinned_files"][victim] = "0" * 64
    fake = tmp_path / "suite.json"
    fake.write_text(_json.dumps(data), encoding="utf-8")
    s = ReferenceSuite(REPO, POOL_DIR, get_db(), suite_path=fake)
    with pytest.raises(ReferenceSuiteError) as exc:
        s.verify_identity()
    assert exc.value.details["file"] == victim


def test_reference_suite_fail_closed_missing_pool_file(tmp_path):
    data = _json.loads(SUITE.read_text(encoding="utf-8"))
    key = sorted(data["keys"])[0]
    data["keys"][key]["canonical"]["sha256"] = "f" * 64     # file that does not exist
    fake = tmp_path / "suite.json"
    fake.write_text(_json.dumps(data), encoding="utf-8")
    s = ReferenceSuite(REPO, POOL_DIR, get_db(), suite_path=fake)
    with pytest.raises(ReferenceSuiteError, match="not present"):
        s.selected(key)


# ------------------------------------------------------------------------------ step 5: probe + planner
from ctcg.optim.sideboard_plan import (                  # noqa: E402
    SEED, CandidateResult, ProbeResult, SideboardPlanner, _probe_pts, _select)


def test_seed_formula_and_disjoint_bands():
    assert SEED(0, 0) == 9_000_000 and SEED(0, 1) == 9_000_001
    assert SEED(17, 1) == 10_700_001                      # last key, seat 1
    bands = [SEED(k, 0) for k in range(18)]
    assert all(bands[i + 1] - bands[i] == 100_000 for i in range(17))   # ordered, disjoint bands
    with pytest.raises(ValueError):
        SEED(18, 0)
    with pytest.raises(ValueError):
        SEED(0, 2)


def test_select_partial_exclusion_gate_and_ordering():
    a, b, c = Move("A", TO_SIDE), Move("B", TO_MAIN), Move("C", TO_SIDE)
    below = CandidateResult(move=a, gain=0.25, seat_gain=(0.25, 0.25), candidate_pts=(0.25, 0.25))
    at_gate_1 = CandidateResult(move=b, gain=0.5, seat_gain=(0.5, 0.5), candidate_pts=(0.5, 0.5))
    at_gate_2 = CandidateResult(move=c, gain=0.5, seat_gain=(1.0, 0.0), candidate_pts=(1.0, 0.0))
    # everything below the gate is dropped; the best of the rest wins:
    assert _select((below, at_gate_1, at_gate_2), gate=0.5).move == b   # gain desc, then move asc
    # the gate is inclusive (>= 0.5), and a lone candidate exactly at the gate is eligible:
    assert _select((below,), gate=0.5) is None
    assert _select((at_gate_2,), gate=0.5).move == c
    # no candidates at all -> None (the caller reports NO_IMPROVEMENT, never forces a move):
    assert _select((), gate=0.5) is None


def test_probe_pts_zero_candidate_path_played_baseline_only():
    db = get_db()
    deck = random_deck(db, random.Random(3), 40, 7)
    s = _suite()
    opp = s.selected(s.keys[0])
    probe = _probe_pts(db, 0, deck, opp, [])
    assert probe.games_played == 2 and probe.candidates == ()
    assert all(p in (0.0, 0.5, 1.0) for p in probe.baseline)
    assert probe.key_index == 0
    assert probe.identity["seats"] == {"0": SEED(0, 0), "1": SEED(0, 1)}


def test_probe_pts_real_games_paired_accounting_and_identity():
    db = get_db()
    deck = random_deck(db, random.Random(11), 40, 7)
    s = _suite()
    opp = s.selected(s.keys[0])
    move = _enumerate_moves(deck)[0]
    probe = _probe_pts(db, 2, deck, opp, [move])
    assert probe.games_played == 4                            # 2 baseline + 1 candidate x 2 seats
    (c,) = probe.candidates
    assert c.move == move
    for seat in (0, 1):                                       # paired per-seat accounting (D8)
        assert c.candidate_pts[seat] - probe.baseline[seat] == c.seat_gain[seat]
    assert c.gain == (c.seat_gain[0] + c.seat_gain[1]) / 2.0
    assert probe.identity == {                                # D9 identity, pinned verbatim
        "policy": "SideboardPlanner",
        "fmt": "bo1",
        "agents": {"0": "greedy", "1": "greedy"},
        "eval": "HAND_EVAL",
        "model": None,
        "opponent_policy": "NoSideboard",
        "seats": {"0": SEED(2, 0), "1": SEED(2, 1)},
    }


def _scripted_probe(calls, gains):
    """Stands in for `_probe_pts` in planner plumbing tests: deterministic gains per candidate."""
    def fake(db, key_index, deck, opp_deck, moves):
        calls.append(len(moves))
        cands = tuple(
            CandidateResult(move=m, gain=g, seat_gain=(g / 2, g / 2), candidate_pts=(g / 2, g / 2))
            for m, g in zip(moves, gains))
        return ProbeResult(key_index, (0.0, 0.0), cands, 2 + 2 * len(moves), {"policy": "scripted"})
    return fake


def test_planner_planned_applies_single_best_gated_move(monkeypatch):
    db = get_db()
    deck = random_deck(db, random.Random(21), 40, 7)
    s = _suite()
    calls = []
    monkeypatch.setattr("ctcg.optim.sideboard_plan._probe_pts",
                        _scripted_probe(calls, [0.75, 0.25]))
    p = SideboardPlanner(db, s, 0, s.keys[0])
    report = p.plan_reported(deck)
    n_probe = min(8, len(_enumerate_moves(deck)))
    assert calls == [n_probe]                                 # exactly one probe (round 2 off by default)
    assert report["status"] == "planned"
    assert report["move"] == _enumerate_moves(deck)[0]        # best gain (0.75), top of the ranked list
    assert report["gain"] == 0.75
    expected = apply_move(deck, report["move"])
    assert report["deck"] is not deck
    assert (report["deck"].main, report["deck"].sideboard) == (expected.main, expected.sideboard)
    assert validate_deck(report["deck"], db) == []
    assert report["games_played"] == 2 + 2 * n_probe
    assert p.plan(deck).main == report["deck"].main


def test_planner_no_improvement_keeps_deck_and_reports_none(monkeypatch):
    db = get_db()
    deck = random_deck(db, random.Random(22), 40, 7)
    s = _suite()
    calls = []
    monkeypatch.setattr("ctcg.optim.sideboard_plan._probe_pts",
                        _scripted_probe(calls, [0.4, 0.1]))
    p = SideboardPlanner(db, s, 0, s.keys[0])
    report = p.plan_reported(deck)
    assert report["status"] == "no_improvement"
    assert report["deck"] is deck                             # unchanged (same object)
    assert report["move"] is None and report["gain"] is None
    assert report["games_played"] == 2 + 2 * min(8, len(_enumerate_moves(deck)))
    assert calls                                              # the probe ran; nothing cleared the gate


def test_planner_no_legal_swaps_consumes_zero_games(monkeypatch):
    db = get_db()
    deck = random_deck(db, random.Random(23), 50, 7)          # main 50 + side 7: no transfer legal
    assert _enumerate_moves(deck) == []
    s = _suite()
    calls = []
    monkeypatch.setattr("ctcg.optim.sideboard_plan._probe_pts",
                        _scripted_probe(calls, [0.75]))
    p = SideboardPlanner(db, s, 0, s.keys[0])
    report = p.plan_reported(deck)
    assert calls == []                                        # no probe, no games
    assert report["status"] == "no_legal_swaps"
    assert report["deck"] is deck
    assert report["move"] is None and report["gain"] is None
    assert report["games_played"] == 0
    round1 = report["rounds"][0]
    assert round1["baseline"] is None and round1["candidates"] == () and round1["identity"] is None


def test_planner_budget_exhaustion_raises_explicitly(monkeypatch):
    db = get_db()
    deck = random_deck(db, random.Random(24), 40, 7)
    s = _suite()
    calls = []
    monkeypatch.setattr("ctcg.optim.sideboard_plan._probe_pts",
                        _scripted_probe(calls, [0.75]))
    p = SideboardPlanner(db, s, 0, s.keys[0], budget=3)       # needs 2 + 2*n_probe > 3
    with pytest.raises(SideboardBudgetError) as exc:
        p.plan(deck)
    assert calls == []                                        # refused before any game
    assert exc.value.games_played == 0 and exc.value.budget == 3
    assert exc.value.details == {"key": s.keys[0], "candidates": min(8, len(_enumerate_moves(deck)))}
    assert isinstance(exc.value, RuntimeError)


def test_planner_round2_opt_in_second_round_runs_on_updated_deck(monkeypatch):
    db = get_db()
    deck = random_deck(db, random.Random(25), 40, 7)
    s = _suite()
    calls = []
    monkeypatch.setattr("ctcg.optim.sideboard_plan._probe_pts",
                        _scripted_probe(calls, [0.75, 0.25]))
    p = SideboardPlanner(db, s, 0, s.keys[0], round2=True)
    report = p.plan_reported(deck)
    assert [r["round"] for r in report["rounds"]] == [1, 2]
    assert [r["status"] for r in report["rounds"]] == ["planned", "planned"]
    assert len(calls) == 2                                    # one probe per round
    after_r1 = report["rounds"][0]["deck"]
    assert report["deck"] is not after_r1                     # round 2 planned on the updated deck
    expected_r2 = apply_move(after_r1, report["rounds"][1]["move"])
    assert (report["deck"].main, report["deck"].sideboard) == (expected_r2.main, expected_r2.sideboard)
    assert report["games_played"] == sum(r["games_played"] for r in report["rounds"])
    # statuses stay inside the three-value vocabulary (round 2 adds no new status):
    assert {r["status"] for r in report["rounds"]} <= {"planned", "no_legal_swaps", "no_improvement"}


def test_planner_round2_default_off_single_round(monkeypatch):
    db = get_db()
    deck = random_deck(db, random.Random(29), 40, 7)
    s = _suite()
    calls = []
    monkeypatch.setattr("ctcg.optim.sideboard_plan._probe_pts",
                        _scripted_probe(calls, [0.75, 0.25]))
    p = SideboardPlanner(db, s, 0, s.keys[0])
    report = p.plan_reported(deck)
    assert len(report["rounds"]) == 1 and len(calls) == 1


def test_planner_max_moves_is_source_compatibility_only(monkeypatch):
    db = get_db()
    deck = random_deck(db, random.Random(26), 40, 7)
    s = _suite()
    calls = []
    monkeypatch.setattr("ctcg.optim.sideboard_plan._probe_pts",
                        _scripted_probe(calls, [0.75, 0.25]))
    p = SideboardPlanner(db, s, 0, s.keys[0], max_moves=1)
    assert p.max_moves == 1
    report = p.plan_reported(deck)
    assert report["status"] == "planned"
    applied = [r for r in report["rounds"] if r["status"] == "planned"]
    assert len(applied) == 1 and len(report["rounds"]) == 1   # <= 1 move per round; max_moves changes nothing


def test_planner_report_carries_suite_provenance(monkeypatch):
    db = get_db()
    deck = random_deck(db, random.Random(27), 40, 7)
    s = _suite()
    monkeypatch.setattr("ctcg.optim.sideboard_plan._probe_pts",
                        _scripted_probe([], [0.75, 0.25]))
    key = s.keys[0]
    p = SideboardPlanner(db, s, 0, key)
    report = p.plan_reported(deck)
    assert report["opponent_key"] == key and report["key_index"] == 0
    assert report["budget"] == SideboardPlanner.DEFAULT_BUDGET == 18
    prov = report["provenance"]
    assert prov["reference_suite"] == str(s.suite_path)
    assert prov["opponent_key"] == key
    assert prov["opponent_deck"] == dict(s.data["keys"][key]["canonical"])
    assert prov["identity_verified"] is True


def test_planner_refuses_to_plan_on_stale_identity(tmp_path):
    data = _json.loads(SUITE.read_text(encoding="utf-8"))
    victim = sorted(data["pinned_files"])[0]
    data["pinned_files"][victim] = "0" * 64                  # tampered pin: must fail closed
    fake = tmp_path / "suite.json"
    fake.write_text(_json.dumps(data), encoding="utf-8")
    s = ReferenceSuite(REPO, POOL_DIR, get_db(), suite_path=fake)
    p = SideboardPlanner(get_db(), s, 0, s.keys[0])
    with pytest.raises(ReferenceSuiteError):
        p.plan_reported(random_deck(get_db(), random.Random(28), 40, 7))


# ============================================================================
# v59 §10.2 chunk 3 — rows 24-26 (3 functions / 3 cases)
# ============================================================================

# -- row 24 -----------------------------------------------------------------
def test_scripted_rng_fail_loud_exhaustion():
    # (a) queue exhaustion -> ScriptedRngExhaustedError (no silent default).
    #     v40: the message reports the *attempted* call count = consumed + 1.
    rng = ScriptedRng(randint=[1])
    assert rng.randint(1, 2) == 1                    # consumes the single scripted value (consumed=1)
    with pytest.raises(ScriptedRngExhaustedError) as exc:
        rng.randint(1, 2)                            # queue empty now -> fail loud
    # consumed=1, so the exhaustion message reports attempted = consumed + 1 = 2:
    assert "ScriptedRng.randint exhausted after 2 scripted value(s)" in str(exc.value)
    assert "add more scripted values" in str(exc.value)
    assert isinstance(exc.value, RuntimeError)

    # (b) a scripted value that fails validation -> ValueError (not exhaustion, not silent):
    rng2 = ScriptedRng(randint=[9])                  # 9 is outside [1, 2]
    with pytest.raises(ValueError) as exc2:
        rng2.randint(1, 2)
    assert "ScriptedRng.randint: scripted value 9 failed validation" in str(exc2.value)

    # the two failure modes are distinct exception types:
    assert not isinstance(exc.value, ValueError)
    assert not isinstance(exc2.value, ScriptedRngExhaustedError)


# -- row 25 -----------------------------------------------------------------
def test_scripted_rng_shuffle_raises_unsupported():
    rng = ScriptedRng()
    with pytest.raises(ScriptedRngUnsupportedMethodError) as exc:
        rng.shuffle([1, 2, 3])
    # unsupported, NOT exhaustion:
    assert not isinstance(exc.value, ScriptedRngExhaustedError)
    assert "ScriptedRng.shuffle" in str(exc.value)
    assert "not supported" in str(exc.value)


# -- row 26 -----------------------------------------------------------------
def test_scripted_rng_weighted_choices_raises_unsupported():
    rng = ScriptedRng()                              # empty choices queue
    with pytest.raises(ScriptedRngUnsupportedMethodError) as exc:
        rng.choices([1, 2], weights=[1, 1], k=1)
    # the weighted check runs before any queue access, so even an empty queue
    # yields the unsupported error (proving it is distinct from exhaustion):
    assert not isinstance(exc.value, ScriptedRngExhaustedError)
    assert "ScriptedRng.choices" in str(exc.value)
    assert "weighted choices are not supported" in str(exc.value)


# -- row 27 ------------------------------------------------------------------
# The pre-repair() capacity check must be computed on the POST-removal deck state
# (what repair() sees after (a) out-of-pool deletion and (b) over-3 trims), and it
# must credit the copies freed by the (c) MAIN_MAX/target trims (freed_by_trim).
#
# Parent-legality note: mutation ops are size-preserving and never touch the
# Legends, so a post-mutation deck can only contain an out-of-pool card if the
# parent already did. The reject cases (and mutate_accept, whose required=1 comes
# from the (a) deletion) therefore start from a deliberately ILLEGAL parent whose
# main holds P1 (RED 11 > the 10 limit): that is the only way repair step (a) —
# the deletion the pre-check models — removes any copies. crossover_accept uses
# two fully VALID parents. Row 27 pins the capacity arithmetic, not parent
# legality; validate_deck is asserted on every accepted child.
def _r27_reject_spy(calls):
    def spy(*args, **kwargs):
        calls.append((args, kwargs))
        raise AssertionError("repair() must not be called when the pre-check rejects")
    return spy


@pytest.mark.parametrize("case", ["mutate_reject", "mutate_accept",
                                  "crossover_reject", "crossover_accept"])
def test_pre_repair_capacity_check_uses_post_removal_state(monkeypatch, case):
    import ctcg.optim.optimiser as optmod

    legends = _r27_legends(10)                       # L1 carries the only RAM limit: RED 10
    ln = [lg.full_name for lg in legends]
    mand = [ln[0], ln[1]]                            # L3 is the free Legend slot

    if case == "mutate_reject":
        # Parent main {P1:3 (OUT-OF-POOL), P2..P15:3} (45), side {S1:3}.
        # Scripted body op "main_side" swaps P1 (main) with S1 (side): main 45, side 3.
        # (a) deletes P1 (both zones) -> main 43, side 2; (b) no over-3 (S1 total 3).
        # required = (45-43)+(3-2) = 3; freed_by_trim = 0; addable = 0 (all 15 in-pool
        # cards sit at 3 copies) -> 0 + 0 < 3 -> reject, repair never called.
        p1 = _r27_body("P1", 11)
        bodies = [p1] + [_r27_body(f"P{i}", 5) for i in range(2, 16)] + [_r27_body("S1", 5)]
        db = _synth_db(bodies + legends)
        parent = Deck(legends=ln,
                      main={p1.full_name: 3, **{f"P{i}": 3 for i in range(2, 16)}},
                      sideboard={"S1": 3})
        rng = ScriptedRng(randint=[1], choice=["body", "main_side", "P1", "S1"])
        calls = []
        monkeypatch.setattr(optmod, "repair", _r27_reject_spy(calls))
        with pytest.raises(InfeasibleDeckError) as exc:
            mutate_constrained(parent, db, rng, mand)
        assert exc.value.reason == "pool_insufficient"
        d = exc.value.details
        assert d == {"required_copies": 3, "addable_copies": 0, "freed_by_trim": 0,
                     "pool_size": 15, "main_after": 43, "side_after": 2,
                     "main_target": 45, "side_target": 3}
        assert all(type(v) is int for v in d.values())
        assert calls == []
        return

    if case == "mutate_accept":
        # Same parent + NEW (in-pool, absent). Scripted "swap_main" swaps P1 for NEW:
        # main {P1:2, P2..P15 x3, NEW:1}. (a) deletes P1 -> main 43, side 3.
        # required = 45-43 = 2; freed_by_trim = 0; addable = 2 (NEW has 1 of 3) ->
        # 2 >= 2 -> accept. The REAL repair() refills main to 45 with two NEW copies.
        p1 = _r27_body("P1", 11)
        new = _r27_body("NEW", 5)
        bodies = [p1, new] + [_r27_body(f"P{i}", 5) for i in range(2, 16)] + [_r27_body("S1", 5)]
        db = _synth_db(bodies + legends)
        parent = Deck(legends=ln,
                      main={p1.full_name: 3, **{f"P{i}": 3 for i in range(2, 16)}},
                      sideboard={"S1": 3})
        # choices: "body", "swap_main", "P1", NEW (mutation's _random_card),
        # NEW + NEW (the two refill draws the real repair() needs)
        rng = ScriptedRng(randint=[1], choice=["body", "swap_main", "P1", new, new, new])
        calls = []
        real = optmod.repair

        def spy(*args, **kwargs):
            calls.append((args, kwargs))
            return real(*args, **kwargs)
        monkeypatch.setattr(optmod, "repair", spy)
        child = mutate_constrained(parent, db, rng, mand)
        assert len(calls) == 1
        assert calls[0][1] == {"main_target": 45, "side_target": 3}
        assert validate_deck(child, db) == []
        assert sum(child.main.values()) == 45 and sum(child.sideboard.values()) == 3
        assert child.main[new.full_name] == 3          # 1 from the swap + 2 refill draws
        return

    if case == "crossover_reject":
        # Parents A=B: main {X:3 (OUT-OF-POOL), B01..B13:3} (42), side {B14:3}.
        # Legends are fixed to [L1, L2, L3] (k=1 free slot == 1 distinct free Legend,
        # so no rng.sample), hence only a parent-borne out-of-pool card can make step
        # (a) non-empty. All 15 rng.random() draws < 0.5 -> child inherits A exactly.
        # (a) deletes X -> main 39, side 3. required = 3; freed_by_trim = 0; addable = 0
        # (all 14 in-pool cards at 3 copies) -> 0 + 0 < 3 -> reject, repair never called.
        x = _r27_body("X", 11)
        bodies = [x] + [_r27_body(f"B{i:02d}", 5) for i in range(1, 15)]
        db = _synth_db(bodies + legends)
        a = Deck(legends=ln, main={x.full_name: 3, **{f"B{i:02d}": 3 for i in range(1, 14)}},
                 sideboard={"B14": 3})
        b = copy_deck(a)
        rng = ScriptedRng(random=[0.3] * 15)          # 14 main names + 1 side name
        calls = []
        monkeypatch.setattr(optmod, "repair", _r27_reject_spy(calls))
        with pytest.raises(InfeasibleDeckError) as exc:
            crossover_constrained(a, b, db, rng, mand)
        assert exc.value.reason == "pool_insufficient"
        d = exc.value.details
        assert d == {"required_copies": 3, "addable_copies": 0, "freed_by_trim": 0,
                     "pool_size": 14, "main_after": 39, "side_after": 3,
                     "main_target": 42, "side_target": 3}
        assert all(type(v) is int for v in d.values())
        assert calls == []
        return

    # case == "crossover_accept" — the §4.2 worked example (plan row 27, authoritative).
    # VALID parents. A: main B01..B14 x3 (42), side {B15:3, B16:3} (6).
    # B: main B01..B15 x3 (45), side {B16:3} (3). Targets from A: 42/6.
    # Child: main B01..B15 x3 (45), side {B16:3} (3) -> s0 45/3 -> finals 42/3.
    #   required_copies = 0 + 3 = 3
    #   freed_by_trim   = (45-42) + (3-3) = 3      <- the copies (c) removes from main
    #   addable_copies  = 0 (all 16 in-pool cards are already at 3 copies)
    # 0 + 3 >= 3 -> accept. A v47-style check that ignored freed_by_trim would compute
    # 0 < 3 and REJECT this child although the real repair() can fix it: trim 3 copies
    # from main (freeing headroom) and refill the sideboard with exactly those cards.
    bodies = [_r27_body(f"B{i:02d}", 5) for i in range(1, 17)]
    by = {c.full_name: c for c in bodies}
    db = _synth_db(bodies + legends)
    a = Deck(legends=ln, main={f"B{i:02d}": 3 for i in range(1, 15)},
             sideboard={"B15": 3, "B16": 3})
    b = Deck(legends=ln, main={f"B{i:02d}": 3 for i in range(1, 16)},
             sideboard={"B16": 3})
    # 17 draws: B01..B14 -> A (0.3); B15 main -> B (0.7, =3); B15 side -> B (0.7, =0,
    # dropped); B16 side -> A (0.3, =3). Then repair trims main B15/B14/B13 (one copy
    # each) and refills the sideboard with B15/B14/B13 from the pool.
    rng = ScriptedRng(random=[0.3] * 14 + [0.7, 0.7, 0.3],
                      choice=["B15", "B14", "B13", by["B15"], by["B14"], by["B13"]])
    calls = []
    real = optmod.repair

    def spy(*args, **kwargs):
        calls.append((args, kwargs))
        return real(*args, **kwargs)
    monkeypatch.setattr(optmod, "repair", spy)
    child = crossover_constrained(a, b, db, rng, mand)
    assert len(calls) == 1
    assert calls[0][1] == {"main_target": 42, "side_target": 6}
    assert validate_deck(child, db) == []
    assert sum(child.main.values()) == 42 and sum(child.sideboard.values()) == 6
    # the real repair() trimmed three DISTINCT main cards and reused them on the sideboard:
    for n in ("B13", "B14", "B15"):
        assert child.main[n] == 2 and child.sideboard[n] == 1


# -- row 28 ------------------------------------------------------------------
# _validate_out_dir_location (baseline_harness.py): out_dir is validated against a
# project root established INDEPENDENTLY of Git, and the snapshot-directory exclusion
# runs FIRST, unconditionally, before any Git probe. In-root locations are accepted
# ONLY when git check-ignore proves them ignored (fail-closed otherwise); the three
# Git situations (repo detected / positively no-repo / ambiguous failure) are
# DISTINCT states with DISTINCT messages.
def _r28_make_run(calls, responses):
    """subprocess.run stand-in: records every call, returns/raises scripted responses in order."""
    def fake_run(args, **kwargs):
        calls.append((list(args), kwargs))
        r = responses.pop(0)
        if isinstance(r, BaseException):
            raise r
        return r
    return fake_run


def _r28_proc(rc, stdout="", stderr=""):
    import subprocess
    return subprocess.CompletedProcess(args=[], returncode=rc, stdout=stdout, stderr=stderr)


@pytest.mark.parametrize("case", [
    "outside_root_accepted", "snapshot_exclusion_unconditional",
    "repo_ignored_accepted", "repo_not_ignored_rejected",
    "checkignore_unavailable_rejected", "not_a_repo_rejected", "ambiguous_git_rejected"])
def test_validate_out_dir_location_situations(monkeypatch, tmp_path, case):
    import baseline_harness as bh
    monkeypatch.delenv("PROVENANCE_SNAPSHOT", raising=False)
    calls = []

    def no_git(*a, **kw):
        calls.append((a, kw))
        raise AssertionError("subprocess.run must not be called in this case")

    if case == "outside_root_accepted":
        # tmp_path is outside the project root: accepted with NO Git probe at all,
        # independent of any repository state.
        monkeypatch.setattr("subprocess.run", no_git)
        assert bh._validate_out_dir_location(tmp_path / "out") is None
        assert calls == []
        return

    if case == "snapshot_exclusion_unconditional":
        # The snapshot exclusion runs FIRST, before any Git probe: a location inside
        # the preserved snapshot directory is rejected even though no Git subprocess
        # ever gets the chance to run (proving the check is unconditional).
        snap = tmp_path / "snap"
        snap.mkdir()
        monkeypatch.setenv("PROVENANCE_SNAPSHOT", str(snap))
        monkeypatch.setattr("subprocess.run", no_git)
        with pytest.raises(FileExistsError, match="inside the provenance snapshot"):
            bh._validate_out_dir_location(snap / "out")
        assert calls == []
        return

    if case == "repo_ignored_accepted":
        # SITUATION 1 positive: rev-parse rc 0 (repo detected) and check-ignore rc 0
        # (ignore PROVEN) -> accepted, exactly two git calls, both at the project root.
        probe = _r28_proc(0, stdout="C:/repo\n")
        ci = _r28_proc(0)
        monkeypatch.setattr("subprocess.run", _r28_make_run(calls, [probe, ci]))
        out = bh._PROJECT_ROOT / "out28"
        assert bh._validate_out_dir_location(out) is None
        assert [c[0] for c in calls] == [
            ["git", "rev-parse", "--show-toplevel"],
            ["git", "check-ignore", "-q", str(out.resolve())]]
        assert all(c[1].get("cwd") == bh._PROJECT_ROOT for c in calls)
        return

    if case == "repo_not_ignored_rejected":
        # SITUATION 1 negative: repo detected but check-ignore rc != 0 — a failed
        # check-ignore is NOT proof of ignore: REJECTED (fail-closed).
        monkeypatch.setattr("subprocess.run",
                            _r28_make_run(calls, [_r28_proc(0), _r28_proc(1)]))
        with pytest.raises(FileExistsError, match="not proven git-ignored"):
            bh._validate_out_dir_location(bh._PROJECT_ROOT / "out28")
        return

    if case == "checkignore_unavailable_rejected":
        # SITUATION 1 negative: repo detected but check-ignore EXECUTION failed
        # (OSError) — ANY failed check-ignore REJECTS (fail-closed), distinct path
        # from a non-zero rc.
        monkeypatch.setattr("subprocess.run",
                            _r28_make_run(calls, [_r28_proc(0), OSError("git vanished")]))
        with pytest.raises(FileExistsError, match="check-ignore could not be executed"):
            bh._validate_out_dir_location(bh._PROJECT_ROOT / "out28")
        return

    if case == "not_a_repo_rejected":
        # SITUATION 2: the probe is non-zero AND stderr carries Git's own
        # 'not a git repository' diagnostic (case-insensitive match): a POSITIVE
        # no-repo determination — in-root REJECTS with the Situation 2 message.
        probe = _r28_proc(128, stderr="fatal: NOT A GIT REPOSITORY: c:\\x\\.git\n")
        monkeypatch.setattr("subprocess.run", _r28_make_run(calls, [probe]))
        with pytest.raises(FileExistsError) as exc:
            bh._validate_out_dir_location(bh._PROJECT_ROOT / "out28")
        assert "there is no Git repository here" in str(exc.value)
        assert "ambiguous" not in str(exc.value)
        return

    # case == "ambiguous_git_rejected"
    # SITUATION 3: non-zero WITHOUT the no-repo diagnostic — an AMBIGUOUS failure,
    # NOT proof of no-repo and NEVER classified as Situation 2: in-root REJECTS
    # with the Situation 3 (ambiguous) message.
    probe = _r28_proc(128, stderr="fatal: unexpected plumbing failure\n")
    monkeypatch.setattr("subprocess.run", _r28_make_run(calls, [probe]))
    with pytest.raises(FileExistsError) as exc:
        bh._validate_out_dir_location(bh._PROJECT_ROOT / "out28")
    assert "ambiguous" in str(exc.value)
    assert "there is no Git repository here" not in str(exc.value)
    assert calls and calls[0][0] == ["git", "rev-parse", "--show-toplevel"]


# -- row 29 ------------------------------------------------------------------
# _snapshot_root (baseline_harness.py): PROVENANCE_SNAPSHOT names the independently
# preserved snapshot root. Unset or EXACTLY empty -> None. A relative value (including
# '.'/'./') raises ValueError (fail-loud, never CWD-dependent). An absolute value is
# resolved (symlinks -> target) and must be an EXISTING directory OUTSIDE the project
# root; in-root (including the root itself) and missing directories -> None.
@pytest.mark.parametrize("case", [
    "unset", "empty", "external_abs_existing", "external_abs_missing",
    "external_symlink_resolved", "inside_root_none", "root_itself_none",
    "relative_value_error", "dot_value_error", "dot_slash_value_error"])
def test_snapshot_root_resolution(monkeypatch, tmp_path, case):
    import baseline_harness as bh
    monkeypatch.delenv("PROVENANCE_SNAPSHOT", raising=False)

    if case == "unset":
        assert bh._snapshot_root() is None
        return
    if case == "empty":
        # EXACTLY empty (not Path.name-based emptiness): treated as absent.
        monkeypatch.setenv("PROVENANCE_SNAPSHOT", "")
        assert bh._snapshot_root() is None
        return
    if case == "external_abs_existing":
        snap = tmp_path / "snap"
        snap.mkdir()
        monkeypatch.setenv("PROVENANCE_SNAPSHOT", str(snap))
        assert bh._snapshot_root() == snap.resolve()
        return
    if case == "external_abs_missing":
        # absolute + outside the root but NOT an existing directory -> None.
        monkeypatch.setenv("PROVENANCE_SNAPSHOT", str(tmp_path / "missing"))
        assert bh._snapshot_root() is None
        return
    if case == "external_symlink_resolved":
        # a symlink is judged by its RESOLVED target (outside the root).
        real = tmp_path / "real_snap"
        real.mkdir()
        link = tmp_path / "snap_link"
        try:
            link.symlink_to(real)
        except OSError as e:
            pytest.skip(f"cannot create symlink in this environment: {e}")
        monkeypatch.setenv("PROVENANCE_SNAPSHOT", str(link))
        assert bh._snapshot_root() == real.resolve()
        return
    if case == "inside_root_none":
        # an existing directory INSIDE the project root is never an independent
        # snapshot location (anchored to _PROJECT_ROOT, CWD-independent) -> None.
        monkeypatch.setenv("PROVENANCE_SNAPSHOT", str(bh._PROJECT_ROOT / "tests"))
        assert bh._snapshot_root() is None
        return
    if case == "root_itself_none":
        monkeypatch.setenv("PROVENANCE_SNAPSHOT", str(bh._PROJECT_ROOT))
        assert bh._snapshot_root() is None
        return
    if case == "relative_value_error":
        monkeypatch.setenv("PROVENANCE_SNAPSHOT", "snap")
        with pytest.raises(ValueError, match="ABSOLUTE path"):
            bh._snapshot_root()
        return
    if case == "dot_value_error":
        # Path('.') has an EMPTY name: the check must be is_absolute(), not name-based.
        monkeypatch.setenv("PROVENANCE_SNAPSHOT", ".")
        with pytest.raises(ValueError, match="ABSOLUTE path"):
            bh._snapshot_root()
        return
    # case == "dot_slash_value_error"
    monkeypatch.setenv("PROVENANCE_SNAPSHOT", "./")
    with pytest.raises(ValueError, match="ABSOLUTE path"):
        bh._snapshot_root()


# -- row 30 ------------------------------------------------------------------
# Git provenance helpers (baseline_harness.py): _git_commit (rev-parse HEAD),
# _git_clean (status --porcelain), _reverify_git_commit (cat-file -e + 3x git show in
# SNAPSHOT_FILES order), and _establish_provenance (returns ONE complete 5-field
# ProvenanceResult). Every Git call is pinned to cwd=_PROJECT_ROOT. Only subprocess.run
# is mocked — the real _sha256_of reads the real in-tree files, so the 'committed
# blobs' in these tests ARE the current in-tree contents.
def _r30_digests():
    import hashlib
    import baseline_harness as bh
    return {rel: hashlib.sha256((bh._PROJECT_ROOT / rel).read_bytes()).hexdigest()
            for rel in bh.SNAPSHOT_FILES}


@pytest.mark.parametrize("case", [
    "establish_provenance_git_commit", "git_commit_clean_fallbacks",
    "reverify_success", "reverify_failures"])
def test_git_provenance_helpers(monkeypatch, case):
    import baseline_harness as bh
    monkeypatch.delenv("PROVENANCE_SNAPSHOT", raising=False)
    root = bh._PROJECT_ROOT
    digests = _r30_digests()
    SHA = "a" * 40
    calls = []

    def proc(rc=0, stdout=b"", stderr=b""):
        return subprocess.CompletedProcess(args=[], returncode=rc, stdout=stdout, stderr=stderr)

    def make_run(responses):
        def fake_run(args, **kwargs):
            calls.append((list(args), kwargs))
            r = responses.pop(0)
            if isinstance(r, BaseException):
                raise r
            return r
        return fake_run

    if case == "establish_provenance_git_commit":
        # Full success path: rev-parse HEAD -> sha; status --porcelain -> clean; then
        # EXACTLY three git show calls in SNAPSHOT_FILES order whose blob hashes equal
        # the in-tree digests -> method 'git_commit'.
        shows = {f"{SHA}:{rel}": (root / rel).read_bytes() for rel in bh.SNAPSHOT_FILES}
        responses = [
            proc(stdout=SHA + "\n"),                              # rev-parse HEAD (text=True -> str)
            proc(stdout=""),                                      # status --porcelain, clean (text=True -> str)
        ]
        for rel in bh.SNAPSHOT_FILES:
            responses.append(proc(stdout=shows[f"{SHA}:{rel}"]))  # git show, in order
        monkeypatch.setattr("subprocess.run", make_run(responses))
        result = bh._establish_provenance()
        # the 5-field ProvenanceResult, asserted field by field:
        assert result._fields == ("method", "sha", "clean", "snapshot_hash", "digests")
        assert result.method == "git_commit"
        assert result.sha == SHA
        assert result.clean is True
        assert result.snapshot_hash == ""        # no PROVENANCE_SNAPSHOT -> no snapshot
        assert result.digests == digests
        assert [c[0] for c in calls] == [
            ["git", "rev-parse", "HEAD"],
            ["git", "status", "--porcelain"],
        ] + [["git", "show", f"{SHA}:{rel}"] for rel in bh.SNAPSHOT_FILES]
        assert all(c[1].get("cwd") == root for c in calls)
        return

    if case == "git_commit_clean_fallbacks":
        # _git_commit: success returns the stripped SHA; a git failure (CalledProcessError)
        # returns "" (not inside a repository / git failed).
        monkeypatch.setattr("subprocess.run", make_run([proc(stdout=SHA + "\n")]))
        assert bh._git_commit() == SHA
        assert calls[-1] == (["git", "rev-parse", "HEAD"], {"capture_output": True, "text": True,
                                                             "check": True, "cwd": root})
        calls.clear()
        monkeypatch.setattr("subprocess.run",
                            make_run([subprocess.CalledProcessError(128, ["git", "rev-parse", "HEAD"])]))
        assert bh._git_commit() == ""
        # _git_clean: empty porcelain -> True; ANY output -> False; git failure -> False.
        monkeypatch.setattr("subprocess.run", make_run([proc(stdout=" M src/ctcg/optim/optimiser.py\n")]))
        assert bh._git_clean() is False
        assert calls[-1][0] == ["git", "status", "--porcelain"] and calls[-1][1]["cwd"] == root
        calls.clear()
        monkeypatch.setattr("subprocess.run", make_run([proc(stdout="")]))
        assert bh._git_clean() is True
        calls.clear()
        monkeypatch.setattr("subprocess.run",
                            make_run([subprocess.CalledProcessError(128, ["git", "status", "--porcelain"])]))
        assert bh._git_clean() is False
        return

    if case == "reverify_success":
        # Stage 2 independent re-verification: full 40-hex sha, commit exists (cat-file -e
        # succeeds), and each of the 3 committed blobs hashes to the recorded digest -> "".
        responses = [proc()]                                    # git cat-file -e
        for rel in bh.SNAPSHOT_FILES:
            responses.append(proc(stdout=(root / rel).read_bytes()))
        monkeypatch.setattr("subprocess.run", make_run(responses))
        assert bh._reverify_git_commit(SHA, digests) == ""
        assert [c[0] for c in calls] == [
            ["git", "cat-file", "-e", SHA + "^{commit}"],
        ] + [["git", "show", f"{SHA}:{rel}"] for rel in bh.SNAPSHOT_FILES]
        assert all(c[1].get("cwd") == root for c in calls)
        return

    # case == "reverify_failures" — each failure mode yields a DISTINCT diagnostic.
    # 1. malformed sha (not a full 40-hex SHA-1): rejected BEFORE any subprocess call.
    calls.clear()
    monkeypatch.setattr("subprocess.run", make_run([]))
    err = bh._reverify_git_commit("abc", digests)
    assert "not a full 40-hex SHA-1" in err
    assert calls == []
    # 2. commit no longer exists (cat-file -e fails):
    monkeypatch.setattr("subprocess.run",
                        make_run([subprocess.CalledProcessError(128, ["git", "cat-file", "-e"])])
                        )
    err = bh._reverify_git_commit(SHA, digests)
    assert "no longer exists in the repository" in err
    # 3. recorded digest malformed (not a valid SHA-256):
    monkeypatch.setattr("subprocess.run",
                        make_run([proc()] + [proc(stdout=(root / rel).read_bytes())
                                             for rel in bh.SNAPSHOT_FILES]))
    bad = dict(digests)
    bad["src/ctcg/optim/genome.py"] = "not-a-digest"
    err = bh._reverify_git_commit(SHA, bad)
    assert "malformed" in err
    # 4. committed blob does not match the recorded digest:
    monkeypatch.setattr("subprocess.run",
                        make_run([proc()] + [proc(stdout=(root / rel).read_bytes())
                                             for rel in bh.SNAPSHOT_FILES]))
    bad2 = dict(digests)
    bad2["src/ctcg/optim/genome.py"] = "f" * 64
    err = bh._reverify_git_commit(SHA, bad2)
    assert "does not match the" in err and "recorded pre-change digest" in err


# -- row 31 ------------------------------------------------------------------
# _sha256_of (baseline_harness.py): relative paths are anchored to _PROJECT_ROOT,
# NEVER the process CWD; the candidate (relative AND absolute) is RESOLVED and must
# land inside the project root, so `..` traversal and symlink escapes cannot read an
# out-of-tree file. Missing -> FileNotFoundError; outside target -> ValueError.
def test_sha256_of_in_tree_only(tmp_path, monkeypatch):
    import hashlib
    import baseline_harness as bh
    root = bh._PROJECT_ROOT
    rel = "src/ctcg/optim/genome.py"
    expected = hashlib.sha256((root / rel).read_bytes()).hexdigest()

    # identical digest no matter which CWD the harness is invoked from:
    monkeypatch.chdir(root)
    assert bh._sha256_of(rel) == expected
    monkeypatch.chdir(tmp_path)
    assert bh._sha256_of(rel) == expected
    # and an absolute in-tree input resolves to the same digest:
    assert bh._sha256_of(str(root / rel)) == expected

    # a missing in-tree file is a LOUD FileNotFoundError, never a silent digest:
    with pytest.raises(FileNotFoundError):
        bh._sha256_of("src/ctcg/optim/definitely_not_here_xyz.py")

    # an absolute path OUTSIDE the project root -> ValueError (fail-loud):
    outside = tmp_path / "outside.txt"
    outside.write_text("x", encoding="utf-8")
    with pytest.raises(ValueError, match="outside the project root"):
        bh._sha256_of(str(outside))

    # `..` traversal that escapes the root -> ValueError even though the file exists:
    escaped = root.parent / "escape_r31.txt"
    escaped.write_text("x", encoding="utf-8")
    try:
        with pytest.raises(ValueError, match="outside the project root"):
            bh._sha256_of("../escape_r31.txt")
    finally:
        escaped.unlink(missing_ok=True)

    # a symlink inside the tree pointing OUTSIDE -> ValueError (same resolve() gate):
    # the environment must permit symlink creation for this sub-check (it does not on
    # unprivileged Windows — the abs-outside and `..` cases above exercise the same
    # resolved-location gate, so this sub-check degrades to a note, not a skip).
    out_dir = tmp_path / "outside_dir"
    out_dir.mkdir()
    (out_dir / "secret.txt").write_text("s", encoding="utf-8")
    link = root / "escape_link_r31"
    try:
        link.symlink_to(out_dir)
    except OSError as e:
        print(f"NOTE: symlink-escape sub-check not run (symlink creation denied: {e}); "
              f"the resolve() gate is covered by the abs-outside and `..` cases")
    else:
        try:
            with pytest.raises(ValueError, match="outside the project root"):
                bh._sha256_of("escape_link_r31/secret.txt")
        finally:
            link.unlink()


# -- row 32 ------------------------------------------------------------------
# stage2 (baseline_harness.py, v58 F6): stage2_post_hashes.json is written ONLY AFTER
# _run_optimiser_subprocess() completes. A failed run must leave NO post-hashes file —
# the file's existence is the signal that the post-change run completed. Everything
# before the run (seed, config identity, provenance re-verification, genome scope
# guard) passes here; only the run itself is forced to fail.
def test_stage2_post_hashes_written_only_after_run(monkeypatch, tmp_path):
    import baseline_harness as bh
    root = bh._PROJECT_ROOT
    SHA = "b" * 40
    digests = _r30_digests()

    # Stage 1 capture that passes every pre-run gate:
    stage1_dir = tmp_path / "stage1"
    stage1_dir.mkdir()
    out_dir = tmp_path / "s2out"          # outside the project root -> location OK, no Git
    capture = {
        "pythonhashseed": bh.HASHSEED,
        "config": bh.baseline_config(1, 4, 1, out_dir),
        "source_provenance": {
            "provenance_method": "git_commit",
            "git_commit": SHA,
            "working_tree_clean": True,
            "genome_sha256": digests["src/ctcg/optim/genome.py"],
            "optimiser_sha256": digests["src/ctcg/optim/optimiser.py"],
            "init_sha256": digests["src/ctcg/optim/__init__.py"],
        },
    }
    (stage1_dir / "stage1_capture.json").write_text(json.dumps(capture), encoding="utf-8")

    def proc(rc=0, stdout=b"", stderr=b""):
        return subprocess.CompletedProcess(args=[], returncode=rc, stdout=stdout, stderr=stderr)

    calls = []
    responses = [
        proc(),                                             # git cat-file -e (commit exists)
    ]
    for rel in bh.SNAPSHOT_FILES:
        responses.append(proc(stdout=(root / rel).read_bytes()))   # 3x git show, in order
    responses.append(proc(stdout=SHA + "\n"))                    # _git_commit (step b, text)
    responses.append(proc(stdout=""))                            # _git_clean (step b, text)

    def fake_run(args, **kwargs):
        calls.append((list(args), kwargs))
        r = responses.pop(0)
        if isinstance(r, BaseException):
            raise r
        return r

    def failing_run(*a, **kw):
        raise subprocess.CalledProcessError(1, ["python", "-c", "boot"])

    monkeypatch.setattr("subprocess.run", fake_run)
    monkeypatch.setattr(bh, "_run_optimiser_subprocess", failing_run)

    with pytest.raises(subprocess.CalledProcessError):
        bh.stage2(stage1_dir, out_dir, seed=1, population=4, generations=1)

    # the failed run left NO post-hashes file (it is written only after a completed run):
    assert not (out_dir / "stage2_post_hashes.json").exists()

    # and the pre-run provenance path really did run, in order, at the project root:
    assert [c[0] for c in calls] == [
        ["git", "cat-file", "-e", SHA + "^{commit}"],
    ] + [["git", "show", f"{SHA}:{rel}"] for rel in bh.SNAPSHOT_FILES] + [
        ["git", "rev-parse", "HEAD"],
        ["git", "status", "--porcelain"],
    ]
    assert all(c[1].get("cwd") == root for c in calls)


# -- row 33 ------------------------------------------------------------------
# v51 M1C Defect B (baseline_harness.py): the two blob-digest comparison sites
# (_reverify_git_commit and _establish_provenance) compare Git blobs against
# recorded digests. With core.autocrlf=true and no .gitattributes, committed
# blobs are LF while the working tree is CRLF, so the comparison must accept a
# recorded digest under EITHER canonical line ending of the SAME content.
# _crlf_digest_variants (the shared variant set) must be genuinely SYMMETRIC in
# the input's line ending, and a digest of genuinely different content must
# match NEITHER variant (fail-closed).
# Only subprocess.run is mocked (the Git I/O); _sha256_of is monkeypatched to
# model a CRLF working tree, so the site tests never depend on the actual
# in-tree line endings (the row 30 tests already cover the same-line-ending
# direction end to end).
_LF = b"line one\nline two\nline three\n"
_CRLF = b"line one\r\nline two\r\nline three\r\n"


def _r33_h(data: bytes) -> str:
    import hashlib
    return hashlib.sha256(data).hexdigest()


def test_lf_input_accepts_lf_and_crlf_digests():
    """LF input: BOTH the LF digest and the CRLF digest of the same content verify."""
    import baseline_harness as bh
    variants = bh._crlf_digest_variants(_LF)
    assert _r33_h(_LF) in variants     # the LF digest itself
    assert _r33_h(_CRLF) in variants   # the CRLF encoding of the same content
    assert len(variants) == 2          # two distinct digests, nothing extra


def test_crlf_input_accepts_lf_and_crlf_digests():
    """CRLF input: BOTH the CRLF digest and the LF digest of the same content verify.

    This is the direction the old asymmetric implementation missed (a CRLF input
    yielded only its own CRLF digest, so an LF-recorded digest failed)."""
    import baseline_harness as bh
    variants = bh._crlf_digest_variants(_CRLF)
    assert _r33_h(_CRLF) in variants   # the CRLF digest itself
    assert _r33_h(_LF) in variants     # the LF encoding of the same content
    assert len(variants) == 2          # two distinct digests, nothing extra


def test_variant_set_is_identical_for_both_inputs():
    """Genuine symmetry: LF and CRLF inputs of the same content produce the SAME set."""
    import baseline_harness as bh
    assert set(bh._crlf_digest_variants(_LF)) == set(bh._crlf_digest_variants(_CRLF))


def test_genuinely_different_content_is_rejected():
    """Fail-closed: a digest of genuinely different content matches NEITHER variant,
    checked from both input encodings."""
    import baseline_harness as bh
    different_lf = b"line one\nline three\n"                     # a line dropped
    different_crlf = different_lf.replace(b"\n", b"\r\n")
    changed_lf = b"line one\nline two CHANGED\nline three\n"     # content altered
    changed_crlf = changed_lf.replace(b"\n", b"\r\n")
    for blob in (_LF, _CRLF):
        variants = bh._crlf_digest_variants(blob)
        assert _r33_h(different_lf) not in variants
        assert _r33_h(different_crlf) not in variants
        assert _r33_h(changed_lf) not in variants
        assert _r33_h(changed_crlf) not in variants


def test_no_line_endings_single_variant_stays_fail_closed():
    """No line endings: LF and CRLF representations coincide — exactly one digest,
    and a different payload still matches nothing."""
    import baseline_harness as bh
    data = b"no line endings here"
    variants = bh._crlf_digest_variants(data)
    assert variants == [_r33_h(data)]
    assert _r33_h(b"different content") not in variants


@pytest.mark.parametrize("case", ["crlf_recorded_digest_verifies", "different_content_fails"])
def test_reverify_git_commit_accepts_either_line_ending(monkeypatch, case):
    """v51 M1C Defect B at the _reverify_git_commit site (baseline_harness.py): the
    committed blob is LF and the recorded digest is the CRLF encoding of the SAME
    content — that must verify; a digest of genuinely different content must fail
    (fail-closed)."""
    import baseline_harness as bh
    monkeypatch.delenv("PROVENANCE_SNAPSHOT", raising=False)
    root = bh._PROJECT_ROOT
    SHA = "c" * 40
    calls = []

    def proc(rc=0, stdout=b"", stderr=b""):
        return subprocess.CompletedProcess(args=[], returncode=rc, stdout=stdout, stderr=stderr)

    def make_run(responses):
        def fake_run(args, **kwargs):
            calls.append((list(args), kwargs))
            r = responses.pop(0)
            if isinstance(r, BaseException):
                raise r
            return r
        return fake_run

    def show_responses(blob):
        # cat-file -e (commit exists) + 3x git show, in SNAPSHOT_FILES order.
        return [proc()] + [proc(stdout=blob) for _ in bh.SNAPSHOT_FILES]

    if case == "crlf_recorded_digest_verifies":
        # LF committed blob, CRLF-encoded digest of the SAME content recorded for
        # all 3 files -> independent re-verification passes.
        monkeypatch.setattr("subprocess.run", make_run(show_responses(_LF)))
        recorded = {rel: _r33_h(_CRLF) for rel in bh.SNAPSHOT_FILES}
        assert bh._reverify_git_commit(SHA, recorded) == ""
        assert [c[0] for c in calls] == [
            ["git", "cat-file", "-e", SHA + "^{commit}"],
        ] + [["git", "show", f"{SHA}:{rel}"] for rel in bh.SNAPSHOT_FILES]
        assert all(c[1].get("cwd") == root for c in calls)
        return

    # case == "different_content_fails": a digest of genuinely different content —
    # a dropped line, in EITHER canonical encoding — matches NEITHER variant.
    different_lf = b"line one\nline three\n"          # a line dropped
    different_crlf = different_lf.replace(b"\n", b"\r\n")
    for bad in (different_lf, different_crlf):
        calls.clear()
        monkeypatch.setattr("subprocess.run", make_run(show_responses(_LF)))
        recorded = {rel: _r33_h(bad) for rel in bh.SNAPSHOT_FILES}
        err = bh._reverify_git_commit(SHA, recorded)
        assert err != ""
        assert "does not match" in err and "recorded pre-change digest" in err
        # the failure is the digest comparison of the FIRST file: the blob was read
        # before the rejection (not a short-circuit before reading), and the loop
        # then stops there — cat-file -e + exactly one git show.
        assert [c[0] for c in calls] == [
            ["git", "cat-file", "-e", SHA + "^{commit}"],
            ["git", "show", f"{SHA}:{bh.SNAPSHOT_FILES[0]}"],
        ]
        assert all(c[1].get("cwd") == root for c in calls)


@pytest.mark.parametrize("case", ["establishes_git_commit", "different_content_does_not"])
def test_establish_provenance_accepts_either_line_ending(monkeypatch, case):
    """v51 M1C Defect B at the _establish_provenance site (baseline_harness.py): the
    git-show blobs are LF while the working-tree digests are the CRLF encoding of
    the SAME content (core.autocrlf=true) — that must establish method
    'git_commit'; CRLF working-tree digests of genuinely different content must
    establish nothing (fail-closed)."""
    import baseline_harness as bh
    monkeypatch.delenv("PROVENANCE_SNAPSHOT", raising=False)
    root = bh._PROJECT_ROOT
    SHA = "d" * 40
    calls = []

    def proc(rc=0, stdout=b"", stderr=b""):
        return subprocess.CompletedProcess(args=[], returncode=rc, stdout=stdout, stderr=stderr)

    def make_run(responses):
        def fake_run(args, **kwargs):
            calls.append((list(args), kwargs))
            r = responses.pop(0)
            if isinstance(r, BaseException):
                raise r
            return r
        return fake_run

    def provenance_responses():
        # rev-parse HEAD + status --porcelain (clean) + 3x git show, in order.
        return [
            proc(stdout=SHA + "\n"),            # rev-parse HEAD (text=True -> str)
            proc(stdout=""),                    # status --porcelain, clean
        ] + [proc(stdout=_LF) for _ in bh.SNAPSHOT_FILES]   # 3x git show: LF blobs

    if case == "establishes_git_commit":
        # A CRLF working tree: _sha256_of yields the CRLF-encoded digest of the
        # SAME content for every snapshot file; the LF blobs must still match.
        monkeypatch.setattr(bh, "_sha256_of", lambda rel: _r33_h(_CRLF))
        monkeypatch.setattr("subprocess.run", make_run(provenance_responses()))
        result = bh._establish_provenance()
        assert result.method == "git_commit"
        assert result.sha == SHA
        assert result.clean is True
        assert result.snapshot_hash == ""    # no PROVENANCE_SNAPSHOT -> no snapshot
        assert result.digests == {rel: _r33_h(_CRLF) for rel in bh.SNAPSHOT_FILES}
        # the 5-call Git sequence, pinned to the project root:
        assert [c[0] for c in calls] == [
            ["git", "rev-parse", "HEAD"],
            ["git", "status", "--porcelain"],
        ] + [["git", "show", f"{SHA}:{rel}"] for rel in bh.SNAPSHOT_FILES]
        assert all(c[1].get("cwd") == root for c in calls)
        return

    # case == "different_content_does_not": a CRLF working tree whose content
    # DIFFERS from the committed blob (a dropped line) establishes NOTHING.
    different_lf = b"line one\nline three\n"          # a line dropped
    different_crlf = different_lf.replace(b"\n", b"\r\n")
    monkeypatch.setattr(bh, "_sha256_of", lambda rel: _r33_h(different_crlf))
    monkeypatch.setattr("subprocess.run", make_run(provenance_responses()))
    result = bh._establish_provenance()
    assert result.method != "git_commit"
    assert result.method == ""    # fail-closed: no provenance method is established


# -- v51 (M1C Defect A): sequential main-first capacity check -------------------
# repair() trims AND refills the MAIN zone before it ever touches the sideboard
# (genome.py:54-62), so copies the (c) trims free from the sideboard are NOT
# available to the main refill. v51's pre-check (optimiser.py:214 / optimiser.py:375)
# therefore enforces the sequential bound `addable + freed_main >= required_main`
# IN ADDITION to the old combined `addable + freed_by_trim >= required`. These four
# tests pin the exact eight diagnostic fields and the crossover discriminator where
# the OLD combined check passes but the main-first refill is impossible.

def test_v51_mutate_reject_documents_all_eight_diagnostic_fields(monkeypatch):
    """Mutation pool-insufficient rejection: the exact eight-field diagnostics.

    VALID parent (all three Legends give RED 11, so the RED-11 card P1 is legal):
    L1 (RED 10, mandatory) + L2 (RED 0, mandatory) + L3 (RED 1, FREE slot index 2).
    The scripted "free_legend" op swaps the free slot L3 -> L4 (RED 0), dropping the
    RED limit from 11 to 10 so P1 (RED 11) leaves the legal pool — an OUT-OF-POOL state
    that the MUTATION itself induces, not a pre-existing one.

    NO v51-vs-old discriminator exists for mutation: body ops are size-preserving
    and never touch the Legends, and free_legend can only SHRINK the legal pool,
    so after step-(a) removals s0_main <= main_target and s0_side <= side_target
    ALWAYS hold -> freed_by_trim = 0 -> the v51 first clause
    (addable + 0 < required_main) is exactly the old combined check
    (addable + 0 < required). This test pins the diagnostic fields, not a discriminator.
    """
    import ctcg.optim.optimiser as optmod

    l1 = _synth_card("Lego One - Prime", CardType.LEGEND, 10, Colour.RED)   # mandatory, RED 10
    l2 = _synth_card("Lego Two - Prime", CardType.LEGEND, 0, Colour.RED)    # mandatory, RED 0
    l3 = _synth_card("Lego Three - Prime", CardType.LEGEND, 1, Colour.RED)  # FREE slot, RED 1
    l4 = _synth_card("Lego Four - Prime", CardType.LEGEND, 0, Colour.RED)   # swap target, RED 0
    ln = [l1.full_name, l2.full_name, l3.full_name]
    mand = [l1.full_name, l2.full_name]          # L3 is the free Legend slot (index 2)

    # VALID parent: RED limit 11 (10 + 0 + 1), so the RED-11 P1 is legal. main 45 / side 3.
    p1 = _r27_body("P1", 11)
    bodies = [p1] + [_r27_body(f"P{i}", 5) for i in range(2, 16)] + [_r27_body("S1", 5)]
    db = _synth_db(bodies + [l1, l2, l3, l4])    # L4 in the db -> available as the Legend swap target
    parent = Deck(legends=ln,
                  main={p1.full_name: 3, **{f"P{i}": 3 for i in range(2, 16)}},
                  sideboard={"S1": 3})
    assert validate_deck(parent, db) == []
    # P1 (RED 11) fits the parent's RED-11 limit, but the scripted swap (free L3 RED 1 ->
    # L4 RED 0) drops the RED limit to 10, so P1 leaves the legal pool: mutation-INDUCED.
    assert p1.full_name in {c.full_name for c in legal_pool(db, ln)}
    assert p1.full_name not in {c.full_name for c in legal_pool(db, [l1.full_name, l2.full_name, l4.full_name])}

    # free_legend (index 2) L3 -> L4, then: (a) P1 deleted (main) -> main 42, side 3;
    # (b) no over-3 (S1 at 3); (c) no trim (both zones at or under their targets).
    # required_main = 3, required_side = 0, required = 3; freed_by_trim = 0;
    # addable = 0 (all 15 in-pool cards sit at 3 copies) -> 0 + 0 < 3 -> reject.
    rng = ScriptedRng(randint=[1], choice=["free_legend", 2, l4.full_name])
    calls = []
    monkeypatch.setattr(optmod, "repair", _r27_reject_spy(calls))
    with pytest.raises(InfeasibleDeckError) as exc:
        mutate_constrained(parent, db, rng, mand)
    assert exc.value.reason == "pool_insufficient"
    d = exc.value.details
    assert d == {"required_copies": 3, "addable_copies": 0, "pool_size": 15,
                 "main_after": 42, "side_after": 3, "main_target": 45,
                 "side_target": 3, "freed_by_trim": 0}
    assert all(type(v) is int for v in d.values())
    assert calls == []


def test_v51_mutate_accept_feasible_shared_pool_refill(monkeypatch):
    """Feasible mutation: the main refill (2 copies) and the sideboard refill
    (1 copy) are BOTH served from the shared pool headroom (S1, NEW) — v51 accepts,
    and the REAL repair() refills main FIRST, landing exactly on 44/2.

    VALID parent (all three Legends give RED 11, so the RED-11 card P1 is legal):
    L1 (RED 10, mandatory) + L2 (RED 0, mandatory) + L3 (RED 1, FREE slot index 2).
    The scripted "free_legend" op swaps the free slot L3 -> L4 (RED 0), dropping the
    RED limit from 11 to 10 so P1 (RED 11) leaves the legal pool — an OUT-OF-POOL state
    that the MUTATION itself induces.
    """
    import ctcg.optim.optimiser as optmod

    l1 = _synth_card("Lego One - Prime", CardType.LEGEND, 10, Colour.RED)   # mandatory, RED 10
    l2 = _synth_card("Lego Two - Prime", CardType.LEGEND, 0, Colour.RED)    # mandatory, RED 0
    l3 = _synth_card("Lego Three - Prime", CardType.LEGEND, 1, Colour.RED)  # FREE slot, RED 1
    l4 = _synth_card("Lego Four - Prime", CardType.LEGEND, 0, Colour.RED)   # swap target, RED 0
    ln = [l1.full_name, l2.full_name, l3.full_name]
    mand = [l1.full_name, l2.full_name]          # L3 is the free Legend slot (index 2)

    # VALID parent: RED limit 11, so the RED-11 P1 is legal (main 2 + side 1 = 3 copies).
    # main {P1:2, P2..P15:3} = 44, side {P1:1, S1:1} = 2.
    p1 = _r27_body("P1", 11)
    s1 = _r27_body("S1", 5)
    new = _r27_body("NEW", 5)
    bodies = [p1, s1, new] + [_r27_body(f"P{i}", 5) for i in range(2, 16)]
    db = _synth_db(bodies + [l1, l2, l3, l4])    # L4 in the db -> available as the Legend swap target
    parent = Deck(legends=ln,
                  main={p1.full_name: 2, **{f"P{i}": 3 for i in range(2, 16)}},
                  sideboard={p1.full_name: 1, "S1": 1})
    assert validate_deck(parent, db) == []
    # P1 (RED 11) fits the parent's RED-11 limit, but the scripted swap (free L3 RED 1 ->
    # L4 RED 0) drops the RED limit to 10, so P1 leaves the legal pool: mutation-INDUCED.
    assert p1.full_name in {c.full_name for c in legal_pool(db, ln)}
    assert p1.full_name not in {c.full_name for c in legal_pool(db, [l1.full_name, l2.full_name, l4.full_name])}

    # free_legend (index 2) L3 -> L4 (RED 10: P1 out of pool), then repair():
    # (a) P1 deleted (main 2, side 1) -> main 42, side 1; (b) no over-3 (S1 at 1, NEW at 0);
    # (c) no trim (both zones under their targets).
    # required_main = 2, required_side = 1, required = 3; freed_by_trim = 0.
    # addable = 5 (S1 headroom 2 + NEW headroom 3; P2..P15 all at 3 copies).
    # v51: 5 + 0 >= 2 (main-first) and 5 + 0 >= 3 -> accept.
    # choices: "free_legend", 2, L4 (the swap), then the REAL repair()'s three refill
    # draws in order: S1, NEW (main 42 -> 44), NEW (side 1 -> 2).
    rng = ScriptedRng(randint=[1], choice=["free_legend", 2, l4.full_name, s1, new, new])
    calls = []
    real = optmod.repair

    def spy(*args, **kwargs):
        calls.append((args, kwargs))
        return real(*args, **kwargs)
    monkeypatch.setattr(optmod, "repair", spy)
    child = mutate_constrained(parent, db, rng, mand)
    assert len(calls) == 1
    assert calls[0][1] == {"main_target": 44, "side_target": 2}
    assert validate_deck(child, db) == []
    assert sum(child.main.values()) == 44 and sum(child.sideboard.values()) == 2
    assert "P1" not in child.main and "P1" not in child.sideboard
    # the REAL repair() refilled MAIN first (S1 then NEW, up to 1 copy each) and only then
    # the sideboard (NEW) — the sequential main-first order, completed exactly.
    assert child.main["S1"] == 1 and child.main["NEW"] == 1
    assert child.sideboard == {"S1": 1, "NEW": 1}


def test_v51_crossover_reject_main_first_discriminator(monkeypatch):
    """Crossover pool-insufficient rejection — the v51-vs-old DISCRIMINATOR.

    Two fully VALID parents cross over into a child with main 38 / side 9 against
    targets 40 / 7. The sideboard is OVER its target (9 > 7), so the (c) trims free
    2 copies from it — but repair() trims AND refills the MAIN zone before it ever
    touches the sideboard, so those 2 freed copies are NOT available to the main
    refill. The only addable headroom is 1 copy (C14 sits at 2 of 3). The OLD
    combined check counts the sideboard-freed copies toward the main refill and
    PASSES (1 + 2 = 3 >= 2); v51's sequential main-first clause sees only the 1
    addable copy and REJECTS (1 + 0 < 2). repair() is never called.
    """
    import ctcg.optim.optimiser as optmod

    legends = _r27_legends(1)                     # L1 carries the only RAM limit: RED 1
    ln = [lg.full_name for lg in legends]
    mand = [ln[0], ln[1]]                         # L3 free: pool of 1 == k -> deterministic, no sample

    bodies = [_r27_body(f"C{i:02d}", 1) for i in range(1, 17)]  # C01..C16, RAM 1 (fit the RED 1 limit)
    db = _synth_db(bodies + legends)

    # Two VALID parents, both 40 main / 7 side:
    pa = Deck(legends=ln,
              main={**{f"C{i:02d}": 3 for i in range(1, 13)}, "C13": 2, "C14": 2},
              sideboard={"C13": 1, "C15": 3, "C16": 3})
    pb = Deck(legends=ln,
              main={**{f"C{i:02d}": 3 for i in range(1, 13)}, "C13": 3, "C15": 1},
              sideboard={"C14": 2, "C15": 2, "C16": 3})
    assert validate_deck(pa, db) == []
    assert validate_deck(pb, db) == []

    # 19 draws (main-union 15 + side-union 4) steer the child to:
    #   main {C01..C12:3, C13:2}=38   (C14/C15 dropped from main)
    #   side {C13:1, C14:2, C15:3, C16:3}=9
    # C14 is the only card below 3 copies (2) -> addable = 1.
    rng = ScriptedRng(random=[0.1] * 13 + [0.9, 0.1, 0.1, 0.9, 0.1, 0.1])
    calls = []
    monkeypatch.setattr(optmod, "repair", _r27_reject_spy(calls))
    with pytest.raises(InfeasibleDeckError) as exc:
        crossover_constrained(pa, pb, db, rng, mand)
    assert exc.value.reason == "pool_insufficient"
    d = exc.value.details
    assert d == {"required_copies": 2, "addable_copies": 1, "pool_size": 16,
                 "main_after": 38, "side_after": 9, "main_target": 40,
                 "side_target": 7, "freed_by_trim": 2}
    assert all(type(v) is int for v in d.values())
    assert calls == []
    # the discriminator: the OLD combined check passes, the v51 main-first clause rejects
    assert d["addable_copies"] + d["freed_by_trim"] >= d["required_copies"]        # 1 + 2 = 3 >= 2
    main_freed = d["main_after"] - min(d["main_after"], 50, d["main_target"])      # 38 - 38 = 0
    assert d["addable_copies"] + main_freed < d["main_target"] - min(d["main_after"], 50, d["main_target"])  # 1 + 0 < 2


def test_v51_crossover_accept_main_first_refill_succeeds(monkeypatch):
    """Feasible crossover: the main refill (2 copies) is served from the shared pool
    headroom (C13/C14 at 2 copies each) BEFORE the sideboard is touched — v51 accepts
    (3 addable >= 2 required_main) and the REAL repair() refills main first, landing
    exactly on 40/7, mirroring the mutation accept test with a genuinely legal child."""
    import ctcg.optim.optimiser as optmod

    legends = _r27_legends(1)                     # L1 carries the only RAM limit: RED 1
    ln = [lg.full_name for lg in legends]
    mand = [ln[0], ln[1]]                         # L3 free: pool of 1 == k -> deterministic, no sample

    bodies = [_r27_body(f"C{i:02d}", 1) for i in range(1, 17)]  # C01..C16, RAM 1 (fit the RED 1 limit)
    db = _synth_db(bodies + legends)

    # Two VALID parents, both 40 main / 7 side:
    pa = Deck(legends=ln,
              main={**{f"C{i:02d}": 3 for i in range(1, 13)}, "C13": 2, "C14": 1, "C15": 1},
              sideboard={"C14": 2, "C15": 2, "C16": 3})
    pb = Deck(legends=ln,
              main={**{f"C{i:02d}": 3 for i in range(1, 13)}, "C13": 3, "C16": 1},
              sideboard={"C14": 2, "C15": 3, "C16": 2})
    assert validate_deck(pa, db) == []
    assert validate_deck(pb, db) == []

    # 19 draws (main-union 16 + side-union 3) steer the child to:
    #   main {C01..C12:3, C13:2}=38     (C14/C15/C16 dropped from main)
    #   side {C14:2, C15:3, C16:2}=7
    # C13/C14/C16 each sit at 2 copies -> addable = 3; required_main = 2.
    # v51: 3 + 0 >= 2 (main-first) and 3 + 0 >= 2 (combined) -> accept.
    pool = legal_pool(db, ln)
    by_name = {c.full_name: c for c in pool}
    rng = ScriptedRng(random=[0.1] * 13 + [0.9, 0.9, 0.1, 0.1, 0.9, 0.9],
                      choice=[by_name["C13"], by_name["C14"]])   # repair's two main refills
    calls = []
    real = optmod.repair

    def spy(*args, **kwargs):
        calls.append((args, kwargs))
        return real(*args, **kwargs)
    monkeypatch.setattr(optmod, "repair", spy)
    child = crossover_constrained(pa, pb, db, rng, mand)
    assert len(calls) == 1
    assert calls[0][1] == {"main_target": 40, "side_target": 7}
    assert validate_deck(child, db) == []
    assert sum(child.main.values()) == 40 and sum(child.sideboard.values()) == 7
    # the REAL repair() refilled MAIN first (C13, C14 up to 3/1 copies) and left the
    # sideboard untouched — the sequential main-first order, completed exactly.
    assert child.main["C13"] == 3 and child.main["C14"] == 1
    assert child.sideboard == {"C14": 2, "C15": 3, "C16": 2}


# -- row 34 ------------------------------------------------------------------
# stage3 CLI dispatch (v59 §7.6): the stage3 subcommand parses
# --out/--seed/--population/--generations/--legends (1-3 entries) and routes them,
# in order, to stage3(). The in-process Optimiser run is replaced by a spy so the
# tests exercise only argparse routing and argument forwarding — no run, no writes.
def test_stage3_cli_dispatch_single_legend(monkeypatch):
    import baseline_harness as bh
    calls = []

    def spy(out_dir, seed, population, generations, legends):
        calls.append(dict(out_dir=out_dir, seed=seed, population=population,
                          generations=generations, legends=legends))

    monkeypatch.setattr(bh, "stage3", spy)
    out = str(pathlib.Path("C:/temp/stage3_dispatch_out"))
    bh.main(["stage3", "--out", out, "--seed", "11", "--population", "8",
             "--generations", "3", "--legends", VCE])
    assert calls == [dict(out_dir=pathlib.Path(out), seed=11, population=8,
                          generations=3, legends=[VCE])]


def test_stage3_cli_dispatch_three_legends(monkeypatch):
    import baseline_harness as bh
    calls = []

    def spy(out_dir, seed, population, generations, legends):
        calls.append(dict(out_dir=out_dir, seed=seed, population=population,
                          generations=generations, legends=legends))

    monkeypatch.setattr(bh, "stage3", spy)
    out = str(pathlib.Path("C:/temp/stage3_dispatch_out3"))
    bh.main(["stage3", "--out", out, "--seed", "1", "--population", "4",
             "--generations", "1", "--legends", VCE, HANAKO, GORO])
    assert calls == [dict(out_dir=pathlib.Path(out), seed=1, population=4,
                          generations=1, legends=[VCE, HANAKO, GORO])]


def test_stage3_refuses_non_empty_out_dir(tmp_path):
    # The non-empty guard (v59 §7.6) runs at stage3 entry, BEFORE any optimiser
    # construction or write: a pre-existing file in out_dir is rejected outright.
    import baseline_harness as bh
    s3dir = tmp_path / "s3"
    (s3dir / "junk").mkdir(parents=True)
    with pytest.raises(FileExistsError, match="not empty"):
        bh.stage3(s3dir, 1, 4, 1, [VCE])
    assert [p.name for p in s3dir.iterdir()] == ["junk"]   # nothing new was created or modified


# =============================================================================
# E7 state-aware sideboard harness (v1) — T5, T6', T7, T9, T10, T11, T12
# (T1, T2, T3, T4, T8 live in tests/test_match.py)
#
# Scope: the frozen DecisionRecord value object (canonical serialisation) and
# the StateAwareSideboard wrapper's audit + provenance surface. These tests do
# NOT assert that the wrapper makes state-aware decisions (that is the
# T6-blocked v2 increment, specs/E7.md §11) and do NOT complete brief §10.3.
# =============================================================================
class _Auditor:
    """A minimal caller-owned auditor: appends records in call order."""
    def __init__(self):
        self.recs = []
    def record(self, r):
        self.recs.append(r)


def _e7_base(table=None):
    return TableSideboard(table or MatchupTable(prior=4), min_gain=0.0, max_moves=7)


def _e7_deck(seed=901):
    return decks(1, seed)[0]


def test_e7_t5_decision_record_frozen_and_value_equal():
    """T5 — DecisionRecord is frozen (reassignment/deletion raise) and value-equal for equal inputs."""
    db = get_db()
    d = _e7_deck()
    base = _e7_base()
    ms = {"game_no": 2, "my_score": 1, "opp_score": 0, "opp_legends_known": True}
    col = _Auditor()
    StateAwareSideboard(base, rule=ID, auditor=col).plan(db, d, d.legends, match_state=ms)
    r = col.recs[0]
    for field in ("game_no", "my_score", "opp_score", "opp_legends",
                  "opp_legends_known", "base_decision", "rule", "reason", "final_deck"):
        with pytest.raises(AttributeError):
            setattr(r, field, "X")
    with pytest.raises(AttributeError):
        del r.rule
    # value equality: a second, independently built record with the same inputs is equal
    col2 = _Auditor()
    StateAwareSideboard(base, rule=ID, auditor=col2).plan(db, d, d.legends, match_state=ms)
    assert col2.recs[0].canonical() == r.canonical()
    assert col2.recs[0] == r
    assert hash(col2.recs[0]) == hash(r)


def test_e7_t6p_canonical_serialisation_order_insensitive_pure():
    """T6' — canonical() is order-insensitive and a pure function of the record's inputs."""
    main = {"Card A": 3, "Card B": 2, "Card C": 1}
    side = {"Side X": 1, "Side Y": 1}
    legends = ["L1", "L2", "L3"]
    deck_a = Deck(legends=legends, main=dict(main), sideboard=dict(side))
    deck_b = Deck(legends=list(reversed(legends)),
                  main={k: main[k] for k in reversed(list(main))},
                  sideboard={k: side[k] for k in reversed(list(side))})
    # the canonical deck form is identical regardless of insertion order
    assert _canonical_deck(deck_a) == _canonical_deck(deck_b)

    def _mk(base_deck, legends_in):
        return DecisionRecord(game_no=1, my_score=0, opp_score=0, opp_legends=legends_in,
                              opp_legends_known=True, base_decision=base_deck, rule=ID,
                              reason="identity: delegated", final_deck=base_deck)

    rec_a = _mk(deck_a, ["L3", "L1", "L2"])
    rec_b = _mk(deck_b, list(legends))
    assert rec_a.canonical() == rec_b.canonical()
    assert rec_a == rec_b
    # pure: repeated calls are stable and independent of any external state
    assert rec_a.canonical() == rec_a.canonical() == rec_b.key()


def test_e7_t7_auditor_one_record_per_call_none_on_failure():
    """T7 — the caller-owned auditor gets exactly one record per successful plan() call;
    a raising base propagates unmodified and produces no record."""
    db = get_db()
    d = _e7_deck(902)
    base = _e7_base()
    ms = {"game_no": 3, "my_score": 1, "opp_score": 1, "opp_legends_known": True}
    col = _Auditor()
    w = StateAwareSideboard(base, rule=ID, auditor=col)
    w.plan(db, d, d.legends, match_state=ms)
    w.plan(db, d, d.legends)                        # historical three-arg path
    assert len(col.recs) == 2
    assert all(isinstance(r, DecisionRecord) for r in col.recs)
    # without an auditor the wrapper creates no collector of its own (zero-overhead path)
    w_plain = StateAwareSideboard(base, rule=ID)
    w_plain.plan(db, d, d.legends, match_state=ms)
    assert w_plain.auditor is None and not hasattr(w_plain, "records")

    class _Boom:
        def plan(self, db, deck, opp, *, match_state=None):
            raise RuntimeError("base boom")

    col2 = _Auditor()
    with pytest.raises(RuntimeError):
        StateAwareSideboard(_Boom(), rule=ID, auditor=col2).plan(db, d, d.legends, match_state=ms)
    assert col2.recs == []                          # no decision was made -> nothing to record


def test_e7_t9_identity_property_provenance():
    """T9 — identity() reports wrapper name, rule, auditor-attached, base policy and
    the base's own identity when the base exposes one. Provenance only."""
    w = StateAwareSideboard(_e7_base(), rule=ID)
    ident = w.identity
    assert ident["policy"] == "StateAwareSideboard"
    assert ident["rule"] == ID
    assert ident["auditor_attached"] is False
    assert ident["base_policy"] == "TableSideboard"
    assert ident["base_identity"] is None           # TableSideboard carries no identity

    assert StateAwareSideboard(_e7_base(), rule=ID, auditor=_Auditor()).identity["auditor_attached"] is True

    # a base that exposes its own identity (FastSideboard) has it delegated through
    fast = FastSideboard(MatchupTable(prior=2), min_gain=0.01, max_moves=3)
    w3 = StateAwareSideboard(fast, rule=ID)
    assert w3.identity["base_policy"] == "FastSideboard"
    assert w3.identity["base_identity"] == fast.identity


def test_e7_t10_record_fields_complete_and_canonical_expected():
    """T10 — a record carries all four §10.3 inputs plus base decision, rule, reason, final
    deck, and its canonical() form equals a manually constructed expected form."""
    db = get_db()
    d = _e7_deck(903)
    base = _e7_base()
    ms = {"game_no": 2, "my_score": 1, "opp_score": 0, "opp_legends_known": True}
    col = _Auditor()
    final = StateAwareSideboard(base, rule=ID, auditor=col).plan(db, d, d.legends, match_state=ms)
    r = col.recs[0]
    for field in ("game_no", "my_score", "opp_score", "opp_legends",
                  "opp_legends_known", "base_decision", "rule", "reason", "final_deck"):
        assert field in DecisionRecord.__slots__, f"missing field {field!r}"
    expected = (
        2,                                          # game_no
        1,                                          # my_score
        0,                                          # opp_score
        tuple(sorted(d.legends)),                   # opp_legends (sorted)
        True,                                       # opp_legends_known
        r.base_decision,                            # base decision (canonicalised at construction)
        "ID",                                       # rule
        "identity: delegated to the base policy unchanged (E7 v1 non-interference rule)",
        r.final_deck,                               # final deck (canonicalised at construction)
    )
    assert r.canonical() == expected
    # identity rule: the final deck IS the base decision (no re-ranking, no extra move)
    assert r.base_decision == r.final_deck
    # and the canonical form really is the raw deck, order-insensitively:
    assert r.final_deck == _canonical_deck(final)


def test_e7_t11_fresh_vs_reused_audit_determinism():
    """T11 — fresh vs reused wrapper instances (same table state, same inputs, deterministic
    record order) produce identical canonical serialisations under independently controlled,
    caller-owned auditors. Auditor lifecycle (accumulated records, instance identity, internal
    order) must not create a false difference (specs/E7.md §0 clarification 2, load-bearing)."""
    db = get_db()
    d = _e7_deck(904)
    table = MatchupTable(prior=4)                    # one shared table = "same table state"
    ms = {"game_no": 2, "my_score": 1, "opp_score": 0, "opp_legends_known": True}

    aud_fresh, aud_reused = _Auditor(), _Auditor()  # two independent caller-owned auditors
    fresh = StateAwareSideboard(TableSideboard(table, min_gain=0.0, max_moves=7),
                                rule=ID, auditor=aud_fresh)
    reused = StateAwareSideboard(TableSideboard(table, min_gain=0.0, max_moves=7),
                                 rule=ID, auditor=aud_reused)

    # reused: the same inputs are planned twice -> two records, in deterministic call order
    reused.plan(db, d, d.legends, match_state=ms)
    reused.plan(db, d, d.legends, match_state=ms)
    # fresh: one record
    fresh.plan(db, d, d.legends, match_state=ms)

    r_fresh = aud_fresh.recs[0]
    r_reused_1, r_reused_2 = aud_reused.recs
    assert r_fresh.canonical() == r_reused_1.canonical() == r_reused_2.canonical()
    assert r_fresh == r_reused_1 == r_reused_2

    # auditor lifecycle must not create a false difference: even after the reused
    # auditor accumulates further records, its earlier records are unchanged
    reused.plan(db, d, d.legends, match_state=ms)   # third accumulated record
    assert len(aud_reused.recs) == 3 and len(aud_fresh.recs) == 1
    assert aud_reused.recs[0].canonical() == r_fresh.canonical()
    assert aud_reused.recs[0] == r_fresh


def test_e7_t12_export_and_match_state_routing():
    """T12 — package export works and the match loop routes the wrapper through the
    state-capable path (its plan() signature carries match_state)."""
    from ctcg.optim import StateAwareSideboard as S, DecisionRecord as D, ID as I
    assert S is StateAwareSideboard and D is DecisionRecord and I == ID
    from ctcg.sim.match import _plan_supports_match_state
    assert _plan_supports_match_state(StateAwareSideboard(_e7_base(), rule=ID)) is True

    # and a genuinely state-unaware base is still detected as such (no false positives)
    class _Three:
        def plan(self, db, deck, opp):
            return deck

    assert _plan_supports_match_state(_Three()) is False
