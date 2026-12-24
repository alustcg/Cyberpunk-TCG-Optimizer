"""Run-record and run-identity subsystem (Milestone 2, Stage 5: R28/R29).

R28 — every optimiser run records a complete, resolvable identity:

* the **ruleset** in force at the evaluation date — a content-derived ID plus
  the effective date *from the ruleset-version record*; never an invented one;
* the **card text** version: the four card CSVs by name and SHA-256 content
  hash, plus the applied-errata record IDs (this repository carries no errata
  data, so the list is honestly empty; if errata data appears it is refused,
  not silently ignored);
* the **legality policy**: file identity (name + content hash), policy record
  version, the anchored record's ID/status/effective date and source dates;
* the **format** (bo1/bo3) and the **evaluation date** (derived from the run
  context or the policy record — never ``datetime.now()``);
* the full **configuration** (every ``Config`` field, including seed,
  population size, generation count and the agent spec) and the derived
  **opponent sets** (benchmark decks, holdout decks, gauntlet/HoF sizes);
* wherever F14 fired: the blocked play (card, state, missing behaviour) and
  the disclosed plays (card, state);
* the harness's ``PYTHONHASHSEED`` value (provenance context, plan L1211).

R29 — the same configuration, seed and versioned inputs resolve to the same
identity stamp, so results are reproducible; two records with different
stamps are **never silently compared** (:func:`compare_run_records` raises
:class:`RunRecordMismatchError`).

The :class:`RunContext` identity is resolved **exactly once** at
``Optimiser.run()`` start (D2) and threads through ``evaluate_task`` and
``play_match`` as the 13th task slot; it is never passed to workers partially
completed.

Honesty rule: every identifier recorded here is derived from real in-repo
data or the configuration.  Records whose source carries an ``unverified``
verification status are recorded as ``unverified`` — this module never
upgrades, invents or re-dates them (F5).
"""
from __future__ import annotations

import dataclasses
import hashlib
import json
import os
import random
import re
from dataclasses import dataclass
from datetime import date, datetime, timezone
from pathlib import Path

from ..cards import load_cards
from ..cards.deckio import deck_to_dict
from ..cards.deckgen import random_deck
from ..cards.loader import FILES
from ..cards.textdeck import POOL_STATUSES
from ..versioning.policy import LegalityList, load_policy_file
from ..versioning.ruleset import RulesetRegistry, load_ruleset_file

SCHEMA_VERSION = "ctcg.run-record/1"

_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
_ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

#: Identity fields that define the run stamp (R29).  Provenance fields
#: (``executed_at``) and evaluation results are excluded by construction.
_STAMP_FIELDS = (
    "format", "seed", "agent", "population", "generations",
    "evaluation_date", "ruleset", "card_text", "legality_policy",
    "legality_context", "coverage_mode",
    "config", "opponent_sets", "python_hash_seed",
)


# ---------------------------------------------------------------------------
# Error hierarchy (D1) — a run-record failure is its own family
# ---------------------------------------------------------------------------

class RunRecordError(RuntimeError):
    """Base class for run-record failures (Stage 5, R28/R29).

    Deliberately **not** a subclass of ``CheckpointIdentityError`` or of the
    versioning error family: a run-record problem is a Stage-5 identity/report
    failure, and the Stage-1 checkpoint tests must keep seeing their own
    exception types unchanged.
    """


class RunRecordValidationError(RunRecordError):
    """A run record (or its inputs) failed validation.

    Missing component, malformed hash, unknown schema, unresolvable versioned
    input — anything that makes a record incomplete or fabricated-looking.
    """


class RunStampMismatchError(RunRecordError):
    """A record's stamp does not match its recorded identity fields.

    A fabricated or tampered record (e.g. a version string that was never
    derived from the recorded data) fails validation with this error (R29).
    """


class RunRecordMismatchError(RunRecordError):
    """Two run records were compared across different versioned identities.

    Results under one version are never silently compared with results under
    another (R29) — the comparison is rejected, not papered over.
    """


# ---------------------------------------------------------------------------
# Canonical hashing
# ---------------------------------------------------------------------------

def canonical_hash(payload: object) -> str:
    """Deterministic SHA-256 over a JSON-serialisable payload.

    Keys are sorted, separators are canonical, non-ASCII text is preserved and
    non-finite floats are refused — the same value always yields the same
    64-hex digest.
    """
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":"),
                     ensure_ascii=False, allow_nan=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _iso(value: date | None) -> str | None:
    return value.isoformat() if value is not None else None


