import random
from pathlib import Path

from ctcg.cards import Card, CardType, Colour, load_cards
from ctcg.cards.deckgen import random_deck
from ctcg.engine import (Activate, Call, Choose, EddieSlot, EndReact, FieldUnit, Game, Gig, Mulligan, Phase, Play, RollGig)

DATA = Path(__file__).resolve().parents[1] / "data"
_DB = None


def get_db():
    global _DB
    if _DB is None:
        _DB = load_cards(DATA)
    return _DB


def mk(name, ctype=CardType.UNIT, cost=1, power=1, keywords=(), traits=(), sell_tag=None, colour=Colour.RED,
       eddie_symbol=True):
    """Synthetic test card. `eddie_symbol` defaults True so cards stand in for spendable Eddie
    resources (sold into the Eddies area / Legends) exactly as before; pass False to model a
    card without the symbol."""
    return Card(card_id=name.lower(), full_name=name, name=name, subtitle="", card_type=ctype,
                image_id="", image_file="", cost=cost, ram_value=1, ram_colour=colour,
                power=power, traits=tuple(traits), keywords=tuple(keywords), rules_text="",
                sell_tag=(ctype in (CardType.GEAR, CardType.PROGRAM)) if sell_tag is None else sell_tag,
                eddie_symbol=eddie_symbol)


def table(seed=3, first=0):
    """A game in player 0's Main phase with empty boards/hands/Gig areas and 10 ready Eddies each."""
    db = get_db()
    rng = random.Random(seed)
    g = Game.new(db, random_deck(db, rng), random_deck(db, rng), seed=seed, first=first)
    g.step(Mulligan(False))
    g.step(Mulligan(False))
    if g.phase == Phase.ROLLIN:
        g.step(RollGig(4))
    for p in (0, 1):
        ps = g.players[p]
        ps.hand, ps.gigs, ps.fixer = [], [], []
        ps.eddies = [EddieSlot(g._inst(mk("Eddie"), p)) for _ in range(10)]
    return g


def gig(g, p, sides, value):
    g._uid += 1
    x = Gig(sides, value, g._uid)
    g.players[p].gigs.append(x)
    return x


def unit(g, p, name="U", power=1, lag=False, spent=False, cost=1, keywords=(), traits=(), gear=()):
    fu = FieldUnit(g._inst(mk(name, power=power, cost=cost, keywords=keywords, traits=traits), p),
                   spent=spent, lag=lag)
    for i, gp in enumerate(gear):
        fu.gear.append(g._inst(mk(f"Gear{i}", CardType.GEAR, power=gp), p))
    g.players[p].field.append(fu)
    return fu


def stack_deck(g, p, cards):
    g.players[p].deck[:0] = [g._inst(c, p) for c in cards]


def play(g, name, *answers, player=None):
    """Put a real card in hand, play it, and answer any decisions (label substring, index or tuple)."""
    p = g.active if player is None else player
    inst = g._inst(get_db().get(name), p)
    g.players[p].hand.insert(0, inst)
    acts = [a for a in g.legal_actions() if isinstance(a, Play) and a.hand_index == 0]
    assert acts, f"{name} not playable (cost {g.cost_of(p, inst)})"
    g.step(acts[0])
    answer(g, *answers)
    return inst


def answer(g, *answers):
    answers = list(answers)
    while g.phase == Phase.CHOICE:
        d = g.decision
        spec = answers.pop(0) if answers else 0
        specs = spec if isinstance(spec, tuple) else (spec,)
        idx = []
        for s in specs:
            if isinstance(s, str):
                idx.append(next(i for i, l in enumerate(d.labels) if s in str(l)))
            elif s is not None:
                idx.append(s)
        while len(idx) < d.lo:
            idx.append(next(i for i in range(len(d.options)) if i not in idx))
        g.step(Choose(tuple(idx)))
    assert not answers, f"unused answers {answers}"


def end_react(g):
    while g.phase == Phase.REACT:
        g.step(EndReact())


def real(g, p, name, lag=False, spent=False, gear=()):
    """A real card from the database placed on p's field."""
    fu = FieldUnit(g._inst(get_db().get(name), p), spent=spent, lag=lag,
                   entered_turn=g.turn_number if lag else 0)
    for gname in gear:
        fu.gear.append(g._inst(get_db().get(gname), p))
    g.players[p].field.append(fu)
    return fu


def give(g, p, name):
    inst = g._inst(get_db().get(name), p)
    g.players[p].hand.append(inst)
    return inst


def legend(g, p, name, face_up=True, spent=False, replace=False):
    from ctcg.engine import LegendSlot
    s = LegendSlot(g._inst(get_db().get(name), p), face_up=face_up, spent=spent)
    if replace:
        g.players[p].legends = []
    g.players[p].legends.append(s)
    return s


def rival_turn(g):
    """End the current turn and get to the rival's Main phase (they choose the first die automatically)."""
    from ctcg.engine import Pass
    g.step(Pass())
    while g.phase == Phase.ROLLIN:
        g.step(g.legal_actions()[0])
    assert g.phase == Phase.MAIN
    for p in (0, 1):                       # keep plenty of Eddies after the Ready step
        g.players[p].eddies += [EddieSlot(g._inst(mk("Eddie"), p)) for _ in range(5)]


class FixedRng:
    """Deterministic stand-in for the game's RNG: randint pops scripted values."""
    def __init__(self, values):
        self.values = list(values)

    def randint(self, a, b):
        return self.values.pop(0) if self.values else a

    def randrange(self, n):
        return 0

    def shuffle(self, x):
        pass


def activate(g, source, index=None):
    """Step the first legal Activate for this card (Unit/Legend/Gear instance or slot); index picks a specific one."""
    uid = getattr(source, "inst", source).uid
    acts = [a for a in g.legal_actions() if isinstance(a, Activate) and a.source == uid
            and (index is None or a.index == index)]
    assert acts, "activation not legal"
    g.step(acts[0])


def call_legend(g, slot_index=0):
    acts = [a for a in g.legal_actions() if isinstance(a, Call) and a.slot == slot_index]
    assert acts
    g.step(acts[0])
