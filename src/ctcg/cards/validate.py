from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path

from .loader import CARD_IMAGE_SIZE, CardDB, png_size
from .models import CardType


@dataclass(frozen=True)
class Issue:
    severity: str   # "error" | "warning" | "info"
    card: str
    message: str

    def __str__(self) -> str:
        return f"[{self.severity.upper():7}] {self.card}: {self.message}"


def validate_cards(db: CardDB, project_root: str | Path | None = None) -> list[Issue]:   # project_root kept for compatibility
    issues: list[Issue] = [Issue("error", "-", w) for w in db.load_warnings]
    for c in db.cards.values():
        n = c.full_name
        if c.ram_colour is None:
            issues.append(Issue("error", n, f"missing/invalid RAM colour {c.raw.get('ram_colour')!r}"))
        if c.ram_value is None or c.ram_value < 0:
            issues.append(Issue("error", n, f"missing/invalid RAM value {c.raw.get('ram_value')!r}"))
        t = c.card_type
        raw_tag = (c.raw.get("sell_tag") or "").strip().upper()
        if raw_tag not in ("TRUE", "FALSE"):
            issues.append(Issue("error", n, f"sell_tag must be TRUE or FALSE, got {c.raw.get('sell_tag')!r}"))
        elif t in (CardType.GEAR, CardType.PROGRAM) and not c.sell_tag:
            issues.append(Issue("warning", n, f"{t.value} without a Sell Tag"))
        elif t == CardType.UNIT and c.sell_tag:
            issues.append(Issue("info", n, "Unit with a Sell Tag (can be sold from hand)"))
        if t == CardType.LEGEND:
            go_solo = "Go Solo" in c.keywords
            if go_solo and c.cost is None:
                issues.append(Issue("error", n, "Go Solo Legend has no Eddie cost"))
            if not go_solo and c.cost is not None:
                issues.append(Issue("warning", n, "Legend has a cost but no Go Solo keyword"))
            if c.power is None:
                issues.append(Issue("error", n, "Legend has no power"))
        else:
            if c.cost is None:
                issues.append(Issue("error", n, "missing Eddie cost"))
        if t == CardType.UNIT and c.power is None:
            issues.append(Issue("error", n, "Unit has no power"))
        if t == CardType.GEAR and c.power is None:
            issues.append(Issue("warning", n, "Gear has no power modifier"))
        if t == CardType.PROGRAM and c.power is not None:
            issues.append(Issue("warning", n, "Program has a power value"))
        if not c.rules_text:
            issues.append(Issue("warning", n, "empty rules text"))
        if not c.image_file:
            issues.append(Issue("warning", n, "no image_file in the CSV"))
        elif db.image_dir is not None and db.image_dir.exists():
            img = db.image_path(c)
            if not img.exists():
                issues.append(Issue("warning", n, f"image not found: {img}"))
            elif png_size(img) != CARD_IMAGE_SIZE:
                issues.append(Issue("warning", n, f"image is {png_size(img)}, expected {CARD_IMAGE_SIZE} (733x1024 PNG)"))
    if db.image_dir is not None and not db.image_dir.exists():
        issues.append(Issue("info", "-", f"card image folder not found: {db.image_dir} "
                                         "(copy it next to the CSVs as data/card_images)"))
    unverified = [c for c in db.cards.values() if not c.verified]
    if unverified:
        issues.append(Issue("info", "-", f"{len(unverified)} of {len(db)} cards are not marked verified"))
    return issues
