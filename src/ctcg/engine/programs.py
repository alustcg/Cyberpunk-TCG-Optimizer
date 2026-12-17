"""All Program cards expressed as effect steps. Keys are card full names as in Program.csv."""
from __future__ import annotations
from collections import namedtuple

from ..cards import CardType
from . import fx
from .fx import (add_mod, adjust_step, cond, defeat_unit, do, draw, find_gig, gigs, has_min_gig, pick,
                 street, street_even, street_less, trash_top, unit_opts, units)

Program = namedtuple("Program", "steps cost_fn")
PROGRAMS: dict[str, Program] = {}


def program(name, steps, cost_fn=None):
    PROGRAMS[name] = Program(tuple(steps), cost_fn)


# ------------------------------------------------------------------ small helpers
def _target(key):
    return lambda g, run: run.ctx[key]


def _defeat(key):
    return do(lambda g, run: [defeat_unit(g, u) for u in run.ctx[key]])


def _spend(key):
    return do(lambda g, run: [g.spend_unit(fx.find_unit(g, u)[1]) for u in run.ctx[key]
                              if fx.find_unit(g, u)])


def _bottom(key):
    return do(lambda g, run: [fx.bottom_deck_unit(g, u) for u in run.ctx[key]])


def _mod(kind, key=None, until=("eot",), amount=0):
    def f(g, run):
        for uid in (run.ctx[key] if key else [0]):
            u = ("start", run.me) if until[0] == "start" else until
            add_mod(g, kind=kind, owner=run.me, uid=uid, amount=amount, until=u)
    return do(f)


def _mypow(g, run):
    return max([g.unit_power(u) for _, u in units(g, run.me, "friendly")], default=-1)


def _gigs_more(g, run):                       # rival controls at least 2 more Gigs than you
    return len(g.players[1 - run.me].gigs) >= len(g.players[run.me].gigs) + 2


def _friendly_values(g, run):
    return [x.value for x in g.players[run.me].gigs]


def _less_street(g, run):
    return street_less(g, run.me, 1 - run.me)


def _min_gig(g, run):
    return has_min_gig(g, run.me)


# ------------------------------------------------------------------ the Programs
program("(Don't Fear) The Reaper", [
    do(lambda g, run: [g.spend_unit(u) for _, u in units(g, run.me, "rival")]),
    pick("t", unit_opts("any", lambda g, run, p, u: u.spent)), _defeat("t")])

program("Afterparty at Lizzie's", [
    *adjust_step(1, 1),
    cond(lambda g, run: len(set(_friendly_values(g, run))) >= 2, [draw(1)])])


def _all_is_lost_trash(g, run):
    run.ctx["tr"] = [i.uid for i in trash_top(g, run.me, 3)]


def _trash_opts(ctype, extra=None):
    def f(g, run):
        keep = run.ctx.get("tr")
        return [(i.uid, i.card.full_name) for i in g.players[run.me].trash
                if i.card.card_type == ctype and (keep is None or i.uid in keep)
                and (extra is None or extra(g, run, i))]
    return f


def _trash_to_hand(key):
    def f(g, run):
        ps = g.players[run.me]
        for uid in run.ctx[key]:
            inst = next(i for i in ps.trash if i.uid == uid)
            ps.trash.remove(inst)
            ps.hand.append(inst)
    return do(f)


program("All is Lost", [do(_all_is_lost_trash), pick("t", _trash_opts(CardType.UNIT)), _trash_to_hand("t")])

program("Appetite for Destruction", [_mod("win3steal")])

program("Bonnie and Clyde", [
    pick("t", unit_opts("rival", lambda g, run, p, u: g.unit_power(u) <= 4), lo=1,
         hi=lambda g, run: 2 if _gigs_more(g, run) else 1),
    _defeat("t")])


def _even_and_odd(g, run):
    v = _friendly_values(g, run)
    return any(x % 2 == 0 for x in v) and any(x % 2 == 1 for x in v)


program("Bootleg Black Sapphire Show", [
    do(lambda g, run: fx.sell_top(g, run.me)), cond(_even_and_odd, [draw(2)])])

program("Carnage at the Colosseum", [
    pick("t", unit_opts("rival", lambda g, run, p, u: g.unit_power(u) < _mypow(g, run))), _defeat("t")],
    cost_fn=lambda g, p: max(1, 6 - sum(1 for x in g.players[p].gigs if x.value >= 8)))


