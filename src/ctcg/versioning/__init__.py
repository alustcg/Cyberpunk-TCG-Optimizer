"""The versioning subsystem (Milestone 2, Stage 2: R7–R10).

Public surface:

- card identity (R7): the ``Card`` extension lives in :mod:`ctcg.cards.models`
  (``set_id`` / ``printed_text`` / ``printing_key`` / ``printing_id`` with
  paired ``*_source`` provenance, plus ``PRINTING_KEY_DERIVATION``);
- source records (R30): :class:`SourceRecord`, :data:`PERMITTED_STATUSES`;
- rulesets (R10): :class:`RulesetVersion`, :class:`RulesetRegistry`,
  :func:`resolve_ruleset`, :func:`preview_ruleset`, :func:`load_ruleset_file`;
- errata (R8): :class:`ErrataRecord`, :class:`ErrataRegistry`,
  :func:`resolve_erratum`;
- effective text (R9): :func:`effective_text`, :func:`get_clarifications`,
  :class:`TextProvenance`;
- typed errors: everything in :mod:`ctcg.versioning.errors`.
"""
from __future__ import annotations

from .errors import (
    ErrataConflictError,
    ErrataMetadataError,
    InvalidVerificationStatusError,
    RulesetConflictError,
    RulesetMetadataError,
    RulesetResolutionError,
    RulesetUnverifiedError,
    SourceMetadataError,
    TextProvenanceError,
    VersioningArgumentError,
    VersioningError,
)
from .errata import (
    ERRATA_KINDS,
    ErrataRecord,
    ErrataRegistry,
    effective_text,
    get_clarifications,
    resolve_erratum,
)
from .provenance import TextProvenance
from .ruleset import (
    RulesetRegistry,
    RulesetVersion,
    load_ruleset_file,
    preview_ruleset,
    resolve_ruleset,
)
from .source import PERMITTED_STATUSES, SourceRecord
from .validate import (
    coerce_formats,
    is_repo_relative_path,
    is_url,
    require_card,
    require_evaluation_date,
    require_format,
    require_registry,
)

__all__ = [
    "ERRATA_KINDS",
    "ErrataConflictError",
    "ErrataMetadataError",
    "ErrataRecord",
    "ErrataRegistry",
    "InvalidVerificationStatusError",
    "PERMITTED_STATUSES",
    "RulesetConflictError",
    "RulesetMetadataError",
    "RulesetRegistry",
    "RulesetResolutionError",
    "RulesetUnverifiedError",
    "RulesetVersion",
    "SourceMetadataError",
    "SourceRecord",
    "TextProvenance",
    "TextProvenanceError",
    "VersioningArgumentError",
    "VersioningError",
    "coerce_formats",
    "effective_text",
    "get_clarifications",
    "is_repo_relative_path",
    "is_url",
    "load_ruleset_file",
    "preview_ruleset",
    "require_card",
    "require_evaluation_date",
    "require_format",
    "require_registry",
    "resolve_erratum",
    "resolve_ruleset",
]
