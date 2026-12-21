"""Test matrix for Milestone 2, Stage 2 (R7–R10: card identity, printing,
ruleset versioning, errata, effective-text resolution).

Tests numbered exactly T001–T158 and T201–T228 (T2xx = the Card-identity /
loader integration block plus the corrective-spec regressions Q2–Q7). No
existing assertion is weakened; every test is a fresh, independent check of
the versioning subsystem or the R7 identity fields.
"""
from __future__ import annotations

import dataclasses
import json
from dataclasses import FrozenInstanceError
from datetime import date, datetime
from pathlib import Path

import pytest

from ctcg.cards.loader import slugify as loader_slugify
from ctcg.cards.models import (
    PRINTING_KEY_DERIVATION,
    Card,
    CardType,
    Colour,
    slugify,
)
from ctcg.versioning import (
    ERRATA_KINDS,
    PERMITTED_STATUSES,
    ErrataConflictError,
    ErrataMetadataError,
    ErrataRecord,
    ErrataRegistry,
    InvalidVerificationStatusError,
    RulesetConflictError,
    RulesetMetadataError,
    RulesetRegistry,
    RulesetResolutionError,
    RulesetUnverifiedError,
    RulesetVersion,
    SourceMetadataError,
    SourceRecord,
    TextProvenance,
    TextProvenanceError,
    VersioningArgumentError,
    VersioningError,
    coerce_formats,
    effective_text,
    get_clarifications,
    is_url,
    load_ruleset_file,
    preview_ruleset,
    require_card,
    require_evaluation_date,
    require_format,
    require_registry,
    resolve_erratum,
    resolve_ruleset,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
FIXTURE_FILE = REPO_ROOT / "data" / "rulesets" / "ruleset_versions.json"
TODAY = date(2026, 12, 21)


# --------------------------------------------------------------------------
# Fixtures / builders
# --------------------------------------------------------------------------

def mk_card(full_name: str = "Rachael - A Song for a Stranger",
            rules_text: str = "base rules text") -> Card:
    name, _, subtitle = full_name.partition(" - ")
    return Card(
        card_id=slugify(full_name),
        full_name=full_name,
        name=name,
        subtitle=subtitle,
        card_type=CardType.UNIT,
        image_id="img",
        image_file="img.png",
        cost=1,
        ram_value=1,
        ram_colour=Colour.RED,
        power=1,
        traits=(),
        keywords=(),
        rules_text=rules_text,
    )


def src(status: str, **kw) -> SourceRecord:
    base = {"description": f"source record ({status})"}
    base.update(kw)
    if status == "verified" and "source_url" not in base and "source_document" not in base:
        base["source_url"] = "https://example.com/errata"
    if status == "derived" and not base.get("derived_from"):
        base["derived_from"] = "full_name"
    base["verification_status"] = status
    return SourceRecord(**base)


def mk_ruleset(ruleset_id: str = "rs-1", version: str = "1",
               formats: tuple[str, ...] = (),
               effective: date = date(2026, 1, 1),
               expiry: date | None = None,
               announced: date | None = None,
               status: str = "verified",
               notes: str | None = None) -> RulesetVersion:
    return RulesetVersion(
        ruleset_id=ruleset_id,
        version=version,
        effective_date=effective,
        source=src(status),
        applicable_formats=formats,
        expiry_date=expiry,
        announced_on=announced,
        notes=notes,
    )


def mk_registry(*versions: RulesetVersion) -> RulesetRegistry:
    return RulesetRegistry(versions)


def mk_erratum(errata_id: str = "e1",
               kind: str = "functional",
               full_name: str = "Rachael - A Song for a Stranger",
               formats: tuple[str, ...] = (),
               effective: date = date(2026, 1, 1),
               corrected: str | None = "THE CORRECTED TEXT",
               clarification: str | None = None,
               status: str = "verified") -> ErrataRecord:
    if kind == "clarification":
        corrected, clarification = None, (clarification or "It works this way.")
    else:
        clarification = None
    return ErrataRecord(
        errata_id=errata_id,
        card_full_name=full_name,
        kind=kind,
        applicable_formats=formats,
        effective_date=effective,
        corrected_text=corrected,
        clarification=clarification,
        source=src(status),
    )


def mk_errata_registry(*records: ErrataRecord) -> ErrataRegistry:
    return ErrataRegistry(records)


# --------------------------------------------------------------------------
# A. Error hierarchy (T001–T008)
# --------------------------------------------------------------------------

ALL_ERRORS = [
    VersioningArgumentError,
    InvalidVerificationStatusError,
    SourceMetadataError,
    TextProvenanceError,
    RulesetResolutionError,
    RulesetConflictError,
    RulesetUnverifiedError,
    RulesetMetadataError,
    ErrataConflictError,
    ErrataMetadataError,
]


def test_T001_all_errors_subclass_versioning_error():
    for cls in ALL_ERRORS:
        assert issubclass(cls, VersioningError), cls.__name__


def test_T002_all_errors_subclass_exception():
    for cls in ALL_ERRORS:
        assert issubclass(cls, Exception), cls.__name__


def test_T003_ruleset_specifics_subclass_ruleset_resolution_error():
    assert issubclass(RulesetConflictError, RulesetResolutionError)
    assert issubclass(RulesetUnverifiedError, RulesetResolutionError)


def test_T004_error_branches_are_independent():
    assert not issubclass(VersioningArgumentError, RulesetResolutionError)
    assert not issubclass(ErrataConflictError, RulesetResolutionError)
    assert not issubclass(ErrataConflictError, ErrataMetadataError)
    assert not issubclass(TextProvenanceError, RulesetResolutionError)
    assert not issubclass(SourceMetadataError, RulesetResolutionError)
    assert not issubclass(RulesetMetadataError, RulesetResolutionError)


def test_T005_invalid_status_independent_of_source_metadata():
    assert not issubclass(InvalidVerificationStatusError, SourceMetadataError)
    assert not issubclass(SourceMetadataError, InvalidVerificationStatusError)


def test_T006_ruleset_resolution_catchable_as_versioning_error():
    reg = mk_registry(mk_ruleset(effective=date(2027, 1, 1)))
    with pytest.raises(VersioningError):
        resolve_ruleset(reg, "rotating", TODAY)


def test_T007_errata_conflict_catchable_as_versioning_error():
    card = mk_card()
    reg = mk_errata_registry(
        mk_erratum("e1"), mk_erratum("e2", corrected="OTHER"))
    with pytest.raises(VersioningError):
        resolve_erratum(card, "rotating", TODAY, reg)


def test_T008_error_messages_are_preserved():
    with pytest.raises(RulesetMetadataError, match="non-empty string"):
        RulesetVersion(ruleset_id="", version="1",
                       effective_date=date(2026, 1, 1), source=src("verified"))
    e = RulesetResolutionError("no in-force version")
    assert "no in-force version" in str(e)
    assert e.args == ("no in-force version",)


# --------------------------------------------------------------------------
# B. Validation helpers (T009–T024)
# --------------------------------------------------------------------------

def test_T009_require_evaluation_date_accepts_exact_date():
    d = date(2026, 6, 1)
    assert require_evaluation_date(d) is d


def test_T010_require_evaluation_date_rejects_datetime():
    with pytest.raises(VersioningArgumentError):
        require_evaluation_date(datetime(2026, 6, 1, 12, 0))


def test_T011_require_evaluation_date_rejects_other_types():
    for bad in ("2026-06-01", 20260601, None):
        with pytest.raises(VersioningArgumentError):
            require_evaluation_date(bad)


def test_T012_require_evaluation_date_custom_name_in_message():
    with pytest.raises(VersioningArgumentError, match="as_of_date"):
        require_evaluation_date("2026-06-01", name="as_of_date")


def test_T013_require_format_accepts_non_empty_string():
    assert require_format("rotating") == "rotating"


def test_T014_require_format_rejects_empty_and_blank():
    for bad in ("", "   "):
        with pytest.raises(VersioningArgumentError):
            require_format(bad)


def test_T015_require_format_rejects_non_string():
    with pytest.raises(VersioningArgumentError):
        require_format(42)


def test_T016_require_card_accepts_card():
    card = mk_card()
    assert require_card(card) is card


def test_T017_require_card_rejects_non_card():
    for bad in ("not a card", {"card": "dict"}, 42):
        with pytest.raises(VersioningArgumentError):
            require_card(bad)


def test_T018_require_registry_accepts_exact_type():
    reg = mk_registry()
    assert require_registry(reg, RulesetRegistry) is reg
    ereg = mk_errata_registry()
    assert require_registry(ereg, ErrataRegistry) is ereg


def test_T019_require_registry_rejects_wrong_registry_type():
    with pytest.raises(VersioningArgumentError):
        require_registry(mk_errata_registry(), RulesetRegistry)
    with pytest.raises(VersioningArgumentError):
        require_registry(mk_registry(), ErrataRegistry)


def test_T020_coerce_formats_coerces_none_list_tuple():
    assert coerce_formats(None) == ()
    assert coerce_formats(["a", "b"]) == ("a", "b")
    assert coerce_formats(("a",)) == ("a",)


def test_T021_coerce_formats_rejects_bare_string():
    with pytest.raises(ValueError):
        coerce_formats("rotating", ValueError)
    with pytest.raises(ErrataMetadataError):
        coerce_formats("rotating", ErrataMetadataError)


def test_T022_coerce_formats_rejects_non_container():
    with pytest.raises(RulesetMetadataError):
        coerce_formats(42, RulesetMetadataError)


def test_T023_coerce_formats_rejects_empty_string_elements():
    with pytest.raises(ErrataMetadataError):
        coerce_formats(["rotating", ""], ErrataMetadataError)
    with pytest.raises(ErrataMetadataError):
        coerce_formats(["   "], ErrataMetadataError)


def test_T024_is_url_syntax_matrix():
    good = ("http://example.com/errata", "https://example.com:8080/x?q=1")
    bad = (
        "ftp://example.com", "http://", "not a url", 42, None,
        "http://example.com:99999/x",      # port does not parse
        "http://ex.com\t",                 # control character
        "http://:80/",                     # no hostname
    )
    for url in good:
        assert is_url(url), url
    for url in bad:
        assert not is_url(url), url


# --------------------------------------------------------------------------
# C. SourceRecord (T025–T040)
# --------------------------------------------------------------------------

def test_T025_minimal_source_record_defaults():
    s = SourceRecord(description="just a note")
    assert s.verification_status == "unverified"
    assert s.source_url is None and s.source_document is None
    assert s.verified_on is None and s.retrieved_on is None
    assert s.derived_from is None


def test_T026_permitted_statuses_constant():
    assert PERMITTED_STATUSES == ("verified", "unverified", "derived", "conflicting")


def test_T027_verified_with_url():
    s = SourceRecord(description="ok", source_url="https://example.com/doc",
                     verification_status="verified", verified_on=date(2026, 12, 10))
    assert s.verification_status == "verified"


def test_T028_verified_with_document():
    s = SourceRecord(description="ok", source_document="docs/RULES_SPEC.md",
                     verification_status="verified")
    assert s.source_document == "docs/RULES_SPEC.md"


def test_T029_verified_must_cite_a_source():
    with pytest.raises(SourceMetadataError, match="source_url or source_document"):
        SourceRecord(description="uncited", verification_status="verified")


def test_T030_unknown_status_rejected():
    with pytest.raises(InvalidVerificationStatusError):
        SourceRecord(description="x", verification_status="pending")


def test_T031_non_string_status_rejected():
    with pytest.raises(InvalidVerificationStatusError):
        SourceRecord(description="x", verification_status=5)


def test_T032_description_must_be_non_empty():
    with pytest.raises(SourceMetadataError):
        SourceRecord(description="")
    with pytest.raises(SourceMetadataError):
        SourceRecord(description="   ")


def test_T033_date_fields_are_date_only():
    SourceRecord(description="ok", verified_on=date(2026, 1, 1))
    with pytest.raises(SourceMetadataError):
        SourceRecord(description="ok", verified_on=datetime(2026, 1, 1, 0, 0))
    with pytest.raises(SourceMetadataError):
        SourceRecord(description="ok", retrieved_on=20260101)


def test_T034_bad_source_url_rejected():
    with pytest.raises(SourceMetadataError):
        SourceRecord(description="x", source_url="not a url")
    with pytest.raises(SourceMetadataError):
        SourceRecord(description="x", source_url="ftp://example.com")


def test_T035_source_document_must_be_non_empty():
    with pytest.raises(SourceMetadataError):
        SourceRecord(description="x", source_document="  ")


def test_T036_derived_requires_derived_from():
    with pytest.raises(SourceMetadataError):
        SourceRecord(description="x", verification_status="derived")
    with pytest.raises(SourceMetadataError):
        SourceRecord(description="x", verification_status="derived", derived_from="")
    ok = SourceRecord(description="x", verification_status="derived",
                      derived_from="full_name")
    assert ok.derived_from == "full_name"


def test_T037_derived_from_only_when_derived():
    with pytest.raises(SourceMetadataError):
        SourceRecord(description="x", derived_from="full_name")
    with pytest.raises(SourceMetadataError):
        SourceRecord(description="x", verification_status="verified",
                     source_url="https://example.com", derived_from="full_name")


def test_T038_conflicting_status_is_constructible():
    s = SourceRecord(description="disputed", verification_status="conflicting")
    assert s.verification_status == "conflicting"


def test_T039_source_record_is_frozen():
    s = SourceRecord(description="frozen")
    with pytest.raises(FrozenInstanceError):
        s.description = "changed"  # type: ignore[misc]


def test_T040_source_record_equality_and_hash():
    a = SourceRecord(description="same", verification_status="unverified")
    b = SourceRecord(description="same")
    assert a == b and hash(a) == hash(b)


# --------------------------------------------------------------------------
# D. RulesetVersion (T041–T056)
# --------------------------------------------------------------------------

def test_T041_minimal_valid_ruleset_version():
    v = mk_ruleset()
    assert v.ruleset_id == "rs-1"
    assert v.version == "1"
    assert v.effective_date == date(2026, 1, 1)
    assert v.applicable_formats == ()
    assert v.expiry_date is None
    assert v.announced_on is None
    assert v.notes is None


def test_T042_ruleset_id_must_be_non_empty():
    with pytest.raises(RulesetMetadataError):
        mk_ruleset(ruleset_id="")


def test_T043_version_must_be_non_empty():
    with pytest.raises(RulesetMetadataError):
        mk_ruleset(version="  ")


def test_T044_source_must_be_a_sourcerecord_instance():
    v = mk_ruleset()
    with pytest.raises(RulesetMetadataError):
        dataclasses.replace(v, source="a string")


def test_T045_effective_date_required_and_date_only():
    v = mk_ruleset()
    with pytest.raises(RulesetMetadataError):
        dataclasses.replace(v, effective_date=None)
    with pytest.raises(RulesetMetadataError):
        dataclasses.replace(v, effective_date="2026-01-01")
    with pytest.raises(RulesetMetadataError):
        dataclasses.replace(v, effective_date=datetime(2026, 1, 1))


def test_T046_expiry_date_must_be_date_or_none():
    mk_ruleset(expiry=date(2026, 6, 1))          # date accepted
    mk_ruleset(expiry=None)                       # None accepted (no expiry)
    v = mk_ruleset()
    with pytest.raises(RulesetMetadataError):
        dataclasses.replace(v, expiry_date="2026-06-01")
    with pytest.raises(RulesetMetadataError):
        dataclasses.replace(v, expiry_date=datetime(2026, 6, 1))


def test_T047_announced_on_must_be_date_or_none():
    mk_ruleset(announced=date(2026, 11, 1))       # date accepted
    mk_ruleset(announced=None)                    # None accepted (unknown)
    v = mk_ruleset()
    with pytest.raises(RulesetMetadataError):
        dataclasses.replace(v, announced_on="2026-01-01")
    with pytest.raises(RulesetMetadataError):
        dataclasses.replace(v, announced_on=datetime(2026, 1, 1))


def test_T048_expiry_date_may_not_precede_effective():
    with pytest.raises(RulesetMetadataError, match="precede"):
        mk_ruleset(effective=date(2026, 6, 1), expiry=date(2026, 1, 1))


def test_T049_applicable_formats_coercion_and_rejections():
    v = mk_ruleset(formats=["rotating"])
    assert type(v.applicable_formats) is tuple and v.applicable_formats == ("rotating",)
    with pytest.raises(RulesetMetadataError):
        mk_ruleset(formats="rotating")            # bare string, not split
    with pytest.raises(RulesetMetadataError):
        mk_ruleset(formats=3)                     # non-container
    with pytest.raises(RulesetMetadataError):
        mk_ruleset(formats=["rotating", "  "])    # empty element


def test_T050_applicable_formats_is_an_open_vocabulary():
    # No closed vocabulary: arbitrary format names are accepted (Q2).
    for name in ("rotating", "non_rotating", "draft", "my_custom_format"):
        v = mk_ruleset(formats=(name,))
        assert v.applicable_formats == (name,)
    # ...and the retired closed-vocabulary constant is gone from the surface.
    import ctcg.versioning as v
    assert not hasattr(v, "PERMITTED_APPLICABILITY")


def test_T051_notes_must_be_string_or_none():
    v = mk_ruleset()
    with pytest.raises(RulesetMetadataError):
        dataclasses.replace(v, notes=5)
    with pytest.raises(RulesetMetadataError):
        dataclasses.replace(v, notes=())


def test_T052_optional_fields_default_none():
    v = mk_ruleset()
    assert v.expiry_date is None
    assert v.announced_on is None
    assert v.notes is None
    w = mk_ruleset(expiry=date(2026, 6, 1), announced=date(2026, 1, 1),
                   notes="labelled fixture")
    assert w.expiry_date == date(2026, 6, 1)
    assert w.announced_on == date(2026, 1, 1)
    assert w.notes == "labelled fixture"


def test_T053_source_required():
    v = mk_ruleset()
    with pytest.raises(RulesetMetadataError):
        dataclasses.replace(v, source=None)


def test_T054_no_permitted_applicability_in_public_surface():
    import ctcg.versioning as v
    assert "PERMITTED_APPLICABILITY" not in v.__all__


def test_T055_notes_round_trips_value():
    assert mk_ruleset(notes="changes vs. previous: X").notes == "changes vs. previous: X"
    assert mk_ruleset(notes=None).notes is None


def test_T056_ruleset_version_frozen_and_equatable():
    a = mk_ruleset()
    b = mk_ruleset()
    assert a == b and hash(a) == hash(b)
    with pytest.raises(FrozenInstanceError):
        a.ruleset_id = "x"  # type: ignore[misc]


# --------------------------------------------------------------------------
# E. RulesetRegistry (T057–T070)
# --------------------------------------------------------------------------

def test_T057_empty_registry_ok():
    reg = RulesetRegistry(())
    assert reg.versions == ()


def test_T058_list_coerced_to_tuple():
    reg = RulesetRegistry([mk_ruleset("a", expiry=date(2026, 12, 10)),
                           mk_ruleset("b", effective=date(2026, 12, 10))])
    assert type(reg.versions) is tuple
    assert [v.ruleset_id for v in reg.versions] == ["a", "b"]


def test_T059_string_rejected():
    with pytest.raises(RulesetMetadataError):
        RulesetRegistry("not a tuple")


def test_T060_dict_rejected():
    with pytest.raises(RulesetMetadataError):
        RulesetRegistry({"versions": []})


def test_T061_non_container_rejected():
    with pytest.raises(RulesetMetadataError):
        RulesetRegistry(42)


def test_T062_non_ruleset_version_elements_rejected():
    with pytest.raises(RulesetMetadataError):
        RulesetRegistry((mk_ruleset(), "not a ruleset"))


def test_T063_duplicate_identity_pair_conflict():
    # The identity key is the pair (ruleset_id, version); the same pair may
    # appear at most once, even for identical records.
    with pytest.raises(RulesetConflictError, match="duplicate"):
        mk_registry(mk_ruleset("dup"), mk_ruleset("dup"))


def test_T064_overlapping_windows_same_format_conflict():
    with pytest.raises(RulesetConflictError, match="overlapping"):
        mk_registry(
            mk_ruleset("a", effective=date(2026, 1, 1), expiry=date(2026, 12, 31)),
            mk_ruleset("b", effective=date(2026, 6, 1), expiry=date(2027, 1, 1)),
        )


def test_T065_adjacent_windows_allowed():
    reg = mk_registry(
        mk_ruleset("a", effective=date(2026, 1, 1), expiry=date(2026, 12, 10)),
        mk_ruleset("b", effective=date(2026, 12, 10)),
    )
    assert len(reg.versions) == 2


def test_T066_all_overlapping_explicit_format_conflicts():
    with pytest.raises(RulesetConflictError):
        mk_registry(
            mk_ruleset("all-rec"),                                   # formats () = all
            mk_ruleset("rot-rec", formats=("rotating",), effective=date(2026, 6, 1)),
        )


def test_T067_disjoint_formats_same_window_ok():
    reg = mk_registry(
        mk_ruleset("rot", formats=("rotating",)),
        mk_ruleset("nonrot", formats=("non_rotating",)),
    )
    assert len(reg.versions) == 2


def test_T068_open_ended_window_conflicts_with_later_window():
    with pytest.raises(RulesetConflictError):
        mk_registry(
            mk_ruleset("open"),
            mk_ruleset("later", effective=date(2027, 1, 1)),
        )


def test_T069_registry_is_frozen():
    reg = mk_registry()
    with pytest.raises(FrozenInstanceError):
        reg.versions = ()  # type: ignore[misc]


def test_T070_registry_construction_does_not_gate_on_status():
    reg = mk_registry(
        mk_ruleset("u", status="unverified", expiry=date(2026, 6, 1)),
        mk_ruleset("d", status="derived", effective=date(2026, 6, 1), expiry=date(2027, 6, 1)),
        mk_ruleset("c", status="conflicting", effective=date(2027, 6, 1)),
    )
    assert len(reg.versions) == 3


# --------------------------------------------------------------------------
# F. resolve_ruleset (T071–T084)
# --------------------------------------------------------------------------

def test_T071_resolve_in_force_version():
    reg = mk_registry(mk_ruleset("cur"))
    got = resolve_ruleset(reg, "rotating", TODAY)
    assert got.ruleset_id == "cur"


def test_T072_window_start_boundary_inclusive():
    reg = mk_registry(mk_ruleset(effective=date(2026, 12, 10)))
    assert resolve_ruleset(reg, "rotating", date(2026, 12, 10)).ruleset_id == "rs-1"


def test_T073_window_end_boundary_exclusive():
    reg = mk_registry(mk_ruleset(expiry=date(2026, 12, 10)))
    with pytest.raises(RulesetResolutionError):
        resolve_ruleset(reg, "rotating", date(2026, 12, 10))


def test_T074_before_first_window_fails():
    reg = mk_registry(mk_ruleset(effective=date(2027, 1, 1)))
    with pytest.raises(RulesetResolutionError):
        resolve_ruleset(reg, "rotating", TODAY)


def test_T075_only_not_yet_effective_fails():
    reg = mk_registry(mk_ruleset(effective=date(2027, 1, 1)))
    with pytest.raises(RulesetResolutionError, match="preview_ruleset"):
        resolve_ruleset(reg, "non_rotating", TODAY)


def test_T076_all_record_resolves_for_both_formats():
    reg = mk_registry(mk_ruleset())            # formats () = all formats
    assert resolve_ruleset(reg, "rotating", TODAY).ruleset_id == "rs-1"
    assert resolve_ruleset(reg, "non_rotating", TODAY).ruleset_id == "rs-1"


def test_T077_format_specific_record_not_applied_elsewhere():
    reg = mk_registry(mk_ruleset(formats=("rotating",)))
    with pytest.raises(RulesetResolutionError):
        resolve_ruleset(reg, "non_rotating", TODAY)


def test_T078_unverified_source_refused():
    reg = mk_registry(mk_ruleset(status="unverified"))
    with pytest.raises(RulesetUnverifiedError):
        resolve_ruleset(reg, "rotating", TODAY)


def test_T079_derived_source_refused():
    reg = mk_registry(mk_ruleset(status="derived"))
    with pytest.raises(RulesetUnverifiedError):
        resolve_ruleset(reg, "rotating", TODAY)


def test_T080_conflicting_source_refused():
    # A 'conflicting' source fails explicitly with RulesetConflictError —
    # never downgraded to RulesetUnverifiedError (approved Q5 matrix).
    reg = mk_registry(mk_ruleset(status="conflicting"))
    with pytest.raises(RulesetConflictError, match="conflicting source"):
        resolve_ruleset(reg, "rotating", TODAY)


def test_T081_wrong_registry_argument_rejected():
    with pytest.raises(VersioningArgumentError):
        resolve_ruleset(mk_errata_registry(), "rotating", TODAY)
    with pytest.raises(VersioningArgumentError):
        resolve_ruleset("registry", "rotating", TODAY)


def test_T082_empty_format_rejected():
    reg = mk_registry()
    with pytest.raises(VersioningArgumentError):
        resolve_ruleset(reg, "", TODAY)
    with pytest.raises(VersioningArgumentError):
        resolve_ruleset(reg, "   ", TODAY)


def test_T083_bad_as_of_rejected():
    reg = mk_registry()
    with pytest.raises(VersioningArgumentError):
        resolve_ruleset(reg, "rotating", "2026-12-21")
    with pytest.raises(VersioningArgumentError):
        resolve_ruleset(reg, "rotating", datetime(2026, 12, 21))


def test_T084_resolution_is_deterministic_same_object():
    reg = mk_registry(mk_ruleset())
    first = resolve_ruleset(reg, "rotating", TODAY)
    again = resolve_ruleset(reg, "non_rotating", TODAY)
    assert first is again


# --------------------------------------------------------------------------
# G. preview_ruleset (T085–T094)
# --------------------------------------------------------------------------

def test_T085_preview_returns_earliest_announced_future():
    # Announced-future windows may not overlap within one format (T068), so at
    # most one future is visible per format; "earliest" selection is still the
    # contract, and visibility is per-format. Only records with a known
    # announcement (announced_on) are previewable (Q4).
    reg = mk_registry(
        mk_ruleset("now", expiry=date(2027, 1, 1)),
        mk_ruleset("later-a", formats=("rotating",), effective=date(2027, 3, 1),
                   announced=date(2027, 2, 1)),
        mk_ruleset("later-b", formats=("non_rotating",), effective=date(2027, 6, 1),
                   announced=date(2027, 5, 1)),
    )
    got = preview_ruleset(reg, "rotating", TODAY)
    assert got.ruleset_id == "later-a"
    assert preview_ruleset(reg, "non_rotating", TODAY).ruleset_id == "later-b"


def test_T086_no_announced_future_fails():
    reg = mk_registry(mk_ruleset())
    with pytest.raises(RulesetResolutionError, match="no announced-future"):
        preview_ruleset(reg, "rotating", TODAY)


def test_T087_unverified_future_refused():
    reg = mk_registry(mk_ruleset("u", effective=date(2027, 1, 1),
                                 announced=date(2026, 12, 1), status="unverified"))
    with pytest.raises(RulesetUnverifiedError):
        preview_ruleset(reg, "rotating", TODAY)


def test_T088_all_record_visible_for_both_formats():
    reg = mk_registry(mk_ruleset(effective=date(2027, 1, 1),
                                 announced=date(2026, 12, 1)))
    assert preview_ruleset(reg, "rotating", TODAY).ruleset_id == "rs-1"
    assert preview_ruleset(reg, "non_rotating", TODAY).ruleset_id == "rs-1"


def test_T089_format_specific_future_not_visible_elsewhere():
    reg = mk_registry(mk_ruleset(formats=("rotating",), effective=date(2027, 1, 1),
                                 announced=date(2026, 12, 1)))
    with pytest.raises(RulesetResolutionError):
        preview_ruleset(reg, "non_rotating", TODAY)


def test_T090_version_starting_on_as_of_is_not_a_preview():
    # Even with a known announcement, a version whose effective_date is on or
    # before as_of is in force (or was), never a preview (Q4).
    reg = mk_registry(mk_ruleset(effective=date(2027, 1, 1),
                                 announced=date(2026, 12, 1)))
    with pytest.raises(RulesetResolutionError):
        preview_ruleset(reg, "rotating", date(2027, 1, 1))


def test_T091_preview_tie_broken_by_ruleset_id():
    # Two records sharing an effective_date always overlap for a common
    # format, so an ambiguous tie cannot exist in a well-formed registry:
    # selection determinism is enforced at construction time (the
    # (effective_date, ruleset_id, version) ordering in preview_ruleset is a
    # defensive fallback for the impossible case).
    with pytest.raises(RulesetConflictError, match="overlapping"):
        mk_registry(
            mk_ruleset("zz", effective=date(2027, 5, 1)),
            mk_ruleset("aa", effective=date(2027, 5, 1)),
        )


def test_T092_preview_wrong_registry_rejected():
    with pytest.raises(VersioningArgumentError):
        preview_ruleset(mk_errata_registry(), "rotating", TODAY)


def test_T093_preview_empty_format_rejected():
    reg = mk_registry()
    with pytest.raises(VersioningArgumentError):
        preview_ruleset(reg, "", TODAY)


def test_T094_preview_bad_as_of_rejected():
    reg = mk_registry()
    with pytest.raises(VersioningArgumentError):
        preview_ruleset(reg, "rotating", 20261221)


# --------------------------------------------------------------------------
# H. load_ruleset_file + synthetic fixture (T095–T106)
# --------------------------------------------------------------------------

def test_T095_real_fixture_loads_two_labelled_records():
    reg = load_ruleset_file(FIXTURE_FILE)
    assert [(v.ruleset_id, v.version) for v in reg.versions] == [
        ("synthetic-pre-history", "synthetic-0"), ("current-ruleset", "current")]
    cur = reg.versions[1]
    assert cur.source.source_document == "docs/RULES_SPEC.md"
    # Q7: the fixture's rationale/labels live in notes; both records are
    # carried as unverified (the source material establishes no official
    # identifier, date, or window).
    assert cur.source.verification_status == "unverified"
    assert reg.versions[0].source.verification_status == "unverified"
    assert "fixture" in (cur.notes or "").lower()
    assert "synthetic" in (reg.versions[0].notes or "").lower()


def test_T096_fixture_resolve_refused_unverified():
    # Q5/Q7: the fixture records are unverified, so loading succeeds but the
    # current window must never be silently applied.
    reg = load_ruleset_file(FIXTURE_FILE)
    for fmt in ("rotating", "non_rotating"):
        with pytest.raises(RulesetUnverifiedError):
            resolve_ruleset(reg, fmt, TODAY)


def test_T097_fixture_synthetic_window_is_unverified():
    reg = load_ruleset_file(FIXTURE_FILE)
    with pytest.raises(RulesetUnverifiedError):
        resolve_ruleset(reg, "rotating", date(2026, 6, 1))


def test_T098_fixture_preview_refused_no_announcement_known():
    # Q4/Q5: the fixture's current-ruleset carries announced_on: null (the
    # source document establishes no announcement), so from 2025-12-31 it is
    # a merely-future effective_date, NOT an announced change. Preview must
    # refuse honestly; the unverified-preview path itself is covered by T087.
    reg = load_ruleset_file(FIXTURE_FILE)
    with pytest.raises(RulesetResolutionError, match="announced"):
        preview_ruleset(reg, "rotating", date(2025, 12, 31))


def test_T099_missing_file_rejected():
    with pytest.raises(RulesetMetadataError):
        load_ruleset_file(REPO_ROOT / "data" / "rulesets" / "no_such_file.json")


def test_T100_malformed_json_rejected(tmp_path):
    p = tmp_path / "bad.json"
    p.write_text("{ not json", encoding="utf-8")
    with pytest.raises(RulesetMetadataError):
        load_ruleset_file(p)


def test_T101_top_level_must_be_object_with_versions(tmp_path):
    p = tmp_path / "list.json"
    p.write_text("[]", encoding="utf-8")
    with pytest.raises(RulesetMetadataError, match="'versions'"):
        load_ruleset_file(p)


def test_T102_missing_versions_key_rejected(tmp_path):
    p = tmp_path / "empty.json"
    p.write_text("{}", encoding="utf-8")
    with pytest.raises(RulesetMetadataError):
        load_ruleset_file(p)


def test_T103_non_object_entry_rejected(tmp_path):
    p = tmp_path / "entry.json"
    p.write_text('{"versions": ["not an object"]}', encoding="utf-8")
    with pytest.raises(RulesetMetadataError):
        load_ruleset_file(p)


def test_T104_bad_date_string_rejected(tmp_path):
    p = tmp_path / "dates.json"
    p.write_text(json.dumps({"versions": [{
        "ruleset_id": "x", "version": "1",
        "applicable_formats": [],
        "announced_on": "not-a-date",
        "effective_date": "2026-01-01",
        "source": {"description": "s", "verification_status": "verified",
                    "source_url": "https://example.com/s"},
    }]}), encoding="utf-8")
    with pytest.raises(RulesetMetadataError, match="not an ISO date"):
        load_ruleset_file(p)


def test_T105_missing_source_rejected(tmp_path):
    p = tmp_path / "nosrc.json"
    p.write_text(json.dumps({"versions": [{
        "ruleset_id": "x", "version": "1",
        "applicable_formats": [],
        "effective_date": "2026-01-01",
    }]}), encoding="utf-8")
    with pytest.raises(RulesetMetadataError, match="source"):
        load_ruleset_file(p)


def test_T106_fixture_dates_parsed_to_date_objects():
    reg = load_ruleset_file(FIXTURE_FILE)
    cur = reg.versions[1]
    assert type(cur.effective_date) is date
    assert cur.effective_date == date(2026, 12, 10)
    assert cur.expiry_date is None
    assert cur.announced_on is None
    # Q5/Q7: the fixture makes no verification-timing claims (honest unknowns)
    assert cur.source.verified_on is None
    assert cur.source.retrieved_on is None
    # The synthetic record's closed window is parsed as a real date
    pre = reg.versions[0]
    assert type(pre.expiry_date) is date and pre.expiry_date == date(2026, 12, 10)


# --------------------------------------------------------------------------
# I. ErrataRecord (T107–T122)
# --------------------------------------------------------------------------

def test_T107_errata_kinds_constant():
    assert ERRATA_KINDS == ("functional", "clarification")


def test_T108_minimal_functional_ok():
    e = mk_erratum()
    assert e.applicable_formats == ()
    assert e.corrected_text == "THE CORRECTED TEXT"
    assert e.clarification is None


def test_T109_minimal_clarification_ok():
    e = mk_erratum(kind="clarification")
    assert e.corrected_text is None
    assert e.clarification


def test_T110_identity_fields_must_be_non_empty():
    with pytest.raises(ErrataMetadataError):
        mk_erratum(errata_id="")
    with pytest.raises(ErrataMetadataError):
        mk_erratum(full_name="   ")


def test_T111_kind_must_be_string():
    with pytest.raises(ErrataMetadataError):
        mk_erratum(kind=1)


def test_T112_kind_must_be_permitted():
    with pytest.raises(ErrataMetadataError):
        mk_erratum(kind="editorial")


def test_T113_effective_date_must_be_date():
    with pytest.raises(ErrataMetadataError):
        mk_erratum(effective="2026-01-01")
    with pytest.raises(ErrataMetadataError):
        mk_erratum(effective=datetime(2026, 1, 1))


def test_T114_applicable_formats_coercion_and_bare_string():
    e = mk_erratum(formats=["rotating"])
    assert type(e.applicable_formats) is tuple and e.applicable_formats == ("rotating",)
    with pytest.raises(ErrataMetadataError):
        mk_erratum(formats="rotating")


def test_T115_applicable_formats_non_container_and_empty_element():
    with pytest.raises(ErrataMetadataError):
        mk_erratum(formats=3)
    with pytest.raises(ErrataMetadataError):
        mk_erratum(formats=["rotating", "  "])


def test_T116_functional_requires_corrected_text():
    with pytest.raises(ErrataMetadataError, match="corrected_text"):
        mk_erratum(corrected=None)


def test_T117_functional_corrected_text_must_be_non_empty():
    with pytest.raises(ErrataMetadataError):
        mk_erratum(corrected="   ")


def test_T118_functional_must_not_carry_clarification():
    with pytest.raises(ErrataMetadataError, match="clarification"):
        e = ErrataRecord(
            errata_id="e1", card_full_name="C", kind="functional",
            applicable_formats=(), effective_date=date(2026, 1, 1),
            corrected_text="FULL REPLACEMENT", clarification="note",
            source=src("verified"))


def test_T119_clarification_requires_statement():
    with pytest.raises(ErrataMetadataError, match="clarification"):
        mk_erratum(kind="clarification", clarification="   ")


def test_T120_clarification_must_not_carry_corrected_text():
    with pytest.raises(ErrataMetadataError, match="corrected_text"):
        ErrataRecord(
            errata_id="e1", card_full_name="C", kind="clarification",
            applicable_formats=(), effective_date=date(2026, 1, 1),
            corrected_text="FULL REPLACEMENT", clarification="It works.",
            source=src("verified"))


def test_T121_source_required_and_typed():
    with pytest.raises(ErrataMetadataError):
        dataclasses.replace(mk_erratum(), source=None)
    with pytest.raises(ErrataMetadataError):
        ErrataRecord(errata_id="e1", card_full_name="C", kind="functional",
                     applicable_formats=(), effective_date=date(2026, 1, 1),
                     corrected_text="FULL", source=None)
    with pytest.raises(ErrataMetadataError):
        ErrataRecord(errata_id="e1", card_full_name="C", kind="functional",
                     applicable_formats=(), effective_date=date(2026, 1, 1),
                     corrected_text="FULL", source="a string")


def test_T122_errata_record_is_frozen():
    e = mk_erratum()
    with pytest.raises(FrozenInstanceError):
        e.errata_id = "changed"  # type: ignore[misc]


# --------------------------------------------------------------------------
# J. ErrataRegistry (T123–T128)
# --------------------------------------------------------------------------

def test_T123_empty_errata_registry_ok():
    reg = ErrataRegistry(())
    assert reg.errata == ()


def test_T124_list_coerced_to_tuple():
    reg = ErrataRegistry([mk_erratum("a"), mk_erratum("b", kind="clarification")])
    assert type(reg.errata) is tuple
    assert [e.errata_id for e in reg.errata] == ["a", "b"]


def test_T125_wrong_container_types_rejected():
    for bad in ("string", {"errata": []}, 42):
        with pytest.raises(ErrataMetadataError):
            ErrataRegistry(bad)


def test_T126_non_errata_elements_rejected():
    with pytest.raises(ErrataMetadataError):
        ErrataRegistry((mk_erratum(), "not a record"))


def test_T127_duplicate_errata_id_conflict():
    with pytest.raises(ErrataConflictError, match="duplicate"):
        mk_errata_registry(mk_erratum("dup"), mk_erratum("dup"))


def test_T128_errata_registry_is_frozen():
    reg = mk_errata_registry()
    with pytest.raises(FrozenInstanceError):
        reg.errata = ()  # type: ignore[misc]


# --------------------------------------------------------------------------
# K. resolve_erratum (T129–T136)
# --------------------------------------------------------------------------

def test_T129_no_applicable_returns_none():
    card = mk_card()
    reg = mk_errata_registry(mk_erratum(full_name="Someone Else - Card"))
    assert resolve_erratum(card, "rotating", TODAY, reg) is None


def test_T130_single_verified_selected_effective_date_inclusive():
    card = mk_card()
    e = mk_erratum(effective=date(2026, 12, 21))
    reg = mk_errata_registry(e)
    assert resolve_erratum(card, "rotating", date(2026, 12, 21), reg) is e


def test_T131_future_erratum_not_applied():
    card = mk_card()
    reg = mk_errata_registry(mk_erratum(effective=date(2027, 1, 1)))
    assert resolve_erratum(card, "rotating", TODAY, reg) is None


def test_T132_format_applicability():
    card = mk_card()
    both = mk_erratum("all-f", formats=())
    rot = mk_erratum("rot-f", formats=("rotating",))
    assert resolve_erratum(card, "non_rotating", TODAY,
                           mk_errata_registry(both)) is both
    assert resolve_erratum(card, "non_rotating", TODAY,
                           mk_errata_registry(rot)) is None
    assert resolve_erratum(card, "rotating", TODAY,
                           mk_errata_registry(rot)).errata_id == "rot-f"


def test_T133_multiple_functional_applicable_conflict():
    card = mk_card()
    reg = mk_errata_registry(
        mk_erratum("e1"), mk_erratum("e2", corrected="OTHER TEXT"))
    with pytest.raises(ErrataConflictError, match="multiple functional errata"):
        resolve_erratum(card, "rotating", TODAY, reg)


def test_T134_conflicting_source_fails_explicitly():
    card = mk_card()
    reg = mk_errata_registry(mk_erratum(status="conflicting"))
    with pytest.raises(ErrataConflictError, match="conflicting source"):
        resolve_erratum(card, "rotating", TODAY, reg)


def test_T135_unverified_never_selected():
    # An unverified functional erratum is never selected (or applied); it is
    # only surfaced via TextProvenance.non_authoritative (see T139).
    card = mk_card()
    reg = mk_errata_registry(mk_erratum(status="unverified"))
    assert resolve_erratum(card, "rotating", TODAY, reg) is None


def test_T136_resolve_erratum_argument_validation():
    reg = mk_errata_registry()
    with pytest.raises(VersioningArgumentError):
        resolve_erratum("not a card", "rotating", TODAY, reg)
    with pytest.raises(VersioningArgumentError):
        resolve_erratum(mk_card(), "", TODAY, reg)
    with pytest.raises(VersioningArgumentError):
        resolve_erratum(mk_card(), "rotating", "2026-12-21", reg)
    with pytest.raises(VersioningArgumentError):
        resolve_erratum(mk_card(), "rotating", TODAY, mk_registry())


# --------------------------------------------------------------------------
# L. effective_text / TextProvenance / clarifications (T137–T150)
# --------------------------------------------------------------------------

def test_T137_no_erratum_text_is_baseline():
    card = mk_card(rules_text="the baseline text")
    reg = mk_errata_registry()
    p = effective_text(card, "rotating", TODAY, reg)
    assert p.text == "the baseline text"
    assert p.baseline == "the baseline text"
    assert p.applied_erratum is None
    assert p.non_authoritative == ()


def test_T138_verified_erratum_replaces_baseline():
    card = mk_card(rules_text="original")
    e = mk_erratum(corrected="COMPLETE REPLACEMENT TEXT")
    reg = mk_errata_registry(e)
    p = effective_text(card, "rotating", TODAY, reg)
    assert p.text == "COMPLETE REPLACEMENT TEXT"
    assert p.baseline == "original"
    assert p.applied_erratum is e
    assert p.non_authoritative == ()


def test_T139_unverified_erratum_never_applied_visible():
    card = mk_card(rules_text="original")
    e = mk_erratum(status="unverified", corrected="NOT APPLIED")
    reg = mk_errata_registry(e)
    p = effective_text(card, "rotating", TODAY, reg)
    assert p.text == "original"
    assert p.applied_erratum is None
    assert p.non_authoritative == (e,)


def test_T140_derived_erratum_never_applied_visible():
    card = mk_card(rules_text="original")
    e = mk_erratum(status="derived", corrected="NOT APPLIED")
    reg = mk_errata_registry(e)
    p = effective_text(card, "rotating", TODAY, reg)
    assert p.text == "original"
    assert p.non_authoritative == (e,)


def test_T141_conflicting_erratum_fails_in_effective_text():
    card = mk_card()
    reg = mk_errata_registry(mk_erratum(status="conflicting"))
    with pytest.raises(ErrataConflictError):
        effective_text(card, "rotating", TODAY, reg)


def test_T142_multiple_functional_fails_in_effective_text():
    card = mk_card()
    reg = mk_errata_registry(mk_erratum("e1"), mk_erratum("e2", corrected="X"))
    with pytest.raises(ErrataConflictError):
        effective_text(card, "rotating", TODAY, reg)


def test_T143_empty_rules_text_baseline_rejected():
    card = mk_card(rules_text="   ")
    with pytest.raises(TextProvenanceError, match="rules_text"):
        effective_text(card, "rotating", TODAY, mk_errata_registry())


def test_T144_clarifications_never_affect_effective_text():
    card = mk_card(rules_text="baseline stays")
    reg = mk_errata_registry(mk_erratum("c1", kind="clarification"))
    p = effective_text(card, "rotating", TODAY, reg)
    assert p.text == "baseline stays"
    assert p.applied_erratum is None


def test_T145_get_clarifications_deterministic_order():
    card = mk_card()
    a = mk_erratum("a-late", kind="clarification", effective=date(2026, 6, 1))
    b = mk_erratum("b-early", kind="clarification", effective=date(2026, 1, 1))
    c = mk_erratum("a-early", kind="clarification", effective=date(2026, 1, 1))
    got = get_clarifications(card, "rotating", TODAY, mk_errata_registry(a, b, c))
    assert [e.errata_id for e in got] == ["a-early", "b-early", "a-late"]


def test_T146_get_clarifications_honours_format_not_date():
    # Format still filters; the effective date does NOT — clarifications are
    # informational and returned regardless of whether they are in force yet.
    card = mk_card()
    rot_only = mk_erratum("rot", kind="clarification", formats=("rotating",))
    future = mk_erratum("fut", kind="clarification", effective=date(2027, 1, 1))
    reg = mk_errata_registry(rot_only, future)
    assert [e.errata_id for e in get_clarifications(card, "non_rotating", TODAY, reg)] == ["fut"]
    assert [e.errata_id for e in get_clarifications(card, "rotating", date(2026, 6, 1), reg)] == ["rot", "fut"]


def test_T147_conflicting_clarification_fails_explicitly():
    card = mk_card()
    reg = mk_errata_registry(mk_erratum(kind="clarification", status="conflicting"))
    with pytest.raises(TextProvenanceError, match="conflicting"):
        get_clarifications(card, "rotating", TODAY, reg)


def test_T148_provenance_rejects_unverified_applied_erratum():
    e = mk_erratum(status="unverified", corrected="X")
    with pytest.raises(TextProvenanceError, match="verified"):
        TextProvenance(card_full_name="C", format="rotating", as_of=TODAY,
                       baseline="b", text="X", applied_erratum=e)


def test_T149_provenance_text_must_be_complete_corrected_text():
    e = mk_erratum(corrected="THE WHOLE TEXT")
    with pytest.raises(TextProvenanceError, match="corrected_text"):
        TextProvenance(card_full_name="C", format="rotating", as_of=TODAY,
                       baseline="b", text="a fragment", applied_erratum=e)


def test_T150_provenance_shape_rules():
    bad_na = mk_erratum(status="verified", corrected="X")
    with pytest.raises(TextProvenanceError, match="non_authoritative"):
        TextProvenance(card_full_name="C", format="rotating", as_of=TODAY,
                       baseline="b", text="b", non_authoritative=(bad_na,))
    conflicting = mk_erratum(status="conflicting", corrected="X")
    with pytest.raises(TextProvenanceError, match="non_authoritative"):
        TextProvenance(card_full_name="C", format="rotating", as_of=TODAY,
                       baseline="b", text="b", non_authoritative=(conflicting,))
    with pytest.raises(TextProvenanceError, match="tuple"):
        TextProvenance(card_full_name="C", format="rotating", as_of=TODAY,
                       baseline="b", text="b", non_authoritative=mk_erratum(status="unverified"))
    list_na = [mk_erratum(status="unverified", full_name="C")]
    p = TextProvenance(card_full_name="C", format="rotating", as_of=TODAY,
                       baseline="b", text="b", non_authoritative=list_na)
    assert type(p.non_authoritative) is tuple
    with pytest.raises(TextProvenanceError, match="baseline"):
        TextProvenance(card_full_name="C", format="rotating", as_of=TODAY,
                       baseline="", text="b")
    with pytest.raises(TextProvenanceError, match="text"):
        TextProvenance(card_full_name="C", format="rotating", as_of=TODAY,
                       baseline="b", text="  ")
    with pytest.raises(TextProvenanceError, match="as_of"):
        TextProvenance(card_full_name="C", format="rotating", as_of="2026-12-21",
                       baseline="b", text="b")


# --------------------------------------------------------------------------
# M. Cross-module invariants (T151–T158)
# --------------------------------------------------------------------------

EXPECTED_EXPORTS = [
    "ERRATA_KINDS", "PERMITTED_STATUSES",
    "ErrataConflictError", "ErrataMetadataError", "ErrataRecord",
    "ErrataRegistry", "InvalidVerificationStatusError",
    "RulesetConflictError", "RulesetMetadataError", "RulesetRegistry",
    "RulesetResolutionError", "RulesetUnverifiedError", "RulesetVersion",
    "SourceMetadataError", "SourceRecord", "TextProvenance",
    "TextProvenanceError", "VersioningArgumentError", "VersioningError",
    "coerce_formats", "effective_text", "get_clarifications", "is_repo_relative_path",
    "is_url",
    "load_ruleset_file", "preview_ruleset", "require_card",
    "require_evaluation_date", "require_format", "require_registry",
    "resolve_erratum", "resolve_ruleset",
]


def test_T151_package_exports_full_surface():
    import ctcg.versioning as v
    for name in EXPECTED_EXPORTS:
        assert hasattr(v, name), name


def test_T152_all_contains_every_public_name():
    import ctcg.versioning as v
    for name in EXPECTED_EXPORTS:
        assert name in v.__all__, name


def test_T153_provenance_has_no_import_time_dependency_on_errata():
    import ctcg.versioning.provenance as pmod
    assert not hasattr(pmod, "ErrataRecord")
    assert "ctcg.versioning.errata" not in {
        m for m in dir(pmod) if isinstance(m, str) and m.startswith("ctcg")}


def test_T154_import_order_independent():
    import importlib
    for mod in ("ctcg.versioning", "ctcg.cards", "ctcg.versioning.errata",
                "ctcg.versioning.provenance"):
        assert importlib.import_module(mod) is not None


def test_T155_registries_reject_attribute_writes():
    with pytest.raises(FrozenInstanceError):
        mk_registry().versions = ()  # type: ignore[misc]
    with pytest.raises(FrozenInstanceError):
        mk_errata_registry().errata = ()  # type: ignore[misc]


def test_T156_conflicting_records_storability():
    reg = mk_errata_registry(mk_erratum(status="conflicting"))
    assert len(reg.errata) == 1
    rreg = mk_registry(mk_ruleset(status="conflicting"))
    assert len(rreg.versions) == 1


def test_T157_effective_text_deterministic_equal_results():
    card = mk_card()
    e = mk_erratum()
    reg = mk_errata_registry(e)
    a = effective_text(card, "rotating", TODAY, reg)
    b = effective_text(card, "rotating", TODAY, reg)
    assert a is not b
    assert a == b
    assert hash(a) == hash(b)


def test_T158_provenance_carries_resolution_context():
    card = mk_card(full_name="V - Verification", rules_text="base")
    reg = mk_errata_registry(mk_erratum(full_name="V - Verification"))
    p = effective_text(card, "rotating", date(2026, 6, 1), reg)
    assert p.card_full_name == "V - Verification"
    assert p.format == "rotating"
    assert p.as_of == date(2026, 6, 1)
    assert p.baseline == "base"


# --------------------------------------------------------------------------
# N. Card identity (R7) + loader integration (T201–T212)
# --------------------------------------------------------------------------

def test_T201_default_printing_key_derived_and_labelled():
    card = mk_card(full_name="Adam Smasher - Ender of Legends")
    assert card.printing_key == "adam-smasher--ender-of-legends"
    assert card.printing_key is not None
    assert card.printing_key_source is PRINTING_KEY_DERIVATION
    assert card.printing_key_source.verification_status == "derived"
    assert card.printing_key_source.derived_from == "full_name"


def test_T202_unavailable_identity_stays_honestly_none():
    card = mk_card()
    assert card.set_id is None and card.set_id_source is None
    assert card.printed_text is None and card.printed_text_source is None
    assert card.printing_id is None and card.printing_id_source is None


def test_T203_set_id_status_matrix():
    c = Card(card_id="x", full_name="X - Y", name="X", subtitle="Y",
             card_type=CardType.UNIT, image_id="i", image_file="f",
             cost=1, ram_value=1, ram_colour=Colour.RED, power=1,
             traits=(), keywords=(), rules_text="t",
             set_id="CPK-001", set_id_source=src("verified"))
    assert c.set_id == "CPK-001"
    for bad_status in ("unverified", "conflicting", "derived"):
        with pytest.raises(ValueError):
            Card(card_id="x", full_name="X - Y", name="X", subtitle="Y",
                 card_type=CardType.UNIT, image_id="i", image_file="f",
                 cost=1, ram_value=1, ram_colour=Colour.RED, power=1,
                 traits=(), keywords=(), rules_text="t",
                 set_id="CPK-001", set_id_source=src(bad_status))


def test_T204_printed_text_requires_verified_source():
    base = dict(card_id="x", full_name="X - Y", name="X", subtitle="Y",
                card_type=CardType.UNIT, image_id="i", image_file="f",
                cost=1, ram_value=1, ram_colour=Colour.RED, power=1,
                traits=(), keywords=(), rules_text="t")
    c = Card(**base, printed_text="ORIGINAL TEXT",
             printed_text_source=src("verified"))
    assert c.printed_text == "ORIGINAL TEXT"
    for bad_status in ("unverified", "derived", "conflicting"):
        with pytest.raises(ValueError):
            Card(**base, printed_text="ORIGINAL TEXT",
                 printed_text_source=src(bad_status))


def test_T205_printing_id_requires_verified_source():
    base = dict(card_id="x", full_name="X - Y", name="X", subtitle="Y",
                card_type=CardType.UNIT, image_id="i", image_file="f",
                cost=1, ram_value=1, ram_colour=Colour.RED, power=1,
                traits=(), keywords=(), rules_text="t")
    c = Card(**base, printing_id="PRN-001",
             printing_id_source=src("verified"))
    assert c.printing_id == "PRN-001"
    with pytest.raises(ValueError):
        Card(**base, printing_id="PRN-001",
             printing_id_source=src("derived"))
    with pytest.raises(ValueError):
        Card(**base, printing_id="PRN-001",
             printing_id_source=src("conflicting"))


def test_T206_authoritative_printing_key_with_verified_source():
    c = Card(card_id="x", full_name="X - Y", name="X", subtitle="Y",
             card_type=CardType.UNIT, image_id="i", image_file="f",
             cost=1, ram_value=1, ram_colour=Colour.RED, power=1,
             traits=(), keywords=(), rules_text="t",
             printing_key="AUTH-KEY",
             printing_key_source=src("verified"))
    assert c.printing_key == "AUTH-KEY"
    assert c.printing_key_source.verification_status == "verified"


def test_T207_explicit_derived_printing_key_accepted_bad_statuses_rejected():
    base = dict(card_id="x", full_name="X - Y", name="X", subtitle="Y",
                card_type=CardType.UNIT, image_id="i", image_file="f",
                cost=1, ram_value=1, ram_colour=Colour.RED, power=1,
                traits=(), keywords=(), rules_text="t")
    c = Card(**base, printing_key="x--y",
             printing_key_source=src("derived", derived_from="full_name"))
    assert c.printing_key == "x--y"
    for bad_status in ("unverified", "conflicting"):
        with pytest.raises(ValueError):
            Card(**base, printing_key="x--y",
                 printing_key_source=src(bad_status))


def test_T208_value_without_source_is_a_defect():
    base = dict(card_id="x", full_name="X - Y", name="X", subtitle="Y",
                card_type=CardType.UNIT, image_id="i", image_file="f",
                cost=1, ram_value=1, ram_colour=Colour.RED, power=1,
                traits=(), keywords=(), rules_text="t")
    with pytest.raises(ValueError, match="together"):
        Card(**base, set_id="CPK-001")
    with pytest.raises(ValueError, match="together"):
        Card(**base, printed_text="T")
    with pytest.raises(ValueError, match="together"):
        Card(**base, printing_id="P")
    with pytest.raises(ValueError, match="together"):
        Card(**base, printing_key="K")


def test_T209_source_without_value_is_a_defect():
    base = dict(card_id="x", full_name="X - Y", name="X", subtitle="Y",
                card_type=CardType.UNIT, image_id="i", image_file="f",
                cost=1, ram_value=1, ram_colour=Colour.RED, power=1,
                traits=(), keywords=(), rules_text="t")
    for value_name, source_name in (
        ("set_id", "set_id_source"),
        ("printed_text", "printed_text_source"),
        ("printing_id", "printing_id_source"),
        ("printing_key", "printing_key_source"),
    ):
        with pytest.raises(ValueError, match="together"):
            Card(**base, **{source_name: src("verified")})


def test_T210_blank_identity_values_rejected():
    base = dict(card_id="x", full_name="X - Y", name="X", subtitle="Y",
                card_type=CardType.UNIT, image_id="i", image_file="f",
                cost=1, ram_value=1, ram_colour=Colour.RED, power=1,
                traits=(), keywords=(), rules_text="t")
    for value_name in ("set_id", "printed_text", "printing_id", "printing_key"):
        with pytest.raises(ValueError, match="non-empty"):
            Card(**base, **{value_name: "   ",
                            value_name + "_source": src("verified")})


def test_T211_loader_reexports_canonical_slugify():
    assert loader_slugify is slugify
    assert slugify("Adam Smasher - Ender of Legends") == "adam-smasher--ender-of-legends"
    assert slugify("Netrunner") == "netrunner"
    assert slugify("Rachael - A Song for a Stranger") == "rachael--a-song-for-a-stranger"


def test_T213_conflicting_alongside_verified_still_fails():
    # A conflicting functional erratum fails explicitly even when a verified
    # erratum also applies — never a silent pick of the verified one.
    card = mk_card()
    verified = mk_erratum("ok", corrected="VERIFIED TEXT", effective=date(2026, 1, 1))
    conflict = mk_erratum("bad", status="conflicting", corrected="CONFLICT TEXT")
    reg = mk_errata_registry(verified, conflict)
    with pytest.raises(ErrataConflictError, match="conflicting source"):
        resolve_erratum(card, "rotating", TODAY, reg)
    with pytest.raises(ErrataConflictError):
        effective_text(card, "rotating", TODAY, reg)


def test_T214_latest_verified_by_effective_date_selected():
    card = mk_card()
    early = mk_erratum("early", corrected="EARLY TEXT", effective=date(2026, 1, 1))
    late = mk_erratum("late", corrected="LATE TEXT", effective=date(2026, 6, 1))
    reg = mk_errata_registry(early, late)
    chosen = resolve_erratum(card, "rotating", TODAY, reg)
    assert chosen is late
    # A later-dated erratum not yet effective on an earlier date is not selected.
    assert resolve_erratum(card, "rotating", date(2026, 3, 1), reg) is early
    assert resolve_erratum(card, "rotating", date(2025, 12, 31), reg) is None


def test_T215_verified_plus_unverified_verified_applied_unverified_visible():
    card = mk_card()
    verified = mk_erratum("v", corrected="VERIFIED TEXT", effective=date(2026, 1, 1))
    unv = mk_erratum("u", status="unverified", corrected="UNVERIFIED TEXT",
                     effective=date(2026, 6, 1))
    reg = mk_errata_registry(verified, unv)
    p = effective_text(card, "rotating", TODAY, reg)
    assert p.text == "VERIFIED TEXT"
    assert p.applied_erratum is verified
    assert p.non_authoritative == (unv,)


def test_T216_verified_plus_derived_verified_applied_derived_visible():
    card = mk_card()
    verified = mk_erratum("v", corrected="VERIFIED TEXT")
    derived = mk_erratum("d", status="derived", corrected="DERIVED TEXT",
                         effective=date(2026, 6, 1))
    reg = mk_errata_registry(verified, derived)
    p = effective_text(card, "rotating", TODAY, reg)
    assert p.text == "VERIFIED TEXT"
    assert p.applied_erratum is verified
    assert p.non_authoritative == (derived,)


def test_T217_full_name_that_slugifies_to_empty_rejected():
    base = dict(card_id="x", full_name="!!! ???", name="!!!", subtitle="???",
                card_type=CardType.UNIT, image_id="i", image_file="f",
                cost=1, ram_value=1, ram_colour=Colour.RED, power=1,
                traits=(), keywords=(), rules_text="rules")
    with pytest.raises(ValueError, match="slugify"):
        Card(**base)


def test_T218_provenance_rejects_mismatched_non_authoritative():
    unv = lambda **kw: mk_erratum("u", status="unverified", corrected="X", **kw)
    with pytest.raises(TextProvenanceError, match="same card"):
        TextProvenance(card_full_name="C", format="rotating", as_of=TODAY,
                       baseline="b", text="b", non_authoritative=(unv(full_name="Someone Else - Card"),))
    with pytest.raises(TextProvenanceError, match="applicable in"):
        TextProvenance(card_full_name="C", format="rotating", as_of=TODAY,
                       baseline="b", text="b", non_authoritative=(unv(full_name="C", formats=("non_rotating",)),))
    with pytest.raises(TextProvenanceError, match="effective on or before"):
        TextProvenance(card_full_name="C", format="rotating", as_of=TODAY,
                       baseline="b", text="b", non_authoritative=(unv(full_name="C", effective=date(2027, 1, 1)),))
    with pytest.raises(TextProvenanceError, match="functional errata"):
        TextProvenance(card_full_name="C", format="rotating", as_of=TODAY,
                       baseline="b", text="b", non_authoritative=(unv(full_name="C", kind="clarification"),))


def test_T219_provenance_rejects_mismatched_applied_erratum():
    v = lambda **kw: mk_erratum("v", corrected="X", **kw)
    with pytest.raises(TextProvenanceError, match="same card"):
        TextProvenance(card_full_name="C", format="rotating", as_of=TODAY,
                       baseline="b", text="X", applied_erratum=v(full_name="Someone Else - Card"))
    with pytest.raises(TextProvenanceError, match="applicable in"):
        TextProvenance(card_full_name="C", format="rotating", as_of=TODAY,
                       baseline="b", text="X", applied_erratum=v(full_name="C", formats=("non_rotating",)))
    with pytest.raises(TextProvenanceError, match="effective on or before"):
        TextProvenance(card_full_name="C", format="rotating", as_of=TODAY,
                       baseline="b", text="X", applied_erratum=v(full_name="C", effective=date(2027, 1, 1)))
    # A clarification never carries corrected_text, so it fails the
    # complete-text equality before anything else.
    with pytest.raises(TextProvenanceError, match="corrected_text"):
        TextProvenance(card_full_name="C", format="rotating", as_of=TODAY,
                       baseline="b", text="X",
                       applied_erratum=mk_erratum("c", kind="clarification"))


def test_T212_printed_text_never_feeds_effective_text():
    base = dict(card_id="x", full_name="X - Y", name="X", subtitle="Y",
                card_type=CardType.UNIT, image_id="i", image_file="f",
                cost=1, ram_value=1, ram_colour=Colour.RED, power=1,
                traits=(), keywords=(), rules_text="current rules text")
    card = Card(**base, printed_text="HISTORICAL PRINTED TEXT",
                printed_text_source=src("verified"))
    reg_empty = mk_errata_registry()
    p = effective_text(card, "rotating", TODAY, reg_empty)
    assert p.text == "current rules text"
    assert "HISTORICAL PRINTED TEXT" not in (p.text, p.baseline)
    reg_err = mk_errata_registry(
        mk_erratum(full_name="X - Y", corrected="ERRATUM TEXT"))
    p2 = effective_text(card, "rotating", TODAY, reg_err)
    assert p2.text == "ERRATUM TEXT"
    assert "HISTORICAL PRINTED TEXT" not in p2.text


# --------------------------------------------------------------------------
# O. Corrective-spec regressions (T220–T228): audit findings Q2–Q7
# --------------------------------------------------------------------------

def test_T220_preview_distinguishes_announced_from_merely_future():
    # Q4: a future effective_date alone is NOT an announced change; only a
    # known announcement (announced_on) makes a future version previewable.
    merely_future = mk_ruleset("merely", effective=date(2027, 3, 1), announced=None)
    with pytest.raises(RulesetResolutionError, match="announced"):
        preview_ruleset(mk_registry(merely_future), "rotating", TODAY)
    announced = mk_ruleset("announced", effective=date(2027, 3, 1),
                           announced=date(2026, 11, 1))
    got = preview_ruleset(mk_registry(announced), "rotating", TODAY)
    assert got.ruleset_id == "announced"
    assert got.announced_on == date(2026, 11, 1)


def test_T221_unknown_announced_on_is_honest_and_never_previewed():
    # Q5: announced_on=None means "no announcement known" — it must never be
    # previewed and never silently filled in, while the record's own
    # authoritative window still governs resolution.
    v = mk_ruleset("honest", effective=date(2027, 3, 1), announced=None)
    assert v.announced_on is None
    with pytest.raises(RulesetResolutionError):
        preview_ruleset(mk_registry(v), "rotating", TODAY)
    assert resolve_ruleset(mk_registry(v), "rotating", date(2027, 3, 1)).ruleset_id == "honest"


def test_T222_duplicate_ruleset_id_version_pair_is_a_conflict():
    # Q6: the identity key is (ruleset_id, version); the same pair may appear
    # at most once — even for non-overlapping windows.
    with pytest.raises(RulesetConflictError, match="duplicate"):
        mk_registry(
            mk_ruleset("rs", version="v1", expiry=date(2026, 12, 31)),
            mk_ruleset("rs", version="v1", effective=date(2027, 1, 1)),
        )


def test_T223_successive_versions_of_same_ruleset_id_are_legitimate():
    # Q6: distinct version values of one ruleset_id are successive versions,
    # not a conflict — as long as their windows do not overlap.
    reg = mk_registry(
        mk_ruleset("rules", version="v1", expiry=date(2026, 12, 10)),
        mk_ruleset("rules", version="v2", effective=date(2026, 12, 10)),
    )
    assert [(v.ruleset_id, v.version) for v in reg.versions] == [
        ("rules", "v1"), ("rules", "v2")]
    assert resolve_ruleset(reg, "rotating", date(2026, 6, 1)).version == "v1"
    assert resolve_ruleset(reg, "rotating", TODAY).version == "v2"


def test_T224_open_tuple_of_formats_matches_by_membership():
    # Q2: applicable_formats is an OPEN tuple with no closed vocabulary; an
    # empty tuple means "all formats", otherwise membership decides.
    open_rec = mk_ruleset("open", formats=("rotating", "championship_pool"))
    reg = mk_registry(open_rec)
    assert resolve_ruleset(reg, "championship_pool", TODAY).ruleset_id == "open"
    assert resolve_ruleset(reg, "rotating", TODAY).ruleset_id == "open"
    with pytest.raises(RulesetResolutionError):
        resolve_ruleset(reg, "non_rotating", TODAY)
    reg_all = mk_registry(mk_ruleset("all"))   # formats () = all formats
    for fmt in ("rotating", "non_rotating", "some_future_format_name"):
        assert resolve_ruleset(reg_all, fmt, TODAY).ruleset_id == "all"


def test_T225_every_non_verified_status_is_refused_for_application():
    # Q5: only 'verified' records may be applied or previewed. Approved
    # status/error matrix, asserted for BOTH entry points:
    #   unverified  -> RulesetUnverifiedError
    #   derived     -> RulesetUnverifiedError
    #   conflicting -> RulesetConflictError (explicit, never downgraded to
    #                  RulesetUnverifiedError, never silently skipped)
    matrix = (
        ("unverified", RulesetUnverifiedError),
        ("derived", RulesetUnverifiedError),
        ("conflicting", RulesetConflictError),
    )
    for status, expected in matrix:
        reg = mk_registry(mk_ruleset("s", status=status))
        with pytest.raises(expected, match=status):
            resolve_ruleset(reg, "rotating", TODAY)
        regf = mk_registry(mk_ruleset(
            "s", status=status, effective=date(2027, 1, 1),
            announced=date(2026, 12, 1)))
        with pytest.raises(expected, match=status):
            preview_ruleset(regf, "rotating", TODAY)


def test_T226_deprecated_field_names_are_rejected_at_load(tmp_path):
    # Q7 / migration safety: an old-schema document must fail loudly, never be
    # silently re-interpreted (e.g. "applicability" dropped -> all formats,
    # "validity_end" dropped -> no expiry).
    p = tmp_path / "legacy.json"
    p.write_text(json.dumps({"versions": [{
        "ruleset_id": "x", "version": "1",
        "applicability": "all",
        "announcement_date": "2026-01-01",
        "validity_start": "2026-01-01", "validity_end": None,
        "source": {"description": "s", "verification_status": "verified",
                    "source_url": "https://example.com/s"},
    }]}), encoding="utf-8")
    with pytest.raises(RulesetMetadataError, match="deprecated"):
        load_ruleset_file(p)


def test_T227_resolution_window_is_half_open():
    # Q3: [effective_date, expiry_date) — the effective date inclusive, the
    # expiry date exclusive.
    reg = mk_registry(mk_ruleset(
        "w", effective=date(2026, 12, 10), expiry=date(2027, 3, 1)))
    assert resolve_ruleset(reg, "rotating", date(2026, 12, 10)).ruleset_id == "w"
    assert resolve_ruleset(reg, "rotating", date(2027, 2, 28)).ruleset_id == "w"
    with pytest.raises(RulesetResolutionError):
        resolve_ruleset(reg, "rotating", date(2027, 3, 1))   # expiry day: out
    with pytest.raises(RulesetResolutionError):
        resolve_ruleset(reg, "rotating", date(2026, 12, 9))  # before: out


def test_T228_preview_selects_earliest_announced_future():
    # Two announced futures in one format with non-overlapping windows: the
    # earliest effective_date wins, deterministically.
    reg = mk_registry(
        mk_ruleset("b", effective=date(2027, 6, 1), announced=date(2027, 5, 1)),
        mk_ruleset("a", effective=date(2027, 3, 1), expiry=date(2027, 6, 1),
                   announced=date(2027, 2, 1)),
    )
    assert preview_ruleset(reg, "rotating", TODAY).ruleset_id == "a"
    # Once "a" is in force, the next announced future is "b".
    assert preview_ruleset(reg, "rotating", date(2027, 3, 2)).ruleset_id == "b"


def test_T229_applicable_formats_absent_key_rejected_at_load(tmp_path):
    # An absent 'applicable_formats' key must not be silently coerced to
    # "all formats" ([]) at load time; it fails loudly instead. The record
    # otherwise carries every required field, so this guard is what fails.
    p = tmp_path / "no_formats_key.json"
    p.write_text(json.dumps({"versions": [{
        "ruleset_id": "x", "version": "1",
        "effective_date": "2026-01-01", "expiry_date": None,
        "announced_on": None, "notes": None,
        "source": {"description": "s", "verification_status": "verified",
                    "source_url": "https://example.com/s"},
    }]}), encoding="utf-8")
    with pytest.raises(RulesetMetadataError, match="applicable_formats"):
        load_ruleset_file(p)


def test_T230_applicable_formats_null_rejected_at_load(tmp_path):
    # An explicit JSON null must be rejected just like the absent key; only
    # an explicit JSON list (including []) is a valid value.
    p = tmp_path / "null_formats.json"
    p.write_text(json.dumps({"versions": [{
        "ruleset_id": "x", "version": "1",
        "applicable_formats": None,
        "effective_date": "2026-01-01", "expiry_date": None,
        "announced_on": None, "notes": None,
        "source": {"description": "s", "verification_status": "verified",
                    "source_url": "https://example.com/s"},
    }]}), encoding="utf-8")
    with pytest.raises(RulesetMetadataError, match="applicable_formats"):
        load_ruleset_file(p)
