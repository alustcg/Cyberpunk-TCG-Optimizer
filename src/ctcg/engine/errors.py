"""Typed error hierarchy for the engine subsystem (Milestone 2, Stage 4).

All engine failures raise a subclass of :class:`EngineError`, so callers can
catch the whole family or discriminate on the specific condition.  This mirrors
:mod:`ctcg.versioning.errors`: a single base class plus typed subclasses, each
documenting the precise failure it carries.

Stage 4 (R24/F14) adds :class:`AbilityNotImplementedError`: the fail-loud
signal raised when a target card whose declared required behaviour is not
implemented and behaviourally verified is about to be executed under
competitive/tournament evaluation.  It is *never* a silent no-op — the play is
blocked with the card identity and the missing behaviour made explicit (R24:
carry the card identity and the missing behaviour; F14: a competitive context
never silently scores an unimplemented ability).

Milestone 3, Package 2 (Step 2) adds the COVERAGE_FAILURE pair
:class:`CoverageFailureError` / :class:`AllUnevaluableError`: a candidate that
disclosed an unverified target card under casual evaluation is UN-evaluable —
no score of any kind (no loss, no penalty, no zero, no substitute), excluded
from ranking, selection and the hall of fame — and if every candidate in the
generation is un-evaluable the run is a typed hard failure.  These are
coverage *results*, not rules/simulation failures: rules errors, crashes and
invalid states remain fatal infrastructure errors and are never converted
into a ``CoverageFailureError`` (nor is one ever swallowed or scored).
"""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:  # typing only — no runtime import (the deck payload is opaque data)
    from ..cards import Deck


class EngineError(Exception):
    """Base class for all engine-subsystem errors."""


class AbilityNotImplementedError(EngineError):
    """A target card whose required behaviour is not implemented and
    behaviourally verified was about to be executed (R24/F14).

    Carries the card identity (``card``), its ability-coverage state (``state``
    — one of ``UNREGISTERED`` / ``STUB`` / ``INCOMPLETE``), and a description
    of the missing behaviour (``missing``).  Raised by the execution gate under
    competitive/tournament evaluation; a casual context proceeds and discloses
    the card and state instead (see
    :func:`ctcg.coverage.ability_coverage.gate`).
    """

    def __init__(self, card: str, state: str, missing: str = "") -> None:
        self.card = card
        self.state = state
        self.missing = missing
        super().__init__(
            f"Ability not implemented for {card!r} (coverage state {state}); "
            f"missing behaviour: {missing}"
        )

    def __reduce__(self):
        """Pickling round-trip (Stage 5, R28): the exception crosses the worker
        pool boundary as data, so the exact ``(card, state, missing)`` payload
        — not just the formatted message — must survive to the parent process,
        where the failed-run record is built from it."""
        return (AbilityNotImplementedError, (self.card, self.state, self.missing))


class CoverageFailureError(EngineError):
    """COVERAGE_FAILURE (Milestone 3, Package 2, Step 2): a candidate
    disclosed one or more unverified target cards while it was evaluated
    (casual context — the gate proceeded and disclosed instead of blocking).

    The candidate is UN-evaluable: it receives no score of any kind (no
    loss, no penalty, no zero, no substitute) and is excluded from ranking,
    selection and the hall of fame.  This is a coverage *result*, never an
    infrastructure failure — rules errors, simulation crashes and invalid
    states remain fatal and are never converted into this error, nor is one
    ever swallowed, scored or substituted.

    Carries the candidate identity (``candidate`` — the deck) and the
    offending entries (``offending`` — each ``(card, state)`` or
    ``(card, state, player)``), so the unevaluability is attributable to the
    exact candidate and the exact unverified cards.
    Raised in the parent process after task aggregation (it never crosses
    the worker boundary), so a plain ``Exception`` payload is sufficient.
    """

    def __init__(self, candidate: "Deck", offending) -> None:
        self.candidate = candidate
        self.offending = list(offending)
        cards = ", ".join(f"{d[0]!r} ({d[1]})" for d in self.offending)
        super().__init__(
            f"COVERAGE_FAILURE: candidate disclosed unverified target card(s): {cards}"
        )


class AllUnevaluableError(EngineError):
    """Step 2 hard failure: EVERY candidate in the generation was
    un-evaluable — each one disclosed an unverified target card, so no
    candidate could be scored, ranked, selected or admitted to the hall of
    fame.  The run FAILS with this typed error (a run record is written and
    the error re-raised); it is never downgraded to a zero score, a skipped
    generation, or a substitute evaluation.

    Carries one :class:`CoverageFailureError` per candidate (``failures``),
    each holding that candidate's identity and offending ``(card, state)``
    pairs.  Raised in the parent process by ``Optimiser.step``.
    """

    def __init__(self, failures) -> None:
        self.failures = list(failures)
        super().__init__(
            f"all {len(self.failures)} candidate(s) un-evaluable (COVERAGE_FAILURE): "
            f"{sum(len(f.offending) for f in self.failures)} disclosure(s)"
        )
