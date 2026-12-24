"""Pool baseline evaluation harness (Milestone 3, Package 1 — EOR 2026 Chicago holdout).

Pits each of the six baseline agent configurations, one at a time, against a fixed
reference agent (``greedy``) on the verified competitive pool, in both seat orders.
The six candidates are compared on identical protocol, seeds and opponent conditions.

Three passes (each a separate set of matches):

  bo1       best-of-1, same deck for both players (registered decks, NoSideboard).
            Measures raw agent quality on a given board.
  bo3_nosb  best-of-3, same deck for both players (NoSideboard for both players).
            Measures best-of-3 agent quality (first-player management only).
  bo3_sb    best-of-3, CROSS-DECK: the candidate plays deck i and the reference
            plays the pool's next deck (i+1 mod n).  Both players use the SAME
            ``TableSideboard`` policy, whose matchup table is a single *neutral*
            warm-up table built from a full cross-pool round-robin of
            best-of-1 games (every ordered deck pair, reference agent on both sides).  A sideboard pass is only meaningful
            cross-deck: in same-deck play every matchup delta is exactly zero (the only deck
             holding a card IS that deck), so ``TableSideboard`` can never swap.

Pool integrity: the pool status vocabulary is two-valued —
``development_benchmark`` (the optimiser may learn from the pool) or
``competitive_holdout`` (the pool is reserved for competitive evaluation and
must never inform development).  This harness declares its intended usage
(``--usage``, default ``development``) and the two-direction vocabulary gate
refuses any run whose declared usage does not match the pool's manifest status
(a development run never on a ``competitive_holdout`` pool, a competitive run
never on a ``development_benchmark`` pool).  The manifest is verified (hashes,
composition, legality, statistics) before any match is played, and every match
record carries the manifest path, SHA-256, holdout status and ruleset identity.

Determinism: match seeds are derived from (pass, agent, pair, seat, repeat)
only; with a fixed ``PYTHONHASHSEED`` a run is reproducible.  The seed scheme
and hash seed are recorded in every summary and in the report.

    python -m ctcg.sim.eval_pool --workers 8
"""
from __future__ import annotations

# Import order matters (pre-existing circular import between ``ctcg.optim`` and
# ``ctcg.sim.match``): the ``ctcg.optim`` package must be fully initialised
# BEFORE anything imports ``ctcg.sim.match``.
import ctcg.optim  # noqa: F401

import argparse
import hashlib
import json
import os
import platform
import subprocess
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from ..cards import CardDB, Deck, load_cards
from ..cards.textdeck import check_pool_usage, load_pool, verify_pool_manifest
from ..optim.matchup import MatchupTable
from .tournament import wilson

REPO_ROOT = Path(__file__).resolve().parents[3]

# The six experimental candidate configurations (exact strings; ``MODEL`` is
# replaced by the resolved absolute model path before any match is scheduled).
BASE_AGENTS = ["random", "greedy", "greedy:2", "mc:4:1:5", "greedy@MODEL", "mc:4:1:5@MODEL"]
PASSES = ("bo1", "bo3_nosb", "bo3_sb")
SEAT_ORDER = ("p0", "p1")      # p0 = candidate as player 0, p1 = candidate as player 1
SEED_BASE = 100_000
WU_BASE = 5_000_000            # warm-up seed space (distinct from candidate passes)

_DB_CACHE: dict[str, CardDB] = {}


def _db(data_dir: str) -> CardDB:
    if data_dir not in _DB_CACHE:
        _DB_CACHE[data_dir] = load_cards(data_dir)
    return _DB_CACHE[data_dir]


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _git_head() -> str | None:
    try:
        out = subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO_ROOT,
                             capture_output=True, text=True, timeout=10)
        return out.stdout.strip() or None
    except Exception:
        return None


