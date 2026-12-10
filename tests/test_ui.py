import json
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

from ctcg.ui.server import App, make_handler, safe_name
from helpers import DATA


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
