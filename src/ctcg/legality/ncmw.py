"""NCMW legality model (R14, Brief §3.3).

A :class:`NcmwEntry` is one card's entry in the Non-Competitive/Match-Week
legality list.  Heat is a **confidence band of exactly {1, 2, 3}** — *not* the
0–5 misreading (R14).  An announced review **expectation** is stored separately
from a **confirmed legality change**, so the two are never conflated (R14).

``publisher_rationale`` is nullable and **never invented**: when the publisher
states no rationale, the optimizer's own analysis is kept under the *distinct*
``optimizer_assessment`` field, clearly labelled as the optimizer's (Brief §3.3).
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from ..versioning.errors import HeatOutOfRangeError, LegalityStatusError, PolicyEntryError
from ..versioning.source import SourceRecord
from ..versioning.validate import coerce_formats


#: The strict Heat domain (R14).  Exactly {1, 2, 3}; 0 and 4 (and beyond) are
#: rejected with :class:`HeatOutOfRangeError`.
HEAT_DOMAIN: frozenset[int] = frozenset({1, 2, 3})

#: The NCMW status subset (R14): a subset of the R13 six-value legality domain.
_NCMW_STATUSES: tuple[str, ...] = ("legal", "banned", "restricted")


def validate_heat(value: object, context: str = "current_heat") -> int:
    """Validate a Heat value against the strict {1, 2, 3} domain (R14).

    A non-int (bools included) or an out-of-range int raises
    :class:`HeatOutOfRangeError` — *not* :class:`PolicyEntryError` (R22e).
    """
    if type(value) is not int or isinstance(value, bool):
        raise HeatOutOfRangeError(
            f"{context}: {value!r} must be an int in the Heat domain {{1, 2, 3}}")
    if value not in HEAT_DOMAIN:
        raise HeatOutOfRangeError(
            f"{context}: Heat {value} is outside the strict domain {{1, 2, 3}} (R14)")
    return value


def validate_ncmw_status(value: object, context: str = "status") -> str:
    """Validate an NCMW status against the legal/banned/restricted subset (R14).

    A value outside the subset raises :class:`LegalityStatusError` (a status
    *value* failure is always this, never :class:`PolicyEntryError` — R22e).
    """
    if not isinstance(value, str) or value not in _NCMW_STATUSES:
        raise LegalityStatusError(
            f"{context}: {value!r} is not a valid NCMW status "
            f"(must be one of {_NCMW_STATUSES})")
    return value


@dataclass(frozen=True)
class HeatChange:
    """One dated Heat change (R14 ``heat_history`` item)."""
    date: date
    from_heat: int
    to_heat: int
    rationale: str | None = None

    def __post_init__(self) -> None:
        if type(self.date) is not date:
            raise PolicyEntryError("HeatChange.date must be a datetime.date")
        validate_heat(self.from_heat, "HeatChange.from_heat")
        validate_heat(self.to_heat, "HeatChange.to_heat")


@dataclass(frozen=True)
class NcmwEntry:
    """One NCMW legality entry (R14, Brief §3.3).

    Heat is confidence metadata only; it never changes the ruling.  The
    ``announced_review`` flag + ``return_expectation`` capture an *announced
    review expectation*, distinct from the confirmed ``status`` (R14).
    """
    record_id: str
    identity: str                              # canonical card identity (full_name or card_id)
    current_heat: int                          # {1, 2, 3} (R14)
    status: str                                # legal / banned / restricted (R14)
    effective_date: date                       # first day the entry is in force
    source: SourceRecord                       # provenance + verification status
    copy_limit: int | None = None              # nullable; int >= 1 when set
    applicable_formats: tuple[str, ...] = ()   # () = all formats
    announcement_date: date | None = None
    review_status: str | None = None           # informational review state
    review_dates: tuple[date, ...] = ()        # dated review events
    review_outcomes: tuple[str, ...] = ()      # textual outcomes of reviews
    return_expectation: str | None = None      # announced return expectation (informational, never a guarantee)
    announced_review: bool = False             # a review is *announced* (distinct from a confirmed change)
    publisher_rationale: str | None = None     # nullable; NEVER invented
    optimizer_assessment: str | None = None    # the optimizer's own analysis, when no publisher rationale
    heat_history: tuple[HeatChange, ...] = ()  # list of dated Heat changes

    def __post_init__(self) -> None:
        # --- identity (R22e: missing/ill-formed → PolicyEntryError) ---
        if not isinstance(self.record_id, str) or not self.record_id.strip():
            raise PolicyEntryError("NcmwEntry.record_id must be non-empty")
        if not isinstance(self.identity, str) or not self.identity.strip():
            raise PolicyEntryError("NcmwEntry.identity must be non-empty")

        # --- Heat (R14: out of {1,2,3} → HeatOutOfRangeError) ---
        validate_heat(self.current_heat, "NcmwEntry.current_heat")

        # --- status *value* (R14 subset; LegalityStatusError) ---
        if self.status is None:
            raise PolicyEntryError("NcmwEntry.status field is missing")
        validate_ncmw_status(self.status)

        # --- effective_date (required) ---
        if type(self.effective_date) is not date:
            raise PolicyEntryError("NcmwEntry.effective_date must be a datetime.date")
        if self.announcement_date is not None and type(self.announcement_date) is not date:
            raise PolicyEntryError("NcmwEntry.announcement_date must be a datetime.date or None")
        if self.announcement_date is not None and self.effective_date < self.announcement_date:
            raise PolicyEntryError(
                f"NcmwEntry: effective_date {self.effective_date} is earlier "
                f"than announcement_date {self.announcement_date}")

        # --- source (required) ---
        if not isinstance(self.source, SourceRecord):
            raise PolicyEntryError("NcmwEntry.source must be a SourceRecord")

        # --- copy_limit (R22e: non-int / non-positive → PolicyEntryError) ---
        if self.copy_limit is not None:
            if not isinstance(self.copy_limit, int) or isinstance(self.copy_limit, bool):
                raise PolicyEntryError(
                    f"NcmwEntry.copy_limit must be a positive int "
                    f"(got {type(self.copy_limit).__name__})")
            if self.copy_limit < 1:
                raise PolicyEntryError(
                    f"NcmwEntry.copy_limit must be >= 1 (got {self.copy_limit})")

        # --- formats (empty tuple = all formats) ---
        formats = coerce_formats(self.applicable_formats, PolicyEntryError)
        object.__setattr__(self, "applicable_formats", formats)

        # --- review dates / outcomes ---
        for d in self.review_dates:
            if type(d) is not date:
                raise PolicyEntryError("NcmwEntry.review_dates items must be datetime.date")
        for o in self.review_outcomes:
            if not isinstance(o, str) or not o.strip():
                raise PolicyEntryError("NcmwEntry.review_outcomes items must be non-empty strings")
        if self.review_status is not None and not isinstance(self.review_status, str):
            raise PolicyEntryError("NcmwEntry.review_status must be str or None")

        # --- announced_review / return_expectation (R14; strict types, F7) ---
        # type(...) is not bool rejects bool-as-int stand-ins exactly as
        # validate_heat does for the Heat domain.
        if type(self.announced_review) is not bool:
            raise PolicyEntryError(
                f"NcmwEntry.announced_review must be a bool "
                f"(got {type(self.announced_review).__name__})")
        if self.return_expectation is not None and type(self.return_expectation) is not str:
            raise PolicyEntryError(
                f"NcmwEntry.return_expectation must be str or None "
                f"(got {type(self.return_expectation).__name__})")

        # --- rationale vs. assessment (Brief §3.3) ---
        # publisher_rationale is nullable and never invented; when it is absent
        # the optimizer's analysis may live in the *distinct* optimizer_assessment
        # field.  Both absent is fine (no rationale at all).
        if self.publisher_rationale is not None and not isinstance(self.publisher_rationale, str):
            raise PolicyEntryError("NcmwEntry.publisher_rationale must be str or None")
        if self.optimizer_assessment is not None and not isinstance(self.optimizer_assessment, str):
            raise PolicyEntryError("NcmwEntry.optimizer_assessment must be str or None")

        # --- heat_history ---
        for h in self.heat_history:
            if not isinstance(h, HeatChange):
                raise PolicyEntryError(
                    f"NcmwEntry.heat_history items must be HeatChange "
                    f"(got {type(h).__name__})")