def _seed(base: int, idx1: int, idx2: int, seat: int, rep: int) -> int:
    """Deterministic seed: base + idx1*100_000 + idx2*1000 + seat*10 + rep."""
    return base + idx1 * 100_000 + idx2 * 1000 + seat * 10 + rep


# ---------------------------------------------------------------------------
# Worker
# ---------------------------------------------------------------------------

def _task_main(task: tuple) -> dict:
    """Play one match inside a worker.

    Task: (data_dir, cand_deck, cand_name, cand_sha, opp_deck, opp_name,
           cand_spec, opp_spec, seed, pass_name, seat, table_dict)

    ``cand_*`` is the candidate side (or, for the warm-up, the reference
    playing the first deck) and ``opp_*`` the opponent side.  Same-deck passes
    set ``cand_deck is opp_deck``.  ``table_dict`` is non-None only for the
    ``bo3_sb`` pass (the shared neutral warm-up MatchupTable)."""
    (data_dir, cand_deck, cand_name, cand_sha, opp_deck, opp_name,
     cand_spec, opp_spec, seed, pass_name, seat, table_dict) = task
    from .match import play_match
    from ..optim.matchup import NoSideboard, TableSideboard
    db = _db(data_dir)
    fmt = "bo1" if pass_name == "bo1" else "bo3"
    if pass_name == "bo3_sb":
        policy0 = policy1 = TableSideboard(MatchupTable.from_dict(table_dict))
    elif pass_name == "bo3_nosb":
        policy0 = policy1 = NoSideboard()
    else:
        policy0 = policy1 = None
    if seat == "p0":
        deck0, deck1 = cand_deck, opp_deck
        agent, agent1 = cand_spec, opp_spec
    else:
        deck0, deck1 = opp_deck, cand_deck
        agent, agent1 = opp_spec, cand_spec
    t0 = time.perf_counter()
    res = play_match(db, deck0, deck1, fmt=fmt, agent=agent, seed=seed,
                     policy0=policy0, policy1=policy1, agent1=agent1)
    secs = time.perf_counter() - t0
    cand_idx = 0 if seat == "p0" else 1
    return {
        "pass": pass_name, "agent": cand_spec, "reference": opp_spec,
        "deck": cand_name, "deck_sha256": cand_sha, "opp_deck": opp_name,
        "seat": seat, "seed": seed,
        "fmt": fmt, "winner": res.winner, "score": list(res.score),
        "candidate_points": res.points if cand_idx == 0 else 1.0 - res.points,
        "candidate_games_won": res.score[cand_idx], "candidate_games_total": len(res.records),
        "turns_total": sum(r["turns"] for r in res.records),
        "first_player": res.records[0]["first"] if res.records else None,
        "sideboarded": [list(s) for s in res.sideboarded],
        "records": [{k: (list(v) if isinstance(v, tuple) else v) for k, v in r.items()}
                    for r in res.records],
        "seconds": round(secs, 3),
    }


