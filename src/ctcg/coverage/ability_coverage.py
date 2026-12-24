"""Ability-coverage gate (Milestone 2 Stage 4, R23–R27).

This module holds, in one place:

- the declarative ability-coverage specification (R23) and its four-state
  auditor (``UNREGISTERED`` / ``STUB`` / ``INCOMPLETE`` / ``VERIFIED``);
- the fail-loud execution gate (R24, F14);
- the Git working-tree dirtiness parser that evidences a clean tree in the
  Stage 4 report envelope;
- the report-envelope generator and runtime loader (the approved 12-field
  schema).

Implemented so far:

- the four-state auditor (R23): :data:`UNREGISTERED` / :data:`STUB` /
  :data:`INCOMPLETE` / :data:`VERIFIED`, the spec dataclasses,
  :func:`load_spec`, and the pure classifier :func:`classify` /
  :func:`classify_all`;
- the Git dirtiness parser (parser spec approved verbatim on 2026-12-22):
  ``VALID_CODES`` / ``TWO_PATH_CODES`` / ``ALLOWED_TRANSIENT`` (33 / 10 / 1
  members respectively), :func:`parse_porcelain_v1` (strict NUL-delimited
  ``git status --porcelain=v1 -z`` parser on **bytes**),
  :func:`capture_git_dirty` (fails closed on invocation errors, non-zero exit,
  or malformed output), :func:`effective_dirty` / :func:`is_tree_clean`
  (the single approved transient exclusion and the clean-tree decision), and
  :func:`serialize_dirty` (strict UTF-8 serialisation for JSON).

Implemented so far (continued): the fail-loud execution gate (R24/F14) —
:class:`CoverageContext`, :class:`GateView`, and :func:`gate`.

Implemented so far (final): the report envelope (the approved 12-field
schema) — :data:`SCHEMA_VERSION` / :data:`ENVELOPE_FIELDS` /
:data:`PLAN_PATH` / :data:`SPEC_PATH` / :data:`LAST_RUN_XML_PATH` /
:data:`PROVENANCE_PATHS` (the approved 13 paths) / :data:`TARGET_CARDS` /
:data:`EVIDENCE_MODEL`, :class:`ReportError` (fail-closed),
:func:`canonical_envelope_sha256`, the generator :func:`generate_report`,
and the runtime loader :func:`load_report` (:class:`ReportView`).  The
loader never invokes Git and never reads ``last_run.xml`` (its digest is
format-checked only); every other digest, set, and the card states are
re-verified live.
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path

from ..engine.errors import AbilityNotImplementedError

__all__ = [
    "ALLOWED_TRANSIENT",
    "GIT_STATUS_CMD",
    "TWO_PATH_CODES",
    "VALID_CODES",
    "AbilityNotImplementedError",
    "AbilitySpec",
    "AbilityState",
    "BehaviourOutcome",
    "BehaviourSpec",
    "CoverageContext",
    "DirtyEntry",
    "GateView",
    "GitStatusError",
    "ENVELOPE_FIELDS",
    "EVIDENCE_MODEL",
    "INCOMPLETE",
    "LAST_RUN_XML_PATH",
    "PASSED",
    "PLAN_PATH",
    "PROVENANCE_PATHS",
    "SCHEMA_VERSION",
    "SPEC_PATH",
    "STUB",
    "TARGET_CARDS",
    "UNREGISTERED",
    "VERIFIED",
    "ReportError",
    "ReportView",
    "capture_git_dirty",
    "canonical_envelope_sha256",
    "classify",
    "classify_all",
    "effective_dirty",
    "generate_report",
    "gate",
    "is_tree_clean",
    "load_report",
    "load_spec",
    "parse_porcelain_v1",
    "serialize_dirty",
    "SpecError",
]


class GitStatusError(Exception):
    """Any failure of the Git dirtiness pipeline (invocation, exit status,
    malformed porcelain output, or strict-UTF-8 serialisation).  All failures
    are fail-closed: a dirty-tree claim is never produced from an error."""


# ---------------------------------------------------------------------------
# Approved parser specification (verbatim values, 2026-12-22).
# ---------------------------------------------------------------------------

#: Exactly the 33 tracked-file status combinations from ``git status
#: --porcelain=v1``.  ``b"??"`` is deliberately NOT a member: untracked-file
#: status is handled separately (see :data:`ALLOWED_TRANSIENT`).
VALID_CODES = frozenset({
    b" M", b" T", b" D", b" R", b" C",
    b"M ", b"MM", b"MT", b"MD",
    b"T ", b"TM", b"TT", b"TD",
    b"A ", b"AM", b"AT", b"AD", b"AU", b"AA",
    b"D ", b"DD", b"DU",
    b"R ", b"RM", b"RT", b"RD",
    b"C ", b"CM", b"CT", b"CD",
    b"UD", b"UA", b"UU",
})

#: Exactly the 10 statuses that carry a second (source) path.  The final two
#: entries are the worktree rename/copy cases and must not be omitted.
TWO_PATH_CODES = frozenset({
    b"R ", b"RM", b"RT", b"RD",
    b"C ", b"CM", b"CT", b"CD",
    b" R", b" C",
})

#: The single permitted transient.  No other untracked or dirty path is
#: permitted.
ALLOWED_TRANSIENT = frozenset({
    (b"??", b"data/coverage/last_run.xml"),
})

#: The exact approved command (porcelain v1, NUL-delimited — NOT v2).
#: ``--untracked-files=all`` (approved 2026-12-22 as the resolution of the
#: transient-entry contradiction) lists untracked files individually even
#: inside new untracked directories, so the approved
#: :data:`ALLOWED_TRANSIENT` entry matches real output in every repo state.
GIT_STATUS_CMD = ("git", "status", "--porcelain=v1", "-z",
                  "--untracked-files=all")


@dataclass(frozen=True)
class DirtyEntry:
    """One parsed porcelain record.

    ``status`` is the two status bytes, ``path`` is the record's own path
    (for two-path statuses: the **destination**).  ``source_path`` is the
    consumed NUL-delimited source path, present exactly when ``status`` is in
    :data:`TWO_PATH_CODES` (the **source**).  Paths are raw bytes, never
    trimmed or normalised.
    """

    status: bytes
    path: bytes
    source_path: bytes | None


# ---------------------------------------------------------------------------
# Parser
# ---------------------------------------------------------------------------

def parse_porcelain_v1(data: bytes) -> tuple[DirtyEntry, ...]:
    """Parse NUL-delimited ``--porcelain=v1 -z`` output, working on bytes.

    Empty input (a clean tree) yields an empty tuple.  Every record must
    consist of exactly two status bytes, one separator space, and a
    non-empty path; records with a two-path status are followed by the
    NUL-delimited source path, which is consumed as part of the same entry.
    Any deviation — missing trailing NUL, short record, non-space separator,
    empty or missing source, an unknown status code — raises
    :class:`GitStatusError` (fail closed).
    """
    if data == b"":
        return ()
    records = data.split(b"\0")
    if records[-1] != b"":
        raise GitStatusError(
            "malformed porcelain output: does not end with a NUL delimiter")
    records = records[:-1]

    entries: list[DirtyEntry] = []
    i, n = 0, len(records)
    while i < n:
        record = records[i]
        if len(record) < 3:
            raise GitStatusError(f"malformed porcelain record: {record!r}")
        status = record[:2]
        if record[2] != 0x20:
            raise GitStatusError(
                f"malformed porcelain record (separator must be a single "
                f"space): {record!r}")
        path = record[3:]
        if path == b"":
            raise GitStatusError(
                f"invalid empty path for status {status!r}")
        if status in TWO_PATH_CODES:
            i += 1
            if i >= n:
                raise GitStatusError(
                    f"missing source path for two-path status {status!r}")
            source = records[i]
            if source == b"":
                raise GitStatusError(
                    f"empty source path for two-path status {status!r}")
            entries.append(DirtyEntry(status, path, source))
        elif status in VALID_CODES or status == b"??":
            entries.append(DirtyEntry(status, path, None))
        else:
            raise GitStatusError(
                f"unexpected porcelain status code: {status!r}")
        i += 1
    return tuple(entries)


def capture_git_dirty(workdir: str | Path | None = None) -> tuple[DirtyEntry, ...]:
    """Run the approved ``git status`` command and parse its output.

    ``workdir`` defaults to the current directory.  A Git invocation error,
    a non-zero exit status, or any malformed output raises
    :class:`GitStatusError` (fail closed).  The result is the *raw* set of
    dirty entries, including any permitted transient.
    """
    try:
        proc = subprocess.run(
            list(GIT_STATUS_CMD),
            cwd=str(workdir) if workdir is not None else None,
            capture_output=True,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise GitStatusError(f"git invocation failed: {exc}") from exc
    if proc.returncode != 0:
        raise GitStatusError(
            f"git status exited with {proc.returncode}: {proc.stderr!r}")
    return parse_porcelain_v1(proc.stdout)


# ---------------------------------------------------------------------------
# Clean-tree decision (the single approved transient exclusion)
# ---------------------------------------------------------------------------

def effective_dirty(entries: tuple[DirtyEntry, ...]) -> tuple[DirtyEntry, ...]:
    """Entries after excluding exactly :data:`ALLOWED_TRANSIENT`.

    Nothing else is excluded: every other untracked or dirty path remains.
    """
    return tuple(e for e in entries if (e.status, e.path) not in ALLOWED_TRANSIENT)


def is_tree_clean(entries: tuple[DirtyEntry, ...]) -> bool:
    """True iff the only dirtiness present is the approved transient.

    An empty entry tuple (a clean tree) is clean.  Any tracked-file status
    or any other untracked path makes the tree dirty.
    """
    return all((e.status, e.path) in ALLOWED_TRANSIENT for e in entries)


# ---------------------------------------------------------------------------
# Four-state ability-coverage auditor (R23)
# ---------------------------------------------------------------------------

#: Canonical state tokens (uppercase, report-facing).
UNREGISTERED = "UNREGISTERED"  # no entry at all in the ``ABILITIES`` registry
STUB = "STUB"                  # registry entry present but declares no abilities
INCOMPLETE = "INCOMPLETE"      # registry entry present and non-empty
VERIFIED = "VERIFIED"          # earned: every declared required behaviour's test passed

#: The behavioural-test outcome token.
PASSED = "PASSED"


class SpecError(Exception):
    """The declarative ability-coverage spec is missing or malformed.

    Loading is fail-closed: a broken or absent spec must never allow a card
    to be classified, let alone to reach ``VERIFIED``.
    """


@dataclass(frozen=True)
class BehaviourSpec:
    """One declared *required behaviour* of a card's ability.

    Required behaviours are derived from the card's authoritative text /
    Comprehensive Rules — never from the implementation.  ``nodeid`` is the
    pytest nodeid of the behavioural test that verifies this behaviour.
    """
    behaviour: str
    nodeid: str
    description: str = ""


@dataclass(frozen=True)
class AbilitySpec:
    """Declarative spec for one card: the required behaviours its ability
    must demonstrate, the behavioural test attached to each, and the
    provenance of the requirement."""
    card: str
    behaviours: tuple[BehaviourSpec, ...]
    source: str = ""


@dataclass(frozen=True)
class BehaviourOutcome:
    """The outcome of one declared required behaviour against the set of
    passed behavioural tests: which behaviour, which test verifies it, and
    whether that test passed."""
    behaviour: str
    nodeid: str
    description: str
    passed: bool


@dataclass(frozen=True)
class AbilityState:
    """The auditor's classification of one card, with the per-behaviour
    pass/fail detail the plan requires to be surfaced, not swallowed."""
    card: str
    state: str
    registered: bool
    implemented: bool
    outcomes: tuple[BehaviourOutcome, ...]


def load_spec(path: str | Path) -> tuple[AbilitySpec, ...]:
    """Load and validate the declarative ability-coverage spec (fail-closed).

    The file must contain a JSON array of objects, each with:

    - ``"card"`` (required, non-empty string): the card's full name, exactly
      as it appears in the authoritative CSVs and the ``ABILITIES`` registry;
    - ``"behaviours"`` (required, array): the card's declared required
      behaviours — each an object with ``"behaviour"`` (required, non-empty
      string, unique within the card), ``"nodeid"`` (required, non-empty
      string, the pytest nodeid of the behavioural test) and optional
      ``"description"`` (string);
    - ``"source"`` (optional, string): provenance of the requirement
      (authoritative card text / Comprehensive Rules).

    Any deviation — missing file, non-UTF-8, invalid JSON, wrong shape,
    unknown key, empty value, duplicate card or duplicate behaviour id —
    raises :class:`SpecError`.
    """
    p = Path(path)
    try:
        raw = p.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise SpecError(f"cannot read spec {p}: {exc}") from exc
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise SpecError(f"spec {p} is not valid JSON: {exc}") from exc
    if not isinstance(data, list):
        raise SpecError(
            f"spec root must be a JSON array, got {type(data).__name__}")
    specs: list[AbilitySpec] = []
    seen_cards: set[str] = set()
    for i, item in enumerate(data):
        if not isinstance(item, dict):
            raise SpecError(
                f"spec entry {i} must be an object, got {type(item).__name__}")
        unknown = set(item) - {"card", "behaviours", "source"}
        if unknown:
            raise SpecError(
                f"spec entry {i} has unknown keys: {sorted(unknown)}")
        card = item.get("card")
        if not isinstance(card, str) or not card.strip():
            raise SpecError(
                f"spec entry {i}: 'card' must be a non-empty string")
        if card in seen_cards:
            raise SpecError(f"duplicate card in spec: {card!r}")
        seen_cards.add(card)
        source = item.get("source", "")
        if not isinstance(source, str):
            raise SpecError(
                f"spec entry {i} ({card!r}): 'source' must be a string")
        raw_behs = item.get("behaviours")
        if not isinstance(raw_behs, list):
            raise SpecError(
                f"spec entry {i} ({card!r}): 'behaviours' must be an array")
        behaviours: list[BehaviourSpec] = []
        seen_behs: set[str] = set()
        for j, b in enumerate(raw_behs):
            if not isinstance(b, dict):
                raise SpecError(
                    f"spec {card!r} behaviour {j} must be an object")
            bunknown = set(b) - {"behaviour", "nodeid", "description"}
            if bunknown:
                raise SpecError(
                    f"spec {card!r} behaviour {j} has unknown keys: "
                    f"{sorted(bunknown)}")
            bid = b.get("behaviour")
            if not isinstance(bid, str) or not bid.strip():
                raise SpecError(
                    f"spec {card!r} behaviour {j}: 'behaviour' must be a "
                    f"non-empty string")
            if bid in seen_behs:
                raise SpecError(
                    f"spec {card!r}: duplicate behaviour id {bid!r}")
            seen_behs.add(bid)
            nodeid = b.get("nodeid")
            if not isinstance(nodeid, str) or not nodeid.strip():
                raise SpecError(
                    f"spec {card!r} behaviour {bid!r}: 'nodeid' must be a "
                    f"non-empty string")
            desc = b.get("description", "")
            if not isinstance(desc, str):
                raise SpecError(
                    f"spec {card!r} behaviour {bid!r}: 'description' must "
                    f"be a string")
            behaviours.append(
                BehaviourSpec(behaviour=bid, nodeid=nodeid, description=desc))
        specs.append(AbilitySpec(
            card=card, behaviours=tuple(behaviours), source=source))
    return tuple(specs)


def classify(
    spec: AbilitySpec,
    registry: dict[str, list],
    passed_nodeids: frozenset[str],
) -> AbilityState:
    """Classify one card against the registry and the passed tests.

    The rule (plan §3.5, four-state definitions):

    - ``VERIFIED`` iff the card declares at least one required behaviour
      and **every** declared required behaviour's behavioural test is in
      ``passed_nodeids``.  This *overrides* the structural base — an
      unregistered or stub entry reaches ``VERIFIED`` only by passing the
      behavioural tests; registry membership alone never suffices.
    - otherwise the structural base decides: ``UNREGISTERED`` (no registry
      entry), ``STUB`` (entry present but empty), ``INCOMPLETE`` (entry
      present and non-empty).  A card with no declared required behaviours
      can therefore never be ``VERIFIED``.
    """
    registered = spec.card in registry
    implemented = registered and bool(registry.get(spec.card))
    outcomes = tuple(
        BehaviourOutcome(
            behaviour=b.behaviour,
            nodeid=b.nodeid,
            description=b.description,
            passed=b.nodeid in passed_nodeids,
        )
        for b in spec.behaviours
    )
    if spec.behaviours and all(o.passed for o in outcomes):
        state = VERIFIED
    elif not registered:
        state = UNREGISTERED
    elif not implemented:
        state = STUB
    else:
        state = INCOMPLETE
    return AbilityState(
        card=spec.card,
        state=state,
        registered=registered,
        implemented=implemented,
        outcomes=outcomes,
    )


def classify_all(
    specs: tuple[AbilitySpec, ...],
    registry: dict[str, list],
    passed_nodeids: frozenset[str],
) -> tuple[AbilityState, ...]:
    """Classify every card in the spec (spec order, deterministic)."""
    return tuple(classify(s, registry, passed_nodeids) for s in specs)


# ---------------------------------------------------------------------------
# Fail-loud execution gate (R24 / F14)
# ---------------------------------------------------------------------------

_MODES = ("casual", "competitive")
_STATES = (UNREGISTERED, STUB, INCOMPLETE, VERIFIED)


def _missing_for(state: str) -> str:
    """Human-readable description of the missing behaviour for a state."""
    return {
        UNREGISTERED: "no ability is registered for this card",
        STUB: "an ability is registered but has no behaviour steps (stub)",
        INCOMPLETE: "the registered ability does not pass every declared "
                    "required behaviour",
    }.get(state, f"coverage state {state!r}")


@dataclass(frozen=True)
class GateView:
    """A single execution-gate decision (a *result value*, not an exception).

    ``card`` is the card identity, ``state`` its coverage state (``None`` when
    the card is not a target), and ``decision`` one of ``"allow"`` /
    ``"disclose"``.  A blocked play never yields a view — the gate raises
    :class:`~ctcg.engine.errors.AbilityNotImplementedError` instead.
    """
    card: str
    state: str | None
    decision: str


@dataclass
class CoverageContext:
    """Execution-gate context (R24/F14).

    Picklable, deepcopy-safe, and operating on card identity (name strings)
    plus coverage state only — never the ability registry — so it can be passed
    into optimiser workers and cloned safely.

    - ``mode``: ``"casual"`` (proceed and disclose) or ``"competitive"``
      (block with a typed error);
    - ``states``: card name → coverage-state token, for the target cards only.
      A card absent from this mapping is not a target and is always allowed;
    - ``disclosures``: accumulates ``(card, state, player)`` triples for
      casual-mode plays of unverified targets.  ``player`` identifies the
      acting side (0 = candidate, 1 = opponent) so the parent can attribute
      unevaluable-ness to the candidate's own disclosures only.  Because this
      list lives on the shared context object, disclosures written by the
      *main* game's play paths reach the caller even though agent clones
      carry their own deepcopy.
    """
    mode: str = "casual"
    states: dict = field(default_factory=dict)
    disclosures: list = field(default_factory=list)

    def __post_init__(self) -> None:
        if self.mode not in _MODES:
            raise ValueError(f"unknown coverage mode: {self.mode!r}")
        for card, state in self.states.items():
            if state not in _STATES:
                raise ValueError(
                    f"unknown coverage state {state!r} for {card!r}")


def gate(ctx: CoverageContext, card: str, player: int = 0) -> GateView:
    """Enforce the fail-loud gate for ``card`` under ``ctx`` (R24/F14).

    ``player`` identifies the acting side (0 = candidate, 1 = opponent) and
    is recorded on the disclosure so the parent can attribute unevaluable-ness
    to the candidate's own disclosures only.

    - non-target (absent from ``ctx.states``) or ``VERIFIED`` → ``"allow"``
      (a no-op — no error, no disclosure);
    - unverified target under ``"competitive"`` → raise
      :class:`~ctcg.engine.errors.AbilityNotImplementedError` (carrying the
      card identity and the missing behaviour — never a silent no-op);
    - unverified target under ``"casual"`` → record a ``(card, state,
      player)`` disclosure on ``ctx`` and return ``"disclose"`` (the play
      proceeds).

    The decision is a pure function of ``(ctx.mode, ctx.states.get(card))``, so
    it is deterministic and identical on every clone of the game.
    """
    state = ctx.states.get(card)
    if state is None or state == VERIFIED:
        return GateView(card, state, "allow")
    if ctx.mode == "competitive":
        raise AbilityNotImplementedError(card, state, _missing_for(state))
    ctx.disclosures.append((card, state, player))
    return GateView(card, state, "disclose")


# ---------------------------------------------------------------------------
# Serialisation
# ---------------------------------------------------------------------------

def serialize_dirty(entries: tuple[DirtyEntry, ...]) -> list[dict]:
    """Serialise dirty entries to a JSON-ready list of dicts.

    Paths and statuses are decoded with **strict** UTF-8; any invalid byte
    sequence raises :class:`GitStatusError` (fail closed) rather than
    producing a lossy string.  Two-path entries additionally carry
    ``"source_path"`` (the destination stays in ``"path"``).
    """
    out: list[dict] = []
    for entry in entries:
        try:
            item: dict = {
                "status": entry.status.decode("utf-8"),
                "path": entry.path.decode("utf-8"),
            }
            if entry.source_path is not None:
                item["source_path"] = entry.source_path.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise GitStatusError(
                f"dirty entry is not valid UTF-8: {entry!r}") from exc
        out.append(item)
    return out


# ---------------------------------------------------------------------------
# Report envelope (the approved 12-field schema) — generator + runtime loader
# ---------------------------------------------------------------------------

class ReportError(Exception):
    """Raised (fail-closed) by the report generator or runtime loader when
    the envelope or any piece of evidence it references is missing,
    malformed, or inconsistent with the live state of the repository."""


#: Envelope schema version (the only version the loader accepts).
SCHEMA_VERSION = "1"

#: The 12 approved envelope fields, in canonical order.  A report must
#: contain exactly this set of keys — no more, no less.
ENVELOPE_FIELDS: tuple[str, ...] = (
    "schema_version",
    "generated_at",
    "git_head",
    "git_dirty",
    "pytest_version",
    "plan",
    "last_run_xml",
    "provenance",
    "card_states",
    "testcases",
    "evidence_model",
    "envelope_sha256",
)

#: The plan document the envelope is generated from (relative path).
PLAN_PATH = "milestone_2_plan_v1.md"

#: The declarative ability-coverage spec (relative path).
SPEC_PATH = "data/coverage/ability_spec.json"

#: The pytest junitxml of the run the report is built from (relative path).
LAST_RUN_XML_PATH = "data/coverage/last_run.xml"

#: The approved 13-path provenance list (canonical, sorted order):
#: the fixed 10-file Stage-4 manifest plus the three evidence-input files
#: (the card database records the behaviour tests run against, and the rules
#: document).  All 13 are repository files whose SHA-256 the runtime loader
#: can re-verify live.
PROVENANCE_PATHS: tuple[str, ...] = (
    "data/Gear.csv",
    "data/Legend.csv",
    "data/coverage/ability_spec.json",
    "docs/rules_spec.md",
    "src/ctcg/coverage/__init__.py",
    "src/ctcg/coverage/ability_coverage.py",
    "src/ctcg/engine/abilities_legends.py",
    "src/ctcg/engine/errors.py",
    "src/ctcg/engine/game.py",
    "src/ctcg/optim/optimiser.py",
    "src/ctcg/sim/match.py",
    "tests/test_ability_coverage.py",
    "tests/test_legends.py",
)

#: The four Stage-4 target cards (the only card states a report may carry).
TARGET_CARDS: frozenset[str] = frozenset({
    "V - Corporate Exile",
    "Goro Takemura - Hands Unclean",
    "Deadman Transmitter",
    "Mantis Blades",
})

#: The fixed evidence-model wording (the loader requires an exact match).
EVIDENCE_MODEL = (
    "Integrity check only: this report is an integrity check that detects "
    "post-write modification of the referenced files; it is not a guarantee "
    "of cryptographic authenticity, provenance, or authorship."
)

_GIT_HEAD_RE = re.compile(r"^[0-9a-f]{40}$")
_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
_ISO_UTC_RE = re.compile(
    r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d{1,6})?Z$")


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def canonical_envelope_sha256(envelope: dict) -> str:
    """The canonical ``envelope_sha256`` over the envelope body.

    Canonical form: JSON with **sorted keys** and **compact separators**,
    UTF-8 encoded, computed over the envelope with ``envelope_sha256``
    itself excluded.
    """
    body = {k: v for k, v in envelope.items() if k != "envelope_sha256"}
    blob = json.dumps(body, sort_keys=True,
                      separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()


def _iso_utc(dt: datetime) -> str:
    """Render *dt* as ISO-8601 UTC with a ``Z`` suffix (second precision)."""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).isoformat(
        timespec="seconds").replace("+00:00", "Z")


def _valid_iso_utc(value: object) -> bool:
    if not isinstance(value, str) or not _ISO_UTC_RE.fullmatch(value):
        return False
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return False
    return dt.utcoffset() == timedelta(0)


def _parse_last_run(path: Path) -> dict[str, str]:
    """Map pytest nodeid -> outcome token from a pytest junitxml file.

    ``classname`` is the dotted module path (module-level test functions),
    so ``tests.test_ability_coverage`` + ``test_x`` reconstructs
    ``tests/test_ability_coverage.py::test_x``.  Anything that is not a
    plain pass maps to a non-:data:`PASSED` token (fail-closed).
    """
    try:
        root = ET.parse(str(path)).getroot()
    except (ET.ParseError, OSError) as exc:
        raise ReportError(
            f"last_run.xml is not readable well-formed XML: {exc}") from exc
    outcomes: dict[str, str] = {}
    for tc in root.iter("testcase"):
        name = tc.get("name")
        classname = tc.get("classname") or ""
        if not name:
            continue
        module = classname.replace(".", "/") if classname else ""
        if module and not module.endswith(".py"):
            module += ".py"
        nodeid = f"{module}::{name}" if module else f"::{name}"
        if tc.find("failure") is not None or tc.find("error") is not None:
            outcomes[nodeid] = "FAILED"
        elif tc.find("skipped") is not None:
            outcomes[nodeid] = "SKIPPED"
        else:
            outcomes[nodeid] = PASSED
    return outcomes


def generate_report(
    *,
    workdir: str | Path,
    git_head: str,
    git_dirty: tuple[DirtyEntry, ...],
    pytest_version: str,
    spec: tuple[AbilitySpec, ...],
    registry: dict[str, list],
    now: datetime | None = None,
) -> dict:
    """Build the approved 12-field Stage-4 report envelope.

    - ``workdir`` — the repository root the envelope paths are relative to;
    - ``git_head`` — the 40-hex SHA-1 of HEAD (``git rev-parse HEAD``);
    - ``git_dirty`` — the ``git status --porcelain=v1 -z`` entries, exactly
      as captured (the single allowed transient stays in here — it is
      excluded from the *clean-tree decision*, never from the evidence);
    - ``pytest_version`` — ``pytest.__version__`` of the run that produced
      ``last_run.xml``;
    - ``spec`` / ``registry`` — the R23 spec and the ability registry, used
      for the live card-state classification.

    Fails closed (:class:`ReportError`) when any referenced evidence file
    is missing, when the spec does not cover exactly :data:`TARGET_CARDS`,
    or when any frozen spec nodeid is not PASSED in ``last_run.xml``.
    """
    if not isinstance(git_head, str) or not _GIT_HEAD_RE.fullmatch(git_head):
        raise ReportError("git_head must be a 40-hex SHA-1")
    if not isinstance(pytest_version, str) or not pytest_version:
        raise ReportError("pytest_version must be a non-empty string")

    root = Path(workdir).resolve()
    plan_file = root / PLAN_PATH
    if not plan_file.is_file():
        raise ReportError(f"plan file not found: {PLAN_PATH}")
    last_run = root / LAST_RUN_XML_PATH
    if not last_run.is_file():
        raise ReportError(f"last_run.xml not found: {LAST_RUN_XML_PATH}")

    nodeids = tuple(b.nodeid for a in spec for b in a.behaviours)
    outcomes = _parse_last_run(last_run)
    for nid in nodeids:
        outcome = outcomes.get(nid)
        if outcome != PASSED:
            raise ReportError(
                f"frozen spec nodeid is not PASSED in last_run.xml: {nid} "
                f"(outcome: {outcome})")

    cards = sorted({a.card for a in spec})
    if set(cards) != TARGET_CARDS:
        raise ReportError(
            f"spec cards {cards!r} do not cover exactly TARGET_CARDS")
    states = {s.card: s.state for s in classify_all(spec, registry,
                                                    frozenset(nodeids))}

    provenance = []
    for rel in PROVENANCE_PATHS:
        p = root / rel
        if not p.is_file():
            raise ReportError(f"provenance file not found: {rel}")
        provenance.append({"path": rel, "sha256": _sha256(p)})

    envelope = {
        "schema_version": SCHEMA_VERSION,
        "generated_at": _iso_utc(
            now if now is not None else datetime.now(timezone.utc)),
        "git_head": git_head,
        "git_dirty": serialize_dirty(git_dirty),
        "pytest_version": pytest_version,
        "plan": {"path": PLAN_PATH, "sha256": _sha256(plan_file)},
        "last_run_xml": {"path": LAST_RUN_XML_PATH,
                         "sha256": _sha256(last_run)},
        "provenance": provenance,
        "card_states": [{"card": c, "state": states[c]} for c in cards],
        "testcases": [{"nodeid": nid, "outcome": PASSED} for nid in nodeids],
        "evidence_model": EVIDENCE_MODEL,
    }
    envelope["envelope_sha256"] = canonical_envelope_sha256(envelope)
    return envelope


@dataclass(frozen=True)
class ReportView:
    """A Stage-4 report envelope that has passed every runtime check.

    Tuples preserve the envelope's (canonical) ordering.
    """
    schema_version: str
    generated_at: str
    git_head: str
    git_dirty: tuple[dict, ...]
    pytest_version: str
    plan: tuple[str, str]
    last_run_xml: tuple[str, str]
    provenance: tuple[tuple[str, str], ...]
    card_states: tuple[tuple[str, str], ...]
    testcases: tuple[tuple[str, str], ...]
    evidence_model: str
    envelope_sha256: str

    def state_of(self, card: str) -> str:
        """The audited state of *card* (raises ``KeyError`` if not covered)."""
        for c, s in self.card_states:
            if c == card:
                return s
        raise KeyError(card)


def _expect(cond: bool, message: str) -> None:
    if not cond:
        raise ReportError(message)


def _pair_field(value: object, what: str) -> tuple[str, str]:
    _expect(isinstance(value, dict) and set(value) == {"path", "sha256"},
            f"{what} must be an object with exactly 'path' and 'sha256'")
    _expect(isinstance(value["path"], str) and value["path"],
            f"{what}.path must be a non-empty string")
    _expect(_SHA256_RE.fullmatch(value["sha256"]) is not None,
            f"{what}.sha256 must be a 64-hex digest")
    return value["path"], value["sha256"]


def _entry_field(value: object, keys: tuple[str, ...], what: str) -> dict:
    _expect(isinstance(value, dict) and set(value) == set(keys),
            f"{what} must be an object with exactly {list(keys)}")
    for k in keys:
        _expect(isinstance(value[k], str) and value[k],
                f"{what}.{k} must be a non-empty string")
    return value


def load_report(
    report_path: str | Path,
    *,
    workdir: str | Path,
    registry: dict[str, list],
    spec_path: str | Path | None = None,
) -> ReportView:
    """Verify a Stage-4 report envelope against the live evidence.

    The loader **never invokes Git** and **never reads** ``last_run.xml``
    (its digest is format-checked only — provenance, not re-verified).
    Everything else is re-verified live, fail-closed (:class:`ReportError`
    on the first inconsistency):

    - structural: exactly the 12 approved fields, ``schema_version`` "1";
    - format: ISO-8601 UTC ``generated_at``, 40-hex ``git_head``,
      non-empty ``pytest_version``, 64-hex digests, the canonical
      ``envelope_sha256``;
    - set-equality: provenance paths against :data:`PROVENANCE_PATHS`
      (13) and testcase nodeids against the spec (9 frozen nodeids);
    - live SHA-256 re-verification of the plan file and all 13 provenance
      files;
    - live audit: ``card_states`` must equal the live auditor output for
      the spec, the registry, and the envelope's PASSED testcases;
    - the exact :data:`EVIDENCE_MODEL` wording.
    """
    p = Path(report_path)
    try:
        envelope = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ReportError(f"report is not readable valid JSON: {exc}") from exc
    _expect(isinstance(envelope, dict),
            "report root must be a JSON object")
    _expect(set(envelope) == set(ENVELOPE_FIELDS),
            f"report must contain exactly the 12 approved fields; "
            f"got {sorted(envelope)}")

    _expect(envelope["schema_version"] == SCHEMA_VERSION,
            f"schema_version must be {SCHEMA_VERSION!r}")
    _expect(_valid_iso_utc(envelope["generated_at"]),
            "generated_at must be ISO-8601 UTC (e.g. 2026-12-23T12:00:00Z)")
    _expect(_GIT_HEAD_RE.fullmatch(envelope["git_head"]) is not None,
            "git_head must be a 40-hex SHA-1")
    dirty = envelope["git_dirty"]
    _expect(isinstance(dirty, list), "git_dirty must be an array (always)")
    for i, entry in enumerate(dirty):
        _expect(isinstance(entry, dict)
                and {"status", "path"} <= set(entry) <= {"status", "path",
                                                         "source_path"},
                f"git_dirty[{i}] has the wrong shape")
        _expect(isinstance(entry["status"], str)
                and isinstance(entry["path"], str),
                f"git_dirty[{i}].status/.path must be strings")
    _expect(isinstance(envelope["pytest_version"], str)
            and envelope["pytest_version"],
            "pytest_version must be a non-empty string")

    root = Path(workdir).resolve()

    # plan: live SHA-256 re-verification
    plan_path, plan_sha = _pair_field(envelope["plan"], "plan")
    _expect(plan_path == PLAN_PATH,
            f"plan.path must be {PLAN_PATH!r}")
    plan_file = root / PLAN_PATH
    _expect(plan_file.is_file(), f"plan file not found: {PLAN_PATH}")
    _expect(_sha256(plan_file) == plan_sha,
            "plan.sha256 does not match the live file")

    # last_run.xml: format check ONLY (never read, never re-verified)
    lr_path, _ = _pair_field(envelope["last_run_xml"], "last_run_xml")
    _expect(lr_path == LAST_RUN_XML_PATH,
            f"last_run_xml.path must be {LAST_RUN_XML_PATH!r}")

    # provenance: set-equality on paths + live SHA-256 re-verification
    prov = envelope["provenance"]
    _expect(isinstance(prov, list) and len(prov) == len(PROVENANCE_PATHS),
            f"provenance must be an array of {len(PROVENANCE_PATHS)} entries")
    seen: set[str] = set()
    for i, entry in enumerate(prov):
        e = _entry_field(entry, ("path", "sha256"), f"provenance[{i}]")
        seen.add(e["path"])
        f = root / e["path"]
        _expect(f.is_file(), f"provenance file not found: {e['path']}")
        _expect(_sha256(f) == e["sha256"],
                f"provenance.sha256 does not match the live file: "
                f"{e['path']}")
    _expect(seen == set(PROVENANCE_PATHS),
            f"provenance paths must be exactly the approved "
            f"{len(PROVENANCE_PATHS)}-path list; "
            f"missing={sorted(set(PROVENANCE_PATHS) - seen)!r}, "
            f"extra={sorted(seen - set(PROVENANCE_PATHS))!r}")

    # spec + testcase nodeids: set-equality against the frozen spec
    spec_file = Path(spec_path) if spec_path is not None else root / SPEC_PATH
    specs = load_spec(spec_file)
    spec_nodeids = {b.nodeid for a in specs for b in a.behaviours}
    tcs = envelope["testcases"]
    _expect(isinstance(tcs, list) and tcs,
            "testcases must be a non-empty array")
    tc_ids: set[str] = set()
    for i, entry in enumerate(tcs):
        e = _entry_field(entry, ("nodeid", "outcome"), f"testcases[{i}]")
        tc_ids.add(e["nodeid"])
        _expect(e["outcome"] == PASSED,
                f"testcases[{i}].outcome must be the canonical {PASSED} "
                f"token")
    _expect(tc_ids == spec_nodeids,
            f"testcase nodeids must be exactly the spec's frozen nodeids; "
            f"missing={sorted(spec_nodeids - tc_ids)!r}, "
            f"extra={sorted(tc_ids - spec_nodeids)!r}")

    # card_states: live audit — must equal the live auditor output
    cs = envelope["card_states"]
    _expect(isinstance(cs, list) and len(cs) == len(TARGET_CARDS),
            f"card_states must be an array of {len(TARGET_CARDS)} entries")
    seen_cards: set[str] = set()
    claimed: dict[str, str] = {}
    for i, entry in enumerate(cs):
        e = _entry_field(entry, ("card", "state"), f"card_states[{i}]")
        seen_cards.add(e["card"])
        claimed[e["card"]] = e["state"]
    _expect(seen_cards == set(TARGET_CARDS),
            f"card_states must cover exactly TARGET_CARDS; "
            f"missing={sorted(set(TARGET_CARDS) - seen_cards)!r}, "
            f"extra={sorted(seen_cards - set(TARGET_CARDS))!r}")
    passed = frozenset(tc_ids)
    live = {s.card: s.state for s in classify_all(specs, registry, passed)}
    _expect(claimed == live,
            f"card_states must equal the live auditor output; "
            f"claimed={claimed!r}, live={live!r}")

    _expect(envelope["evidence_model"] == EVIDENCE_MODEL,
            "evidence_model must be exactly the approved fixed wording")
    _expect(_SHA256_RE.fullmatch(envelope["envelope_sha256"]) is not None,
            "envelope_sha256 must be a 64-hex digest")
    _expect(canonical_envelope_sha256(envelope) == envelope["envelope_sha256"],
            "envelope_sha256 does not match the canonical recomputation")

    return ReportView(
        schema_version=envelope["schema_version"],
        generated_at=envelope["generated_at"],
        git_head=envelope["git_head"],
        git_dirty=tuple(dirty),
        pytest_version=envelope["pytest_version"],
        plan=(plan_path, plan_sha),
        last_run_xml=(lr_path, envelope["last_run_xml"]["sha256"]),
        provenance=tuple((e["path"], e["sha256"]) for e in prov),
        card_states=tuple((e["card"], e["state"]) for e in cs),
        testcases=tuple((e["nodeid"], e["outcome"]) for e in tcs),
        evidence_model=envelope["evidence_model"],
        envelope_sha256=envelope["envelope_sha256"],
    )
