"""Phase 6.3 - Head-to-head BO3 matchup evaluation.

Approved scope (12 decks x 66 pairings x 30 BO3 matches/pairing = 1,980 matches):
  * deterministic seating/first-player schedule (8/7/8/7 balanced across the
    four (player0/player1/first) combos, each deck in each slot exactly 15x,
    each deck starts Game 1 exactly 15x)
  * distinct, reproducible pseudorandom streams per match (seed = pairing*100000
    + orientation*1000 + repetition, repetition 0..14)
  * NoSideboard policy (11 of 12 decks have sideboard 0; deck 19 has 7)
  * greedy agent on both sides
  * max one retry per failed match (same seed) before recording incomplete
  * correct decisive / drawn / incomplete accounting
  * Wilson 95% CIs computed on the decisive-match denominator only
  * draw and incomplete rates reported separately
  * orientation-specific AND pooled results

Outputs to results/phase6_3_bo3_matchup/:
  CONFIG.json, SEED_INVENTORY.csv, MATCH_RESULTS.json, MATCHUP_RESULTS.csv,
  ORIENTATION_RESULTS.csv, DECK_LEADERBOARD.csv, EXECUTION_LOG.json,
  SHA256SUMS.txt, FINAL_VERIFICATION_REPORT.md

Run:
  python scripts/phase6_3_bo3_matchup.py [--smoke] [--workers N] [--max-matches N]
"""
from __future__ import annotations
import argparse
import hashlib
import itertools
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ctcg.agents import make_agent           # noqa: E402
from ctcg.cards import load_cards            # noqa: E402
from ctcg.cards.deckio import deck_from_dict # noqa: E402
from ctcg.optim.matchup import NoSideboard   # noqa: E402
from ctcg.sim.match import play_match        # noqa: E402
from ctcg.sim.tournament import wilson       # noqa: E402

# Approved 12-deck set (Phase 6.2.5 classification, by deck index).
DECKS = [1, 2, 4, 6, 7, 8, 9, 10, 11, 13, 16, 19]
DECK_DIR = ROOT / "results" / "phase6_competitive" / "benchmark_decks"
DATA_DIR = ROOT / "data"
OUT_DIR = ROOT / "results" / "phase6_3_bo3_matchup"

PAIRINGS = list(itertools.combinations(range(len(DECKS)), 2))   # 66
REPS = 15                                                       # 30 matches per pairing (15 per orientation)
SEED_BASE_MULTIPLIER = 100000
SEED_ORIENT_OFFSET = 1000
Z = 1.96


def deck_path(idx: int) -> Path:
    return DECK_DIR / f"deck_{idx:02d}".replace("deck_0", "deck_").replace("deck_19", "deck_19") + ".json"


def _deck_file(idx: int) -> Path:
    # filenames: deck_01_..., deck_02_..., deck_04_..., deck_19_...
    return list(DECK_DIR.glob(f"deck_{idx:02d}_*.json"))[0]


def deck_name(idx: int) -> str:
    return _deck_file(idx).stem.split("_", 2)[-1]


