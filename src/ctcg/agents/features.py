"""Numeric description of a position, for the learned evaluator."""
from __future__ import annotations

from ..engine import Game
from .common import evaluate

NAMES: list[str] = []


def _side(g: Game, p: int) -> list[float]:
    ps = g.players[p]
    pw = [g.unit_power(u) for u in ps.field]
    ready = [g.unit_power(u) for u in ps.field if not u.spent]
    vals = [x.value for x in ps.gigs]
    return [
        len(ps.gigs), sum(vals), sum(1 for x in ps.gigs if x.value == x.sides), sum(1 for x in ps.gigs if x.value >= 8),
        len(ps.field), sum(pw), sum(ready), max(pw, default=0), sum(1 for u in ps.field if u.lag),
        sum(len(u.gear) for u in ps.field), sum(1 for u in ps.field if "Blocker" in u.keywords),
        len(ps.hand), len(ps.eddies), sum(1 for e in ps.eddies if not e.spent),
        sum(1 for s in ps.legends if s.face_up), sum(1 for s in ps.legends if not s.spent), len(ps.legends),
        len(ps.deck), len(ps.trash), len(ps.fixer), sum(1 for u in ps.field if u.is_legend),
    ]


SIDE_NAMES = ["gigs", "street", "max_gigs", "gigs_8plus", "units", "power", "ready_power", "best_unit", "lagging",
              "gear", "blockers", "hand", "eddies", "ready_eddies", "legends_up", "legends_ready", "legends",
              "deck", "trash", "fixer", "legend_units"]


def features(g: Game, p: int) -> list[float]:
    """Features from player p's point of view: p's side, the rival's side, their differences, and the game clock."""
    me, rv = _side(g, p), _side(g, 1 - p)
    diff = [a - b for a, b in zip(me, rv)]
    return me + rv + diff + [g.turn_number / 10.0, 1.0 if g.overtime else 0.0, 1.0 if g.turn_player == p else 0.0,
                             1.0 if g.base_phase.value == "main" else 0.0, evaluate(g, p)]


NAMES = [f"me_{n}" for n in SIDE_NAMES] + [f"rival_{n}" for n in SIDE_NAMES] + [f"diff_{n}" for n in SIDE_NAMES] + \
        ["turn", "overtime", "my_turn", "main_phase", "hand_diff"]
