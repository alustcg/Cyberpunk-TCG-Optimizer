"""Unit card text (all 73 Units). Vanilla Units need no entry."""
from __future__ import annotations
from dataclasses import replace

from ..cards import CardType
from . import fx
from .abilities import (ABILITIES, ATTACK_RULES, CANT_ATTACK, CARD_COST, COST_AURA, FIGHT_WINS_VS, FREE_CALL,
                        RIVAL_ATTACK_BAN, UNBLOCKABLE, AURA_POWER, Ability, host_by_uid, host_is, host_of,
                        my_turn, trig)
from .fx import add_mod, cond, defeat_unit, do, draw, pick, street, street_even, street_less, unit_opts, units
from .steps import (adjust_exact, bottom_ctx, call_free_steps, defeat_ctx, did, discard, equip_targets, fvals,
                    gear_defeat, look_all_facedown, mod_friendly, mod_power, pairs, pay_canonical, P, ready_eddies,
                    ready_host, search, street_gap10, street_more, traits, trash_n)


def reg(name, *abilities):
    ABILITIES[name] = [replace(a, label=a.label or f"{name}: {a.event or 'activated'}") for a in abilities]


def friendly(key="player"):
    return lambda g, c, h, i: i[key] == c


def ru(pred=None):
    return unit_opts("rival", pred)


def fu(pred=None):
    return unit_opts("friendly", pred)


def me_host(g, run):
    h = host_of(g, run)
    return h[2] if h else None


def host_power(g, run):
    u = me_host(g, run)
    return g.unit_power(u) if u else 0


def PLAY(steps):
    return trig("play", steps, host_is("inst"))


def ATTACK(steps):
    return trig("attack", steps, host_is("host"))


def DEFEATED(steps):
    return trig("defeated", steps, host_is("host"))


def EOT(steps, extra=None):
    return trig("end_of_turn", steps, (lambda g, c, h, i: g.turn_player == c and extra(g, c, h, i)) if extra else my_turn)


def ready_unit_step(key):
    return do(lambda g, run: [setattr(fx.find_unit(g, u)[1], "spent", False) for u in run.ctx[key] if fx.find_unit(g, u)])


def set_cost(name, fn):
    CARD_COST[name] = fn


# ============================================================================ Units
reg("6th Street Recruits", trig("steal", fx.adjust_step(6, 0), friendly()))

reg("Adam Smasher - Metal Over Meat", PLAY([do(lambda g, run: [
    defeat_unit(g, u.inst.uid) for _, u in list(units(g, run.me, "any")) if u.inst.uid != run.ctx["host"]])]))


def _alt_spent(g, c, h, i):
    f = host_by_uid(g, i["host"])
    return f is not None and f[1] == c and bool(f[2].gear)


reg("Alt Cunningham - Mother of Daemons",
    trig("spent", [draw(1)], _alt_spent),
    trig("would_steal", [
        *discard("x", optional=True, pred=lambda g, run, i: i.card.cost == run.ctx["info"]["value"]),
        do(lambda g, run: run.ctx["x"] and g.steals[run.ctx["info"]["proc"]].prevented.add(run.ctx["info"]["gig"]))],
         lambda g, c, h, i: i["player"] != c))

reg("Augmented Negotiators", trig("block", [*discard("d", who="rival")], host_is("host")))

reg("Caliber - Totentanz's Top Dog",
    PLAY([pick("t", ru(lambda g, run, p, u: (u.inst.card.cost or 0) <= 2)), defeat_ctx("t")]),
    DEFEATED([*discard("d1", who="rival"),
              cond(lambda g, run: bool(run.ctx["d1_cost"]) and run.ctx["d1_cost"][0] in fvals(g, run.me),
                   discard("d2", who="rival"))]))

reg("Chrome Fang", PLAY([do(lambda g, run: add_mod(g, kind="steal_cap_unit", owner=run.me,
                                                     until=("start", run.me)))]))