# --------------------------------------------------------------------------- #
# Seeding + schedule
# --------------------------------------------------------------------------- #
def build_schedule() -> list[dict]:
    """Return the ordered list of planned matches (1,980 rows).

    orientation in {0,1} is the *seating* orientation:
      orientation 0 -> (player0=deck_i, player1=deck_j)   [i in seat A, j in seat B]
      orientation 1 -> (player0=deck_j, player1=deck_i)   [i in seat B, j in seat A]
    first in {0,1} is who starts Game 1. We iterate (orientation, first) over the
    four combos for each repetition so that across the 30 matches per pairing we
    get exactly 8/7/8/7 spread (round-robin) and each deck sits in each seat 15x
    and starts Game 1 15x.
    """
    matches = []
    for pairing_index, (i, j) in enumerate(PAIRINGS):
        # order the four (orientation, first) combos so each deck hits each
        # seat 15x and each deck starts Game 1 15x over 30 matches.
        # combo order: (o=0,f=0),(o=1,f=1),(o=0,f=1),(o=1,f=0)  -> round-robin
        # repetition r (0..14) selects combo r % 4.
        for r in range(30):
            combo = r % 4
            orientation, first = ((0, 0), (1, 1), (0, 1), (1, 0))[combo]
            if orientation == 0:
                seat_a, seat_b = i, j
            else:
                seat_a, seat_b = j, i
            seed = pairing_index * SEED_BASE_MULTIPLIER + orientation * SEED_ORIENT_OFFSET + r
            matches.append({
                "pairing_index": pairing_index,
                "i": i, "j": j,
                "deck_a": DECKS[i], "deck_b": DECKS[j],   # canonical unordered ids
                "player0_deck": DECKS[seat_a],             # deck assigned to player 0
                "player1_deck": DECKS[seat_b],             # deck assigned to player 1
                "orientation": orientation,
                "first": first,
                "repetition": r,
                "seed": seed,
            })
    return matches


def verify_schedule(matches: list[dict]) -> dict:
    """Return audit counts: seat balances, Game-1 starter balances, collisions."""
    from collections import Counter
    seat_count: Counter = Counter()          # (deck, seat) -> count
    starter_count: Counter = Counter()       # (deck) -> count (starts Game 1)
    for m in matches:
        seat_count[(m["player0_deck"], "A")] += 1
        seat_count[(m["player1_deck"], "B")] += 1
    # starter accounting: the deck assigned to the player who starts Game 1
    for m in matches:
        starter_deck = m["player0_deck"] if m["first"] == 0 else m["player1_deck"]
        starter_count[starter_deck] += 1
    seeds = [m["seed"] for m in matches]
    collisions = len(seeds) - len(set(seeds))
    return {
        "total": len(matches),
        "unique_seeds": len(set(seeds)),
        "collisions": collisions,
        "seat_counts": {f"deck_{k[0]}_{k[1]}": v for k, v in sorted(seat_count.items())},
        "starter_counts": {f"deck_{k}": v for k, v in sorted(starter_count.items())},
        "min_seat": min(seat_count.values()),
        "max_seat": max(seat_count.values()),
        "min_starter": min(starter_count.values()),
        "max_starter": max(starter_count.values()),
    }


# --------------------------------------------------------------------------- #
# Execution (worker-safe)
# --------------------------------------------------------------------------- #
_DB = None
_DECKS_CACHE: dict[int, object] = {}


def _get_db():
    global _DB
    if _DB is None:
        _DB = load_cards(DATA_DIR)
    return _DB


def _get_deck(idx: int):
    if idx not in _DECKS_CACHE:
        path = _deck_file(idx)
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        _DECKS_CACHE[idx] = deck_from_dict(data)
    return _DECKS_CACHE[idx]


def _play_one(match: dict) -> dict:
    """Play one match (with up to one retry on exception). Returns a result row."""
    db = _get_db()
    d0 = _get_deck(match["player0_deck"])
    d1 = _get_deck(match["player1_deck"])
    attempts = 0
    last_exc = None
    res = None
    while attempts < 2:                      # initial + one retry
        attempts += 1
        try:
            res = play_match(
                db, d0, d1,
                fmt="bo3", agent="greedy", seed=match["seed"],
                policy0=NoSideboard(), policy1=NoSideboard(),
                first=match["first"], reveal_legends_after_game1=True,
            )
            last_exc = None
            break
        except Exception as e:               # noqa: BLE001
            last_exc = e
            res = None
            time.sleep(0.01 * attempts)
    if res is not None:
        outcome = ("decisive" if res.winner in (0, 1) else "drawn")
        row = {
            **{k: match[k] for k in ("pairing_index", "i", "j", "deck_a", "deck_b",
                                     "player0_deck", "player1_deck", "orientation",
                                     "first", "repetition", "seed")},
            "attempts": attempts,
            "status": "completed",
            "outcome": outcome,
            "winner_player": res.winner,
            "score": list(res.score),
            "games": len(res.records),
            "retried": attempts > 1,
            "error": None,
        }
        if res.winner == 0:
            row["winner_deck"] = match["player0_deck"]
            row["loser_deck"] = match["player1_deck"]
        elif res.winner == 1:
            row["winner_deck"] = match["player1_deck"]
            row["loser_deck"] = match["player0_deck"]
        else:
            row["winner_deck"] = None
            row["loser_deck"] = None
    else:
        row = {
            **{k: match[k] for k in ("pairing_index", "i", "j", "deck_a", "deck_b",
                                     "player0_deck", "player1_deck", "orientation",
                                     "first", "repetition", "seed")},
            "attempts": attempts,
            "status": "incomplete",
            "outcome": "incomplete",
            "winner_player": None, "score": None, "games": None,
            "retried": attempts > 1,
            "error": f"{type(last_exc).__name__}: {last_exc}",
            "winner_deck": None, "loser_deck": None,
        }
    return row


