"""Milestone 3, Package 2 (v3.2) — Step 1: the two-value pool-status vocabulary.

The retired single value ``"independent"`` is replaced by a two-value
vocabulary with a hard two-direction gate:

* ``development_benchmark`` — the optimiser may learn from the pool;
* ``competitive_holdout``   — the pool is reserved for competitive evaluation
  and must never inform development.

A development run may never run on a ``competitive_holdout`` pool, and a
competitive run may never run on a ``development_benchmark`` pool — any
mismatch (including the legacy label) is a typed error, never silently
repaired.

T-P1  the vocabulary constants and both shipped manifests
T-P2  ``verify_pool_metadata`` reads NO deck bytes on the 27-deck pool
T-P3  the content half of the split verifies (and detects) deck content
T-P4  unknown/legacy status is rejected by the metadata verifier
T-P5  the two-direction gate and the run-record pool provenance fields
"""
import dataclasses
import json
import shutil
from pathlib import Path

import pytest

from ctcg.cards import textdeck
from ctcg.cards import load_cards
from ctcg.optim.optimiser import Config
from ctcg.runs.record import (
    RunRecordValidationError, build_run_record, resolve_run_context,
    validate_run_record,
)
from helpers import DATA

POOL = DATA / "training_data" / "eor2026" / "chicago"
CHICAGO_MANIFEST = DATA / "pools" / "eor2026_chicago" / "manifest.json"
HOLDOUT_MANIFEST = DATA / "pools" / "competitive_holdout_v1" / "manifest.json"


# ----------------------------------------------------------------------- T-P1
def test_pool_status_vocabulary_is_two_valued():
    assert textdeck.DEVELOPMENT_BENCHMARK == "development_benchmark"
    assert textdeck.COMPETITIVE_HOLDOUT == "competitive_holdout"
    assert textdeck.POOL_STATUSES == ("development_benchmark", "competitive_holdout")
    assert textdeck.POOL_USAGE_MODES == ("development", "competitive")


def test_shipped_manifests_carry_vocabulary_status():
    chicago = json.loads(CHICAGO_MANIFEST.read_text(encoding="utf-8"))
    assert chicago["holdout_status"] == "development_benchmark"
    assert len(chicago["decks"]) == 27  # reclassified in place; content untouched

    holdout = json.loads(HOLDOUT_MANIFEST.read_text(encoding="utf-8"))
    assert holdout["holdout_status"] == "competitive_holdout"
    assert holdout["decks"] == []      # reserved pool: empty by construction
    assert holdout["used"] is False


# ----------------------------------------------------------------------- Step 2
# Anomaly freeze: the four frozen Chicago anomalies (A1–A4) are recorded in the
# manifest with their provenance/structure INTACT.  The freeze preserves the
# record only — it makes NO claim that the affected mechanics are implemented or
# behaviourally covered, and it never modifies or repairs the deck files.
def test_chicago_known_anomalies_are_frozen_with_provenance_intact():
    manifest = json.loads(CHICAGO_MANIFEST.read_text(encoding="utf-8"))
    anomalies = manifest["known_anomalies"]
    by_id = {a["id"]: a for a in anomalies}
    # exactly the four frozen anomalies, each with its id/file/description intact
    assert set(by_id) == {"A1", "A2", "A3", "A4"}
    for a in anomalies:
        assert set(a) == {"id", "file", "description"}
        assert a["file"], "each anomaly records the deck file it applies to"
        assert a["description"], "each anomaly carries a provenance description"
    # frozen provenance is preserved verbatim (structure — not mechanic coverage)
    assert by_id["A1"]["file"] == "# R R G - phirip.deck"
    assert by_id["A2"]["file"] == "# B B G - Ryan Miles.deck"
    assert by_id["A3"]["file"] == "# G G Y - PlusTwo_Keagan.deck"
    assert by_id["A4"]["file"] == "# Y Y B - SumoTurnip.deck"


# ----------------------------------------------------------------------- T-P2
def test_verify_pool_metadata_reads_no_deck_bytes(monkeypatch):
    """The metadata half must verify the 27-deck pool WITHOUT ever touching the
    card database or parsing a single deck file — canaries fail the test if
    either byte-reading path is entered."""
    import ctcg.cards.loader as loader

    def refuse(*args, **kwargs):
        raise AssertionError(
            "verify_pool_metadata must not load the card database or parse decks")

    monkeypatch.setattr(loader, "load_cards", refuse)
    monkeypatch.setattr(textdeck, "parse_deck_file", refuse)
    monkeypatch.setattr(textdeck, "load_pool", refuse)

    assert textdeck.verify_pool_metadata(CHICAGO_MANIFEST, DATA) == []


# ----------------------------------------------------------------------- T-P3
@pytest.fixture(scope="module")
def db():
    return load_cards(DATA)


