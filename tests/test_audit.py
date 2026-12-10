"""Regression tests for defects and checks found in the technical audit (see docs/AUDIT.md)."""
import pytest

from ctcg.cards import CardType
from ctcg.engine import Attack, Phase, StealGig, Target
from ctcg.engine.fx import add_mod
from helpers import answer, end_react, get_db, gig, legend, mk, play, real, rival_turn, stack_deck, table, unit


# ----------------------------------------------------- one theft process for every theft
def test_appetite_for_destruction_steal_can_be_prevented_by_alt_cunningham():
    g = table()
    unit(g, 0, "Big", power=5)
    unit(g, 1, "Small", power=2, spent=True)
    real(g, 1, "Alt Cunningham - Mother of Daemons")
    gig(g, 1, 6, 4); gig(g, 1, 6, 2)
    g.players[1].hand = [g._inst(mk("Four", cost=4), 1)]
    play(g, "Appetite for Destruction")
    g.step(Attack(0, Target("rival_unit", 0)))
    end_react(g)
    answer(g, "d6=4", "Four")                 # choose the Gig to steal; the Rival discards to prevent that theft
    assert not g.players[0].gigs and len(g.players[1].gigs) == 2 and not g.players[1].hand


def test_appetite_for_destruction_steal_triggers_steal_abilities():
    g = table()
    real(g, 0, "6th Street Recruits")
    unit(g, 0, "Big", power=5)
    unit(g, 1, "Small", power=2, spent=True)
    gig(g, 1, 6, 4); gig(g, 1, 6, 2)
    play(g, "Appetite for Destruction")
    g.step(Attack(1, Target("rival_unit", 0)))
    end_react(g)
    from ctcg.engine import Choose
    d = g.decision                                      # which Gig to steal
    g.step(Choose((next(i for i, l in enumerate(d.labels) if "d6=4" in l),)))
    assert g.phase == Phase.CHOICE and any("->" in str(l) for l in g.decision.labels)   # 6th Street Recruits fired
    answer(g, 0)
    assert len(g.players[0].gigs) == 1 and g.players[0].gigs[0].value > 4


def test_gorilla_arms_bonus_steal_can_be_prevented_and_the_first_steal_still_counts():
    g = table()
    real(g, 1, "Alt Cunningham - Mother of Daemons")
    u = unit(g, 0, "Thief", power=10, gear=[])
    from ctcg.engine.abilities import ABILITIES
    u.gear.append(g._inst(get_db().get("Gorilla Arms"), 0))
    for v in (2, 4, 5):
        gig(g, 1, 6, v)
    g.players[1].hand = [g._inst(mk("Five", cost=5), 1)]
    g.step(Attack(0, Target("gigs")))
    end_react(g)
    g.step(StealGig(0)); g.step(StealGig(1))         # takes values 2 and 4; the bonus steal targets the 5
    answer(g, 0, "Five")      # Rival orders its two "would steal" effects, then prevents the theft of the 5 with Alt
    assert sorted(x.value for x in g.players[0].gigs) == [2, 4] and [x.value for x in g.players[1].gigs] == [5]


def test_effect_thefts_respect_chrome_fang_style_restrictions():
    g = table()
    u = unit(g, 0, "Thief", power=3)
    u.gear.append(g._inst(get_db().get("Gorilla Arms"), 0))
    for v in (2, 8, 9):
        gig(g, 1, 10, v)
    add_mod(g, kind="steal_cap_unit", owner=1)       # rival Units can't steal friendly Gigs worth more than their power
    power = g.unit_power(u)
    assert 2 < power < 8
    g.step(Attack(0, Target("gigs")))
    end_react(g)
    assert [x.value for x in g.players[0].gigs] == [2]               # only the cheap Gig was stealable
    assert sorted(x.value for x in g.players[1].gigs) == [8, 9]      # the bonus steal could not take the others


