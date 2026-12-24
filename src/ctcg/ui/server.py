"""Local web app: card browser, deck builder, game viewer and optimiser dashboard.

    python -m ctcg.ui            # then open http://127.0.0.1:8765  (opens automatically)

Everything runs on this machine. The server only listens on 127.0.0.1.
"""
from __future__ import annotations
import argparse
import csv
import json
import mimetypes
import os
import random
import re
import subprocess
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from ..agents import make_agent
from ..cards import CardDB, Deck, load_cards, ram_limits, validate_deck
from ..cards.deckgen import legal_pool, random_deck
from ..cards.deckio import deck_from_dict, deck_to_dict
from .trace import ExplanationError, play_traced

STATIC = Path(__file__).parent / "static"
SAFE = re.compile(r"[^A-Za-z0-9 _.\-]")


def safe_name(name: str) -> str:
    name = SAFE.sub("", name or "").strip()[:60]
    if not name or name.startswith("."):
        raise ValueError("invalid name")
    return name


class App:
    """State and logic behind the HTTP handlers (kept apart so it can be tested without a socket)."""

    def __init__(self, data_dir: str | Path, results_dir: str | Path | None = None) -> None:
        self.data_dir = Path(data_dir)
        self.db: CardDB = load_cards(self.data_dir)
        self.decks_dir = self.data_dir / "decks"
        self.models_dir = self.data_dir / "models"
        self.results_dir = Path(results_dir) if results_dir else self.data_dir.parent / "results"
        self.procs: dict[str, subprocess.Popen] = {}
        self.lock = threading.Lock()

    # ---------------------------------------------------------------- cards
    def cards(self) -> list[dict]:
        out = []
        for c in self.db.cards.values():
            img = self.db.image_path(c)
            out.append({"id": c.card_id, "name": c.full_name, "title": c.name, "subtitle": c.subtitle,
                        "type": c.card_type.value, "cost": c.cost, "power": c.power, "ram": c.ram_value,
                        "colour": c.ram_colour.value if c.ram_colour else None, "traits": list(c.traits),
                        "keywords": list(c.keywords), "text": c.rules_text, "sell": c.sell_tag,
                        "image": bool(img and img.exists())})
        return sorted(out, key=lambda d: (d["type"], d["name"]))

    def card_image(self, card_id: str) -> tuple[bytes, str]:
        c = self.db.cards.get(card_id)
        if c:
            p = self.db.image_path(c)
            if p and p.exists():
                return p.read_bytes(), "image/png"
        name = (c.full_name if c else card_id).replace("&", "&amp;").replace("<", "&lt;")
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="220" height="307" viewBox="0 0 220 307">'
               f'<rect width="220" height="307" rx="12" fill="#1b1f2a" stroke="#00e5ff" stroke-width="3"/>'
               f'<text x="110" y="150" fill="#e8f7ff" font-family="sans-serif" font-size="15" text-anchor="middle">{name}</text>'
               f'<text x="110" y="180" fill="#7a8aa0" font-family="sans-serif" font-size="12" text-anchor="middle">no image</text></svg>')
        return svg.encode(), "image/svg+xml"

    # ----------------------------------------------------------------- decks
    def _deck_path(self, name: str) -> Path:
        return self.decks_dir / f"{safe_name(name)}.json"

    def list_decks(self) -> list[dict]:
        out = []
        if self.decks_dir.exists():
            for p in sorted(self.decks_dir.glob("*.json")):
                try:
                    d = json.loads(p.read_text(encoding="utf-8"))
                    deck = deck_from_dict(d)
                    out.append({"name": p.stem, "legends": deck.legends, "main": sum(deck.main.values()),
                                "side": sum(deck.sideboard.values()),
                                "legal": not validate_deck(deck, self.db)})
                except Exception:
                    continue
        return out

    def get_deck(self, name: str) -> dict:
        return {"name": safe_name(name), **json.loads(self._deck_path(name).read_text(encoding="utf-8"))}

    def save_deck(self, name: str, deck: dict) -> dict:
        d = deck_from_dict(deck)
        self.decks_dir.mkdir(parents=True, exist_ok=True)
        self._deck_path(name).write_text(json.dumps(deck_to_dict(d), indent=1, ensure_ascii=False), encoding="utf-8")
        return {"saved": safe_name(name)}

    def delete_deck(self, name: str) -> dict:
        p = self._deck_path(name)
        if p.exists():
            p.unlink()
        return {"deleted": safe_name(name)}

    def check_deck(self, deck: dict) -> dict:
        d = deck_from_dict(deck)
        issues = [str(i) for i in validate_deck(d, self.db)]
        legends = [self.db.get(n) for n in d.legends if self.db.get(n)]
        limits = ram_limits(legends) if legends else {}
        by_type: dict[str, int] = {}
        for n, k in d.main.items():
            c = self.db.get(n)
            if c:
                by_type[c.card_type.value] = by_type.get(c.card_type.value, 0) + k
        curve: dict[str, int] = {}
        for n, k in d.main.items():
            c = self.db.get(n)
            if c and c.cost is not None:
                curve[str(min(c.cost, 9))] = curve.get(str(min(c.cost, 9)), 0) + k
        return {"legal": not issues, "issues": issues, "main": sum(d.main.values()), "side": sum(d.sideboard.values()),
                "ram_limits": {k.value: v for k, v in limits.items()}, "by_type": by_type, "curve": curve,
                "sellable": sum(k for n, k in d.main.items() if self.db.get(n) and self.db.get(n).can_be_sold_from_hand)}

    def random_deck(self, legends: list[str] | None, seed: int | None) -> dict:
        rng = random.Random(seed)
        chosen = [n for n in (legends or []) if self.db.get(n)]
        d = random_deck(self.db, rng, 40, 7, legends=chosen if len(chosen) == 3 else None)
        return deck_to_dict(d)

    def legal_cards(self, legends: list[str]) -> list[str]:
        if len(legends) != 3:
            return []
        return [c.full_name for c in legal_pool(self.db, legends)]

    def _resolve_deck(self, ref) -> Deck:
        if isinstance(ref, dict):
            if "main" in ref:
                return deck_from_dict(ref)
            ref = ref.get("name")
        if isinstance(ref, str) and ref.startswith("random"):
            return deck_from_dict(self.random_deck(None, int(ref.split(":")[1]) if ":" in ref else None))
        return deck_from_dict(self.get_deck(ref))

    # ----------------------------------------------------------------- agents
    def agents(self) -> list[str]:
        out = ["random", "greedy", "greedy:2", "mc:4:1:5", "abdw:2"]
        if self.models_dir.exists():
            for p in sorted(self.models_dir.glob("*.json")):
                out += [f"greedy@{p}", f"mc:4:1:5@{p}", f"abdw:2@{p}"]
        return out

    # ------------------------------------------------------------------- game
    def play_game(self, body: dict) -> dict:
        d0, d1 = self._resolve_deck(body["deck0"]), self._resolve_deck(body["deck1"])
        for d in (d0, d1):
            bad = validate_deck(d, self.db)
            if bad:
                raise ValueError("illegal deck: " + "; ".join(map(str, bad[:3])))
        for spec in (body.get("agent0", "greedy"), body.get("agent1", "greedy")):
            make_agent(spec, 0)                         # fail early on a bad spec
        first = body.get("first")
        return play_traced(self.db, d0, d1, body.get("agent0", "greedy"), body.get("agent1", "greedy"),
                           int(body.get("seed", 1)), None if first in (None, "", "random") else int(first),
                           bool(body.get("explain", False)))

    # -------------------------------------------------------------- optimiser
    def _run_dir(self, name: str) -> Path:
        return self.results_dir / "optim" / safe_name(name)

    def _alive(self, name: str) -> bool:
        pr = self.procs.get(name)
        return bool(pr and pr.poll() is None)

    def optim_runs(self) -> list[dict]:
        base = self.results_dir / "optim"
        out = []
        if base.exists():
            for d in sorted(base.iterdir()):
                if d.is_dir():
                    hist = self._history(d)
                    out.append({"name": d.name, "running": self._alive(d.name), "generations": len(hist),
                                "best": hist[-1]["best"] if hist else None, "done": (d / "best_deck.json").exists()})
        return out

    @staticmethod
    def _history(d: Path) -> list[dict]:
        p = d / "history.csv"
        if not p.exists():
            return []
        rows = []
        with open(p, newline="", encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                rows.append({k: (float(v) if v not in ("", None) and k != "generation" else
                                 (int(v) if v else None) if k == "generation" else None) for k, v in r.items()})
        return rows

    def optim_run(self, name: str) -> dict:
        d = self._run_dir(name)
        out = {"name": d.name, "running": self._alive(d.name), "history": self._history(d), "best": None, "report": ""}
        if (d / "best_deck.json").exists():
            out["best"] = json.loads((d / "best_deck.json").read_text(encoding="utf-8"))
        else:                                               # not finished: show the current leader
            gens = sorted(d.glob("gen_*.json"))
            if gens:
                g = json.loads(gens[-1].read_text(encoding="utf-8"))
                out["best"] = {"best_deck": g["best_deck"], "partial": True}
        if (d / "report.md").exists():
            out["report"] = (d / "report.md").read_text(encoding="utf-8")
        log = d / "run.log"
        out["log"] = log.read_text(encoding="utf-8", errors="replace")[-3000:] if log.exists() else ""
        return out

    def optim_start(self, body: dict) -> dict:
        name = safe_name(body.get("name") or f"run{len(self.optim_runs()) + 1}")
        if self._alive(name):
            raise ValueError("that run is already running")
        out = self._run_dir(name)
        out.mkdir(parents=True, exist_ok=True)
        keys = ["population", "offspring", "generations", "gauntlet", "matches", "holdout", "holdout-every",
                "holdout-matches", "hof", "seed"]
        cmd = [sys.executable, "-m", "ctcg.optim.optimiser", "--data", str(self.data_dir),
               "--fmt", "bo1" if body.get("fmt") == "bo1" else "bo3", "--agent", str(body.get("agent", "greedy")),
               "--out", str(out), "--no-paired-report"]
        make_agent(str(body.get("agent", "greedy")), 0)
        for k in keys:
            v = body.get(k.replace("-", "_"), body.get(k))
            if v not in (None, ""):
                cmd += [f"--{k}", str(int(v))]
        if body.get("workers"):
            cmd += ["--workers", str(int(body["workers"]))]
        if body.get("resume"):
            cmd.append("--resume")
        env = dict(os.environ)
        env["PYTHONPATH"] = str(Path(__file__).resolve().parents[2]) + os.pathsep + env.get("PYTHONPATH", "")
        log = open(out / "run.log", "ab")
        with self.lock:
            self.procs[name] = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, env=env)
        return {"started": name, "command": " ".join(cmd)}

    def optim_stop(self, name: str) -> dict:
        pr = self.procs.get(name)
        if pr and pr.poll() is None:
            pr.terminate()
        return {"stopped": name}