CANT_ATTACK["Corpo Security"] = lambda g, c, h: True
reg("Delamain - Rideshare AI", PLAY([draw(2)]))
reg("Delamain Cab", EOT([do(lambda g, run: ready_eddies(g, run.me, 1))],
                        lambda g, c, h, i: h.inst.uid in g.turn_flags.get("stole", set())))
reg("Dexter DeShawn - One Last Chance",
    PLAY(fx.adjust_step(1, 1)), ATTACK(fx.adjust_step(1, 1)),
    DEFEATED([cond(lambda g, run: street_gap10(g, run.me, 1 - run.me), [draw(2)])]))


def _sombrero_ask(g, run):
    return [(True, "pay 2 Eddies"), (False, "don't")] if g.payments(run.me, 2) else []


def _max_gigs(g, run):
    return [(x.uid, f"d{x.sides}={x.value}") for x in g.players[run.me].gigs if x.value == x.sides]


reg("El Sombrerón - La Venganza Lenta", ATTACK([
    pick("y", _sombrero_ask),
    cond(lambda g, run: run.ctx["y"] == [True], [
        do(lambda g, run: pay_canonical(g, run, 2)), pick("m", _max_gigs),
        do(lambda g, run: [mod_power(g, run.ctx["host"], fx.find_gig(g, u)[1].value, run.me)
                           for u in run.ctx["m"]])])]))

reg("Evelyn Parker - Scheming Siren", ATTACK([
    draw(1), cond(lambda g, run: street_more(g, run.me, 1 - run.me), discard("e"))]))
reg("Field Operator", PLAY([cond(lambda g, run: street_even(g, run.me), [draw(1)])]))
reg("Gilded Matón", PLAY([*gear_defeat("gx"), cond(did("gx"), [
    pick("t", ru(lambda g, run, p, u: (u.inst.card.cost or 0) <= 3)), defeat_ctx("t")])]))


def _trash_pick(ctype, key="t", pred=None, lo=1, hi=1, scoped=True):
    def opts(g, run):
        keep = run.ctx.get("tr") if scoped else None
        return [(i.uid, i.card.full_name) for i in g.players[run.me].trash
                if i.card.card_type == ctype and (keep is None or i.uid in keep)
                and (pred is None or pred(g, run, i))]
    return pick(key, opts, lo=lo, hi=hi)


def _trash_to_hand(key="t"):
    def f(g, run):
        ps = g.players[run.me]
        for uid in run.ctx[key]:
            inst = next((i for i in ps.trash if i.uid == uid), None)
            if inst:
                ps.trash.remove(inst)
                ps.hand.append(inst)
    return do(f)


reg("Hacked Corpo", PLAY([trash_n(3), _trash_pick(CardType.PROGRAM), _trash_to_hand()]))


def _all_legends_up(g, run):
    return all(s.face_up for s in g.players[run.me].legends)


reg("Goro Takemura - Losing His Way", ATTACK([
    cond(_all_legends_up, [do(lambda g, run: mod_power(g, run.ctx["host"], 5, run.me))])]))
reg("Hanako Arasaka - In a Gilded Cage", PLAY(search("s", 4, lambda g, run, i: i.card.cost in fvals(g, run.me),
                                                      lo=0, hi=4)))
reg("Heywood Ripperdoc", PLAY([*gear_defeat("gx"), cond(
    lambda g, run: bool(run.ctx["gx_cost"]) and run.ctx["gx_cost"][0] in fvals(g, run.me), [draw(1)])]))
CANT_ATTACK["Jacked-In Voodoo Boy"] = lambda g, c, h: g.turn_flags.get(("prog", c), 0) == 0

reg("Jackie Welles - Ride or Die Choom",
    ATTACK([do(lambda g, run: mod_power(g, run.ctx["host"], 2 * sum(1 for v in fvals(g, run.me) if v % 2 == 0), run.me))]),
    DEFEATED([do(lambda g, run: g._draw(run.me, sum(1 for v in fvals(g, run.me) if v % 2 == 1)))]))
