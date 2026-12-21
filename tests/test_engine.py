import random
from pathlib import Path

import pytest

from ctcg.agents.basic import RandomAgent
from ctcg.cards import Card, CardType, Colour, load_cards
from ctcg.cards.deckgen import random_deck
from ctcg.engine import (Attack, Block, Call, EndReact, FieldUnit, Game, Gig, IllegalAction, Mulligan,
                         Pass, Payment, Phase, Play, PlayLegend, RollGig, Sell, StealGig, Target)
from ctcg.sim.runner import play_game, run_many

DATA = Path(__file__).resolve().parents[1] / "data"


@pytest.fixture(scope="module")
def db():
    return load_cards(DATA)


def mk(name, ctype=CardType.UNIT, cost=1, power=1, keywords=(), sell_tag=None, eddie_symbol=True):
    return Card(card_id=name.lower(), full_name=name, name=name, subtitle="", card_type=ctype,
                image_id="", image_file="", cost=cost, ram_value=1, ram_colour=Colour.RED,
                power=power, traits=(), keywords=tuple(keywords), rules_text="",
                sell_tag=(ctype in (CardType.GEAR, CardType.PROGRAM)) if sell_tag is None else sell_tag,
                eddie_symbol=eddie_symbol)


def fresh(db, seed=3, first=0):
    rng = random.Random(seed)
    g = Game.new(db, random_deck(db, rng), random_deck(db, rng), seed=seed, first=first)
    g.step(Mulligan(False))
    g.step(Mulligan(False))
    return g


def to_main(g):
    """Skip rollin choice and clear boards so tests can place pieces freely."""
    if g.phase == Phase.ROLLIN:
        g.step(RollGig(4))
    assert g.phase == Phase.MAIN
    return g


def end_react(g):
    """The defender may Call a Legend during the React Step, so they must explicitly end it."""
    while g.phase == Phase.REACT:
        g.step(EndReact())


def put_unit(g, p, card, lag=False, spent=False):
    fu = FieldUnit(g._inst(card, p), spent=spent, lag=lag)
    g.players[p].field.append(fu)
    g._initial_counts[p] += 1
    return fu


def test_setup(db):
    rng = random.Random(1)
    g = Game.new(db, random_deck(db, rng), random_deck(db, rng), seed=1, first=0)
    assert [len(p.hand) for p in g.players] == [6, 6]
    assert [s.spent for s in g.players[0].legends] == [True, True, False]
    assert [s.spent for s in g.players[1].legends] == [False] * 3
    assert g.players[0].fixer == [4, 6, 8, 10, 12, 20]
    assert g.phase == Phase.MULLIGAN and g.active == 0
    g.step(Mulligan(True))
    assert g.players[0].mulligan_used and len(g.players[0].hand) == 6 and g.active == 1
    g.step(Mulligan(False))
    # first turn: first player drew 1 and must choose a die (d20 not allowed yet)
    assert g.phase == Phase.ROLLIN and len(g.players[0].hand) == 7
    assert {a.sides for a in g.legal_actions()} == {4, 6, 8, 10, 12}
    # first player's two starting-spent Legends did not ready
    assert [s.spent for s in g.players[0].legends] == [True, True, False]


def test_illegal_action_rejected(db):
    g = fresh(db)
    with pytest.raises(IllegalAction):
        g.step(Pass())


def test_sell_rules(db):
    g = to_main(fresh(db))
    ps = g.players[0]
    ps.hand = [g._inst(mk("U", CardType.UNIT), 0), g._inst(mk("G", CardType.GEAR), 0),
               g._inst(mk("P", CardType.PROGRAM), 0)]
    sells = [a for a in g.legal_actions() if isinstance(a, Sell)]
    assert {ps.hand[a.hand_index].card.full_name for a in sells} == {"G", "P"}   # Units are not sellable
    g.step(sells[0])
    assert len(ps.eddies) == 1 and not ps.eddies[0].spent
    assert not [a for a in g.legal_actions() if isinstance(a, Sell)]              # once per turn


def test_payment_with_legends_and_eddies(db):
    g = to_main(fresh(db))                        # first player: legends [spent, spent, ready]
    ps = g.players[0]
    ps.hand = [g._inst(mk("U", cost=2), 0)]
    assert g.payments(0, 2) == []                 # only 1 ready Legend, no Eddies
    assert g.payments(0, 1) == [Payment(0, (2,))] # face-down ready Legend can pay 1
    from ctcg.engine import EddieSlot
    ps.eddies.append(EddieSlot(g._inst(mk("E"), 0)))
    g._initial_counts[0] += 1
    pay = g.payments(0, 2)[0]
    assert pay == Payment(1, (2,))
    g.step(Play(0, pay))
    assert ps.field[0].lag and ps.legends[2].spent and ps.eddies[0].spent


