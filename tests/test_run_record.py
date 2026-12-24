"""Stage 5 (R28/R29) — run-record and run-identity subsystem.

R28 — every optimiser run is stamped with a complete, resolvable identity
(ruleset in force at the evaluation date, card-text version, legality policy,
format, evaluation date, full config, opponent sets, agent, population,
generations, seed, ``PYTHONHASHSEED``), and a run record is written on
success AND on failure.  Wherever F14 fired, the record lists the legal
context and the blocked/disclosed plays (card, state).  No version IDs are
invented: every recorded value traces to a versioned input file.

R29 — the same config + seed + versioned inputs reproduce the same identity;
results under one version are never silently compared against another
(compare/validate raise on a mismatch).

These tests are end-to-end: they run the real ``Optimiser`` (tiny config,
inline workers) and assert on the record on disk, plus direct assertions on
the ``resolve_run_context`` / ``build_run_record`` / ``validate_run_record``
/ ``compare_run_records`` API.
"""
import copy
import dataclasses
import hashlib
import json
import os
import random
import re
from datetime import date
from pathlib import Path

import pytest

from ctcg.cards.deckgen import random_deck
from ctcg.cards.deckio import deck_to_dict
from ctcg.coverage.ability_coverage import CoverageContext, UNREGISTERED
from ctcg.engine.errors import (
    AbilityNotImplementedError,
    AllUnevaluableError,
    EngineError,
)
from ctcg.legality.service import CASUAL_UNRESTRICTED, LegalityService
from ctcg.optim import optimiser as optimiser_mod
from ctcg.optim.optimiser import Config, Optimiser
from ctcg.runs import (
    SCHEMA_VERSION,
    RunRecordMismatchError,
    RunRecordValidationError,
    RunStampMismatchError,
    build_run_record,
    compare_run_records,
    resolve_run_context,
    validate_run_record,
)
from ctcg.versioning.policy import LegalityEntry, LegalityList
from ctcg.versioning.source import SourceRecord
from helpers import DATA, get_db

# Gate-triggering Legend (tests/test_optim.py constants): pinned into the seed
# deck so F14 fires deterministically under a coverage gate.
VCE = "V - Corporate Exile"
HANAKO = "Hanako Arasaka - Daughter of the Emperor"
GORO = "Goro Takemura - Hands Unclean"

ISO_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
HEX64 = re.compile(r"^[0-9a-f]{64}$")


def small_config(out, **kw) -> Config:
    base = dict(data_dir=str(DATA), fmt="bo1", agent="random", population=2, offspring=2,
                generations=1, gauntlet=2, matches=1, holdout=2, holdout_matches=1,
                holdout_every=1, workers=1, seed=3, out=str(out), paired_report=False)
    base.update(kw)
    return Config(**base)


def pinned_deck():
    """A 40-card deck guaranteed to carry the UNREGISTERED Legend (GORO)."""
    return random_deck(get_db(), random.Random(11), 40, 7, legends=[VCE, HANAKO, GORO])


def read_record(out) -> dict:
    return json.loads((Path(out) / "run_record.json").read_text(encoding="utf-8"))


