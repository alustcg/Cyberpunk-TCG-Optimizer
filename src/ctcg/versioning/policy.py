"""Legality policy records and resolution (R11–R13, R16, R19).

A legality policy is a **separate, versioned system** (R11) — never a
permanent ``banned`` flag or hard-coded name list.  Each :class:`LegalityEntry`
carries the full R12 field set; a :class:`LegalityList` groups entries under a
versioned policy record.

Status domain (R13) — exactly six values, no more:

- ``legal``
- ``banned``
- ``restricted`` (copy-limited)
- ``not-yet-legal``
- ``not-legal-for-format``
- ``superseded`` / inactive

A status value outside this domain is rejected with
:class:`~ctcg.versioning.errors.LegalityStatusError` (R22a/Amd-1).

Update schedule (R16) — a *policy update event* (a :class:`LegalityList`, i.e.
one versioned policy record) may be classified ``mid_set`` (scheduled ~mid-set
update), ``main_set`` (main-set-release update) or ``emergency`` (exceptional
change, Brief §3.4).  The classification is **optional**: ``None`` (absent) is
valid and keeps every pre-existing policy record valid.  An ``emergency``
update must carry both an announcement date and an effective date, with the
effective date at least 14 calendar days (the "minimum two-week notice period"
of Brief §3.4) after the announcement date.  All R16 validation failures raise
:class:`PolicyEntryError` — deliberately **no sixth D5 error type**
(R22a/Amd-1).

Set rotation (R19) fields are **present but inert** until a rotation policy
record exists.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

from .errors import LegalityStatusError, PolicyEntryError
from .source import SourceRecord
from .validate import coerce_formats, require_evaluation_date, require_format


# ---------------------------------------------------------------------------
# Status domain (R13) — exactly six values
# ---------------------------------------------------------------------------

_LEGALITY_STATUSES: tuple[str, ...] = (
    "legal",
    "banned",
    "restricted",
    "not-yet-legal",
    "not-legal-for-format",
    "superseded",
)

#: Public constant for the six-value status domain (R13).
LEGALITY_STATUSES: frozenset[str] = frozenset(_LEGALITY_STATUSES)


def validate_status(value: object, context: str = "status") -> str:
    """Validate a legality status value against the R13 six-value domain.

    Raises :class:`LegalityStatusError` for any value outside the domain.
    Distinct from :class:`PolicyEntryError` (missing *field*); a bad *value*
    is always ``LegalityStatusError`` (R22e/Amd-11).
    """
    if not isinstance(value, str) or value not in _LEGALITY_STATUSES:
        raise LegalityStatusError(
            f"{context}: {value!r} is not a valid legality status "
            f"(must be one of {_LEGALITY_STATUSES})")
    return value


# ---------------------------------------------------------------------------
# Update schedule (R16) — event-level classification
# ---------------------------------------------------------------------------

#: The three update-schedule kinds (R16 / Brief §3.4).  ``None`` (absent) is
#: also valid and keeps every pre-existing policy record valid.
UPDATE_KINDS: tuple[str, ...] = ("mid_set", "main_set", "emergency")

#: Minimum notice period for an ``emergency`` update, in calendar days
#: (Brief §3.4: "a minimum two-week notice period for emergency changes").
EMERGENCY_MIN_NOTICE_DAYS = 14


def validate_update_kind(value: object, context: str = "update_kind") -> str | None:
    """Validate an R16 update-schedule classification.

    ``None`` is valid (absent classification — backward compatible).  Any other
    value must be one of :data:`UPDATE_KINDS`.  A value outside the domain is a
    construction-time field-level defect and raises :class:`PolicyEntryError`
    (R22e) — deliberately reusing an existing D5 error type, **not** a sixth
    one (R22a/Amd-1).
    """
    if value is None:
        return None
    if not isinstance(value, str) or value not in UPDATE_KINDS:
        raise PolicyEntryError(
            f"{context}: {value!r} is not a valid update kind "
            f"(must be one of {UPDATE_KINDS}, or None)")
    return value


# ---------------------------------------------------------------------------
# Historical status transition (R12)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class StatusTransition:
    """One historical status transition (R12): a dated change of status."""
    from_status: str
    to_status: str
    effective_date: date
    rationale: str | None = None

    def __post_init__(self) -> None:
        validate_status(self.from_status, "StatusTransition.from_status")
        validate_status(self.to_status, "StatusTransition.to_status")
        if type(self.effective_date) is not date:
            raise PolicyEntryError(
                "StatusTransition.effective_date must be a datetime.date")


# ---------------------------------------------------------------------------
# LegalityEntry (R12 full field set)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class LegalityEntry:
    """One legality policy entry (R12).

    Fields (R12):
    - canonical identity (required)
    - printing / set identifiers (optional; printing-specific applicability)
    - status (R13 six-value domain)
    - affected formats (empty = all formats)
    - announcement date
    - effective date (required for applicability)
    - superseded / removed date
    - source & reference (SourceRecord)
    - rationale
    - applicable copy limit
    - review status
    - related errata (IDs)
    - historical status transitions

    Rotation fields (R19) — present but inert until a rotation policy
    record exists.
    """
    record_id: str                          # canonical record identifier
    identity: str                           # canonical card identity (full_name or card_id)
    status: str                             # R13 six-value domain
    effective_date: date                    # required; first day in force
    source: SourceRecord                    # provenance + verification status
    copy_limit: int | None = None           # nullable; int >= 1 when set
    applicable_formats: tuple[str, ...] = ()  # () = all formats (open tuple)
    printing_id: str | None = None          # printing-specific applicability
    set_id: str | None = None               # set-specific applicability
    announced_on: date | None = None        # announcement date
    superseded_date: date | None = None     # superseded / removed date
    rationale: str | None = None            # free-form rationale
    review_status: str | None = None        # review status (informational)
    related_errata: tuple[str, ...] = ()    # related errata record IDs
    transitions: tuple[StatusTransition, ...] = ()  # historical transitions
    # Rotation fields (R19) — present but inert
    rotation_set: str | None = None
    rotation_eligible_date: date | None = None

    def __post_init__(self) -> None:
        # --- identity (R22e: missing/ill-formed → PolicyEntryError) ---
        if not isinstance(self.record_id, str) or not self.record_id.strip():
            raise PolicyEntryError("LegalityEntry.record_id must be non-empty")
        if not isinstance(self.identity, str) or not self.identity.strip():
            raise PolicyEntryError("LegalityEntry.identity must be non-empty")

        # --- status *field* presence (R22e: missing → PolicyEntryError) ---
        # (status *value* domain → LegalityStatusError)
        if self.status is None:
            raise PolicyEntryError("LegalityEntry.status field is missing")
        validate_status(self.status)

        # --- effective_date (R22e: required for applicability) ---
        if type(self.effective_date) is not date:
            raise PolicyEntryError(
                "LegalityEntry.effective_date must be a datetime.date")

        # --- announced_on ordering (R22e: effective must not be before announcement) ---
        if self.announced_on is not None and self.effective_date < self.announced_on:
            raise PolicyEntryError(
                f"LegalityEntry: effective_date {self.effective_date} "
                f"is earlier than announced_on {self.announced_on}")

        # --- superseded_date (R22e: must be >= effective_date) ---
        if self.superseded_date is not None and self.superseded_date < self.effective_date:
            raise PolicyEntryError(
                f"LegalityEntry: superseded_date {self.superseded_date} "
                f"is earlier than effective_date {self.effective_date}")

        # --- announced_on type check ---
        if self.announced_on is not None and type(self.announced_on) is not date:
            raise PolicyEntryError(
                "LegalityEntry.announced_on must be a datetime.date or None")
        if self.superseded_date is not None and type(self.superseded_date) is not date:
            raise PolicyEntryError(
                "LegalityEntry.superseded_date must be a datetime.date or None")

        # --- copy_limit (R22e: non-integer or non-positive → PolicyEntryError) ---
        if self.copy_limit is not None:
            if not isinstance(self.copy_limit, int) or isinstance(self.copy_limit, bool):
                raise PolicyEntryError(
                    f"LegalityEntry.copy_limit must be a positive int "
                    f"(got {type(self.copy_limit).__name__})")
            if self.copy_limit < 1:
                raise PolicyEntryError(
                    f"LegalityEntry.copy_limit must be >= 1 (got {self.copy_limit})")

        # --- formats (R22e: empty tuple = all formats; non-container → error) ---
        formats = coerce_formats(self.applicable_formats, PolicyEntryError)
        object.__setattr__(self, "applicable_formats", formats)

        # --- source (R22e: required; SourceRecord validation in SourceRecord itself) ---
        if not isinstance(self.source, SourceRecord):
            raise PolicyEntryError(
                "LegalityEntry.source must be a SourceRecord")

        # --- derived_from obligation (R22c/Amd-3): non-empty iff derived ---
        if self.source.verification_status == "derived":
            if not self.source.derived_from:
                raise PolicyEntryError(
                    "LegalityEntry: derived record requires non-empty "
                    "derived_from (R22c/Amd-3)")
        else:
            if self.source.derived_from:
                raise PolicyEntryError(
                    "LegalityEntry: derived_from must be empty when status "
                    "is not 'derived' (R22c/Amd-3)")

        # --- transitions (R22e: validate structure) ---
        for t in self.transitions:
            if not isinstance(t, StatusTransition):
                raise PolicyEntryError(
                    f"LegalityEntry.transitions items must be StatusTransition "
                    f"(got {type(t).__name__})")

        # --- review_status (R22e: ill-formed → PolicyEntryError) ---
        if self.review_status is not None and not isinstance(self.review_status, str):
            raise PolicyEntryError(
                "LegalityEntry.review_status must be str or None")

        # --- related_errata (R22e: ill-formed reference → PolicyEntryError) ---
        for eid in self.related_errata:
            if not isinstance(eid, str) or not eid.strip():
                raise PolicyEntryError(
                    "LegalityEntry.related_errata items must be non-empty strings")

        # --- printing_id / set_id (R22e: ill-formed → PolicyEntryError) ---
        if self.printing_id is not None and not isinstance(self.printing_id, str):
            raise PolicyEntryError(
                "LegalityEntry.printing_id must be str or None")
        if self.set_id is not None and not isinstance(self.set_id, str):
            raise PolicyEntryError(
                "LegalityEntry.set_id must be str or None")


# ---------------------------------------------------------------------------
# LegalityList (versioned policy record)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class LegalityList:
    """A versioned legality policy record (R11, R16).

    Groups :class:`LegalityEntry` records under a policy version with an
    optional ``superseded_by`` pointer for historical tracking.

    ``resolve_status`` (R22, §3.2) returns the entry in force for a given
    identity, format and as-of date; returns a **historical** entry for past
    dates.
    """
    version: str
    format: str | None              # None = all formats (policy-level default)
    entries: tuple[LegalityEntry, ...]
    superseded_by: str | None = None  # version ID of the replacing policy
    # Update schedule (R16) — event-level classification of this policy record
    # (one update event).  Optional: ``None`` (absent) keeps pre-existing
    # records valid; the three kinds are ``mid_set`` / ``main_set`` /
    # ``emergency``.
    update_kind: str | None = None             # UPDATE_KINDS or None
    update_announced_on: date | None = None    # event announcement date (R16)
    update_effective_date: date | None = None  # event effective date (R16)

    def __post_init__(self) -> None:
        if not isinstance(self.version, str) or not self.version.strip():
            raise PolicyEntryError("LegalityList.version must be non-empty")
        if self.format is not None and not isinstance(self.format, str):
            raise PolicyEntryError("LegalityList.format must be str or None")
        if not isinstance(self.entries, tuple):
            object.__setattr__(self, "entries", tuple(self.entries))

        # --- Update schedule (R16) — event-level classification ---
        # A bad *kind* is a field-level defect → PolicyEntryError (R22e),
        # reusing an existing D5 type (never a sixth, R22a/Amd-1).
        validate_update_kind(self.update_kind)

        # Event date type checks (R16: field-level → PolicyEntryError).
        if (self.update_announced_on is not None
                and type(self.update_announced_on) is not date):
            raise PolicyEntryError(
                "LegalityList.update_announced_on must be a datetime.date or None")
        if (self.update_effective_date is not None
                and type(self.update_effective_date) is not date):
            raise PolicyEntryError(
                "LegalityList.update_effective_date must be a datetime.date or None")

        # General ordering: an update's effective date must not precede its
        # announcement date (mirrors the entry-level announced_on rule).
        if (self.update_announced_on is not None
                and self.update_effective_date is not None
                and self.update_effective_date < self.update_announced_on):
            raise PolicyEntryError(
                f"LegalityList: update_effective_date {self.update_effective_date} "
                f"is earlier than update_announced_on {self.update_announced_on}")

        # Emergency updates require the Brief §3.4 minimum two-week (14-day)
        # notice period: both dates present, effective >= announced + 14 days.
        if self.update_kind == "emergency":
            if self.update_announced_on is None:
                raise PolicyEntryError(
                    "LegalityList: an 'emergency' update requires "
                    "update_announced_on (R16 / Brief §3.4)")
            if self.update_effective_date is None:
                raise PolicyEntryError(
                    "LegalityList: an 'emergency' update requires "
                    "update_effective_date (R16 / Brief §3.4)")
            notice_days = (self.update_effective_date
                           - self.update_announced_on).days
            if notice_days < EMERGENCY_MIN_NOTICE_DAYS:
                raise PolicyEntryError(
                    f"LegalityList: an 'emergency' update requires at least "
                    f"{EMERGENCY_MIN_NOTICE_DAYS} days notice (Brief §3.4): "
                    f"announced {self.update_announced_on}, effective "
                    f"{self.update_effective_date} — only {notice_days} day(s)")

    def resolve_status(
        self,
        identity: str,
        format: str,
        as_of_date: date,
    ) -> LegalityEntry | None:
        """Return the entry in force for *identity* + *format* on *as_of_date*.

        Resolution rules (R22, Amd-6/Amd-7):
        - An entry is **applicable** when:
          - its identity matches (case-insensitive full_name or card_id);
          - its format is in its ``applicable_formats`` (or entry formats are empty);
          - its ``effective_date <= as_of_date``;
          - its ``superseded_date`` is None or ``> as_of_date``.
        - Among applicable entries, the representative is selected per the
          Amd-15 (R22f) tie-break, identical to the R22b ``LegalityService``:
          (1) latest ``effective_date``; (2) latest ``announced_on``;
          (3) lexicographically smallest ``record_id`` — independent of
          declaration order (effective-date replacement, R22).
        - Returns ``None`` when no entry is applicable.
        """
        as_of = require_evaluation_date(as_of_date)
        fmt = require_format(format)

        applicable: list[LegalityEntry] = []
        for entry in self.entries:
            # Identity match (case-insensitive)
            if entry.identity.lower() != identity.lower():
                continue
            # Format match
            if entry.applicable_formats and fmt not in entry.applicable_formats:
                continue
            # Effective date check
            if entry.effective_date > as_of:
                continue
            # Superseded check
            if entry.superseded_date is not None and as_of >= entry.superseded_date:
                continue
            applicable.append(entry)

        if not applicable:
            return None

        # Amd-15 (R22f) deterministic selection — identical to the R22b
        # LegalityService tie-break: (1) latest effective_date; (2) latest
        # announced_on (None = earliest); (3) lexicographically smallest
        # record_id.  Independent of declaration order.
        def _key(e: LegalityEntry) -> tuple[int, int, str]:
            announced = e.announced_on or date.min
            return (-e.effective_date.toordinal(), -announced.toordinal(), e.record_id)
        return min(applicable, key=_key)


# ---------------------------------------------------------------------------
# Loading helpers
# ---------------------------------------------------------------------------

def load_policy_file(path: str | Path) -> LegalityList:
    """Load a legality policy JSON file into a :class:`LegalityList`.

    Expected JSON structure::

        {
          "version": "...",
          "format": null,
          "superseded_by": null,
          "entries": [
            {
              "record_id": "...",
              "identity": "...",
              "status": "legal",
              "effective_date": "2025-01-01",
              "source": {
                "description": "...",
                "verification_status": "verified",
                "source_url": "...",
                ...
              },
              ...
            }
          ]
        }
    """
    path = Path(path)
    raw = json.loads(path.read_text(encoding="utf-8"))
    return _policy_from_dict(raw)


def _date_or_none(value: Any) -> date | None:
    if value is None:
        return None
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        return date.fromisoformat(value)
    raise PolicyEntryError(
        f"Expected ISO date string or None, got {type(value).__name__}")


def _source_from_dict(d: dict) -> SourceRecord:
    return SourceRecord(
        description=d.get("description", ""),
        source_url=d.get("source_url"),
        source_document=d.get("source_document"),
        verification_status=d.get("verification_status", "unverified"),
        verified_on=_date_or_none(d.get("verified_on")),
        retrieved_on=_date_or_none(d.get("retrieved_on")),
        derived_from=d.get("derived_from"),
    )


def _entry_from_dict(d: dict) -> LegalityEntry:
    transitions = []
    for t in d.get("transitions", []):
        transitions.append(StatusTransition(
            from_status=t["from_status"],
            to_status=t["to_status"],
            effective_date=date.fromisoformat(t["effective_date"]),
            rationale=t.get("rationale"),
        ))
    return LegalityEntry(
        record_id=d["record_id"],
        identity=d["identity"],
        status=d["status"],
        effective_date=date.fromisoformat(d["effective_date"]),
        source=_source_from_dict(d["source"]),
        copy_limit=d.get("copy_limit"),
        applicable_formats=tuple(d.get("applicable_formats", [])),
        printing_id=d.get("printing_id"),
        set_id=d.get("set_id"),
        announced_on=_date_or_none(d.get("announced_on")),
        superseded_date=_date_or_none(d.get("superseded_date")),
        rationale=d.get("rationale"),
        review_status=d.get("review_status"),
        related_errata=tuple(d.get("related_errata", [])),
        transitions=tuple(transitions),
        rotation_set=d.get("rotation_set"),
        rotation_eligible_date=_date_or_none(d.get("rotation_eligible_date")),
    )


def _policy_from_dict(raw: dict) -> LegalityList:
    entries = tuple(_entry_from_dict(e) for e in raw.get("entries", []))
    return LegalityList(
        version=raw["version"],
        format=raw.get("format"),
        entries=entries,
        superseded_by=raw.get("superseded_by"),
        # Update schedule (R16) — optional; absent in pre-existing files → None.
        update_kind=raw.get("update_kind"),
        update_announced_on=_date_or_none(raw.get("update_announced_on")),
        update_effective_date=_date_or_none(raw.get("update_effective_date")),
    )
