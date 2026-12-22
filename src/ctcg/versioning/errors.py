"""Typed error hierarchy for the versioning subsystem (Milestone 2, Stage 2+3).

All versioning failures raise a subclass of :class:`VersioningError`, so callers
can catch the whole family or discriminate on the specific condition. Argument
validation errors (bad dates, formats, card/registry objects) are distinct from
construction-time metadata errors and from resolution-time conflicts.

Stage 3 (R11–R22) adds the five D5 legality error types (R22a/Amd-1), all
subclasses of :class:`VersioningError`.  No sixth error type exists; the
deck-rejection carrier ``DeckRejection`` is a *result value*, not an exception.
"""
from __future__ import annotations

import enum


class VersioningError(Exception):
    """Base class for all versioning-subsystem errors."""


class VersioningArgumentError(VersioningError):
    """A public resolver was called with an invalid argument (not an exact
    ``datetime.date``, an empty format string, a non-Card, a non-registry)."""


class InvalidVerificationStatusError(VersioningError):
    """A verification status value that is not one of the four permitted values
    (verified / unverified / derived / conflicting)."""


class SourceMetadataError(VersioningError):
    """A ``SourceRecord`` failed construction-time metadata validation."""


class TextProvenanceError(VersioningError):
    """Effective-text provenance construction or resolution failed (e.g. a
    clarification whose source is in the ``conflicting`` state)."""


class RulesetResolutionError(VersioningError):
    """No (exactly one) ruleset version is in force for the requested
    format/date — for instance the requested date is before the first window,
    or only an announced-future version exists."""


class RulesetConflictError(RulesetResolutionError):
    """A registry is internally inconsistent: duplicate ruleset identity, or
    overlapping validity windows within the same format."""


class RulesetUnverifiedError(RulesetResolutionError):
    """The selected ruleset version's source is not in the ``verified`` state."""


class RulesetMetadataError(VersioningError):
    """A ``RulesetVersion`` (or registry shape, or ruleset file) failed
    construction-time metadata validation. Independent of the resolution
    branch — a shape/validity defect, not a resolution outcome."""


class ErrataConflictError(VersioningError):
    """Two or more functional errata both apply to the same card, format and
    date, or a functional erratum's source is in the ``conflicting`` state."""


class ErrataMetadataError(VersioningError):
    """An ``ErrataRecord`` or ``ErrataRegistry`` failed construction-time
    metadata validation."""


# ---------------------------------------------------------------------------
# Stage 3 — D5 legality error set (R22a, Amd-1).  Exactly five types; no sixth.
# All subclass VersioningError.  DeckRejection (R22d/Amd-10) is a *result
# value* in ctcg.legality, NOT a subclass here.
# ---------------------------------------------------------------------------


class PolicyConflictError(VersioningError):
    """Two or more applicable policy records disagree on the ruling (status
    and/or copy limit) for the same identity, format and date window
    (R22b step 2; R22f/Amd-12).  Raised **before** verification-status
    filtering, regardless of the records' verification status."""


class _PolicyMissingReason(enum.Enum):
    NO_APPLICABLE_RECORD = "NO_APPLICABLE_RECORD"
    NO_VERIFIED_RECORD = "NO_VERIFIED_RECORD"


#: Machine-readable discriminator carried by :class:`TournamentPolicyMissingError`
#: (R22a/Amd-7).  A public alias so callers can compare by name.
NO_APPLICABLE_RECORD = _PolicyMissingReason.NO_APPLICABLE_RECORD
NO_VERIFIED_RECORD = _PolicyMissingReason.NO_VERIFIED_RECORD


class TournamentPolicyMissingError(VersioningError):
    """A tournament-context resolution found no applicable **verified** record
    after the R22b resolver ordering (R22b step 5).  Carries a machine-readable
    ``reason``:

    - ``NO_APPLICABLE_RECORD`` — no applicable record at all for the identity,
      format and date.
    - ``NO_VERIFIED_RECORD`` — applicable records exist but none is verified.

    The tournament context **never** silently degrades to structural-only (F13).
    """

    def __init__(self, reason: _PolicyMissingReason, message: str = "") -> None:
        self.reason = reason
        super().__init__(message or (
            f"Tournament policy missing: {reason.value}"))


class LegalityStatusError(VersioningError):
    """A legality status value that is not one of the six permitted values
    (legal / banned / restricted / not-yet-legal / not-legal-for-format /
    superseded) (R13, R22a)."""


class HeatOutOfRangeError(VersioningError):
    """An NCMW Heat value outside the strict range {1, 2, 3} (R14, R22a).
    Guards against the 0–5 misreading."""


class PolicyEntryError(VersioningError):
    """A policy entry failed construction-time field-level validation (R22e,
    Amd-11): missing/ill-formed identity, printing/set identifiers, missing
    status *field*, formats, dates, source/reference, copy limit, review
    status, related errata, or historical status transitions.  **Excludes**
    status *value* domain (→ :class:`LegalityStatusError`), Heat range
    (→ :class:`HeatOutOfRangeError`), cross-record contradiction
    (→ :class:`PolicyConflictError`), and resolution-time absence
    (→ :class:`TournamentPolicyMissingError`)."""
