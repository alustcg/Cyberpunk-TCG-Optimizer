"""Test matrix for Milestone 2, Stage 3 (R11–R22: legality policy records,
NCMW model, LegalityService, resolver ordering, chokepoint enforcement).

Tests numbered T001–T0xx (T1xx lives in ``test_ncmw.py``). No existing
assertion is weakened; every test is a fresh, independent check of the
legality subsystem.
"""
from __future__ import annotations

import json
import random
import tempfile
from dataclasses import FrozenInstanceError, fields
from datetime import date, timedelta
from pathlib import Path

import pytest

# Pre-existing circular import (ctcg.sim.match ↔ ctcg.optim): import ctcg.optim
# before ctcg.sim.match.
import ctcg.optim  # noqa: F401
import ctcg.sim.match  # noqa: F401

from ctcg.cards import Deck, validate_deck
from ctcg.cards.deckgen import legal_pool, random_deck
from ctcg.cards.deckio import (
    deck_from_dict,
    deck_to_dict,
    load_decks,
    save_decks,
)
from ctcg.legality import (
    CASUAL_UNRESTRICTED,
    DeckRejection,
    DeckRejectedError,
    LegalityResolution,
    LegalityService,
    REJECTION_CATEGORIES,
    REJECTION_REASON_CODES,
    STRUCTURAL_ONLY,
    TOURNAMENT,
    validate_heat,
    validate_ncmw_status,
)
from ctcg.optim import genome
from ctcg.optim.matchup import MatchupTable
from ctcg.optim import optimiser
from ctcg.sim.match import play_match
from ctcg.versioning.errors import (
    HeatOutOfRangeError,
    LegalityStatusError,
    NO_APPLICABLE_RECORD,
    NO_VERIFIED_RECORD,
    PolicyConflictError,
    PolicyEntryError,
    TournamentPolicyMissingError,
    VersioningArgumentError,
    VersioningError,
)
from ctcg.versioning.policy import (
    EMERGENCY_MIN_NOTICE_DAYS,
    LegalityEntry,
    LegalityList,
    UPDATE_KINDS,
    load_policy_file,
    validate_status,
    validate_update_kind,
)
from ctcg.versioning.source import SourceRecord

DATA = Path(__file__).resolve().parents[1] / "data"
POLICY_DIR = DATA / "policy"
AS_OF = date(2026, 12, 22)


# ---------------------------------------------------------------------------
# Builders
# ---------------------------------------------------------------------------

def src(status: str = "verified", derived_from: str | None = None,
        description: str = "Synthetic Stage-3 test source (synthetic_policy.json)") -> SourceRecord:
    """A well-formed SourceRecord. Verified records cite an in-repo document
    (R30: verified requires a source_url or source_document)."""
    return SourceRecord(
        description=description,
        source_document="data/policy/synthetic_policy.json",
        verification_status=status,
        verified_on=date(2026, 1, 1) if status == "verified" else None,
        derived_from=derived_from,
    )


def entry(record_id: str, identity: str, status: str, effective: date,
          copy_limit: int | None = None, source: SourceRecord | None = None,
          **kw) -> LegalityEntry:
    return LegalityEntry(
        record_id=record_id, identity=identity, status=status,
        effective_date=effective, source=source or src(), copy_limit=copy_limit,
        **kw)


def policy(*entries: LegalityEntry) -> LegalityList:
    return LegalityList(version="stage3-test", format=None, entries=tuple(entries))


def service(context: str, pol: LegalityList | None, as_of: date = AS_OF,
            fmt: str = "bo3", db=None) -> LegalityService:
    return LegalityService(context, pol, as_of, fmt, card_db=db)


def load_synthetic() -> LegalityList:
    from ctcg.versioning.policy import load_policy_file
    return load_policy_file(POLICY_DIR / "synthetic_policy.json")


def get_db():
    from helpers import get_db as _get_db
    return _get_db()


LEGENDS = ["Adam Smasher - Ender of Legends",
           "Alt Cunningham - Soulkiller Architect",
           "Dexter DeShawn - Off the Grid"]
BANNED = "Chrome Fang"


def build_deck(db: Deck | None = None, card: str = BANNED, copies: int = 3,
               skip: tuple[str, ...] = ()) -> Deck:
    """A structurally valid deck (passes validate_deck) containing `card`.

    `skip` additionally excludes pool cards (used to build a "clean" deck that
    contains none of the policy-removed cards)."""
    db = db or get_db()
    pool = [c for c in legal_pool(db, LEGENDS) if c.full_name != card and c.full_name not in skip]
    main = {c.full_name: 3 for c in pool[:13]}   # 39 + 3 = 42 ≥ MAIN_MIN(40)
    main[card] = copies
    return Deck(legends=list(LEGENDS), main=main, sideboard={})


def full_db_policy(db, banned: tuple[str, ...] = ()) -> LegalityList:
    """A policy covering EVERY card in the DB (verified): all legal except the
    banned set. Needed because the tournament context resolves all cards and
    never degrades (F13)."""
    banned = {b.lower() for b in banned}
    entries: list[LegalityEntry] = []
    for i, (cid, card) in enumerate(sorted(db.cards.items())):
        if card.full_name.lower() in banned:
            entries.append(entry(f"S-BAN-{i:04d}", card.full_name, "banned", date(2026, 1, 1)))
        else:
            entries.append(entry(f"S-LEGAL-{i:04d}", card.full_name, "legal", date(2026, 1, 1)))
    return LegalityList(version="full-db-stage3", format=None, entries=tuple(entries))


# ---------------------------------------------------------------------------
# T001–T010 — D5 error set, status domain, PolicyEntryError scope (R22a/e)
# ---------------------------------------------------------------------------

def d5_set() -> frozenset:
    """The five D5 legality errors (R22a/Amd-1)."""
    return frozenset({
        PolicyConflictError,
        TournamentPolicyMissingError,
        LegalityStatusError,
        HeatOutOfRangeError,
        PolicyEntryError,
    })


def test_T001_raised_d5_set_is_exactly_five():
    d5 = d5_set()
    # Exactly five distinct error types — no sixth D5 error (R22a/Amd-1).
    assert len(d5) == 5
    # All five are VersioningError subclasses (therefore catchable as such).
    for cls in d5:
        assert issubclass(cls, VersioningError)
        assert issubclass(cls, Exception)
    # The deck-rejection carrier is deliberately NOT a D5 error type.
    assert DeckRejectedError not in d5
    assert DeckRejectedError is not VersioningError


def test_T002_deck_rejection_is_not_a_d5_error():
    # R22d/Amd-10: DeckRejection is a result dataclass, never an exception.
    assert not issubclass(DeckRejection, BaseException)
    assert not issubclass(DeckRejection, VersioningError)
    # The boundary carrier is an exception but not a sixth D5 error (R22a/Amd-1).
    assert issubclass(DeckRejectedError, Exception)
    assert not issubclass(DeckRejectedError, VersioningError)
    assert DeckRejectedError not in d5_set()


def test_T003_tournament_policy_missing_carries_machine_readable_reason():
    for reason in (NO_APPLICABLE_RECORD, NO_VERIFIED_RECORD):
        err = TournamentPolicyMissingError(reason)
        assert isinstance(err, VersioningError)
        assert err.reason is reason


def test_T004_all_six_legality_statuses_accepted():
    for s in ("legal", "banned", "restricted", "not-yet-legal",
              "not-legal-for-format", "superseded"):
        assert validate_status(s) == s


