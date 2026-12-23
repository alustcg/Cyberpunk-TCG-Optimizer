"""Legend card text (all 26 Legends). GO SOLO and BLOCKER themselves are engine keywords."""
from __future__ import annotations

from ..cards import CardType
from . import fx
from .abilities import AURA_POWER, Ability, host_by_uid, host_of
from .abilities_units import (EOT, PLAY, _swap_opts, _trash_pick, _trash_to_hand, friendly, fu, me_host, reg, ru)
from .fx import add_mod, cond, defeat_unit, do, draw, pick, street, street_less, unit_opts, units
from .steps import (adjust_exact, defeat_ctx, did, discard, equip_targets, find_gear, fvals, gear_defeat, mod_friendly,
                    pairs, ready_eddies, search, traits, trash_n)


def choose(branches, key="m"):
    """'Choose one effect.' branches = [(id, label, steps)]."""
    return [pick(key, lambda g, run: [(k, lbl) for k, lbl, _ in branches]),
            *[cond(lambda g, run, k=k: run.ctx[key] == [k], steps) for k, _, steps in branches]]


def CALL(steps):
    from .abilities import trig
    return trig("call", steps, lambda g, c, h, i: i["legend"] == h.inst.uid)


def own(g, run):
    return me_host(g, run)


# ---------------------------------------------------------------- Adam Smasher
reg("Adam Smasher - Ender of Legends", PLAY([pick("t", ru()), defeat_ctx("t")]))

# ------------------------------------------------------------------------- Alt
def _prog_trash_opts(g, run):
    ps = g.players[run.me]
    return [(i.uid, i.card.full_name) for i in ps.trash if i.card.card_type == CardType.PROGRAM
            and g.payments(run.me, g.cost_of(run.me, i))]


def _alt_play(g, run):
    ps = g.players[run.me]
    for uid in run.ctx["t"]:
        inst = next(i for i in ps.trash if i.uid == uid)
        g._pay(run.me, g.payments(run.me, g.cost_of(run.me, inst))[0])
        g.play_program(run.me, inst, after="bottom", paid=True)


reg("Alt Cunningham - Soulkiller Architect",
    Ability("activated", spend=True, steps=(do(lambda g, run: add_mod(g, kind="program_discount", owner=run.me)),)),
    Ability("activated", pay=1, spend=True, steps=(pick("t", _prog_trash_opts, lo=0, hi=1), do(_alt_play))))

# ---------------------------------------------------------------------- Dexter
reg("Dexter DeShawn - Off the Grid",
    CALL(choose([("unit", "friendly Unit +2 power", [pick("t", fu()), mod_friendly("power", 2)]),
                 ("draw", "draw 1", [draw(1)])])),
    Ability("activated", spend=True, steps=tuple(fx.adjust_step(2, 0))))

reg("Dum Dum - Maelstrom Triggerman",
    CALL([*gear_defeat("gx"), cond(did("gx"), [draw(2)], [draw(1)])]),
    Ability("activated", pay=1, quick=True, steps=(
        pick("t", fu()), do(lambda g, run: [add_mod(g, kind="power", owner=run.me, uid=u,
                                                    amount=len(fx.find_unit(g, u)[1].gear))
                                            for u in run.ctx["t"] if fx.find_unit(g, u)]))))

# ---------------------------------------------------------------------- Evelyn
from .abilities import trig  # noqa: E402

reg("Evelyn Parker - Beautiful Enigma",
    trig("steal_batch", [do(lambda g, run: ready_eddies(g, run.me, 1))],
         lambda g, c, h, i: i["player"] == c and bool({"CORPO", "GANGER"} & set(i["traits"]))),
    Ability("activated", pay=1, spend=True, steps=(
        pick("t", ru()), do(lambda g, run: [add_mod(g, kind="must_attack", owner=run.me, uid=u,
                                                    until=("end", 1 - run.me)) for u in run.ctx["t"]]))))

# ------------------------------------------------------------------------ Goro
reg("Goro Takemura - Vengeful Bodyguard",
    Ability("activated", pay=1, spend=True, quick=True, steps=(
        pick("t", fu(lambda g, run, p, u: (u.inst.card.cost or 0) <= 4)),
        mod_friendly("grant", tag="Blocker"),
        cond(lambda g, run: pairs(g, run.me) >= 1, [mod_friendly("power", 1)]))),
    trig("block", [*discard("d", optional=True), cond(did("d"), [draw(1)])], friendly()))

