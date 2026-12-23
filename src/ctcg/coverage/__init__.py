"""The ability-coverage subsystem (Milestone 2, Stage 4: R23–R27).

Public surface (grows as the stage is completed):

- four-state ability-coverage auditor (R23): the canonical state tokens and
  :func:`classify` / :func:`classify_all`, driven by the declarative spec in
  :func:`load_spec`;
- fail-loud execution gate (R24 / F14): :func:`gate`, :class:`GateView`,
  :class:`CoverageContext`;
- report generation and the runtime report loader (the approved 12-field
  envelope): :func:`generate_report`, :func:`load_report`,
  :class:`ReportView`, :class:`ReportError`,
  :func:`canonical_envelope_sha256`, and the envelope constants
  (:data:`SCHEMA_VERSION`, :data:`ENVELOPE_FIELDS`, :data:`PLAN_PATH`,
  :data:`SPEC_PATH`, :data:`LAST_RUN_XML_PATH`, :data:`PROVENANCE_PATHS`,
  :data:`TARGET_CARDS`, :data:`EVIDENCE_MODEL`);
- the Git working-tree dirtiness parser that evidences a clean tree in the
  report envelope.
"""
from __future__ import annotations

__all__ = [
    "ALLOWED_TRANSIENT",
    "AbilityNotImplementedError",
    "AbilitySpec",
    "AbilityState",
    "BehaviourOutcome",
    "BehaviourSpec",
    "CoverageContext",
    "DirtyEntry",
    "ENVELOPE_FIELDS",
    "EVIDENCE_MODEL",
    "GateView",
    "GitStatusError",
    "GIT_STATUS_CMD",
    "INCOMPLETE",
    "LAST_RUN_XML_PATH",
    "PASSED",
    "PLAN_PATH",
    "PROVENANCE_PATHS",
    "SCHEMA_VERSION",
    "SPEC_PATH",
    "STUB",
    "TARGET_CARDS",
    "TWO_PATH_CODES",
    "UNREGISTERED",
    "VALID_CODES",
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
]

from .ability_coverage import (
    ALLOWED_TRANSIENT,
    AbilityNotImplementedError,
    AbilitySpec,
    AbilityState,
    BehaviourOutcome,
    BehaviourSpec,
    CoverageContext,
    DirtyEntry,
    ENVELOPE_FIELDS,
    EVIDENCE_MODEL,
    GateView,
    GitStatusError,
    GIT_STATUS_CMD,
    INCOMPLETE,
    LAST_RUN_XML_PATH,
    PASSED,
    PLAN_PATH,
    PROVENANCE_PATHS,
    SCHEMA_VERSION,
    SPEC_PATH,
    STUB,
    TARGET_CARDS,
    TWO_PATH_CODES,
    UNREGISTERED,
    VALID_CODES,
    VERIFIED,
    ReportError,
    ReportView,
    capture_git_dirty,
    canonical_envelope_sha256,
    classify,
    classify_all,
    effective_dirty,
    generate_report,
    gate,
    is_tree_clean,
    load_report,
    load_spec,
    parse_porcelain_v1,
    serialize_dirty,
)