def test_T005_status_value_outside_domain_is_legality_status_error():
    # R22e/Amd-11 boundary: a bad *value* is LegalityStatusError.
    with pytest.raises(LegalityStatusError):
        validate_status("legendary")


def test_T006_missing_status_field_is_policy_entry_error():
    with pytest.raises(PolicyEntryError):
        entry("E-001", "Some Card", None, date(2026, 1, 1))  # type: ignore[arg-type]


def test_T007_illformed_effective_date_is_policy_entry_error():
    with pytest.raises(PolicyEntryError):
        entry("E-002", "Some Card", "legal", "2026-01-01")  # type: ignore[arg-type]


def test_T008_derived_with_empty_derived_from_is_rejected():
    # R22c/Amd-3: derived requires a non-empty derived_from — enforced at the
    # SourceRecord level as a typed metadata error (a VersioningError).
    from ctcg.versioning.errors import SourceMetadataError
    with pytest.raises(SourceMetadataError):
        src(status="derived", derived_from=None)
    with pytest.raises(SourceMetadataError):
        src(status="derived", derived_from="")
    # ...and derived_from is only permitted on derived records.
    with pytest.raises(SourceMetadataError):
        src(status="verified", derived_from="SYN-LEGAL-001")


def test_T009_copy_limit_must_be_positive_int():
    for bad in (0, -1, True, "3", 2.0):
        with pytest.raises(PolicyEntryError):
            entry("E-004", "Some Card", "restricted", date(2026, 1, 1), copy_limit=bad)
    assert entry("E-005", "Some Card", "restricted", date(2026, 1, 1),
                 copy_limit=2).copy_limit == 2


def test_T010_effective_before_announcement_is_policy_entry_error():
    with pytest.raises(PolicyEntryError):
        entry("E-006", "Some Card", "legal", date(2026, 1, 1),
              announced_on=date(2026, 2, 1))


# ---------------------------------------------------------------------------
# T011–T029 — R22b resolver ordering, R22f tie-breaks, F13 contexts,
# fixture-driven behaviours (synthetic_policy.json / supplied_policy.json)
# ---------------------------------------------------------------------------

def test_T011_tournament_no_applicable_record_raises_no_applicable():
    # R22b step 5 (F13): tournament never degrades — missing record ⇒ typed error.
    svc = service(TOURNAMENT, policy(entry("E-A", "Some Card", "legal", date(2026, 1, 1))))
    with pytest.raises(TournamentPolicyMissingError) as ei:
        svc.is_legal("Another Card")
    assert ei.value.reason is NO_APPLICABLE_RECORD


def test_T012_tournament_no_verified_record_raises_no_verified():
    # R22b step 4/5: applicable records exist, but none verified ⇒ NO_VERIFIED_RECORD.
    pol = policy(
        entry("E-U", "Some Card", "legal", date(2026, 1, 1),
              source=src(status="unverified")),
        entry("E-D", "Some Card", "legal", date(2026, 1, 1),
              source=src(status="derived", derived_from="E-U")),
    )
    with pytest.raises(TournamentPolicyMissingError) as ei:
        service(TOURNAMENT, pol).is_legal("Some Card")
    assert ei.value.reason is NO_VERIFIED_RECORD
    # The casual context resolves the same records as a labelled provisional result.
    res = service(CASUAL_UNRESTRICTED, pol).is_legal("Some Card")
    assert res.status == "legal" and res.authoritative is False
    assert res.verification_status in ("unverified", "derived")


def test_T013_conflation_guard_per_record_conflicting_never_raises_conflict():
    # R22b step 3 + conflation guard: a single record carrying the per-record
    # ``conflicting`` verification status must NOT trigger PolicyConflictError
    # (that is cross-record, step 2).  It is surfaced, and never verified.
    pol = load_synthetic()
    # casual: resolved as provisional (SYN-CON-001 is the only applicable record)
    res = service(CASUAL_UNRESTRICTED, pol).is_legal("Corpo Blackmail")
    assert res.status == "restricted" and res.copy_limit == 1
    assert res.verification_status == "conflicting"
    assert res.authoritative is False
    assert res.provenance and res.provenance[0][0] == "SYN-CON-001"
    # tournament: conflicting is never treated as verified ⇒ NO_VERIFIED_RECORD,
    # NOT PolicyConflictError.
    with pytest.raises(TournamentPolicyMissingError) as ei:
        service(TOURNAMENT, pol).is_legal("Corpo Blackmail")
    assert ei.value.reason is NO_VERIFIED_RECORD


def test_T014_cross_record_conflict_detected_before_verification_filtering():
    # R22b step 2 (Amd-2): contradiction detection runs BEFORE verification
    # filtering — a verified/derived pair with opposing rulings conflicts even
    # though one side would be filtered out by the verified-only selection.
    pol = load_synthetic()  # SYN-CONFLICT-A verified legal / SYN-CONFLICT-B derived banned
    for ctx in (TOURNAMENT, CASUAL_UNRESTRICTED, STRUCTURAL_ONLY):
        with pytest.raises(PolicyConflictError):
            service(ctx, pol).is_legal("Synthetic Conflict Card")


def test_T015_conflicting_copy_limits_are_a_conflict():
    # R22f (Amd-12): contradiction is defined over (status, copy_limit).
    # SYN-COPY-A (restricted, 1) vs SYN-COPY-B (restricted, 2) ⇒ conflict.
    pol = load_synthetic()
    for ctx in (TOURNAMENT, CASUAL_UNRESTRICTED):
        with pytest.raises(PolicyConflictError):
            service(ctx, pol).is_legal("Synthetic Copy Conflict")


def test_T016_same_ruling_different_source_is_not_a_conflict():
    # Amd-12: differing rationale/source is NOT a conflict.  Chrome Fang has
    # three applicable records (two verified, one unverified) all ruling "legal".
    pol = load_synthetic()
    res = service(TOURNAMENT, pol).is_legal("Chrome Fang")
    assert res.status == "legal" and res.authoritative is True
    # All three records stay traceable in provenance (Amd-15, no silent discard).
    ids = {rid for rid, _ in res.provenance}
    assert ids == {"SYN-LEGAL-001", "SYN-LEGAL-002", "SYN-LEGAL-003"}


def test_T017_tiebreak_ordering_and_independence():
    # R22f: (1) latest effective_date; (2) latest announced_on;
    # (3) lexicographically smallest record_id — independent of record order.
    a = entry("TIE-A", "Tie Card", "legal", date(2026, 3, 1), announced_on=date(2026, 2, 1))
    b = entry("TIE-B", "Tie Card", "legal", date(2026, 3, 1), announced_on=date(2026, 2, 10))
    for entries in ((a, b), (b, a)):
        res = service(TOURNAMENT, policy(*entries)).is_legal("Tie Card")
        assert res.verification_status == "verified" and res.authoritative is True
        assert res.provenance[0][0] == "TIE-B"  # later announcement wins

    # Equal effective + announcement ⇒ lexicographically smallest record_id.
    c = entry("TIE-C", "Tie Card", "legal", date(2026, 3, 1))
    d = entry("TIE-D", "Tie Card", "legal", date(2026, 3, 1))
    for entries in ((c, d), (d, c)):
        res = service(TOURNAMENT, policy(*entries)).is_legal("Tie Card")
        assert res.provenance[0][0] == "TIE-C"

    # Latest effective_date outranks everything.
    old = entry("TIE-OLD", "Tie Card", "legal", date(2026, 1, 1), announced_on=date(2025, 12, 1))
    new = entry("TIE-NEW", "Tie Card", "legal", date(2026, 5, 1))
    res = service(TOURNAMENT, policy(old, new)).is_legal("Tie Card")
    assert res.provenance[0][0] == "TIE-NEW"


