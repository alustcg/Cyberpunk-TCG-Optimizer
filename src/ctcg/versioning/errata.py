"""First-class versioned errata records (R8) and effective-text resolution (R9).

An ``ErrataRecord`` is a dated, source-tracked record about one card. Two kinds
exist:

- ``functional``     — carries a ``corrected_text`` that is a **complete
                       replacement** for the card's ``rules_text`` baseline.
- ``clarification``  — carries a ``clarification`` statement; it is **never**
                       applied to the effective text and is only visible via
                       :func:`get_clarifications`.

Resolution is deterministic and explicit — never a silent pick:

- any applicable functional erratum in the ``conflicting`` state fails
  explicitly (:class:`ErrataConflictError`), even if a verified erratum also
  applies;
- among ``verified`` functional errata, the **latest by effective date** is
  selected; two verified functional errata sharing an effective date is an
  explicit conflict (:class:`ErrataConflictError`);
- ``unverified``/``derived`` functional errata are **never selected and never
  applied**; they remain visible in ``TextProvenance.non_authoritative``.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from .errors import ErrataConflictError, ErrataMetadataError, TextProvenanceError
from .provenance import TextProvenance
from .source import SourceRecord
from .validate import (
    coerce_formats,
    require_card,
    require_evaluation_date,
    require_format,
    require_registry,
)

ERRATA_KINDS: tuple[str, ...] = ("functional", "clarification")


@dataclass(frozen=True)
class ErrataRecord:
    """One versioned erratum about one card (R8)."""
    errata_id: str                          # unique within a registry
    card_full_name: str                     # identity link to a Card.full_name
    kind: str                               # "functional" | "clarification"
    applicable_formats: tuple[str, ...]     # () = all formats
    effective_date: date                    # applies from this date (inclusive)
    corrected_text: str | None = None       # functional: complete replacement text
    clarification: str | None = None        # clarification: the statement itself
    source: SourceRecord | None = None      # required (R30)

    def __post_init__(self) -> None:
        for name, value in (("errata_id", self.errata_id), ("card_full_name", self.card_full_name)):
            if not isinstance(value, str) or not value.strip():
                raise ErrataMetadataError(f"ErrataRecord.{name} must be a non-empty string")

        kind = self.kind
        if not isinstance(kind, str):
            raise ErrataMetadataError(
                f"ErrataRecord.kind must be a string (got {type(kind).__name__})")
        if kind not in ERRATA_KINDS:
            raise ErrataMetadataError(f"ErrataRecord.kind {kind!r} is not one of {ERRATA_KINDS}")

        if type(self.effective_date) is not date:
            raise ErrataMetadataError(
                f"ErrataRecord.effective_date must be a datetime.date "
                f"(got {type(self.effective_date).__name__})")

        formats = coerce_formats(self.applicable_formats, ErrataMetadataError)
        object.__setattr__(self, "applicable_formats", formats)

        if kind == "functional":
            if not isinstance(self.corrected_text, str) or not self.corrected_text.strip():
                raise ErrataMetadataError(
                    "a functional erratum requires a non-empty corrected_text "
                    "(a complete replacement of the card text, not a fragment)")
            if self.clarification is not None:
                raise ErrataMetadataError("a functional erratum must not carry a clarification")
        else:
            if not isinstance(self.clarification, str) or not self.clarification.strip():
                raise ErrataMetadataError(
                    "a clarification erratum requires a non-empty clarification statement")
            if self.corrected_text is not None:
                raise ErrataMetadataError(
                    "a clarification must not carry corrected_text (it is never applied)")

        if not isinstance(self.source, SourceRecord):
            raise ErrataMetadataError(
                f"ErrataRecord.source must be a SourceRecord (got {type(self.source).__name__})")


@dataclass(frozen=True)
class ErrataRegistry:
    """A validated, frozen collection of ``ErrataRecord`` records.

    Construction-time guarantees: element type, tuple storage, unique
    ``errata_id``. Applicability conflicts are resolution-time errors (an
    erratum's window is open-ended, so two functional errata for the same
    card + format can only be detected at query time).
    """
    errata: tuple[ErrataRecord, ...]

    def __post_init__(self) -> None:
        records = self.errata
        if isinstance(records, (str, dict)):
            raise ErrataMetadataError(
                f"ErrataRegistry.errata must be a tuple of ErrataRecord (got {type(records).__name__})")
        if isinstance(records, list):
            records = tuple(records)
        if not isinstance(records, tuple):
            raise ErrataMetadataError(
                f"ErrataRegistry.errata must be a tuple of ErrataRecord (got {type(records).__name__})")
        object.__setattr__(self, "errata", records)
        for rec in records:
            if not isinstance(rec, ErrataRecord):
                raise ErrataMetadataError(
                    f"ErrataRegistry elements must be ErrataRecord (got {type(rec).__name__})")
        seen: set[str] = set()
        for rec in records:
            if rec.errata_id in seen:
                raise ErrataConflictError(f"duplicate errata_id {rec.errata_id!r}")
            seen.add(rec.errata_id)


def _matches(rec: ErrataRecord, card_full_name: str, format: str, as_of: date) -> bool:
    return (
        rec.card_full_name == card_full_name
        and (not rec.applicable_formats or format in rec.applicable_formats)
        and rec.effective_date <= as_of
    )


def _status(rec: ErrataRecord) -> str:
    return rec.source.verification_status


def resolve_erratum(card: object, format: object, as_of: object, registry: object) -> ErrataRecord | None:
    """The applicable **verified** functional erratum for ``card`` in
    ``format`` on ``as_of``, or ``None`` when none applies.

    Fails explicitly (never silently picks) with :class:`ErrataConflictError`
    when an applicable functional erratum's source is in the ``conflicting``
    state (even if a verified erratum also applies), or when two or more
    verified functional errata share an effective date. Among verified
    functional errata on distinct effective dates, the latest applies.
    ``unverified``/``derived`` functional errata are never selected and never
    applied.
    """
    require_card(card)
    require_format(format)
    as_of = require_evaluation_date(as_of)
    require_registry(registry, ErrataRegistry, "registry")
    applicable = [
        rec for rec in registry.errata
        if rec.kind == "functional" and _matches(rec, card.full_name, format, as_of)
    ]
    for rec in applicable:
        if _status(rec) == "conflicting":
            raise ErrataConflictError(
                f"functional erratum {rec.errata_id!r} has a conflicting source; "
                "it fails explicitly rather than being applied")
    verified = [rec for rec in applicable if _status(rec) == "verified"]
    if not verified:
        return None
    by_date: dict[date, list[ErrataRecord]] = {}
    for rec in verified:
        by_date.setdefault(rec.effective_date, []).append(rec)
    for recs in by_date.values():
        if len(recs) > 1:
            ids = ", ".join(sorted(rec.errata_id for rec in recs))
            raise ErrataConflictError(
                f"multiple functional errata with the same effective date apply to "
                f"{card.full_name!r} ({ids}); exactly one must apply — resolve the conflict explicitly")
    return max(verified, key=lambda rec: (rec.effective_date, rec.errata_id))


def effective_text(card: object, format: object, as_of: object, registry: object) -> TextProvenance:
    """Resolve the card's effective text (R9).

    The baseline is always ``card.rules_text`` (the current effective text).
    A **verified** functional erratum replaces it with its complete
    ``corrected_text``. Unverified/derived functional errata are never
    applied; they are visible in ``TextProvenance.non_authoritative``.
    Clarifications and ``printed_text`` (the historical reference) never
    affect the result.
    """
    require_card(card)
    require_format(format)
    as_of = require_evaluation_date(as_of)
    require_registry(registry, ErrataRegistry, "registry")
    baseline = card.rules_text
    if not isinstance(baseline, str) or not baseline.strip():
        raise TextProvenanceError(
            f"effective text for {card.full_name!r} has no non-empty rules_text baseline")
    rec = resolve_erratum(card, format, as_of, registry)
    # Applicable unverified/derived functional errata are never applied but
    # must remain visible, whether or not a verified erratum was applied.
    applicable = [
        candidate for candidate in registry.errata
        if candidate.kind == "functional" and _matches(candidate, card.full_name, format, as_of)
    ]
    non_authoritative = tuple(
        sorted(
            (candidate for candidate in applicable
             if _status(candidate) in ("unverified", "derived")),
            key=lambda candidate: (candidate.effective_date, candidate.errata_id),
        ))
    if rec is None:
        return TextProvenance(
            card_full_name=card.full_name, format=format, as_of=as_of,
            baseline=baseline, text=baseline, applied_erratum=None,
            non_authoritative=non_authoritative)
    return TextProvenance(
        card_full_name=card.full_name, format=format, as_of=as_of,
        baseline=baseline, text=rec.corrected_text, applied_erratum=rec,
        non_authoritative=non_authoritative)


def get_clarifications(card: object, format: object, as_of: object, registry: object) -> tuple[ErrataRecord, ...]:
    """All clarifications for ``card`` applicable in ``format``, in
    deterministic order (effective date, then errata id).

    Unlike effective-text resolution, clarification lookup is **not** date
    bounded: every clarification matching the card and format is returned,
    including ones not yet effective. Clarifications are informational only —
    they are **never** applied to the effective text, and effective-text
    resolution never consults them. A clarification whose source is in the
    ``conflicting`` state fails explicitly with :class:`TextProvenanceError`.
    """
    require_card(card)
    require_format(format)
    require_evaluation_date(as_of)
    require_registry(registry, ErrataRegistry, "registry")
    candidates = [
        rec for rec in registry.errata
        if rec.kind == "clarification"
        and rec.card_full_name == card.full_name
        and (not rec.applicable_formats or format in rec.applicable_formats)
    ]
    for rec in candidates:
        if _status(rec) == "conflicting":
            raise TextProvenanceError(
                f"clarification {rec.errata_id!r} has a conflicting source; "
                "it fails explicitly rather than being presented")
    return tuple(sorted(candidates, key=lambda rec: (rec.effective_date, rec.errata_id)))