def _facedown_slots(g, run):
    ps = g.players[run.me]
    if ps.called:
        return []
    return [(i, f"face-down Legend slot {i}") for i, s in enumerate(ps.legends) if not s.face_up]


def _call_free(g, run):
    for i in run.ctx.get("c", []):
        g._call(run.me, i)


program("Chrome Reverie", [
    pick("t", unit_opts("rival")), _mod("cant_attack", "t", until=("start", None)),
    cond(_min_gig, [pick("c", _facedown_slots, lo=0, hi=1), do(_call_free)])])

program("Corporate Surveillance", [
    pick("t", unit_opts("rival", lambda g, run, p, u: (u.inst.card.cost or 0) <= 4)), _spend("t")])


def _cyberpsychosis(g, run):
    for uid in run.ctx["t"]:
        f = fx.find_unit(g, uid)
        add_mod(g, kind="power", owner=run.me, uid=uid, amount=3 * len(f[1].gear))
        add_mod(g, kind="doom", owner=run.me, uid=uid)


program("Cyberpsychosis", [
    pick("t", unit_opts("any", lambda g, run, p, u: bool(u.gear))), do(_cyberpsychosis)])


def _rival_gear(maxpow):
    def f(g, run):
        out = []
        for k, huid, glist in fx.gear_hosts(g, 1 - run.me):
            out += [(gi.uid, gi.card.full_name) for gi in glist if (gi.card.power or 0) <= maxpow]
        return out
    return f


program("Detonate", [pick("t", _rival_gear(2)), do(lambda g, run: [fx.defeat_gear(g, u) for u in run.ctx["t"]])])

program("Floor It", [pick("t", unit_opts("rival")), _mod("power", "t", amount=-1), draw(1)])


def _fool_reveal(g, run):
    run.ctx["rv"] = [i.uid for i in g.players[run.me].deck[:2]]


def _fool_apply(g, run):
    ps = g.players[run.me]
    cards = [i for i in ps.deck[:2] if i.uid in run.ctx["rv"]]
    choice = (run.ctx.get("c") or ["add"])[0]
    for i in cards:
        ps.deck.remove(i)
        (ps.trash if choice == "trash" else ps.hand).append(i)
    if choice == "trash" and cards:
        g._draw(run.me, 2)


program("Fool on the Hill", [
    do(_fool_reveal),
    pick("c", lambda g, run: [("add", "add to hand"), ("trash", "trash them")] if run.ctx["rv"] else [],
         who="rival"),
    do(_fool_apply)])


def _gunpoint_apply(g, run):
    uid = run.ctx["t"][0]
    for e in run.ctx["effs"]:
        if e == "ready":
            add_mod(g, kind="attack_ready", owner=run.me, uid=uid)
        else:
            add_mod(g, kind="power", owner=run.me, uid=uid, amount=3)


program("Gunpoint Diplomacy", [
    pick("t", unit_opts("friendly")),
    cond(lambda g, run: bool(run.ctx["t"]) and _less_street(g, run), [
        pick("e", lambda g, run: [("ready", "may attack ready Units"), ("power", "+3 power")], who="rival"),
        do(lambda g, run: run.ctx.__setitem__("effs", run.ctx["e"]))],
        [do(lambda g, run: run.ctx.__setitem__("effs", ["ready", "power"]))]),
    cond(lambda g, run: bool(run.ctx["t"]), [do(_gunpoint_apply)])])

program("Industrial Assembly", [
    *adjust_step(4, 0), cond(lambda g, run: any(v >= 8 for v in _friendly_values(g, run)), [draw(1)])])


def _lowest(g, run, p, u):
    return g.unit_power(u) == min(g.unit_power(x) for _, x in units(g, run.me, "rival"))


program("Les Élémens", [pick("t", unit_opts("rival", _lowest)), _bottom("t")])

program("Live with the Aftermath", [
    pick("a", unit_opts("friendly")), pick("b", unit_opts("rival"), who="rival"), _defeat("a"), _defeat("b")])

program("Memory Relapse", [
    pick("t", unit_opts("rival")), _spend("t"), _mod("cant_ready", "t", until=("start", None)),
    cond(lambda g, run: street_even(g, run.me), [draw(1)])])