# ----------------------------------------------------------------------- Hanako
reg("Hanako Arasaka - Daughter of the Emperor",
    Ability("activated", spend=True, steps=(
        pick("s", _swap_opts, lo=0, hi=1), do(lambda g, run: [fx.swap_gigs(g, a, b, run.me) for a, b in run.ctx["s"]]))),
    trig("start_of_turn", [do(lambda g, run: g._draw(run.me, pairs(g, run.me)))],
         lambda g, c, h, i: i["player"] == c))

# ----------------------------------------------------------------------- Jackie
def _pour_filter(g, c, h, i):
    return i["player"] == c and i["colour"] == "Blue" and i["ctype"] in ("Unit", "Gear")


def _pour_opts(g, run):
    out = []
    for x in g.players[run.me].gigs:
        for v in range(max(1, x.value - 2), x.value):
            out.append(((x.uid, v), f"d{x.sides}: {x.value} -> {v}"))
    return out


def _pour_apply(g, run):
    for uid, v in run.ctx["adj"]:
        fx.set_gig(g, uid, v, run.me)
        if v == 1:
            g._draw(run.me, 1)


reg("Jackie Welles - Pour One Out For Me", trig("play", [pick("adj", _pour_opts, lo=0, hi=1), do(_pour_apply)],
                                         _pour_filter, once=True))
# (Jackie Welles - Mama's Favorite: replacement effect handled in Game._defeat)

# ----------------------------------------------------------------------- Johnny
reg("Johnny Silverhand - Rocking Renegade", Ability(
    "activated", pay=lambda g, p, h: max(0, 2 - sum(1 for v in fvals(g, p) if v >= 8)), spend=True, steps=(
        pick("t", fu()), mod_friendly("attack_units_lag"),
        do(lambda g, run: [add_mod(g, kind="power", owner=run.me, uid=u, amount=2) for u in run.ctx["t"]
                           if fx.find_unit(g, u) and "ROCKER" in traits(fx.find_unit(g, u)[1].inst.card)]))))

# ------------------------------------------------------------------------- Judy
reg("Judy Álvarez - Braindance Maestro",
    trig("play", [pick("t", fu()), mod_friendly("power", 1)],
         lambda g, c, h, i: i["player"] == c and i["ctype"] == "Program" and "BRAINDANCE" in i["traits"]),
    Ability("activated", spend=True, steps=(
        trash_n(1), _trash_pick(CardType.PROGRAM, lo=0, hi=1), _trash_to_hand())))

# ------------------------------------------------------------------------ Kerry
def _reroll(g, run):
    if run.ctx["y"] == [True]:
        g.reroll_gig(run.ctx["info"]["gig"], run.me)


reg("Kerry Eurodyne - Axe, Attitude, Audience",
    trig("roll", [pick("y", lambda g, run: [(True, "ignore and reroll"), (False, "keep")]), do(_reroll)],
         lambda g, c, h, i: i["player"] == c and not i["reroll"]),
    trig("roll", [do(lambda g, run: g._draw(run.me, 3 if run.ctx["info"]["sides"] == 20 else 1))],
         lambda g, c, h, i: i["player"] == c and i["value"] in (1, i["sides"])))

# ----------------------------------------------------------------------- Muamar
reg("Muamar Reyes - El Capitán",
    CALL(choose([("imm", "friendly Unit can't be defeated in a fight", [pick("t", fu()), mod_friendly("fight_immune")]),
                 ("draw", "draw 1", [draw(1)])])),
    Ability("activated", spend=True, steps=tuple(adjust_exact((-1, 1)))))

# ------------------------------------------------------------------------ Padre
def _set_opts(g, run):
    out = []
    for pa, a in fx.gigs(g, run.me, "any"):
        for pb, b in fx.gigs(g, run.me, "any"):
            if pa != pb and b.value <= a.sides and b.value != a.value:
                out.append(((a.uid, b.uid), f"set p{pa} d{a.sides} ({a.value}) to {b.value}"))
    return out


reg("Padre - Man of the Cross",
    CALL(choose([("spend", "spend a rival Unit", [pick("t", ru()), do(lambda g, run: [
        g.spend_unit(fx.find_unit(g, u)[1]) for u in run.ctx["t"]])]), ("draw", "draw 1", [draw(1)])])),
    Ability("activated", spend=True, steps=(
        pick("p", _set_opts, lo=0, hi=1),
        do(lambda g, run: [fx.set_gig(g, a, fx.find_gig(g, b)[1].value, run.me, "set") for a, b in run.ctx["p"]]))))

# ------------------------------------------------------------------- Panam Palmer
def _host_gear_opts(g, run):
    h = host_of(g, run)
    return [(gi.uid, gi.card.full_name) for gi in h[2].gear] if h else []


