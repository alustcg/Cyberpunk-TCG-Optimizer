"""Human-readable descriptions of game actions and positions, for the game viewer."""
from __future__ import annotations

from ..engine import (Activate, Attack, Block, Call, Choose, EndReact, Game, Mulligan, Pass, Play, PlayLegend,
                      RollGig, Sell, StealGig)


def _unit_name(g: Game, p: int, i: int) -> str:
    try:
        return g.players[p].field[i].inst.card.full_name
    except IndexError:
        return f"unit {i}"


def describe_action(g: Game, a) -> str:
    p = g.active
    ps = g.players[p]
    if isinstance(a, Mulligan):
        return "Mulligan (redraw the opening hand)" if a.do else "Keep the opening hand"
    if isinstance(a, RollGig):
        return f"Roll the d{a.sides} into the Gig area"
    if isinstance(a, Pass):
        return "End the turn"
    if isinstance(a, Sell):
        return f"Sell {ps.hand[a.hand_index].card.full_name} as an Eddie"
    if isinstance(a, Call):
        return f"Call a Legend (face-down slot {a.slot})" + (" for free" if not a.pay.eddies and not a.pay.legends else "")
    if isinstance(a, Play):
        name = ps.hand[a.hand_index].card.full_name
        if a.target is not None:
            host = (_unit_name(g, p, a.target.index) if a.target.kind == "unit"
                    else ps.legends[a.target.index].inst.card.full_name)
            return f"Play {name} (equip to {host})"
        return f"Play {name}"
    if isinstance(a, PlayLegend):
        return f"Play Legend {ps.legends[a.slot].inst.card.full_name} onto the field"
    if isinstance(a, Activate):
        for ctrl, kind, host, cinst, abl in g.sources():
            if cinst.uid == a.source:
                return f"Activate {cinst.card.full_name}: {abl[a.index].label or 'effect'}"
        return "Activate an effect"
    if isinstance(a, Attack):
        who = _unit_name(g, p, a.unit)
        if a.target.kind == "gigs":
            return f"{who} attacks the Gig area"
        return f"{who} attacks {_unit_name(g, 1 - p, a.target.index)}"
    if isinstance(a, Block):
        return f"Block with {_unit_name(g, p, a.unit)}"
    if isinstance(a, EndReact):
        return "No reaction"
    if isinstance(a, StealGig):
        gigs = g.players[1 - p].gigs
        x = gigs[a.index] if a.index < len(gigs) else None
        return f"Steal the d{x.sides} Gig showing {x.value}" if x else "Steal a Gig"
    if isinstance(a, Choose):
        d = g.decision
        picks = [str(d.labels[i]) for i in a.picks] if d else [str(i) for i in a.picks]
        return "Choose: " + (", ".join(picks) if picks else "nothing")
    return type(a).__name__


def snapshot(g: Game) -> dict:
    """Full (god-mode) view of the position, for the viewer."""
    def side(p: int) -> dict:
        ps = g.players[p]
        return {
            "gigs": [{"sides": x.sides, "value": x.value} for x in ps.gigs],
            "street": sum(x.value for x in ps.gigs) if ps.gigs else None,
            "fixer": list(ps.fixer),
            "deck": len(ps.deck), "trash": [i.card.full_name for i in ps.trash[-12:]], "trash_n": len(ps.trash),
            "removed_n": len(ps.removed),
            "hand": [{"name": i.card.full_name, "type": i.card.card_type.value, "id": i.card.card_id} for i in ps.hand],
            "field": [{"name": u.inst.card.full_name, "id": u.inst.card.card_id, "power": g.unit_power(u),
                       "spent": u.spent, "lag": u.lag, "legend": u.is_legend,
                       "gear": [x.card.full_name for x in u.gear]} for u in ps.field],
            "legends": [{"name": s.inst.card.full_name, "id": s.inst.card.card_id, "face_up": s.face_up,
                         "spent": s.spent, "known": s.known, "gear": [x.card.full_name for x in s.gear]}
                        for s in ps.legends],
            "eddies": len(ps.eddies), "eddies_ready": sum(1 for e in ps.eddies if not e.spent),
        }
    return {"turn": g.turn_number, "turn_player": g.turn_player, "phase": g.phase.value, "active": g.active,
            "overtime": g.overtime, "players": [side(0), side(1)],
            "decision": ({"prompt": g.decision.prompt, "labels": [str(x) for x in g.decision.labels]}
                         if g.decision is not None else None)}