reg("Japantown Jonin", PLAY([pick("t", fu()), mod_friendly("power", 2)]))
reg("Johnny Silverhand - Never Stop Fighting", trig("fight_win", [do(ready_host)], host_is("winner"), once=True))
FIGHT_WINS_VS["Johnny Silverhand - Never Stop Fighting"] = "CORPO"


def _judy_peek(g, run):
    ps = g.players[run.me]
    run.ctx["top"] = ps.deck[0].uid if ps.deck else None
    run.ctx["played"] = False


def _judy_opts(g, run):
    if run.ctx["top"] is None:
        return []
    return [(True, f"play {g.players[run.me].deck[0].card.full_name} for free"), (False, "add it to hand")]


def _top_play(g, run, target=None):
    ps = g.players[run.me]
    inst = ps.deck.pop(0)
    t = inst.card.card_type
    if t == CardType.UNIT:
        g.play_unit(run.me, inst)
    elif t == CardType.GEAR:
        g.play_gear(run.me, inst, target)
    else:
        g.play_program(run.me, inst, after="trash")
    run.ctx["played"] = True


def _top_type(g, run):
    ps = g.players[run.me]
    return ps.deck[0].card.card_type if ps.deck else None


reg("Judy Álvarez - Nothing to Doubt", Ability(
    "activated", pay=1, spend=True, steps=(
        do(_judy_peek), pick("c", _judy_opts),
        cond(lambda g, run: run.ctx["c"] == [True] and _top_type(g, run) in (CardType.UNIT, CardType.PROGRAM),
             [do(_top_play)]),
        cond(lambda g, run: run.ctx["c"] == [True] and _top_type(g, run) == CardType.GEAR
             and bool(equip_targets(g, run)),
             [pick("tg", equip_targets), do(lambda g, run: _top_play(g, run, run.ctx["tg"][0]))]),
        cond(lambda g, run: run.ctx["top"] is not None and not run.ctx["played"],
             [do(lambda g, run: g.players[run.me].hand.append(g.players[run.me].deck.pop(0)))]))))

reg("Kerry Eurodyne - The Last Rockerboy", Ability("activated", spend=True, steps=(
    cond(lambda g, run: any(v >= 8 for v in fvals(g, run.me)), [draw(2)]),)))
reg("La Llorona - Ghost of the Past", trig("block", fx.adjust_step(3, 0), host_is("host")))


def _program_opts(g, run):
    ps = g.players[run.me]
    return [(i.uid, f"{i.card.full_name} ({'hand' if i in ps.hand else 'trash'})")
            for i in ps.hand + ps.trash
            if i.card.card_type == CardType.PROGRAM and (i.card.cost or 0) <= 3]


reg("Lizzy Wizzy - Delicate Weapon", PLAY([pick("t", _program_opts, lo=0, hi=1), do(lambda g, run: [
    g.play_program(run.me, next(i for i in g.players[run.me].hand + g.players[run.me].trash if i.uid == u),
                   after="bottom") for u in run.ctx["t"]])]))
reg("Maelstrom Goons", trig("steal", [*discard("d", who="rival")], lambda g, c, h, i: i["unit"] == h.inst.uid
                            and bool(h.gear)))
reg("Maelstrom Zealots", trig("fight_loss", [do(lambda g, run: defeat_unit(g, run.ctx["info"]["opponent"]))],
                              host_is("loser")))
reg("Maman Brigitte - Spirit of Death", PLAY([
    *discard("pd", optional=True, n=2, pred=lambda g, run, i: i.card.card_type == CardType.PROGRAM),
    cond(did("pd"), [pick("t", ru(lambda g, run, p, u: not u.gear)), bottom_ctx("t")])]))


def _swap_opts(g, run):
    return [((a.uid, b.uid), f"swap my d{a.sides}={a.value} with d{b.sides}={b.value}")
            for a in g.players[run.me].gigs for b in g.players[1 - run.me].gigs]


reg("MaxTac AV", PLAY([pick("s", _swap_opts, lo=0, hi=1),
                       do(lambda g, run: [fx.swap_gigs(g, a, b, run.me) for a, b in run.ctx["s"]])]))