def _move_gear(g, run):
    h = host_of(g, run)
    for gu in run.ctx["gx"]:
        for tu in run.ctx["tu"]:
            f = fx.find_unit(g, tu)
            gi = next((x for x in h[2].gear if x.uid == gu), None)
            if gi and f:
                h[2].gear.remove(gi)
                f[1].gear.append(gi)
                f[1].spent = False


def _equipped_all(g, run):
    ps = g.players[run.me]
    things = [u for u in ps.field if u.gear] + [s for s in ps.legends if s.face_up and s.gear]
    if len(things) >= 5:
        for t in things:
            t.spent = False


reg("Panam Palmer - Nomad Cavalry",
    Ability("activated", pay=2, spend=True, steps=(
        pick("gx", _host_gear_opts), pick("tu", fu(lambda g, run, p, u: not u.gear)), do(_move_gear))),
    EOT([do(_equipped_all)]))

# ---------------------------------------------------------------------- River Ward
def _hand_gear2(g, run):
    return [(i.uid, i.card.full_name) for i in g.players[run.me].hand
            if i.card.card_type == CardType.GEAR and (i.card.cost or 0) <= 2]


def _river_play(g, run):
    ps = g.players[run.me]
    for uid in run.ctx["g"]:
        inst = next(i for i in ps.hand if i.uid == uid)
        if run.ctx.get("tg"):
            ps.hand.remove(inst)
            g.play_gear(run.me, inst, run.ctx["tg"][0])


reg("River Ward - Detective on the Hunt",
    Ability("activated", spend=True, quick=True, steps=(
        pick("g", _hand_gear2),
        cond(did("g"), [pick("tg", equip_targets), do(_river_play)]))),
    trig("defeated", [
        pick("x", lambda g, run: [(i.uid, i.card.full_name) for i in g.players[run.me].deck[:2]]),
        do(lambda g, run: [g.players[run.me].trash.append(g.players[run.me].deck.pop(
            next(k for k, i in enumerate(g.players[run.me].deck) if i.uid == u))) for u in run.ctx["x"]])],
         lambda g, c, h, i: i["player"] == c and i["equipped"]))

# ---------------------------------------------------------------- Rogue (Preem Solo)
reg("Rogue Amendiares - Preem Solo", trig("steal", [cond(
    lambda g, run: run.ctx["info"]["value"] % 2 == 0, [draw(1)], discard("rd", who="rival"))],
    lambda g, c, h, i: i["player"] == c and i["is_legend"]))

# ------------------------------------------------------------------------ Royce / Saburo
AURA_POWER["Royce - Psycho on the Edge"] = lambda g, c, h, tgt, atk, fight: (
    2 * len(h.gear) if (tgt is h and g.turn_player == c) else 0)
AURA_POWER["Saburo Arasaka - Stubborn Patriarch"] = lambda g, c, h, tgt, atk, fight: (
    1 if atk and g.controller_of(tgt) == c and "ARASAKA" in traits(tgt.inst.card) else 0)

# ------------------------------------------------------------------------- Sasha
def _sasha(g, run):
    ps = g.players[run.me]
    if ps.deck:
        top = ps.deck.pop(0)
        ps.hand.append(top)
        add_mod(g, kind="power", owner=run.me, uid=run.ctx["host"], amount=top.card.cost or 0)


reg("Sasha Yakovleva - Won't Let You Down",
    trig("attack", [do(_sasha)], lambda g, c, h, i: i["host"] == h.inst.uid),
    trig("defeated", [*discard("d", who="rival")], lambda g, c, h, i: i["host"] == h.inst.uid))

# ----------------------------------------------------------------------- V / Viktor / Wakako / Yorinobu
reg("V - Streetkid", CALL([trash_n(3), _trash_pick(CardType.PROGRAM, pred=lambda g, run, i:
                                                     "BRAINDANCE" in traits(i.card), scoped=False), _trash_to_hand()]))
reg("Viktor Vektor - Sit Down and Relax", CALL(search(
    "s", 5, lambda g, run, i: i.card.card_type == CardType.GEAR and (i.card.cost or 0) <= 2, lo=0, hi=2)))
reg("Wakako Okada - Peace and Harmony",
    CALL(choose([("pow", "rival Unit -2 power", [pick("t", ru()), mod_friendly("power", -2)]),
                 ("draw", "draw 1", [draw(1)])])),
    Ability("activated", spend=True, steps=tuple(fx.adjust_step(0, 2))))


def _yori_lt20(g, run):
    s = street(g, run.me)
    return s is None or s < 20


reg("Yorinobu Arasaka - Embracing Destruction", trig("attack", [
    draw(1), cond(_yori_lt20, discard("d"))],
    lambda g, c, h, i: i["player"] == c and "ARASAKA" in i["traits"], once=True))