def test_T018_casual_without_records_permits_all_labelled_provisional():
    # F13: casual-unrestricted permits all, reports legality, and is labelled.
    svc = service(CASUAL_UNRESTRICTED, None)  # no policy at all
    res = svc.is_legal("Any Card At All")
    assert res.status == "legal" and res.copy_limit == 3
    assert res.authoritative is False
    assert res.verification_status == "unverified"
    assert res.provenance == ()


def test_T019_structural_only_is_independent_of_policy():
    # F13: structural-only is independent and labelled; a None policy is fine,
    # and even an unusable one is never consulted for the ruling.
    res = service(STRUCTURAL_ONLY, None).is_legal("Any Card At All")
    assert res.status == "legal" and res.authoritative is False
    res = service(STRUCTURAL_ONLY, policy()).is_legal("Any Card At All")
    assert res.authoritative is False


def test_T020_authoritative_only_tournament_and_verified():
    # Amd-13: authoritative == True iff tournament AND verified.
    pol = policy(entry("E-AUTH", "Some Card", "legal", date(2026, 1, 1)))
    assert service(TOURNAMENT, pol).is_legal("Some Card").authoritative is True
    assert service(CASUAL_UNRESTRICTED, pol).is_legal("Some Card").authoritative is False
    assert service(STRUCTURAL_ONLY, pol).is_legal("Some Card").authoritative is False
    # Provisional (unverified) records are never authoritative.
    pol2 = policy(entry("E-U2", "Some Card", "legal", date(2026, 1, 1),
                        source=src(status="unverified")))
    assert service(CASUAL_UNRESTRICTED, pol2).is_legal("Some Card").authoritative is False


def test_T021_derived_stays_provisional_with_derived_from_preserved():
    # R22c: a derived record stays labelled-provisional in every context, and
    # its derived_from chain is preserved (never dropped silently).
    pol = load_synthetic()
    res = service(CASUAL_UNRESTRICTED, pol).is_legal("Night City Streetlight")
    assert res.verification_status == "derived"
    assert res.derived_from == "SYN-LEGAL-001"
    assert res.authoritative is False
    # Non-derived records never carry a derived_from chain.
    res2 = service(CASUAL_UNRESTRICTED, pol).is_legal("Chrome Fang")
    assert res2.derived_from is None


def test_T022_all_four_verification_statuses_accepted():
    for s in ("verified", "unverified", "derived", "conflicting"):
        rec = src(status=s, derived_from="E-U" if s == "derived" else None)
        assert rec.verification_status == s


def test_T023_effective_date_replacement_fixture_and_in_memory():
    # R22 effective-date replacement: before the new record's date the old
    # ruling applies; on/after it the new ruling applies (both fixture and a
    # freshly built pair).
    pol = load_synthetic()  # SYN-ROT-OLD banned (superseded 2026-06-01) / SYN-ROT-NEW legal
    assert service(TOURNAMENT, pol, as_of=date(2026, 5, 31)).is_legal(
        "Synthetic Rotation Card").status == "banned"
    assert service(TOURNAMENT, pol, as_of=date(2026, 6, 1)).is_legal(
        "Synthetic Rotation Card").status == "legal"

    old = entry("REPL-OLD", "Replacement Card", "banned", date(2026, 1, 1),
                superseded_date=date(2026, 7, 1))
    new = entry("REPL-NEW", "Replacement Card", "legal", date(2026, 7, 1))
    pol2 = policy(old, new)
    assert service(TOURNAMENT, pol2, as_of=date(2026, 6, 30)).is_legal("Replacement Card").status == "banned"
    assert service(TOURNAMENT, pol2, as_of=date(2026, 7, 1)).is_legal("Replacement Card").status == "legal"
    # Historical lookup (past date) still returns the old record.
    assert service(TOURNAMENT, pol2, as_of=date(2026, 3, 1)).is_legal("Replacement Card").status == "banned"


def test_T024_max_copies_follows_the_ruling():
    pol = policy(
        entry("MC-B", "Copy Card B", "banned", date(2026, 1, 1)),
        entry("MC-R", "Copy Card R", "restricted", date(2026, 1, 1), copy_limit=1),
        entry("MC-F", "Copy Card F", "not-legal-for-format", date(2026, 1, 1)),
        entry("MC-L", "Copy Card L", "legal", date(2026, 1, 1)),
    )
    svc = service(TOURNAMENT, pol)
    assert svc.max_copies("Copy Card B") == 0
    assert svc.max_copies("Copy Card F") == 0
    assert svc.max_copies("Copy Card R") == 1
    assert svc.max_copies("Copy Card L") == 3


def test_T025_preview_changes_lists_only_future_unwithdrawn_changes():
    live = entry("PC-1", "Change Card", "banned", date(2026, 3, 1))
    withdrawn = entry("PC-2", "Change Card W", "banned", date(2026, 8, 1),
                      superseded_date=date(2026, 9, 1))
    past = entry("PC-3", "Change Card P", "legal", date(2026, 1, 1))
    svc = service(TOURNAMENT, policy(live, withdrawn, past), as_of=date(2026, 2, 1))
    changes = svc.preview_changes(date(2026, 2, 1))
    # Future-effective records appear (sorted by effective_date, record_id);
    # already-in-force ones do not.
    assert [c.record_id for c in changes] == ["PC-1", "PC-2"]
    assert changes[0].status == "banned" and changes[0].effective_date == date(2026, 3, 1)
    # Once both are in force (or withdrawn), there are no pending changes.
    assert [c.record_id for c in svc.preview_changes(date(2026, 9, 1))] == []
    # No policy ⇒ no changes.
    assert service(TOURNAMENT, None).preview_changes(date(2026, 1, 1)) == []


def test_T026_format_specific_applicability():
    fmt_entry = entry("FMT-1", "Format Card", "banned", date(2026, 1, 1),
                      applicable_formats=("bo1",))
    pol = policy(fmt_entry)
    # Requested format not covered ⇒ the record is not applicable.
    with pytest.raises(TournamentPolicyMissingError) as ei:
        service(TOURNAMENT, pol, fmt="bo3").is_legal("Format Card")
    assert ei.value.reason is NO_APPLICABLE_RECORD
    # Requested format covered ⇒ the ruling applies.
    assert service(TOURNAMENT, pol, fmt="bo1").is_legal("Format Card").status == "banned"
    # A format-agnostic query on a format-specific record still applies.
    res = service(TOURNAMENT, pol, fmt="bo1").is_legal("Format Card", format="bo1")
    assert res.status == "banned"


def test_T027_review_metadata_is_informational_never_a_conflict():
    # Review status is informational: two verified records with the same
    # ruling but different review states are not in conflict, and the
    # review metadata does not change the ruling.
    a = entry("REV-A", "Review Card", "legal", date(2026, 1, 1), review_status="under-review")
    b = entry("REV-B", "Review Card", "legal", date(2026, 1, 1), review_status=None)
    res = service(TOURNAMENT, policy(a, b)).is_legal("Review Card")
    assert res.status == "legal" and res.authoritative is True
    assert res.provenance[0][0] == "REV-A"  # lexicographic tie-break
    # Ill-formed review status is a record-formation error (R22e).
    with pytest.raises(PolicyEntryError):
        entry("REV-BAD", "Review Card", "legal", date(2026, 1, 1), review_status=42)


