from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum


class CardType(str, Enum):
    LEGEND = "Legend"
    UNIT = "Unit"
    GEAR = "Gear"
    PROGRAM = "Program"


class Colour(str, Enum):
    RED = "Red"
    GREEN = "Green"
    BLUE = "Blue"
    YELLOW = "Yellow"


@dataclass(frozen=True)
class Card:
    """One printed card. Immutable so game states can share it safely."""
    card_id: str                 # unique key, e.g. "adam-smasher--ender-of-legends"
    full_name: str               # "Adam Smasher - Ender of Legends" (name + subtitle identifies a card)
    name: str                    # "Adam Smasher"
    subtitle: str                # "Ender of Legends" ('' if none)
    card_type: CardType
    image_id: str
    image_file: str
    cost: int | None             # Eddies; Legends only have one if they have GO SOLO
    ram_value: int | None
    ram_colour: Colour | None
    power: int | None            # Units/Legends: power. Gear: power modifier. Programs: None
    traits: tuple[str, ...]
    keywords: tuple[str, ...]
    rules_text: str
    sell_tag: bool = False
    eddie_symbol: bool = False
    verified: bool = False
    raw: dict = field(default_factory=dict, compare=False, hash=False, repr=False)

    # Selling and spending are different things.
    @property
    def has_sell_tag(self) -> bool:
        """CSV `sell_tag` column: the card may be sold from hand (rules 3.12.1)."""
        return self.sell_tag

    @property
    def can_be_sold_from_hand(self) -> bool:
        return self.sell_tag and self.card_type != CardType.LEGEND     # Legends are never in hand

    @property
    def can_pay_while_face_down(self) -> bool:
        """A Legend is spent for 1 Eddie while face-down (its default state in the Legends area),
        and any card bearing the Eddie symbol may be spent while face-down (e.g. in the Eddies
        area after being sold)."""
        return self.card_type == CardType.LEGEND or self.eddie_symbol

    @property
    def can_pay_while_face_up(self) -> bool:
        """Spending a face-up card shows it, so only the Eddie symbol (CSV `eddie_symbol` column)
        allows it. Independent of sell_tag, which only gates selling from hand."""
        return self.eddie_symbol

    def __deepcopy__(self, memo):  # cards are immutable; share them when cloning game states
        return self
