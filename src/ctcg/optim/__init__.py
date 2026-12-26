"""Optimiser public API and exceptions.

Import order matters: the exceptions are defined BEFORE `from .optimiser import ...` so that
`optimiser.py` can `from . import InfeasibleDeckError, CheckpointIdentityError` at module top level
without hitting a circular-import / AttributeError (the package is partially initialised when
`optimiser` is imported, but the exceptions are already present in the package namespace).
"""
from __future__ import annotations

# The COVERAGE_FAILURE exceptions live in the engine error hierarchy (they are
# engine-subsystem results, like AbilityNotImplementedError) and are re-exported
# here so `from ctcg.optim import CoverageFailureError` works.  Imported before
# `from .optimiser import ...` like the package-defined exceptions above — no
# ordering problem: engine.errors has no dependency on the optim package.
from ..engine.errors import CoverageFailureError, AllUnevaluableError        # noqa: F401


class InfeasibleDeckError(RuntimeError):
    """Raised when a mandatory-Legend configuration cannot produce a legal deck.

    v40: `reason` is one of the fixed identifiers:
      - "infeasible"          — a mandatory Legend is missing/invalid (Config init)
      - "pool_insufficient"   — the legal pool is too small to reach the required zone sizes
                                (init; and the pre-`repair()` capacity check, v46: post-removal
                                addable copies < required refill)
      - "budget_exhausted"    — init attempt budget exhausted without a legal deck
      - "breeding_exhausted"  — _breed() attempt budget exhausted without a legal child (v40)
    """

    def __init__(self, message: str, *, reason: str = "infeasible", **details) -> None:
        super().__init__(message)
        self.reason = reason                      # "infeasible" | "pool_insufficient" | "budget_exhausted" | "breeding_exhausted"
        self.details = details                    # diagnostics dict


class CheckpointIdentityError(RuntimeError):
    """Raised when a checkpoint's saved identity does not match the requested mandatory Legends,
    or when a deck in the checkpoint fails mandatory-membership / structural-legality verification.

    Explicit constructor (v39): stores `message`, `reason`, and `details` as instance attributes.
    `reason` is one of the fixed rejection-case identifiers (see §8.7 call-site table).
    `details` carries structured diagnostic data (requested/saved sets, label, index, problems).
    Distinct from `InfeasibleDeckError` (init-time infeasibility) and from each other."""

    def __init__(self, message: str, *, reason: str = "identity_mismatch", **details) -> None:
        super().__init__(message)
        self.reason = reason
        self.details = details


class SideboardBudgetError(RuntimeError):
    """Raised by `SideboardPlanner.plan()` / `plan_reported()` when the probe budget
    (baseline + one game per candidate, per seat) is exhausted before a plan is chosen.

    Deliberate: no silent fallback, no partial selection — the caller must see the
    budget exhaustion explicitly."""

    def __init__(self, message: str, *, games_played: int = 0, budget: int = 0, **details) -> None:
        super().__init__(message)
        self.games_played = games_played
        self.budget = budget
        self.details = details


class ReferenceSuiteError(RuntimeError):
    """Fail-closed failure of the Step-5 reference suite: a pinned identity file changed,
    a key is unknown, or a suite file cannot be resolved in the pool directory.
    Never falls back to a substitute deck or a stale identity."""

    def __init__(self, message: str, *, details: dict | None = None) -> None:
        super().__init__(message)
        self.details = details or {}


# --- imports AFTER the exception definitions (safe: they are already in the package namespace) ---
from .optimiser import Config, Optimiser        # noqa: F401  (public re-export)
from . import genome                             # noqa: F401  (mutate/crossover/repair/key for tests)
from . import sideboard_plan                     # noqa: F401  (Step 5: Move / _rank / SideboardPlanner)
from . import reference_suite                    # noqa: F401  (Step 5: ReferenceSuite / selected(K))
from .matchup import DecisionRecord, FastSideboard, ID, MatchupTable, NoSideboard, \
    StateAwareSideboard, TableSideboard                                       # noqa: F401  (named policies)

__all__ = ["Config", "Optimiser", "InfeasibleDeckError", "CheckpointIdentityError",
           "SideboardBudgetError", "ReferenceSuiteError", "CoverageFailureError", "AllUnevaluableError",
           "MatchupTable", "NoSideboard", "TableSideboard", "FastSideboard",
           "StateAwareSideboard", "DecisionRecord", "ID"]
