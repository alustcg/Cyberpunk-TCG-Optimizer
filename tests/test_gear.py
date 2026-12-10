import pytest

from ctcg.cards import CardType
from ctcg.engine import Activate, Attack, Block, LegendSlot, Pass, Phase, Play, StealGig, Target
from ctcg.engine.abilities import ABILITIES, KEYWORD_GRANTS, CARD_COST
from helpers import answer, end_react, get_db, gig, mk, play, stack_deck, table, unit


def add_gear(g, host, name, owner=0):
    gi = g._inst(get_db().get(name), owner)
    host.gear.append(gi)
    return gi


def test_every_gear_card_is_covered():
    names = {c.full_name for c in get_db().of_type(CardType.GEAR)}
    covered = set(ABILITIES) | set(KEYWORD_GRANTS) | set(CARD_COST) | {"Mantis Blades"}
    assert names <= covered


def test_gear_power_adds_to_unit():
    g = table()
    u = unit(g, 0, "U", power=2)
    add_gear(g, u, "Mantis Blades")
    assert g.unit_power(u) == 4


def test_adrenaline_converter_only_when_rival_has_two_more_gigs():
    g = table()
    u = unit(g, 0, "U", lag=True)
    add_gear(g, u, "Adrenaline Converter")
    for v in (2, 3, 4):
        gig(g, 1, 6, v)
    gig(g, 0, 6, 1); gig(g, 0, 6, 2)                       # 3 vs 2: only 1 more
    assert not [a for a in g.legal_actions() if isinstance(a, Attack)]
    g.players[0].gigs.pop()                                # 3 vs 1: exactly 2 more -> Adrenaline
    assert [a for a in g.legal_actions() if isinstance(a, Attack)]


def _arasaka_legend(g, face_down=True):
    return LegendSlot(g._inst(mk("Corp", CardType.LEGEND, cost=None, power=0, traits=["Arasaka"]), 0))


def test_radioport_looks_then_calls_arasaka_legend_for_free():
    g = table()
    u = unit(g, 0, "U", power=1)
    add_gear(g, u, "Arasaka Emergency Radioport")
    g.players[0].legends = [_arasaka_legend(g)]
    g._initial_counts[0] = g.players[0].card_count() + 0
    gig(g, 1, 6, 3)
    ready = sum(not e.spent for e in g.players[0].eddies)
    g.step(Attack(0, Target("gigs")))
    assert g.phase == Phase.CHOICE
    answer(g, 0, "Call it")
    s = g.players[0].legends[0]
    assert s.known and s.face_up and g.players[0].called
    assert sum(not e.spent for e in g.players[0].eddies) == ready          # free


def test_radioport_non_matching_legend_is_only_looked_at():
    g = table()
    u = unit(g, 0, "U")
    add_gear(g, u, "Arasaka Emergency Radioport")
    g.players[0].legends = [LegendSlot(g._inst(mk("Plain", CardType.LEGEND, cost=None, power=0), 0))]
    gig(g, 1, 6, 3)
    g.step(Attack(0, Target("gigs")))
    answer(g, 0)
    s = g.players[0].legends[0]
    assert s.known and not s.face_up


def test_deadman_transmitter_is_defeated_instead_of_the_unit():
    g = table()
    mine = unit(g, 0, "Mine", power=6)
    theirs = unit(g, 1, "Theirs", power=2, spent=True)
    dm = add_gear(g, theirs, "Deadman Transmitter", owner=1)
    g.step(Attack(0, Target("rival_unit", 0)))
    end_react(g)
    assert theirs in g.players[1].field and dm in g.players[1].trash and not theirs.gear
    assert mine in g.players[0].field


def test_dying_night_decreases_gig_on_attack_and_readies_eddies_for_v():
    g = table()
    v = unit(g, 0, "V", power=1)
    add_gear(g, v, "Dying Night - V's Pistol")
    target = gig(g, 1, 8, 5)
    for e in g.players[0].eddies[:3]:
        e.spent = True
    g.step(Attack(0, Target("gigs")))
    answer(g, "5 -> 3")
    assert target.value == 3
    end_react(g)
    g.step(Pass())
    assert sum(not e.spent for e in g.players[0].eddies) == 10 - 3 + 2


def test_dying_night_does_not_ready_eddies_when_not_named_v():
    g = table()
    u = unit(g, 0, "Notv")
    add_gear(g, u, "Dying Night - V's Pistol")
    for e in g.players[0].eddies[:3]:
        e.spent = True
    g.step(Pass())
    assert sum(not e.spent for e in g.players[0].eddies) == 7


