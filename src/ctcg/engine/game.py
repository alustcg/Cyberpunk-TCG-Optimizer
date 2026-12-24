"""Deterministic Cyberpunk TCG rules engine.

Flow model: `step(action)` applies one player action, then `_pump()` settles everything that
action caused, in rules order: running effects first, then pending triggers (turn player first),
then queued engine continuations (`todo`). A decision inside an effect pauses the pump
(phase CHOICE); answering it resumes. Everything is plain data so games can be cloned at any point.
"""
from __future__ import annotations
import copy
import itertools
import random
from collections import Counter
from dataclasses import dataclass, field
from enum import Enum

from ..cards import Card, CardDB, CardType, Deck
from .abilities import (ABILITIES, ATTACK_RULES, AURA_POWER, CANT_ATTACK, CARD_COST, COST_AURA, FIGHT_WINS_VS,
                        FREE_CALL, GO_SOLO_SURCHARGE, KEYWORD_GRANTS, RIVAL_ATTACK_BAN, UNBLOCKABLE)
from .actions import (Action, Activate, Attack, Block, Call, Choose, EndReact, Mulligan, Pass, Payment,
                      Play, PlayLegend, RollGig, Sell, StealGig, Target)
from .effects import NullEffects
from . import fx
from .fx import PUSHED, Decision, EffectRun, Mod, find_unit as fx_find_unit, steal_one_steps
from .steps import traits as _traits
from .programs import PROGRAMS
from .state import CardInst, EddieSlot, FieldUnit, Gig, LegendSlot, PlayerState

OPENING_HAND = 6
WIN_GIGS = 7
DICE = (4, 6, 8, 10, 12, 20)


class Phase(str, Enum):
    MULLIGAN = "mulligan"
    ROLLIN = "rollin"
    MAIN = "main"
    REACT = "react"
    STEAL = "steal"
    CHOICE = "choice"
    ENDED = "ended"


class IllegalAction(Exception):
    pass


@dataclass(eq=False)
class AttackContext:
    attacker: FieldUnit
    target_unit: FieldUnit | None          # None = rival Gig area
    steal_left: int = 0
    steal_picks: list[int] = field(default_factory=list)
    done: bool = False                     # fight/steal resolved; only follow-ups remain
    allowed: list[int] = field(default_factory=list)       # Gig indices that may be stolen
    pick_uids: list[int] = field(default_factory=list)


@dataclass
class StealProc:
    """One theft ("steal" game process, rules 11.5.1): who gains the Gigs, who acts, which Gigs, what was prevented."""
    id: int
    controller: int                 # the player who takes control of the Gigs
    actor: int | None               # uid of the stealing Unit/Legend (None if it left the field)
    gigs: list[int]
    prevented: set = field(default_factory=set)


@dataclass
class Pending:
    """A triggered effect waiting to resolve [10.11]."""
    uid: int
    controller: int
    steps: tuple
    ctx: dict
    label: str = ""


def _launch_chosen(g: "Game", run, picks) -> None:
    g._launch(next(pe for pe in g.pending if pe.uid == picks[0]))


def _jackie_resolve(g: "Game", run) -> None:
    p = run.me
    u = fx_find_unit(g, run.ctx["u"])
    j = fx_find_unit(g, run.ctx["j"])
    if run.ctx["y"] == [True] and j and g.payments(p, 1):
        g._pay(p, g.payments(p, 1)[0])
        g._defeat(p, j[1], replaced=True)          # defeat this Legend instead (remove it from the game)
    elif u:
        g._defeat(p, u[1], replaced=True)


_JACKIE_STEPS = (fx.pick("y", lambda g, run: [(True, "pay 1 Eddie: defeat Jackie instead"), (False, "no")]),
                 fx.do(_jackie_resolve))