def test_swaps_are_not_thefts_and_trigger_no_steal_abilities():
    g = table()
    real(g, 0, "6th Street Recruits")
    a = gig(g, 0, 6, 2); b = gig(g, 1, 8, 7)
    play(g, "MaxTac AV")
    assert b in g.players[0].gigs and g.phase == Phase.MAIN          # rule 6.7.2: no steal triggers fired


# -------------------------------------------------------------------------- invariants
def healthy():
    """A real game in its first Main phase (nothing wiped), which must satisfy every invariant."""
    import random
    from ctcg.cards.deckgen import random_deck
    from ctcg.engine import Game, Mulligan, RollGig
    db = get_db()
    rng = random.Random(8)
    g = Game.new(db, random_deck(db, rng, 40, 7), random_deck(db, rng, 40, 7), seed=8, first=0)
    g.step(Mulligan(False)); g.step(Mulligan(False))
    if g.phase == Phase.ROLLIN:
        g.step(RollGig(4))
    g.check_invariants()
    return g


def corrupt_game():
    return healthy()


def test_invariants_detect_a_card_in_two_places():
    g = corrupt_game()
    g.players[0].hand.append(g.players[0].hand[0]); g._initial_counts[0] += 1
    with pytest.raises(AssertionError, match="two places"):
        g.check_invariants()


def test_invariants_detect_a_missing_or_extra_card():
    g = corrupt_game()
    g.players[0].hand.pop()
    with pytest.raises(AssertionError, match="cards, expected"):
        g.check_invariants()


def test_invariants_detect_a_card_in_the_wrong_players_zone():
    g = corrupt_game()
    inst = g.players[0].hand.pop()
    g.players[1].hand.append(inst); g._initial_counts[0] -= 1; g._initial_counts[1] += 1
    with pytest.raises(AssertionError, match="owned by"):
        g.check_invariants()


def test_invariants_detect_gear_attached_wrongly():
    g = corrupt_game()
    u = unit(g, 0, "U"); g._initial_counts[0] += 1
    u.gear.append(g._inst(mk("NotGear", CardType.UNIT), 0)); g._initial_counts[0] += 1
    with pytest.raises(AssertionError, match="non-Gear"):
        g.check_invariants()
    g = corrupt_game()
    g.players[0].legends[0].gear.append(g._inst(mk("G", CardType.GEAR), 0)); g._initial_counts[0] += 1
    with pytest.raises(AssertionError, match="face-down Legend"):
        g.check_invariants()


def test_invariants_detect_duplicate_gigs_and_lost_dice():
    g = corrupt_game()
    g.players[0].fixer.append(4)                                  # a second d4 appears out of nowhere
    with pytest.raises(AssertionError, match="dice"):
        g.check_invariants()
    g = corrupt_game()
    g.players[1].gigs.append(type(g.players[0].gigs[0])(6, 3, g.players[0].gigs[0].uid))   # same Gig uid twice
    with pytest.raises(AssertionError):
        g.check_invariants()


def test_invariants_detect_a_program_stuck_in_limbo():
    g = corrupt_game()
    inst = g.players[0].hand.pop()
    g.players[0].limbo.append(inst)
    with pytest.raises(AssertionError, match="limbo"):
        g.check_invariants()


# ------------------------------------------------------------------ payment enumeration
def test_known_face_down_legends_are_distinct_payment_choices():
    from ctcg.engine import Payment
    g = table()
    ps = g.players[0]
    ps.eddies = []
    for s in ps.legends:
        s.spent = False
    ps.legends[1].known = True                       # the owner has looked at the middle Legend
    assert g.payments(0, 1) == [Payment(0, (0,))]    # default: spend an unknown one, keep the known Legend ready
    assert g.payments(0, 2) == [Payment(0, (0, 2))]
    g.payment_mode = "full"
    options = g.payments(0, 1)
    assert Payment(0, (0,)) in options and Payment(0, (1,)) in options and len(options) == 2
    assert {tuple(sorted(o.legends)) for o in g.payments(0, 2)} == {(0, 1), (0, 2)}   # unknown ones left-most first