def test_gorilla_arms_extra_steal_once():
    g = table()
    u = unit(g, 0, "U", power=10)
    add_gear(g, u, "Gorilla Arms")
    for v in (2, 4, 5):
        gig(g, 1, 6, v)
    g.step(Attack(0, Target("gigs")))
    end_react(g)
    assert g.phase == Phase.STEAL
    g.step(StealGig(0)); g.step(StealGig(1))             # takes values 2 and 4
    assert sorted(x.value for x in g.players[0].gigs) == [2, 4, 5]   # the remaining 5 isn't shared: stolen too
    assert not g.players[1].gigs


def test_kiroshi_optics_looks_at_a_legend_on_attack():
    g = table()
    u = unit(g, 0, "U")
    add_gear(g, u, "Kiroshi Optics")
    gig(g, 1, 6, 3)
    g.step(Attack(0, Target("gigs")))
    answer(g, 0)
    assert sum(s.known for s in g.players[0].legends) == 1


@pytest.mark.parametrize("gear", ["Mandibular Upgrade", "Riot Shield"])
def test_blocker_gear_grants_blocker(gear):
    g = table()
    u = unit(g, 0, "U")
    assert not g.has_keyword(u, "Blocker")
    add_gear(g, u, gear)
    assert g.has_keyword(u, "Blocker")


def test_gear_blocker_can_redirect_an_attack():
    g = table()
    blk = unit(g, 0, "Blk", power=1)
    add_gear(g, blk, "Mandibular Upgrade")
    gig(g, 0, 6, 3)
    g.step(Pass())
    while g.phase == Phase.ROLLIN:
        g.step(g.legal_actions()[0])
    att = unit(g, 1, "Att", power=1)
    g.step(Attack(0, Target("gigs")))
    assert g.phase == Phase.REACT and Block(0) in g.legal_actions()


def test_netdriver_draws_when_host_unit_is_spent():
    g = table()
    u = unit(g, 0, "U")
    add_gear(g, u, "NetWatch Netdriver")
    gig(g, 1, 6, 3)
    g.step(Attack(0, Target("gigs")))
    assert len(g.players[0].hand) == 1


def test_netdriver_on_a_legend_draws_when_the_legend_is_spent_to_pay():
    g = table()
    g.players[0].eddies = []
    for s in g.players[0].legends:
        s.spent = True
    leg = g.players[0].legends[0]
    leg.inst.card = mk(leg.inst.card.full_name, CardType.LEGEND, cost=None, power=0, sell_tag=True)  # face-up spendable
    leg.spent = False; leg.face_up = True
    add_gear(g, leg, "NetWatch Netdriver")
    play(g, "Wild in the Streets") if False else None
    g.players[0].hand = [g._inst(mk("Cheap", cost=1), 0)]
    acts = [a for a in g.legal_actions() if isinstance(a, Play)]
    g.step(acts[0])
    assert leg.spent and len(g.players[0].hand) == 1          # Cheap left the hand, 1 card drawn


def test_overwatch_activated_quick_defeats_spent_unit_within_discard_cost():
    g = table()
    u = unit(g, 0, "Host", lag=False)
    add_gear(g, u, "Overwatch - Panam's Gift")
    g.players[0].hand = [g._inst(mk("Discard", cost=3), 0)]
    cheap = unit(g, 1, "Cheap", cost=2, spent=True)
    pricey = unit(g, 1, "Pricey", cost=4, spent=True)
    unit(g, 1, "Ready", cost=1)
    acts = [a for a in g.legal_actions() if isinstance(a, Activate)]
    assert acts
    g.step(acts[0])
    assert u.spent
    assert cheap not in g.players[1].field and pricey in g.players[1].field
    assert [i.card.full_name for i in g.players[0].trash] == ["Discard"]


def test_overwatch_not_available_while_lagging():
    g = table()
    u = unit(g, 0, "Host", lag=True)
    add_gear(g, u, "Overwatch - Panam's Gift")
    assert not [a for a in g.legal_actions() if isinstance(a, Activate)]


def test_riot_shield_makes_rival_go_solo_cost_two_more():
    g = table()
    u = unit(g, 0, "U")
    leg = g._inst(mk("L", CardType.LEGEND, cost=5, power=3, keywords=["Go Solo"]), 1)
    assert g.cost_of(1, leg) == 5
    add_gear(g, u, "Riot Shield")
    assert g.cost_of(1, leg) == 7 and g.cost_of(0, g._inst(leg.card, 0)) == 5