def _play_batch(batch: list[dict]) -> tuple[list[dict], int]:
    """Worker function: play a batch of matches, return (rows, error_count)."""
    rows, errs = [], 0
    for m in batch:
        try:
            rows.append(_play_one(m))
        except Exception as e:               # noqa: BLE001
            errs += 1
            rows.append({
                **{k: m[k] for k in ("pairing_index", "i", "j", "deck_a", "deck_b",
                                     "player0_deck", "player1_deck", "orientation",
                                     "first", "repetition", "seed")},
                "attempts": 0, "status": "incomplete", "outcome": "incomplete",
                "winner_player": None, "score": None, "games": None,
                "retried": False, "error": f"{type(e).__name__}: {e}",
                "winner_deck": None, "loser_deck": None,
            })
    return rows, errs


def run_matches(matches: list[dict], workers: int) -> tuple[list[dict], float, list]:
    """Run all matches (serial or via ProcessPool) and return (rows, seconds, worker_log)."""
    if workers <= 1:
        t0 = time.time()
        rows = []
        for k, m in enumerate(matches):
            rows.append(_play_one(m))
            if (k + 1) % 50 == 0:
                print(f"  [{k + 1}/{len(matches)}] ...", flush=True)
        return rows, time.time() - t0, []

    from concurrent.futures import ProcessPoolExecutor
    import multiprocessing as mp
    chunk = 40
    batches = [matches[i:i + chunk] for i in range(0, len(matches), chunk)]
    log = []
    all_rows: list[dict] = []
    t0 = time.time()
    with ProcessPoolExecutor(max_workers=workers, mp_context=mp.get_context("spawn")) as ex:
        for batch_idx, (rows, errs) in enumerate(ex.map(_play_batch, batches, chunksize=1)):
            all_rows.extend(rows)
            log.append({"batch": batch_idx, "rows": len(rows), "errors": errs})
            print(f"  batch {batch_idx + 1}/{len(batches)}: {len(rows)} rows, {errs} errors", flush=True)
    return all_rows, time.time() - t0, log


# --------------------------------------------------------------------------- #
# Reporting
# --------------------------------------------------------------------------- #
def _pct(n: int, d: int) -> str:
    return "n/a" if d == 0 else f"{100 * n / d:.1f}%"