def test_full_payment_mode_offers_every_distinct_combination():
    from ctcg.engine import Payment
    g = table()
    ps = g.players[0]
    for s in ps.legends:
        s.spent = False
    ps.legends[1].known = True
    g.payment_mode = "full"
    for e in ps.eddies[2:]:
        e.spent = True                                # 2 ready Eddies
    combos = g.payments(0, 2)
    kinds = {(p.eddies, tuple(p.legends)) for p in combos}
    assert (2, ()) in kinds and (1, (0,)) in kinds and (1, (1,)) in kinds and (0, (0, 2)) in kinds
    assert (0, (0, 1)) in kinds and (0, (1, 2)) not in kinds     # unknown Legends are used left-most first
    assert len(kinds) == len(combos)                              # no duplicates


# ============================================================ rulings received from the project owner
def test_ruling_1_every_legend_can_be_spent_but_only_from_the_legends_area():
    from ctcg.engine import FieldUnit, Payment
    g = table()
    ps = g.players[0]
    ps.eddies = []
    legend_cards = get_db().legends
    assert not any(c.sell_tag for c in legend_cards)                  # the CSV Sell Tag does not decide spendability
    for s in ps.legends:
        s.spent = False
        s.face_up = True                                              # face-up Legends in the Legends area can pay
    assert g.payments(0, 3) == [Payment(0, (0, 1, 2))]
    # a Legend that is on the field as a Unit is no longer in the Legends area and can never pay
    played = ps.legends.pop(0)
    ps.field.append(FieldUnit(played.inst, lag=False))
    assert g.payments(0, 3) == []                                     # only two Legends remain in the area
    assert g.payments(0, 2) == [Payment(0, (0, 1))]


def test_ruling_2_gorilla_arms_bonus_steal_is_made_by_whatever_it_is_equipped_to():
    g = table()
    legend(g, 0, "Rogue Amendiares - Preem Solo", replace=True)       # "when a friendly Legend steals a Gig"
    lg = FieldUnit_legend(g, 10)
    lg.gear.append(g._inst(get_db().get("Gorilla Arms"), 0))
    for v in (2, 4, 5):
        gig(g, 1, 6, v)
    g.players[1].hand = [g._inst(mk("Held"), 1)]
    from ctcg.engine import StealGig
    g.step(Attack(0, Target("gigs")))
    end_react(g)
    g.step(StealGig(0)); g.step(StealGig(1))                          # values 2 and 4, then the bonus steal takes the 5
    answer(g)
    assert sorted(x.value for x in g.players[0].gigs) == [2, 4, 5]
    assert len(g.players[0].hand) == 2                                # even values 2 and 4: draw 1 each (Legend steals)
    assert not g.players[1].hand                                      # the 5 is odd: the Rival discards, so the bonus steal also counted


def FieldUnit_legend(g, power):
    from ctcg.engine import FieldUnit
    fu = FieldUnit(g._inst(mk("L", CardType.LEGEND, power=power), 0), lag=False)
    g.players[0].field.append(fu)
    return fu


def test_ruling_3_steals_fewer_applies_to_effect_steals_as_well_as_attacks():
    g = table()
    u = unit(g, 0, "Thief", power=10)
    u.gear.append(g._inst(get_db().get("Gorilla Arms"), 0))
    for v in (2, 4, 5):
        gig(g, 1, 6, v)
    add_mod(g, kind="steal_less", owner=1, uid=u.inst.uid, amount=1)      # Take Control on this Unit
    from ctcg.engine import StealGig
    g.step(Attack(0, Target("gigs")))                                      # power 10 would steal 2; one fewer = 1
    end_react(g)
    g.step(StealGig(0))
    assert len(g.players[0].gigs) == 1 and len(g.players[1].gigs) == 2     # and Gorilla Arms' bonus steal (1 - 1) = 0
    assert g.phase == Phase.MAIN
    # the same reduction applies to Appetite for Destruction's steal
    g = table()
    u = unit(g, 0, "Big", power=5)
    unit(g, 1, "Small", power=2, spent=True)
    gig(g, 1, 6, 4); gig(g, 1, 6, 2)
    add_mod(g, kind="steal_less", owner=1, uid=u.inst.uid, amount=1)
    play(g, "Appetite for Destruction")
    g.step(Attack(0, Target("rival_unit", 0)))
    end_react(g)
    assert not g.players[0].gigs and len(g.players[1].gigs) == 2