# ---------------------------------------------------------------------------
# RunContext — the resolved run identity (R28, D2)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class RunContext:
    """The resolved run identity for one optimiser run (R28).

    A single frozen object, resolved exactly once at ``run()`` start and
    threaded to every ``play_match`` (13th task slot) and stamped onto every
    :class:`~ctcg.sim.match.MatchResult`.  ``stamp`` is the canonical SHA-256
    over :data:`_STAMP_FIELDS` — the R29 identity that separates runs.
    """
    format: str
    seed: int
    agent: str
    population: int
    generations: int
    evaluation_date: str
    ruleset: dict
    card_text: dict
    legality_policy: dict
    legality_context: dict | None
    coverage_mode: str | None
    config: dict
    opponent_sets: dict
    python_hash_seed: str | None
    stamp: str
    #: Pool provenance (Milestone 3, Package 2, Step 1): the pool a run is
    #: evaluated against and its manifest status vocabulary
    #: (``development_benchmark`` / ``competitive_holdout``).  Provenance
    #: metadata only — deliberately NOT part of the run stamp.
    pool_name: str | None = None
    pool_status: str | None = None

    def to_dict(self) -> dict:
        return dataclasses.asdict(self)


# ---------------------------------------------------------------------------
# Resolution helpers
# ---------------------------------------------------------------------------

def _config_payload(cfg) -> dict:
    """Every ``Config`` field, canonicalised (Decks via ``deck_to_dict``)."""
    payload: dict = {}
    for f in dataclasses.fields(cfg):
        value = getattr(cfg, f.name)
        if isinstance(value, (list, tuple)) and value and hasattr(value[0], "main"):
            value = [deck_to_dict(d) for d in value]
        payload[f.name] = value
    return payload


def _opponent_sets(cfg, db) -> dict:
    """The derived opponent sets (R28): benchmark decks, holdout decks (the
    exact deterministic construction the Optimiser uses, seeded purely from
    ``cfg.seed``), gauntlet size and Hall-of-Fame size."""
    holdout = [deck_to_dict(random_deck(db, random.Random(cfg.seed * 7919 + i), 40, 7))
               for i in range(cfg.holdout)]
    benchmark = [deck_to_dict(d) for d in cfg.benchmark_decks]
    return {"benchmark": benchmark, "holdout": holdout,
            "gauntlet_size": cfg.gauntlet, "hof_size": cfg.hof}


def _canonical_source(src) -> dict:
    return {
        "description": src.description,
        "source_url": src.source_url,
        "source_document": src.source_document,
        "verification_status": src.verification_status,
        "verified_on": _iso(src.verified_on),
        "retrieved_on": _iso(src.retrieved_on),
        "derived_from": src.derived_from,
    }


def _ruleset_block(path: Path, evaluation_date: date) -> dict:
    """R28 ruleset identity: the record in force at the evaluation date.

    Reads the ruleset-version records directly (never ``resolve_ruleset`` —
    that path is fail-closed on unverified records, and an *unverified* record
    is still a real record this run was executed against).
    """
    registry = load_ruleset_file(path)
    if not isinstance(registry, RulesetRegistry):
        raise RunRecordValidationError("ruleset file did not load as a registry")
    in_force = [v for v in registry.versions
                if v.effective_date <= evaluation_date
                and (v.expiry_date is None or evaluation_date < v.expiry_date)]
    if not in_force:
        raise RunRecordValidationError(
            f"no ruleset-version record is in force on {evaluation_date.isoformat()}; "
            "refusing to record an invented ruleset identity")
    record = min(in_force, key=lambda v: (-v.effective_date.toordinal(),
                                          (v.ruleset_id, v.version)))
    content_id = canonical_hash({
        "ruleset_id": record.ruleset_id,
        "version": record.version,
        "effective_date": record.effective_date.isoformat(),
        "expiry_date": _iso(record.expiry_date),
        "applicable_formats": list(record.applicable_formats),
        "announced_on": _iso(record.announced_on),
        "notes": record.notes,
        "source": _canonical_source(record.source),
    })
    return {
        "file": "rulesets/ruleset_versions.json",
        "file_sha256": _sha256_file(path),
        "ruleset_id": record.ruleset_id,
        "version": record.version,
        "effective_date": record.effective_date.isoformat(),
        "expiry_date": _iso(record.expiry_date),
        "applicable_formats": list(record.applicable_formats),
        "announced_on": _iso(record.announced_on),
        "content_id": content_id,
        "source": _canonical_source(record.source),
    }


