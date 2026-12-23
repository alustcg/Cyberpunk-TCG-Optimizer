"""Round-robin tournaments between decks, spread over all CPU cores.

    python -m ctcg.sim.tournament --decks 16 --games 10 --agent greedy --workers 4
"""
from __future__ import annotations
import argparse
import json
import math
import os
import random
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

from ..agents import make_agent
from ..cards import CardDB, Deck, load_cards
from ..cards.deckgen import random_deck
from ..cards.deckio import deck_to_dict, save_decks
from ..engine import Game
from .runner import play_game

_DB_CACHE: dict[str, CardDB] = {}


def _db(data_dir: str) -> CardDB:
    if data_dir not in _DB_CACHE:
        _DB_CACHE[data_dir] = load_cards(data_dir)
    return _DB_CACHE[data_dir]


def play_pair(task: tuple) -> dict:
    """Play `games` games between deck i and deck j (alternating who goes first). Runs inside a worker.

    The task is an 8-tuple (historical form) or a 9-tuple whose last element is
    the optional second agent spec for player j (Milestone 3, Package 1); with
    no ninth element both players use the first spec — the historical behaviour."""
    data_dir, i, j, deck_i, deck_j, games, seed, spec = task[:8]
    spec_j = task[8] if len(task) > 8 and task[8] is not None else spec
    db = _db(data_dir)
    wins_i = wins_j = ties = turns = 0
    for k in range(games):
        g = Game.new(db, deck_i, deck_j, seed=seed + k, first=k % 2)
        play_game(g, [make_agent(spec, seed + 2 * k), make_agent(spec_j, seed + 2 * k + 1)])
        turns += g.turn_number
        if g.winner == 0:
            wins_i += 1
        elif g.winner == 1:
            wins_j += 1
        else:
            ties += 1
    return {"i": i, "j": j, "wins_i": wins_i, "wins_j": wins_j, "ties": ties, "turns": turns, "games": games}


def wilson(p: float, n: int, z: float = 1.96) -> float:
    """Half-width of the 95% Wilson interval for a win rate."""
    if n == 0:
        return 1.0
    denom = 1 + z * z / n
    return z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom


def deck_name(deck: Deck, index: int) -> str:
    return f"#{index} " + " / ".join(l.split(" - ")[0] for l in deck.legends)


@dataclass
class TournamentResult:
    decks: list[Deck]
    names: list[str]
    wins: list[list[int]]          # wins[i][j] = games deck i won against deck j
    ties: list[list[int]]
    games: list[list[int]]         # games[i][j] = games played between i and j
    turns: int = 0
    seconds: float = 0.0
    agent: str = ""
    agent1: str = ""          # optional second spec (player j / reference); "" = both players used `agent`
    extra: dict = field(default_factory=dict)

    def record(self, r: dict) -> None:
        i, j = r["i"], r["j"]
        self.wins[i][j] += r["wins_i"]; self.wins[j][i] += r["wins_j"]
        self.ties[i][j] += r["ties"]; self.ties[j][i] += r["ties"]
        self.games[i][j] += r["games"]; self.games[j][i] += r["games"]
        self.turns += r["turns"]

    def winrate(self, i: int) -> tuple[float, int]:
        g = sum(self.games[i])
        score = sum(self.wins[i]) + 0.5 * sum(self.ties[i])
        return (score / g if g else 0.0), g

    def leaderboard(self) -> list[tuple[str, float, float, int]]:
        rows = []
        for i, name in enumerate(self.names):
            wr, g = self.winrate(i)
            rows.append((name, wr, wilson(wr, g), g))
        return sorted(rows, key=lambda r: -r[1])

    def card_effectiveness(self, min_decks: int = 3) -> list[tuple[str, int, float]]:
        """For each card: (name, decks containing it, mean win rate of those decks minus the others')."""
        rates = [self.winrate(i)[0] for i in range(len(self.decks))]
        by_card: dict[str, list[int]] = {}
        for i, d in enumerate(self.decks):
            for card in d.main:
                by_card.setdefault(card, []).append(i)
        out = []
        for card, idx in by_card.items():
            others = [r for k, r in enumerate(rates) if k not in set(idx)]
            if len(idx) >= min_decks and others:
                out.append((card, len(idx), sum(rates[k] for k in idx) / len(idx) - sum(others) / len(others)))
        return sorted(out, key=lambda r: -r[2])

    def legend_effectiveness(self) -> list[tuple[str, int, float]]:
        rates = [self.winrate(i)[0] for i in range(len(self.decks))]
        by_leg: dict[str, list[float]] = {}
        for i, d in enumerate(self.decks):
            for lg in d.legends:
                by_leg.setdefault(lg, []).append(rates[i])
        return sorted(((lg, len(v), sum(v) / len(v)) for lg, v in by_leg.items()), key=lambda r: -r[2])

    def to_json(self, path: str | Path) -> None:
        Path(path).write_text(json.dumps({
            "agent": self.agent, "agent1": self.agent1, "seconds": round(self.seconds, 1),
            "leaderboard": [{"deck": n, "winrate": round(w, 4), "ci95": round(c, 4), "games": g}
                            for n, w, c, g in self.leaderboard()],
            "decks": [{"name": n, **deck_to_dict(d)} for n, d in zip(self.names, self.decks)],
            "wins": self.wins, "games": self.games}, indent=1, ensure_ascii=False), encoding="utf-8")

    def matrix_csv(self, path: str | Path) -> None:
        lines = ["deck," + ",".join(self.names)]
        for i, n in enumerate(self.names):
            cells = [("" if i == j or not self.games[i][j] else f"{self.wins[i][j] / self.games[i][j]:.3f}")
                     for j in range(len(self.names))]
            lines.append(n + "," + ",".join(cells))
        Path(path).write_text("\n".join(lines), encoding="utf-8")


