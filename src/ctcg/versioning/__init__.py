"""The versioning subsystem (Milestone 2, Stage 2: R7–R10; Stage 3: R11–R22).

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
- legality policy (R11–R13, R22): :class:`LegalityEntry`,
  :class:`LegalityList`, :class:`StatusTransition`, :data:`LEGALITY_STATUSES`,
  :func:`validate_status`, :func:`load_policy_file`; update schedule (R16):
  :data:`UPDATE_KINDS`, :data:`EMERGENCY_MIN_NOTICE_DAYS`,
  :func:`validate_update_kind`;
- typed errors: everything in :mod:`ctcg.versioning.errors`, including the five
  Stage-3 D5 legality error types (R22a/Amd-1) and the two
  ``TournamentPolicyMissingError`` reason constants (R22a/Amd-7).
"""
from __future__ import annotations

from .errors import (
    ErrataConflictError,
    ErrataMetadataError,
    HeatOutOfRangeError,
    InvalidVerificationStatusError,
    LegalityStatusError,
    NO_APPLICABLE_RECORD,
    NO_VERIFIED_RECORD,
    PolicyConflictError,
    PolicyEntryError,
    RulesetConflictError,
    RulesetMetadataError,
    RulesetResolutionError,
    RulesetUnverifiedError,
    SourceMetadataError,
    TextProvenanceError,
    TournamentPolicyMissingError,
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
from .policy import (
    EMERGENCY_MIN_NOTICE_DAYS,
    LEGALITY_STATUSES,
    LegalityEntry,
    LegalityList,
    StatusTransition,
    UPDATE_KINDS,
    load_policy_file,
    validate_status,
    validate_update_kind,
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
    "EMERGENCY_MIN_NOTICE_DAYS",
    "ERRATA_KINDS",
    "ErrataConflictError",
    "ErrataMetadataError",
    "ErrataRecord",
    "ErrataRegistry",
    "HeatOutOfRangeError",
    "InvalidVerificationStatusError",
    "LEGALITY_STATUSES",
    "LegalityEntry",
    "LegalityList",
    "LegalityStatusError",
    "NO_APPLICABLE_RECORD",
    "NO_VERIFIED_RECORD",
    "PERMITTED_STATUSES",
    "PolicyConflictError",
    "PolicyEntryError",
    "RulesetConflictError",
    "RulesetMetadataError",
    "RulesetRegistry",
    "RulesetResolutionError",
    "RulesetUnverifiedError",
    "RulesetVersion",
    "SourceMetadataError",
    "SourceRecord",
    "StatusTransition",
    "TextProvenance",
    "TextProvenanceError",
    "TournamentPolicyMissingError",
    "UPDATE_KINDS",
    "VersioningArgumentError",
    "VersioningError",
    "coerce_formats",
    "effective_text",
    "get_clarifications",
    "is_repo_relative_path",
    "is_url",
    "load_policy_file",
    "load_ruleset_file",
    "preview_ruleset",
    "require_card",
    "require_evaluation_date",
    "require_format",
    "require_registry",
    "resolve_erratum",
    "resolve_ruleset",
    "validate_status",
    "validate_update_kind",
]
