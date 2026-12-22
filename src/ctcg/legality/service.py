"""Legality service — R15 enforcement, R20 classification, R22 resolver (F12/F13).

Implements the plan §3.4 service surface:

- a typed legal context (F13): ``tournament`` / ``casual-unrestricted`` /
  ``structural-only`` — never a defaulted "RAM-only" parameter on a tournament
  code path;
- the R22b resolver ordering (Amd-2): (1) identify applicable records;
  (2) detect contradictory applicable rulings **before** verification-status
  filtering → :class:`~ctcg.versioning.errors.PolicyConflictError`, even when
  one side is unverified/derived/conflicting; (3) surface per-record
  ``conflicting`` status (never treated as verified); (4) select the verified
  record; (5) else ``TournamentPolicyMissingError`` (tournament) or a labelled
  provisional result (casual / structural);
- one result structure :class:`LegalityResolution` for both authoritative and
  provisional results (R22g/Amd-13) — ``authoritative == True`` iff the context
  is tournament **and** the record is verified;
- the R22d/Amd-10 :class:`DeckRejection` **result value** (a dataclass — not an
  exception and not a sixth D5 error type) plus :class:`DeckRejectedError`,
  its typed boundary carrier — deliberately an ordinary ``Exception``, **not**
  a ``VersioningError`` subclass, so the D5 raised-error set stays exactly five
  (R22a/Amd-1);
- ``scoped_card_db`` (F12): a policy-scoped ``CardDB`` view so every GA
  selection path — pool and the unfiltered ``genome.mutate`` Legend op alike —
  reads only legal cards, leaving ``genome.py`` byte-identical.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from ..cards.deck import Deck, DeckIssue, MAX_COPIES, validate_deck as _structural_validate_deck
from ..cards.loader import CardDB
from ..versioning.errors import (
    NO_APPLICABLE_RECORD,
    NO_VERIFIED_RECORD,
    PolicyConflictError,
    TournamentPolicyMissingError,
    VersioningArgumentError,
)
from ..versioning.policy import LegalityEntry, LegalityList
from ..versioning.validate import require_evaluation_date, require_format

# ---------------------------------------------------------------------------
# Typed legal contexts (F13) — exactly three, no defaults on tournament paths
# ---------------------------------------------------------------------------

TOURNAMENT = "tournament"
CASUAL_UNRESTRICTED = "casual-unrestricted"
STRUCTURAL_ONLY = "structural-only"

#: The three typed legal contexts (F13).
LEGALITY_CONTEXTS: frozenset[str] = frozenset(
    {TOURNAMENT, CASUAL_UNRESTRICTED, STRUCTURAL_ONLY})


def _require_context(value: object, name: str = "context") -> str:
    if not isinstance(value, str) or value not in LEGALITY_CONTEXTS:
        raise VersioningArgumentError(
            f"{name}: {value!r} is not a legal context "
            f"(must be one of {sorted(LEGALITY_CONTEXTS)})")
    return value


# ---------------------------------------------------------------------------
# R20 rejection categories / R22d reason codes (closed sets)
# ---------------------------------------------------------------------------

#: The five R20 rejection categories (Brief §3.7).
REJECTION_CATEGORIES: tuple[str, ...] = (
    "MECHANICALLY_INVALID",
    "STRUCTURALLY_INVALID",
    "TOURNAMENT_ILLEGAL",
    "FORMAT_INCOMPATIBLE",
    "LEGAL_BUT_WEAK",
)

#: The closed R22d machine-readable reason-code set (Amd-16 adds NOT_YET_LEGAL).
REJECTION_REASON_CODES: tuple[str, ...] = (
    "UNKNOWN_CARD",
    "BANNED_CARD",
    "NOT_YET_LEGAL",
    "COPY_LIMIT_EXCEEDED",
    "FORMAT_INCOMPATIBLE",
    "SIZE_VIOLATION",
    "LEGEND_COUNT_VIOLATION",
    "RAM_VIOLATION",
)


# ---------------------------------------------------------------------------
# R22g — one result structure for authoritative and provisional resolutions
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class LegalityResolution:
    """The R22g (Amd-13) disclosure structure — the **only** resolution result
    type, for both authoritative and provisional outcomes.

    - ``status`` (six-value R13 domain) and ``copy_limit`` (nullable int) — the ruling;
    - ``verification_status`` — the chosen record's four-value R30 status;
    - ``provenance`` — applicable record IDs with their source description,
      representative first; the other applicable same-ruling records remain
      traceable (Amd-15, no silent discard);
    - ``derived_from`` — the derivation chain, **non-empty iff** the record is
      ``derived`` (R22c), else ``None``;
    - ``authoritative`` — True iff context is tournament **and** the record is
      verified; every other resolution is provisional (Amd-13 invariant 1/3).
    """
    status: str
    copy_limit: int | None
    verification_status: str
    provenance: tuple[tuple[str, str], ...]
    derived_from: str | None
    context: str
    format: str
    as_of_date: date
    authoritative: bool


@dataclass(frozen=True)
class DeckRejection:
    """The R22d (Amd-10) typed rejection **result value** — a data object, NOT
    an exception and NOT a sixth D5 error type (R22a/Amd-1).

    - ``category`` — exactly one of the five R20 categories;
    - ``reason_code`` — from the closed R22d reason-code set;
    - ``offending_cards`` — the specific cards, each as
      ``(card_name, printing_or_None, reason_code)``;
    - ``context`` / ``format`` / ``as_of_date`` — the request coordinates the
      rejection was evaluated under;
    - ``policy_record_ids`` — the policy record(s) the ruling was drawn from
      (empty when the rejection is purely structural).
    """
    category: str
    reason_code: str
    offending_cards: tuple[tuple[str, str | None, str], ...]
    context: str
    format: str
    as_of_date: date
    policy_record_ids: tuple[str, ...]

    def __post_init__(self) -> None:
        if self.category not in REJECTION_CATEGORIES:
            raise VersioningArgumentError(
                f"DeckRejection.category {self.category!r} is not one of {REJECTION_CATEGORIES}")
        if self.reason_code not in REJECTION_REASON_CODES:
            raise VersioningArgumentError(
                f"DeckRejection.reason_code {self.reason_code!r} is not one of "
                f"{REJECTION_REASON_CODES}")
        if type(self.as_of_date) is not date:
            raise VersioningArgumentError(
                "DeckRejection.as_of_date must be a datetime.date")


class DeckRejectedError(Exception):
    """Typed boundary error carrying a :class:`DeckRejection` (R22h import
    boundary, tournament-submission export gate).

    Deliberately an ordinary ``Exception`` — **not** a ``VersioningError``
    subclass — so it is not a sixth D5 error type (R22a/Amd-1: the raised D5
    set is exactly the five named ``VersioningError`` subclasses).
    """

    def __init__(self, rejection: DeckRejection, message: str = "") -> None:
        self.rejection = rejection
        cards = ", ".join(c[0] for c in rejection.offending_cards) or "deck"
        super().__init__(message or (
            f"{rejection.category} ({rejection.reason_code}): {cards}"))


@dataclass(frozen=True)
class ScheduledChange:
    """One future legality change surfaced by :meth:`LegalityService.preview_changes`
    (R22 — "what will become illegal/legal")."""
    record_id: str
    identity: str
    status: str
    copy_limit: int | None
    effective_date: date
    announced_on: date | None
    source_description: str


# ---------------------------------------------------------------------------
# LegalityService
# ---------------------------------------------------------------------------

def _tiebreak_key(entry: LegalityEntry) -> tuple[int, int, str]:
    """R22f (Amd-15) deterministic selection: (1) latest ``effective_date``;
    (2) latest ``announced_on``; (3) lexicographically ascending ``record_id``.
    Independent of JSON/file/dict ordering."""
    announced = entry.announced_on or date.min
    return (-entry.effective_date.toordinal(), -announced.toordinal(), entry.record_id)


def _first_unknown_key(deck: Deck, db: CardDB) -> str | None:
    """The first deck key (legends, then main, then sideboard) that does not
    resolve in *db* — the specific card an UNKNOWN_CARD structural failure
    names (F4: ``offending_cards`` identifies the unknown card)."""
    for key in (list(deck.legends) + list(deck.main) + list(deck.sideboard)):
        if db.get(key) is None:
            return key
    return None


class LegalityService:
    """R22b-ordered legality resolution and R15 chokepoint enforcement.

    ``context`` is one of :data:`LEGALITY_CONTEXTS` (F13).  ``policy`` is the
    versioned :class:`LegalityList` (may be ``None`` — only the tournament
    context requires it, and it raises instead of degrading).  ``card_db`` is
    the **full, unscoped** card database, used for structural checks and to
    distinguish *unknown* cards from *banned* ones (R22d).
    """

    def __init__(self, context: str, policy: LegalityList | None, as_of_date: date,
                 format: str, card_db: CardDB | None = None, ruleset=None) -> None:
        self.context = _require_context(context)
        self.policy = policy
        if policy is not None and not isinstance(policy, LegalityList):
            raise VersioningArgumentError(
                f"policy must be a LegalityList (got {type(policy).__name__})")
        self.as_of_date = require_evaluation_date(as_of_date, "as_of_date")
        self.format = require_format(format, "format")
        self.card_db = card_db
        self.ruleset = ruleset

    # -- helpers -------------------------------------------------------------

    @property
    def _is_tournament(self) -> bool:
        return self.context == TOURNAMENT

    def _applicable(self, identity: str, fmt: str) -> list[LegalityEntry]:
        """R22b step 1 — all applicable records (identity, format, as-of date).

        Applicability mirrors ``LegalityList.resolve_status``: identity
        case-insensitive match; entry format in ``applicable_formats`` (empty =
        all); ``effective_date <= as_of``; not superseded by ``as_of``.
        """
        if self.policy is None:
            return []
        applicable: list[LegalityEntry] = []
        for entry in self.policy.entries:
            if entry.identity.lower() != identity.lower():
                continue
            if entry.applicable_formats and fmt not in entry.applicable_formats:
                continue
            if entry.effective_date > self.as_of_date:
                continue
            if entry.superseded_date is not None and self.as_of_date >= entry.superseded_date:
                continue
            applicable.append(entry)
        return applicable

    @staticmethod
    def _detect_conflict(applicable: list[LegalityEntry]) -> None:
        """R22b step 2 / R22f (Amd-12) — contradiction detection runs
        **before** verification-status filtering.  A conflict is defined
        strictly over the **ruling** (status and/or copy limit); differing
        non-ruling metadata (rationale, source, dates, review status) is NOT a
        conflict (Amd-12).  Per-record ``conflicting`` verification status alone
        never triggers this (conflation guard, R22b step 3)."""
        rulings = {(e.status, e.copy_limit) for e in applicable}
        if len(rulings) > 1:
            ids = ", ".join(e.record_id for e in applicable)
            raise PolicyConflictError(
                "contradictory applicable rulings for the same identity, format "
                f"and date: records {ids} disagree on status/copy limit")

    def _resolution(self, identity: str, fmt: str, applicable: list[LegalityEntry]) -> LegalityResolution:
        self._detect_conflict(applicable)  # step 2 — before any verification filtering

        if not applicable:
            # step 5 — tournament never degrades (F13); casual/structural report.
            if self._is_tournament:
                raise TournamentPolicyMissingError(NO_APPLICABLE_RECORD)
            return LegalityResolution(
                status="legal",
                copy_limit=MAX_COPIES,
                verification_status="unverified",
                provenance=(),
                derived_from=None,
                context=self.context,
                format=fmt,
                as_of_date=self.as_of_date,
                authoritative=False,
            )

        ordered = sorted(applicable, key=_tiebreak_key)  # representative first
        provenance = tuple((e.record_id, e.source.description) for e in ordered)

        if self._is_tournament:
            # step 4 — select a verified record; step 5 — else raise.
            verified = [e for e in applicable if e.source.verification_status == "verified"]
            if not verified:
                raise TournamentPolicyMissingError(NO_VERIFIED_RECORD)
            representative = min(verified, key=_tiebreak_key)
        else:
            # step 5 — labelled provisional (R22c: derived stays provisional,
            # derived_from preserved; conflicting surfaced, never verified).
            representative = ordered[0]

        return LegalityResolution(
            status=representative.status,
            copy_limit=representative.copy_limit,
            verification_status=representative.source.verification_status,
            provenance=provenance,
            derived_from=representative.source.derived_from,
            context=self.context,
            format=fmt,
            as_of_date=self.as_of_date,
            authoritative=(self._is_tournament
                           and representative.source.verification_status == "verified"),
        )

    # -- public API (plan §3.4) ----------------------------------------------

    def is_legal(self, identity: str, format: str | None = None) -> LegalityResolution:
        """R22g resolution for one identity (card full name or card id)."""
        fmt = require_format(format, "format") if format is not None else self.format
        applicable = self._applicable(identity, fmt)
        return self._resolution(identity, fmt, applicable)

    #: Alias kept for the R22b "resolver" wording.
    resolve = is_legal

    def max_copies(self, identity: str, format: str | None = None) -> int:
        """R15 — the maximum number of copies of *identity* permitted."""
        res = self.is_legal(identity, format)
        if res.status == "banned" or res.status in ("not-yet-legal", "not-legal-for-format"):
            return 0
        return res.copy_limit if res.copy_limit is not None else MAX_COPIES

    def preview_changes(self, after_date: date) -> list[ScheduledChange]:
        """R22 — "what will become illegal/legal" after ``after_date``."""
        limit = require_evaluation_date(after_date, "after_date")
        if self.policy is None:
            return []
        changes: list[ScheduledChange] = []
        for entry in self.policy.entries:
            if entry.effective_date <= limit:
                continue
            if entry.superseded_date is not None and entry.superseded_date <= limit:
                continue  # already withdrawn as of `after_date`
            changes.append(ScheduledChange(
                record_id=entry.record_id,
                identity=entry.identity,
                status=entry.status,
                copy_limit=entry.copy_limit,
                effective_date=entry.effective_date,
                announced_on=entry.announced_on,
                source_description=entry.source.description,
            ))
        changes.sort(key=lambda c: (c.effective_date, c.record_id))
        return changes

    def scoped_card_db(self, db: CardDB) -> CardDB:
        """F12 — the policy-scoped ``CardDB`` view the GA receives.

        Every selection path (``deckgen.legal_pool``, ``deckgen.random_deck``,
        ``genome.repair`` refill and the unfiltered ``genome.mutate`` Legend op)
        then reads only legal cards, with ``genome.py`` byte-identical.

        Tournament context: cards ruled ``banned`` / ``not-yet-legal`` /
        ``not-legal-for-format`` are removed (Amd-16); a card with no
        applicable **verified** record raises ``TournamentPolicyMissingError``
        (never silently degraded, F13).
        Casual-unrestricted / structural-only: the DB is returned unchanged
        (all cards allowed / test-legacy use).
        """
        if not self._is_tournament:
            return db
        if self.policy is None:
            raise TournamentPolicyMissingError(NO_APPLICABLE_RECORD)
        scoped = CardDB(cards={}, by_full_name={}, load_warnings=list(db.load_warnings),
                        image_dir=db.image_dir)
        for card_id, card in db.cards.items():
            res = self.is_legal(card.full_name)  # may raise TournamentPolicyMissingError
            if res.status in ("banned", "not-yet-legal", "not-legal-for-format"):
                continue
            scoped.cards[card_id] = card
            scoped.by_full_name[card.full_name.lower()] = card
        return scoped

    # -- R20 classification / R22d rejection ---------------------------------

    @staticmethod
    def _structural_rejection(deck: Deck, db: CardDB, context: str, fmt: str,
                              as_of: date) -> DeckRejection | None:
        issues: list[DeckIssue] = _structural_validate_deck(deck, db)
        if not issues:
            return None
        code_map = {
            "UNKNOWN_CARD": "UNKNOWN_CARD",
            "NOT_A_LEGEND": "UNKNOWN_CARD",
            "LEGEND_COUNT": "LEGEND_COUNT_VIOLATION",
            "LEGEND_DUPLICATE_NAME": "LEGEND_COUNT_VIOLATION",
            "LEGEND_IN_MAIN": "LEGEND_COUNT_VIOLATION",
            "LEGEND_IN_SIDEBOARD": "LEGEND_COUNT_VIOLATION",
            "MAIN_SIZE": "SIZE_VIOLATION",
            "SIDEBOARD_SIZE": "SIZE_VIOLATION",
            "RAM_LIMIT": "RAM_VIOLATION",
            "COPY_LIMIT": "COPY_LIMIT_EXCEEDED",
        }
        primary = issues[0]
        reason = code_map.get(primary.code, "SIZE_VIOLATION")
        offending: tuple[tuple[str, str | None, str], ...] = ()
        if reason == "UNKNOWN_CARD":
            # F4: identify the specific unknown card when the failure names one
            # (the tuple stays empty when no card can be attributed).
            unknown = _first_unknown_key(deck, db)
            if unknown is not None:
                offending = ((unknown, None, "UNKNOWN_CARD"),)
        return DeckRejection(
            category="STRUCTURALLY_INVALID",
            reason_code=reason,
            offending_cards=offending,
            context=context,
            format=fmt,
            as_of_date=as_of,
            policy_record_ids=(),
        )

    def classify_rejection(self, deck: Deck, db: CardDB | None = None) -> DeckRejection | None:
        """R20/R22d — classify *deck* under this service's context.

        Returns ``None`` when the deck is accepted, otherwise the R22d typed
        result value.  Structural failures (unknown cards, size, legend count,
        RAM) yield ``STRUCTURALLY_INVALID`` in **every** context (R22d: unknown
        card ⇒ ``UNKNOWN_CARD`` in every context).  In casual-unrestricted /
        structural-only contexts legality is reported, not enforced (R20/F13).
        In the tournament context the full R22b gate applies and
        ``TournamentPolicyMissingError`` / ``PolicyConflictError`` propagate.

        ``db`` is the **full, unscoped** card database (pass the scoped one
        only if you intend banned cards to surface as ``UNKNOWN_CARD``).
        """
        use_db = db if db is not None else self.card_db
        if use_db is None:
            raise VersioningArgumentError(
                "classify_rejection needs a CardDB (pass db= or construct the "
                "service with card_db=)")

        # 1. structural checks — every context (R22d UNKNOWN_CARD-in-every-context).
        rejection = self._structural_rejection(deck, use_db, self.context, self.format,
                                               self.as_of_date)
        if rejection is not None:
            return rejection

        # 2. casual-unrestricted / structural-only: legality reported, not enforced.
        if not self._is_tournament:
            return None

        # 3. tournament gate (policy required; F13 — never degrades).
        if self.policy is None:
            raise TournamentPolicyMissingError(NO_APPLICABLE_RECORD)

        all_cards = (list(deck.legends) + list(deck.main) + list(deck.sideboard))
        copy_counts: dict[str, int] = {}
        for name in deck.legends:
            copy_counts[name.lower()] = copy_counts.get(name.lower(), 0) + 1
        for zone in (deck.main, deck.sideboard):
            for name, n in zone.items():
                copy_counts[name.lower()] = copy_counts.get(name.lower(), 0) + n

        record_ids: list[str] = []
        for card in all_cards:
            res = self.is_legal(card)  # propagates TournamentPolicyMissingError / PolicyConflictError
            record_ids.extend(pid for pid, _ in res.provenance)
            if res.status == "banned":
                return DeckRejection(
                    category="TOURNAMENT_ILLEGAL",
                    reason_code="BANNED_CARD",
                    offending_cards=((card, None, "BANNED_CARD"),),
                    context=self.context,
                    format=self.format,
                    as_of_date=self.as_of_date,
                    policy_record_ids=tuple(dict.fromkeys(record_ids)),
                )
            if res.status == "not-yet-legal":
                # Amd-16: not-yet-legal is a distinct closed-set reason code —
                # enforced in tournament, distinct from BANNED_CARD (R13/R22d).
                return DeckRejection(
                    category="TOURNAMENT_ILLEGAL",
                    reason_code="NOT_YET_LEGAL",
                    offending_cards=((card, None, "NOT_YET_LEGAL"),),
                    context=self.context,
                    format=self.format,
                    as_of_date=self.as_of_date,
                    policy_record_ids=tuple(dict.fromkeys(record_ids)),
                )
            if res.status == "not-legal-for-format":
                return DeckRejection(
                    category="FORMAT_INCOMPATIBLE",
                    reason_code="FORMAT_INCOMPATIBLE",
                    offending_cards=((card, None, "FORMAT_INCOMPATIBLE"),),
                    context=self.context,
                    format=self.format,
                    as_of_date=self.as_of_date,
                    policy_record_ids=tuple(dict.fromkeys(record_ids)),
                )
            if res.status == "restricted":
                limit = res.copy_limit if res.copy_limit is not None else MAX_COPIES
                if copy_counts[card.lower()] > limit:
                    return DeckRejection(
                        category="TOURNAMENT_ILLEGAL",
                        reason_code="COPY_LIMIT_EXCEEDED",
                        # the card is copy-limited, NOT banned (R15): it is listed
                        # only under COPY_LIMIT_EXCEEDED.
                        offending_cards=((card, None, "COPY_LIMIT_EXCEEDED"),),
                        context=self.context,
                        format=self.format,
                        as_of_date=self.as_of_date,
                        policy_record_ids=tuple(dict.fromkeys(record_ids)),
                    )
        return None
