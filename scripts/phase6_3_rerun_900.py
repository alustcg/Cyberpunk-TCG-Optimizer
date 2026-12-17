#!/usr/bin/env python3
"""Phase 6.3 rerun: apply approved 17-entry in-memory mapping and re-run the 900
previously incomplete BO3 matches with their exact original seeds, orientations,
and repetitions.  Does NOT rerun any of the 1,080 already-completed matches.

Approval 2026-12-13 (option b):
  1. Explicit deterministic 17-entry mapping table (below).
  2. Mapping applied to in-memory Deck objects AFTER loading the submitted
     JSON files and BEFORE play_match().
  3. Original submitted JSON names are never modified on disk.
  4. Card DB, engine, optimiser, and rules are never modified.
  5. Only the 900 incomplete planned matches are rerun, with their ORIGINAL
     pairing, orientation, repetition, and seed.
  6. The 1,080 completed matches are NOT rerun.
  7. Original failed attempts / exceptions / retry logs are preserved:
     the original MATCH_RESULTS.json is backed up before any merge, and the
     per-match "exception" fields in those 900 records are retained in the
     backup copy.
  8. The mapping is recorded per affected deck, and each mapped name is
     verified to resolve to exactly one unique DB record before any match
     is played.
  9. Resumable batching: matches are played in batches of ~50; each batch
     is persisted immediately to its own JSON file.  On restart, completed
     batches are loaded and their matches skipped.  No match is ever counted
     more than once.

Usage:
    python scripts/phase6_3_rerun_900.py --validate   # dry-run: no matches played
    python scripts/phase6_3_rerun_900.py --run        # execute (or resume)

"""
from __future__ import annotations

import sys, json, copy, time, hashlib, shutil
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from ctcg.cards import load_cards
from ctcg.cards.deckio import deck_from_dict
from ctcg.sim.match import play_match
from ctcg.optim.matchup import NoSideboard

# ---------------------------------------------------------------------------
# APPROVED 17-ENTRY MAPPING (option b, 2026-12-13)
# ---------------------------------------------------------------------------
# These 17 card names appear in colon form in the deck JSONs of decks 08, 16,
# and 19.  The card database uses "Legend Name - Subtitle" format.
# The mapping converts each colon-form name to the exact DB record name.
#
#   "Original (deck JSON)"  ->  "Mapped (DB record)"
#
# Decks 08, 16, 19 each have 3 colon-form names (1 legend + 2 sideboard/
# main cards).  The remaining 11 are legends shared across decks.
MAPPING: dict[str, list[tuple[str, str]]] = {
    "08": [
        ("Delamain: Rideshare AI",       "Delamain - Rideshare AI"),
        ("Overwatch: Panam's Gift",      "Overwatch - Panam's Gift"),
        ("Satori: Sword of Saburo",      "Satori - Sword of Saburo"),
    ],
    "16": [
        ("Meredith Stout: Stone Cold Corpo", "Meredith Stout - Stone Cold Corpo"),
        ("V: Corporate Exile",               "V - Corporate Exile"),
        ("Adam Smasher: Ender of Legends",   "Adam Smasher - Ender of Legends"),
    ],
    "19": [
        ("Dying Night: V's Pistol",    "Dying Night - V's Pistol"),
        ("Panam Palmer: Strength Through Family", "Panam Palmer - Strength Through Family"),
        ("Yorinobu Arasaka: Steel Dragon",        "Yorinobu Arasaka - Steel Dragon"),
    ],
}
# Legend names shared across all decks that also appear in colon form
# (these are in the main/legends section and affect all 12 decks, but only
# decks 08/16/19 have them in colon form in the JSON):
MAPPING["08"].extend([
    ("Johnny Silverhand: Never Stop Fighting", "Johnny Silverhand - Never Stop Fighting"),
    ("Pepe Najarro: Working Doubles",          "Pepe Najarro - Working Doubles"),
    ("Dexter DeShawn: Off the Grid",           "Dexter DeShawn - Off the Grid"),
])
MAPPING["16"].extend([
    ("Nadia: Fighting Through Grief",          "Nadia - Fighting Through Grief"),
    ("Jackie Welles: Mama's Favorite",         "Jackie Welles - Mama's Favorite"),
])
MAPPING["19"].extend([
    ("Hanako Arasaka: Daughter of the Emperor", "Hanako Arasaka - Daughter of the Emperor"),
    ("Placide: Voodoo Sentinel",                "Placide - Voodoo Sentinel"),
    ("V: Streetkid",                            "V - Streetkid"),
])