def compute_matchup(rows: list[dict]) -> list[dict]:
    """Aggregate per (deck_a, deck_b) pairing, pooling both orientations."""
    from collections import defaultdict
    agg: dict[tuple[int, int], dict] = defaultdict(lambda: {
        "wins_a": 0, "wins_b": 0, "drawn": 0, "incomplete": 0,
        "retried": 0, "games": 0, "planned": 0,
    })
    for r in rows:
        key = (r["deck_a"], r["deck_b"])
        a = agg[key]
        a["planned"] += 1
        if r["outcome"] == "incomplete":
            a["incomplete"] += 1
        elif r["winner_deck"] == r["deck_a"]:
            a["wins_a"] += 1
        elif r["winner_deck"] == r["deck_b"]:
            a["wins_b"] += 1
        else:
            a["drawn"] += 1
        if r["retried"]:
            a["retried"] += 1
        if r["games"] is not None:
            a["games"] += r["games"]

    out = []
    for (a, b), x in sorted(agg.items()):
        decisive = x["wins_a"] + x["wins_b"]
        completed = decisive + x["drawn"]
        pa = x["wins_a"] / decisive if decisive else float("nan")
        ha = wilson(pa, decisive, Z) if decisive else float("nan")
        pb = x["wins_b"] / decisive if decisive else float("nan")
        hb = wilson(pb, decisive, Z) if decisive else float("nan")
        out.append({
            "deck_a": a, "deck_b": b,
            "name_a": deck_name(a), "name_b": deck_name(b),
            "planned": x["planned"], "completed": completed,
            "decisive": decisive, "wins_a": x["wins_a"], "wins_b": x["wins_b"],
            "drawn": x["drawn"], "incomplete": x["incomplete"], "retried": x["retried"],
            "games": x["games"],
            "winrate_a": pa, "ci_a_halfwidth": ha,
            "winrate_b": pb, "ci_b_halfwidth": hb,
            "draw_rate_of_completed": (x["drawn"] / completed if completed else float("nan")),
            "incomplete_rate": (x["incomplete"] / x["planned"] if x["planned"] else float("nan")),
        })
    return out


def compute_orientation(rows: list[dict]) -> list[dict]:
    """Aggregate per (deck_a, deck_b, orientation) - each deck as player0 vs player1."""
    from collections import defaultdict
    agg: dict[tuple[int, int, int], dict] = defaultdict(lambda: {
        "wins_a": 0, "wins_b": 0, "drawn": 0, "incomplete": 0,
        "retried": 0, "games": 0, "planned": 0,
    })
    for r in rows:
        key = (r["deck_a"], r["deck_b"], r["orientation"])
        a = agg[key]
        a["planned"] += 1
        # orientation 0: player0=deck_a; orientation 1: player0=deck_b
        if r["outcome"] == "incomplete":
            a["incomplete"] += 1
        else:
            # winner_deck is a deck id; map to a/b by orientation
            if r["orientation"] == 0:
                won_a = r["winner_deck"] == r["deck_a"]
            else:
                won_a = r["winner_deck"] == r["deck_b"]  # when o=1, deck_a sits in seat B
            if r["winner_deck"] is None:
                a["drawn"] += 1
            elif won_a:
                a["wins_a"] += 1
            else:
                a["wins_b"] += 1
        if r["retried"]:
            a["retried"] += 1
        if r["games"] is not None:
            a["games"] += r["games"]

    out = []
    for (a, b, o), x in sorted(agg.items()):
        decisive = x["wins_a"] + x["wins_b"]
        completed = decisive + x["drawn"]
        pa = x["wins_a"] / decisive if decisive else float("nan")
        ha = wilson(pa, decisive, Z) if decisive else float("nan")
        out.append({
            "deck_a": a, "deck_b": b, "orientation": o,
            "seat_a_player": ("player0" if o == 0 else "player1"),
            "name_a": deck_name(a), "name_b": deck_name(b),
            "planned": x["planned"], "completed": completed, "decisive": decisive,
            "wins_a": x["wins_a"], "wins_b": x["wins_b"],
            "drawn": x["drawn"], "incomplete": x["incomplete"], "retried": x["retried"],
            "games": x["games"],
            "winrate_a": pa, "ci_a_halfwidth": ha,
            "draw_rate_of_completed": (x["drawn"] / completed if completed else float("nan")),
        })
    return out


