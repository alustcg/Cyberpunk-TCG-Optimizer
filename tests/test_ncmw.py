"""NCMW model tests (Milestone 2, Stage 3; R14–R17, R22e).

Tests numbered T1xx.  Covers the NCMW legality model: the strict Heat domain
{1,2,3} (not the 0–5 misreading), the legal/banned/restricted status subset,
the frozen :class:`NcmwEntry` dataclass, ``heat_history`` / rationale / source
preservation, the announced-review vs. confirmed-change distinction, and the
exact error type per failure class (R22e).
"""
from __future__ import annotations

from dataclasses import FrozenInstanceError, fields
from datetime import date

import pytest

from ctcg.legality import HEAT_DOMAIN, NcmwEntry, validate_heat, validate_ncmw_status
from ctcg.legality.ncmw import HeatChange
from ctcg.versioning.errors import (
    HeatOutOfRangeError,
    LegalityStatusError,
    PolicyEntryError,
    VersioningError,
)
from ctcg.versioning.source import SourceRecord

EFFECTIVE = date(2026, 1, 15)


# ---------------------------------------------------------------------------
# Builders
# ---------------------------------------------------------------------------

def src(verification_status: str = "verified") -> SourceRecord:
    """A well-formed SourceRecord citing the in-repo synthetic policy (R30)."""
    return SourceRecord(
        description="NCMW model test source (synthetic_policy.json)",
        source_document="data/policy/synthetic_policy.json",
        verification_status=verification_status,
        verified_on=date(2026, 1, 1) if verification_status == "verified" else None,
        derived_from=None,
    )


def ncmw(**kw) -> NcmwEntry:
    base = dict(
        record_id="NCMW-0001",
        identity="Chrome Fang",
        current_heat=2,
        status="legal",
        effective_date=EFFECTIVE,
        source=src(),
    )
    base.update(kw)
    return NcmwEntry(**base)


# ---------------------------------------------------------------------------
# T101 — Heat domain (R14, R22a/Amd-1): accept 1/2/3, reject 0 and 4
# ---------------------------------------------------------------------------

def test_T101_heat_domain_is_exactly_one_two_three():
    # The domain constant is the strict {1, 2, 3} — not the 0–5 misreading.
    assert HEAT_DOMAIN == frozenset({1, 2, 3})
    # All three in-domain values are accepted and returned unchanged.
    for h in (1, 2, 3):
        assert validate_heat(h) == h
    # 0 and 4 (and any other out-of-domain value) are rejected with the typed
    # error — HeatOutOfRangeError, a D5 error (R22a), never PolicyEntryError.
    for bad in (0, 4, -1, 5, 100):
        with pytest.raises(HeatOutOfRangeError):
            validate_heat(bad)
    # A non-int (including bools, which would otherwise pass an isinstance check)
    # is rejected with the same typed error, not PolicyEntryError (R22e).
    for bad in (True, False, "2", 2.0, None):
        with pytest.raises(HeatOutOfRangeError):
            validate_heat(bad)


# ---------------------------------------------------------------------------
# T102 — NCMW status subset (R14): legal/banned/restricted, nothing else
# ---------------------------------------------------------------------------

def test_T102_ncmw_status_subset_is_legal_banned_restricted():
    # The subset is accepted and returned unchanged.
    for s in ("legal", "banned", "restricted"):
        assert validate_ncmw_status(s) == s
    # Values outside the subset — including valid R13 six-domain statuses that
    # are *not* part of the NCMW subset — are LegalityStatusError (a status
    # value failure is always this, never PolicyEntryError — R22e).
    for bad in ("legendary", "not-yet-legal", "not-legal-for-format", "superseded",
                "", "Legal", None, 1, ("legal",)):
        with pytest.raises(LegalityStatusError):
            validate_ncmw_status(bad)


# ---------------------------------------------------------------------------
# T103 — NcmwEntry is a frozen dataclass; Heat is metadata, never a ruling
# ---------------------------------------------------------------------------

def test_T103_ncmw_entry_is_frozen_and_heat_is_confidence_metadata_only():
    e = ncmw()
    # Frozen dataclass: any mutation raises (R14 data model).
    with pytest.raises(FrozenInstanceError):
        e.current_heat = 1
    with pytest.raises(FrozenInstanceError):
        e.status = "banned"
    # Field order per the R14 model: identity fields first, Heat as the first
    # confidence-metadata field, ruling fields after.
    names = [f.name for f in fields(NcmwEntry)]
    assert names[:6] == ["record_id", "identity", "current_heat", "status",
                         "effective_date", "source"]
    assert "announced_review" in names and "return_expectation" in names
    assert "heat_history" in names
    # Heat is confidence/review metadata only (R14): 1 and 3 build fine with the
    # *same* ruling — the Heat value never changes the status.
    assert ncmw(current_heat=1).status == ncmw(current_heat=3).status == "legal"
    # Heat history is a tuple of HeatChange (immutable value type).
    hist = (HeatChange(date(2025, 11, 1), 3, 2, rationale="reviewed"),)
    assert ncmw(heat_history=hist).heat_history == hist
    assert isinstance(ncmw().heat_history, tuple)