set_cost("MaxTac Heavy", lambda g, p, base: max(1, base - len(g.players[1 - p].field)))


def _legend_ready_opts(g, run):
    ps = g.players[run.me]
    return [(("s", i), f"Legend slot {i}") for i, s in enumerate(ps.legends) if s.face_up and s.spent] + \
           [(("u", u.inst.uid), f"{u.inst.card.full_name} (on field)") for u in ps.field
            if u.is_legend and u.spent]


def _ready_legends(g, run):
    for kind, ref in run.ctx["lg"]:
        if kind == "s":
            g.players[run.me].legends[ref].spent = False
        else:
            f = fx.find_unit(g, ref)
            if f:
                f[1].spent = False


reg("MaxTac Squadron", EOT([pick("lg", _legend_ready_opts), do(_ready_legends)],
                           lambda g, c, h, i: h.spent))
RIVAL_ATTACK_BAN["MaxTac Suppression Team"] = lambda g, c, h, atk: atk.entered_turn == g.turn_number


def _meredith_trig(g, c, h, i):
    return i["kind"] in ("adjust", "swap") and i["actor"] != c and c in i["owners"]


reg("Meredith Stout - Stone Cold Corpo", trig("gig_change", [
    pick("t", lambda g, run: [(x.uid, x.card.full_name) for x in g.players[run.me].trash], lo=0, hi=1),
    _trash_to_hand()], _meredith_trig))
AURA_POWER["Meredith Stout - Stone Cold Corpo"] = lambda g, c, h, tgt, atk, fight: 2 if (tgt is h and fight) else 0

reg("Minotaur", PLAY([cond(lambda g, run: street_more(g, run.me, 1 - run.me), [
    pick("t", ru(lambda g, run, p, u: g.unit_power(u) <= 5)), defeat_ctx("t")])]))
CANT_ATTACK["Misty Olszewski - Mender of Broken Spirits"] = lambda g, c, h: True


def _misty(g, run):
    ps = g.players[run.me]
    if not ps.deck:
        return
    top = ps.deck.pop(0)
    if top.card.card_type.value == run.ctx["ty"][0]:
        ps.hand.append(top)
        ready_eddies(g, run.me, 1)
    else:
        ps.trash.append(top)


reg("Misty Olszewski - Mender of Broken Spirits", EOT([
    pick("ty", lambda g, run: [(t, t) for t in ("Unit", "Gear", "Program")]), do(_misty)]))


def _bounce_host(g, run):
    h = host_of(g, run)
    if h and h[0] == "unit":
        p, u = h[1], h[2]
        ps = g.players[p]
        ps.field.remove(u)
        ps.hand.append(u.inst)
        ps.hand.extend(u.gear)


reg("Modded Kusanagi", EOT([do(_bounce_host)]))
reg("Modded Muramasa", EOT([do(ready_host)], lambda g, c, h, i: street_less(g, c, 1 - c)))
reg("Mox Inciters", PLAY([pick("t", ru()), do(lambda g, run: [
    add_mod(g, kind="must_attack", owner=run.me, uid=u, until=("end", 1 - run.me)) for u in run.ctx["t"]])]))
UNBLOCKABLE["MT0D12 Flathead"] = lambda g, c, h: street_less(g, c, 1 - c)
ATTACK_RULES["Nadia - Fighting Through Grief"] = lambda g, c, h: {
    "lag_gigs": len(g.players[1 - c].gigs) > len(g.players[c].gigs)}
set_cost("Octant", lambda g, p, base: max(1, base - sum(1 for v in fvals(g, p) if v >= 8)))
reg("Offduty Malfini", PLAY([do(lambda g, run: g.spend_unit(me_host(g, run)) if me_host(g, run) else None),
                             pick("t", ru()), do(lambda g, run: [g.spend_unit(fx.find_unit(g, u)[1])
                                                                 for u in run.ctx["t"]])]))
