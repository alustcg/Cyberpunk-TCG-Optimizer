"""Reusable effect steps and queries shared by the Unit, Legend and Gear card definitions."""
from __future__ import annotations
from ..cards import CardType
from . import fx
from .fx import (add_mod, bottom_deck_cards, cond, defeat_unit, do, draw, find_gig, find_unit, gear_hosts,
                 pick, street, street_even, street_less, unit_opts, units)


def P(run, who: str) -> int:
    return run.me if who == "me" else 1 - run.me


# ---------------------------------------------------------------- queries
def fvals(g, p):
    return [x.value for x in g.players[p].gigs]


def pairs(g, p) -> int:
    v = fvals(g, p)
    return sum(v.count(x) // 2 for x in set(v))


def street_more(g, a, b) -> bool:
    return street_less(g, b, a)


def street_gap10(g, a, b) -> bool:
    sa, sb = street(g, a), street(g, b)
    return sa is not None and sb is not None and abs(sa - sb) >= 10


def traits(card) -> set:
    return {t.upper() for t in card.traits}


def did(key):
    return lambda g, run: bool(run.ctx.get(key))


def ready_eddies(g, p, n):
    got = 0
    for e in g.players[p].eddies:
        if e.spent and got < n:
            e.spent = False
            got += 1


def find_gear(g, uid):
    for p in (0, 1):
        for _, _, glist in gear_hosts(g, p):
            for gi in glist:
                if gi.uid == uid:
                    return gi
    return None


def equip_targets(g, run, exclude_uid=None):
    ps = g.players[run.me]
    return [(("unit", u.inst.uid), f"Unit {u.inst.card.full_name}") for u in ps.field if u.inst.uid != exclude_uid] + \
           [(("legend", s.inst.uid), f"Legend {s.inst.card.full_name}") for s in ps.legends if s.face_up]


# ------------------------------------------------------------------ steps
def discard(key, who="me", optional=False, pred=None, n=1):
    """Discard n cards (the discarding player chooses). ctx[key] = discarded uids, ctx[key+'_cost'] = their costs."""
    def opts(g, run):
        ps = g.players[P(run, who)]
        return [(i.uid, f"{i.card.full_name} (cost {i.card.cost})") for i in ps.hand
                if pred is None or pred(g, run, i)]

    def apply(g, run):
        ps = g.players[P(run, who)]
        chosen = run.ctx[key + "_p"]
        need = n if optional else min(n, len(opts(g, run)))
        if len(chosen) < need:
            chosen = []
        got = []
        for uid in chosen:
            inst = next(i for i in ps.hand if i.uid == uid)
            ps.hand.remove(inst)
            ps.trash.append(inst)
            got.append(inst)
        run.ctx[key] = [i.uid for i in got]
        run.ctx[key + "_cost"] = [i.card.cost for i in got]
    return [pick(key + "_p", opts, who=who, lo=0 if optional else n, hi=n), do(apply)]


def trash_n(n, key="tr"):
    def f(g, run):
        run.ctx[key] = [i.uid for i in fx.trash_top(g, run.me, n)]
    return do(f)


def search(key, n, pred, lo=0, hi=1):
    """Search the top n cards, take up to `hi` matching ones to hand, bottom-deck the rest in random order."""
    def peek(g, run):
        run.ctx[key + "_s"] = [i.uid for i in g.players[run.me].deck[:n]]

    def opts(g, run):
        s = set(run.ctx[key + "_s"])
        return [(i.uid, i.card.full_name) for i in g.players[run.me].deck[:n] if i.uid in s and pred(g, run, i)]

    def finish(g, run):
        ps = g.players[run.me]
        s, chosen, rest = set(run.ctx[key + "_s"]), set(run.ctx[key]), []
        for i in list(ps.deck[:n]):
            if i.uid in s:
                ps.deck.remove(i)
                (ps.hand if i.uid in chosen else rest).append(i)
        bottom_deck_cards(g, rest)
    return [do(peek), pick(key, opts, lo=lo, hi=hi), do(finish)]


def gear_defeat(key, optional=True):
    """Defeat a friendly Gear (you may, if optional). ctx[key] = [uid], ctx[key+'_cost'] = [cost]."""
    def opts(g, run):
        out = []
        for _, _, glist in gear_hosts(g, run.me):
            out += [(gi.uid, gi.card.full_name) for gi in glist]
        return out

    def apply(g, run):
        run.ctx[key + "_cost"] = []
        for uid in run.ctx[key]:
            gi = find_gear(g, uid)
            if gi:
                run.ctx[key + "_cost"].append(gi.card.cost)
                fx.defeat_gear(g, uid)
    return [pick(key, opts, lo=0 if optional else 1, hi=1), do(apply)]


def ready_host(g, run):
    from .abilities import host_of
    h = host_of(g, run)
    if h:
        h[2].spent = False


def pay_canonical(g, run, n) -> bool:
    options = g.payments(run.me, n)
    if not options:
        return False
    g._pay(run.me, options[0])
    return True


def mod_power(g, uid, amount, owner):
    add_mod(g, kind="power", owner=owner, uid=uid, amount=amount)


def mod_friendly(kind, amount=0, until=("eot",), tag="", key="t"):
    def f(g, run):
        u = ("start", run.me) if until[0] == "start" else until
        for uid in run.ctx[key]:
            add_mod(g, kind=kind, owner=run.me, uid=uid, amount=amount, until=u, tag=tag)
    return do(f)


def bottom_ctx(key):
    return do(lambda g, run: [fx.bottom_deck_unit(g, u) for u in run.ctx[key]])


def defeat_ctx(key):
    return do(lambda g, run: [defeat_unit(g, u) for u in run.ctx[key]])


def facedown_opts(g, run):
    return [(i, f"face-down Legend slot {i}") for i, s in enumerate(g.players[run.me].legends) if not s.face_up]


def call_free_steps(key="cl"):
    """You may Call a Legend for free (still once per turn)."""
    return [pick(key, lambda g, run: [] if g.players[run.me].called else facedown_opts(g, run), lo=0, hi=1),
            do(lambda g, run: [g._call(run.me, i) for i in run.ctx[key]])]


def look_all_facedown(g, run):
    for s in g.players[run.me].legends:
        if not s.face_up:
            s.known = True


def adjust_exact(delta_set):
    """Adjust a Gig by exactly one of the listed amounts, e.g. (-1, 1)."""
    def opts(g, run):
        out = []
        for p, x in fx.gigs(g, run.me, "any"):
            for d in delta_set:
                v = x.value + d
                if 1 <= v <= x.sides:
                    out.append(((x.uid, v), f"p{p} d{x.sides}: {x.value} -> {v}"))
        return out
    return [pick("adj", opts, lo=0, hi=1),
            do(lambda g, run: [fx.set_gig(g, uid, v, run.me) for uid, v in run.ctx["adj"]])]