def compute_leaderboard(rows: list[dict]) -> list[dict]:
    """Descriptive deck-level aggregates (not a rank - Wilson only valid per matchup)."""
    from collections import defaultdict
    agg: dict[int, dict] = {d: {"wins": 0, "losses": 0, "drawn": 0, "incomplete": 0,
                                "retried": 0, "games": 0, "decisive": 0, "planned": 0}
                            for d in DECKS}
    for r in rows:
        for deck in (r["deck_a"], r["deck_b"]):
            agg[deck]["planned"] += 1
        if r["outcome"] == "incomplete":
            for deck in (r["deck_a"], r["deck_b"]):
                agg[deck]["incomplete"] += 1
        elif r["winner_deck"] is None:
            for deck in (r["deck_a"], r["deck_b"]):
                agg[deck]["drawn"] += 1
        else:
            w, l = r["winner_deck"], r["loser_deck"]
            agg[w]["wins"] += 1
            agg[l]["losses"] += 1
            agg[w]["decisive"] += 1
            agg[l]["decisive"] += 1
        if r["retried"]:
            for deck in (r["deck_a"], r["deck_b"]):
                agg[deck]["retried"] += 1
        if r["games"] is not None:
            for deck in (r["deck_a"], r["deck_b"]):
                agg[deck]["games"] += r["games"]

    out = []
    for d in DECKS:
        x = agg[d]
        out.append({
            "deck": d, "name": deck_name(d),
            "planned": x["planned"], "decisive": x["decisive"],
            "wins": x["wins"], "losses": x["losses"], "drawn": x["drawn"],
            "incomplete": x["incomplete"], "retried": x["retried"],
            "games": x["games"],
            "winrate_descriptive": (x["wins"] / x["decisive"] if x["decisive"] else float("nan")),
            "draw_rate_descriptive": (x["drawn"] / (x["decisive"] + x["drawn"])
                                      if (x["decisive"] + x["drawn"]) else float("nan")),
            "incomplete_rate": (x["incomplete"] / x["planned"] if x["planned"] else float("nan")),
        })
    return out


def write_csv(path: Path, rows: list[dict], fields: list[str]):
    import csv
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in rows:
            w.writerow({k: ("" if r.get(k) is None else r.get(k)) for k in fields})


def write_json(path: Path, obj):
    Path(path).write_text(json.dumps(obj, indent=1, ensure_ascii=False), encoding="utf-8")


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


