"""Typed error hierarchy for the versioning subsystem (Milestone 2, Stage 2).

All versioning failures raise a subclass of :class:`VersioningError`, so callers
can catch the whole family or discriminate on the specific condition. Argument
validation errors (bad dates, formats, card/registry objects) are distinct from
construction-time metadata errors and from resolution-time conflicts.
"""
from __future__ import annotations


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