def test_lag_and_adrenaline(db):
    g = to_main(fresh(db))
    put_unit(g, 0, mk("Slow"), lag=True)
    put_unit(g, 0, mk("Fast", keywords=["Adrenaline"]), lag=True)
    put_unit(g, 1, mk("Target"), spent=True)
    atk = [a for a in g.legal_actions() if isinstance(a, Attack)]
    assert {a.unit for a in atk} == {1}           # only the Adrenaline unit
    g.step(Pass())                                # end of turn removes Lag from all Units
    assert not any(u.lag for p in g.players for u in p.field)


@pytest.mark.parametrize("power,expected", [(0, 0), (1, 1), (9, 1), (10, 2), (19, 2), (20, 3)])
def test_steal_count(db, power, expected):
    g = to_main(fresh(db))
    g.players[1].gigs = [Gig(6, i + 1, 1000 + i) for i in range(5)]
    g.players[1].fixer = [4, 6, 8, 10, 12, 20][:1]          # keep dice total at 12
    g.players[0].gigs = []
    g.players[0].fixer = [20] * 0
    # dice bookkeeping: 5 + 1 + 0 + 0 isn't 12 -> not calling invariants here
    put_unit(g, 0, mk("Big", power=power))
    g.step(Attack(0, Target("gigs")))
    end_react(g)
    if expected in (0,):
        assert len(g.players[1].gigs) == 5 and g.phase == Phase.MAIN
    else:
        if expected < 5:
            assert g.phase == Phase.STEAL                     # attacker chooses which Gigs
            for i in range(expected):              # picks index into the defending Gig area
                g.step(StealGig(i))
        assert len(g.players[0].gigs) == expected and len(g.players[1].gigs) == 5 - expected
        assert g.phase == Phase.MAIN


def test_fight_outcomes(db):
    g = to_main(fresh(db))
    a = put_unit(g, 0, mk("A", power=5))
    d = put_unit(g, 1, mk("D", power=5), spent=True)
    g.step(Attack(0, Target("rival_unit", 0)))
    end_react(g)
    assert not g.players[0].field and not g.players[1].field          # equal power: both defeated
    assert len(g.players[0].trash) >= 1 and len(g.players[1].trash) >= 1


def test_zero_power_cannot_defeat(db):
    g = to_main(fresh(db))
    put_unit(g, 0, mk("A", power=0))
    put_unit(g, 1, mk("D", power=4), spent=True)
    g.step(Attack(0, Target("rival_unit", 0)))
    end_react(g)
    assert len(g.players[0].field) == 0 and len(g.players[1].field) == 1   # D wins; A (power 0) cannot defeat D


def test_blocker_redirects_attack(db):
    g = to_main(fresh(db))
    put_unit(g, 0, mk("A", power=3))
    put_unit(g, 1, mk("Blk", power=1, keywords=["Blocker"]))          # ready Blocker
    g.players[1].gigs = [Gig(6, 3)]
    g.players[1].fixer = []
    g.step(Attack(0, Target("gigs")))
    assert g.phase == Phase.REACT and g.active == 1
    assert Block(0) in g.legal_actions()
    g.step(Block(0))
    end_react(g)
    # the Blocker is now the defending Unit and is spent; defender has nothing else to do, fight resolves
    assert len(g.players[1].gigs) == 1                                  # no Gig stolen
    assert not g.players[1].field                                       # blocker (power 1) lost to power 3


def test_go_solo_legend_removed_when_defeated(db):
    g = to_main(fresh(db))
    ps = g.players[0]
    go = next(s for s in ps.legends if "Go Solo" in s.inst.card.keywords) if any(
        "Go Solo" in s.inst.card.keywords for s in ps.legends) else None
    legend = mk("Lg", CardType.LEGEND, cost=0, power=3, keywords=["Go Solo"])
    slot = type(ps.legends[0])(g._inst(legend, 0), face_up=True)
    ps.legends.append(slot)
    g._initial_counts[0] += 1
    idx = len(ps.legends) - 1
    pays = g.payments(0, 1, exclude_slot=idx)
    g.step(PlayLegend(idx, Payment()))
    fu = ps.field[-1]
    assert fu.is_legend and fu.attack_override and not fu.spent
    put_unit(g, 1, mk("Big", power=9), spent=True)
    g.step(Attack(len(ps.field) - 1, Target("rival_unit", 0)))
    end_react(g)
    assert not any(u.is_legend for u in ps.field)
    assert any(i.card.card_type == CardType.LEGEND for i in ps.removed)   # removed from the game, not trashed
    assert not any(i.card.card_type == CardType.LEGEND for i in ps.trash)