def _nocturne_cost(g, p):
    return 1 if not g.players[p].fixer else 3


def _golegend_opts(g, run):
    return [(s.inst.uid, s.inst.card.full_name) for s in g.players[run.me].legends
            if s.face_up and s.inst.card.cost is not None]


program("Nocturne OP55 N1", [
    pick("m", lambda g, run: [("draw", "draw 2"), ("cant", "a Unit can't attack"), ("solo", "Go Solo -2")]),
    cond(lambda g, run: run.ctx["m"] == ["draw"], [draw(2)]),
    cond(lambda g, run: run.ctx["m"] == ["cant"], [
        pick("t", unit_opts("any")), _mod("cant_attack", "t", until=("start", None))]),
    cond(lambda g, run: run.ctx["m"] == ["solo"], [
        pick("l", _golegend_opts), _mod("go_solo_discount", "l", amount=2)])], cost_fn=_nocturne_cost)


def _d20(g, run):
    return max([x.value for x in g.players[run.me].gigs if x.sides == 20], default=-1)


program("Over the Edge", [
    pick("t", unit_opts("any", lambda g, run, p, u: g.unit_power(u) <= _d20(g, run))), _defeat("t")])


def _peace_opts(g, run):
    out = []
    for pa, a in gigs(g, run.me, "any"):
        for pb, b in gigs(g, run.me, "any"):
            if a is not b and b.value <= a.sides and b.value != a.value:
                out.append(((a.uid, b.uid), f"set p{pa} d{a.sides} ({a.value}) to {b.value}"))
    return out


program("Peace Offering", [
    pick("p", _peace_opts, lo=0, hi=1),
    do(lambda g, run: [fx.set_gig(g, a, find_gig(g, b)[1].value, run.me, "set") for a, b in run.ctx["p"]]),
    cond(lambda g, run: any(_friendly_values(g, run).count(v) >= 2 for v in set(_friendly_values(g, run))),
         [draw(1)])])


def _pyramid_both(g, run):
    return any(x.sides == 4 and x.value == 1 for x in g.players[run.me].gigs)


_pyr_a = [pick("a", unit_opts("rival")), _mod("power", "a", amount=-4)]
_pyr_b = [pick("b", unit_opts("rival", lambda g, run, p, u: g.unit_power(u) == 0)), _bottom("b")]
program("Pyramid Song", [
    cond(_pyramid_both, [*_pyr_a, *_pyr_b], [
        pick("m", lambda g, run: [("A", "rival Unit -4 power"), ("B", "bottom-deck a power-0 rival Unit")]),
        cond(lambda g, run: run.ctx["m"] == ["A"], _pyr_a),
        cond(lambda g, run: run.ctx["m"] == ["B"], _pyr_b)])])

program("Reboot Optics", [_mod("reboot")])
program("Safety Override", [_mod("safety")])


def _discard_all(g, run):
    run.ctx.setdefault("n", 0)
    for p in (run.me, 1 - run.me):
        ps = g.players[p]
        run.ctx["n"] += len(ps.hand)
        ps.trash.extend(ps.hand)
        ps.hand = []


def _may_draw5(who):
    return [pick(f"d{who}", lambda g, run: [(True, "draw 5"), (False, "don't draw")], who=who, lo=1, hi=1),
            do(lambda g, run: run.ctx[f"d{who}"][0] and g._draw(run.me if who == "me" else 1 - run.me, 5))]


program("Shattered Memories", [
    do(_discard_all), *_may_draw5("me"), *_may_draw5("rival"),
    cond(lambda g, run: run.ctx["n"] in _friendly_values(g, run), [draw(2)])])

program("Synapse Burnout", [pick("t", unit_opts("friendly")), _mod("synapse", "t")])


def _tc_draw(g, run):
    f = fx.find_unit(g, run.ctx["t"][0]) if run.ctx["t"] else None
    if f and {t.upper() for t in f[1].inst.card.traits} & {"AI", "DRONE", "VEHICLE"}:
        g._draw(run.me, 1)


program("Take Control", [pick("t", unit_opts("rival")), _mod("steal_less", "t", amount=1), do(_tc_draw)])


def _heist_trash(g, run):
    run.ctx["tr"] = [i.uid for i in trash_top(g, run.me, 4)]