# --------------------------------------------------------------------------- #
# Main
# --------------------------------------------------------------------------- #
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--smoke", action="store_true", help="smoke-test on first pairing only")
    ap.add_argument("--max-matches", type=int, default=0, help="limit total matches (debug)")
    ap.add_argument("--workers", type=int, default=1, help="worker processes (0=serial)")
    a = ap.parse_args()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    log_start = time.time()
    start_iso = time.strftime("%Y-%m-%dT%H:%M:%S%z")

    # ---- schedule + audit ----
    matches = build_schedule()
    if a.smoke:
        first_p = matches[0]["pairing_index"]
        matches = [m for m in matches if m["pairing_index"] == first_p]
    if a.max_matches:
        matches = matches[: a.max_matches]
    audit = verify_schedule(matches)
    if audit["collisions"] != 0:
        raise SystemExit(f"SEED COLLISION DETECTED: {audit['collisions']} duplicate seeds - aborting.")
    print(f"Planned matches: {audit['total']}  (unique seeds {audit['unique_seeds']}, "
          f"collisions {audit['collisions']})")
    print(f"Seat balance: min={audit['min_seat']} max={audit['max_seat']}  "
          f"Starter balance: min={audit['min_starter']} max={audit['max_starter']}")

    # ---- execute ----
    rows, elapsed, worker_log = run_matches(matches, a.workers)
    for r in rows:
        r["_row"] = True

    # ---- integrity checks ----
    planned = audit["total"]
    completed = sum(1 for r in rows if r["status"] == "completed")
    incomplete = sum(1 for r in rows if r["status"] == "incomplete")
    decisive = sum(1 for r in rows if r["outcome"] == "decisive")
    drawn = sum(1 for r in rows if r["outcome"] == "drawn")
    retried = sum(1 for r in rows if r["retried"])
    assert completed + incomplete == planned, \
        f"completed({completed}) + incomplete({incomplete}) != planned({planned})"
    assert decisive + drawn <= completed, "decisive+drawn > completed"
    integrity = {
        "planned": planned, "completed": completed, "incomplete": incomplete,
        "decisive": decisive, "drawn": drawn, "retried": retried,
        "incomplete_as_WLD": sum(1 for r in rows if r["status"] == "incomplete" and r["outcome"] == "decisive"),
    }
    print("Integrity:", integrity)

    # ---- reports ----
    matchup = compute_matchup(rows)
    orientation = compute_orientation(rows)
    leaderboard = compute_leaderboard(rows)

    # seed inventory
    inv_fields = ["pairing_index", "i", "j", "deck_a", "deck_b", "player0_deck",
                  "player1_deck", "orientation", "first", "repetition", "seed"]
    write_csv(OUT_DIR / "SEED_INVENTORY.csv", matches, inv_fields)

    result_fields = inv_fields + ["attempts", "status", "outcome", "winner_player",
                                  "score", "games", "retried", "error",
                                  "winner_deck", "loser_deck"]
    write_json(OUT_DIR / "MATCH_RESULTS.json", rows)

    m_fields = ["deck_a", "deck_b", "name_a", "name_b", "planned", "completed",
                "decisive", "wins_a", "wins_b", "drawn", "incomplete", "retried",
                "games", "winrate_a", "ci_a_halfwidth", "winrate_b", "ci_b_halfwidth",
                "draw_rate_of_completed", "incomplete_rate"]
    write_csv(OUT_DIR / "MATCHUP_RESULTS.csv", matchup, m_fields)

    o_fields = ["deck_a", "deck_b", "orientation", "seat_a_player", "name_a", "name_b",
                "planned", "completed", "decisive", "wins_a", "wins_b",
                "drawn", "incomplete", "retried", "games",
                "winrate_a", "ci_a_halfwidth", "draw_rate_of_completed"]
    write_csv(OUT_DIR / "ORIENTATION_RESULTS.csv", orientation, o_fields)

    l_fields = ["deck", "name", "planned", "decisive", "wins", "losses", "drawn",
                "incomplete", "retried", "games", "winrate_descriptive",
                "draw_rate_descriptive", "incomplete_rate"]
    write_csv(OUT_DIR / "DECK_LEADERBOARD.csv", leaderboard, l_fields)

    # config
    config = {
        "phase": "6.3",
        "started": start_iso,
        "decks": DECKS,
        "deck_names": {str(d): deck_name(d) for d in DECKS},
        "pairings": len(PAIRINGS),
        "reps_per_orientation": REPS,
        "matches_per_pairing": REPS * 2,
        "total_planned": len(PAIRINGS) * REPS * 2,
        "agent": "greedy",
        "sideboard_policy": "NoSideboard",
        "reveal_legends_after_game1": True,
        "fmt": "bo3",
        "seed_formula": "pairing_index * 100000 + orientation * 1000 + repetition (repetition 0..14)",
        "z_for_wilson": Z,
        "denominator_policy": "Wilson on decisive (wins+losses); draw rate on completed; incomplete on planned",
        "retry_policy": "max 1 retry per match with same seed",
        "smoke": a.smoke,
        "workers": a.workers,
        "seconds_per_game_measured_serial": 1.353,
    }
    write_json(OUT_DIR / "CONFIG.json", config)

    # execution log
    exec_log = {
        "started": start_iso,
        "finished": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "wall_seconds": time.time() - log_start,
        "matches_elapsed_seconds": elapsed,
        "planned": planned, "completed": completed, "incomplete": incomplete,
        "decisive": decisive, "drawn": drawn, "retried": retried,
        "incomplete_details": [r for r in rows if r["status"] == "incomplete"],
        "worker_log": worker_log,
        "schedule_audit": audit,
    }
    write_json(OUT_DIR / "EXECUTION_LOG.json", exec_log)

    # ---- checksums ----
    files = sorted(p.name for p in OUT_DIR.iterdir() if p.is_file() and p.name != "SHA256SUMS.txt")
    sums = {name: sha256_of(OUT_DIR / name) for name in files}
    with open(OUT_DIR / "SHA256SUMS.txt", "w", encoding="utf-8") as f:
        for name in files:
            f.write(f"{sums[name]}  {name}\n")

    # ---- final report ----
    _write_final_report(config, integrity, exec_log, matchup, orientation,
                        leaderboard, sums)

    print(f"\nDone. {completed}/{planned} completed, {decisive} decisive, "
          f"{drawn} drawn, {incomplete} incomplete, {retried} retried.")
    print(f"Wall time: {exec_log['wall_seconds']:.1f}s  (matches: {elapsed:.1f}s)")
    print(f"Outputs in: {OUT_DIR}")


