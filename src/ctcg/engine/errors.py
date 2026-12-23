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
"""
from __future__ import annotations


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
