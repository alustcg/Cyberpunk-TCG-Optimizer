"""The legality subsystem (Milestone 2, Stage 3: R11–R22).

Public surface:

- NCMW model (R14): :class:`NcmwEntry`, :class:`HeatChange`, :func:`validate_heat`,
  :func:`validate_ncmw_status`, :data:`HEAT_DOMAIN`;
- legality service (R15, R20, R22): :class:`LegalityService`,
  :class:`LegalityResolution`, :class:`DeckRejection`, :class:`DeckRejectedError`,
  :data:`LEGALITY_CONTEXTS`, :data:`REJECTION_CATEGORIES`,
  :data:`REJECTION_REASON_CODES`;
- policy records (R11–R13): :class:`LegalityEntry`, :class:`LegalityList`,
  :data:`LEGALITY_STATUSES` (re-exported from :mod:`ctcg.versioning.policy`).
"""
from __future__ import annotations

from ..versioning.policy import (
    LEGALITY_STATUSES,
    LegalityEntry,
    LegalityList,
    load_policy_file,
    validate_status,
)
from .ncmw import (
    HEAT_DOMAIN,
    HeatChange,
    NcmwEntry,
    validate_heat,
    validate_ncmw_status,
)
from .service import (
    CASUAL_UNRESTRICTED,
    DeckRejection,
    DeckRejectedError,
    LegalityResolution,
    LegalityService,
    REJECTION_CATEGORIES,
    REJECTION_REASON_CODES,
    STRUCTURAL_ONLY,
    TOURNAMENT,
    LEGALITY_CONTEXTS,
)

__all__ = [
    "CASUAL_UNRESTRICTED",
    "DeckRejection",
    "DeckRejectedError",
    "HEAT_DOMAIN",
    "HeatChange",
    "LEGALITY_CONTEXTS",
    "LEGALITY_STATUSES",
    "LegalityEntry",
    "LegalityList",
    "LegalityResolution",
    "LegalityService",
    "NcmwEntry",
    "REJECTION_CATEGORIES",
    "REJECTION_REASON_CODES",
    "STRUCTURAL_ONLY",
    "TOURNAMENT",
    "load_policy_file",
    "validate_heat",
    "validate_ncmw_status",
    "validate_status",
]