def test_verify_split_metadata_and_content(db, tmp_path):
    manifest = textdeck.build_pool_manifest(POOL, DATA)
    out = tmp_path / "manifest.json"
    textdeck.write_pool_manifest(manifest, out)
    assert textdeck.verify_pool_metadata(out, DATA) == []
    assert textdeck.verify_pool_manifest_content(out, DATA) == []
    # the composition wrapper keeps the existing callers working unchanged
    assert textdeck.verify_pool_manifest(out, DATA) == []


def test_verify_content_detects_corrupted_deck(db, tmp_path):
    manifest = textdeck.build_pool_manifest(POOL, DATA)
    out = tmp_path / "manifest.json"
    textdeck.write_pool_manifest(manifest, out)

    pool_copy = tmp_path / "pool"
    shutil.copytree(POOL, pool_copy)
    victim = sorted(pool_copy.iterdir())[0]
    victim.write_bytes(victim.read_bytes() + b"\n# tampered\n")

    problems = textdeck.verify_pool_manifest_content(out, DATA, pool_dir=pool_copy)
    assert problems, "a corrupted deck must be reported by the content half"
    assert any(victim.name in p for p in problems)
    # the metadata half is blind to content — the filename set is unchanged
    assert textdeck.verify_pool_metadata(out, DATA, pool_dir=pool_copy) == []


# ----------------------------------------------------------------------- T-P4
def test_metadata_verification_rejects_legacy_and_unknown_status(tmp_path):
    manifest = {
        "manifest_version": 1,
        "pool": {"directory": "pool"},
        "holdout_status": "independent",   # retired vocabulary
        "card_database": [],
        "ruleset": {"sha256": "0" * 64},
        "decks": [],
    }
    out = tmp_path / "manifest.json"
    out.write_text(json.dumps(manifest), encoding="utf-8")
    (tmp_path / "pool").mkdir()

    problems = textdeck.verify_pool_metadata(out, tmp_path)
    assert any("holdout_status" in p for p in problems)

    # the two vocabulary values are accepted (the ruleset note above is
    # unrelated to the status check)
    manifest["holdout_status"] = "development_benchmark"
    out.write_text(json.dumps(manifest), encoding="utf-8")
    assert not any("holdout_status" in p
                   for p in textdeck.verify_pool_metadata(out, tmp_path))


# ----------------------------------------------------------------------- T-P5
@pytest.mark.parametrize("status,mode,ok", [
    ("development_benchmark", "development", True),
    ("competitive_holdout", "competitive", True),
    ("development_benchmark", "competitive", False),
    ("competitive_holdout", "development", False),
    ("independent", "development", False),
    ("independent", "competitive", False),
    ("bogus", "development", False),
    ("bogus", "competitive", False),
])
def test_usage_gate_two_directions(status, mode, ok):
    problems = textdeck.check_pool_usage({"holdout_status": status}, mode)
    assert (not problems) is ok, f"status={status!r} mode={mode!r} -> {problems}"


def test_usage_gate_rejects_unknown_mode():
    assert textdeck.check_pool_usage({"holdout_status": "development_benchmark"}, "bogus")


def _small_config(out: Path) -> Config:
    return Config(data_dir=str(DATA), fmt="bo1", agent="random", population=2,
                  offspring=2, generations=1, gauntlet=2, matches=1, holdout=2,
                  holdout_matches=1, holdout_every=1, workers=1, seed=3,
                  out=str(out), paired_report=False)


def test_run_record_carries_pool_provenance(tmp_path):
    ctx = resolve_run_context(_small_config(tmp_path))

    # historical shape: provenance absent -> nulls, still fully valid
    rec = build_run_record(ctx)
    assert rec["pool_name"] is None and rec["pool_status"] is None
    validate_run_record(rec)

    # stamped provenance rides in the record and stays OUT of the run stamp
    ctx2 = dataclasses.replace(ctx, pool_name="eor2026_chicago",
                               pool_status="development_benchmark")
    rec2 = build_run_record(ctx2)
    assert rec2["pool_name"] == "eor2026_chicago"
    assert rec2["pool_status"] == "development_benchmark"
    validate_run_record(rec2)
    assert rec2["stamp"] == rec["stamp"], "pool provenance must not change the stamp"


def test_run_record_rejects_unknown_pool_status(tmp_path):
    rec = build_run_record(resolve_run_context(_small_config(tmp_path)))
    rec["pool_status"] = "independent"
    with pytest.raises(RunRecordValidationError):
        validate_run_record(rec)


def test_existing_manifest_still_passes_full_verification(db, tmp_path):
    """The reclassified Chicago manifest verifies end-to-end under the new
    vocabulary (wrapper path, as the CLI and eval_pool call it)."""
    assert textdeck.verify_pool_manifest(CHICAGO_MANIFEST, DATA) == []
