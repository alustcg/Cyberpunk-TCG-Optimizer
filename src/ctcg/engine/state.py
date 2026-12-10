from __future__ import annotations
from dataclasses import dataclass, field as dfield

from ..cards import Card, CardType


@dataclass(eq=False)
class CardInst:
    """A physical card in a game."""
    uid: int
    card: Card
    owner: int


@dataclass
class Gig:
    sides: int
    value: int
    uid: int = 0

    @property
    def is_min(self) -> bool:
        return self.value == 1

    @property
    def is_max(self) -> bool:
        return self.value == self.sides


@dataclass
class LegendSlot:
    inst: CardInst
    face_up: bool = False
    spent: bool = False
    known: bool = False          # owner has looked at it (still face-down)
    revealed: bool = False       # the rival knows which Legend it is (e.g. Bo1 / after game 1), though it is face-down
    gear: list[CardInst] = dfield(default_factory=list)


@dataclass
class EddieSlot:
    inst: CardInst          # face-down card; counts as one Eddie
    spent: bool = False
    revealed: bool = True   # sold from hand: shown to the rival. Created by an effect (Bootleg): not revealed


def _power(inst: CardInst, gear: list[CardInst]) -> int:
    total = (inst.card.power or 0) + sum(g.card.power or 0 for g in gear)
    return max(0, total)    # negative values are treated as 0 [2.10.1]


@dataclass(eq=False)
class FieldUnit:
    inst: CardInst
    spent: bool = False
    lag: bool = True
    gear: list[CardInst] = dfield(default_factory=list)
    attack_override: bool = False      # e.g. Go Solo: may attack this turn despite Lag
    entered_turn: int = 0              # turn number it entered the field

    @property
    def is_legend(self) -> bool:
        return self.inst.card.card_type == CardType.LEGEND

    @property
    def power(self) -> int:
        return _power(self.inst, self.gear)

    @property
    def keywords(self) -> tuple[str, ...]:
        return self.inst.card.keywords


@dataclass
class PlayerState:
    deck: list[CardInst] = dfield(default_factory=list)      # index 0 = top
    hand: list[CardInst] = dfield(default_factory=list)
    field: list[FieldUnit] = dfield(default_factory=list)
    legends: list[LegendSlot] = dfield(default_factory=list)  # left-to-right
    eddies: list[EddieSlot] = dfield(default_factory=list)
    trash: list[CardInst] = dfield(default_factory=list)
    removed: list[CardInst] = dfield(default_factory=list)
    limbo: list[CardInst] = dfield(default_factory=list)     # Programs mid-resolution (outside every area)
    fixer: list[int] = dfield(default_factory=list)           # dice (sides) not yet rolled
    gigs: list[Gig] = dfield(default_factory=list)
    mulligan_used: bool = False
    known_top_uid: int | None = None     # uid of the top deck card if its owner knows it (valid only while it is on top)
    called: bool = False
    sold: bool = False

    @property
    def street_cred(self) -> int | None:
        """Sum of Gig values, or None (Null) with no Gigs."""
        return sum(g.value for g in self.gigs) if self.gigs else None

    def card_count(self) -> int:
        n = (len(self.deck) + len(self.hand) + len(self.eddies) + len(self.trash) + len(self.removed)
             + len(self.limbo))
        n += sum(1 + len(s.gear) for s in self.legends)
        n += sum(1 + len(u.gear) for u in self.field)
        return n