def make_handler(app: App):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):                      # keep the console quiet
            pass

        def _send(self, code: int, body: bytes, ctype: str = "application/json") -> None:
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _json(self, obj, code: int = 200) -> None:
            self._send(code, json.dumps(obj, ensure_ascii=False).encode("utf-8"))

        def _body(self) -> dict:
            n = int(self.headers.get("Content-Length") or 0)
            return json.loads(self.rfile.read(n) or b"{}") if n else {}

        def do_GET(self):
            u = urlparse(self.path)
            q = {k: v[0] for k, v in parse_qs(u.query).items()}
            try:
                if u.path in ("/", "/index.html"):
                    return self._send(200, (STATIC / "index.html").read_bytes(), "text/html; charset=utf-8")
                if u.path.startswith("/static/"):
                    f = (STATIC / u.path[len("/static/"):]).resolve()
                    if STATIC.resolve() in f.parents and f.is_file():
                        return self._send(200, f.read_bytes(), mimetypes.guess_type(str(f))[0] or "text/plain")
                    return self._json({"error": "not found"}, 404)
                routes = {
                    "/api/info": lambda: {"data": str(app.data_dir), "cards": len(app.db),
                                          "images": sum(1 for c in app.db.cards.values()
                                                        if app.db.image_path(c) and app.db.image_path(c).exists())},
                    "/api/cards": app.cards, "/api/decks": app.list_decks, "/api/agents": app.agents,
                    "/api/deck": lambda: app.get_deck(q["name"]),
                    "/api/optim/runs": app.optim_runs, "/api/optim/run": lambda: app.optim_run(q["name"]),
                }
                if u.path == "/api/card_image":
                    data, ctype = app.card_image(q.get("id", ""))
                    return self._send(200, data, ctype)
                if u.path in routes:
                    return self._json(routes[u.path]())
                self._json({"error": "not found"}, 404)
            except FileNotFoundError:
                self._json({"error": "not found"}, 404)
            except Exception as e:
                self._json({"error": str(e)}, 400)

        def do_POST(self):
            u = urlparse(self.path)
            try:
                b = self._body()
                routes = {
                    "/api/deck": lambda: app.save_deck(b["name"], b["deck"]),
                    "/api/deck/delete": lambda: app.delete_deck(b["name"]),
                    "/api/deck/check": lambda: app.check_deck(b["deck"]),
                    "/api/deck/random": lambda: app.random_deck(b.get("legends"), b.get("seed")),
                    "/api/deck/legal": lambda: {"cards": app.legal_cards(b.get("legends", []))},
                    "/api/game/play": lambda: app.play_game(b),
                    "/api/optim/start": lambda: app.optim_start(b),
                    "/api/optim/stop": lambda: app.optim_stop(b["name"]),
                }
                if u.path in routes:
                    return self._json(routes[u.path]())
                self._json({"error": "not found"}, 404)
            except ExplanationError as e:
                self._json({"error": str(e)}, 500)                # a failed explanation is a server error, not a bad request
            except Exception as e:
                self._json({"error": str(e)}, 400)
    return Handler


def serve(data_dir: str | Path, port: int = 8765, open_browser: bool = True, results_dir=None) -> None:
    app = App(data_dir, results_dir)
    srv = ThreadingHTTPServer(("127.0.0.1", port), make_handler(app))
    url = f"http://127.0.0.1:{port}"
    print(f"Cyberpunk TCG Optimizer running at {url}  (Ctrl+C to stop)")
    if open_browser:
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        for name, pr in app.procs.items():
            if pr.poll() is None:
                pr.terminate()
        srv.server_close()


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="Cyberpunk TCG Optimizer - local app")
    ap.add_argument("--data", default=str(Path(__file__).resolve().parents[3] / "data"))
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--no-browser", action="store_true")
    a = ap.parse_args(argv)
    serve(a.data, a.port, not a.no_browser)


if __name__ == "__main__":
    main()