reg("Pacifica Netrunner", PLAY([cond(lambda g, run: street_even(g, run.me), [
    pick("t", ru()), mod_friendly("cant_ready", until=("start", None))])]))
FREE_CALL.add("Panam Palmer - Strength Through Family")
reg("Panam Palmer - Strength Through Family", ATTACK([*discard("d"), cond(did("d"), [do(lambda g, run: g._draw(
    run.me, sum(1 for s in g.players[run.me].legends if s.face_up)))])]))


def _merc_legends(g, run):
    return [(i, f"Legend slot {i}") for i, s in enumerate(g.players[run.me].legends)
            if s.spent and "MERC" in traits(s.inst.card)]


reg("Pepe Najarro - Working Doubles", ATTACK([cond(lambda g, run: pairs(g, run.me) >= 1, [
    pick("m", _merc_legends, lo=0, hi=2),
    do(lambda g, run: [setattr(g.players[run.me].legends[i], "spent", False) for i in run.ctx["m"]])])]))
_placide = [*discard("pd", optional=True, pred=lambda g, run, i: i.card.card_type == CardType.PROGRAM),
            cond(did("pd"), [pick("t", ru()), bottom_ctx("t")])]
reg("Placide - Voodoo Sentinel", PLAY(_placide), ATTACK(_placide))
reg("Rita Wheeler - No Stupid Questions", trig("spent", [draw(1), *discard("d")], host_is("host"), once=True))


def _rogue_trig(g, c, h, i):
    return i["player"] == c and i["unit"] != h.inst.uid and i["value"] < i["power"]


reg("Rogue Amendiares - Queen of the Afterlife",
    trig("steal", [do(lambda g, run: ready_eddies(g, run.me, 2))], _rogue_trig, once=True),
    Ability("activated", pay=2, spend=True, quick=True, steps=(
        pick("t", ru()), do(lambda g, run: [add_mod(g, kind="power", owner=run.me, uid=u,
                                                    amount=-host_power(g, run)) for u in run.ctx["t"]]))))
reg("Royce - Don't Call Me Simon", PLAY([pick("t", ru(lambda g, run, p, u: g.unit_power(u) <= (
    3 if street_more(g, run.me, 1 - run.me) else 2))), defeat_ctx("t")]))
ATTACK_RULES["Ruthless Lowlife"] = lambda g, c, h: {"units_only": True}
reg("Sandayu Oda - Hanako's Guardian", PLAY([
    pick("t", ru(), lo=lambda g, run: pairs(g, run.me), hi=lambda g, run: pairs(g, run.me)),
    do(lambda g, run: [g.spend_unit(fx.find_unit(g, u)[1]) for u in run.ctx["t"]])]))
ATTACK_RULES["Sandayu Oda - Hanako's Guardian"] = lambda g, c, h: {"lag_units": True}
AURA_POWER["Saul Bright - Stormrider"] = lambda g, c, h, tgt, atk, fight: 2 if (
    atk and tgt is not h and g.controller_of(tgt) == c) else 0
reg("Saul Bright - Stormrider", EOT([pick("t", fu(lambda g, run, p, u: u.spent), lo=0, hi=3),
                                     ready_unit_step("t")]))
reg("Screw - Lovelorn Fool", DEFEATED([
    pick("t", lambda g, run: [(i.uid, i.card.full_name) for i in g.players[run.me].trash
                              if i.card.card_type == CardType.UNIT and i.uid != run.ctx["host"]]),
    _trash_to_hand()]))
reg("Sketchy Ripper", ATTACK(search("s", 3, lambda g, run, i: i.card.card_type == CardType.GEAR, lo=1, hi=1)))
reg("Swordwise Huscle", ATTACK([cond(lambda g, run: host_power(g, run) >= 5, [draw(1)])]))
reg("T-Bug - Amateur Philosopher", DEFEATED([do(look_all_facedown), *call_free_steps()]))
set_cost("Trauma Team Operatives", lambda g, p, base: max(1, base - sum(
    1 for i in g.players[p].trash if i.card.card_type == CardType.UNIT)))