def test_ruling_4_a_legend_can_be_spent_to_pay_for_its_own_call():
    from ctcg.engine import Call, Payment
    g = table()
    ps = g.players[0]
    ps.eddies = []
    for k, s in enumerate(ps.legends):
        s.spent = k != 1                                                   # only the middle Legend is ready
    acts = [a for a in g.legal_actions() if isinstance(a, Call) and a.slot == 1]
    assert Call(1, Payment(0, (1,))) in acts
    g.step(Call(1, Payment(0, (1,))))
    assert ps.legends[1].face_up and ps.legends[1].spent and ps.called


def test_ruling_5_call_is_once_per_player_per_turn_including_in_reaction_on_the_rivals_turn():
    from ctcg.engine import Call, Payment
    g = table()
    gig(g, 0, 6, 3)
    g.step([a for a in g.legal_actions() if isinstance(a, Call)][0])      # my Call during my turn
    assert not [a for a in g.legal_actions() if isinstance(a, Call)]       # no second Call this turn
    play(g, "Tyger's Whisper")                                            # an effect that Calls: still limited
    assert sum(s.face_up for s in g.players[0].legends) == 1
    rival_turn(g)
    unit(g, 1, "Att", power=1)
    g.step(Attack(0, Target("gigs")))                                      # the rival attacks me
    assert g.phase == Phase.REACT and g.active == 0
    calls = [a for a in g.legal_actions() if isinstance(a, Call)]
    assert calls                                                           # I may Call in response, like a Blocker or Quick effect
    g.step(calls[0])
    assert not [a for a in g.legal_actions() if isinstance(a, Call)]       # but only once


def test_ruling_6_eddies_created_by_an_effect_are_not_revealed_but_sold_cards_are():
    from ctcg.agents.common import _rival_seen
    from ctcg.engine import Sell
    g = table()
    g.players[0].eddies = []
    g.players[0].hand = [g._inst(mk("FromHand", CardType.PROGRAM), 0)]
    g.step([a for a in g.legal_actions() if isinstance(a, Sell)][0])
    assert g.players[0].eddies[0].revealed
    from ctcg.engine import EddieSlot
    g.players[0].eddies += [EddieSlot(g._inst(mk("Pay"), 0)) for _ in range(6)]      # enough to pay for Bootleg
    stack_deck(g, 0, [mk("FromDeck")])
    play(g, "Bootleg Black Sapphire Show")                                 # "sell the top card of your deck"
    effect_sold = [e for e in g.players[0].eddies if e.inst.card.full_name == "FromDeck"]
    assert effect_sold and not effect_sold[0].revealed
    seen = _rival_seen(g, g.players[0])
    assert seen["FromHand"] == 1 and seen["FromDeck"] == 0                 # an observer only knows the revealed one


def test_an_attacker_defeated_in_reaction_is_handled_and_the_attack_ends_cleanly():
    """Found by the invariant fuzz: Overwatch defeats the attacker during the React Step while a defeat trigger resolves."""
    from ctcg.engine import Activate, Phase
    g = table()
    atk_owner = 0
    mine = real(g, 0, "Emergency Atlus", gear=["Riot Shield"])
    gig(g, 1, 6, 3)
    g.step(Attack(0, Target("gigs")))
    assert g.phase == Phase.REACT and g.active == 1
    host = real(g, 1, "Corpo Security")
    host.gear.append(g._inst(get_db().get("Overwatch - Panam's Gift"), 1))
    g.players[1].hand = [g._inst(mk("Pitch", cost=5), 1)]
    acts = [a for a in g.legal_actions() if isinstance(a, Activate)]
    assert acts
    g.step(acts[0])                                   # discard the card, defeat the spent attacker
    answer(g)
    assert mine not in g.players[0].field and g.attack is None and g.phase == Phase.MAIN
