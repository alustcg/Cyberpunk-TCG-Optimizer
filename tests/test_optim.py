import json
import random

import pytest

from ctcg.cards import CardType, validate_deck
from ctcg.cards.deckgen import random_deck
from ctcg.engine import Game
from ctcg.optim.genome import crossover, diff, key, mutate, repair
from ctcg.optim.matchup import MatchupTable, NoSideboard, TableSideboard
from ctcg.optim.optimiser import Config, Optimiser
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
        assert 40 <= sum(cur.main.values()) <= 50 and sum(cur.sideboard.values()) == 7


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
    db = get_db()
    d = decks(1, 4)[0]
    main_card, side_card = next(iter(d.main)), next(iter(d.sideboard))
    t = MatchupTable(prior=2)
    for _ in range(40):
        t.add_game({"a": (side_card,), "la": ("Me",), "b": (), "lb": ("Opp",), "winner": 0})
        t.add_game({"a": (main_card,), "la": ("Me",), "b": (), "lb": ("Opp",), "winner": 1})
    new = TableSideboard(t, min_gain=0.05).plan(db, d, ["Opp"])
    assert side_card in new.main and new.main.get(main_card, 0) < d.main[main_card]
    assert sum(new.main.values()) == sum(d.main.values()) and validate_deck(new, db) == []
    assert TableSideboard(t).plan(db, d, ["Different Legend"]).main == d.main        # no opinion: no swaps
    assert NoSideboard().plan(db, d, ["Opp"]) is d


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
            new = TableSideboard(t, min_gain=min_gain).plan(db, deck, ["Opp"])
            assert sideboarding_problems(deck, new) == []


def test_planner_may_add_or_cut_cards_when_the_signal_is_strong():
    db = get_db()
    deck = decks(1, 22)[0]
    s_card = next(iter(deck.sideboard))
    t = MatchupTable(prior=1)
    for _ in range(60):
        t.add_game({"a": (s_card,), "la": (), "b": (), "lb": ("Opp",), "winner": 0})
        t.add_game({"a": ("Filler",), "la": (), "b": (), "lb": ("Opp",), "winner": 1})
    new = TableSideboard(t, min_gain=0.01, max_moves=1).plan(db, deck, ["Opp"])
    assert sum(new.main.values()) in (40, 41)                      # a swap or an extra card, both legal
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
    cut = TableSideboard(t2, min_gain=0.01, max_moves=1).plan(db, roomy, ["Opp"])
    assert cut.main.get(bad, 0) < roomy.main[bad]                      # the bad card came out (swap or cut)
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