# ---------------------------------------------------------------------------
# T104 — R22e exact error types for NcmwEntry entry failures
# ---------------------------------------------------------------------------

def test_T104_ncmw_entry_field_failures_are_policy_entry_error():
    # Missing / ill-formed identity → PolicyEntryError.
    for kw in (dict(record_id=""), dict(record_id=None), dict(identity=""), dict(identity=None)):
        with pytest.raises(PolicyEntryError):
            ncmw(**kw)
    # Missing status **field** → PolicyEntryError (distinct from a value failure).
    with pytest.raises(PolicyEntryError):
        ncmw(status=None)
    # Status **value** outside the NCMW subset → LegalityStatusError (R22e).
    with pytest.raises(LegalityStatusError):
        ncmw(status="legendary")
    # Ill-formed effective_date → PolicyEntryError.
    with pytest.raises(PolicyEntryError):
        ncmw(effective_date="2026-01-15")
    with pytest.raises(PolicyEntryError):
        ncmw(effective_date=None)
    # announcement_date must be a date or None.
    with pytest.raises(PolicyEntryError):
        ncmw(announcement_date="soon")
    # Effective before announcement is a malformed entry.
    with pytest.raises(PolicyEntryError):
        ncmw(effective_date=date(2026, 1, 1), announcement_date=date(2026, 2, 1))
    # copy_limit: non-int (bools included) / non-positive → PolicyEntryError.
    for bad in (0, -2, True, "3", 1.5, None if False else "x"):
        with pytest.raises(PolicyEntryError):
            ncmw(copy_limit=bad)
    # A positive int copy limit is accepted.
    assert ncmw(copy_limit=1).copy_limit == 1
    # source must be a SourceRecord.
    with pytest.raises(PolicyEntryError):
        ncmw(source="synthetic_policy.json")


# ---------------------------------------------------------------------------
# T105 — HeatChange: dated, in-domain endpoints, nullable rationale
# ---------------------------------------------------------------------------

def test_T105_heat_change_endpoints_are_in_domain_and_dated():
    # In-domain endpoints are accepted; rationale is nullable.
    c = HeatChange(date(2025, 12, 1), 3, 1)
    assert c.date == date(2025, 12, 1) and c.from_heat == 3 and c.to_heat == 1
    assert HeatChange(date(2025, 12, 1), 1, 2, rationale="stepped down").rationale == "stepped down"
    # 0 or 4 (any out-of-domain endpoint) → HeatOutOfRangeError (R22a).
    for bad in ((0, 1), (1, 0), (2, 4), (4, 3), (-1, 2)):
        with pytest.raises(HeatOutOfRangeError):
            HeatChange(date(2025, 12, 1), bad[0], bad[1])
    # A non-int endpoint (bool) is rejected too.
    with pytest.raises(HeatOutOfRangeError):
        HeatChange(date(2025, 12, 1), True, 2)
    # The date must be a real datetime.date.
    with pytest.raises(PolicyEntryError):
        HeatChange("2025-12-01", 3, 2)
    with pytest.raises(PolicyEntryError):
        HeatChange(None, 3, 2)


# ---------------------------------------------------------------------------
# T106 — heat_history + rationale + source preserved; rationale never invented
# ---------------------------------------------------------------------------

def test_T106_heat_history_and_rationale_and_source_are_preserved_never_invented():
    h1 = HeatChange(date(2025, 10, 1), 3, 2, rationale="published review")
    h2 = HeatChange(date(2025, 11, 1), 2, 1, rationale=None)
    s = src()
    e = ncmw(
        source=s,
        heat_history=(h1, h2),
        publisher_rationale=None,          # the publisher stated no rationale
        optimizer_assessment="optimizer analysis, clearly labelled as such",
    )
    # Preserved exactly (frozen values, order kept).
    assert e.heat_history == (h1, h2)
    assert e.heat_history[0].rationale == "published review"
    assert e.heat_history[1].rationale is None
    assert e.source is s
    # Brief §3.3: when the publisher gives no rationale, the optimizer's own
    # analysis lives in the *distinct* optimizer_assessment field.  Both being
    # absent is also fine (no rationale at all) — nothing is ever invented.
    assert e.publisher_rationale is None
    assert e.optimizer_assessment.startswith("optimizer analysis")
    assert ncmw().publisher_rationale is None and ncmw().optimizer_assessment is None
    # A non-str rationale/assessment is a PolicyEntryError.
    with pytest.raises(PolicyEntryError):
        ncmw(publisher_rationale=123)
    with pytest.raises(PolicyEntryError):
        ncmw(optimizer_assessment=123)


