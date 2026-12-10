"""Tune the evaluation weights by playing games (SPSA), so the agent gets stronger at *winning*, not at predicting.

    python -m ctcg.agents.tune --iterations 40 --games 40 --workers 8 --out data/models/tuned.json

Each iteration perturbs every weight up or down by a random factor, plays the two perturbed agents against each
other on the same decks (each side goes first equally often), and moves the weights toward the winner. The result
is validated at the end against the default weights on fresh decks. Needs many games: run it on all your cores.
"""
from __future__ import annotations
import argparse
import json
import math
import os
import random
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from ..cards import load_cards
from ..cards.deckgen import random_deck
from ..engine import Game
from ..sim.runner import play_game
from .common import DEFAULT_WEIGHTS, WeightedEval
from .greedy import GreedyAgent

_DB = {}
START_FOR_ZERO_WEIGHTS = 0.2


def _play(task: tuple) -> float:
    """One game: agent A (weights wa) vs agent B (weights wb). Returns A's score (1, 0.5 or 0)."""
    data, wa, wb, seed, swap = task
    if data not in _DB:
        _DB[data] = load_cards(data)
    db = _DB[data]
    rng = random.Random(seed)
    d0, d1 = random_deck(db, rng, 40, 7), random_deck(db, rng, 40, 7)
    decks = (d0, d1) if not swap else (d1, d0)
    g = Game.new(db, decks[0], decks[1], seed=seed, first=swap)
    evs = [WeightedEval(wa), WeightedEval(wb)]
    play_game(g, [GreedyAgent(seed, ev=evs[0]), GreedyAgent(seed + 1, ev=evs[1])])
    return 0.5 if g.winner is None else float(g.winner == 0)


def perturbed(theta: dict, delta: dict, c: float, sign: int) -> dict:
    return {k: math.exp(math.log(v) + sign * c * delta[k]) for k, v in theta.items()}


def head_to_head(pool, data: str, wa: dict, wb: dict, games: int, seed: int) -> float:
    """A's mean score over `games` games (decks shared between both sides, so deck strength cancels)."""
    tasks = [(data, wa, wb, seed + g // 2, g % 2) for g in range(games)]
    res = list(pool.map(_play, tasks)) if pool else [_play(t) for t in tasks]
    return sum(res) / len(res)


def tune(data: str, iterations: int = 20, games: int = 20, workers: int = 1, seed: int = 1, c: float = 0.25,
         lr: float = 0.5, out: str | None = None, validate_games: int = 60, log=print) -> dict:
    rng = random.Random(seed)
    # Weights are searched multiplicatively (in log space), which cannot move a weight off zero: features that default
    # to 0 start from a small positive value instead. The final check is still against the true defaults.
    theta = {k: (v if v > 0 else START_FOR_ZERO_WEIGHTS) for k, v in DEFAULT_WEIGHTS.items()}
    pool = ProcessPoolExecutor(max_workers=workers) if workers > 1 else None
    history = []
    t0 = time.time()
    for it in range(1, iterations + 1):
        delta = {k: rng.choice((-1.0, 1.0)) for k in theta}
        plus, minus = perturbed(theta, delta, c, +1), perturbed(theta, delta, c, -1)
        score = head_to_head(pool, data, plus, minus, games, seed * 1000 + it * 50)    # plus's mean score
        step = lr * (score - 0.5) * 2.0
        theta = {k: math.exp(math.log(v) + step * delta[k] * c) for k, v in theta.items()}
        history.append({"iteration": it, "plus_score": round(score, 3), "step": round(step, 3)})
        log(f"  iter {it:>3}: perturbed pair score {score:.3f}  ({time.time() - t0:.0f}s)")
        if out:
            Path(out).parent.mkdir(parents=True, exist_ok=True)
            Path(out).write_text(json.dumps({"eval_weights": theta, "history": history}, indent=1), encoding="utf-8")
    val = head_to_head(pool, data, theta, DEFAULT_WEIGHTS, validate_games, seed * 7777)
    result = {"eval_weights": theta, "history": history, "validation_score_vs_default": round(val, 3),
              "validation_games": validate_games}
    if out:
        Path(out).write_text(json.dumps(result, indent=1), encoding="utf-8")
    if pool:
        pool.shutdown()
    log(f"\nTuned weights vs default weights: {val * 100:.1f}% over {validate_games} games")
    return result


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", default=str(Path(__file__).resolve().parents[3] / "data"))
    ap.add_argument("--iterations", type=int, default=20)
    ap.add_argument("--games", type=int, default=20, help="games per iteration (more = less noise)")
    ap.add_argument("--workers", type=int, default=os.cpu_count() or 1)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--validate-games", type=int, default=60)
    ap.add_argument("--out", default="data/models/tuned.json")
    a = ap.parse_args(argv)
    tune(a.data, a.iterations, a.games, a.workers, a.seed, out=a.out, validate_games=a.validate_games)


if __name__ == "__main__":
    main()