def test_deck_out_loses(db):
    g = to_main(fresh(db))
    g.players[1].deck = []
    g._initial_counts[1] = g.players[1].card_count()
    g.step(Pass())
    assert g.done and g.winner == 0 and g.result == "deck_out"


def test_overtime_after_seven_turns_each(db):
    g = to_main(fresh(db, seed=5))
    turns = 0
    while not g.overtime and not g.done:
        if g.phase == Phase.ROLLIN:
            g.step(g.legal_actions()[0])
        else:
            g.step(Pass())
        turns += 1
        assert turns < 100
    assert g.overtime and g.turn_number == 15      # turn 14 (P1's 7th) ended with both having begun empty; turn 15 starts in overtime


def test_determinism_and_clone(db):
    def run(seed):
        rng = random.Random(seed)
        g = Game.new(db, random_deck(db, rng), random_deck(db, rng), seed=seed)
        play_game(g, [RandomAgent(1), RandomAgent(2)])
        return g.winner, g.turn_number, g.result
    assert run(11) == run(11)
    rng = random.Random(2)
    g = Game.new(db, random_deck(db, rng), random_deck(db, rng), seed=2)
    c = g.clone()
    g.step(Mulligan(True))
    assert not c.players[0].mulligan_used and g.players[g.first].mulligan_used


def test_random_games_terminate_and_conserve_cards(db):
    stats = run_many(db, random_deck, lambda i: RandomAgent(i), 100, seed=7, check=True)
    assert stats["games"] == 100


def test_flathead_is_the_only_sellable_unit(db):
    g = to_main(fresh(db))
    ps = g.players[0]
    ps.hand = [g._inst(db.get("MT0D12 Flathead"), 0)]
    sells = [a for a in g.legal_actions() if isinstance(a, Sell)]
    assert len(sells) == 1
    g.step(sells[0])
    assert len(ps.eddies) == 1 and not ps.hand
    g2 = to_main(fresh(db))
    unit_no_tag = next(c for c in db.of_type(CardType.UNIT) if not c.sell_tag)
    g2.players[0].hand = [g2._inst(unit_no_tag, 0)]
    assert not [a for a in g2.legal_actions() if isinstance(a, Sell)]


def test_legends_can_be_spent_for_eddies_face_up_or_down_but_never_sold(db):
    g = to_main(fresh(db))
    ps = g.players[0]
    for s in ps.legends:
        s.spent = False
    ps.eddies = []
    assert all(not c.sell_tag for c in db.legends)           # not sellable...
    assert g.payments(0, 3) == [Payment(0, (0, 1, 2))]       # ...but all three can pay face-down
    ps.legends[0].face_up = True
    assert g.payments(0, 3) == [Payment(0, (1, 2, 0))]       # and face-up too (face-down ones are used first)


def test_a_sold_card_becomes_a_ready_eddie_that_can_be_spent(db):
    g = to_main(fresh(db))
    ps = g.players[0]
    ps.eddies = []
    for s in ps.legends:
        s.spent = True                                         # nothing else to pay with
    ps.hand = [g._inst(db.get("MT0D12 Flathead"), 0), g._inst(mk("Cheap", cost=1), 0)]
    g.step([a for a in g.legal_actions() if isinstance(a, Sell)][0])
    assert len(ps.eddies) == 1 and not ps.eddies[0].spent       # face-down and ready in the Eddies area
    pay = [a for a in g.legal_actions() if isinstance(a, Play)][0]
    assert pay.pay.eddies == 1
    g.step(pay)
    assert ps.eddies[0].spent and ps.field                      # spent as an Eddie to play the Unit
    assert not [a for a in g.legal_actions() if isinstance(a, Sell)]   # Sell for Turn is once per turn


def test_game_can_end_in_the_middle_of_an_effect(db):
    from helpers import table, play
    g = table()
    g.players[0].deck = g.players[0].deck[:1]               # only one card left to draw
    g._initial_counts[0] = g.players[0].card_count()
    play(g, "Delamain - Rideshare AI")                      # PLAY: draw 2 -> the second draw loses the game
    assert g.done and g.winner == 1 and g.result == "deck_out"
    assert not g.stack and not g.pending


def test_a_program_caught_by_the_end_of_the_game_goes_to_the_trash_not_limbo(db):
    from helpers import table, play, gig
    g = table()
    g.players[0].deck = []
    gig(g, 0, 6, 3); gig(g, 0, 8, 5)
    play(g, "Afterparty at Lizzie's", 0)                    # its "draw 1" empties the deck and loses the game
    assert g.done and g.winner == 1 and g.result == "deck_out"
    assert not any(p.limbo for p in g.players)
    assert any(i.card.full_name == "Afterparty at Lizzie's" for i in g.players[0].trash)