def _run_pass(tasks: list[tuple], workers: int | None, label: str) -> list[dict]:
    workers = workers or os.cpu_count() or 1
    total = len(tasks)
    pool = None
    if workers <= 1:
        it = map(_task_main, tasks)
    else:
        pool = ProcessPoolExecutor(max_workers=workers)
        it = pool.map(_task_main, tasks, chunksize=max(1, total // (workers * 4)))
    out: list[dict] = []
    step = max(1, total // 10)
    for i, r in enumerate(it, 1):
        out.append(r)
        if i % step == 0 or i == total:
            print(f"  [{label}] {i}/{total} matches done", flush=True)
    if pool is not None:
        pool.shutdown()
    return out


def _warmup_table(decks, ref_spec: str, data_dir: str,
                  workers: int | None, label: str) -> MatchupTable:
    """Build one neutral card-advantage table from a FULL cross-pool round-robin:
    every ordered pair (i, j), i != j, plays one best-of-1 game with
    player0 = deck i and player1 = deck j (registered decks, no sideboarding).

    Why a round-robin: ``MatchupTable.delta(c, lg)`` compares my points against
    legend ``lg`` in the games where I *held card c* against my overall average
    against ``lg``.  In a single fixed-deck matchup those are identical (I hold
    the same cards in every game), so every delta is exactly zero and
    ``TableSideboard`` can never find a legal swap.  A full round-robin makes
    "my card set" vary across games — each of the 27 decks plays as player 0 and
    as player 1 — so the deltas are non-zero and the table carries real
    card-vs-legend advantage knowledge.

    The table is independent of the six candidates and is handed, unchanged, to
    every ``bo3_sb`` match — identical for both players of every candidate match.
    """
    n = len(decks)
    tasks = []
    for i in range(n):
        pi, di = decks[i]
        for j in range(n):
            if i == j:
                continue
            pj, dj = decks[j]
            seed = _seed(WU_BASE, i, j, 0, 0)
            tasks.append((data_dir, di, pi.filename, pi.sha256, dj, pj.filename,
                          ref_spec, ref_spec, seed, "bo1", "p0", None))
    print(f"warm-up: {len(tasks)} cross-pool best-of-1 games (full round-robin, registered decks)",
          flush=True)
    records = _run_pass(tasks, workers, label)
    t = MatchupTable()
    for r in records:
        for g in r["records"]:
            t.add_game(g)
    nz = sum(1 for e in t.card.values() if e[1] and abs(e[0] / e[1] - 0.5) > 1e-9)
    print(f"warm-up: table games={t.games}  card entries={len(t.card)}  "
          f"base legends={len(t.base)}  (entries off 50%: {nz})", flush=True)
    return t


# ---------------------------------------------------------------------------
# Statistics
# ---------------------------------------------------------------------------

def _ci95(p: float, n: int) -> list[float]:
    """95% Wilson interval (z=1.96) around rate p from n trials."""
    hw = wilson(p, n)
    return [round(max(0.0, p - hw), 4), round(min(1.0, p + hw), 4)]


def _rank(records: list[dict], agents: list[str]) -> list[dict]:
    rows = []
    for spec in agents:
        rs = [r for r in records if r["agent"] == spec]
        matches = len(rs)
        won = sum(1 for r in rs if r["candidate_points"] >= 1.0)
        tied = sum(1 for r in rs if 0.0 < r["candidate_points"] < 1.0)
        games = sum(r["candidate_games_total"] for r in rs)
        gw = sum(r["candidate_games_won"] for r in rs)
        swapped = sum(1 for r in rs if any(any(s) for s in r["sideboarded"]))
        per_deck = []
        for d in sorted({r["deck"] for r in rs}):
            dr = [r for r in rs if r["deck"] == d]
            dm, dwon = len(dr), sum(1 for r in dr if r["candidate_points"] >= 1.0)
            dg = sum(r["candidate_games_total"] for r in dr)
            dgw = sum(r["candidate_games_won"] for r in dr)
            per_deck.append({
                "deck": d, "opp_deck": dr[0]["opp_deck"], "matches": dm,
                "match_winrate": round(dwon / dm, 4), "match_ci95": _ci95(dwon / dm, dm),
                "games": dg, "games_won": dgw,
                "games_rate": round(dgw / dg, 4), "games_ci95": _ci95(dgw / dg, dg),
            })
        rows.append({
            "agent": spec,
            "matches": matches, "matches_won": won, "matches_tied": tied,
            "match_winrate": round(won / matches, 4), "match_ci95": _ci95(won / matches, matches),
            "games": games, "games_won": gw,
            "games_rate": round(gw / games, 4) if games else 0.0,
            "games_ci95": _ci95(gw / games, games) if games else [0.0, 0.0],
            "matches_with_sideboard_swaps": swapped,
            "avg_seconds_per_match": round(sum(r["seconds"] for r in rs) / matches, 3),
            "per_deck": per_deck,
        })
    rows.sort(key=lambda r: r["games_rate"], reverse=True)
    return rows


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="M3-P1 pool baseline: six agents vs fixed reference on a verified holdout pool")
    ap.add_argument("--data", default=str(REPO_ROOT / "data"))
    ap.add_argument("--pool", default=None, help="pool directory (default: data/training_data/eor2026/chicago)")
    ap.add_argument("--manifest", default=None, help="pool manifest (default: data/pools/eor2026_chicago/manifest.json)")
    ap.add_argument("--model", default=None, help="model file for the two @-agents (default: data/models/value_v4.json)")
    ap.add_argument("--reference", default="greedy", help="fixed reference agent spec (default: greedy)")
    ap.add_argument("--usage", choices=["development", "competitive"], default="development",
                    help="declared use of the pool (default: development) — must match the "
                         "manifest's holdout_status vocabulary or the run is refused")
    ap.add_argument("--passes", nargs="+", default=list(PASSES), choices=list(PASSES))
    ap.add_argument("--decks", type=int, default=None, help="evaluate only the first N pool decks (smoke runs)")
    ap.add_argument("--repeats", type=int, default=3, help="matches per (agent, pair, seat) (default: 3)")
    ap.add_argument("--workers", type=int, default=None, help="worker processes (default: all cores)")
    ap.add_argument("--out", default=str(REPO_ROOT / "results" / "eor2026_chicago_baseline"))
    a = ap.parse_args(argv)

    if a.repeats < 1:
        raise SystemExit("--repeats must be >= 1")

    data_dir = str(Path(a.data).resolve())
    pool_dir = Path(a.pool) if a.pool else Path(data_dir) / "training_data" / "eor2026" / "chicago"
    manifest_path = Path(a.manifest) if a.manifest else Path(data_dir) / "pools" / "eor2026_chicago" / "manifest.json"
    model = str(Path(a.model).resolve()) if a.model else str((Path(data_dir) / "models" / "value_v4.json").resolve())

    db = _db(data_dir)
    parsed = load_pool(pool_dir, db)
    if a.decks:
        parsed = parsed[: a.decks]
    decks = [(p, p.to_deck()) for p in parsed]
    n = len(decks)
    if n < 2:
        raise SystemExit("pool has fewer than 2 decks; the cross-deck sideboard pass needs at least 2")

    # -- holdout integrity gates (fail loud; never skip silently) ------------
    illegal = [(p.filename, [str(i) for i in p.issues(db)]) for p in parsed if p.issues(db)]
    if illegal:
        raise SystemExit(f"refusing to evaluate illegal decks: {illegal}")
    if not manifest_path.is_file():
        raise SystemExit(f"pool manifest not found: {manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    problems = verify_pool_manifest(manifest_path, data_dir, pool_dir)
    if problems:
        raise SystemExit("pool manifest verification FAILED (holdout integrity gate):\n  " + "\n  ".join(problems))
    # -- two-direction vocabulary gate (M3-P2 Step 1): declared usage must match
    #    the pool's status; a mismatch (incl. the retired "independent" label)
    #    is a hard error, never silently reclassified.
    usage_problems = check_pool_usage(manifest, a.usage)
    if usage_problems:
        raise SystemExit("pool status vocabulary gate FAILED:\n  " + "\n  ".join(usage_problems))

    agents = [s.replace("MODEL", model) for s in BASE_AGENTS]
    manifest_block = {
        "path": str(manifest_path),
        "sha256": _sha256(manifest_path),
        "event": manifest["event"]["name"],
        "holdout_status": manifest["holdout_status"],
        "usage_mode": a.usage,
        "ruleset_id": manifest["ruleset"]["ruleset_id"],
        "ruleset_version": manifest["ruleset"]["version"],
    }
    # Cross-deck pairing for the bo3_sb pass: candidate plays deck i, the
    # reference plays the pool's next deck (i+1 mod n).  Deterministic.
    pair_idx = [(i, (i + 1) % n) for i in range(n)]
    provenance = {
        "manifest": manifest_block,
        "software": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "python_hash_seed": os.environ.get("PYTHONHASHSEED"),
            "git_head": _git_head(),
        },
        "protocol": {
            "description": ("Each candidate is pitted against the fixed reference agent in both seat "
                            "orders.  bo1 and bo3_nosb are SAME-DECK (both players play deck i; measures "
                            "raw / best-of-3 agent quality).  bo3_sb is CROSS-DECK (candidate plays deck "
                            "i, reference plays deck (i+1) mod n) with both players using the SAME "
                            "TableSideboard policy built from a single neutral warm-up table, because a "
                            "sideboard is only meaningful cross-deck — on same-deck play every matchup "
                            "delta is exactly zero and no swap is ever legal."),
            "agents": agents,
            "reference": a.reference,
            "seats": ["candidate_p0 (agent=cand, agent1=ref)", "candidate_p1 (agent=ref, agent1=cand)"],
            "seeds": (f"candidate passes: seed = {SEED_BASE} + pass_idx*1_000_000 + agent_idx*100_000 "
                      f"+ pair_idx*1000 + seat*10 + repeat;  warm-up: base {WU_BASE} + i*100_000 + j*1000 "
                      "(ordered round-robin pair, player0 = deck i, player1 = deck j)"),
            "first_player": "play_match default (seed % 2); rotates across tasks",
            "pick_first": "loser starts (NoSideboard/TableSideboard default; no unmodelled heuristic)",
            "bo1_policy": "NoSideboard (registered decks) for both players",
            "bo3_nosb_policy": "NoSideboard for both players",
            "bo3_sb_policy": ("TableSideboard(table = one neutral warm-up table from a full cross-pool "
                              "best-of-1 round-robin, reference agent on both sides of every ordered deck "
                              "pair; the SAME table is given to both players of every candidate match)"),
            "bo3_sb_pairing": "cand=deck i, ref=deck (i+1) mod n, for i in 0..n-1",
        },
        "pool": {
            "directory": str(pool_dir),
            "decks": len(decks),
            "holdout_status": manifest["holdout_status"],
            "holdout_note": manifest.get("holdout_note"),
            "known_anomalies": manifest.get("known_anomalies", []),
        },
    }

    out_root = Path(a.out)
    out_root.mkdir(parents=True, exist_ok=True)
    summary: dict = {"provenance": provenance, "passes": {}}

    # Pre-compute the (candidate, opponent) deck objects per pair index.
    def deck_at(i: int):
        p, d = decks[i]
        return d, p.filename, p.sha256

    pairs = []
    for ci, oi in pair_idx:
        cd, cn, cs = deck_at(ci)
        od, on, _ = deck_at(oi)
        pairs.append((cd, cn, cs, od, on))

    # Neutral warm-up table (only needed for bo3_sb).
    warm_dict = None
    if "bo3_sb" in a.passes:
        warm_table = _warmup_table(decks, a.reference, data_dir, a.workers, "warmup")
        warm_dict = warm_table.to_dict()
        warm_sha = hashlib.sha256(json.dumps(warm_dict, sort_keys=True).encode()).hexdigest()
        provenance["protocol"]["bo3_sb_warmup_table"] = {
            "games": warm_table.games, "sha256": warm_sha,
            "source": ("full cross-pool round-robin (every ordered deck pair, best-of-1, "
                        "registered decks); independent of the six candidates"),
        }

    pass_idx = {p: i for i, p in enumerate(PASSES)}
    for pass_name in a.passes:
        tasks = []
        for ai, spec in enumerate(agents):
            if pass_name in ("bo1", "bo3_nosb"):
                # SAME-DECK: candidate vs reference both play deck i.
                for di in range(n):
                    d, dn, ds = deck_at(di)
                    for si, seat in enumerate(SEAT_ORDER):
                        for rep in range(a.repeats):
                            seed = _seed(SEED_BASE + pass_idx[pass_name] * 1_000_000, ai, di, si, rep)
                            tasks.append((data_dir, d, dn, ds, d, dn, spec, a.reference,
                                         seed, pass_name, seat, None))
            else:
                # CROSS-DECK: candidate plays deck i, reference plays deck (i+1) mod n.
                for pi, (cd, cn, cs, od, on) in enumerate(pairs):
                    for si, seat in enumerate(SEAT_ORDER):
                        for rep in range(a.repeats):
                            seed = _seed(SEED_BASE + pass_idx[pass_name] * 1_000_000, ai, pi, si, rep)
                            tasks.append((data_dir, cd, cn, cs, od, on, spec, a.reference,
                                         seed, pass_name, seat, warm_dict))
        print(f"pass {pass_name}: {len(tasks)} matches", flush=True)
        t0 = time.time()
        records = _run_pass(tasks, a.workers, pass_name)
        wall = time.time() - t0
        records.sort(key=lambda r: (r["agent"], r["deck"], r["opp_deck"], r["seat"], r["seed"]))

        rec_file = out_root / f"records_{pass_name}.jsonl"
        with open(rec_file, "w", encoding="utf-8") as f:
            for r in records:
                f.write(json.dumps({**r, "manifest": manifest_block}, ensure_ascii=False) + "\n")

        summary["passes"][pass_name] = {
            "records_file": str(rec_file),
            "n_matches": len(records),
            "wall_seconds": round(wall, 1),
            "ranking": _rank(records, agents),
        }

    # Cross-pass comparison (mean games-rate across the passes actually run).
    cmp_rows = []
    for spec in agents:
        across = []
        for pn in a.passes:
            row = next(r for r in summary["passes"][pn]["ranking"] if r["agent"] == spec)
            across.append({"pass": pn, "games_rate": row["games_rate"], "ci95": row["games_ci95"],
                           "matches": row["matches"]})
        mean = sum(p["games_rate"] for p in across) / max(1, len(across))
        cmp_rows.append({"agent": spec, "mean_games_rate": round(mean, 4), "passes": across})
    cmp_rows.sort(key=lambda r: -r["mean_games_rate"])
    summary["cross_pass_comparison"] = cmp_rows

    with open(out_root / "SUMMARY.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    # -- console report -------------------------------------------------------
    print(f"\n=== M3-P1 pool baseline — {manifest_block['event']} ({n} decks) ===")
    print(f"reference agent: {a.reference}   manifest sha256: {manifest_block['sha256'][:16]}…  "
          f"holdout: {manifest_block['holdout_status']}")
    for pn in a.passes:
        print(f"\n--- {pn} ---")
        for rank, row in enumerate(summary["passes"][pn]["ranking"], 1):
            extra = f"  swaps {row['matches_with_sideboard_swaps']}/{row['matches']}" if pn == "bo3_sb" else ""
            print(f"  {rank}. {row['agent']:<34} games {row['games_won']:>3}/{row['games']:<3} "
                  f"{row['games_rate'] * 100:5.1f}% ±{(row['games_ci95'][1] - row['games_ci95'][0]) / 2 * 100:4.1f} "
                  f"| matches {row['matches_won']}/{row['matches']} "
                  f"{row['match_winrate'] * 100:5.1f}% ±{(row['match_ci95'][1] - row['match_ci95'][0]) / 2 * 100:4.1f}"
                  f" | {row['avg_seconds_per_match']:6.2f}s/match{extra}")
    print(f"\n--- cross-pass mean games-rate ---")
    for rank, row in enumerate(cmp_rows, 1):
        print(f"  {rank}. {row['agent']:<34} {row['mean_games_rate'] * 100:5.1f}%")
    print(f"\nSaved to {out_root}/")


if __name__ == "__main__":
    main()
