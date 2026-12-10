"""Effect machinery: decisions, timed modifiers and a copyable step interpreter.

An effect is a list of *steps*, each `step(g, run) -> Decision | None`. A step that needs a
player's choice returns a Decision; the interpreter pauses until `Game.step(Choose(...))`
supplies the answer. Everything lives in plain data (frames of step functions + a ctx dict),
so a game can be cloned in the middle of an effect.
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any, Callable

from ..cards import CardType


@dataclass
class Decision:
    player: int
    options: list
    labels: list
    lo: int
    hi: int
    then: Callable
    prompt: str = ""


@dataclass
class Mod:
    """A timed game modification ("this turn", "until your next turn", "the next time ...")."""
    kind: str
    owner: int                      # player who created it
    uid: int = 0                    # unit / card it applies to
    amount: int = 0
    until: tuple = ("eot",)         # ("eot",) or ("start", player)
    armed: bool = False
    tag: str = ""                   # e.g. the keyword a 'grant' modifier gives


PUSHED = object()      # advance() result: a new run was pushed on top; let the pump run it first


class EffectRun:
    def __init__(self, steps, me: int, src=None, after: str = "trash", ctx: dict | None = None):
        self.frames: list[list] = [[tuple(steps), 0]]
        self.me = me
        self.src = src              # CardInst of the source (Program in limbo, etc.)
        self.after = after          # where a resolved Program goes: "trash" | "bottom" | "top"
        self.ctx: dict = ctx if ctx is not None else {}

    def push(self, steps) -> None:
        self.frames.append([tuple(steps), 0])

    def advance(self, g) -> Decision | None:
        while self.frames:
            steps, pc = self.frames[-1]
            if pc >= len(steps):
                self.frames.pop()
                continue
            self.frames[-1][1] += 1
            d = steps[pc](g, self)
            if d is not None:
                return d
            if g.done:
                return None
            if g.stack and g.stack[-1] is not self:
                return PUSHED
        return None


# ------------------------------------------------------------------ queries
def find_unit(g, uid: int):
    for p, ps in enumerate(g.players):
        for u in ps.field:
            if u.inst.uid == uid:
                return p, u
    return None


def units(g, me: int, side: str):
    out = []
    for p, ps in enumerate(g.players):
        if side == "any" or (side == "friendly" and p == me) or (side == "rival" and p != me):
            out += [(p, u) for u in ps.field]
    return out


def gigs(g, me: int, side: str):
    out = []
    for p, ps in enumerate(g.players):
        if side == "any" or (side == "friendly" and p == me) or (side == "rival" and p != me):
            out += [(p, x) for x in ps.gigs]
    return out


def find_gig(g, uid: int):
    for p, ps in enumerate(g.players):
        for x in ps.gigs:
            if x.uid == uid:
                return p, x
    return None


def street(g, p: int):
    ps = g.players[p]
    return sum(x.value for x in ps.gigs) if ps.gigs else None


def street_less(g, a: int, b: int) -> bool:
    """True if a's Street Cred is less than b's. Null counts as smaller than 0 [5.11.4.2]."""
    sa, sb = street(g, a), street(g, b)
    return (-1 if sa is None else sa) < (-1 if sb is None else sb)


def street_even(g, p: int) -> bool:
    s = street(g, p)
    return s is not None and s % 2 == 0


def has_min_gig(g, p: int) -> bool:
    return any(x.value == 1 for x in g.players[p].gigs)


def gear_hosts(g, p: int):
    """Everything on player p's side that can carry Gear: field Units and Legends-area slots."""
    ps = g.players[p]
    return [("unit", u.inst.uid, u.gear) for u in ps.field] + \
           [("legend", s.inst.uid, s.gear) for s in ps.legends]


# --------------------------------------------------------------- primitives
def trash_top(g, p: int, n: int) -> list:
    ps = g.players[p]
    moved = []
    for _ in range(n):
        if not ps.deck:
            break
        inst = ps.deck.pop(0)
        ps.trash.append(inst)
        moved.append(inst)
    return moved


def sell_top(g, p: int) -> None:
    from .state import EddieSlot
    ps = g.players[p]
    if ps.deck:
        ps.eddies.append(EddieSlot(ps.deck.pop(0), revealed=False))       # not revealed to the rival


def bottom_deck_cards(g, insts: list) -> None:
    """Bottom-deck in random order; each card returns to its owner's deck [11.15]. Legends are removed."""
    insts = list(insts)
    g.rng.shuffle(insts)
    for inst in insts:
        ps = g.players[inst.owner]
        if inst.card.card_type == CardType.LEGEND:
            ps.removed.append(inst)
        else:
            ps.deck.append(inst)


def bottom_deck_unit(g, uid: int) -> None:
    f = find_unit(g, uid)
    if not f:
        return
    p, u = f
    g.players[p].field.remove(u)
    bottom_deck_cards(g, [u.inst] + list(u.gear))


def defeat_unit(g, uid: int) -> None:
    f = find_unit(g, uid)
    if f:
        g._defeat(*f)


