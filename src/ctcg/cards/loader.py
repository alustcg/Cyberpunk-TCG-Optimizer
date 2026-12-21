from __future__ import annotations
import csv
import re
from dataclasses import dataclass, field
from pathlib import Path

from .models import Card, CardType, Colour

CARD_IMAGE_SIZE = (733, 1024)      # width, height in pixels (96 dpi, 24-bit PNG)


def png_size(path: Path) -> tuple[int, int] | None:
    """Read (width, height) from a PNG header without any imaging library."""
    try:
        with open(path, "rb") as fh:
            head = fh.read(24)
    except OSError:
        return None
    if len(head) < 24 or head[:8] != b"\x89PNG\r\n\x1a\n" or head[12:16] != b"IHDR":
        return None
    return int.from_bytes(head[16:20], "big"), int.from_bytes(head[20:24], "big")


FILES = {CardType.LEGEND: "Legend.csv", CardType.UNIT: "Unit.csv",
         CardType.GEAR: "Gear.csv", CardType.PROGRAM: "Program.csv"}

# Canonical keyword spellings (CSV mixes cases, e.g. "GO SOLO" vs "Go Solo").
_KEYWORD_CANON = {"go solo": "Go Solo", "quick": "Quick", "blocker": "Blocker",
                  "adrenaline": "Adrenaline", "play": "Play", "attack": "Attack",
                  "defeated": "Defeated", "spend": "Spend", "call": "Call"}


def slugify(text: str) -> str:
    text = text.lower().replace(" - ", "--")
    return re.sub(r"[^a-z0-9\-]+", "-", text).strip("-")


def split_name(full_name: str) -> tuple[str, str]:
    """'Name - Subtitle' -> ('Name', 'Subtitle'). Only the first ' - ' splits."""
    if " - " in full_name:
        name, sub = full_name.split(" - ", 1)
        return name.strip(), sub.strip()
    return full_name.strip(), ""


def _split_list(value: str) -> list[str]:
    return [p.strip() for p in re.split(r"[;,]", value or "") if p.strip(" .")]


def _keywords(value: str) -> tuple[str, ...]:
    out: list[str] = []
    for k in _split_list(value):
        k = _KEYWORD_CANON.get(k.lower(), k)
        if k not in out:
            out.append(k)
    return tuple(out)


def _int(value: str) -> int | None:
    value = (value or "").strip()
    if not value:
        return None
    try:
        return int(value.lstrip("+"))  # Gear power modifiers look like "+3"
    except ValueError:
        return None


def _bool(value: str) -> bool | None:
    v = (value or "").strip().upper()
    return True if v == "TRUE" else False if v == "FALSE" else None


def _colour(value: str) -> Colour | None:
    try:
        return Colour((value or "").strip().title())
    except ValueError:
        return None


@dataclass
class CardDB:
    cards: dict[str, Card] = field(default_factory=dict)       # card_id -> Card
    by_full_name: dict[str, Card] = field(default_factory=dict)
    load_warnings: list[str] = field(default_factory=list)
    image_dir: Path | None = None          # where the card images live (data/card_images)

    def __len__(self) -> int:
        return len(self.cards)

    def __deepcopy__(self, memo):          # the card database never changes during a game; share it when cloning
        return self

    def get(self, key: str) -> Card | None:
        """Look up by card_id or exact full name (case-insensitive)."""
        return self.cards.get(key) or self.by_full_name.get(key.lower())

    def image_path(self, card: Card) -> Path | None:
        """Where this card's image is. The CSV `image_file` still points at an old location
        (../../raw/card_images/...), so only its file name is used."""
        if self.image_dir is None or not card.image_file:
            return None
        return self.image_dir / Path(card.image_file.replace("\\", "/")).name

    def of_type(self, t: CardType) -> list[Card]:
        return [c for c in self.cards.values() if c.card_type == t]

    @property
    def legends(self) -> list[Card]:
        return self.of_type(CardType.LEGEND)


def load_cards(data_dir: str | Path, image_dir: str | Path | None = None) -> CardDB:
    """Load the four card CSVs. Images are looked up in `image_dir` (default: <data_dir>/card_images)."""
    data_dir = Path(data_dir)
    db = CardDB(image_dir=Path(image_dir) if image_dir else data_dir / "card_images")
    for ctype, fname in FILES.items():
        path = data_dir / fname
        with path.open(encoding="utf-8-sig", newline="") as fh:
            reader = csv.DictReader(fh)
            for row in reader:
                full = (row.get("card_name") or "").strip()
                if not full:
                    continue
                name, sub = split_name(full)
                # Unit.csv has an unnamed trailing column holding a verification flag.
                verified = False
                extras = [v for k, v in row.items() if k in (None, "") for v in ([v] if isinstance(v, str) else v)]
                if any(e.strip().lower() == "verified" for e in extras):
                    verified = True
                card = Card(
                    card_id=slugify(full), full_name=full, name=name, subtitle=sub,
                    card_type=ctype, image_id=row.get("image_id", ""),
                    image_file=row.get("image_file", ""),
                    cost=_int(row.get("cost_eddies", "")),
                    ram_value=_int(row.get("ram_value", "")),
                    ram_colour=_colour(row.get("ram_colour", "")),
                    power=_int(row.get("power", "")),
                    traits=tuple(_split_list(row.get("current_traits", ""))),
                    keywords=_keywords(row.get("current_keywords", "")),
                    rules_text=(row.get("current_rules_text") or "").strip(),
                    sell_tag=bool(_bool(row.get("sell_tag", ""))),
                    eddie_symbol=bool(_bool(row.get("eddie_symbol", ""))),
                    verified=verified, raw=dict(row),
                )
                if card.card_id in db.cards:
                    db.load_warnings.append(f"duplicate card id {card.card_id!r} in {fname}")
                    continue
                db.cards[card.card_id] = card
                db.by_full_name[full.lower()] = card
    return db
