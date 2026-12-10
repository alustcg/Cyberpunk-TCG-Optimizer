"""Random legal deck generation (engine smoke tests, tournament fields, optimiser seeds)."""
from __future__ import annotations
import random

from .deck import Deck, ram_limits, validate_deck
from .loader import CardDB
from .models import CardType


def legal_pool(db: CardDB, legend_names: list[str]):
    """Every non-Legend card whose RAM fits within the three Legends' RAM limits."""
    limits = ram_limits([db.get(n) for n in legend_names])
    return [c for c in db.cards.values() if c.card_type != CardType.LEGEND and c.ram_colour is not None
            and c.ram_value is not None and c.ram_value <= limits[c.ram_colour]]


def random_deck(db: CardDB, rng: random.Random, main_size: int = 40, side: int = 0,
                legends: list[str] | None = None) -> Deck:
    """A random legal deck. `side` = sideboard size (0 or 7); `legends` fixes the three Legends."""
    while True:
        if legends is None:
            chosen = [lg.full_name for lg in rng.sample(db.legends, 3)]
            if len({n.split(" - ")[0] for n in chosen}) < 3:
                continue
        else:
            chosen = list(legends)
        pool = legal_pool(db, chosen)
        if len(pool) * 3 < main_size + side:
            if legends is not None:
                raise ValueError("not enough legal cards for these Legends")
            continue
        main: dict[str, int] = {}
        sideb: dict[str, int] = {}
        copies: dict[str, int] = {}
        for zone, size in ((main, main_size), (sideb, side)):
            total = 0
            while total < size:
                c = rng.choice(pool)
                if copies.get(c.full_name, 0) < 3:
                    copies[c.full_name] = copies.get(c.full_name, 0) + 1
                    zone[c.full_name] = zone.get(c.full_name, 0) + 1
                    total += 1
        deck = Deck(legends=chosen, main=main, sideboard=sideb)
        assert not validate_deck(deck, db)
        return deck