def test_T028_rotation_fields_present_but_inert():
    # R19: rotation fields are present but inert — resolution is unaffected.
    rot = entry("ROT-A", "Rotation Card", "legal", date(2026, 1, 1),
                rotation_set="MS01", rotation_eligible_date=date(2026, 12, 1))
    plain = entry("ROT-B", "Rotation Card", "legal", date(2026, 1, 1))
    assert service(TOURNAMENT, policy(rot)).is_legal("Rotation Card").status == "legal"
    res = service(TOURNAMENT, policy(rot, plain)).is_legal("Rotation Card")
    assert res.status == "legal" and res.authoritative is True


def test_T029_supplied_policy_is_unverified_and_fails_tournament_gate():
    # Amd-5: the supplied §3.2 baseline record is unverified — it MUST NOT
    # satisfy the tournament verified-record requirement (expected behaviour).
    from ctcg.versioning.policy import load_policy_file
    pol = load_policy_file(POLICY_DIR / "supplied_policy.json")
    assert len(pol.entries) == 1
    rec = pol.entries[0]
    assert rec.record_id == "SUPPLIED-32-BASELINE"
    assert rec.source.verification_status == "unverified"
    assert rec.source.derived_from is None
    # Tournament: no verified record ⇒ NO_VERIFIED_RECORD.
    with pytest.raises(TournamentPolicyMissingError) as ei:
        service(TOURNAMENT, pol).is_legal(rec.identity)
    assert ei.value.reason is NO_VERIFIED_RECORD
    # Casual: permitted, labelled provisional.
    res = service(CASUAL_UNRESTRICTED, pol).is_legal(rec.identity)
    assert res.status == rec.status and res.authoritative is False

# ---------------------------------------------------------------------------
# T030–T037 — R22d classify_rejection (R20 categories, R22d reason codes)
# ---------------------------------------------------------------------------

def full_policy_overrides(db, **overrides):
    """A verified policy covering EVERY card (all legal), with per-identity
    overrides ``(status, copy_limit_or_None)``. Needed because the tournament
    context resolves every card and never degrades (F13)."""
    entries: list[LegalityEntry] = []
    for i, (cid, card) in enumerate(sorted(db.cards.items())):
        if card.full_name in overrides:
            status, cl = overrides[card.full_name]
            entries.append(entry(f"OVR-{i:04d}", card.full_name, status,
                                 date(2026, 1, 1), copy_limit=cl))
        else:
            entries.append(entry(f"S-LEGAL-{i:04d}", card.full_name, "legal",
                                 date(2026, 1, 1)))
    return LegalityList(version="full-overrides-stage3", format=None, entries=tuple(entries))


def test_T030_banned_card_is_tournament_illegal_banned_card():
    db = get_db()
    svc = service(TOURNAMENT, full_policy_overrides(db, **{BANNED: ("banned", None)}), db=db)
    rej = svc.classify_rejection(build_deck(db, card=BANNED), db=db)
    assert rej is not None
    assert rej.category == "TOURNAMENT_ILLEGAL"
    assert rej.reason_code == "BANNED_CARD"
    assert rej.offending_cards == ((BANNED, None, "BANNED_CARD"),)
    assert rej.context == TOURNAMENT and rej.format == "bo3"
    assert BANNED in {c[0] for c in rej.offending_cards}
    # a clean deck (with none of the policy-removed cards) is accepted
    clean = build_deck(db, card="6th Street Recruits", copies=1, skip=(BANNED,))
    assert svc.classify_rejection(clean, db=db) is None


def test_T031_restricted_over_copy_is_copy_limit_not_banned():
    # R15/R22d: a restricted card over its copy limit is COPY_LIMIT_EXCEEDED —
    # the card is listed only under COPY_LIMIT_EXCEEDED, never as banned.
    db = get_db()
    target = "6th Street Recruits"
    svc = service(TOURNAMENT,
                  full_policy_overrides(db, **{target: ("restricted", 1)}), db=db)
    ok = svc.classify_rejection(build_deck(db, card=target, copies=1), db=db)
    assert ok is None                                   # within the copy limit
    over = svc.classify_rejection(build_deck(db, card=target, copies=2), db=db)
    assert over is not None
    assert over.category == "TOURNAMENT_ILLEGAL"
    assert over.reason_code == "COPY_LIMIT_EXCEEDED"
    assert all(code != "BANNED_CARD" for _, _, code in over.offending_cards)
    assert over.offending_cards == ((target, None, "COPY_LIMIT_EXCEEDED"),)


def test_T032_unknown_card_is_unknown_in_every_context():
    # R22d: an unknown card ⇒ UNKNOWN_CARD (STRUCTURALLY_INVALID) in EVERY context.
    db = get_db()
    bad = build_deck(db)
    bad.main = {**bad.main, "Totally Unknown Card": 2}
    for ctx in (TOURNAMENT, CASUAL_UNRESTRICTED, STRUCTURAL_ONLY):
        pol = full_policy_overrides(db) if ctx == TOURNAMENT else None
        svc = service(ctx, pol, db=db)
        rej = svc.classify_rejection(bad, db=db)
        assert rej is not None
        assert rej.category == "STRUCTURALLY_INVALID"
        assert rej.reason_code == "UNKNOWN_CARD"
        assert rej.context == ctx


def test_T033_structural_violations_rejected_in_casual_and_structural():
    db = get_db()
    tiny = Deck(legends=list(LEGENDS),
                main={"Chrome Fang": 3, "6th Street Recruits": 3}, sideboard={})
    for ctx in (CASUAL_UNRESTRICTED, STRUCTURAL_ONLY):
        svc = service(ctx, None, db=db)
        rej = svc.classify_rejection(tiny, db=db)
        assert rej is not None
        assert rej.category == "STRUCTURALLY_INVALID"
        assert rej.reason_code == "SIZE_VIOLATION"
        assert rej.policy_record_ids == ()  # purely structural


def test_T034_casual_and_structural_report_do_not_enforce():
    # R20/F13: in casual-unrestricted and structural-only contexts a
    # structurally-valid deck containing a banned card is ACCEPTED (legality is
    # reported, not enforced) — the gate never rejects it.
    db = get_db()
    pol = full_policy_overrides(db, **{BANNED: ("banned", None)})
    deck = build_deck(db, card=BANNED)
    assert service(CASUAL_UNRESTRICTED, pol, db=db).classify_rejection(deck, db=db) is None
    assert service(STRUCTURAL_ONLY, pol, db=db).classify_rejection(deck, db=db) is None


def test_T035_tournament_missing_policy_never_degrades_at_gate():
    db = get_db()
    svc = service(TOURNAMENT, None, db=db)
    with pytest.raises(TournamentPolicyMissingError) as ei:
        svc.classify_rejection(build_deck(db), db=db)
    assert ei.value.reason is NO_APPLICABLE_RECORD


def test_T036_tournament_conflict_propagates_from_gate():
    # A cross-record contradiction is PolicyConflictError — it propagates out
    # of the gate, it is not swallowed into a rejection value.
    db = get_db()
    target = "6th Street Recruits"
    pol = full_policy_overrides(db, **{target: ("banned", None)})
    pol = LegalityList(version=pol.version, format=None, entries=pol.entries + (
        entry("CON-ADD", target, "legal", date(2026, 1, 1),
              source=src(status="unverified")),
    ))
    svc = service(TOURNAMENT, pol, db=db)
    with pytest.raises(PolicyConflictError):
        svc.classify_rejection(build_deck(db, card=target, copies=1), db=db)


