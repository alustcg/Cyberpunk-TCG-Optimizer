"""Card abilities that live on Gear (inherited by the Unit/Legend it is equipped to).

Triggered abilities are matched against events emitted by the engine (`Game.emit`). Persistent
effects are small registries consulted by the engine (keyword grants, cost changes).
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Callable

from . import fx
from .fx import (adjust_step, cond, do, draw, find_unit, pick, unit_opts)


@dataclass(frozen=True)
class Ability:
    kind: str                       # "trigger" | "activated"
    event: str = ""                 # trigger event name
    filt: Callable | None = None    # filt(g, controller, host, info) -> bool
    steps: tuple = ()
    once_per_turn: bool = False     # "the first time ... each turn"
    pay: int = 0                    # activated: Eddies to pay
    spend: bool = False             # activated: spend the host
    quick: bool = False
    label: str = ""


ABILITIES: dict[str, list[Ability]] = {}
# Persistent-effect registries, keyed by card full name. Each function takes (g, controller, host, ...).
AURA_POWER: dict[str, Callable] = {}        # fn(g, ctrl, host, target, attacking, fighting) -> int
CANT_ATTACK: dict[str, Callable] = {}       # fn(g, ctrl, host) -> bool: this Unit can't attack
ATTACK_RULES: dict[str, Callable] = {}      # fn(g, ctrl, host) -> dict(units_only, lag_units, lag_gigs, ready_blockers)
UNBLOCKABLE: dict[str, Callable] = {}       # fn(g, ctrl, host) -> bool: attacks by this Unit can't be blocked
RIVAL_ATTACK_BAN: dict[str, Callable] = {}  # fn(g, ctrl, host, attacker) -> bool: rival Unit can't attack
COST_AURA: dict[str, Callable] = {}         # fn(g, ctrl, host, inst, cost) -> new cost, for the controller's cards
FIGHT_WINS_VS: dict[str, str] = {}          # name -> trait: this Unit wins all fights against Units with the trait
FREE_CALL: set = set()                      # names: "During your turn, you may Call a Legend for free"
KEYWORD_GRANTS: dict[str, list[tuple[str, Callable | None]]] = {}   # gear -> [(keyword, cond(g, controller))]
GO_SOLO_SURCHARGE: dict[str, int] = {}                              # gear -> extra cost for RIVAL Go Solo
CARD_COST: dict[str, Callable] = {}                                 # card -> cost_fn(g, player)


def host_by_uid(g, uid):
    """('unit'|'legend', player, obj) for a Unit on the field or a Legend slot holding that card."""
    f = find_unit(g, uid)
    if f:
        return "unit", f[0], f[1]
    for p, ps in enumerate(g.players):
        for sl in ps.legends:
            if sl.inst.uid == uid:
                return "legend", p, sl
    return None


def _add(name, *abilities):
    ABILITIES.setdefault(name, []).extend(abilities)


def trig(event, steps, filt=None, once=False, label=""):
    return Ability("trigger", event, filt, tuple(steps), once, label=label)


# ------------------------------------------------------------------ filters
def host_is(key="host"):
    return lambda g, ctrl, host, info: info.get(key) == host.inst.uid


def my_turn(g, ctrl, host, info):
    return g.turn_player == ctrl


def host_acts_on_my_turn(key):
    return lambda g, ctrl, host, info: info.get(key) == host.inst.uid


# ------------------------------------------------------------------ host helpers
def host_of(g, run):
    """('unit'|'legend', player, obj) for the card whose text is resolving, or None if it left."""
    uid = run.ctx["host"]
    f = find_unit(g, uid)
    if f:
        return "unit", f[0], f[1]
    for p, ps in enumerate(g.players):
        for s in ps.legends:
            if s.inst.uid == uid:
                return "legend", p, s
    return None


def _facedown_opts(g, run):
    return [(i, f"face-down Legend slot {i}")
            for i, s in enumerate(g.players[run.me].legends) if not s.face_up]


def _look(g, run):
    for i in run.ctx.get("l", []):
        g.players[run.me].legends[i].known = True


def _radioport_match(g, run):
    if not run.ctx.get("l") or g.players[run.me].called:
        return False
    c = g.players[run.me].legends[run.ctx["l"][0]].inst.card
    return "ARASAKA" in {t.upper() for t in c.traits} or "Go Solo" in c.keywords


def _call_if_yes(g, run):
    if run.ctx.get("y") == [True] and not g.players[run.me].called:
        g._call(run.me, run.ctx["l"][0])


def _ready_host(g, run):
    h = host_of(g, run)
    if h:
        h[2].spent = False


def _ready_two_eddies(g, run):
    h = host_of(g, run)
    if h and h[0] == "unit" and h[2].inst.card.name == "V":
        n = 0
        for e in g.players[run.me].eddies:
            if e.spent and n < 2:
                e.spent = False
                n += 1


def _gorilla_opts(g, run):
    mine = {x.value for x in g.players[run.me].gigs}
    h = host_of(g, run)             # the actor is whatever the Gear is equipped to (a Unit, or a Legend on the field)
    actor = h[2] if h and h[0] == "unit" else None
    if g.steal_count(actor, 1) == 0:
        return []
    ok = g.stealable(actor, run.me)
    return [(x.uid, f"p{1 - run.me} d{x.sides}={x.value}") for x in ok if x.value not in mine]


def _steal_chosen(g, run):
    """A genuine theft by the Unit, through the common process (restrictions, prevention, steal triggers)."""
    h = host_of(g, run)
    if run.ctx["g"]:
        g.begin_steal(run.me, h[2] if h and h[0] == "unit" else None, run.ctx["g"])


def _rippler_peek(g, run):
    ps = g.players[run.me]
    run.ctx["top"] = ps.deck[0].uid if ps.deck else None


def _rippler_opts(g, run):
    if run.ctx.get("top") is None:
        return []
    name = g.players[run.me].deck[0].card.full_name
    return [("keep", f"keep {name} on top"), ("trash", f"trash {name}")]


def _rippler_apply(g, run):
    ps = g.players[run.me]
    if run.ctx.get("c") == ["trash"]:
        ps.trash.append(ps.deck.pop(0))
    elif ps.deck:
        ps.known_top_uid = ps.deck[0].uid          # kept on top: its owner now knows the top card


def _discard_opts(g, run):
    return [(i.uid, f"{i.card.full_name} (cost {i.card.cost})") for i in g.players[run.me].hand]


def _discard(g, run):
    ps = g.players[run.me]
    for uid in run.ctx["d"]:
        inst = next(i for i in ps.hand if i.uid == uid)
        ps.hand.remove(inst)
        ps.trash.append(inst)
        run.ctx["dc"] = inst.card.cost or 0


def _overwatch_opts(g, run):
    if "dc" not in run.ctx:
        return []
    return unit_opts("rival", lambda g, r, p, u: u.spent and (u.inst.card.cost or 0) <= run.ctx["dc"])(g, run)


def _relic_opts(g, run):
    ps = g.players[run.me]
    return [(i.uid, i.card.full_name) for i in ps.trash
            if i.card.card_type.value == "Unit" and (i.card.cost or 0) <= 9 and i.uid != run.ctx["host"]]


def _relic_play(g, run):
    ps = g.players[run.me]
    for uid in run.ctx["t"]:
        inst = next(i for i in ps.trash if i.uid == uid)
        ps.trash.remove(inst)
        g.play_unit(run.me, inst)
    host = next((i for i in ps.trash if i.uid == run.ctx["host"]), None)
    if host:                                   # then bottom-deck this Unit
        ps.trash.remove(host)
        fx.bottom_deck_cards(g, [host])


def _distinct_values(n):
    return lambda g, run: len({x.value for x in g.players[run.me].gigs}) >= n


# ---------------------------------------------------------------------- Gear
KEYWORD_GRANTS["Adrenaline Converter"] = [
    ("Adrenaline", lambda g, ctrl: len(g.players[1 - ctrl].gigs) >= len(g.players[ctrl].gigs) + 2)]

_add("Arasaka Emergency Radioport", trig("spent", [
    pick("l", _facedown_opts, lo=0, hi=1), do(_look),
    cond(_radioport_match, [pick("y", lambda g, run: [(True, "Call it for free"), (False, "don't")], lo=1, hi=1),
                            do(_call_if_yes)])], host_is(), label="Radioport: look at a Legend"))

_add("Deadman Transmitter")        # replacement effect handled in Game._defeat

_add("Dying Night - V's Pistol",
     trig("attack", adjust_step(0, 2), host_is(), label="Dying Night: decrease a Gig"),
     trig("end_of_turn", [do(_ready_two_eddies)], my_turn, label="Dying Night: ready 2 Eddies"))

_add("Gorilla Arms", trig("steal", [
    pick("g", _gorilla_opts), do(_steal_chosen)], host_is("unit"), once=True, label="Gorilla Arms: steal a Gig"))

_add("Kiroshi Optics", trig("attack", [pick("l", _facedown_opts), do(_look)], host_is(),
                            label="Kiroshi Optics: look at a Legend"))

KEYWORD_GRANTS["Mandibular Upgrade"] = [("Blocker", None)]
_add("Mantis Blades")
_add("NetWatch Netdriver", trig("spent", [draw(1)], host_is(), label="Netdriver: draw 1"))

_add("Overwatch - Panam's Gift", Ability(
    "activated", pay=1, spend=True, quick=True, label="Overwatch: discard, defeat a spent Unit",
    steps=(pick("d", _discard_opts), do(_discard), pick("t", _overwatch_opts),
           do(lambda g, run: [fx.defeat_unit(g, u) for u in run.ctx["t"]]))))

KEYWORD_GRANTS["Riot Shield"] = [("Blocker", None)]
GO_SOLO_SURCHARGE["Riot Shield"] = 2
_add("Sandevistan", trig("end_of_turn", [do(_ready_host)], my_turn, label="Sandevistan: ready"))
_add("Satori - Sword of Saburo", trig("fight_win", [draw(1)], host_is("winner"), label="Satori: draw 1"))
_add("Tetratronic Rippler", trig("spent", [
    do(_rippler_peek), pick("c", _rippler_opts, lo=1, hi=1), do(_rippler_apply)], host_is(),
    label="Rippler: search the top card"))
_add("The Relic - Experimental Biochip", trig("defeated", [
    pick("t", _relic_opts), do(_relic_play)], host_is(), label="Relic: play a Unit from trash"))
CARD_COST["Zetatech Berserk"] = lambda g, p, base: max(1, base - sum(1 for s in g.players[p].legends if s.face_up))
_add("Zetatech Faceplate", trig("spent", [
    *adjust_step(1, 1), cond(_distinct_values(3), [draw(1)])], host_is(), label="Faceplate: adjust a Gig"))


# Unit and Legend card text lives in sibling modules that register into the dicts above.
from . import abilities_units, abilities_legends  # noqa: E402,F401