def _policy_anchor(policy: LegalityList):
    """The anchored policy record: latest effective_date; tie-broken by
    latest announced_on (None = earliest), then smallest record_id — the same
    tie-break ``LegalityList.resolve_status`` uses."""
    if not policy.entries:
        return None

    def _key(e) -> tuple[int, int, str]:
        announced = e.announced_on or date.min
        return (-e.effective_date.toordinal(), -announced.toordinal(), e.record_id)

    return min(policy.entries, key=_key)


def _policy_block(path: Path, policy: LegalityList) -> dict:
    entry = _policy_anchor(policy)
    if entry is None:
        raise RunRecordValidationError(
            "policy file carries no records; no effective date to anchor the run on")
    content_id = canonical_hash({
        "record_id": entry.record_id,
        "identity": entry.identity,
        "status": entry.status,
        "effective_date": entry.effective_date.isoformat(),
        "superseded_date": _iso(entry.superseded_date),
        "copy_limit": entry.copy_limit,
        "applicable_formats": list(entry.applicable_formats),
        "printing_id": entry.printing_id,
        "set_id": entry.set_id,
        "announced_on": _iso(entry.announced_on),
        "rationale": entry.rationale,
        "review_status": entry.review_status,
        "source": _canonical_source(entry.source),
    })
    return {
        "file": "policy/supplied_policy.json",
        "file_sha256": _sha256_file(path),
        "version": policy.version,
        "superseded_by": policy.superseded_by,
        "record_id": entry.record_id,
        "identity": entry.identity,
        "status": entry.status,
        "effective_date": entry.effective_date.isoformat(),
        "content_id": content_id,
        "source": _canonical_source(entry.source),
    }


def _card_text_block(data_dir: Path) -> dict:
    """R28 card-text identity: the four card CSVs by name + content hash, plus
    the applied-errata record IDs (honestly empty — no errata data exists in
    this repository; if errata data appears it is refused, not ignored)."""
    errata = sorted(p for p in data_dir.glob("**/errata*") if p.is_file())
    if errata:
        raise RunRecordValidationError(
            f"errata data present ({', '.join(p.name for p in errata)}) but no errata "
            "subsystem applies or records it; refusing to claim 'no errata applied'")
    files = []
    for name in sorted(set(FILES.values())):
        path = data_dir / name
        if not path.is_file():
            raise RunRecordValidationError(f"card text file not found: {path}")
        files.append({"file": name, "sha256": _sha256_file(path)})
    return {"files": files, "applied_errata": []}


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def resolve_run_context(cfg, run_service=None, coverage_ctx=None, db=None) -> RunContext:
    """Resolve the run identity from the configuration and the versioned
    inputs in ``cfg.data_dir`` (R28).

    ``run_service`` is the run-context (a ``LegalityService``) when one is in
    play: its ``as_of_date`` then *is* the evaluation date, and its context
    name, format and date are recorded (the "legal context" under which any
    F14 block/disclosure fired).  Without one the anchored policy record's
    effective date is used.  Never ``datetime.now()``.

    ``coverage_ctx`` is the Stage-4 ``CoverageContext`` when present: its
    mode (``casual`` / ``competitive``) is recorded as the context F14 fires
    under.

    ``db`` is the CardDB the Optimiser will actually evaluate against (scoped
    when a run-context narrows it); when omitted it is loaded from
    ``cfg.data_dir``.
    """
    data_dir = Path(str(cfg.data_dir))

    policy_path = data_dir / "policy" / "supplied_policy.json"
    if not policy_path.is_file():
        raise RunRecordValidationError(f"legality policy file not found: {policy_path}")
    policy = load_policy_file(policy_path)
    anchor = _policy_anchor(policy)
    if anchor is None:
        raise RunRecordValidationError("no policy record to anchor the evaluation date")

    if run_service is not None and isinstance(getattr(run_service, "as_of_date", None), date):
        evaluation_date: date = run_service.as_of_date
    else:
        evaluation_date = anchor.effective_date

    legality_context = None
    if run_service is not None:
        as_of = getattr(run_service, "as_of_date", None)
        legality_context = {
            "context": getattr(run_service, "context", None),
            "format": getattr(run_service, "format", None),
            "as_of_date": as_of.isoformat() if isinstance(as_of, date) else None,
        }
    coverage_mode = getattr(coverage_ctx, "mode", None) if coverage_ctx is not None else None

    ruleset_path = data_dir / "rulesets" / "ruleset_versions.json"
    if not ruleset_path.is_file():
        raise RunRecordValidationError(f"ruleset-version file not found: {ruleset_path}")

    if db is None:
        db = load_cards(data_dir)

    ruleset = _ruleset_block(ruleset_path, evaluation_date)
    policy_block = _policy_block(policy_path, policy)
    card_text = _card_text_block(data_dir)
    config = _config_payload(cfg)
    opponent_sets = _opponent_sets(cfg, db)
    python_hash_seed = os.environ.get("PYTHONHASHSEED")

    identity = {
        "format": cfg.fmt,
        "seed": cfg.seed,
        "agent": cfg.agent,
        "population": cfg.population,
        "generations": cfg.generations,
        "evaluation_date": evaluation_date.isoformat(),
        "ruleset": ruleset,
        "card_text": card_text,
        "legality_policy": policy_block,
        "legality_context": legality_context,
        "coverage_mode": coverage_mode,
        "config": config,
        "opponent_sets": opponent_sets,
        "python_hash_seed": python_hash_seed,
    }
    return RunContext(
        format=cfg.fmt,
        seed=cfg.seed,
        agent=cfg.agent,
        population=cfg.population,
        generations=cfg.generations,
        evaluation_date=evaluation_date.isoformat(),
        ruleset=ruleset,
        card_text=card_text,
        legality_policy=policy_block,
        legality_context=legality_context,
        coverage_mode=coverage_mode,
        config=config,
        opponent_sets=opponent_sets,
        python_hash_seed=python_hash_seed,
        stamp=canonical_hash(identity),
    )