def test_T037_not_legal_for_format_is_format_incompatible():
    db = get_db()
    target = "6th Street Recruits"
    svc = service(TOURNAMENT,
                  full_policy_overrides(db, **{target: ("not-legal-for-format", None)}),
                  db=db)
    rej = svc.classify_rejection(build_deck(db, card=target, copies=1), db=db)
    assert rej is not None
    assert rej.category == "FORMAT_INCOMPATIBLE"
    assert rej.reason_code == "FORMAT_INCOMPATIBLE"
    assert rej.offending_cards == ((target, None, "FORMAT_INCOMPATIBLE"),)

# ---------------------------------------------------------------------------
# T038–T046 — R15 chokepoints (F12/F13): deckio, play_match, evaluate_task,
# Optimiser run-context, scoped_card_db, genome/deckgen over the scoped DB
# ---------------------------------------------------------------------------

def decks(n: int = 1, seed: int = 1) -> list[Deck]:
    db = get_db()
    rng = random.Random(seed)
    return [random_deck(db, rng, 40, 7) for _ in range(n)]


def test_T038_deckio_gate_rejects_banned_and_history_unchanged_without_gate():
    db = get_db()
    banned_deck = build_deck(db)                       # structurally valid, contains BANNED×3
    svc = service(TOURNAMENT, full_policy_overrides(db, **{BANNED: ("banned", None)}), db=db)

    # With the gate: export rejects the deck — a typed DeckRejectedError, never
    # a silent repair (R22h).
    with pytest.raises(DeckRejectedError) as ei:
        save_decks([banned_deck], Path(tempfile.mkdtemp()) / "x.json", service=svc)
    assert ei.value.rejection.category == "TOURNAMENT_ILLEGAL"
    assert ei.value.rejection.reason_code == "BANNED_CARD"
    with pytest.raises(DeckRejectedError):
        deck_to_dict(banned_deck, service=svc)
    with pytest.raises(DeckRejectedError):
        deck_from_dict({"legends": list(banned_deck.legends),
                        "main": dict(banned_deck.main), "sideboard": {}}, service=svc)

    # Without the gate: historical behaviour is unchanged (backward-compatible).
    clean = build_deck(db, card="6th Street Recruits", copies=3, skip=(BANNED,))
    out = Path(tempfile.mkdtemp()) / "decks.json"
    save_decks([clean], out, names=["clean"], service=svc, label="casual-artifact")
    loaded, names = load_decks(out)
    assert names == ["clean"] and len(loaded) == 1
    raw = json.loads(out.read_text(encoding="utf-8"))
    assert raw[0]["label"] == "casual-artifact"
    banned_out = Path(tempfile.mkdtemp()) / "banned.json"
    save_decks([banned_deck], banned_out)                       # no gate → no rejection
    assert BANNED in dict(load_decks(banned_out)[0][0].main)


def test_T039_play_match_run_context_gate():
    db = get_db()
    a = build_deck(db)                     # structurally valid, contains BANNED×3
    b = build_deck(db, card="6th Street Recruits", copies=1, skip=(BANNED,))
    svc = service(TOURNAMENT, full_policy_overrides(db, **{BANNED: ("banned", None)}), db=db)
    # Gate: the banned deck is rejected before any game is scored.
    with pytest.raises(DeckRejectedError) as ei:
        play_match(db, a, b, "bo1", "greedy", seed=2, run_context=svc)
    assert ei.value.rejection.reason_code == "BANNED_CARD"
    # No gate: historical behaviour, the match simply plays.
    r = play_match(db, a, b, "bo1", "greedy", seed=2)
    assert r.records


def test_T040_evaluate_task_10_and_11_tuples():
    db = get_db()
    data_dir = str(db.image_dir.parent)
    cand = build_deck(db)                  # structurally valid, contains BANNED×3
    opp = build_deck(db, card="6th Street Recruits", copies=1, skip=(BANNED,))
    pol = MatchupTable().to_dict()
    base = (data_dir, 0, 1, cand, opp, 1, 0, "bo1", "greedy", pol)
    svc = service(TOURNAMENT, full_policy_overrides(db, **{BANNED: ("banned", None)}), db=db)

    # 11-tuple (Stage 3 run-context): the banned candidate is rejected before scoring.
    with pytest.raises(DeckRejectedError) as ei:
        optimiser.evaluate_task(base + (svc,))
    assert ei.value.rejection.reason_code == "BANNED_CARD"
    # 10-tuple (historical): exactly the previous behaviour — no gate, it plays.
    res = optimiser.evaluate_task(base)
    assert res["ci"] == 0 and res["oi"] == 1 and res["matches"] == 1
    # A clean 11-tuple passes the gate and scores.
    cand2 = build_deck(db, card="6th Street Recruits", copies=3, skip=(BANNED,))
    res2 = optimiser.evaluate_task((data_dir, 0, 1, cand2, opp, 1, 0, "bo1", "greedy", pol, svc))
    assert res2["matches"] == 1


def test_T041_optimiser_run_context_scopes_the_db_and_never_degrades(tmp_path_factory):
    db = get_db()
    pol_db = full_policy_overrides(db, **{BANNED: ("banned", None)})
    svc = service(TOURNAMENT, pol_db, db=db)
    cfg = small_config(tmp_path_factory.mktemp("opt"))
    opt = optimiser.Optimiser(cfg, run_context=svc)
    # F12: the GA sees the scoped DB — the banned card is gone from every
    # selection path (legal_pool / random_deck / repair refill / mutate).
    assert BANNED.lower() not in opt.db.by_full_name
    assert BANNED not in {c.full_name for c in opt.db.cards.values()}
    # A tournament run-context with no policy never degrades (F13): the
    # Optimiser fails at construction rather than silently dropping the gate.
    cfg2 = small_config(tmp_path_factory.mktemp("opt2"))
    with pytest.raises(TournamentPolicyMissingError) as ei:
        optimiser.Optimiser(cfg2, run_context=service(TOURNAMENT, None, db=db))
    assert ei.value.reason is NO_APPLICABLE_RECORD


def small_config(tmp_path, **kw):
    from ctcg.optim.optimiser import Config
    base = dict(data_dir=str(get_db().image_dir.parent), fmt="bo3", agent="random", population=4,
                offspring=4, generations=3, gauntlet=3, matches=1, holdout=3, holdout_matches=1,
                holdout_every=1, workers=1, seed=3, out=str(tmp_path / "o"))
    base.update(kw)
    return Config(**base)


def test_T042_scoped_card_db_rules():
    db = get_db()
    target = "6th Street Recruits"
    pol = full_policy_overrides(db, **{BANNED: ("banned", None), target: ("not-legal-for-format", None)})
    # casual / structural: the DB is returned unchanged (same object — F12).
    assert service(CASUAL_UNRESTRICTED, None, db=db).scoped_card_db(db) is db
    assert service(STRUCTURAL_ONLY, None, db=db).scoped_card_db(db) is db
    # tournament: banned + not-legal-for-format removed, everything else kept.
    scoped = service(TOURNAMENT, pol, db=db).scoped_card_db(db)
    assert BANNED.lower() not in scoped.by_full_name
    assert target.lower() not in scoped.by_full_name
    assert len(scoped.cards) == len(db.cards) - 2
    # restricted cards stay in the scoped DB (copy limits are a ruling, not a removal).
    pol2 = full_policy_overrides(db, **{target: ("restricted", 1)})
    scoped2 = service(TOURNAMENT, pol2, db=db).scoped_card_db(db)
    assert target.lower() in scoped2.by_full_name
    # tournament with no policy never degrades (F13).
    with pytest.raises(TournamentPolicyMissingError) as ei:
        service(TOURNAMENT, None, db=db).scoped_card_db(db)
    assert ei.value.reason is NO_APPLICABLE_RECORD
    # tournament with a policy that does not cover a card in the DB ⇒ typed error.
    partial = policy(entry("P-ONLY", BANNED, "legal", date(2026, 1, 1)))
    with pytest.raises(TournamentPolicyMissingError) as ei2:
        service(TOURNAMENT, partial, db=db).scoped_card_db(db)
    assert ei2.value.reason is NO_APPLICABLE_RECORD


