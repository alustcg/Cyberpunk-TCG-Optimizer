import json
import random

from ctcg.agents import make_agent
from ctcg.agents.common import DEFAULT_WEIGHTS, HAND_EVAL, WeightedEval
from ctcg.agents.learned import HAND_IDX, LearnedEval
from ctcg.agents.features import NAMES, features
from ctcg.agents.tune import perturbed, tune
from ctcg.cards.deckgen import random_deck
from ctcg.engine import Game
from helpers import get_db


def some_games(n=3):
    db = get_db()
    rng = random.Random(4)
    for i in range(n):
        yield Game.new(db, random_deck(db, rng, 40, 7), random_deck(db, rng, 40, 7), seed=i)


def test_default_weighted_evaluation_matches_the_original_hand_tuned_numbers():
    for g in some_games():
        for p in (0, 1):
            assert abs(HAND_EVAL.score(g, p) - WeightedEval(DEFAULT_WEIGHTS).score(g, p)) < 1e-9
        assert abs(HAND_EVAL.score(g, 0) + HAND_EVAL.score(g, 1)) < 1e-9          # zero-sum
        assert features(g, 0)[HAND_IDX] == HAND_EVAL.score(g, 0)
    assert len(features(next(some_games(1)), 0)) == len(NAMES)


def test_changing_a_weight_changes_the_evaluation_and_the_tie_break_scales_with_it():
    g = next(some_games(1))
    from helpers import gig
    g.players[0].gigs.append(__import__("ctcg.engine", fromlist=["Gig"]).Gig(6, 3, 999))
    a = WeightedEval({"gig": 80.0})
    assert a.score(g, 0) - HAND_EVAL.score(g, 0) == 40.0 and a.pass_cost == 1.0


def test_perturbation_is_multiplicative_and_symmetric():
    theta = {"a": 2.0, "b": 10.0}
    d = {"a": 1.0, "b": -1.0}
    up, down = perturbed(theta, d, 0.5, 1), perturbed(theta, d, 0.5, -1)
    assert up["a"] > 2.0 > down["a"] and up["b"] < 10.0 < down["b"]
    assert abs(up["a"] * down["a"] - 4.0) < 1e-9


def test_a_tuned_weights_file_can_be_used_as_an_agent(tmp_path):
    p = tmp_path / "w.json"
    p.write_text(json.dumps({"eval_weights": {"gig": 55.0}}))
    agent = make_agent(f"greedy@{p}", 1)
    assert agent.ev.w["gig"] == 55.0 and agent.ev.w["hand"] == DEFAULT_WEIGHTS["hand"]


def test_tuner_runs_and_writes_weights(tmp_path):
    out = tmp_path / "t.json"
    res = tune(str(get_db().image_dir.parent), iterations=2, games=2, workers=1, seed=3, out=str(out),
               validate_games=2, log=lambda *a: None)
    saved = json.loads(out.read_text())
    assert set(saved["eval_weights"]) == set(DEFAULT_WEIGHTS) and len(saved["history"]) == 2
    assert 0.0 <= res["validation_score_vs_default"] <= 1.0
    assert all(v > 0 for v in saved["eval_weights"].values())          # zero-default features start from a small value


def test_learned_evaluator_with_zero_correction_equals_the_hand_score():
    zero = LearnedEval([0.0] * len(NAMES), 0.0, [0.0] * len(NAMES), [1.0] * len(NAMES), scale=1.0)
    for g in some_games():
        assert abs(zero.score(g, 0) - HAND_EVAL.score(g, 0) / 40.0) < 1e-9
    g = next(some_games(1))
    g._end_game(0, "gigs")
    assert zero.score(g, 0) > 100 and zero.score(g, 1) < -100          # a finished game outranks every position


def test_new_evaluation_features_default_to_zero_and_do_nothing():
    g = next(some_games(1))
    base = HAND_EVAL.score(g, 0)
    for k in ("ready_eddy", "ready_legend", "blocker", "adrenaline", "gear", "fixer_die"):
        assert DEFAULT_WEIGHTS[k] == 0.0
    from helpers import unit
    for p in (0, 1):
        g.players[p].eddies = []
    assert WeightedEval({"ready_eddy": 5.0}).score(g, 0) == HAND_EVAL.score(g, 0)       # no Eddies: no effect


def test_new_evaluation_features_value_what_they_describe():
    from helpers import table, unit
    g = table()
    u = unit(g, 0, "Blk", power=1, keywords=["Blocker", "Adrenaline"], gear=[1, 1])
    base = WeightedEval().score(g, 0)
    assert WeightedEval({"blocker": 2.0}).score(g, 0) - base == 2.0
    assert WeightedEval({"adrenaline": 1.5}).score(g, 0) - base == 1.5
    assert WeightedEval({"gear": 1.0}).score(g, 0) - base == 2.0
    u.spent = True
    assert WeightedEval({"blocker": 2.0}).score(g, 0) - WeightedEval().score(g, 0) == 0.0   # a spent Unit can't block
    for e in g.players[1].eddies:
        e.spent = True                                     # the rival has none ready, so the difference is visible
    ready = sum(1 for e in g.players[0].eddies if not e.spent)
    assert abs(WeightedEval({"ready_eddy": 0.5}).score(g, 0) - WeightedEval().score(g, 0) - 0.5 * ready) < 1e-9
    g.players[0].fixer = [4, 6]; g.players[1].fixer = []
    assert abs(WeightedEval({"fixer_die": 3.0}).score(g, 0) - WeightedEval().score(g, 0) - 6.0) < 1e-9