def round_robin(data_dir: str | Path, decks: list[Deck], games_per_pair: int = 10, spec: str = "greedy",
                spec1: str | None = None, workers: int | None = None, seed: int = 0,
                names: list[str] | None = None, progress: bool = False) -> TournamentResult:
    """Every deck plays every other deck `games_per_pair` times (each side goes first equally often).

    ``spec`` is the agent for player i and ``spec1`` (optional, Milestone 3
    Package 1) the agent for player j — a candidate-vs-reference tournament.
    With ``spec1=None`` both players use ``spec`` (historical behaviour)."""
    n = len(decks)
    names = names or [deck_name(d, i) for i, d in enumerate(decks)]
    res = TournamentResult(decks, names, [[0] * n for _ in range(n)], [[0] * n for _ in range(n)],
                           [[0] * n for _ in range(n)], agent=spec, agent1=spec1 or "")
    tasks = [(str(data_dir), i, j, decks[i], decks[j], games_per_pair, seed + 1000 * (i * n + j), spec, spec1)
             for i in range(n) for j in range(i + 1, n)]
    t0 = time.time()
    workers = workers or os.cpu_count() or 1
    if workers <= 1:
        results = map(play_pair, tasks)
    else:
        pool = ProcessPoolExecutor(max_workers=workers)
        results = pool.map(play_pair, tasks, chunksize=max(1, len(tasks) // (workers * 4)))
    for k, r in enumerate(results, 1):
        res.record(r)
        if progress and k % max(1, len(tasks) // 10) == 0:
            print(f"  {k}/{len(tasks)} pairings done", flush=True)
    if workers > 1:
        pool.shutdown()
    res.seconds = time.time() - t0
    return res


def print_report(res: TournamentResult, top: int = 10) -> None:
    total = sum(sum(r) for r in res.games) // 2
    print(f"\n{total} games, agent '{res.agent}', {res.seconds:.0f}s "
          f"({res.turns / max(1, total):.1f} turns/game)\n")
    print("Leaderboard")
    for rank, (n, w, c, g) in enumerate(res.leaderboard()[:top], 1):
        print(f"  {rank:>2}. {n:<45} {w * 100:5.1f}% ±{c * 100:4.1f}  ({g} games)")
    print("\nLegends (mean win rate of decks using them)")
    for lg, k, w in res.legend_effectiveness()[:top]:
        print(f"  {lg:<50} {w * 100:5.1f}%  ({k} decks)")
    ce = res.card_effectiveness()
    if ce:
        print("\nCards most associated with winning (win rate difference, decks containing the card)")
        for c, k, d in ce[:5] + ce[-5:]:
            print(f"  {c:<45} {d * 100:+5.1f} pts  ({k} decks)")


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="Round-robin tournament between random legal decks")
    ap.add_argument("--data", default=str(Path(__file__).resolve().parents[3] / "data"))
    ap.add_argument("--decks", type=int, default=12)
    ap.add_argument("--games", type=int, default=10, help="games per pairing")
    ap.add_argument("--agent", default="greedy")
    ap.add_argument("--agent2", default=None,
                    help="optional second agent spec (player j); with it set the tournament is candidate-vs-reference")
    ap.add_argument("--pool", default=None,
                    help="directory of text .deck files (e.g. data/training_data/eor2026/chicago); "
                         "when given, plays those decks instead of random ones (evaluation only — "
                         "pool decks are never optimiser seeds or training material)")
    ap.add_argument("--workers", type=int, default=None)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--out", default="results")
    a = ap.parse_args(argv)
    db = load_cards(a.data)
    names = None
    if a.pool:
        from ..cards.textdeck import load_pool
        parsed = load_pool(a.pool, db)
        decks = [d.to_deck() for d in parsed]
        names = [d.filename for d in parsed]
    else:
        rng = random.Random(a.seed)
        decks = [random_deck(db, rng) for _ in range(a.decks)]
    res = round_robin(a.data, decks, a.games, a.agent, spec1=a.agent2, workers=a.workers, seed=a.seed,
                      names=names, progress=True)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    res.to_json(out / f"tournament_{a.seed}.json")
    res.matrix_csv(out / f"tournament_{a.seed}_matrix.csv")
    save_decks(decks, out / f"tournament_{a.seed}_decks.json", res.names)
    print_report(res)
    print(f"\nSaved to {out}/")


if __name__ == "__main__":
    main()