def defeat_gear(g, uid: int) -> None:
    for p, ps in enumerate(g.players):
        for _, _, glist in gear_hosts(g, p):
            for gi in glist:
                if gi.uid == uid:
                    glist.remove(gi)
                    g.players[gi.owner].trash.append(gi)
                    return


def equip(g, p: int, gear_inst, target) -> None:
    kind, uid = target
    for k, huid, glist in gear_hosts(g, p):
        if k == kind and huid == uid:
            glist.append(gear_inst)
            return
    raise ValueError("equip target not found")


def set_gig(g, uid: int, value: int, actor: int | None = None, kind: str = "adjust") -> None:
    f = find_gig(g, uid)
    if f:
        f[1].value = value
        if actor is not None:
            g.emit("gig_change", kind=kind, actor=actor, owners=[f[0]])


def swap_gigs(g, uid_a: int, uid_b: int, actor: int) -> None:
    """Swap a friendly and a rival Gig between Gig areas; values stay the same [6.7]."""
    fa, fb = find_gig(g, uid_a), find_gig(g, uid_b)
    if not fa or not fb or fa[0] == fb[0]:
        return
    g.players[fa[0]].gigs.remove(fa[1]); g.players[fb[0]].gigs.remove(fb[1])
    g.players[fb[0]].gigs.append(fa[1]); g.players[fa[0]].gigs.append(fb[1])
    g.emit("gig_change", kind="swap", actor=actor, owners=[fa[0], fb[0]])


def add_mod(g, **kw) -> Mod:
    m = Mod(**kw)
    g.mods.append(m)
    return m


# -------------------------------------------------------------------- steps
def ask(g, run, player, options, labels, lo, hi, then, prompt=""):
    n = len(options)
    lo, hi = min(lo, n), min(hi, n)
    if n == 0 or lo == hi == n or hi == 0:
        then(g, run, list(options) if lo == hi == n else [])
        return None
    return Decision(player, list(options), list(labels), lo, hi, then, prompt)


def pick(key: str, opts: Callable, who: str = "me", lo=1, hi=1, prompt: str = ""):
    """Ask a player to choose from opts(g, run) -> [(value, label)]; answer lands in run.ctx[key]."""
    def step(g, run):
        player = run.me if who == "me" else 1 - run.me
        options = opts(g, run)
        _lo = lo(g, run) if callable(lo) else lo
        _hi = hi(g, run) if callable(hi) else hi

        def then(g, run, picks):
            run.ctx[key] = picks
        return ask(g, run, player, [o[0] for o in options], [o[1] for o in options], _lo, _hi, then, prompt)
    return step


def do(fn: Callable):
    def step(g, run):
        fn(g, run)
    return step


def cond(pred: Callable, then_steps, else_steps=()):
    def step(g, run):
        run.push(then_steps if pred(g, run) else else_steps)
    return step


def draw(n: int, who: str = "me"):
    def step(g, run):
        g._draw(run.me if who == "me" else 1 - run.me, n)
    return step


def unit_opts(side: str, pred: Callable | None = None):
    def f(g, run):
        return [(u.inst.uid, f"{u.inst.card.full_name} (p{p}, power {g.unit_power(u)})")
                for p, u in units(g, run.me, side) if pred is None or pred(g, run, p, u)]
    return f


def adjust_opts(up: int, down: int):
    def f(g, run):
        out = []
        for p, x in gigs(g, run.me, "any"):
            for v in range(x.value + 1, min(x.sides, x.value + up) + 1):
                out.append(((x.uid, v), f"p{p} d{x.sides}: {x.value} -> {v}"))
            for v in range(max(1, x.value - down), x.value):
                out.append(((x.uid, v), f"p{p} d{x.sides}: {x.value} -> {v}"))
        return out
    return f


def adjust_step(up: int, down: int):
    """'Increase/Decrease/Adjust a Gig by up to N' (any Gig; 0 allowed, so the choice is optional)."""
    return [pick("adj", adjust_opts(up, down), lo=0, hi=1),
            do(lambda g, run: [set_gig(g, uid, v, run.me) for uid, v in run.ctx["adj"]])]


def steal_one_steps(actor_uid: int | None = None, allow=None):
    """'... steals a Gig': a genuine theft by `actor_uid` (the Unit the card text names), so it goes through the
    common process: restrictions, "would be stolen" responses, then steal triggers (rules 11.5.1).
    `allow(g, run, gig)` may narrow the choice further."""
    def opts(g, run):
        f = find_unit(g, actor_uid) if actor_uid else None
        if g.steal_count(f[1] if f else None, 1) == 0:          # "steals 1 fewer Gig" leaves nothing to steal
            return []
        ok = g.stealable(f[1] if f else None, run.me)
        return [(x.uid, f"p{1 - run.me} d{x.sides}={x.value}") for x in ok if allow is None or allow(g, run, x)]

    def steal(g, run):
        f = find_unit(g, actor_uid) if actor_uid else None
        if run.ctx["sg"]:
            g.begin_steal(run.me, f[1] if f else None, run.ctx["sg"])
    return [pick("sg", opts), do(steal)]