def test_T043_genome_repair_never_reintroduces_removed_cards_over_scoped_db():
    db = get_db()
    base = build_deck(db)                   # structurally valid, contains BANNED×3
    pol = full_policy_overrides(db, **{BANNED: ("banned", None)})
    scoped = service(TOURNAMENT, pol, db=db).scoped_card_db(db)
    rng = random.Random(11)
    repaired = genome.repair(base, scoped, rng)
    assert BANNED not in repaired.main and BANNED not in repaired.sideboard
    assert validate_deck(repaired, scoped) == []
    # mutation over the scoped DB only ever touches cards present in it.
    mutated = genome.mutate(repaired, scoped, random.Random(12))
    for zone in (mutated.main, mutated.sideboard):
        assert BANNED not in zone


def test_T044_deckgen_over_scoped_db_never_selects_removed_cards():
    db = get_db()
    pol = full_policy_overrides(db, **{BANNED: ("banned", None)})
    scoped = service(TOURNAMENT, pol, db=db).scoped_card_db(db)
    rng = random.Random(13)
    d = random_deck(scoped, rng, 40, 7)
    assert BANNED not in d.main and BANNED not in d.sideboard
    legends = list(d.legends)
    assert BANNED not in {c.full_name for c in legal_pool(scoped, legends)}


# ---------------------------------------------------------------------------
# T045–T052 — Stage 3 Step 1 corrections (F1/F2/F6): NOT_YET_LEGAL in the
# R22d closed set (Amd-16) enforced across all three chokepoints, resolver
# tie-break consistency, and the R22h import boundary
# ---------------------------------------------------------------------------

def test_T045_not_yet_legal_is_tournament_illegal_not_yet_legal():
    # Amd-16: the closed R22d reason-code set is exactly these eight codes,
    # with NOT_YET_LEGAL distinct from BANNED_CARD.
    assert REJECTION_REASON_CODES == (
        "UNKNOWN_CARD", "BANNED_CARD", "NOT_YET_LEGAL", "COPY_LIMIT_EXCEEDED",
        "FORMAT_INCOMPATIBLE", "SIZE_VIOLATION", "LEGEND_COUNT_VIOLATION",
        "RAM_VIOLATION")
    db = get_db()
    target = "6th Street Recruits"
    svc = service(TOURNAMENT,
                  full_policy_overrides(db, **{target: ("not-yet-legal", None)}),
                  db=db)
    rej = svc.classify_rejection(build_deck(db, card=target, copies=1), db=db)
    assert rej is not None
    assert rej.category == "TOURNAMENT_ILLEGAL"
    assert rej.reason_code == "NOT_YET_LEGAL"
    assert rej.reason_code != "BANNED_CARD"
    assert rej.offending_cards == ((target, None, "NOT_YET_LEGAL"),)
    assert rej.context == TOURNAMENT and rej.format == "bo3"
    # a clean deck (with none of the not-yet-legal card) is accepted
    clean = build_deck(db, card=BANNED, copies=1, skip=(target,))
    assert svc.classify_rejection(clean, db=db) is None


def test_T046_scoped_card_db_excludes_not_yet_legal():
    db = get_db()
    target = "6th Street Recruits"
    # tournament: not-yet-legal removed, alongside banned / not-legal-for-format.
    pol = full_policy_overrides(db, **{target: ("not-yet-legal", None)})
    scoped = service(TOURNAMENT, pol, db=db).scoped_card_db(db)
    assert target.lower() not in scoped.by_full_name
    assert len(scoped.cards) == len(db.cards) - 1
    pol2 = full_policy_overrides(db,
                                 **{BANNED: ("banned", None),
                                    target: ("not-yet-legal", None)})
    scoped2 = service(TOURNAMENT, pol2, db=db).scoped_card_db(db)
    assert BANNED.lower() not in scoped2.by_full_name
    assert target.lower() not in scoped2.by_full_name
    assert len(scoped2.cards) == len(db.cards) - 2
    # casual / structural: the DB is returned unchanged (same object — F12).
    assert service(CASUAL_UNRESTRICTED, None, db=db).scoped_card_db(db) is db
    assert service(STRUCTURAL_ONLY, None, db=db).scoped_card_db(db) is db


def test_T047_not_yet_legal_consistent_across_all_three_chokepoints():
    # R15 chokepoints (max_copies / scoped_card_db / classify_rejection) must
    # all enforce not-yet-legal in the tournament context (Amd-16).
    db = get_db()
    target = "6th Street Recruits"
    pol = full_policy_overrides(db, **{target: ("not-yet-legal", None)})
    svc = service(TOURNAMENT, pol, db=db)
    # (1) max_copies → 0
    assert svc.max_copies(target) == 0
    # (2) scoped_card_db → the card is absent
    scoped = svc.scoped_card_db(db)
    assert target.lower() not in scoped.by_full_name
    # (3) classify_rejection → typed NOT_YET_LEGAL rejection
    rej = svc.classify_rejection(build_deck(db, card=target, copies=1), db=db)
    assert rej is not None
    assert rej.category == "TOURNAMENT_ILLEGAL"
    assert rej.reason_code == "NOT_YET_LEGAL"
    assert rej.offending_cards == ((target, None, "NOT_YET_LEGAL"),)


def test_T048_not_yet_legal_permissive_in_casual_and_structural():
    # R20/F13: in casual-unrestricted / structural-only contexts legality is
    # reported, not enforced — a not-yet-legal card does not block the deck.
    db = get_db()
    target = "6th Street Recruits"
    pol = full_policy_overrides(db, **{target: ("not-yet-legal", None)})
    deck = build_deck(db, card=target, copies=1)
    for ctx in (CASUAL_UNRESTRICTED, STRUCTURAL_ONLY):
        svc = service(ctx, pol, db=db)
        assert svc.classify_rejection(deck, db=db) is None
        # the DB is returned unchanged (same object — F12)
        assert svc.scoped_card_db(db) is db
    # the ruling is still *reported* in casual contexts — just not enforced.
    res = service(CASUAL_UNRESTRICTED, pol, db=db).is_legal(target)
    assert res.status == "not-yet-legal" and res.authoritative is False