class Game:
    # ------------------------------------------------------------------ setup
    def __init__(self) -> None:
        self.players: list[PlayerState] = [PlayerState(), PlayerState()]
        self.rng = random.Random(0)
        self.phase = Phase.MULLIGAN
        self.base_phase = Phase.MULLIGAN   # phase the game returns to once effects are settled
        self.base_active = 0
        self.active = 0                    # player who must decide now
        self.turn_player = 0
        self.first = 0
        self.turn_number = 0
        self.consec_empty = 0              # consecutive turns begun with an empty fixer
        self.overtime = False
        self.winner: int | None = None
        self.result: str | None = None     # "gigs", "deck_out", "tie", "timeout"
        self.attack: AttackContext | None = None
        self.payment_mode = "canonical"
        self.validate = True
        self.max_turns = 300
        self.effects = NullEffects()
        self.db: CardDB | None = None      # the card database (for agents that need the card pool)
        self.coverage_ctx: "object | None" = None  # Stage 4 (R24/F14): execution-gate context
        self.stack: list[EffectRun] = []
        self.decision: Decision | None = None
        self.mods: list[Mod] = []
        self.pending: list[Pending] = []
        self.steals: dict[int, StealProc] = {}     # thefts in progress, by id
        self.todo: list[tuple] = []
        self.fired: set = set()            # "first time each turn" abilities already used
        self.turn_flags: dict = {}         # per-turn facts: programs played, Units that stole, ...
        self.played: list[Counter] = [Counter(), Counter()]   # card names each player has played (for statistics)
        self._uid = 0
        self._initial_counts = [0, 0]

    @classmethod
    def new(cls, db: CardDB, deck0: Deck, deck1: Deck, seed: int = 0, first: int | None = None,
            payment_mode: str = "canonical", max_turns: int = 300, reveal_legends: bool = False,
            coverage_ctx=None) -> "Game":
        g = cls()
        g.db = db
        g.rng = random.Random(seed)
        g.payment_mode = payment_mode
        g.max_turns = max_turns
        g.coverage_ctx = coverage_ctx
        g.first = g.rng.randrange(2) if first is None else first
        for p, deck in enumerate((deck0, deck1)):
            ps = g.players[p]
            for key, n in deck.main.items():
                card = db.get(key)
                if card is None:
                    raise ValueError(f"unknown card {key!r}")
                ps.deck.extend(g._inst(card, p) for _ in range(n))
            g.rng.shuffle(ps.deck)
            legends = [g._inst(db.get(k), p) for k in deck.legends]
            g.rng.shuffle(legends)
            ps.legends = [LegendSlot(i, revealed=reveal_legends) for i in legends]
            ps.fixer = list(DICE)
            for _ in range(OPENING_HAND):
                ps.hand.append(ps.deck.pop(0))
        for s in g.players[g.first].legends[:2]:      # first player starts with 2 left-most Legends spent
            s.spent = True
        g._initial_counts = [ps.card_count() for ps in g.players]
        g._set_base(Phase.MULLIGAN, g.first)
        return g

    def _inst(self, card: Card, owner: int) -> CardInst:
        self._uid += 1
        return CardInst(self._uid, card, owner)

    def clone(self) -> "Game":
        return copy.deepcopy(self)

    @property
    def done(self) -> bool:
        return self.phase == Phase.ENDED

    def _set_base(self, phase: Phase, active: int) -> None:
        self.base_phase, self.base_active = phase, active
        self.phase, self.active = phase, active

    # ------------------------------------------------- costs, power, modifiers
    def has_mod(self, kind: str, uid: int) -> bool:
        return any(m.kind == kind and m.uid == uid for m in self.mods)

    def controller_of(self, u: FieldUnit) -> int:
        for p, ps in enumerate(self.players):
            if any(x is u for x in ps.field):
                return p
        return u.inst.owner

    def has_keyword(self, u: FieldUnit, kw: str) -> bool:
        if kw in u.keywords:
            return True
        if any(m.kind == "grant" and m.uid == u.inst.uid and m.tag == kw for m in self.mods):
            return True
        ctrl = self.controller_of(u)
        for gi in u.gear:
            for k, cnd in KEYWORD_GRANTS.get(gi.card.full_name, ()):
                if k == kw and (cnd is None or cnd(self, ctrl)):
                    return True
        return False

    def own_hosts(self):
        """(controller, kind, host) for every Unit on the field and every face-up Legend in a Legends area."""
        for p, ps in enumerate(self.players):
            for u in ps.field:
                yield p, "unit", u
            for s in ps.legends:
                if s.face_up:
                    yield p, "legend", s

    def _go_solo_surcharge(self, p: int) -> int:
        """Persistent 'Rivals must pay +N Eddies to use GO SOLO' (Riot Shield) on the rival's side."""
        n = 0
        rival = self.players[1 - p]
        hosts = [u.gear for u in rival.field] + [s.gear for s in rival.legends if s.face_up]
        for glist in hosts:
            n += sum(GO_SOLO_SURCHARGE.get(gi.card.full_name, 0) for gi in glist)
        return n

    def cost_of(self, p: int, inst: CardInst) -> int | None:
        c = inst.card
        cost = c.cost
        if cost is None:
            return None
        fn = CARD_COST.get(c.full_name)
        if fn:
            cost = fn(self, p, c.cost)
        elif c.card_type == CardType.PROGRAM:
            prog = PROGRAMS.get(c.full_name)
            if prog and prog.cost_fn:
                cost = prog.cost_fn(self, p)
        for ctrl, _, host in self.own_hosts():
            f = COST_AURA.get(host.inst.card.full_name)
            if f and ctrl == p:
                cost = f(self, p, host, inst, cost)
        if c.card_type == CardType.PROGRAM and any(m.kind == "program_discount" and m.owner == p for m in self.mods):
            cost = max(1, cost - sum(1 for x in self.players[p].gigs if x.value == 1))
        if c.card_type == CardType.LEGEND:
            disc = sum(m.amount for m in self.mods if m.kind == "go_solo_discount" and m.uid == inst.uid)
            cost = (max(1, cost - disc) if disc else cost) + self._go_solo_surcharge(p)
        return cost

    def unit_power(self, u: FieldUnit, fighting: bool = False) -> int:
        uid = u.inst.uid
        total = (u.inst.card.power or 0) + sum(g.card.power or 0 for g in u.gear)
        for m in self.mods:
            if m.uid != uid:
                continue
            if m.kind == "power":
                total += m.amount
            elif m.kind == "synapse" and fighting:     # +1 per friendly face-up Legend while fighting
                total += sum(1 for s in self.players[m.owner].legends if s.face_up)
        attacking = self.attack is not None and self.attack.attacker is u
        for ctrl, _, host in self.own_hosts():
            f = AURA_POWER.get(host.inst.card.full_name)
            if f:
                total += f(self, ctrl, host, u, attacking, fighting)
        return max(0, total)

    def attack_flags(self, p: int, u: FieldUnit):
        """None if the Unit can't attack, else (may_attack_units, may_attack_gigs, ready_blockers, ready_any)."""
        uid, name = u.inst.uid, u.inst.card.full_name
        if u.spent or self.has_mod("cant_attack", uid):
            return None
        f = CANT_ATTACK.get(name)
        if f and f(self, p, u):
            return None
        for rp, _, host in self.own_hosts():
            ban = RIVAL_ATTACK_BAN.get(host.inst.card.full_name)
            if rp != p and ban and ban(self, rp, host, u):
                return None
        base = (not u.lag) or u.attack_override or self.has_keyword(u, "Adrenaline")
        rules = ATTACK_RULES[name](self, p, u) if name in ATTACK_RULES else {}
        units = gigs = base
        if not base:
            units = bool(rules.get("lag_units")) or self.has_mod("attack_units_lag", uid)
            gigs = bool(rules.get("lag_gigs"))
        if rules.get("units_only"):
            gigs = False
        return units, gigs, bool(rules.get("ready_blockers")), self.has_mod("attack_ready", uid)

    # ------------------------------------------------------------- payments
    def payments(self, p: int, cost: int, exclude_slot: int | None = None) -> list[Payment]:
        """The ways to pay `cost`: ready Eddies plus Legends (1 each) [5.7]. Face-down Legends the owner has not looked
        at are interchangeable, so only how many of them are spent matters (the left-most are used); Legends the owner
        knows (looked at) and face-up Legends are distinct choices. In "canonical" mode one payment is offered:
        Eddies first, then unknown face-down Legends, then known ones, then face-up ones, so Legends whose identity or
        abilities matter stay ready as long as possible."""
        ps = self.players[p]
        if cost <= 0:
            return [Payment()]
        ready_e = sum(1 for e in ps.eddies if not e.spent and e.inst.card.eddie_symbol)   # only the Eddie symbol is spendable
        fd_unknown = [i for i, s in enumerate(ps.legends) if not s.spent and not s.face_up and not s.known and i != exclude_slot]
        fd_known = [i for i, s in enumerate(ps.legends) if not s.spent and not s.face_up and s.known and i != exclude_slot]
        fu = [i for i, s in enumerate(ps.legends)
              if not s.spent and s.face_up and s.inst.card.can_pay_while_face_up and i != exclude_slot]
        if self.payment_mode == "canonical":
            e = min(cost, ready_e)
            rem = cost - e
            pool = fd_unknown + fd_known + fu
            return [Payment(e, tuple(pool[:rem]))] if rem <= len(pool) else []
        out: list[Payment] = []
        distinct = fd_known + fu                                    # Legends that are individually chosen
        for r in range(len(distinct) + 1):
            for subset in itertools.combinations(distinct, r):
                for u in range(len(fd_unknown) + 1):
                    e = cost - r - u
                    if 0 <= e <= ready_e:
                        out.append(Payment(e, tuple(fd_unknown[:u]) + subset))
        return out

    def _pay(self, p: int, pay: Payment) -> None:
        ps = self.players[p]
        left = pay.eddies
        for e in ps.eddies:
            if left and not e.spent and e.inst.card.eddie_symbol:      # only a symbol card can be an Eddie
                e.spent = True
                left -= 1
        assert left == 0, "payment exceeds ready Eddies"
        for i in pay.legends:
            assert not ps.legends[i].spent
            self.spend_slot(ps.legends[i])

    # ---------------------------------------------------- spending (triggers)
    def spend_unit(self, u: FieldUnit) -> None:
        if not u.spent:
            u.spent = True
            self.emit("spent", host=u.inst.uid)

    def spend_slot(self, s: LegendSlot) -> None:
        if not s.spent:
            s.spent = True
            self.emit("spent", host=s.inst.uid)

    # ------------------------------------------------- events and triggers
    def sources(self):
        """Every card whose text is active: (controller, host_kind, host, card_inst, abilities)."""
        for p, ps in enumerate(self.players):
            for u in ps.field:
                own = ABILITIES.get(u.inst.card.full_name)
                if own:
                    yield p, "unit", u, u.inst, own
                for gi in u.gear:
                    abl = ABILITIES.get(gi.card.full_name)
                    if abl:
                        yield p, "unit", u, gi, abl
            for s in ps.legends:
                if s.face_up:
                    own = ABILITIES.get(s.inst.card.full_name)
                    if own:
                        yield p, "legend", s, s.inst, own
                    for gi in s.gear:
                        abl = ABILITIES.get(gi.card.full_name)
                        if abl:
                            yield p, "legend", s, gi, abl

    def emit(self, event: str, **info) -> None:
        """A game event occurred: matching triggered abilities become pending [10.16]."""
        for ctrl, kind, host, cinst, abl in list(self.sources()):
            for i, ab in enumerate(abl):
                if ab.kind != "trigger" or ab.event != event:
                    continue
                if ab.filt and not ab.filt(self, ctrl, host, info):
                    continue
                if ab.once_per_turn:
                    key = (cinst.uid, i)
                    if key in self.fired:
                        continue
                    self.fired.add(key)
                self._uid += 1
                ctx = {"host": host.inst.uid, "host_kind": kind, "info": dict(info), "source": cinst.uid}
                self.pending.append(Pending(self._uid, ctrl, ab.steps, ctx, ab.label))

    def _launch(self, pe: Pending) -> None:
        self.pending.remove(pe)
        self.stack.append(EffectRun(pe.steps, pe.controller, None, ctx=dict(pe.ctx)))

    def _next_pending(self) -> Decision | None:
        t = self.turn_player                     # turn player resolves theirs first [10.13]
        group = [pe for pe in self.pending if pe.controller == t] or list(self.pending)
        if len(group) == 1:
            self._launch(group[0])
            return None
        return Decision(group[0].controller, [pe.uid for pe in group], [pe.label for pe in group], 1, 1,
                        _launch_chosen, "choose which pending effect resolves next")

    # ------------------------------------------------------ legal actions
    def legal_actions(self) -> list[Action]:
        if self.phase == Phase.ENDED:
            return []
        p = self.active
        ps = self.players[p]
        if self.phase == Phase.CHOICE:
            d = self.decision
            n = len(d.options)
            return [Choose(c) for k in range(d.lo, d.hi + 1) for c in itertools.combinations(range(n), k)]
        if self.phase == Phase.MULLIGAN:
            return [Mulligan(False)] if ps.mulligan_used else [Mulligan(True), Mulligan(False)]
        if self.phase == Phase.ROLLIN:
            return [RollGig(s) for s in self._rollin_options(p)]
        if self.phase == Phase.STEAL:
            picked = set(self.attack.steal_picks)
            return [StealGig(i) for i in self.attack.allowed if i not in picked]
        acts: list[Action] = []
        if self.phase == Phase.REACT:
            acts.append(EndReact())
            atk = self.attack.attacker
            unblockable = UNBLOCKABLE.get(atk.inst.card.full_name)
            if not (unblockable and unblockable(self, self.turn_player, atk)):
                for i, u in enumerate(ps.field):
                    if not u.spent and self.has_keyword(u, "Blocker") and u is not self.attack.target_unit:
                        acts.append(Block(i))
            acts += self._call_actions(p)
            acts += self._quick_plays(p)
            acts += self._activations(p, quick_only=True)
            return acts
        # MAIN
        acts.append(Pass())
        seen_sell: set[str] = set()
        seen_play: set[str] = set()
        for i, inst in enumerate(ps.hand):
            c = inst.card
            if c.can_be_sold_from_hand and not ps.sold and c.card_id not in seen_sell:
                seen_sell.add(c.card_id)
                acts.append(Sell(i))
            if c.card_id in seen_play or c.cost is None:
                continue
            seen_play.add(c.card_id)
            pays = self.payments(p, self.cost_of(p, inst))
            if c.card_type == CardType.GEAR:
                targets = [Target("unit", j) for j in range(len(ps.field))]
                targets += [Target("legend", j) for j, s in enumerate(ps.legends) if s.face_up]
                acts += [Play(i, pay, t) for pay in pays for t in targets]
            elif c.card_type in (CardType.UNIT, CardType.PROGRAM):
                acts += [Play(i, pay) for pay in pays]
        for j, s in enumerate(ps.legends):
            c = s.inst.card
            if s.face_up and c.cost is not None:
                acts += [PlayLegend(j, pay) for pay in self.payments(p, self.cost_of(p, s.inst), exclude_slot=j)]
        acts += self._call_actions(p)
        acts += self._activations(p, quick_only=False)
        rival = self.players[1 - p]
        must_ready = False
        for i, u in enumerate(ps.field):
            fl = self.attack_flags(p, u)
            if fl is None:
                continue
            units_ok, gigs_ok, ready_blockers, ready_any = fl
            n_before = len(acts)
            if units_ok:
                for j, ru in enumerate(rival.field):
                    if ru.spent or ready_any or (ready_blockers and self.has_keyword(ru, "Blocker")):
                        acts.append(Attack(i, Target("rival_unit", j)))
            if gigs_ok and rival.gigs:
                acts.append(Attack(i, Target("gigs")))
            if len(acts) > n_before and self.has_mod("must_attack", u.inst.uid):
                must_ready = True                      # "must attack next turn if it can"
        if must_ready:
            acts.remove(Pass())
        return acts

    def _activations(self, p: int, quick_only: bool) -> list[Action]:
        out: list[Action] = []
        for ctrl, kind, host, cinst, abl in self.sources():
            if ctrl != p:
                continue
            for i, ab in enumerate(abl):
                if ab.kind != "activated" or (quick_only and not ab.quick):
                    continue
                if kind == "unit" and host.lag:
                    continue                                # Lag: can't activate effects
                if ab.spend and host.spent:
                    continue
                excl = self.players[p].legends.index(host) if kind == "legend" and ab.spend else None
                cost = ab.pay(self, p, host) if callable(ab.pay) else ab.pay
                for pay in (self.payments(p, cost, exclude_slot=excl) if cost else [Payment()]):
                    out.append(Activate(cinst.uid, i, pay))
        return out

    def _quick_plays(self, p: int) -> list[Action]:
        ps = self.players[p]
        out: list[Action] = []
        seen: set[str] = set()
        for i, inst in enumerate(ps.hand):
            c = inst.card
            if c.card_type == CardType.PROGRAM and "Quick" in c.keywords and c.card_id not in seen \
                    and c.cost is not None:
                seen.add(c.card_id)
                out += [Play(i, pay) for pay in self.payments(p, self.cost_of(p, inst))]
        return out

    def _call_actions(self, p: int) -> list[Action]:
        ps = self.players[p]
        if ps.called:
            return []
        out: list[Action] = []
        free = self.turn_player == p and any(u.inst.card.full_name in FREE_CALL for u in ps.field)
        for j, s in enumerate(ps.legends):
            if not s.face_up:
                out += [Call(j, pay) for pay in self.payments(p, 1)]
                if free:
                    out.append(Call(j, Payment()))        # "During your turn, you may Call a Legend for free"
        return out

    def _rollin_options(self, p: int) -> list[int]:
        fixer = self.players[p].fixer
        if len(fixer) <= 1:
            return list(fixer)
        return [s for s in fixer if s != 20]

    # ------------------------------------------------------------- stepping
    def step(self, action: Action) -> None:
        if self.phase == Phase.ENDED:
            raise IllegalAction("game is over")
        if self.validate and action not in self.legal_actions():
            raise IllegalAction(f"{action} is not legal in phase {self.phase.value}")
        p = self.active
        ps = self.players[p]
        if isinstance(action, Choose):
            d, self.decision = self.decision, None
            picks = [d.options[i] for i in action.picks]
            d.then(self, self.stack[-1] if self.stack else None, picks)
        elif isinstance(action, Mulligan):
            self._do_mulligan(p, action.do)
        elif isinstance(action, RollGig):
            self._roll(p, action.sides)
            self.todo.append(("_enter_main",))
        elif isinstance(action, Pass):
            self._end_turn()
        elif isinstance(action, Sell):
            inst = ps.hand.pop(action.hand_index)
            ps.eddies.append(EddieSlot(inst))
            ps.sold = True
        elif isinstance(action, Call):
            self._pay(p, action.pay)
            self._call(p, action.slot)
        elif isinstance(action, Play):
            self._play(p, action)
        elif isinstance(action, PlayLegend):
            self._play_legend(p, action)
        elif isinstance(action, Activate):
            self._activate(p, action)
        elif isinstance(action, Attack):
            self._declare_attack(p, action)
        elif isinstance(action, Block):
            self._block(p, action.unit)
        elif isinstance(action, EndReact):
            self._after_react()
        elif isinstance(action, StealGig):
            self._steal_pick(action.index)
        else:
            raise IllegalAction(f"unknown action {action!r}")
        self._pump()

    # ---------------------------------------------------------- setup steps
    def _do_mulligan(self, p: int, do: bool) -> None:
        ps = self.players[p]
        if do:
            ps.deck.extend(ps.hand)
            ps.hand = []
            self.rng.shuffle(ps.deck)
            for _ in range(OPENING_HAND):
                ps.hand.append(ps.deck.pop(0))
            ps.mulligan_used = True
        if p == self.first:
            self._set_base(Phase.MULLIGAN, 1 - self.first)
        else:
            self._begin_turn(self.first)

    # ----------------------------------------------------------------- turns
    def _begin_turn(self, p: int) -> None:
        self.turn_player = p
        self.turn_number += 1
        if self.turn_number > self.max_turns:
            return self._end_game(None, "timeout")
        for q in self.players:
            q.called = False
            q.sold = False
        self.fired.clear()
        self.turn_flags = {}
        ps = self.players[p]
        self.consec_empty = self.consec_empty + 1 if not ps.fixer else 0
        if len(ps.gigs) >= WIN_GIGS:                                    # 8.6.1
            return self._end_game(p, "gigs")
        self.mods = [m for m in self.mods if m.until != ("start", p)]    # 8.6.2.1
        self._set_base(Phase.MAIN, p)
        self.emit("start_of_turn", player=p)                            # 8.6.2.2
        self.todo.append(("_turn_ready", p))

    def _turn_ready(self, p: int) -> None:
        ps = self.players[p]
        for u in ps.field:                                              # 8.6.3 ready step
            if not self.has_mod("cant_ready", u.inst.uid):
                u.spent = False
        for e in ps.eddies:
            e.spent = False
        if self.turn_number > 1:                                        # first player's 2 spent Legends stay spent
            for s in ps.legends:
                s.spent = False
        if not self._draw(p, 1):                                        # 8.6.4
            return
        opts = self._rollin_options(p)                                  # 8.6.5
        if not opts:
            return self._enter_main()
        if len(opts) == 1:
            self._roll(p, opts[0])
            return self._enter_main()
        self._set_base(Phase.ROLLIN, p)

    def _enter_main(self) -> None:
        self._set_base(Phase.MAIN, self.turn_player)

    def _roll(self, p: int, sides: int) -> None:
        ps = self.players[p]
        ps.fixer.remove(sides)
        self._uid += 1
        gig = Gig(sides, self.rng.randint(1, sides), self._uid)
        ps.gigs.append(gig)
        self.emit("roll", player=p, sides=sides, gig=gig.uid, value=gig.value, reroll=False)

    def reroll_gig(self, uid: int, p: int) -> None:
        f = fx.find_gig(self, uid)
        if f:
            f[1].value = self.rng.randint(1, f[1].sides)
            self.emit("roll", player=p, sides=f[1].sides, gig=uid, value=f[1].value, reroll=True)

    def _end_turn(self) -> None:
        self.emit("end_of_turn", player=self.turn_player)
        self.todo.append(("_end_turn2",))

    def _end_turn2(self) -> None:
        for m in list(self.mods):                                       # Cyberpsychosis: defeat at end of turn
            if m.kind == "doom" and m.armed:
                f = fx_find_unit(self, m.uid)
                if f:
                    self._defeat(*f)
        self.mods = [m for m in self.mods if m.until not in (("eot",), ("end", self.turn_player))]
        self.todo.append(("_end_turn3",))

    def _end_turn3(self) -> None:
        for q in self.players:
            for u in q.field:
                u.lag = False
                u.attack_override = False
        if self.consec_empty >= 2 and not self.overtime:
            self.overtime = True
            self._check_overtime_win()
            if self.done:
                return
        self._begin_turn(1 - self.turn_player)

    def _draw(self, p: int, n: int) -> bool:
        ps = self.players[p]
        for _ in range(n):
            if not ps.deck:
                self._end_game(1 - p, "deck_out")
                return False
            ps.hand.append(ps.deck.pop(0))
        return True

    def _check_overtime_win(self) -> None:
        if not self.overtime:
            return
        a, b = (len(ps.gigs) >= WIN_GIGS for ps in self.players)
        if a and b:
            self._end_game(None, "tie")
        elif a or b:
            self._end_game(0 if a else 1, "gigs")

    def _end_game(self, winner: int | None, result: str) -> None:
        self.phase = Phase.ENDED
        self.base_phase = Phase.ENDED
        self.winner = winner
        self.result = result
        for run in list(self.stack):            # a Program caught mid-resolution still goes to its destination
            self._finish_run(run)
        self.stack.clear()
        self.pending.clear()
        self.todo.clear()
        self.decision = None

    # --------------------------------------------------------------- actions
    def _call(self, p: int, slot: int) -> None:
        s = self.players[p].legends[slot]
        s.face_up = True                      # keeps spent/ready orientation [11.14.1.3]
        self.players[p].called = True
        self.emit("call", player=p, legend=s.inst.uid)
        self.effects.on_call(self, p, s)

    def _emit_play(self, p: int, inst: CardInst) -> None:
        c = inst.card
        self.played[p][c.full_name] += 1
        self.emit("play", inst=inst.uid, player=p, ctype=c.card_type.value,
                  colour=c.ram_colour.value if c.ram_colour else None, traits=tuple(sorted(_traits(c))))

    def play_unit(self, p: int, inst: CardInst, lag: bool = True) -> FieldUnit:
        fu = FieldUnit(inst, lag=lag, entered_turn=self.turn_number)
        self.players[p].field.append(fu)
        self._emit_play(p, inst)
        self.effects.on_play(self, p, inst)
        return fu

    def _gate_card(self, card_name: str, p: int) -> None:
        """Stage 4 (R24/F14): run the fail-loud execution gate for a card that
        is about to be played by player ``p``.  A no-op when no coverage
        context is attached (the historical behaviour is preserved exactly).
        Under a competitive context an unverified target raises
        :class:`~ctcg.engine.errors.AbilityNotImplementedError`; under a casual
        context the play proceeds and a disclosure is recorded on the shared
        context (attributed to the acting player ``p``).  The decision is
        deterministic and clone-safe (R24).
        """
        ctx = self.coverage_ctx
        if ctx is None:
            return
        from ..coverage.ability_coverage import gate
        gate(ctx, card_name, p)

    def play_gear(self, p: int, inst: CardInst, target: tuple) -> None:
        """target = ("unit"|"legend", uid of the Unit / Legend card)."""
        self._gate_card(inst.card.full_name, p)
        fx.equip(self, p, inst, target)
        if "CYBERWARE" in _traits(inst.card):
            self.turn_flags[("cyber", p)] = True
        self._emit_play(p, inst)
        self.effects.on_play(self, p, inst)

    def play_program(self, p: int, inst: CardInst, after: str = "trash", paid: bool = False) -> None:
        ps = self.players[p]
        for zone in (ps.hand, ps.trash, ps.deck):
            if inst in zone:
                zone.remove(inst)
                break
        if paid:
            for m in self.mods:
                if m.kind == "program_discount" and m.owner == p:
                    self.mods.remove(m)
                    break
        ps.limbo.append(inst)
        self.turn_flags[("prog", p)] = self.turn_flags.get(("prog", p), 0) + 1
        prog = PROGRAMS.get(inst.card.full_name)
        self.stack.append(EffectRun(prog.steps if prog else (), p, src=inst, after=after))
        self._emit_play(p, inst)

    def _play(self, p: int, a: Play) -> None:
        ps = self.players[p]
        inst = ps.hand[a.hand_index]
        if inst.card.card_type == CardType.UNIT:
            self._gate_card(inst.card.full_name, p)   # R24/F14: block before any payment (no side effects)
        self._pay(p, a.pay)
        ps.hand.pop(a.hand_index)
        t = inst.card.card_type
        if t == CardType.UNIT:
            ps.field.append(FieldUnit(inst, lag=True, entered_turn=self.turn_number))
            self._emit_play(p, inst)
            self.effects.on_play(self, p, inst)
        elif t == CardType.GEAR:
            host = ps.field[a.target.index] if a.target.kind == "unit" else ps.legends[a.target.index]
            self.play_gear(p, inst, (a.target.kind, host.inst.uid))
        else:
            self.play_program(p, inst, paid=True)

    def _play_legend(self, p: int, a: PlayLegend) -> None:
        ps = self.players[p]
        self._gate_card(ps.legends[a.slot].inst.card.full_name, p)   # R24/F14: block before any payment
        self._pay(p, a.pay)
        s = ps.legends.pop(a.slot)
        go_solo = "Go Solo" in s.inst.card.keywords
        ps.field.append(FieldUnit(s.inst, spent=False if go_solo else s.spent, lag=True, gear=s.gear,
                                  attack_override=go_solo, entered_turn=self.turn_number))
        self._emit_play(p, s.inst)
        self.effects.on_play(self, p, s.inst)

    def _activate(self, p: int, a: Activate) -> None:
        for ctrl, kind, host, cinst, abl in self.sources():
            if ctrl == p and cinst.uid == a.source:
                ab = abl[a.index]
                self._pay(p, a.pay)
                if ab.spend:
                    (self.spend_unit if kind == "unit" else self.spend_slot)(host)
                self.stack.append(EffectRun(ab.steps, p, None,
                                            ctx={"host": host.inst.uid, "host_kind": kind, "source": cinst.uid}))
                return
        raise IllegalAction("activation source not found")

    # ---------------------------------------------------------------- attack
    def _declare_attack(self, p: int, a: Attack) -> None:
        ps, rival = self.players[p], self.players[1 - p]
        unit = ps.field[a.unit]
        self.spend_unit(unit)
        self.mods = [m for m in self.mods if not (m.kind in ("attack_ready", "must_attack")
                                                  and m.uid == unit.inst.uid)]
        target = rival.field[a.target.index] if a.target.kind == "rival_unit" else None
        self.attack = AttackContext(unit, target)
        self.emit("attack", host=unit.inst.uid, player=p, traits=tuple(sorted(_traits(unit.inst.card))))
        self.effects.on_attack(self, p, unit)
        self.todo.append(("_enter_react",))

    def _enter_react(self) -> None:
        if not self._attack_alive():
            return self._end_attack()
        self._set_base(Phase.REACT, 1 - self.turn_player)
        if len(self.legal_actions()) == 1:       # only EndReact: nothing to decide
            self.todo.append(("_after_react",))

    def _attack_alive(self) -> bool:
        ctx = self.attack
        if ctx is None:
            return False
        me, rival = self.players[self.turn_player], self.players[1 - self.turn_player]
        if not any(u is ctx.attacker for u in me.field):
            return False
        if ctx.target_unit is None:
            return True                          # an empty Gig area still finishes the attack [5.12.4.1]
        return any(u is ctx.target_unit for u in rival.field)

    def _block(self, p: int, unit_index: int) -> None:
        u = self.players[p].field[unit_index]
        self.spend_unit(u)
        self.emit("block", host=u.inst.uid, player=p)
        self.attack.target_unit = u
        self.todo.append(("_enter_react",))

    def _after_react(self) -> None:
        if not self._attack_alive():
            return self._end_attack()
        if self.attack.target_unit is not None:
            self._fight()
        else:
            self._steal_start()

    def _fight(self) -> None:
        ctx = self.attack
        t = self.turn_player
        att, dfn = ctx.attacker, ctx.target_unit
        pa, pd = self.unit_power(att, True), self.unit_power(dfn, True)
        att_loses, dfn_loses = pa <= pd, pd <= pa
        for u, o in ((att, dfn), (dfn, att)):                 # "wins all fights against ..." [11.4.1.4]
            tr = FIGHT_WINS_VS.get(u.inst.card.full_name)
            if tr and tr in _traits(o.inst.card):
                att_loses, dfn_loses = (False, True) if u is att else (True, False)
        d_att = att_loses and pd > 0           # power 0 cannot defeat in a fight [11.4.2.3.2]
        d_dfn = dfn_loses and pa > 0
        if self.has_mod("fight_immune", att.inst.uid):          # loses, but isn't defeated [11.4.2.3.4]
            d_att = False
        if self.has_mod("fight_immune", dfn.inst.uid):
            d_dfn = False
        for m in list(self.mods):              # Reboot Optics: a rival Unit's fight doesn't defeat its opponent
            if m.kind == "reboot":
                if 1 - m.owner == t:
                    d_dfn = False
                else:
                    d_att = False
                self.mods.remove(m)
        for m in list(self.mods):              # Safety Override: a friendly Unit lost, so defeat the other
            if m.kind == "safety":
                mine_loses = att_loses if m.owner == t else dfn_loses
                if mine_loses:
                    if m.owner == t:
                        d_dfn = True
                    else:
                        d_att = True
                    self.mods.remove(m)
        for m in self.mods:                    # Cyberpsychosis arms when its Unit fights
            if m.kind == "doom" and m.uid in (att.inst.uid, dfn.inst.uid):
                m.armed = True
        follow: list = []
        for m in list(self.mods):              # Appetite for Destruction: win by 3+ also steals a Gig
            if m.kind == "win3steal":
                margin = (pa - pd) if m.owner == t else (pd - pa)
                if margin >= 3:
                    follow.append((m.owner, steal_one_steps((att if m.owner == t else dfn).inst.uid)))
                    self.mods.remove(m)
        if dfn_loses and not att_loses:        # "wins a fight"
            self.emit("fight_win", winner=att.inst.uid, loser=dfn.inst.uid)
        elif att_loses and not dfn_loses:
            self.emit("fight_win", winner=dfn.inst.uid, loser=att.inst.uid)
        if att_loses:
            self.emit("fight_loss", loser=att.inst.uid, opponent=dfn.inst.uid)
        if dfn_loses:
            self.emit("fight_loss", loser=dfn.inst.uid, opponent=att.inst.uid)
        if d_att:
            self._defeat(t, att)
        if d_dfn:
            self._defeat(1 - t, dfn)
        ctx.done = True
        for owner, steps in follow:
            self.stack.append(EffectRun(steps, owner))
        self.todo.append(("_end_attack",))

    def _defeat(self, p: int, u: FieldUnit, replaced: bool = False) -> None:
        for gi in list(u.gear):                 # replacement: Deadman Transmitter is defeated instead [10.24]
            if gi.card.full_name == "Deadman Transmitter":
                u.gear.remove(gi)
                self.players[gi.owner].trash.append(gi)
                return
        if not replaced:                        # optional replacement: Jackie Welles - Mama's Favorite
            for j in self.players[p].field:
                if j is not u and j.inst.card.full_name == "Jackie Welles - Mama's Favorite" \
                        and self.payments(p, 1):
                    self.stack.append(EffectRun(_JACKIE_STEPS, p, ctx={"u": u.inst.uid, "j": j.inst.uid}))
                    return
        self._defeat_final(p, u)

    def _defeat_final(self, p: int, u: FieldUnit) -> None:
        self.emit("defeated", host=u.inst.uid, player=p, traits=tuple(sorted(_traits(u.inst.card))),
                  equipped=bool(u.gear), is_legend=u.is_legend)     # while its Gear (and their text) is attached
        ps = self.players[p]
        ps.field.remove(u)
        ps.trash.extend(u.gear)
        if u.is_legend:                         # Legends are only valid in Legends area / field [4.4]
            ps.removed.append(u.inst)
        else:
            ps.trash.append(u.inst)
        self.effects.on_defeated(self, p, u)

    def _steal_start(self) -> None:
        ctx = self.attack
        rival = self.players[1 - self.turn_player]
        unit = ctx.attacker
        power = self.unit_power(unit)
        x = 0 if power <= 0 else power // 10 + 1       # [9.20.1.2]
        x = self.steal_count(unit, x)
        for m in self.mods:                            # Cyberpsychosis arms when its Unit steals
            if m.kind == "doom" and m.uid == unit.inst.uid:
                m.armed = True
        stealable = {id(x) for x in self.stealable(unit, self.turn_player)}
        allowed = [idx for idx, gig in enumerate(rival.gigs) if id(gig) in stealable]
        x = min(x, len(allowed))
        if x == 0:
            return self._end_attack()
        if x == len(allowed):
            ctx.steal_picks = list(allowed)
            return self._steal_finish()
        ctx.allowed = allowed
        ctx.steal_left = x
        self._set_base(Phase.STEAL, self.turn_player)

    def steal_count(self, actor: FieldUnit | None, n: int) -> int:
        """How many Gigs `actor` steals in a theft that would take `n`, after "steals N fewer Gigs" effects (Take Control).
        Ruling: this applies to every theft by that Unit, whether by attack or by a card effect."""
        if actor is None or n <= 0:
            return max(0, n)
        less = sum(m.amount for m in self.mods if m.kind == "steal_less" and m.uid == actor.inst.uid)
        return max(0, n - less)

    def stealable(self, actor: FieldUnit | None, controller: int) -> list:
        """Rival Gigs the actor may steal, after "can't steal" restrictions [11.5.1.3]: Chrome Fang (no Gig worth more
        than the Unit's power) and Westbrook Netrunner (a Legend can't take Gigs worth less than its power)."""
        rival = self.players[1 - controller]
        if actor is None:
            return list(rival.gigs)
        power = self.unit_power(actor)
        out = []
        for gig in rival.gigs:
            banned = any(m.owner == 1 - controller and (
                (m.kind == "steal_cap_unit" and gig.value > power) or
                (m.kind == "steal_cap_legend" and actor.is_legend and gig.value < power)) for m in self.mods)
            if not banned:
                out.append(gig)
        return out

    def begin_steal(self, controller: int, actor: FieldUnit | None, gig_uids: list[int], then: list[tuple] = ()) -> None:
        """The single route for every theft, whether by attack or by card effect [11.5.1]. The Gigs have been chosen;
        "would be stolen" effects respond [11.5.1.5], then the Gigs move together and the steal triggers become
        pending [11.5.1.6-7]. `then` lists engine steps to run once the theft is complete."""
        self._uid += 1
        proc = StealProc(self._uid, controller, actor.inst.uid if actor else None, list(gig_uids))
        self.steals[proc.id] = proc
        for x in self.players[1 - controller].gigs:
            if x.uid in proc.gigs:
                self.emit("would_steal", unit=proc.actor or 0, player=controller, gig=x.uid, value=x.value, proc=proc.id)
        self.todo.append(("_steal_move", proc.id))
        self.todo.extend(then)

    def _steal_pick(self, index: int) -> None:
        ctx = self.attack
        ctx.steal_picks.append(index)
        ctx.steal_left -= 1
        if ctx.steal_left == 0:
            self._steal_finish()

    def _steal_finish(self) -> None:
        """All Gigs of an attack are chosen: hand them to the common theft process."""
        ctx = self.attack
        rival = self.players[1 - self.turn_player]
        ctx.pick_uids = [rival.gigs[i].uid for i in ctx.steal_picks]
        self.begin_steal(self.turn_player, ctx.attacker, ctx.pick_uids, then=[("_end_attack",)])

    def _steal_move(self, proc_id: int) -> None:
        proc = self.steals.pop(proc_id)
        t = proc.controller
        me, rival = self.players[t], self.players[1 - t]
        taken = [x for x in rival.gigs if x.uid in proc.gigs and x.uid not in proc.prevented]
        rival.gigs = [x for x in rival.gigs if x not in taken]
        me.gigs.extend(taken)                   # all move at the same time [11.5.1.6.1]
        self._check_overtime_win()
        if self.done or not taken:
            return
        f = fx_find_unit(self, proc.actor) if proc.actor else None
        unit = f[1] if f else None
        if unit is not None:
            self.turn_flags.setdefault("stole", set()).add(unit.inst.uid)
        tr = tuple(sorted(_traits(unit.inst.card))) if unit else ()
        for x in taken:                         # each Gig is a separate stolen Gig [11.5.1.6.2]
            self.emit("steal", unit=proc.actor or 0, player=t, gig=x.uid, value=x.value,
                      power=self.unit_power(unit) if unit else 0, is_legend=bool(unit and unit.is_legend), traits=tr)
        self.emit("steal_batch", unit=proc.actor or 0, player=t, count=len(taken), traits=tr)

    def _end_attack(self) -> None:
        self.attack = None
        self._enter_main()

    # ---------------------------------------------------- effect resolution
    def _pump(self) -> None:
        guard = 0
        while not self.done:
            guard += 1
            assert guard < 100000, "effect loop"
            if self.stack:
                run = self.stack[-1]
                d = run.advance(self)
                if self.done:                      # the game ended while the effect was resolving
                    break
                if d is PUSHED:
                    continue
                if d is not None:
                    self.decision = d
                    self.phase = Phase.CHOICE
                    self.active = d.player
                    return
                self.stack.pop()
                self._finish_run(run)
                continue
            if self.pending:
                d = self._next_pending()
                if d is not None:
                    self.decision = d
                    self.phase = Phase.CHOICE
                    self.active = d.player
                    return
                continue
            if self.todo:
                name, *args = self.todo.pop(0)
                getattr(self, name)(*args)
                continue
            if self.base_phase == Phase.REACT and not self._attack_alive_or_pending_end():
                self._end_attack()
                continue
            break
        if not self.done:
            self.decision = None
            self.phase, self.active = self.base_phase, self.base_active

    def _attack_alive_or_pending_end(self) -> bool:
        return self.attack is not None and not self.attack.done and self._attack_alive()

    def _finish_run(self, run: EffectRun) -> None:
        inst = run.src
        if inst is None:
            return
        ps = self.players[inst.owner]
        if inst in ps.limbo:
            ps.limbo.remove(inst)
            if run.after == "bottom":
                ps.deck.append(inst)
            elif run.after == "top":
                ps.deck.insert(0, inst)
            else:
                ps.trash.append(inst)

    # --------------------------------------------------- views & invariants
    def observation(self, p: int) -> dict:
        """What player p may legally know (hidden zones reduced to counts)."""
        me, rv = self.players[p], self.players[1 - p]

        def pub(ps: PlayerState, own: bool) -> dict:
            return {
                "deck": len(ps.deck), "hand": len(ps.hand),
                "hand_cards": [i.card.full_name for i in ps.hand] if own else None,
                "field": [(u.inst.card.full_name, u.spent, u.lag, self.unit_power(u),
                           [g.card.full_name for g in u.gear]) for u in ps.field],
                "legends": [((s.inst.card.full_name if (s.face_up or (own and s.known)) else None),
                             s.face_up, s.spent) for s in ps.legends],
                "eddies": (len(ps.eddies), sum(1 for e in ps.eddies if not e.spent)),
                "trash": [i.card.full_name for i in ps.trash],
                "removed": [i.card.full_name for i in ps.removed],
                "fixer": list(ps.fixer),
                "gigs": [(g.sides, g.value) for g in ps.gigs],
            }
        dec = None
        if self.decision is not None and self.decision.player == p:
            dec = {"prompt": self.decision.prompt, "labels": list(self.decision.labels),
                   "lo": self.decision.lo, "hi": self.decision.hi}
        return {"you": p, "decision": dec, "turn_player": self.turn_player,
                "phase": self.phase.value, "turn": self.turn_number, "overtime": self.overtime,
                "me": pub(me, True), "rival": pub(rv, False)}

    def all_cards(self, p: int) -> list[CardInst]:
        """Every physical card in player p's zones (including Gear attached to Units and Legends)."""
        ps = self.players[p]
        out = list(ps.deck) + list(ps.hand) + list(ps.trash) + list(ps.removed) + list(ps.limbo)
        out += [e.inst for e in ps.eddies]
        for s in ps.legends:
            out += [s.inst] + list(s.gear)
        for u in ps.field:
            out += [u.inst] + list(u.gear)
        return out

    def check_invariants(self) -> None:
        """Structural sanity checks that hold in every settled state. Raises AssertionError with a description."""
        seen: dict[int, str] = {}
        for p, ps in enumerate(self.players):
            cards = self.all_cards(p)
            assert len(cards) == self._initial_counts[p], f"player {p}: {len(cards)} cards, expected {self._initial_counts[p]}"
            for c in cards:
                assert c.uid not in seen, f"card uid {c.uid} ({c.card.full_name}) is in two places"
                seen[c.uid] = c.card.full_name
                assert c.owner == p, f"{c.card.full_name} owned by {c.owner} is in player {p}'s zones"
            for u in ps.field:                                          # Gear attachment
                assert all(g.card.card_type == CardType.GEAR for g in u.gear), "non-Gear card attached to a Unit"
            for sl in ps.legends:
                assert all(g.card.card_type == CardType.GEAR for g in sl.gear), "non-Gear card attached to a Legend"
                assert sl.face_up or not sl.gear, "Gear equipped to a face-down Legend"
                assert sl.inst.card.card_type == CardType.LEGEND, "non-Legend card in the Legends area"
            assert all(u.is_legend == (u.inst.card.card_type == CardType.LEGEND) for u in ps.field)
            assert not any(c.card.card_type == CardType.LEGEND for c in ps.deck + ps.hand), "Legend in hidden deck/hand"
        dice = Counter()                                               # Gigs
        gig_uids = set()
        for ps in self.players:
            for x in ps.gigs:
                assert x.uid not in gig_uids, f"duplicate Gig uid {x.uid}"
                gig_uids.add(x.uid)
                assert x.sides in DICE and 1 <= x.value <= x.sides, f"bad Gig d{x.sides}={x.value}"
                dice[x.sides] += 1
            assert len(set(ps.fixer)) == len(ps.fixer), "duplicate die in fixer"
            for sd in ps.fixer:
                dice[sd] += 1
        assert all(dice[d] == 2 for d in DICE) and sum(dice.values()) == 12, f"dice not conserved: {dict(dice)}"
        limbo = {c.uid for ps in self.players for c in ps.limbo}          # Programs mid-resolution
        on_stack = {r.src.uid for r in self.stack if r.src is not None}
        assert limbo == on_stack, f"limbo {limbo} != programs on the stack {on_stack}"
        if self.phase == Phase.CHOICE:
            assert self.decision is not None, "CHOICE without a decision"
            assert self.stack or self.pending, "decision with nothing resolving"
        elif self.phase != Phase.ENDED:
            assert not self.stack and not self.todo and not self.pending, "settled state with work left over"
        settled = self.phase not in (Phase.ENDED, Phase.CHOICE) and not self.stack and not self.pending
        if self.attack is not None and settled:      # (while triggers from a defeat resolve, the attack is closed afterwards)
            assert any(u is self.attack.attacker for u in self.players[self.turn_player].field) or self.attack.done, \
                "attacker left the field mid-attack"