def build_run_record(ctx: RunContext, evaluation: dict | None = None,
                     disclosures=(), failure: dict | None = None) -> dict:
    """Assemble the run record (R28) from the resolved identity.

    ``evaluation`` holds the results (holdout win rate, baseline, ...);
    ``disclosures`` the (card, state, player) triples disclosed where F14
    fired in casual mode (player 0 = candidate, 1 = opponent); ``failure`` the
    blocked-play detail (type, card, state, missing, generation) for a failed
    run.  ``executed_at`` is provenance-only and is
    excluded from the stamp.
    """
    return {
        "schema": SCHEMA_VERSION,
        "status": "failed" if failure is not None else "completed",
        "format": ctx.format,
        "seed": ctx.seed,
        "agent": ctx.agent,
        "population": ctx.population,
        "generations": ctx.generations,
        "evaluation_date": ctx.evaluation_date,
        "ruleset": ctx.ruleset,
        "card_text": ctx.card_text,
        "legality_policy": ctx.legality_policy,
        "legality_context": ctx.legality_context,
        "coverage_mode": ctx.coverage_mode,
        "config": ctx.config,
        "opponent_sets": ctx.opponent_sets,
        "python_hash_seed": ctx.python_hash_seed,
        "pool_name": ctx.pool_name,
        "pool_status": ctx.pool_status,
        "evaluation": evaluation,
        "disclosures": [list(d) for d in disclosures],
        "failure": failure,
        "executed_at": datetime.now(timezone.utc).isoformat(),
        "stamp": ctx.stamp,
    }


def _identity_subset(mapping: dict) -> dict:
    return {field: mapping[field] for field in _STAMP_FIELDS if field in mapping}