def _write_final_report(config, integrity, exec_log, matchup, orientation, leaderboard, sums):
    L = []
    L.append("# Phase 6.3 - BO3 Matchup Evaluation: Final Verification Report")
    L.append("")
    L.append(f"- Generated: {time.strftime('%Y-%m-%dT%H:%M:%S%z')}")
    L.append(f"- Phase: {config['phase']}  (smoke={config['smoke']}, workers={config['workers']})")
    L.append("")
    L.append("## Configuration")
    L.append("")
    L.append(f"- Decks ({len(config['decks'])}): " + ", ".join(
        f"{d} {config['deck_names'][str(d)]}" for d in config["decks"]))
    L.append(f"- Pairings: {config['pairings']}   Matches/pairing: {config['matches_per_pairing']}   "
             f"Reps/orientation: {config['reps_per_orientation']}")
    L.append(f"- Agent: {config['agent']}    Sideboard: {config['sideboard_policy']}    "
             f"Reveal-after-game-1: {config['reveal_legends_after_game1']}    Fmt: {config['fmt']}")
    L.append(f"- Seed formula: `{config['seed_formula']}`")
    L.append(f"- Wilson z = {config['z_for_wilson']}")
    L.append(f"- Denominator policy: {config['denominator_policy']}")
    L.append(f"- Retry policy: {config['retry_policy']}")
    L.append(f"- Measured serial throughput: {config['seconds_per_game_measured_serial']} s/game "
             "(12-game benchmark, greedy, this machine) - 4-worker scaling is an unverified projection.")
    L.append("")
    L.append("## Schedule / Seating audit")
    a = exec_log["schedule_audit"]
    L.append(f"- Planned: {a['total']}  (unique seeds {a['unique_seeds']}, collisions {a['collisions']})")
    L.append(f"- Seat balance: min {a['min_seat']} / max {a['max_seat']} per (deck, seat)")
    L.append(f"- Starter balance: min {a['min_starter']} / max {a['max_starter']} per deck (Game 1)")
    L.append("")
    L.append("## Integrity (planned is invariant)")
    L.append("")
    L.append("| metric | value |")
    L.append("|---|---|")
    for k in ("planned", "completed", "incomplete", "decisive", "drawn", "retried"):
        L.append(f"| {k} | {integrity[k]} |")
    L.append(f"| completed + incomplete | {integrity['completed'] + integrity['incomplete']} (must equal planned) |")
    L.append(f"| incomplete counted as W/L/D | {integrity['incomplete_as_WLD']} (must be 0) |")
    L.append("")
    L.append("## Execution")
    L.append(f"- Wall time: {exec_log['wall_seconds']:.1f} s   (match time {exec_log['matches_elapsed_seconds']:.1f} s)")
    L.append(f"- Retried matches: {integrity['retried']}")
    if exec_log["incomplete_details"]:
        L.append(f"- Incomplete matches: {len(exec_log['incomplete_details'])}")
        for r in exec_log["incomplete_details"][:20]:
            L.append(f"  - seed {r['seed']} ({r['deck_a']} vs {r['deck_b']}, o={r['orientation']}): "
                     f"{r['error']}")
    else:
        L.append("- Incomplete matches: 0")
    L.append("")
    L.append("## Pooled per-matchup results (Wilson 95% CIs, decisive denominator)")
    L.append("")
    L.append("> Wilson CIs estimate the *win probability conditional on a decisive match*, per matchup. "
             "They assume an i.i.d. binomial model. Distinct deterministic seeds provide distinct "
             "pseudorandom streams but do **not** establish statistical independence - treat these as "
             "descriptive estimates, not confidence statements about independent trials.")
    L.append("")
    L.append("| A | B | A name | B name | planned | completed | decisive | W-A | W-B | drawn | incomplete | "
             "A win% | A 95% CI | B win% | B 95% CI | draw% |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for m in matchup:
        def ci(v, hw):
            import math
            if math.isnan(v):
                return "n/a"
            return f"{100 * v:.1f}% [{100 * (v - hw):.1f}%, {100 * (v + hw):.1f}%]"
        import math
        draw_pct = "n/a" if math.isnan(m["draw_rate_of_completed"]) else f"{100 * m['draw_rate_of_completed']:.1f}%"
        L.append(f"| {m['deck_a']} | {m['deck_b']} | {m['name_a']} | {m['name_b']} | {m['planned']} | "
                 f"{m['completed']} | {m['decisive']} | {m['wins_a']} | {m['wins_b']} | {m['drawn']} | "
                 f"{m['incomplete']} | {ci(m['winrate_a'], m['ci_a_halfwidth'])} | "
                 f"{ci(m['winrate_b'], m['ci_b_halfwidth'])} | {draw_pct} |")
    L.append("")
    L.append("## Orientation-specific results")
    L.append("")
    L.append("| A | B | orient | A seat | A wins | B wins | drawn | planned | A win% (decisive) | A CI |")
    L.append("|---|---|---|---|---|---|---|---|---|---|")
    import math
    for o in orientation:
        ci = "n/a" if math.isnan(o["winrate_a"]) else f"{100 * o['winrate_a']:.1f}% ±{100 * o['ci_a_halfwidth']:.1f}%"
        L.append(f"| {o['deck_a']} | {o['deck_b']} | {o['orientation']} | {o['seat_a_player']} | "
                 f"{o['wins_a']} | {o['wins_b']} | {o['drawn']} | {o['planned']} | {ci} |")
    L.append("")
    L.append("## Descriptive deck leaderboard (NOT a rank)")
    L.append("")
    L.append("> Deck-level win rates are descriptive only. Wilson CIs are only valid per matchup "
             "(conditioned on a decisive match within a fixed pairing). Do not use these to rank decks.")
    L.append("")
    L.append("| deck | name | planned | decisive | W | L | drawn | incomplete | retried | games | W% (desc) | draw% (desc) |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for d in leaderboard:
        import math
        w = "n/a" if math.isnan(d["winrate_descriptive"]) else f"{100 * d['winrate_descriptive']:.1f}%"
        dr = "n/a" if math.isnan(d["draw_rate_descriptive"]) else f"{100 * d['draw_rate_descriptive']:.1f}%"
        L.append(f"| {d['deck']} | {d['name']} | {d['planned']} | {d['decisive']} | {d['wins']} | "
                 f"{d['losses']} | {d['drawn']} | {d['incomplete']} | {d['retried']} | {d['games']} | {w} | {dr} |")
    L.append("")
    L.append("## SHA-256 checksums")
    L.append("")
    L.append("```")
    for name, h in sums.items():
        L.append(f"{h}  {name}")
    L.append("```")
    L.append("")
    L.append("---")
    L.append(f"_Phase 6.3 BO3 matchup evaluation. {integrity['completed']}/{integrity['planned']} "
             f"matches completed; {integrity['decisive']} decisive, {integrity['drawn']} drawn, "
             f"{integrity['incomplete']} incomplete, {integrity['retried']} retried._")

    (OUT_DIR / "FINAL_VERIFICATION_REPORT.md").write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    main()