def sha256(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def legal_service(as_of: date, fmt: str = "bo1") -> LegalityService:
    """A NON-tournament legal context (casual paths are report-only, never
    enforce — random decks pass).  The anchored record mirrors the supplied
    policy fixture."""
    policy = LegalityList(
        version="supplied-3.2-baseline",
        format=None,
        entries=(LegalityEntry(
            record_id="SUPPLIED-32-BASELINE",
            identity="supplied-baseline-32",
            status="legal",
            effective_date=date(2026, 10, 28),
            source=SourceRecord(description="supplied project brief §3.2 baseline record"),
        ),),
    )
    return LegalityService(CASUAL_UNRESTRICTED, policy, as_of, fmt, card_db=get_db())


# ---------------------------------------------------------------------------
# R28 — every component of a completed record
# ---------------------------------------------------------------------------

def test_completed_run_record_carries_every_r28_component(tmp_path):
    opt = Optimiser(small_config(tmp_path, seed_decks=[pinned_deck()]))
    out = opt.run(progress=False)

    # the identity was resolved exactly once and is visible on the Optimiser
    assert opt.run_identity is not None
    assert "run_identity_stamp" in out
    assert out["run_identity_stamp"] == opt.run_identity.stamp

    rec = read_record(tmp_path)
    validate_run_record(rec)      # the record on disk passes full validation

    assert rec["schema"] == SCHEMA_VERSION
    assert rec["status"] == "completed"
    for field in ("format", "seed", "agent", "population", "generations",
                  "evaluation_date", "ruleset", "card_text", "legality_policy",
                  "legality_context", "coverage_mode", "config", "opponent_sets",
                  "python_hash_seed", "stamp", "evaluation", "disclosures", "failure"):
        assert field in rec, f"R28 component missing: {field}"

    assert rec["format"] == "bo1"
    assert rec["seed"] == 3
    assert rec["agent"] == "random"
    assert rec["population"] == 2
    assert rec["generations"] == 1
    assert ISO_DATE.match(rec["evaluation_date"])
    # no LegalityService in play ⇒ anchored on the policy record's effective date
    assert rec["evaluation_date"] == "2026-10-28"
    assert rec["legality_context"] is None
    assert rec["coverage_mode"] is None
    assert rec["disclosures"] == []
    assert rec["failure"] is None
    assert HEX64.match(rec["stamp"])
    assert rec["stamp"] == opt.run_identity.stamp

    # the evaluation results ride in the record (never in the stamp)
    assert rec["evaluation"]["holdout_winrate"] == out["holdout_winrate"]
    assert rec["evaluation"]["best_deck"] == out["best_deck"]

    # PYTHONHASHSEED is recorded honestly (None when the environment does not set it)
    assert rec["python_hash_seed"] == os.environ.get("PYTHONHASHSEED")


def test_ruleset_block_anchored_evaluation_date(tmp_path):
    ctx = resolve_run_context(small_config(tmp_path))
    assert ctx.evaluation_date == "2026-10-28"

    rs = ctx.ruleset
    assert rs["file"] == "rulesets/ruleset_versions.json"
    assert HEX64.match(rs["file_sha256"])
    assert rs["file_sha256"] == sha256(DATA / "rulesets" / "ruleset_versions.json")
    # the record in force at 2026-10-28 (window 2026-01-01 .. 2026-12-10)
    assert rs["ruleset_id"] == "synthetic-pre-history"
    assert rs["version"] == "synthetic-0"
    assert rs["effective_date"] == "2026-01-01"
    assert rs["expiry_date"] == "2026-12-10"
    assert HEX64.match(rs["content_id"])
    assert rs["source"]["verification_status"] == "unverified"


def test_card_text_block_four_csvs_and_no_errata(tmp_path):
    ctx = resolve_run_context(small_config(tmp_path))
    ct = ctx.card_text

    # this repository carries no errata data — the list is honestly empty
    assert ct["applied_errata"] == []
    names = {entry["file"] for entry in ct["files"]}
    assert names == {"Gear.csv", "Legend.csv", "Program.csv", "Unit.csv"}
    for entry in ct["files"]:
        assert HEX64.match(entry["sha256"])
        # content hashes match the LIVE files (not a remembered value)
        assert entry["sha256"] == sha256(DATA / entry["file"])


def test_policy_block_anchored_record(tmp_path):
    ctx = resolve_run_context(small_config(tmp_path))
    lp = ctx.legality_policy

    assert lp["file"] == "policy/supplied_policy.json"
    assert lp["file_sha256"] == sha256(DATA / "policy" / "supplied_policy.json")
    assert lp["record_id"] == "SUPPLIED-32-BASELINE"
    assert lp["identity"] == "supplied-baseline-32"
    assert lp["status"] == "legal"
    assert lp["effective_date"] == "2026-10-28"
    assert HEX64.match(lp["content_id"])
    assert lp["source"]["verification_status"] == "unverified"
    assert lp["source"]["source_document"] == (
        "docs/reference/CYBERPUNK_TCG_OPTIMIZER_COMPLETE_PROJECT_BRIEF.md")


def test_full_config_and_derivable_opponent_sets(tmp_path):
    cfg = small_config(tmp_path, seed_decks=[pinned_deck()])
    ctx = resolve_run_context(cfg)

    # EVERY Config field is recorded (no silent omission of a knob)
    assert set(ctx.config.keys()) == {f.name for f in dataclasses.fields(Config)}
    assert ctx.config["seed"] == 3
    assert ctx.config["population"] == 2
    assert ctx.config["offspring"] == 2
    assert ctx.config["generations"] == 1
    assert ctx.config["agent"] == "random"
    assert ctx.config["holdout"] == 2
    assert ctx.config["seed_decks"] == [deck_to_dict(pinned_deck())]

    sets = ctx.opponent_sets
    assert sets["gauntlet_size"] == cfg.gauntlet
    assert sets["hof_size"] == cfg.hof
    assert sets["benchmark"] == []
    assert len(sets["holdout"]) == cfg.holdout
    # holdout decks are re-derivable from the seed alone (the exact
    # deterministic construction the Optimiser uses)
    db = get_db()
    for i in range(cfg.holdout):
        expected = deck_to_dict(random_deck(db, random.Random(cfg.seed * 7919 + i), 40, 7))
        assert sets["holdout"][i] == expected


# ---------------------------------------------------------------------------
# R28 — legal context in play (LegalityService), incl. the other ruleset window
# ---------------------------------------------------------------------------

def test_service_as_of_date_is_the_evaluation_date(tmp_path):
    cfg = small_config(tmp_path)
    svc = legal_service(date(2026, 12, 20))
    ctx = resolve_run_context(cfg, run_service=svc)

    # the service's as_of_date IS the evaluation date — never datetime.now()
    assert ctx.evaluation_date == "2026-12-20"
    # on/after 2026-12-10 the current-ruleset window (no expiry) is in force
    assert ctx.ruleset["ruleset_id"] == "current-ruleset"
    assert ctx.ruleset["version"] == "current"
    assert ctx.ruleset["effective_date"] == "2026-12-10"
    assert ctx.ruleset["expiry_date"] is None

    assert ctx.legality_context == {
        "context": CASUAL_UNRESTRICTED, "format": "bo1", "as_of_date": "2026-12-20"}

    # R29: a different evaluation date ⇒ a different identity — the two records
    # must NOT be silently comparable
    ctx_anchored = resolve_run_context(cfg)
    assert ctx_anchored.evaluation_date == "2026-10-28"
    assert ctx.stamp != ctx_anchored.stamp
    with pytest.raises(RunRecordMismatchError):
        compare_run_records(build_run_record(ctx), build_run_record(ctx_anchored))


def test_run_with_legality_service_records_the_legal_context(tmp_path):
    svc = legal_service(date(2026, 10, 28))
    opt = Optimiser(small_config(tmp_path, seed_decks=[pinned_deck()]), run_context=svc)
    opt.run(progress=False)

    rec = read_record(tmp_path)
    validate_run_record(rec)
    assert rec["evaluation_date"] == "2026-10-28"
    assert rec["legality_context"] == {
        "context": CASUAL_UNRESTRICTED, "format": "bo1", "as_of_date": "2026-10-28"}
    # still the in-force record at that date
    assert rec["ruleset"]["ruleset_id"] == "synthetic-pre-history"


# ---------------------------------------------------------------------------
# R28 — the identity flow: Optimiser → evaluate_task → play_match → MatchResult
# ---------------------------------------------------------------------------

def test_identity_flows_optimiser_to_play_match_to_matchresult(tmp_path, monkeypatch):
    opt = Optimiser(small_config(tmp_path, seed_decks=[pinned_deck()]))
    real_play_match = optimiser_mod.play_match
    captured = []

    def delegate(*args, **kwargs):
        result = real_play_match(*args, **kwargs)   # stamping happens in the real call
        captured.append((kwargs.get("run_identity"), result))
        return result

    monkeypatch.setattr(optimiser_mod, "play_match", delegate)
    opt.run(progress=False)

    assert captured, "play_match was never reached through the module binding"
    # EVERY match of the run received the SAME resolved identity (the 13th slot)
    assert all(ident is opt.run_identity for ident, _ in captured)
    # ...and the SAME identity is stamped onto every MatchResult
    assert all(result.run_identity is opt.run_identity for _, result in captured)


def test_matchresult_identity_defaults_to_none_for_direct_plays():
    from ctcg.sim.match import MatchResult
    assert MatchResult(winner=0, score=(1, 0)).run_identity is None


# ---------------------------------------------------------------------------
# R28 — where F14 fired: legal context + blocked/disclosed (card, state)
# ---------------------------------------------------------------------------

def test_casual_gate_discloses_and_the_record_lists_card_and_state(tmp_path):
    gate = CoverageContext(mode="casual", states={GORO: UNREGISTERED})
    opt = Optimiser(small_config(tmp_path, seed_decks=[pinned_deck()]), coverage_ctx=gate)
    out = opt.run(progress=False)

    rec = read_record(tmp_path)
    validate_run_record(rec)
    assert rec["status"] == "completed"
    assert rec["coverage_mode"] == "casual"
    # Step 2 (v3.2): a disclosed (casual) candidate is UN-evaluable — the run
    # still SUCCEEDS (completed) and carries no failure; the unevaluability is
    # a coverage RESULT, never an infrastructure failure.
    assert rec["failure"] is None
    # the pinned UNREGISTERED Legend was played ⇒ the casual gate disclosed it.
    # Every disclosure names the unverified target and at least one is the
    # candidate's OWN (player 0) disclosure — the unevaluable-ness below is
    # attributable to it.  Opponent (player 1) disclosures of the same target
    # may also appear: the backlog RETAINS both (reporting), only the
    # candidate's own invalidate.
    assert rec["disclosures"], "a casual run with an unverified target must disclose"
    assert all(d[:2] == [GORO, UNREGISTERED] for d in rec["disclosures"])
    assert any(d == [GORO, UNREGISTERED, 0] for d in rec["disclosures"])

    # Step 2 (v3.2): the disclosed pinned deck receives no score of any kind and
    # is EXCLUDED from ranking, selection and the hall of fame — it is never the
    # reported best, never a surviving population member, never admitted to HOF.
    pinned = deck_to_dict(pinned_deck())
    assert out["best_deck"] != pinned
    assert pinned not in [deck_to_dict(d) for d in opt.population]
    assert all(deck_to_dict(h) != pinned for h in opt.hof)


def test_competitive_gate_blocks_writes_failed_record_and_reraises(tmp_path):
    gate = CoverageContext(mode="competitive", states={GORO: UNREGISTERED})
    opt = Optimiser(small_config(tmp_path, seed_decks=[pinned_deck()]), coverage_ctx=gate)

    with pytest.raises(AbilityNotImplementedError) as exc_info:
        opt.run(progress=False)
    exc = exc_info.value
    assert exc.card == GORO
    assert exc.state == UNREGISTERED
    assert exc.missing

    # a failed run is still a run: the identity was resolved BEFORE the block
    assert opt.run_identity is not None
    rec = read_record(tmp_path)
    assert rec["status"] == "failed"
    assert rec["coverage_mode"] == "competitive"
    assert rec["failure"] == {
        "type": "AbilityNotImplementedError",
        "card": GORO,
        "state": UNREGISTERED,
        "missing": "no ability is registered for this card",
        "generation": 1,
    }
    assert rec["disclosures"] == []
    validate_run_record(rec)   # even a failed record passes full validation


def test_all_unevaluable_generation_fails_hard_and_records_every_candidate(tmp_path):
    gate = CoverageContext(mode="casual", states={GORO: UNREGISTERED})
    # Both seeds carry the UNREGISTERED GORO Legend and offspring=0, so the
    # ENTIRE generation is un-evaluable (COVERAGE_FAILURE) — a typed HARD
    # failure, never a silent skip / zero / substitute score.
    opt = Optimiser(
        small_config(tmp_path, seed_decks=[pinned_deck(), pinned_deck()], offspring=0),
        coverage_ctx=gate)

    with pytest.raises(AllUnevaluableError) as exc_info:
        opt.run(progress=False)
    exc = exc_info.value
    assert isinstance(exc, EngineError)      # a typed engine error, not a bare Exception
    assert len(exc.failures) == 2            # every unevaluable candidate is attributed
    for f in exc.failures:
        assert f.offending, "each unevaluable candidate names its offending pair"

    # a failed run is still a run: the identity was resolved BEFORE the failure
    assert opt.run_identity is not None
    rec = read_record(tmp_path)
    validate_run_record(rec)                 # even a failed record passes full validation
    assert rec["status"] == "failed"
    assert rec["coverage_mode"] == "casual"
    assert rec["failure"]["type"] == "AllUnevaluableError"
    assert rec["failure"]["generation"] == 1
    # every unevaluable candidate is listed with its identity + offending pairs
    cands = rec["failure"]["candidates"]
    assert len(cands) == 2
    pinned = deck_to_dict(pinned_deck())
    for c in cands:
        assert c["deck"] == pinned
        # offending = one (card, state) pair per opponent the card was played
        # against (2 gauntlet opponents) — every entry is the unverified target
        assert c["offending"], "each candidate names its offending pair(s)"
        assert all(d == [GORO, UNREGISTERED, 0] for d in c["offending"])
    # the S4 disclosure backlog is RETAINED (2 candidates x 2 gauntlet opponents);
    # it may also hold the OPPONENTS' own (player 1) disclosures of the same
    # target — the backlog retains both, while the per-candidate offending
    # entries above attribute only each candidate's OWN (player 0) ones.
    assert rec["disclosures"], "the disclosure backlog must survive the hard failure"
    assert all(d[:2] == [GORO, UNREGISTERED] for d in rec["disclosures"])
    assert any(d == [GORO, UNREGISTERED, 0] for d in rec["disclosures"])


# ---------------------------------------------------------------------------
# R29 — no invented versions; results never silently compared across versions
# ---------------------------------------------------------------------------

def test_fabricated_version_string_fails_record_validation(tmp_path):
    ctx = resolve_run_context(small_config(tmp_path))
    rec = build_run_record(ctx)
    validate_run_record(rec)      # the honest record passes

    forged = copy.deepcopy(rec)
    forged["ruleset"]["version"] = "forged-official-v9.9"
    with pytest.raises(RunStampMismatchError):
        validate_run_record(forged)

    forged_id = copy.deepcopy(rec)
    forged_id["ruleset"]["ruleset_id"] = "offical-ruleset"      # invented ID (F5)
    with pytest.raises(RunStampMismatchError):
        validate_run_record(forged_id)

    forged_policy = copy.deepcopy(rec)
    forged_policy["legality_policy"]["record_id"] = "SUPPLIED-99-FABRICATED"
    with pytest.raises(RunStampMismatchError):
        validate_run_record(forged_policy)

    forged_seed = copy.deepcopy(rec)
    forged_seed["seed"] = 99
    with pytest.raises(RunStampMismatchError):
        validate_run_record(forged_seed)


def test_missing_component_bad_status_bad_date_are_rejected(tmp_path):
    ctx = resolve_run_context(small_config(tmp_path))
    rec = build_run_record(ctx)

    missing = copy.deepcopy(rec)
    del missing["legality_policy"]
    with pytest.raises(RunRecordValidationError):
        validate_run_record(missing)

    bad_status = copy.deepcopy(rec)
    bad_status["status"] = "unverified-complete"
    with pytest.raises(RunRecordValidationError):
        validate_run_record(bad_status)

    bad_date = copy.deepcopy(rec)
    bad_date["evaluation_date"] = "yesterday-ish"
    with pytest.raises(RunRecordValidationError):
        validate_run_record(bad_date)


def test_same_config_and_seed_reproduce_the_same_identity(tmp_path):
    # the FULL config (including the output destination) is part of the
    # stamped identity — so "same config" means an identical Config, end for end
    cfg = small_config(tmp_path, seed_decks=[pinned_deck()])

    opt_a = Optimiser(cfg)
    res_a = opt_a.run(progress=False)
    rec_a = read_record(tmp_path)

    # a second run of the identical config + seed (same versioned inputs)
    # reproduces everything — results, identity, stamp
    opt_b = Optimiser(small_config(tmp_path, seed_decks=[pinned_deck()]))
    res_b = opt_b.run(progress=False)
    rec_b = read_record(tmp_path)

    # deterministic results under the same versioned inputs
    assert res_a["best_deck"] == res_b["best_deck"]
    assert res_a["holdout_winrate"] == res_b["holdout_winrate"]

    assert res_a["run_identity_stamp"] == res_b["run_identity_stamp"]
    assert rec_a["stamp"] == rec_b["stamp"]
    assert compare_run_records(rec_a, rec_b) is True


def test_same_version_results_are_comparable_across_versions_never(tmp_path):
    ctx = resolve_run_context(small_config(tmp_path))
    rec_won = build_run_record(ctx, evaluation={"holdout_winrate": 0.5})
    rec_lost = build_run_record(ctx, evaluation={"holdout_winrate": 0.25})
    # the evaluation results are NOT part of the identity: same version ⇒
    # the results may differ and are legitimately comparable
    assert compare_run_records(rec_won, rec_lost) is True

    # a different seed ⇒ a different identity ⇒ never silently comparable
    ctx_other = resolve_run_context(small_config(tmp_path / "x", seed=4))
    with pytest.raises(RunRecordMismatchError):
        compare_run_records(rec_won, build_run_record(ctx_other))


def test_explicit_identity_is_the_same_code_path(tmp_path):
    # explicit injection is used as-is (one code path, explicit ≡ auto)
    ctx = resolve_run_context(small_config(tmp_path))
    opt = Optimiser(small_config(tmp_path), run_identity=ctx)
    assert opt.run_identity is ctx
    # resolving again from the same versioned inputs reproduces the stamp
    assert resolve_run_context(small_config(tmp_path)).stamp == ctx.stamp


# ---------------------------------------------------------------------------
# R28 — the report surfaces the identity (additive header only)
# ---------------------------------------------------------------------------

def test_report_carries_the_run_identity_header(tmp_path):
    opt = Optimiser(small_config(tmp_path, seed_decks=[pinned_deck()]))
    opt.run(progress=False)

    report = (tmp_path / "report.md").read_text(encoding="utf-8")
    assert "## Run identity (R28)" in report
    assert opt.run_identity.stamp in report
