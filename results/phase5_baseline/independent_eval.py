"""Phase 5 baseline — independent-pool evaluation of the champion (read-only measurement).

Evaluates the champion deck (results/phase5_baseline/best_deck.json, as discovered by the
GA and preserved verbatim) against a FRESH pool of 30 random legal decks generated with a
seed (7) that never appears in GA selection seeds or holdout seeds.

Measurement protocol (identical to the GA's own evaluate_task, so the numbers are
comparable):
  - 30 distinct opponents, each a random legal deck (main 40, sideboard 7)
  - 3 best-of-3 matches per opponent via play_match (fmt=bo3, agent=greedy)
  - match seeds: 7 * 1_000_003 + oi * 101 + m  (oi in 0..29, m in 0..2)
    - non-colliding with GA selection seeds (1 * 1_000_003 + gen*10_007 + 101*oi + m)
      and with holdout seeds (1 * 31 + gen)
  - no sideboard policy (TableSideboard with a fresh empty MatchupTable → all scores 0 → no swaps),
    matching the champion's discovery context
  - match-points recorded (1.0 win / 0.5 draw / 0.0 loss per match), 90 matches total

Writes results/phase5_baseline/independent_eval.json with per-opponent and aggregate
results, plus a human-readable summary. Exits 0 on success.
"""
from __future__ import annotations
import json
import random
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from ctcg.cards.deck import Deck
from ctcg.cards.deckgen import random_deck
from ctcg.cards.deckio import deck_to_dict
from ctcg.cards.loader import load_cards
from ctcg.optim.matchup import TableSideboard, MatchupTable  # same import path the optimiser uses
from ctcg.optim.optimiser import _db
from ctcg.sim.match import play_match

OUT = Path(__file__).resolve().parent
BASE = OUT / "best_deck.json"
N_OPPONENTS = 30
MATCHES = 3
FMT = "bo3"
AGENT = "greedy"
SEED = 7  # independent-eval seed (deliberately distinct from GA seed 1 and all derived seeds)


def load_champion() -> Deck:
    data = json.loads(BASE.read_text(encoding="utf-8"))
    d = data["best_deck"]
    return Deck(legends=list(d["legends"]), main=dict(d["main"]), sideboard=dict(d.get("sideboard", {})))


def main() -> int:
    t0 = time.time()
    db = _db(str(ROOT / "data"))
    champion = load_champion()

    # generate the 30 fresh opponents with the independent seed
    rng = random.Random(SEED)
    opponents: list[Deck] = []
    for _ in range(N_OPPONENTS):
        opponents.append(random_deck(db, rng, main_size=40, side=7))

    # sanity: distinct decks, all legal
    seen = {json.dumps(deck_to_dict(o), sort_keys=True) for o in opponents}
    if len(seen) != N_OPPONENTS:
        print("WARNING: generated opponent pool contains duplicate decks")

    pol = TableSideboard(MatchupTable())  # fresh empty table = delta() returns 0.0 for all cards → no sideboard swaps

    per_opp = []
    total_points = 0.0
    total_matches = 0
    for oi, opp in enumerate(opponents):
        pts = 0.0
        records = []
        for m in range(MATCHES):
            seed = SEED * 1_000_003 + oi * 101 + m
            r = play_match(db, champion, opp, FMT, AGENT, seed, pol, pol)
            pts += r.points
            records.extend(r.records)
        wins = sum(1 for rec in records if rec == "W")
        losses = sum(1 for rec in records if rec == "L")
        draws = sum(1 for rec in records if rec == "D")
        total_points += pts
        total_matches += MATCHES
        per_opp.append({
            "oi": oi,
            "opponent_legends": list(opp.legends),
            "opponent_main_size": sum(opp.main.values()),
            "points": pts,
            "matches": MATCHES,
            "win_points": round(pts / MATCHES, 4),
            "games": {"W": wins, "L": losses, "D": draws},
        })

    elapsed = time.time() - t0
    agg = {
        "champion_legends": list(champion.legends),
        "champion_main_size": sum(champion.main.values()),
        "n_opponents": N_OPPONENTS,
        "matches_per_opponent": MATCHES,
        "total_matches": total_matches,
        "total_points": total_points,
        "match_point_mean": total_points / total_matches,
        "seed": SEED,
        "seed_scheme": "match_seed = SEED*1_000_003 + oi*101 + m  (oi 0..29, m 0..2)",
        "non_colliding_with": {
            "ga_selection": "1 * 1_000_003 + gen*10_007 + 101*oi + m",
            "ga_holdout": "1 * 31 + gen",
        },
        "fmt": FMT,
        "agent": AGENT,
        "sideboard_policy": "TableSideboard(MatchupTable()) — fresh empty table, no sideboard swaps",
        "opponent_generator": "deckgen.random_deck(db, rng, main_size=40, side=7) with random.Random(7)",
        "elapsed_seconds": round(elapsed, 1),
    }

    out = {"aggregate": agg, "per_opponent": per_opp}
    (OUT / "independent_eval.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")

    # console summary
    print(f"Independent-pool evaluation of champion (seed {SEED})")
    print(f"  opponents            : {N_OPPONENTS} distinct random legal decks")
    print(f"  matches per opponent : {MATCHES} (bo3)")
    print(f"  total matches        : {total_matches}")
    print(f"  total match-points   : {total_points:.1f} / {total_matches}")
    print(f"  match-point mean     : {total_points / total_matches:.4f}")
    # simple per-opponent win-rate distribution for the report
    wp = [o["win_points"] for o in per_opp]
    n_win = sum(1 for x in wp if x > 0.8)
    n_split = sum(1 for x in wp if 0.1 < x < 0.9)
    n_loss = sum(1 for x in wp if x < 0.1)
    print(f"  opponents won (>80%) : {n_win}")
    print(f"  opponents split      : {n_split}")
    print(f"  opponents lost (<20%): {n_loss}")
    print(f"  elapsed              : {elapsed:.1f}s")
    print(f"wrote {OUT / 'independent_eval.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
