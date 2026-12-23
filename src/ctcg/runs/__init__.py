"""Run identity and run records (Milestone 2, Stage 5: R28/R29).

Every optimiser run is stamped with a complete, resolvable identity
(:class:`RunContext`) resolved exactly once at ``run()`` start, and a run
record is written on success and on failure.  Records from different versioned
identities are never silently compared (``compare_run_records`` raises).
"""
from .record import (
    SCHEMA_VERSION,
    RunContext,
    RunRecordError,
    RunRecordMismatchError,
    RunRecordValidationError,
    RunStampMismatchError,
    build_run_record,
    canonical_hash,
    check_run_stamp,
    compare_run_records,
    resolve_run_context,
    validate_run_record,
)

__all__ = [
    "SCHEMA_VERSION",
    "RunContext",
    "RunRecordError",
    "RunRecordMismatchError",
    "RunRecordValidationError",
    "RunStampMismatchError",
    "build_run_record",
    "canonical_hash",
    "check_run_stamp",
    "compare_run_records",
    "resolve_run_context",
    "validate_run_record",
]