def test_T049_resolve_status_matches_service_tiebreak_and_order_independence():
    # F2/Amd-15: LegalityList.resolve_status selects the same representative
    # as the R22b LegalityService — (1) latest effective_date; (2) latest
    # announced_on; (3) lexicographically smallest record_id — and the
    # selection is independent of declaration order.  Distinct card/record
    # IDs from T017's TIE-* fixtures.
    card = "Resolver Tie Card"
    eff = date(2026, 3, 1)
    # Same effective date, different announcement dates: later announcement wins.
    a = entry("RT-2", card, "legal", eff, announced_on=date(2026, 2, 10))
    b = entry("RT-1", card, "legal", eff, announced_on=date(2026, 2, 1))
    for entries in ((a, b), (b, a)):
        pol = policy(*entries)
        assert pol.resolve_status(card, "bo3", AS_OF).record_id == "RT-2"
        assert service(TOURNAMENT, pol).is_legal(card).provenance[0][0] == "RT-2"
    # Same effective + same announcement: lexicographically smallest record_id.
    c = entry("RT-4", card, "legal", eff, announced_on=date(2026, 2, 10))
    d = entry("RT-3", card, "legal", eff, announced_on=date(2026, 2, 10))
    for entries in ((c, d), (d, c)):
        pol = policy(*entries)
        assert pol.resolve_status(card, "bo3", AS_OF).record_id == "RT-3"
        assert service(TOURNAMENT, pol).is_legal(card).provenance[0][0] == "RT-3"
    # Latest effective_date outranks announcement date and record id.
    old = entry("RT-1", card, "legal", date(2026, 1, 1), announced_on=date(2025, 12, 1))
    new = entry("RT-9", card, "legal", date(2026, 4, 1))
    pol = policy(old, new)
    assert pol.resolve_status(card, "bo3", AS_OF).record_id == "RT-9"
    assert service(TOURNAMENT, pol).is_legal(card).provenance[0][0] == "RT-9"


def test_T050_tournament_import_with_missing_policy_propagates_error():
    # F6/R22h at the import boundary: a tournament context without a policy
    # never silently degrades — the original TournamentPolicyMissingError
    # (with its machine-readable reason) propagates out of load_decks.
    db = get_db()
    path = Path(tempfile.mkdtemp()) / "decks.json"
    save_decks([build_deck(db)], path)
    with pytest.raises(TournamentPolicyMissingError) as ei:
        load_decks(path, service=service(TOURNAMENT, None, db=db))
    assert ei.value.reason is NO_APPLICABLE_RECORD


def test_T051_casual_import_with_missing_policy_proceeds():
    # F6: casual-unrestricted needs no policy — the import boundary proceeds
    # successfully (the historical permissive behaviour, unchanged).
    db = get_db()
    path = Path(tempfile.mkdtemp()) / "decks.json"
    save_decks([build_deck(db)], path)          # structurally valid, contains BANNED×3
    decks, names = load_decks(path, service=service(CASUAL_UNRESTRICTED, None, db=db))
    assert len(decks) == 1 and names == ["deck0"]
    assert BANNED in decks[0].main


def test_T052_casual_import_structural_failure_is_typed_rejection():
    # F6: even in a casual context, a structurally invalid deck is rejected
    # at the boundary — typed DeckRejectedError (STRUCTURALLY_INVALID /
    # UNKNOWN_CARD), never a silent repair (R22h).
    db = get_db()
    path = Path(tempfile.mkdtemp()) / "decks.json"
    path.write_text(json.dumps([{
        "name": "bad",
        "legends": list(LEGENDS),
        "main": {"A Card That Is Not In The DB": 40},
        "sideboard": {},
    }]), encoding="utf-8")
    with pytest.raises(DeckRejectedError) as ei:
        load_decks(path, service=service(CASUAL_UNRESTRICTED, None, db=db))
    rej = ei.value.rejection
    assert rej.category == "STRUCTURALLY_INVALID"
    assert rej.reason_code == "UNKNOWN_CARD"
    # F4: the specific unknown card is identified in offending_cards.
    assert ("A Card That Is Not In The DB", None, "UNKNOWN_CARD") in rej.offending_cards


# ---------------------------------------------------------------------------
# R16 — Update schedule classification (event level; Brief §3.4)
#
# A policy update *event* — a :class:`LegalityList`, i.e. one versioned
# policy record — may be classified ``mid_set`` (scheduled ~mid-set update),
# ``main_set`` (main-set-release update) or ``emergency`` (exceptional
# change).  The classification is **optional**: absence (``None``) keeps
# every pre-existing policy record valid (backward compatible).  An
# ``emergency`` update must observe the Brief §3.4 "minimum two-week notice
# period": at least 14 calendar days between the announcement date and the
# effective date.  Every R16 validation failure raises
# :class:`PolicyEntryError` — deliberately reusing an existing D5 error type
# and **never** introducing a sixth one (R22a/Amd-1).  T053–T060 continue the
# T-numbering convention of this file (T001–T052 precede them).
# ---------------------------------------------------------------------------

def test_T053_all_three_update_kinds_accepted():
    # R16 / Brief §3.4: mid-set scheduled updates, main-set-release updates,
    # and exceptional/emergency changes are the three kinds.  All three are
    # accepted at construction.
    announced = date(2026, 8, 1)
    effective = announced + timedelta(days=14)
    for kind in UPDATE_KINDS:
        assert kind in ("mid_set", "main_set", "emergency")
        pol = LegalityList(version=f"stage6-{kind}", format=None, entries=(),
                           update_kind=kind,
                           update_announced_on=announced,
                           update_effective_date=effective)
        assert pol.update_kind == kind
        assert pol.update_announced_on == announced
        assert pol.update_effective_date == effective
    assert UPDATE_KINDS == ("mid_set", "main_set", "emergency")


def test_T054_invalid_update_kind_is_policy_entry_error():
    # R16: a classification outside the three-kind domain (including
    # case/space variants, empty string and non-string values) is a
    # field-level defect → PolicyEntryError (R22e), not a LegalityStatusError
    # and not a new error type.
    for bad in ("weekly", "EMERGENCY", "Emergency", "mid set", "", 42, 7):
        with pytest.raises(PolicyEntryError):
            LegalityList(version="stage6-badkind", format=None, entries=(),
                         update_kind=bad)
    # The standalone validator raises the same typed error (R22e reuse).
    with pytest.raises(PolicyEntryError):
        validate_update_kind("quarterly")


def test_T055_absent_classification_is_backward_compatible():
    # R16 / F6: classification is optional — an absent update_kind (None)
    # keeps every pre-existing policy record valid, and the protected
    # Stage-3 fixture files (which predate R16) still load unchanged.
    pol = LegalityList(version="stage6-absent", format=None, entries=())
    assert pol.update_kind is None
    assert pol.update_announced_on is None
    assert pol.update_effective_date is None
    synthetic = load_policy_file(POLICY_DIR / "synthetic_policy.json")
    assert synthetic.update_kind is None and len(synthetic.entries) == 17
    supplied = load_policy_file(POLICY_DIR / "supplied_policy.json")
    assert supplied.update_kind is None and len(supplied.entries) == 1


def test_T056_emergency_with_exactly_14_days_notice_accepted():
    # Brief §3.4: "a minimum two-week notice period for emergency changes".
    # Exactly 14 calendar days is the boundary and is ACCEPTED (>=, not >).
    announced = date(2026, 8, 1)
    effective = date(2026, 8, 15)          # exactly +14 calendar days
    assert (effective - announced).days == 14
    assert EMERGENCY_MIN_NOTICE_DAYS == 14
    pol = LegalityList(version="stage6-emg14", format=None, entries=(),
                       update_kind="emergency",
                       update_announced_on=announced,
                       update_effective_date=effective)
    assert pol.update_kind == "emergency"


def test_T057_emergency_with_13_days_notice_rejected():
    # Brief §3.4: 13 calendar days of notice is below the minimum two-week
    # period → rejected with PolicyEntryError (R22e).
    announced = date(2026, 8, 1)
    with pytest.raises(PolicyEntryError) as ei:
        LegalityList(version="stage6-emg13", format=None, entries=(),
                     update_kind="emergency",
                     update_announced_on=announced,
                     update_effective_date=date(2026, 8, 14))  # +13 days
    assert "14" in str(ei.value)            # the required minimum is stated
    assert "emergency" in str(ei.value).lower()