def test_sandevistan_readies_host_at_end_of_turn():
    g = table()
    u = unit(g, 0, "U", power=1)
    add_gear(g, u, "Sandevistan")
    gig(g, 1, 6, 3)
    g.step(Attack(0, Target("gigs")))
    end_react(g)
    g.step(Pass())
    assert not u.spent


def test_satori_draws_when_winning_a_fight():
    g = table()
    u = unit(g, 0, "U", power=4)
    add_gear(g, u, "Satori - Sword of Saburo")
    unit(g, 1, "T", power=3, spent=True)
    g.step(Attack(0, Target("rival_unit", 0)))
    end_react(g)
    assert len(g.players[0].hand) == 1


def test_satori_does_not_draw_on_a_tie_or_loss():
    g = table()
    u = unit(g, 0, "U", power=1)
    add_gear(g, u, "Satori - Sword of Saburo")                  # power 3 total
    unit(g, 1, "T", power=3, spent=True)
    g.step(Attack(0, Target("rival_unit", 0)))
    end_react(g)
    assert len(g.players[0].hand) == 0


def test_tetratronic_rippler_may_trash_the_top_card():
    g = table()
    u = unit(g, 0, "U")
    add_gear(g, u, "Tetratronic Rippler")
    stack_deck(g, 0, [mk("Top")])
    gig(g, 1, 6, 3)
    g.step(Attack(0, Target("gigs")))
    answer(g, "trash")
    assert g.players[0].trash[-1].card.full_name == "Top"


def test_tetratronic_rippler_keep_on_top():
    g = table()
    u = unit(g, 0, "U")
    add_gear(g, u, "Tetratronic Rippler")
    stack_deck(g, 0, [mk("Top")])
    gig(g, 1, 6, 3)
    g.step(Attack(0, Target("gigs")))
    answer(g, "keep")
    assert g.players[0].deck[0].card.full_name == "Top"


def test_the_relic_plays_a_unit_from_trash_then_bottom_decks_its_host():
    g = table()
    host = unit(g, 0, "Host", power=1)
    add_gear(g, host, "The Relic - Experimental Biochip")
    g.players[0].trash = [g._inst(mk("Back", cost=9), 0), g._inst(mk("TooBig", cost=10), 0)]
    unit(g, 1, "Wall", power=9, spent=True)
    g.step(Attack(0, Target("rival_unit", 0)))
    end_react(g)
    assert [u.inst.card.full_name for u in g.players[0].field] == ["Back"]
    assert g.players[0].deck[-1].card.full_name == "Host"
    assert any(i.card.full_name.startswith("The Relic") for i in g.players[0].trash)


def test_zetatech_berserk_cost_reduction():
    g = table()
    inst = g._inst(get_db().get("Zetatech Berserk"), 0)
    assert g.cost_of(0, inst) == 6
    g.players[0].legends[0].face_up = True; g.players[0].legends[1].face_up = True
    assert g.cost_of(0, inst) == 4
    g.players[0].legends[2].face_up = True
    assert g.cost_of(0, inst) == 3


def test_zetatech_faceplate_adjusts_and_draws_with_three_distinct_values():
    g = table()
    u = unit(g, 0, "U")
    add_gear(g, u, "Zetatech Faceplate")
    gig(g, 0, 6, 2); gig(g, 0, 6, 3); gig(g, 0, 8, 5)
    gig(g, 1, 6, 4)
    g.step(Attack(0, Target("gigs")))
    answer(g, "5 -> 6")
    assert sorted(x.value for x in g.players[0].gigs) == [2, 3, 6] and len(g.players[0].hand) == 1


def test_two_pending_triggers_let_the_controller_choose_the_order():
    g = table()
    u = unit(g, 0, "U")
    add_gear(g, u, "NetWatch Netdriver"); add_gear(g, u, "Zetatech Faceplate")
    gig(g, 0, 6, 2)
    gig(g, 1, 6, 4)
    g.step(Attack(0, Target("gigs")))
    assert g.phase == Phase.CHOICE and g.decision.prompt.startswith("choose which pending")
    assert sorted(g.decision.labels) == ["Faceplate: adjust a Gig", "Netdriver: draw 1"]
    answer(g, "Netdriver", 0)
    assert len(g.players[0].hand) == 1


def test_clone_with_pending_triggers_is_independent():
    g = table()
    u = unit(g, 0, "U")
    add_gear(g, u, "Zetatech Faceplate")
    gig(g, 0, 6, 2); gig(g, 1, 6, 4)
    g.step(Attack(0, Target("gigs")))
    c = g.clone()
    answer(g, 0)
    assert g.phase != Phase.CHOICE and c.phase == Phase.CHOICE
