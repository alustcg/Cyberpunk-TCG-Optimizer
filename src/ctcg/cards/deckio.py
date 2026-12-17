"""Save and load decks as JSON (so the optimiser, tournaments and the future UI share one format)."""
from __future__ import annotations
import json
from pathlib import Path

from .deck import Deck


def deck_to_dict(deck: Deck) -> dict:
    return {"legends": list(deck.legends), "main": dict(deck.main), "sideboard": dict(deck.sideboard)}


def deck_from_dict(d: dict) -> Deck:
    return Deck(legends=list(d["legends"]), main=dict(d["main"]), sideboard=dict(d.get("sideboard", {})))


def save_decks(decks: list[Deck], path: str | Path, names: list[str] | None = None) -> None:
    out = [{"name": (names[i] if names else f"deck{i}"), **deck_to_dict(d)} for i, d in enumerate(decks)]
    Path(path).write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")


def load_decks(path: str | Path) -> tuple[list[Deck], list[str]]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return [deck_from_dict(d) for d in data], [d.get("name", f"deck{i}") for i, d in enumerate(data)]