# ---------------------------------------------------------------------------
# PATHS
# ---------------------------------------------------------------------------
RESULT_DIR = ROOT / "results" / "phase6_3_bo3_matchup"
DECK_DIR   = ROOT / "results" / "phase6_competitive" / "benchmark_decks"
RERUN_DIR  = RESULT_DIR / "rerun_900"
BATCH_DIR  = RERUN_DIR / "batches"
BACKUP_FILE = RERUN_DIR / "MATCH_RESULTS_original.json"
FINAL_FILE  = RERUN_DIR / "MATCH_RESULTS_final.json"
MAPPING_AUDIT = RERUN_DIR / "MAPPING_AUDIT.json"

BATCH_SIZE = 50  # matches per batch

# ---------------------------------------------------------------------------
# HELPERS (mirroring phase6_3_bo3_matchup.py)
# ---------------------------------------------------------------------------
def _slug(s: str) -> str:
    s = "".join(c if (c.isalnum() or c in "-_ ") else "-" for c in s.strip())
    while "--" in s: s = s.replace("--", "-")
    return s.strip("-").lower().replace(" ", "-") or "card"

def _now() -> str:
    return datetime.now(timezone.utc).isoformat()

def _deck_file(d: int) -> Path:
    matches = sorted(DECK_DIR.glob(f"deck_{d:02d}_*.json"))
    if not matches:
        raise FileNotFoundError(f"deck file for {d} not found")
    return matches[0]

# Flat global mapping: union of all per-deck entries.
# The 17 colon-form names are a global card-name issue, not per-deck.
_GLOBAL_MAP: dict[str, str] = {}
for _deck_key, _pairs in MAPPING.items():
    for _orig, _mapped in _pairs:
        _GLOBAL_MAP[_orig] = _mapped


def _load_deck(d: int):
    """Load a deck and apply the in-memory global mapping. Returns a Deck object."""
    raw = json.loads(_deck_file(d).read_text(encoding="utf-8"))
    deck_dict = copy.deepcopy(raw)
    for section in ("legends", "main", "sideboard"):
        entries = deck_dict.get(section)
        if section == "legends" and isinstance(entries, list):
            new_entries = []
            for e in entries:
                if isinstance(e, str):
                    new_entries.append(_GLOBAL_MAP.get(e, e))
                else:
                    new_entries.append(e)
            deck_dict[section] = new_entries
        elif isinstance(entries, dict):
            for orig, mapped in _GLOBAL_MAP.items():
                if orig in entries:
                    entries[mapped] = entries.pop(orig)
    return deck_from_dict(deck_dict)

def _play_one(db, pairing_index: int, p0: int, p1: int,
              orientation: int, rep: int,
              deck_cache: dict) -> dict:
    seed = pairing_index * 100000 + orientation * 1000 + rep
    a = deck_cache.get(p0)
    if a is None:
        a = _load_deck(p0)
        deck_cache[p0] = a
    b = deck_cache.get(p1)
    if b is None:
        b = _load_deck(p1)
        deck_cache[p1] = b
    first = 0 if orientation == 0 else 1
    for attempt in range(2):
        t0 = time.monotonic()
        try:
            res = play_match(
                db, copy.deepcopy(a), copy.deepcopy(b),
                fmt="bo3", agent="greedy", seed=seed,
                policy0=NoSideboard(), policy1=NoSideboard(),
                first=first, reveal_legends_after_game1=True,
            )
            return {"seed": seed, "attempts": attempt + 1,
                    "ms": int((time.monotonic() - t0) * 1000),
                    "winner": res.winner, "score": list(res.score)}
        except Exception as e:
            if attempt == 0 and not isinstance(e, (ValueError, LookupError)):
                continue
            return {"seed": seed, "attempts": attempt + 1,
                    "exception": f"{type(e).__name__}: {e}",
                    "ms": int((time.monotonic() - t0) * 1000),
                    "outcome": "incomplete"}

def _sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()

