from __future__ import annotations
import re
from dataclasses import dataclass, field
from enum import Enum

from ..versioning.source import SourceRecord


def slugify(text: str) -> str:
    """Canonical slug: lowercase, ' - ' becomes a double dash, every other run
    of non-alphanumerics collapses to a single dash, leading/trailing dashes
    stripped. This is the single canonical copy; ``ctcg.cards.loader``
    re-exports it."""
    text = text.lower().replace(" - ", "--")
    return re.sub(r"[^a-z0-9\-]+", "-", text).strip("-")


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


#: Shared provenance record for a derived ``printing_key`` (R7). The key is a
#: stable internal handle computed from ``full_name``; it is explicitly
#: labelled ``derived`` — never presented as an authoritative identifier.
PRINTING_KEY_DERIVATION = SourceRecord(
    description="Derived deterministically from Card.full_name via canonical slugification.",
    verification_status="derived",
    derived_from="full_name",
)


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

    # Canonical card identity (R7). The current card CSVs carry no
    # authoritative set or printing identifier, so all of these are None by
    # default and stay honestly None; the loader passes no identity kwargs.
    # ``printing_key`` is derived in ``__post_init__`` (labelled via
    # PRINTING_KEY_DERIVATION). The model retains the ability to accept an
    # authoritative printing/set identifier when one is supplied (with its
    # source), recorded exactly as provided.
    set_id: str | None = None
    set_id_source: SourceRecord | None = None
    printed_text: str | None = None
    printed_text_source: SourceRecord | None = None
    printing_key: str | None = None
    printing_key_source: SourceRecord | None = None
    printing_id: str | None = None
    printing_id_source: SourceRecord | None = None

    def __post_init__(self) -> None:
        # A full_name that slugifies to nothing would silently yield an empty
        # printing_key — an identity defect, not a legal card.
        if not slugify(self.full_name):
            raise ValueError(
                f"Card.full_name {self.full_name!r} must slugify to a non-empty "
                "printing key (it must contain at least one alphanumeric character)")
        # Orphan-provenance rule, uniform for all four identity pairs:
        # (None, None) is fine; a value without its source, or a source
        # without its value, is a metadata defect. Status matrix: set_id /
        # printed_text / printing_id require a verified source; printing_key
        # accepts verified or derived. unverified / conflicting are rejected.
        for value_name, source_name, allowed in (
            ("set_id", "set_id_source", ("verified",)),
            ("printed_text", "printed_text_source", ("verified",)),
            ("printing_id", "printing_id_source", ("verified",)),
            ("printing_key", "printing_key_source", ("verified", "derived")),
        ):
            value = getattr(self, value_name)
            source = getattr(self, source_name)
            if value is not None and (not isinstance(value, str) or not value.strip()):
                raise ValueError(f"Card.{value_name} must be a non-empty string when provided")
            if source is not None and not isinstance(source, SourceRecord):
                raise ValueError(f"Card.{source_name} must be a SourceRecord or None")
            if (value is None) != (source is None):
                raise ValueError(
                    f"Card.{value_name} and Card.{source_name} must be provided together "
                    "(a value without a source, or a source without a value, is a defect)")
            if source is not None and source.verification_status not in allowed:
                raise ValueError(
                    f"Card.{value_name} requires a source with status one of {allowed} "
                    f"(found {source.verification_status!r})")
        # Single canonical derivation path: with no identity supplied,
        # printing_key is derived from full_name and labelled as derived.
        if self.printing_key is None and self.printing_key_source is None:
            object.__setattr__(self, "printing_key", slugify(self.full_name))
            object.__setattr__(self, "printing_key_source", PRINTING_KEY_DERIVATION)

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