def validate_run_record(record) -> None:
    """Validate a run record (R28/R29); raises on any defect.

    Checks the schema, every R28 component, the shape of each identifier and
    hash, and recomputes the stamp from the recorded identity fields — a
    fabricated version string (or any tampering) fails validation.
    """
    if not isinstance(record, dict):
        raise RunRecordValidationError(
            f"run record must be a JSON object (got {type(record).__name__})")
    if record.get("schema") != SCHEMA_VERSION:
        raise RunRecordValidationError(f"unknown run-record schema: {record.get('schema')!r}")
    if record.get("status") not in ("completed", "failed"):
        raise RunRecordValidationError(
            f"run record status must be 'completed' or 'failed' (got {record.get('status')!r})")

    for field in ("format", "seed", "agent", "population", "generations",
                  "evaluation_date", "ruleset", "card_text", "legality_policy",
                  "legality_context", "coverage_mode",
                  "config", "opponent_sets", "python_hash_seed", "stamp"):
        if field not in record:
            raise RunRecordValidationError(f"run record is missing component {field!r}")

    ed = record["evaluation_date"]
    if not isinstance(ed, str) or not _ISO_DATE_RE.match(ed):
        raise RunRecordValidationError(f"evaluation_date must be an ISO date (got {ed!r})")

    # Pool provenance (Milestone 3, Package 2, Step 1): additive, optional
    # fields — historical records read missing ones as null.  When present,
    # pool_status must sit in the two-value vocabulary; never silently repaired.
    if "pool_status" in record and record["pool_status"] is not None \
            and record["pool_status"] not in POOL_STATUSES:
        raise RunRecordValidationError(
            f"pool_status must be one of {list(POOL_STATUSES)!r} or null "
            f"(got {record['pool_status']!r})")
    if "pool_name" in record and record["pool_name"] is not None \
            and not isinstance(record["pool_name"], str):
        raise RunRecordValidationError(
            f"pool_name must be a string or null (got {record['pool_name']!r})")

    for block_name in ("ruleset", "legality_policy"):
        block = record[block_name]
        if not isinstance(block, dict):
            raise RunRecordValidationError(f"{block_name} must be an object")
        for hash_field in ("file_sha256", "content_id"):
            value = block.get(hash_field)
            if not isinstance(value, str) or not _SHA256_RE.match(value):
                raise RunRecordValidationError(
                    f"{block_name}.{hash_field} must be a 64-hex SHA-256 digest (got {value!r})")
    if not isinstance(record["ruleset"].get("effective_date"), str) or \
            not _ISO_DATE_RE.match(record["ruleset"]["effective_date"] or ""):
        raise RunRecordValidationError("ruleset.effective_date must be an ISO date")
    if not isinstance(record["legality_policy"].get("version"), str) or \
            not record["legality_policy"]["version"].strip():
        raise RunRecordValidationError("legality_policy.version must be a non-empty string")

    files = record["card_text"].get("files") if isinstance(record["card_text"], dict) else None
    if not isinstance(files, list) or len(files) != 4:
        raise RunRecordValidationError("card_text.files must list the four card CSVs")
    names = set()
    for entry in files:
        if not isinstance(entry, dict):
            raise RunRecordValidationError("each card_text.files entry must be an object")
        name = entry.get("file")
        sha = entry.get("sha256")
        if not isinstance(name, str) or not name.endswith(".csv"):
            raise RunRecordValidationError(f"card_text file name must be a .csv name (got {name!r})")
        if not isinstance(sha, str) or not _SHA256_RE.match(sha):
            raise RunRecordValidationError(
                f"card_text sha256 for {name!r} must be a 64-hex SHA-256 digest (got {sha!r})")
        names.add(name)
    if len(names) != 4:
        raise RunRecordValidationError("card_text must identify four distinct card CSVs")
    errata = record["card_text"].get("applied_errata")
    if not isinstance(errata, list):
        raise RunRecordValidationError("card_text.applied_errata must be a list of record IDs")

    stamp = record["stamp"]
    if not isinstance(stamp, str) or not _SHA256_RE.match(stamp):
        raise RunRecordValidationError(
            f"run stamp must be a 64-hex SHA-256 digest (got {stamp!r})")
    if canonical_hash(_identity_subset(record)) != stamp:
        raise RunStampMismatchError(
            "run stamp does not match the recorded identity fields — the record "
            "is fabricated or was tampered with (R29)")


def check_run_stamp(record: dict, ctx: RunContext) -> None:
    """Assert a record was produced from a given resolved identity (R29)."""
    if not isinstance(record, dict) or record.get("stamp") != ctx.stamp:
        raise RunStampMismatchError(
            f"record stamp {record.get('stamp') if isinstance(record, dict) else record!r} "
            f"does not match identity stamp {ctx.stamp!r}")


def compare_run_records(record_a: dict, record_b: dict) -> bool:
    """Compare two run records under R29: the same identity may be compared;
    different identities are rejected, never silently equated."""
    if not isinstance(record_a, dict) or not isinstance(record_b, dict):
        raise RunRecordMismatchError("run records must be objects")
    if record_a.get("stamp") != record_b.get("stamp"):
        raise RunRecordMismatchError(
            "refusing to compare results across different versioned run identities "
            f"(stamps {record_a.get('stamp')!r} != {record_b.get('stamp')!r}) (R29)")
    return True