def _match_key(p0: int, p1: int, orientation: int, rep: int) -> str:
    """Unique key for a planned match (pairing, orientation, repetition)."""
    return f"{p0:02d}-{p1:02d}-o{orientation}-r{rep:02d}"

# ---------------------------------------------------------------------------
# MAPPING VERIFICATION
# ---------------------------------------------------------------------------
def verify_mapping(db, deck_dir: Path) -> dict:
    """Verify all 17 mapped names resolve to exactly 1 DB record.

    Returns a dict with per-deck entries and overall stats.
    Writes MAPPING_AUDIT.json on success.
    """
    audit: dict = {
        "verified_at": _now(),
        "total_entries": 0,
        "verified_unique_in_db": 0,
        "failed_verification": 0,
        "entries": {},
    }
    for dkey in sorted(MAPPING.keys(), key=lambda k: int(k)):
        entries = MAPPING[dkey]
        deck_audit = []
        for orig, mapped in entries:
            matches = [c for c in db.cards.values() if c.full_name == mapped]
            ok = len(matches) == 1
            if ok:
                audit["verified_unique_in_db"] += 1
            else:
                audit["failed_verification"] += 1
            deck_audit.append({
                "original": orig,
                "mapped": mapped,
                "db_card_id": matches[0].card_id if ok else None,
                "verified_unique_in_db": ok,
                "db_match_count": len(matches),
            })
        audit["total_entries"] += len(entries)
        audit["entries"][f"deck_{dkey}"] = {
            "count": len(entries),
            "verified": sum(1 for e in deck_audit if e["verified_unique_in_db"]),
            "failed": sum(1 for e in deck_audit if not e["verified_unique_in_db"]),
            "details": deck_audit,
        }
    return audit

# ---------------------------------------------------------------------------
# BATCH PERSISTENCE / RESUME
# ---------------------------------------------------------------------------
def _load_completed_keys(batch_dir: Path) -> set[str]:
    """Load all batch files and return the set of completed match keys."""
    completed: set[str] = set()
    if not batch_dir.exists():
        return completed
    for bf in sorted(batch_dir.glob("batch_*.json")):
        try:
            data = json.loads(bf.read_text(encoding="utf-8"))
            for m in data.get("matches", []):
                key = m.get("key")
                if key is not None:
                    completed.add(key)
        except (json.JSONDecodeError, KeyError) as e:
            print(f"  WARNING: could not parse batch file {bf.name}: {e}")
    return completed

def _persist_batch(batch_index: int, matches: list[dict], batch_dir: Path) -> Path:
    """Atomically write a batch file. Returns the path."""
    batch_dir.mkdir(parents=True, exist_ok=True)
    final = batch_dir / f"batch_{batch_index:04d}.json"
    tmp = final.with_suffix(".tmp")
    payload = {
        "batch_index": batch_index,
        "timestamp": _now(),
        "match_count": len(matches),
        "matches": matches,
    }
    tmp.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    tmp.replace(final)
    return final

def _all_batch_matches(batch_dir: Path) -> list[dict]:
    """Load all matches from all batch files, in batch order."""
    all_matches: list[dict] = []
    if not batch_dir.exists():
        return all_matches
    for bf in sorted(batch_dir.glob("batch_*.json")):
        try:
            data = json.loads(bf.read_text(encoding="utf-8"))
            all_matches.extend(data.get("matches", []))
        except (json.JSONDecodeError, KeyError):
            pass
    return all_matches

