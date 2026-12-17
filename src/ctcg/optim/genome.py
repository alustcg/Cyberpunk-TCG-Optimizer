"""Deck 'genome' operations for the optimiser: legality repair, mutation and crossover.

A deck is: 3 Legends + 40-50 main-deck cards + a 0-7 card sideboard, at most 3 copies of a card across both,
and every card's RAM must fit the Legends' RAM limits (Tournament Rules D.1, Comprehensive Rules 3.20).
"""
from __future__ import annotations
import random
from collections import Counter

from ..cards import CardDB, Deck, validate_deck
from ..cards.deck import MAIN_MIN, MAIN_MAX, SIDEBOARD_MAX
from ..cards.deckgen import legal_pool

SIDE = SIDEBOARD_MAX


def copy_deck(d: Deck) -> Deck:
    return Deck(legends=list(d.legends), main=dict(d.main), sideboard=dict(d.sideboard))


def key(d: Deck) -> tuple:
    """A hashable identity for a decklist (used to drop duplicates)."""
    return (tuple(sorted(d.legends)), tuple(sorted(d.main.items())), tuple(sorted(d.sideboard.items())))


def _total(d: Deck, name: str) -> int:
    return d.main.get(name, 0) + d.sideboard.get(name, 0)


def _add(zone: dict, name: str, n: int = 1) -> None:
    zone[name] = zone.get(name, 0) + n
    if zone[name] <= 0:
        zone.pop(name, None)


def repair(deck: Deck, db: CardDB, rng: random.Random, main_target: int | None = None, side_target: int | None = None) -> Deck:
    """Make a deck legal: drop cards that no longer fit the Legends, enforce 3 copies, refill to size."""
    d = copy_deck(deck)
    pool = legal_pool(db, d.legends)
    allowed = {c.full_name for c in pool}
    for zone in (d.main, d.sideboard):
        for name in list(zone):
            if name not in allowed:
                del zone[name]
    for zone in (d.main, d.sideboard):                       # copies across both zones
        for name in list(zone):
            over = _total(d, name) - 3
            if over > 0:
                _add(zone, name, -min(over, zone[name]))
    main_target = main_target if main_target is not None else max(MAIN_MIN, min(MAIN_MAX, sum(d.main.values())))
    side_target = side_target if side_target is not None else max(0, min(SIDE, sum(d.sideboard.values())))
    while sum(d.main.values()) > MAIN_MAX:
        _add(d.main, rng.choice(list(d.main)), -1)
    for zone, target in ((d.main, main_target), (d.sideboard, side_target)):
        while sum(zone.values()) > target:
            _add(zone, rng.choice(list(zone)), -1)
        guard = 0
        while sum(zone.values()) < target and guard < 5000:
            guard += 1
            c = rng.choice(pool).full_name
            if _total(d, c) < 3:
                _add(zone, c)
    assert not validate_deck(d, db), validate_deck(d, db)
    return d


def _random_card(d: Deck, pool, rng: random.Random, exclude: str | None = None) -> str | None:
    for _ in range(200):
        c = rng.choice(pool).full_name
        if c != exclude and _total(d, c) < 3:
            return c
    return None


def mutate(deck: Deck, db: CardDB, rng: random.Random) -> Deck:
    """One random change (occasionally two): swap a main card, swap a sideboard card, move a card between main
    and sideboard, resize the main deck, or (rarely) replace a Legend and repair what no longer fits."""
    d = copy_deck(deck)
    pool = legal_pool(db, d.legends)
    ops = rng.choices(["swap_main", "swap_side", "main_side", "resize", "legend"], weights=[8, 3, 3, 1, 1],
                      k=2 if rng.random() < 0.25 else 1)
    for op in ops:
        if op == "swap_main" and d.main:
            out = rng.choice(list(d.main))
            new = _random_card(d, pool, rng, exclude=out)
            if new:
                _add(d.main, out, -1); _add(d.main, new)
        elif op == "swap_side" and d.sideboard:
            out = rng.choice(list(d.sideboard))
            new = _random_card(d, pool, rng, exclude=out)
            if new:
                _add(d.sideboard, out, -1); _add(d.sideboard, new)
        elif op == "main_side" and d.main and d.sideboard:
            m, s = rng.choice(list(d.main)), rng.choice(list(d.sideboard))
            if m != s:
                _add(d.main, m, -1); _add(d.sideboard, m); _add(d.sideboard, s, -1); _add(d.main, s)
        elif op == "resize":
            n = sum(d.main.values())
            if n < MAIN_MAX and (n <= MAIN_MIN or rng.random() < 0.5):
                new = _random_card(d, pool, rng)
                if new:
                    _add(d.main, new)
            elif n > MAIN_MIN:
                _add(d.main, rng.choice(list(d.main)), -1)
        elif op == "legend":
            i = rng.randrange(3)
            names = {n.split(" - ")[0] for k, n in enumerate(d.legends) if k != i}
            options = [lg.full_name for lg in db.legends if lg.name not in names and lg.full_name not in d.legends]
            d.legends[i] = rng.choice(options)
            pool = legal_pool(db, d.legends)
    return repair(d, db, rng)


def crossover(a: Deck, b: Deck, db: CardDB, rng: random.Random) -> Deck:
    """Legends from one parent; each card slot comes from either parent; then repair."""
    d = Deck(legends=list(rng.choice([a, b]).legends), main={}, sideboard={})
    for zone_name in ("main", "sideboard"):
        pa, pb = getattr(a, zone_name), getattr(b, zone_name)
        out = getattr(d, zone_name)
        for name in set(pa) | set(pb):
            n = pa.get(name, 0) if rng.random() < 0.5 else pb.get(name, 0)
            if n:
                out[name] = n
    return repair(d, db, rng)


def diff(old: Deck, new: Deck) -> dict:
    """What changed between two decklists (for generation logs)."""
    def delta(x: dict, y: dict) -> dict:
        c = Counter(y); c.subtract(Counter(x))
        return {k: v for k, v in sorted(c.items()) if v}
    return {"legends": [l for l in new.legends if l not in old.legends],
            "main": delta(old.main, new.main), "sideboard": delta(old.sideboard, new.sideboard)}
