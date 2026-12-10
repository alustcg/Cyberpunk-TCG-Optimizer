from __future__ import annotations
from dataclasses import dataclass


@dataclass(frozen=True)
class Payment:
    """How a cost is paid: `eddies` ready Eddie cards plus these Legends-area slots (1 each)."""
    eddies: int = 0
    legends: tuple[int, ...] = ()


@dataclass(frozen=True)
class Target:
    kind: str            # "unit" (friendly field), "rival_unit", "legend" (friendly Legends-area slot), "gigs"
    index: int = -1


class Action:  # marker base
    pass


@dataclass(frozen=True)
class Mulligan(Action):
    do: bool


@dataclass(frozen=True)
class RollGig(Action):
    sides: int


@dataclass(frozen=True)
class Pass(Action):
    pass


@dataclass(frozen=True)
class Sell(Action):
    hand_index: int


@dataclass(frozen=True)
class Call(Action):
    slot: int
    pay: Payment


@dataclass(frozen=True)
class Play(Action):
    hand_index: int
    pay: Payment
    target: Target | None = None      # Gear only: where to equip


@dataclass(frozen=True)
class PlayLegend(Action):
    slot: int
    pay: Payment


@dataclass(frozen=True)
class Attack(Action):
    unit: int
    target: Target


@dataclass(frozen=True)
class EndReact(Action):
    pass


@dataclass(frozen=True)
class Block(Action):
    unit: int


@dataclass(frozen=True)
class StealGig(Action):
    index: int


@dataclass(frozen=True)
class Choose(Action):
    """Answer to an effect's decision: indices into `game.decision.options`."""
    picks: tuple[int, ...]


@dataclass(frozen=True)
class Activate(Action):
    """Use an activated effect printed on a card (e.g. an equipped Gear's)."""
    source: int            # uid of the card whose text holds the effect
    index: int             # which of that card's abilities
    pay: Payment = Payment()
