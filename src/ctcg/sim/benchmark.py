"""How fast is this machine? Plays a few games and estimates optimiser run times.

    python -m ctcg.sim.benchmark [--agent greedy] [--games 12]
"""
from __future__ import annotations
import argparse
import os
import random
import time
from pathlib import Path

from ..agents import make_agent
from ..cards import load_cards
from ..cards.deckgen import random_deck
from ..engine import Game
from .runner import play_game


def seconds_per_game(data: str, agent: str, games: int) -> float:
    db = load_cards(data)
    rng = random.Random(1)
    t = time.time()
    for i in range(games):
        g = Game.new(db, random_deck(db, rng, 40, 7), random_deck(db, rng, 40, 7), seed=i, first=i % 2)
        play_game(g, [make_agent(agent, i), make_agent(agent, i + 100)])
    return (time.time() - t) / games


def estimate(sec_game: float, workers: int, population: int, offspring: int, gauntlet: int, matches: int,
             generations: int, holdout: int, holdout_matches: int, games_per_match: float = 2.3) -> dict:
    match_s = sec_game * games_per_match
    per_gen = (population + offspring) * gauntlet * matches * match_s / workers
    final = (holdout * max(holdout_matches, 4) + population * holdout * max(2, max(holdout_matches, 4) // 2)) * match_s / workers
    return {"per_generation_min": per_gen / 60, "total_hours": (per_gen * generations + final) / 3600}


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(Path(__file__).resolve().parents[3] / "data"))
    ap.add_argument("--agent", default="greedy")
    ap.add_argument("--games", type=int, default=12)
    a = ap.parse_args(argv)
    workers = os.cpu_count() or 1
    sg = seconds_per_game(a.data, a.agent, a.games)
    print(f"Agent '{a.agent}': {sg:.2f} s per game on one core; {workers} cores available.\n")
    print(f"{'setting':<44}{'per generation':>16}{'whole run':>12}")
    for label, kw in [("quick check (6+6 decks, 4 opps, 2 matches, 10 gens)", dict(population=6, offspring=6, gauntlet=4, matches=2, generations=10, holdout=8, holdout_matches=4)),
                      ("recommended (12+12, 10 opps, 3 matches, 30 gens)", dict(population=12, offspring=12, gauntlet=10, matches=3, generations=30, holdout=12, holdout_matches=8)),
                      ("thorough (16+16, 12 opps, 4 matches, 60 gens)", dict(population=16, offspring=16, gauntlet=12, matches=4, generations=60, holdout=16, holdout_matches=10))]:
        e = estimate(sg, workers, **kw)
        print(f"{label:<44}{e['per_generation_min']:>13.1f} min{e['total_hours']:>9.1f} h")


if __name__ == "__main__":
    main()
