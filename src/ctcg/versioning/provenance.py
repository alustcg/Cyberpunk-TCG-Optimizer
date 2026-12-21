"""Effective-text provenance (R9).

``TextProvenance`` is the result of resolving a card's effective text: the
text that applies, the baseline it came from, which (verified) functional
erratum — if any — was applied, and which non-authoritative (unverified /
derived) functional errata were seen but deliberately not applied.

Invariant rules enforced at construction:

- ``text`` and ``baseline`` are non-empty strings;
- ``applied_erratum``, when present, must be a **verified functional**
  erratum about the **same card**, applicable in the **same format**,
  effective on or before the **evaluation date**, and ``text`` must be
  exactly its complete ``corrected_text``;
- ``non_authoritative`` must be a tuple holding only records whose source
  status is ``unverified`` or ``derived`` (never ``verified``, never
  ``conflicting`` — conflicting fails explicitly in the resolvers), and each
  must likewise be a functional erratum for the same card, format, and
  evaluation date.

Records are checked structurally (no import of :mod:`ctcg.versioning.errata`,
which imports this module), so this module stays import-safe in either
direction.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import TYPE_CHECKING

from .errors import TextProvenanceError

if TYPE_CHECKING:  # pragma: no cover - annotation only
    from .errata import ErrataRecord

_NON_AUTHORITATIVE_STATUSES: tuple[str, ...] = ("unverified", "derived")


def _record_status(rec: object) -> object:
    source = getattr(rec, "source", None)
    return getattr(source, "verification_status", None)


def _require_matching_record(rec: object, card_full_name: str, format: str,
                             as_of: date, label: str) -> None:
    """The record must be a functional erratum for the same card, applicable
    in the same format, and effective on or before the evaluation date.

    Checked structurally (no :class:`ErrataRecord` import) so this module
    stays import-safe in either direction.
    """
    if getattr(rec, "kind", None) != "functional":
        raise TextProvenanceError(
            f"TextProvenance.{label} must hold functional errata "
            f"(found kind {getattr(rec, 'kind', None)!r})")
    rec_card = getattr(rec, "card_full_name", None)
    if rec_card != card_full_name:
        raise TextProvenanceError(
            f"TextProvenance.{label} must hold errata for the same card "
            f"(found {rec_card!r}, expected {card_full_name!r})")
    rec_formats = getattr(rec, "applicable_formats", None)
    if rec_formats and format not in rec_formats:
        raise TextProvenanceError(
            f"TextProvenance.{label} must hold errata applicable in {format!r} "
            f"(found applicable_formats {rec_formats!r})")
    rec_effective = getattr(rec, "effective_date", None)
    if not isinstance(rec_effective, date) or rec_effective > as_of:
        raise TextProvenanceError(
            f"TextProvenance.{label} must hold errata effective on or before {as_of} "
            f"(found effective_date {rec_effective!r})")


@dataclass(frozen=True)
class TextProvenance:
    """Provenance-annotated result of an :func:`~ctcg.versioning.errata.effective_text` call."""
    card_full_name: str
    format: str
    as_of: date
    baseline: str                                # the card's rules_text at resolution time
    text: str                                    # the effective text (baseline or corrected)
    applied_erratum: "ErrataRecord | None" = None      # the verified functional erratum, if any
    non_authoritative: "tuple[ErrataRecord, ...]" = ()  # seen but never applied

    def __post_init__(self) -> None:
        if not isinstance(self.card_full_name, str) or not self.card_full_name.strip():
            raise TextProvenanceError("TextProvenance.card_full_name must be a non-empty string")
        if not isinstance(self.format, str) or not self.format.strip():
            raise TextProvenanceError("TextProvenance.format must be a non-empty string")
        if type(self.as_of) is not date:
            raise TextProvenanceError(
                f"TextProvenance.as_of must be a datetime.date (got {type(self.as_of).__name__})")
        for name in ("baseline", "text"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise TextProvenanceError(f"TextProvenance.{name} must be a non-empty string")

        non_authoritative = self.non_authoritative
        if isinstance(non_authoritative, list):
            non_authoritative = tuple(non_authoritative)
        if not isinstance(non_authoritative, tuple):
            raise TextProvenanceError(
                "TextProvenance.non_authoritative must be a tuple "
                f"(got {type(non_authoritative).__name__})")
        object.__setattr__(self, "non_authoritative", non_authoritative)
        for rec in non_authoritative:
            if _record_status(rec) not in _NON_AUTHORITATIVE_STATUSES:
                raise TextProvenanceError(
                    f"TextProvenance.non_authoritative may only hold unverified/derived errata "
                    f"(found status {_record_status(rec)!r})")
            _require_matching_record(
                rec, self.card_full_name, self.format, self.as_of, "non_authoritative")

        if self.applied_erratum is not None:
            rec = self.applied_erratum
            if _record_status(rec) != "verified":
                raise TextProvenanceError(
                    f"TextProvenance.applied_erratum must be a verified erratum "
                    f"(found status {_record_status(rec)!r})")
            if getattr(rec, "corrected_text", None) != self.text:
                raise TextProvenanceError(
                    "TextProvenance.text must be exactly the applied erratum's complete corrected_text")
            _require_matching_record(
                rec, self.card_full_name, self.format, self.as_of, "applied_erratum")