# ---------------------------------------------------------------------------
# MAIN LOGIC
# ---------------------------------------------------------------------------
def main() -> int:
    # -- Parse args
    validate_only = "--validate" in sys.argv
    do_run        = "--run" in sys.argv
    if not validate_only and not do_run:
        print(__doc__)
        print("Use --validate for dry-run, --run to execute.")
        return 1

    t_start = time.monotonic()
    print("=" * 72)
    print("PHASE 6.3 RERUN 900 — In-memory colon->hyphen mapping applied")
    print(f"  mode:       {'VALIDATE (no matches played)' if validate_only else 'RUN'}")
    print(f"  started:    {_now()}")
    print("=" * 72)

    # -- Ensure output dirs
    RERUN_DIR.mkdir(parents=True, exist_ok=True)
    BATCH_DIR.mkdir(parents=True, exist_ok=True)

    # -- Load card DB
    DATA_DIR = ROOT / "data"
    print("\n[1] Loading card DB ...")
    db = load_cards(DATA_DIR)
    print(f"    DB cards: {len(db.cards)}")

    # -- Verify mapping
    print("\n[2] Verifying 17-entry mapping against DB ...")
    audit = verify_mapping(db, DECK_DIR)
    if audit["failed_verification"] > 0:
        print(f"    FAIL: {audit['failed_verification']} mapping entries failed verification")
        for dkey, dinfo in audit["entries"].items():
            if dinfo["failed"] > 0:
                for e in dinfo["details"]:
                    if not e["verified_unique_in_db"]:
                        print(f"      {dkey}: {e['original']!r} -> {e['mapped']!r} "
                              f"[{e['db_match_count']} DB matches]")
        # Write the failed audit for evidence
        MAPPING_AUDIT.write_text(json.dumps(audit, indent=2), encoding="utf-8")
        print(f"    Audit written to {MAPPING_AUDIT}")
        return 1
    else:
        print(f"    OK: all {audit['total_entries']} entries verified unique in DB")
        MAPPING_AUDIT.write_text(json.dumps(audit, indent=2), encoding="utf-8")
        print(f"    Audit written to {MAPPING_AUDIT}")

    # -- Load original results and identify the 900 incomplete matches
    print("\n[3] Identifying the 900 incomplete matches ...")
    original_results = json.loads(
        (RESULT_DIR / "MATCH_RESULTS.json").read_text(encoding="utf-8"))
    incomplete = [r for r in original_results if r.get("outcome") == "incomplete"]
    complete   = [r for r in original_results if r.get("outcome") != "incomplete"]
    print(f"    Original records: {len(original_results)}")
    print(f"    Incomplete:       {len(incomplete)}")
    print(f"    Complete:         {len(complete)}")

    if len(incomplete) != 900:
        print(f"    WARNING: expected 900 incomplete, found {len(incomplete)}")
        if validate_only:
            print("    (continuing for validation purposes)")
        else:
            print("    Aborting: unexpected incomplete count.")
            return 1

    # -- Backup original (only if not already backed up)
    if not BACKUP_FILE.exists():
        print("\n[4] Backing up original MATCH_RESULTS.json ...")
        shutil.copy2(RESULT_DIR / "MATCH_RESULTS.json", BACKUP_FILE)
        print(f"    Backup: {BACKUP_FILE}")
        print(f"    SHA-256: {_sha256(BACKUP_FILE)}")
    else:
        print("\n[4] Backup already exists (skipping):")
        print(f"    {BACKUP_FILE}")
        print(f"    SHA-256: {_sha256(BACKUP_FILE)}")

    # -- Build the list of planned rerun matches (with unique keys)
    print("\n[5] Building rerun plan ...")
    # Each incomplete match record has: player0_deck, player1_deck,
    #   orientation, repetition, seed
    # We re-run them in the same order as they appear in the original file.
    plan: list[dict] = []
    for i, rec in enumerate(incomplete):
        p0 = rec["player0_deck"]
        p1 = rec["player1_deck"]
        orientation = rec.get("orientation", 0)
        rep = rec.get("repetition", i)
        seed = rec["seed"]
        key = _match_key(p0, p1, orientation, rep)
        plan.append({
            "key": key,
            "player0_deck": p0,
            "player1_deck": p1,
            "orientation": orientation,
            "repetition": rep,
            "seed": seed,
            "original_exception": rec.get("exception", None),
        })
    print(f"    Planned rerun matches: {len(plan)}")

    # -- Load resume state
    completed_keys = _load_completed_keys(BATCH_DIR)
    if completed_keys:
        print(f"    Resuming: {len(completed_keys)} matches already completed")
    pending = [p for p in plan if p["key"] not in completed_keys]
    print(f"    Pending: {len(pending)} matches to play")

    # -- Validate mode: print the plan and exit
    if validate_only:
        print("\n" + "=" * 72)
        print("VALIDATION SUMMARY (no matches were played)")
        print("=" * 72)
        print(f"  Mapping entries:       {audit['total_entries']} (all verified)")
        print(f"  Incomplete matches:    {len(incomplete)}")
        print(f"  Pending to play:       {len(pending)}")
        print(f"  Already completed:     {len(completed_keys)}")
        print(f"  Batch size:            {BATCH_SIZE}")
        num_batches = (len(pending) + BATCH_SIZE - 1) // BATCH_SIZE
        print(f"  Estimated batches:     {num_batches}")
        print(f"  Output dir:            {RERUN_DIR}")
        print(f"  Batch dir:             {BATCH_DIR}")
        print(f"  Final file:            {FINAL_FILE}")
        print(f"  Mapping audit:         {MAPPING_AUDIT}")
        print(f"  Backup:                {BACKUP_FILE}")
        print()
        # Print a few sample plan entries
        print("  Sample plan entries (first 5):")
        for p in plan[:5]:
            print(f"    {p['key']}  p0={p['player0_deck']} p1={p['player1_deck']} "
                  f"o={p['orientation']} r={p['repetition']} seed={p['seed']}")
        print()
        print("  Anti-duplication mechanism:")
        print("    - Each match has a unique key: {p0:02d}-{p1:02d}-o{orientation}-r{rep:02d}")
        print("    - Completed matches are tracked in batch files under " + str(BATCH_DIR) + "/")
        print("    - On restart, completed keys are loaded and skipped")
        print("    - Each batch is written atomically (tmp -> rename)")
        print("    - No match can appear in more than one batch file")
        print()
        print("  Validation PASSED. Ready for --run.")
        return 0

    # -- Run mode: play matches in batches
    print("\n[6] Playing matches in batches of " + str(BATCH_SIZE) + " ...")
    print(f"    Total pending: {len(pending)}")
    print(f"    Total batches: {(len(pending) + BATCH_SIZE - 1) // BATCH_SIZE}")

    deck_cache: dict[int, object] = {}
    all_results: list[dict] = []
    batch_index = len(list(BATCH_DIR.glob("batch_*.json")))  # continue numbering

    for batch_start in range(0, len(pending), BATCH_SIZE):
        batch = pending[batch_start: batch_start + BATCH_SIZE]
        batch_num = batch_index
        batch_results: list[dict] = []
        batch_t0 = time.monotonic()

        for p in batch:
            p0 = p["player0_deck"]
            p1 = p["player1_deck"]
            orientation = p["orientation"]
            rep = p["repetition"]
            seed = p["seed"]

            a = deck_cache.get(p0)
            b = deck_cache.get(p1)
            if a is None:
                a = _load_deck(p0)
                deck_cache[p0] = a
            if b is None:
                b = _load_deck(p1)
                deck_cache[p1] = b

            first = 0 if orientation == 0 else 1
            rec = _play_one_pair(db, a, b, first, seed)
            rec["key"] = p["key"]
            rec["player0_deck"] = p0
            rec["player1_deck"] = p1
            rec["orientation"] = orientation
            rec["repetition"] = rep
            rec["original_exception"] = p["original_exception"]
            rec["timestamp"] = _now()
            batch_results.append(rec)

        # Persist this batch atomically
        batch_path = _persist_batch(batch_num, batch_results, BATCH_DIR)
        batch_ms = int((time.monotonic() - batch_t0) * 1000)
        completed_in_batch = sum(1 for r in batch_results if r.get("outcome") != "incomplete")
        print(f"    Batch {batch_num:04d}: {len(batch_results)} matches, "
              f"{completed_in_batch} decisive, {batch_ms} ms "
              f"(cumulative {len(batch_results) + len(completed_keys)} / {len(plan)})")

        all_results.extend(batch_results)
        batch_index += 1

    # -- Merge: 1,080 completed + 900 rerun = 1,980
    print("\n[7] Merging results ...")
    # Load all rerun results from batch files (authoritative source)
    all_rerun = _all_batch_matches(BATCH_DIR)
    print(f"    Rerun results loaded: {len(all_rerun)}")

    # Build final: keep all completed original records, replace incomplete ones
    final: list[dict] = []
    for rec in original_results:
        if rec.get("outcome") == "incomplete":
            # Find the corresponding rerun result
            p0 = rec["player0_deck"]
            p1 = rec["player1_deck"]
            orientation = rec.get("orientation", 0)
            rep = rec.get("repetition", 0)
            key = _match_key(p0, p1, orientation, rep)
            rerun_rec = next((r for r in all_rerun if r.get("key") == key), None)
            if rerun_rec is not None:
                # Replace with rerun result, preserving original exception
                merged = dict(rerun_rec)
                merged["original_exception"] = rec.get("exception", None)
                merged["rerun"] = True
                final.append(merged)
            else:
                # No rerun found — keep original (should not happen)
                print(f"    WARNING: no rerun result for {key}, keeping original")
                final.append(rec)
        else:
            final.append(rec)

    # -- Write final
    FINAL_FILE.write_text(json.dumps(final, indent=2), encoding="utf-8")
    print(f"    Final: {FINAL_FILE}")
    print(f"    Records: {len(final)}")

    # -- Post-merge invariants
    print("\n[8] Post-merge invariants ...")
    n_total = len(final)
    n_decisive = sum(1 for r in final if r.get("winner") in (0, 1))
    n_draw = sum(1 for r in final if r.get("winner") is None and r.get("outcome") != "incomplete")
    n_incomplete = sum(1 for r in final if r.get("outcome") == "incomplete")
    n_retried = sum(1 for r in final if r.get("attempts", 1) > 1)
    seeds = [r.get("seed") for r in final]
    unique_seeds = len(set(seeds))

    inv = {
        "total": n_total,
        "decisive": n_decisive,
        "drawn": n_draw,
        "incomplete": n_incomplete,
        "retried": n_retried,
        "unique_seeds": unique_seeds,
    }
    print(f"    Total:     {n_total}")
    print(f"    Decisive:  {n_decisive}")
    print(f"    Drawn:     {n_draw}")
    print(f"    Incomplete:{n_incomplete}")
    print(f"    Retried:   {n_retried}")
    print(f"    Unique seeds: {unique_seeds}")

    ok = True
    if n_total != 1980:
        print("    FAIL: expected 1980 total"); ok = False
    if n_incomplete > 0:
        print(f"    FAIL: {n_incomplete} incomplete matches remain"); ok = False
    if unique_seeds != 1980:
        print("    FAIL: seed collision"); ok = False

    if ok:
        print("    ALL INVARIANTS PASSED")
    else:
        print("    INVARIANT CHECK FAILED")

    # -- SHA-256 manifest
    print("\n[9] Writing SHA-256 manifest ...")
    manifest_lines = []
    for f in sorted(RERUN_DIR.rglob("*")):
        if f.is_file():
            h = _sha256(f)
            rel = f.relative_to(RERUN_DIR)
            manifest_lines.append(f"{h}  {rel}")
    manifest_path = RERUN_DIR / "SHA256SUMS.txt"
    manifest_path.write_text("\n".join(manifest_lines) + "\n", encoding="utf-8")
    print(f"    Manifest: {manifest_path}")
    print(f"    Files: {len(manifest_lines)}")

    elapsed = time.monotonic() - t_start
    print(f"\n{'=' * 72}")
    print(f"PHASE 6.3 RERUN 900 COMPLETE  ({elapsed:.1f}s)")
    print(f"  Decisive:  {n_decisive} / {n_total}")
    print(f"  Incomplete: {n_incomplete}")
    print(f"  Drawn:     {n_draw}")
    print(f"  Final:     {FINAL_FILE}")
    print(f"{'=' * 72}")
    return 0 if ok else 1

def _play_one_pair(db, a, b, first: int, seed: int) -> dict:
    """Play a single BO3 match with retry logic. Returns a result dict."""
    for attempt in range(2):
        t0 = time.monotonic()
        try:
            res = play_match(
                db, copy.deepcopy(a), copy.deepcopy(b),
                fmt="bo3", agent="greedy", seed=seed,
                policy0=NoSideboard(), policy1=NoSideboard(),
                first=first, reveal_legends_after_game1=True,
            )
            outcome = "decisive" if res.winner in (0, 1) else "draw"
            return {"seed": seed, "attempts": attempt + 1,
                    "ms": int((time.monotonic() - t0) * 1000),
                    "winner": res.winner, "score": list(res.score),
                    "outcome": outcome}
        except Exception as e:
            if attempt == 0 and not isinstance(e, (ValueError, LookupError)):
                continue
            return {"seed": seed, "attempts": attempt + 1,
                    "exception": f"{type(e).__name__}: {e}",
                    "ms": int((time.monotonic() - t0) * 1000),
                    "outcome": "incomplete"}

if __name__ == "__main__":
    sys.exit(main())
