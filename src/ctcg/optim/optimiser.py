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

from ..cards import CardDB, Deck, load_cards, validate_deck
from ..cards.deckgen import random_deck
from ..cards.deckio import deck_from_dict, deck_to_dict, load_decks
from ..sim.match import play_match
from ..sim.tournament import wilson
from .genome import crossover, diff, key, mutate
from .matchup import MatchupTable, TableSideboard

_DB_CACHE: dict[str, CardDB] = {}


def _db(data_dir: str) -> CardDB:
    if data_dir not in _DB_CACHE:
        _DB_CACHE[data_dir] = load_cards(data_dir)
    return _DB_CACHE[data_dir]


def evaluate_task(task: tuple) -> dict:
    """Candidate vs one opponent over `matches` matches. Runs in a worker.

    Game 1 starter is decided by ``seed + m`` inside ``play_match`` (deterministic per match).
    Games 2–3 follow Tournament Rule 3.4.1: the loser of the previous game picks who starts
    (via the ``TableSideboard``/``NoSideboard`` policy's ``pick_first`` method). No alternating
    ``first=m % 2`` heuristic is used here.
    """
    data_dir, ci, oi, cand, opp, matches, seed, fmt, agent, table_dict = task
    db = _db(data_dir)
    pol = TableSideboard(MatchupTable.from_dict(table_dict))
    points, records = 0.0, []
    for m in range(matches):
        r = play_match(db, cand, opp, fmt, agent, seed + m, pol, pol)
        points += r.points
        records += r.records
    return {"ci": ci, "oi": oi, "points": points, "matches": matches, "records": records}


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


