"""First-class versioned ruleset records and deterministic resolution (R10).

Record model (v9.2 seven-field set, plus the approved ``announced_on``):

- ``ruleset_id`` / ``version`` — the registry identity key is the pair
  ``(ruleset_id, version)``; a pair may appear at most once, while
  successive versions of the same ``ruleset_id`` (different ``version``)
  are legitimate.
- ``applicable_formats`` — an OPEN tuple of format names; there is no closed
  vocabulary. An empty tuple means "all formats", matching the
  ``ErrataRecord.applicable_formats`` convention.
- ``effective_date`` — first day the version is in force (required).
- ``expiry_date`` — first day the version stops being in force; ``None``
  means no expiry (still in force). The window is half-open:
  ``[effective_date, expiry_date)``.
- ``announced_on`` — the announcement date, or ``None`` when no announcement
  is known. A record is previewable only when this is non-``None``; a mere
  future ``effective_date`` is not an announced change.
- ``source`` — a :class:`SourceRecord` (provenance and verification status).
- ``notes`` — free-form notes (changes vs. previous, rationale, fixture
  labels); ``None`` when there are none.

Resolution is deterministic:

- ``resolve_ruleset`` returns the exactly-one version in force on the
  evaluation date (``effective_date <= as_of`` and
  ``expiry_date is None or as_of < expiry_date``); not-yet-effective
  versions are never applied early.
- ``preview_ruleset`` returns the earliest announced-future version
  (``announced_on`` known, ``effective_date > as_of``), for preview only.
- A registry enforces, at construction time, that identity pairs are unique
  and that no two records with a shared format have overlapping windows.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from .errors import (
    RulesetConflictError,
    RulesetMetadataError,
    RulesetResolutionError,
    RulesetUnverifiedError,
)
from .source import SourceRecord
from .validate import (
    coerce_formats,
    require_evaluation_date,
    require_format,
    require_registry,
)


@dataclass(frozen=True)
class RulesetVersion:
    """One versioned ruleset record (R10, v9.2 field model)."""
    ruleset_id: str
    version: str
    effective_date: date                  # required; first day in force
    source: SourceRecord                  # required; any verification status
    applicable_formats: tuple[str, ...] = ()   # () = all formats (open tuple)
    expiry_date: date | None = None           # None = no expiry (still in force)
    announced_on: date | None = None          # None = no announcement known
    notes: str | None = None                  # changes / rationale / labels

    def __post_init__(self) -> None:
        for name, value in (
            ("ruleset_id", self.ruleset_id),
            ("version", self.version),
        ):
            if not isinstance(value, str) or not value.strip():
                raise RulesetMetadataError(
                    f"RulesetVersion.{name} must be a non-empty string")

        # Open tuple of format names (empty = all formats); a bare string or
        # a non-container is a classic mistake and is rejected, not split.
        formats = coerce_formats(self.applicable_formats, RulesetMetadataError)
        object.__setattr__(self, "applicable_formats", formats)

        if type(self.effective_date) is not date:
            raise RulesetMetadataError(
                f"RulesetVersion.effective_date must be a datetime.date "
                f"(got {type(self.effective_date).__name__})")
        if self.expiry_date is not None:
            if type(self.expiry_date) is not date:
                raise RulesetMetadataError(
                    f"RulesetVersion.expiry_date must be a datetime.date or None "
                    f"(got {type(self.expiry_date).__name__})")
            if self.expiry_date < self.effective_date:
                raise RulesetMetadataError(
                    "RulesetVersion.expiry_date may not precede effective_date")
        if self.announced_on is not None and type(self.announced_on) is not date:
            raise RulesetMetadataError(
                f"RulesetVersion.announced_on must be a datetime.date or None "
                f"(got {type(self.announced_on).__name__})")

        if not isinstance(self.source, SourceRecord):
            raise RulesetMetadataError(
                f"RulesetVersion.source must be a SourceRecord "
                f"(got {type(self.source).__name__})")
        if self.notes is not None and not isinstance(self.notes, str):
            raise RulesetMetadataError(
                f"RulesetVersion.notes must be a string or None "
                f"(got {type(self.notes).__name__})")


def _windows_overlap(start_a: date, end_a: date | None,
                     start_b: date, end_b: date | None) -> bool:
    """Half-open validity windows [start, end): overlap iff start_a < end_b
    and start_b < end_a (an open-ended window is unbounded)."""
    a_lt_b = end_b is None or start_a < end_b
    b_lt_a = end_a is None or start_b < end_a
    return a_lt_b and b_lt_a


def _formats_intersect(a: tuple[str, ...], b: tuple[str, ...]) -> bool:
    """An empty tuple means "all formats", which intersects every set."""
    if not a or not b:
        return True
    return bool(set(a) & set(b))


def _shared_formats(a: tuple[str, ...], b: tuple[str, ...]) -> str:
    if not a or not b:
        return "all formats"
    return ", ".join(sorted(set(a) & set(b)))


def _check_registry_shape(versions: object, error: type[Exception] = RulesetMetadataError) -> tuple:
    if isinstance(versions, (str, dict)):
        raise error(
            f"RulesetRegistry versions must be a tuple (or list) of RulesetVersion (got {type(versions).__name__})")
    if isinstance(versions, list):
        versions = tuple(versions)
    if not isinstance(versions, tuple):
        raise error(
            f"RulesetRegistry versions must be a tuple (or list) of RulesetVersion (got {type(versions).__name__})")
    return versions


@dataclass(frozen=True)
class RulesetRegistry:
    """A validated, frozen collection of ``RulesetVersion`` records.

    Construction-time guarantees: element type, unique identity
    ``(ruleset_id, version)`` pairs (successive versions of one
    ``ruleset_id`` are legitimate), and no two records with a shared format
    having overlapping ``[effective_date, expiry_date)`` windows.
    """
    versions: tuple[RulesetVersion, ...]

    def __post_init__(self) -> None:
        versions = _check_registry_shape(self.versions)
        object.__setattr__(self, "versions", versions)
        for v in versions:
            if not isinstance(v, RulesetVersion):
                raise RulesetMetadataError(
                    f"RulesetRegistry elements must be RulesetVersion (got {type(v).__name__})")
        seen: set[tuple[str, str]] = set()
        for v in versions:
            key = (v.ruleset_id, v.version)
            if key in seen:
                raise RulesetConflictError(
                    f"duplicate ruleset identity (ruleset_id, version) {key}")
            seen.add(key)
        for i in range(len(versions)):
            for j in range(i + 1, len(versions)):
                a, b = versions[i], versions[j]
                if (_windows_overlap(a.effective_date, a.expiry_date,
                                     b.effective_date, b.expiry_date)
                        and _formats_intersect(a.applicable_formats, b.applicable_formats)):
                    raise RulesetConflictError(
                        f"overlapping windows for format(s) "
                        f"{_shared_formats(a.applicable_formats, b.applicable_formats)}: "
                        f"{a.ruleset_id}/{a.version} "
                        f"[{a.effective_date.isoformat()}..{a.expiry_date.isoformat() if a.expiry_date else 'open'}] "
                        f"and {b.ruleset_id}/{b.version} "
                        f"[{b.effective_date.isoformat()}..{b.expiry_date.isoformat() if b.expiry_date else 'open'}]")


def _format_matches(version: RulesetVersion, format: str) -> bool:
    return not version.applicable_formats or format in version.applicable_formats


def _in_force(version: RulesetVersion, as_of: date) -> bool:
    return version.effective_date <= as_of and (
        version.expiry_date is None or as_of < version.expiry_date)


def _require_verified(chosen: RulesetVersion) -> RulesetVersion:
    """Only a 'verified' source may be applied or previewed. Fail-closed, with
    the approved distinction: ``unverified``/``derived`` raise
    :class:`RulesetUnverifiedError`; ``conflicting`` raises
    :class:`RulesetConflictError` (never silently skipped or downgraded)."""
    status = chosen.source.verification_status
    if status == "verified":
        return chosen
    ident = f"ruleset version {chosen.ruleset_id!r} (version {chosen.version!r})"
    if status == "conflicting":
        raise RulesetConflictError(
            f"{ident} has a conflicting source; it fails explicitly rather than being applied")
    raise RulesetUnverifiedError(
        f"{ident} has source status {status!r}; only 'verified' rulesets may be applied")


def resolve_ruleset(versions: RulesetRegistry, format: str, as_of: date) -> RulesetVersion:
    """The exactly-one ruleset version in force for ``format`` on ``as_of``
    (``effective_date <= as_of`` and ``expiry_date is None or as_of <
    expiry_date``). Not-yet-effective versions are never applied early; use
    :func:`preview_ruleset` for announced-future versions. Raises
    :class:`RulesetResolutionError` when none (or more than one — impossible
    by construction) is in force, :class:`RulesetUnverifiedError` when the
    in-force version's source is 'unverified'/'derived', and
    :class:`RulesetConflictError` when it is 'conflicting'."""
    require_registry(versions, RulesetRegistry, "versions")
    require_format(format)
    as_of = require_evaluation_date(as_of)
    applicable = [v for v in versions.versions
                  if _format_matches(v, format) and _in_force(v, as_of)]
    if not applicable:
        raise RulesetResolutionError(
            f"no ruleset version in force for format {format!r} on {as_of.isoformat()} "
            "(it may be before the first effective_date, or only an announced-future version "
            "exists — use preview_ruleset)")
    if len(applicable) > 1:
        ids = ", ".join(f"{v.ruleset_id}/{v.version}" for v in applicable)
        raise RulesetResolutionError(
            f"more than one ruleset version in force for format {format!r} on "
            f"{as_of.isoformat()}: {ids}")
    return _require_verified(applicable[0])


def preview_ruleset(versions: RulesetRegistry, format: str, as_of: date) -> RulesetVersion:
    """The earliest announced-future ruleset version for ``format`` (preview
    only — never applied). A record is previewable only when its announcement
    is known (``announced_on is not None``) and it is not yet in force
    (``effective_date > as_of``); a record merely carrying a future
    ``effective_date`` is NOT an announced change and is never previewed.
    Raises :class:`RulesetResolutionError` when no announced-future version
    exists, :class:`RulesetUnverifiedError` when the candidate's source is
    'unverified'/'derived', and :class:`RulesetConflictError` when it is
    'conflicting'."""
    require_registry(versions, RulesetRegistry, "versions")
    require_format(format)
    as_of = require_evaluation_date(as_of)
    futures = [v for v in versions.versions
               if v.announced_on is not None
               and v.effective_date > as_of
               and _format_matches(v, format)]
    if not futures:
        raise RulesetResolutionError(
            f"no announced-future ruleset version for format {format!r} after "
            f"{as_of.isoformat()} (a future effective_date without a known "
            "announcement is not an announced change)")
    chosen = min(futures, key=lambda v: (v.effective_date, v.ruleset_id, v.version))
    return _require_verified(chosen)


def _parse_json_date(value: object, name: str) -> date | None:
    if value is None:
        return None
    if isinstance(value, str):
        try:
            return date.fromisoformat(value)
        except ValueError as exc:
            raise RulesetMetadataError(f"{name} is not an ISO date string: {value!r}") from exc
    if type(value) is date:
        return value
    raise RulesetMetadataError(f"{name} must be an ISO date string or datetime.date (got {type(value).__name__})")


def _parse_source(raw: object) -> SourceRecord:
    if not isinstance(raw, dict):
        raise RulesetMetadataError("each ruleset version must carry a 'source' object (SourceRecord)")
    return SourceRecord(
        description=raw.get("description"),
        source_url=raw.get("source_url"),
        source_document=raw.get("source_document"),
        verification_status=raw.get("verification_status", "unverified"),
        verified_on=_parse_json_date(raw.get("verified_on"), "source.verified_on"),
        retrieved_on=_parse_json_date(raw.get("retrieved_on"), "source.retrieved_on"),
        derived_from=raw.get("derived_from"),
    )


# Fields of the retired pre-v9.2 record model. They are rejected at load time
# so an old-schema document can never be silently misinterpreted as the new
# model (e.g. "applicability" dropped -> "all formats", "validity_end"
# dropped -> "no expiry").
_DEPRECATED_FIELDS = (
    "applicability", "announcement_date", "validity_start", "validity_end",
    "source_document", "changes_from_previous", "rationale",
)


def _parse_version(entry: object) -> RulesetVersion:
    if not isinstance(entry, dict):
        raise RulesetMetadataError(f"each ruleset version entry must be an object (got {type(entry).__name__})")
    deprecated = sorted(set(entry) & set(_DEPRECATED_FIELDS))
    if deprecated:
        raise RulesetMetadataError(
            f"deprecated ruleset field(s) {deprecated!r}: the record model is "
            "(ruleset_id, version, applicable_formats, effective_date, expiry_date, "
            "announced_on, source, notes)")
    # An absent key or JSON null must not be silently coerced to "all
    # formats" (the same mis-read the deprecated-field guard above prevents);
    # [] is the explicit, valid representation of "all formats".
    if "applicable_formats" not in entry or entry["applicable_formats"] is None:
        raise RulesetMetadataError(
            "'applicable_formats' must be present and be a JSON list of format "
            "strings (use [] to mean all formats); an absent key or null is not valid")
    return RulesetVersion(
        ruleset_id=entry.get("ruleset_id"),
        version=entry.get("version"),
        effective_date=_parse_json_date(entry.get("effective_date"), "effective_date"),
        source=_parse_source(entry.get("source")),
        applicable_formats=entry.get("applicable_formats"),
        expiry_date=_parse_json_date(entry.get("expiry_date"), "expiry_date"),
        announced_on=_parse_json_date(entry.get("announced_on"), "announced_on"),
        notes=entry.get("notes"),
    )


def load_ruleset_file(path: str | Path) -> RulesetRegistry:
    """Load a ``ruleset_versions.json`` document into a validated
    :class:`RulesetRegistry`. Any malformed content — including legacy-schema
    fields — raises :class:`RulesetMetadataError` (no silent repair)."""
    p = Path(path)
    try:
        raw = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RulesetMetadataError(f"cannot load ruleset file {p}: {exc}") from exc
    if not isinstance(raw, dict) or not isinstance(raw.get("versions"), list):
        raise RulesetMetadataError(
            f"ruleset file {p} must be an object with a 'versions' list")
    return RulesetRegistry(tuple(_parse_version(entry) for entry in raw["versions"]))