def _heist_gear_cost_ok(g, run):
    if not run.ctx["t"]:
        return False
    inst = next(i for i in g.players[run.me].trash if i.uid == run.ctx["t"][0])
    return inst.card.cost in _friendly_values(g, run)


def _equip_targets(g, run):
    ps = g.players[run.me]
    return [(("unit", u.inst.uid), f"Unit {u.inst.card.full_name}") for u in ps.field] + \
           [(("legend", s.inst.uid), f"Legend {s.inst.card.full_name}") for s in ps.legends if s.face_up]


def _heist_play(g, run):
    ps = g.players[run.me]
    inst = next(i for i in ps.trash if i.uid == run.ctx["t"][0])
    ps.trash.remove(inst)
    g.play_gear(run.me, inst, run.ctx["tgt"][0])


program("The Heist", [
    do(_heist_trash), pick("t", _trash_opts(CardType.GEAR)),
    cond(_heist_gear_cost_ok, [
        pick("m", lambda g, run: [("hand", "add to hand"), ("play", "play it for free")]),
        cond(lambda g, run: run.ctx["m"] == ["play"] and bool(_equip_targets(g, run)),
             [pick("tgt", _equip_targets), do(_heist_play)],
             [_trash_to_hand("t")])],
        [_trash_to_hand("t")])])


def _search3(g, run):
    run.ctx["s"] = [i.uid for i in g.players[run.me].deck[:3]]


def _search_opts(exclude_key=None):
    def f(g, run):
        ex = set(run.ctx.get(exclude_key, [])) if exclude_key else set()
        return [(i.uid, i.card.full_name) for i in g.players[run.me].deck[:3]
                if i.uid in run.ctx["s"] and i.uid not in ex]
    return f


def _three_finish(g, run):
    ps = g.players[run.me]
    chosen = set(run.ctx.get("a", [])) | set(run.ctx.get("b", []))
    rest = []
    for i in list(ps.deck[:3]):
        if i.uid in run.ctx["s"]:
            ps.deck.remove(i)
            (ps.hand if i.uid in chosen else rest).append(i)
    fx.bottom_deck_cards(g, rest)


program("Three Mouths, One Desire", [
    do(_search3), pick("a", _search_opts()),
    pick("b", _search_opts("a"), lo=0, hi=lambda g, run: sum(1 for x in g.players[run.me].gigs if x.value == 1)),
    do(_three_finish)])

_tw_a = [do(lambda g, run: [add_mod(g, kind="power", owner=run.me, uid=u.inst.uid, amount=-5)
                            for _, u in units(g, run.me, "rival")])]
_tw_b = [do(lambda g, run: [fx.bottom_deck_unit(g, u.inst.uid) for _, u in units(g, run.me, "rival")
                            if g.unit_power(u) == 0])]
program("Towerfall", [
    cond(_less_street, [*_tw_a, *_tw_b], [
        pick("m", lambda g, run: [("A", "all rival Units -5 power"), ("B", "bottom-deck power-0 rival Units")]),
        cond(lambda g, run: run.ctx["m"] == ["A"], _tw_a),
        cond(lambda g, run: run.ctx["m"] == ["B"], _tw_b)])])

program("Trust No One", [*adjust_step(0, 3), cond(_min_gig, [draw(1)])])

program("Unlikely Bond", [
    pick("a", unit_opts("friendly", lambda g, run, p, u: not u.spent)), _bottom("a"),
    cond(lambda g, run: bool(run.ctx["a"]), [
        pick("b", unit_opts("rival", lambda g, run, p, u: u.spent)), _bottom("b")])])


def _free_units(g, run):
    ps = g.players[run.me]
    for uid in run.ctx["t"]:
        inst = next(i for i in ps.trash if i.uid == uid)
        ps.trash.remove(inst)
        g.play_unit(run.me, inst)


program("We Gotta Live Together", [
    pick("t", _trash_opts(CardType.UNIT, lambda g, run, i: (i.card.cost or 0) <= 3), lo=0, hi=2),
    do(_free_units)],
    cost_fn=lambda g, p: 3 if len(g.players[1 - p].gigs) >= len(g.players[p].gigs) + 2 else 5)

program("Wild in the Streets", [pick("t", unit_opts("any", lambda g, run, p, u: u.spent)), _defeat("t")])