class Optimiser:
    def __init__(self, cfg: Config) -> None:
        self.cfg = cfg
        self.db = _db(str(cfg.data_dir))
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
        """Fitness of every candidate against every opponent. Returns (fitness list, per-opponent points)."""
        table = self.table.to_dict()
        tasks = [(str(self.cfg.data_dir), ci, oi, c, o, matches, seed + 101 * oi, self.cfg.fmt, self.cfg.agent, table)
                 for ci, c in enumerate(cands) for oi, o in enumerate(opps)]
        pts = [[0.0] * len(opps) for _ in cands]
        for r in self._run(tasks):
            pts[r["ci"]][r["oi"]] = r["points"] / r["matches"]
            if learn:
                for rec in r["records"]:
                    self.table.add_game(rec)
            self.records.append((cands[r["ci"]], r["records"]))
        return [sum(p) / len(p) for p in pts], pts

    def gauntlet(self, gen: int) -> list[Deck]:
        c = self.cfg
        opps = list(c.benchmark_decks) + self.hof[-c.hof:]
        r = random.Random(c.seed * 104729 + gen)
        while len(opps) < max(c.gauntlet, len(c.benchmark_decks) + 1):
            opps.append(random_deck(self.db, r, 40, 7))
        return opps

    # ------------------------------------------------------------------ search
    def _init_population(self) -> None:
        c = self.cfg
        self.population = [d for d in c.seed_decks if not validate_deck(d, self.db)]
        while len(self.population) < c.population:
            self.population.append(random_deck(self.db, self.rng, 40, 7))
        self.initial = list(self.population)

    def _breed(self) -> list[tuple[Deck, Deck | None]]:
        """Children with the parent they came from."""
        kids = []

        def pick():
            cands = self.rng.sample(range(len(self.population)), min(3, len(self.population)))
            return self.population[max(cands, key=lambda i: self.fitness[i] if self.fitness else 0)]
        while len(kids) < self.cfg.offspring:
            a = pick()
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
        fit, _ = self.play(cands, opps, c.matches, c.seed * 1_000_003 + gen * 10_007)
        n_par = len(self.population)
        parent_fit = {key(d): f for d, f in zip(cands[:n_par], fit[:n_par])}
        improved = sum(1 for (k, p), f in zip(kids, fit[n_par:]) if f > parent_fit[key(p)])
        ranked, seen = [], set()
        for d, f in sorted(zip(cands, fit), key=lambda t: -t[1]):
            if key(d) not in seen:
                seen.add(key(d))
                ranked.append((d, f))
        prev_best = self.population[0] if self.population and self.fitness and gen > 1 else None
        self.population = [d for d, _ in ranked[:c.population]]
        self.fitness = [f for _, f in ranked[:c.population]]
        best = self.population[0]
        if not self.hof or key(self.hof[-1]) != key(best):
            self.hof.append(best)
        row = {"generation": gen, "best": round(self.fitness[0], 4),
               "mean": round(sum(self.fitness) / len(self.fitness), 4), "children": len(kids),
               "children_beating_parent": improved, "gauntlet": len(opps),
               "matchup_games": self.table.games, "seconds": round(time.time() - t0, 1)}
        if gen == 1 or gen % c.holdout_every == 0 or gen == c.generations:
            h, _ = self.play([best], self.holdout, c.holdout_matches, c.seed * 31 + gen, learn=False)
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
        baseline = None
        while self.generation < c.generations:
            row = self.step()
            if baseline is None and self.generation == 1:
                baseline = row.get("holdout")
            if progress:
                print("  gen {generation:>3}: best {best:.3f}  mean {mean:.3f}  "
                      "children beating parent {children_beating_parent}/{children}  "
                      "holdout {h}  ({seconds}s)".format(h=row.get("holdout", "-"), **row), flush=True)
        final = self.finish()
        if self.pool:
            self.pool.shutdown()
        return final

    # --------------------------------------------------------------- reporting
    def finish(self) -> dict:
        best = self.population[0]
        fin_matches = max(self.cfg.holdout_matches, 4)
        h, per = self.play([best], self.holdout, fin_matches, self.cfg.seed * 977 + 5, learn=False)
        n = len(self.holdout) * fin_matches
        out = {"best_deck": deck_to_dict(best), "holdout_winrate": round(h[0], 4),
               "holdout_ci95": round(wilson(h[0], n), 4), "holdout_matches": n,
               "generations": self.generation}
        if self.initial:                       # how did the starting decks do on the same held-out opponents?
            base_matches = max(2, fin_matches // 2)
            bh, _ = self.play(self.initial, self.holdout, base_matches, self.cfg.seed * 977 + 6, learn=False)
            bn = len(self.initial) * len(self.holdout) * base_matches
            out["baseline_winrate"] = round(sum(bh) / len(bh), 4)
            out["baseline_ci95"] = round(wilson(out["baseline_winrate"], bn), 4)
            out["baseline_matches"] = bn
        if self.cfg.paired_report:
            out["sideboard_paired_report"] = self._paired_report()
        (self.out / "best_deck.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
        self._write_report(best, out)
        return out

    def _paired_report(self) -> dict:
        """Bounded, fixed pairing-set comparison: TableSideboard (GA condition) vs NoSideboard (baseline).

        A **sampled evaluation** — NOT definitive tournament-wide evidence. Runs in-process, purely
        additive (does not alter GA fitness or selection). See ``paired_report.run_paired_report``.
        """
        from .paired_report import run_paired_report
        return run_paired_report(self.db)

    def _save_generation(self, gen: int, row: dict, best: Deck, prev_best: Deck | None) -> None:
        rec = {**row, "best_deck": deck_to_dict(best), "change_vs_previous_best": diff(prev_best, best) if prev_best else None,
               "population": [{"fitness": round(f, 4), **deck_to_dict(d)} for d, f in zip(self.population, self.fitness)]}
        (self.out / f"gen_{gen:03d}.json").write_text(json.dumps(rec, indent=1, ensure_ascii=False), encoding="utf-8")
        with open(self.out / "history.csv", "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=["generation", "best", "mean", "holdout", "children",
                                                "children_beating_parent", "gauntlet", "matchup_games", "seconds"])
            w.writeheader()
            for r in self.history:
                w.writerow({k: r.get(k, "") for k in w.fieldnames})
        ck = {"generation": gen, "population": [deck_to_dict(d) for d in self.population],
              "fitness": self.fitness, "hof": [deck_to_dict(d) for d in self.hof],
              "table": self.table.to_dict(), "history": self.history,
              "initial": [deck_to_dict(d) for d in self.initial]}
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
    a = ap.parse_args(argv)
    cfg = Config(data_dir=a.data, fmt=a.fmt, agent=a.agent, population=a.population, offspring=a.offspring,
                 generations=a.generations, gauntlet=a.gauntlet, matches=a.matches, holdout=a.holdout,
                 holdout_matches=a.holdout_matches, holdout_every=a.holdout_every, hof=a.hof, seed=a.seed, workers=a.workers, out=a.out, resume=a.resume,
                 seed_decks=load_decks(a.seed_decks)[0] if a.seed_decks else [],
                 benchmark_decks=load_decks(a.benchmark_decks)[0] if a.benchmark_decks else [],
                 paired_report=not a.no_paired_report)
    res = Optimiser(cfg).run()
    print(f"\nChampion holdout win rate {res['holdout_winrate'] * 100:.1f}% ±{res['holdout_ci95'] * 100:.1f}  "
          f"-> {cfg.out}/best_deck.json, report.md")


if __name__ == "__main__":
    main()
