"""Save and load decks as JSON (so the optimiser, tournaments and the future UI share one format).

Stage 3 (R15/F13) — the import/export boundaries accept an **optional**
``LegalityService`` gate:

- no gate  → the historical behaviour, unchanged (backward-compatible);
- gate given → the deck must pass the service's context-aware rejection check
  (``LegalityService.classify_rejection``).  A rejected deck raises
  ``DeckRejectedError`` carrying the R22d ``DeckRejection`` result value — a
  **typed boundary error, never a silent repair** (R22h); a tournament context
  whose policy is missing raises ``TournamentPolicyMissingError`` instead of
  degrading (F13).
- ``save_decks(label=...)`` labels an artifact export (e.g. a casual/historical
  artifact) — a labelled artifact is never presented as a tournament submission,
  and a tournament-submission export (``service`` = tournament context) is
  never conflated with one.
"""
from __future__ import annotations
import json
from pathlib import Path
from typing import TYPE_CHECKING

from .deck import Deck

if TYPE_CHECKING:  # typing only — the runtime import is deferred inside _gate to avoid a cycle
    from ..legality import LegalityService


def _gate(service: "LegalityService | None", deck: Deck) -> None:
    """Run *deck* through the optional service's context-aware rejection gate."""
    if service is None:
        return
    rejection = service.classify_rejection(deck, db=service.card_db)
    if rejection is not None:
        from ..legality import DeckRejectedError
        raise DeckRejectedError(rejection)
    # Tournament context with a missing policy / contradictory rulings already
    # raised TournamentPolicyMissingError / PolicyConflictError inside
    # classify_rejection — never silently degraded (F13).


def deck_to_dict(deck: Deck, service: "LegalityService | None" = None) -> dict:
    _gate(service, deck)
    return {"legends": list(deck.legends), "main": dict(deck.main), "sideboard": dict(deck.sideboard)}


def deck_from_dict(d: dict, service: "LegalityService | None" = None) -> Deck:
    deck = Deck(legends=list(d["legends"]), main=dict(d["main"]), sideboard=dict(d.get("sideboard", {})))
    _gate(service, deck)
    return deck


def save_decks(decks: list[Deck], path: str | Path, names: list[str] | None = None,
               service: "LegalityService | None" = None, label: str | None = None) -> None:
    out = []
    for i, d in enumerate(decks):
        _gate(service, d)
        entry = {"name": (names[i] if names else f"deck{i}"), **deck_to_dict(d)}
        if label is not None:
            entry["label"] = label
        out.append(entry)
    Path(path).write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")


def load_decks(path: str | Path, service: "LegalityService | None" = None) -> tuple[list[Deck], list[str]]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return [deck_from_dict(d, service) for d in data], [d.get("name", f"deck{i}") for i, d in enumerate(data)]