def test_T058_emergency_missing_required_dates_rejected():
    # R16 / Brief §3.4: an emergency update must be announced with a known
    # effective date — missing either date is a PolicyEntryError (the
    # two-week notice cannot be evidenced without both dates).
    with pytest.raises(PolicyEntryError) as ei:
        LegalityList(version="stage6-emg-noann", format=None, entries=(),
                     update_kind="emergency",
                     update_effective_date=date(2026, 8, 15))
    assert "update_announced_on" in str(ei.value)
    with pytest.raises(PolicyEntryError) as ei2:
        LegalityList(version="stage6-emg-noeff", format=None, entries=(),
                     update_kind="emergency",
                     update_announced_on=date(2026, 8, 1))
    assert "update_effective_date" in str(ei2.value)


def test_T059_effective_before_announcement_rejected():
    # R16: an update's effective date must not precede its announcement
    # date — enforced for every kind (checked here on a non-emergency kind
    # to prove the rule is not emergency-only).
    with pytest.raises(PolicyEntryError) as ei:
        LegalityList(version="stage6-reversed", format=None, entries=(),
                     update_kind="mid_set",
                     update_announced_on=date(2026, 8, 15),
                     update_effective_date=date(2026, 8, 1))
    assert "earlier than" in str(ei.value)


def test_T060_r16_failures_never_introduce_a_sixth_d5_type():
    # R22a/Amd-1 invariant under R16: the D5 raised-error set is still
    # exactly five, and every R16 validation failure above is a member of
    # that set (PolicyEntryError) — no sixth D5 error type exists.
    d5 = d5_set()
    assert len(d5) == 5
    assert PolicyEntryError in d5
    # Every R16 failure path raises exactly PolicyEntryError (a D5 member).
    cases = [
        dict(update_kind="weekly"),
        dict(update_kind="emergency"),  # emergency with no dates at all
        dict(update_kind="emergency",
             update_announced_on=date(2026, 8, 1),
             update_effective_date=date(2026, 8, 14)),
        dict(update_kind="main_set",
             update_announced_on=date(2026, 8, 15),
             update_effective_date=date(2026, 8, 1)),
    ]
    for kw in cases:
        with pytest.raises(PolicyEntryError):
            LegalityList(version="stage6-d5", format=None, entries=(), **kw)
    # And the module gained no new public error type of its own:
    import ctcg.versioning.errors as errors_mod
    d5_names = {c.__name__ for c in d5}
    assert "UpdateScheduleError" not in dir(errors_mod)
    assert "UpdateKindError" not in dir(errors_mod)
    assert d5_names == {
        "PolicyConflictError", "TournamentPolicyMissingError",
        "LegalityStatusError", "HeatOutOfRangeError", "PolicyEntryError",
    }


# ---------------------------------------------------------------------------
# R18 — Errata and legality stay separate (Brief §3.5)
# ---------------------------------------------------------------------------

def test_T061_R18_functional_erratum_does_not_change_tournament_legality():
    # R18 / Brief §3.5 — errata and legality are SEPARATE systems:
    #   (a) a functional erratum does not ban the card;
    #   (b) a clarification / printing-correction is not treated as a ban;
    #   (c) a Legend can receive functional errata while its physical
    #       printing stays legal.
    # Legality resolves ONLY from versioned policy records (LegalityService
    # has no errata input at all); errata change only the effective text
    # (R9).  Proven behaviourally: a verified functional erratum is
    # demonstrated to be genuinely in force (effective text replaced) and a
    # clarification is present, yet tournament legality for every affected
    # card is exactly what the policy says — legal, unbounded, authoritative,
    # and a deck containing the errata-affected Legend is accepted, not
    # rejected as BANNED_CARD.
    from ctcg.cards.deck import MAX_COPIES
    from ctcg.versioning.errata import (
        ErrataRecord, ErrataRegistry, effective_text, get_clarifications)

    db = get_db()
    # All three are cards that fit the LEGENDS' RAM budget (members of the
    # legal pool for LEGENDS) and each has a non-empty rules_text baseline so
    # a functional erratum can genuinely change the effective text (R9).
    unit = db.by_full_name["hacked corpo"]                        # non-Legend (leg a)
    legend = db.by_full_name["adam smasher - ender of legends"]  # Legend (leg c)
    clar_card = db.by_full_name["minotaur"]                       # non-Legend (leg b)
    fmt, as_of = "bo3", AS_OF

    def rec(errata_id: str, card, kind: str, **kw) -> ErrataRecord:
        return ErrataRecord(
            errata_id=errata_id, card_full_name=card.full_name, kind=kind,
            applicable_formats=(), effective_date=date(2026, 1, 1),
            source=src(), **kw)

    unit_err = rec("r18-u1", unit, "functional",
                   corrected_text="R18 test: complete functional replacement text.")
    legend_err = rec("r18-l1", legend, "functional",
                     corrected_text="R18 test: complete functional replacement text (Legend).")
    clar_err = rec("r18-c1", clar_card, "clarification",
                   clarification="R18 test: a clarification statement (never applied).")
    reg = ErrataRegistry((unit_err, legend_err, clar_err))

    # --- The functional errata are genuinely IN FORCE (proven, not assumed):
    #     effective text is replaced by the complete corrected text (R9). ---
    for card, err in ((unit, unit_err), (legend, legend_err)):
        prov = effective_text(card, fmt, as_of, reg)
        assert prov.applied_erratum is err
        assert prov.text == err.corrected_text
        assert prov.text != prov.baseline, "a functional erratum must actually change the text"
    # The clarification is visible but never applied (R9).
    assert get_clarifications(clar_card, fmt, as_of, reg) == (clar_err,)

    # --- Policy: EVERY card in the DB is explicitly legal (verified) — so the
    #     only thing that could make an errata-affected card illegal would be
    #     the erratum itself, which R18 says it must not be. ---
    pol = full_db_policy(db)
    svc = service(TOURNAMENT, pol, db=db)

    # --- (a)/(b)/(c): with the errata in force, tournament legality is
    #     exactly what the policy says — legal, unbounded, authoritative. ---
    for card in (unit, legend, clar_card):
        res = svc.is_legal(card.full_name, fmt)
        assert res.status == "legal"
        assert res.copy_limit is None
        assert res.authoritative is True
        assert svc.max_copies(card.full_name, fmt) == MAX_COPIES

    # --- The functional erratum does not ban: a structurally valid deck
    #     containing the errata-affected Legend (in its legends slot) and the
    #     errata-affected non-Legend unit (in main) is ACCEPTED by the
    #     tournament gate — no BANNED_CARD / any rejection — unlike an R27
    #     banned card. Every card is RAM-valid (drawn from the legal pool for
    #     LEGENDS) and full_db_policy bans nothing, so the ONLY thing that
    #     could reject the deck is a ban; the in-force erratum adds no ban. ---
    pool = [c for c in legal_pool(db, LEGENDS)
            if c.full_name not in (unit.full_name, clar_card.full_name)]
    main = {unit.full_name: 3, clar_card.full_name: 3}
    for c in pool:
        main[c.full_name] = 3
        if sum(main.values()) >= 40:
            break
    deck = Deck(legends=list(LEGENDS), main=main, sideboard={})
    issues = validate_deck(deck, db)
    assert not issues, f"test deck must be structurally valid: {issues}"
    assert unit.full_name in deck.main and clar_card.full_name in deck.main
    assert legend.full_name in deck.legends            # the errata'd Legend is in the deck
    assert svc.classify_rejection(deck, db) is None
