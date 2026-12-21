"""Shared source-record type (R30) for every versioned record.

One canonical ``SourceRecord`` type is carried by ``RulesetVersion``,
``ErrataRecord`` and (later) legality/NCMW records, so "where did this come
from, and how confident are we" has exactly one representation.

Verification status is the single authoritative confidence signal and has
exactly four permitted values:

- ``verified``    — checked against a real, cited source (URL or in-repo document).
- ``unverified``  — recorded but not checked against a source; never silently
                    authoritative.
- ``derived``     — computed from other in-repo data (must state
                    ``derived_from``).
- ``conflicting`` — sources disagree; the record fails explicitly wherever it
                    would be applied.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from .errors import InvalidVerificationStatusError, SourceMetadataError
from .validate import is_repo_relative_path, is_url

PERMITTED_STATUSES: tuple[str, ...] = ("verified", "unverified", "derived", "conflicting")


@dataclass(frozen=True)
class SourceRecord:
    """Provenance and verification state for one versioned record."""
    description: str                      # what this source is; non-empty
    source_url: str | None = None         # external URL (syntax-checked, not fetched)
    source_document: str | None = None    # repo-relative POSIX path of an in-repo document
    verification_status: str = "unverified"
    verified_on: date | None = None       # date-only
    retrieved_on: date | None = None      # date-only
    derived_from: str | None = None       # non-empty iff status is "derived"

    def __post_init__(self) -> None:
        # Status is type-checked before membership.
        status = self.verification_status
        if not isinstance(status, str):
            raise InvalidVerificationStatusError(
                f"SourceRecord.verification_status must be a string (got {type(status).__name__})")
        if status not in PERMITTED_STATUSES:
            raise InvalidVerificationStatusError(
                f"SourceRecord.verification_status {status!r} is not one of {PERMITTED_STATUSES}")

        if not isinstance(self.description, str) or not self.description.strip():
            raise SourceMetadataError("SourceRecord.description must be a non-empty string")

        for name, value in (("verified_on", self.verified_on), ("retrieved_on", self.retrieved_on)):
            if value is not None and type(value) is not date:
                raise SourceMetadataError(
                    f"SourceRecord.{name} must be a datetime.date (got {type(value).__name__})")

        if self.source_url is not None and not is_url(self.source_url):
            raise SourceMetadataError(
                f"SourceRecord.source_url {self.source_url!r} is not a syntactically valid http(s) URL")

        if self.source_document is not None:
            if not isinstance(self.source_document, str) or not self.source_document.strip():
                raise SourceMetadataError("SourceRecord.source_document must be a non-empty string")
            if not is_repo_relative_path(self.source_document):
                raise SourceMetadataError(
                    f"SourceRecord.source_document {self.source_document!r} must be a "
                    "repo-relative POSIX path (no absolute, Windows, or '.'/'..' traversal paths)")

        # Type-checked before any string method is called on it, so a
        # wrong-type derived_from is a typed metadata error, never an
        # AttributeError.
        if self.derived_from is not None:
            if not isinstance(self.derived_from, str) or not self.derived_from.strip():
                raise SourceMetadataError(
                    "SourceRecord.derived_from must be a non-empty string when provided")

        if status == "verified":
            if self.source_url is None and self.source_document is None:
                raise SourceMetadataError(
                    "a verified SourceRecord must cite a source_url or source_document")
        if status == "derived":
            if self.derived_from is None:
                raise SourceMetadataError(
                    "a derived SourceRecord must state a non-empty derived_from")
        elif self.derived_from is not None:
            # derived_from is non-empty iff derived.
            raise SourceMetadataError(
                f"SourceRecord.derived_from is only permitted when status is 'derived' (got {status!r})")