reg("Tyger's Whisper", PLAY(call_free_steps()))


def _roamer_opts(g, run):
    f = fx.find_gig(g, run.ctx["info"]["gig"])
    if not f:
        return []
    x = f[1]
    return [((x.uid, v), f"d{x.sides}: {x.value} -> {v}") for v in range(x.value + 1, min(x.sides, x.value + 5) + 1)]


reg("V - Roamer of the Badlands",
    trig("steal", [pick("adj", _roamer_opts, lo=0, hi=1),
                   do(lambda g, run: [fx.set_gig(g, u, v, run.me) for u, v in run.ctx["adj"]])],
         lambda g, c, h, i: i["unit"] == h.inst.uid),
    EOT([cond(lambda g, run: sum(1 for v in fvals(g, run.me) if v >= 8) >= 2, [draw(1)])]))
ATTACK_RULES["Valentino Guerrera"] = lambda g, c, h: {"ready_blockers": street_more(g, c, 1 - c)}
reg("Valentino Street Racer", PLAY([
    pick("t", fu(lambda g, run, p, u: u.inst.uid != run.ctx["host"] and (u.inst.card.cost or 0) <= 5)),
    mod_friendly("grant", tag="Adrenaline")]))


def _cyber_aura(g, c, h, inst, cost):
    if inst.card.card_type == CardType.GEAR and "CYBERWARE" in traits(inst.card) \
            and not g.turn_flags.get(("cyber", c)):
        return max(1, cost - 3)
    return cost


COST_AURA["Viktor Vektor - Drop Your Illusions"] = _cyber_aura


def _cyber_opts(g, run):
    return [(i.uid, i.card.full_name) for i in g.players[run.me].trash
            if i.card.card_type == CardType.GEAR and "CYBERWARE" in traits(i.card) and (i.card.cost or 0) <= 2]


def _viktor_equip(g, run):
    ps = g.players[run.me]
    for uid in run.ctx["g"]:
        inst = next(i for i in ps.trash if i.uid == uid)
        tg = run.ctx.get("tg")
        if tg:
            ps.trash.remove(inst)
            g.play_gear(run.me, inst, tg[0])


reg("Viktor Vektor - You Might Feel a Little Pinch", PLAY([
    pick("g", _cyber_opts),
    cond(did("g"), [pick("tg", lambda g, run: [(("unit", u.inst.uid), u.inst.card.full_name)
                                                for u in g.players[run.me].field
                                                if u.inst.uid != run.ctx["host"]]), do(_viktor_equip)])]))
reg("Westbrook Netrunner", PLAY([do(lambda g, run: add_mod(g, kind="steal_cap_legend", owner=run.me,
                                                              until=("start", run.me)))]))
reg("Wraith Marauders", trig("steal", [
    pick("t", fu(lambda g, run, p, u: u.inst.uid != run.ctx["host"]
                 and g.unit_power(u) == run.ctx["info"]["value"])), ready_unit_step("t")],
                            lambda g, c, h, i: i["unit"] == h.inst.uid))


def _yori_opts(g, run):
    ps = g.players[run.me]
    return [(i.uid, f"{i.card.full_name} ({'hand' if i in ps.hand else 'trash'})") for i in ps.hand + ps.trash
            if i.card.card_type == CardType.UNIT and (i.card.cost or 0) <= 4]


def _yori_play(g, run):
    ps = g.players[run.me]
    for uid in run.ctx["c"]:
        inst = next(i for i in ps.hand + ps.trash if i.uid == uid)
        (ps.hand if inst in ps.hand else ps.trash).remove(inst)
        g.play_unit(run.me, inst)
        add_mod(g, kind="attack_units_lag", owner=run.me, uid=inst.uid)


reg("Yorinobu Arasaka - Steel Dragon",
    PLAY([pick("c", _yori_opts, lo=0, hi=1), do(_yori_play)]),
    trig("defeated", [draw(1)], lambda g, c, h, i: "ARASAKA" in i["traits"], once=True))
