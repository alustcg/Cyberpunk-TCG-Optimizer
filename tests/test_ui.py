import json
import math
import os
import shutil
import subprocess
import threading
import time
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

from ctcg.agents import GreedyAgent, make_agent
from ctcg.agents.common import WeightedEval
from ctcg.engine import Game
from ctcg.ui.describe import describe_action, snapshot
from ctcg.ui.server import App, make_handler, safe_name
from ctcg.ui.trace import ExplanationError, explain_scores
from helpers import DATA, table


@pytest.fixture()
def app(tmp_path):
    data = tmp_path / "data"
    shutil.copytree(DATA, data, ignore=shutil.ignore_patterns("decks", "models", "card_images"))
    return App(data, tmp_path / "results")


@pytest.fixture()
def server(app):
    srv = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(app))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()


def get(base, path):
    return json.loads(urllib.request.urlopen(base + path).read())


def post(base, path, body):
    req = urllib.request.Request(base + path, json.dumps(body).encode(), {"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(req).read())


def error_of(fn):
    try:
        fn()
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())
    raise AssertionError("expected an HTTP error")


def test_card_list_and_image_fallback(app):
    cards = app.cards()
    assert len(cards) == 150 and {"id", "name", "type", "text", "sell", "image"} <= set(cards[0])
    data, ctype = app.card_image(cards[0]["id"])
    assert ctype == "image/svg+xml" and b"no image" in data           # no images in the test folder
    (app.data_dir / "card_images").mkdir()
    (app.data_dir / "card_images" / Path(app.db.cards[cards[0]["id"]].image_file).name).write_bytes(b"\x89PNG")
    assert app.card_image(cards[0]["id"])[1] == "image/png"


def test_deck_save_load_delete_check(app):
    deck = app.random_deck(None, 5)
    chk = app.check_deck(deck)
    assert chk["legal"] and chk["main"] == 40 and chk["side"] == 7 and set(chk["ram_limits"]) == {"Red", "Green", "Blue", "Yellow"}
    app.save_deck("My Deck 1", deck)
    assert app.list_decks()[0]["name"] == "My Deck 1" and app.list_decks()[0]["legal"]
    assert app.get_deck("My Deck 1")["main"] == deck["main"]
    bad = dict(deck); bad["main"] = {**deck["main"], "Nonexistent Card": 4}
    assert not app.check_deck(bad)["legal"]
    app.delete_deck("My Deck 1")
    assert app.list_decks() == []
    assert len(app.legal_cards(deck["legends"])) > 40 and app.legal_cards(deck["legends"][:2]) == []


def test_random_deck_can_keep_chosen_legends(app):
    d1 = app.random_deck(None, 1)
    d2 = app.random_deck(d1["legends"], 2)
    assert d2["legends"] == d1["legends"] and app.check_deck(d2)["legal"]


def test_names_are_sanitised(app):
    assert safe_name("my/deck:1*") == "mydeck1"
    for bad in ("../../etc/passwd", "", "..", ".hidden", "///"):      # path tricks are rejected, not just cleaned
        with pytest.raises(ValueError):
            safe_name(bad)
    with pytest.raises(ValueError):
        app.save_deck("", app.random_deck(None, 1))


def test_play_game_returns_a_replayable_trace(app):
    t = app.play_game({"deck0": "random:1", "deck1": "random:2", "agent0": "random", "agent1": "random", "seed": 3})
    assert t["result"] and len(t["frames"]) > 20
    f0, last = t["frames"][0], t["frames"][-1]
    assert f0["phase"] == "mulligan" and last["phase"] == "ended" and "Game over" in last["action"]
    st = f0["state"]
    assert len(st["players"]) == 2 and len(st["players"][0]["hand"]) == 6
    assert all("action" in f and "state" in f for f in t["frames"])


def test_play_game_can_explain_greedy_decisions(app):
    t = app.play_game({"deck0": "random:1", "deck1": "random:2", "agent0": "greedy", "agent1": "random", "seed": 3,
                       "explain": True})
    scored = [f for f in t["frames"] if f.get("scores")]
    assert scored and all(any(s["chosen"] for s in f["scores"]) or len(f["scores"]) == 8 for f in scored[:5])


def test_play_game_rejects_bad_input(app):
    with pytest.raises(ValueError):
        app.play_game({"deck0": "random:1", "deck1": "random:2", "agent0": "nonsense"})
    illegal = {"legends": app.random_deck(None, 1)["legends"], "main": {"Nope": 40}, "sideboard": {}}
    with pytest.raises(ValueError):
        app.play_game({"deck0": illegal, "deck1": "random:2"})


def test_http_routes_and_errors(server):
    assert b"CYBERPUNK" in urllib.request.urlopen(server + "/").read()
    assert b"use strict" in urllib.request.urlopen(server + "/static/app.js").read()
    assert get(server, "/api/info")["cards"] == 150
    assert len(get(server, "/api/cards")) == 150
    assert "greedy" in get(server, "/api/agents")
    d = post(server, "/api/deck/random", {"seed": 4})
    assert post(server, "/api/deck/check", {"deck": d})["legal"]
    post(server, "/api/deck", {"name": "web", "deck": d})
    assert get(server, "/api/decks")[0]["name"] == "web" and get(server, "/api/deck?name=web")["main"] == d["main"]
    code, body = error_of(lambda: get(server, "/api/nothing"))
    assert code == 404
    code, body = error_of(lambda: get(server, "/static/../../README.md"))
    assert code == 404
    code, body = error_of(lambda: post(server, "/api/game/play", {"deck0": "random", "deck1": "random", "agent0": "bad"}))
    assert code == 400 and "error" in body


def test_optimiser_can_be_started_from_the_app(app):
    r = app.optim_start({"name": "t1", "agent": "random", "fmt": "bo3", "population": 3, "offspring": 3,
                         "generations": 2, "gauntlet": 2, "matches": 1, "holdout": 2, "holdout_matches": 1, "workers": 1})
    assert r["started"] == "t1"
    for _ in range(300):
        if not app._alive("t1"):
            break
        time.sleep(0.2)
    run = app.optim_run("t1")
    assert not run["running"] and len(run["history"]) == 2 and run["best"] and "Optimiser report" in run["report"]
    assert app.optim_runs()[0]["done"] and app.optim_runs()[0]["generations"] == 2
    assert run["history"][0]["generation"] == 1 and 0 <= run["history"][0]["best"] <= 1


def test_browser_smoke_test_if_node_and_jsdom_are_available(app, server):
    node = shutil.which("node")
    if not node:
        pytest.skip("node not installed")
    candidates = [os.environ.get("NODE_PATH", ""), str(Path(__file__).parent / "ui" / "node_modules")]
    path = next((c for c in candidates if c and (Path(c) / "jsdom").exists()), None)
    if not path:
        pytest.skip("jsdom not installed (cd tests/ui && npm install)")
    r = subprocess.run([node, str(Path(__file__).parent / "ui" / "ui_smoke.js"), server], capture_output=True, text=True,
                       env={**os.environ, "NODE_PATH": path}, timeout=280)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "ALL UI CHECKS PASSED" in r.stdout


# ------------------------------------------------- explanation safety (Step 3)

def test_explanation_runs_on_a_copy_and_preserves_the_live_game():
    g = table(3, 0)
    agent = GreedyAgent(seed=11)
    acts = g.legal_actions()
    assert len(acts) > 1
    choice = agent.choose(g, acts)
    before = (snapshot(g), g.rng.getstate(), agent.rng.getstate(), agent.policy.rng.getstate())
    out = explain_scores(agent, g, acts[:20], choice, 4)
    after = (snapshot(g), g.rng.getstate(), agent.rng.getstate(), agent.policy.rng.getstate())
    assert before == after                                            # the live game and the agent's luck are untouched
    assert 1 <= len(out) <= 8
    assert all({"action", "score", "chosen"} <= set(s) and isinstance(s["score"], float) for s in out)
    assert any(s["chosen"] for s in out) or len(out) == 8          # the pick is shown unless it fell outside the top 8
    # and the scores are exactly what the agent's own scoring gives on an equal copy, from equal streams
    ref = GreedyAgent(seed=11)
    ref.rng.setstate(before[2])
    ref.policy.rng.setstate(before[3])
    expected = sorted(ref.score_actions(g.clone(), acts[:20]), key=lambda t: -t[0])[:8]
    assert [(s["score"], s["action"]) for s in out] == [(round(float(s), 2), describe_action(g, a)) for s, a in expected]


def test_explanation_burns_no_live_rng():
    g = table(3, 0)
    agent = GreedyAgent(seed=11, n_det=2)
    acts = g.legal_actions()
    choice = agent.choose(g, acts)
    before = (g.rng.getstate(), agent.rng.getstate(), agent.policy.rng.getstate())
    for frame in (0, 1, 2):                                           # several frames' worth of explanations
        out = explain_scores(agent, g, acts[:20], choice, frame)
        assert out
    assert (g.rng.getstate(), agent.rng.getstate(), agent.policy.rng.getstate()) == before


def test_explanation_failure_is_typed_and_recorded_on_the_frame(monkeypatch):
    g = table(3, 0)
    agent = GreedyAgent(seed=11)
    acts = g.legal_actions()
    choice = agent.choose(g, acts)
    before = (snapshot(g), g.rng.getstate(), agent.rng.getstate(), agent.policy.rng.getstate())

    def boom(self, game, p):
        raise RuntimeError("injected evaluator failure")
    monkeypatch.setattr(WeightedEval, "score", boom)
    with pytest.raises(ExplanationError) as ei:
        explain_scores(agent, g, acts[:20], choice, 7)
    assert ei.value.frame_index == 7                                  # recorded against the frame being built
    assert isinstance(ei.value.__cause__, RuntimeError)
    assert "frame 7" in str(ei.value)
    assert (snapshot(g), g.rng.getstate(), agent.rng.getstate(), agent.policy.rng.getstate()) == before


def test_explanation_copy_failure_raises_instead_of_falling_back(monkeypatch):
    g = table(3, 0)
    agent = GreedyAgent(seed=11)
    acts = g.legal_actions()
    choice = agent.choose(g, acts)
    before = (snapshot(g), agent.rng.getstate(), agent.policy.rng.getstate())

    def no_clone(self):
        raise RuntimeError("injected deepcopy failure")
    monkeypatch.setattr(Game, "clone", no_clone)
    with pytest.raises(ExplanationError) as ei:
        explain_scores(agent, g, acts[:20], choice, 2)
    assert ei.value.frame_index == 2
    assert (snapshot(g), agent.rng.getstate(), agent.policy.rng.getstate()) == before


def test_explanation_restores_rng_when_scoring_fails_midway(monkeypatch):
    g = table(3, 0)
    agent = GreedyAgent(seed=11, n_det=2)
    acts = g.legal_actions()
    choice = agent.choose(g, acts)
    before = (g.rng.getstate(), agent.rng.getstate(), agent.policy.rng.getstate())
    real = WeightedEval.score
    calls = {"n": 0}

    def flaky(self, game, p):
        calls["n"] += 1
        if calls["n"] >= 3:                                           # fail after some real scoring work
            raise RuntimeError("injected mid-generation failure")
        return real(self, game, p)
    monkeypatch.setattr(WeightedEval, "score", flaky)
    with pytest.raises(ExplanationError) as ei:
        explain_scores(agent, g, acts[:20], choice, 3)
    assert calls["n"] >= 3                                            # it really got partway through scoring
    assert ei.value.frame_index == 3
    assert (g.rng.getstate(), agent.rng.getstate(), agent.policy.rng.getstate()) == before


# ---------------------------------------- explanation safety for the ABDW search (Step 4, C5)
# The depth-2+ agent has its own explanation path (genuine search values). It must keep the same
# guarantees as the greedy path (net-zero live game and RNG) and must never present the inherited
# Greedy scores as if they were ABDW scores.

def test_abdw_depth2_explanation_preserves_live_game_and_rng():
    g = table(3, 0)
    agent = make_agent("abdw:2", 11)
    acts = g.legal_actions()
    assert len(acts) > 1
    choice = agent.choose(g, acts)
    before = (snapshot(g), g.rng.getstate(), agent.rng.getstate(), agent.policy.rng.getstate())
    out = explain_scores(agent, g, acts[:20], choice, 4)
    after = (snapshot(g), g.rng.getstate(), agent.rng.getstate(), agent.policy.rng.getstate())
    assert before == after                                            # the live game and the agent's luck are untouched
    assert 1 <= len(out) <= 8
    assert all({"action", "score", "chosen"} <= set(s) and isinstance(s["score"], float) for s in out)
    assert any(s["chosen"] for s in out) or len(out) == 8


def test_abdw_depth2_explanation_is_genuine_search_not_inherited_greedy(monkeypatch):
    g = table(3, 0)
    agent = make_agent("abdw:2", 11)
    acts = g.legal_actions()
    assert len(acts) > 1
    sentinel = -987654.0

    def sentinel_score(self, game, actions, worlds=None):
        return [(sentinel, a) for a in actions]                       # if the depth-2 path routed through
    monkeypatch.setattr(GreedyAgent, "score_actions", sentinel_score)  # the inherited Greedy scorer, we'd see this
    out = agent.score_actions(g.clone(), acts)
    assert out and all(s != sentinel for s, _ in out), "depth-2 ABDW scores leaked the inherited Greedy scorer"
    assert all(math.isfinite(s) for s, _ in out), "ABDW depth-2 explanation scores must be genuine finite search values"


def test_http_explanation_failure_returns_500(server, monkeypatch):
    real = GreedyAgent.score_actions
    calls = {"n": 0}

    def flaky(self, game, actions, worlds=None):
        calls["n"] += 1
        if calls["n"] == 1:
            raise RuntimeError("injected explanation failure")
        return real(self, game, actions, worlds)
    monkeypatch.setattr(GreedyAgent, "score_actions", flaky)
    code, body = error_of(lambda: post(server, "/api/game/play",
                                      {"deck0": "random:1", "deck1": "random:2", "agent0": "greedy",
                                       "agent1": "random", "seed": 3, "explain": True}))
    assert code == 500
    assert "explanation failed on frame" in body["error"]