# ---------------------------------------------------------------------------
# T107 — announced review expectation vs. confirmed change (R14/R16)
# ---------------------------------------------------------------------------

def test_T107_announced_review_is_distinct_from_a_confirmed_change():
    # A card under an *announced* review: the confirmed status stands until the
    # change is confirmed.  The announcement is metadata — it never mutates the
    # ruling and is never presented as a guaranteed return.
    e = ncmw(
        status="banned",
        current_heat=1,
        announced_review=True,
        return_expectation="expected to return to legal",  # informational, not a guarantee
        review_status="in review",
        review_dates=(date(2026, 2, 1),),
        review_outcomes=("re-queued",),
    )
    assert e.status == "banned"                 # the confirmed ruling is unchanged
    assert e.announced_review is True
    assert e.return_expectation == "expected to return to legal"
    assert e.review_status == "in review"
    assert e.review_dates == (date(2026, 2, 1),)
    assert e.review_outcomes == ("re-queued",)
    # The confirmed change is recorded in heat_history (a dated HeatChange),
    # never conflated with the announcement.
    e2 = ncmw(
        current_heat=2,
        heat_history=(HeatChange(date(2026, 3, 1), 1, 2, rationale="confirmed return"),),
    )
    assert e2.current_heat == 2
    assert e2.heat_history[0].to_heat == 2
    assert e2.announced_review is False          # no announcement implied
    # Malformed review metadata is a PolicyEntryError.
    with pytest.raises(PolicyEntryError):
        ncmw(review_dates=("2026-02-01",))
    with pytest.raises(PolicyEntryError):
        ncmw(review_outcomes=("",))
    with pytest.raises(PolicyEntryError):
        ncmw(review_status=42)


# ---------------------------------------------------------------------------
# T108 — format-specific applicability (R17); empty tuple = all formats
# ---------------------------------------------------------------------------

def test_T108_ncmw_entry_supports_format_specific_applicability():
    # () means "all formats" (the default, R17).
    assert ncmw().applicable_formats == ()
    # A format-specific entry is accepted and the format list is preserved.
    e = ncmw(applicable_formats=("bo3", "casual"))
    assert e.applicable_formats == ("bo3", "casual")
    # A single format also coerces to the tuple form.
    assert ncmw(applicable_formats=("bo1",)).applicable_formats == ("bo1",)
    # A bare string is a classic mistake: rejected rather than silently split.
    with pytest.raises(PolicyEntryError):
        ncmw(applicable_formats="bo1")
    # Empty string items are not valid formats.
    with pytest.raises(PolicyEntryError):
        ncmw(applicable_formats=("",))


# ---------------------------------------------------------------------------
# T109 — D5 error set: NCMW failures map onto the five D5 errors, no sixth
# ---------------------------------------------------------------------------

def test_T109_ncmw_failures_use_the_d5_error_set_not_a_sixth():
    # The typed NCMW errors are D5 members: both subclass VersioningError.
    assert issubclass(HeatOutOfRangeError, VersioningError)
    assert issubclass(LegalityStatusError, VersioningError)
    assert issubclass(PolicyEntryError, VersioningError)
    # And they are the *expected* exact types, not a generic VersioningError
    # or a newly invented subclass.
    with pytest.raises(HeatOutOfRangeError):
        ncmw(current_heat=4)
    with pytest.raises(LegalityStatusError):
        ncmw(status="superseded")
    with pytest.raises(PolicyEntryError):
        ncmw(record_id="")


# ---------------------------------------------------------------------------
# T110–T111 — F7: strict exact-type validation of announced_review (bool)
# and return_expectation (str | None)
# ---------------------------------------------------------------------------

def test_T110_announced_review_must_be_exact_bool():
    # F7: announced_review is a strict bool — values that would slip through
    # an isinstance check (int, str, None) are rejected with PolicyEntryError.
    for good in (True, False):
        assert ncmw(announced_review=good).announced_review is good
    for bad in (1, 0, "yes", "True", None, [True]):
        with pytest.raises(PolicyEntryError):
            ncmw(announced_review=bad)


def test_T111_return_expectation_must_be_str_or_none():
    # F7: return_expectation is a strict str or None — ints/bools/lists are
    # rejected with PolicyEntryError (exact type, not isinstance).
    assert ncmw(return_expectation=None).return_expectation is None
    assert ncmw(return_expectation="expected to return to legal") \
        .return_expectation == "expected to return to legal"
    for bad in (42, True, False, ["legal"], date(2026, 1, 15)):
        with pytest.raises(PolicyEntryError):
            ncmw(return_expectation=bad)
