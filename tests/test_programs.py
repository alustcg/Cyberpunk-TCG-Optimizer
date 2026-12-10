import pytest

from ctcg.cards import CardType
from ctcg.engine import Attack, Pass, Phase, Target
from helpers import (answer, end_react, get_db, gig, mk, play, stack_deck, table, unit)

from ctcg.engine.programs import PROGRAMS


def test_every_program_card_has_an_effect():
    names = {c.full_name for c in get_db().of_type(CardType.PROGRAM)}
    assert names == set(PROGRAMS)


def power_of(g, fu):
    return g.unit_power(fu)


def test_reaper_spends_all_rival_units_then_defeats_a_spent_unit():
    g = table()
    a, b = unit(g, 1, "A"), unit(g, 1, "B")
    play(g, "(Don't Fear) The Reaper", 0)
    assert len(g.players[1].field) == 1 and g.players[1].field[0].spent


def test_afterparty_adjust_and_conditional_draw():
    g = table()
    gig(g, 0, 6, 3); gig(g, 0, 8, 5)
    hand = len(g.players[0].hand)
    play(g, "Afterparty at Lizzie's", "3 -> 4")
    assert sorted(x.value for x in g.players[0].gigs) == [4, 5]
    assert len(g.players[0].hand) == hand + 1          # two Gigs with different values -> draw 1


def test_afterparty_no_draw_with_one_gig():
    g = table()
    gig(g, 0, 6, 3)
    play(g, "Afterparty at Lizzie's", "3 -> 4")
    assert len(g.players[0].hand) == 0


def test_all_is_lost_takes_a_unit_from_the_trashed_three():
    g = table()
    stack_deck(g, 0, [mk("Gx", CardType.GEAR), mk("Ux", CardType.UNIT), mk("Px", CardType.PROGRAM)])
    play(g, "All is Lost")
    assert [i.card.full_name for i in g.players[0].hand] == ["Ux"]
    assert {i.card.full_name for i in g.players[0].trash} >= {"Gx", "Px", "All is Lost"}


def test_appetite_for_destruction_steals_after_winning_by_three():
    g = table()
    unit(g, 0, "Big", power=5)
    unit(g, 1, "Small", power=2, spent=True)
    gig(g, 1, 6, 2); gig(g, 1, 6, 4)
    play(g, "Appetite for Destruction")
    g.step(Attack(0, Target("rival_unit", 0)))
    end_react(g)
    assert g.phase == Phase.CHOICE
    answer(g, "d6=4")
    assert [x.value for x in g.players[0].gigs] == [4] and len(g.players[1].gigs) == 1
    assert g.phase == Phase.MAIN


def test_appetite_needs_margin_of_three():
    g = table()
    unit(g, 0, "Big", power=4)
    unit(g, 1, "Small", power=2, spent=True)
    gig(g, 1, 6, 2); gig(g, 1, 6, 4)
    play(g, "Appetite for Destruction")
    g.step(Attack(0, Target("rival_unit", 0)))
    end_react(g)
    assert not g.players[0].gigs


def test_bonnie_and_clyde_limit_and_two_for_gig_deficit():
    g = table()
    unit(g, 1, "A", power=3); unit(g, 1, "B", power=4); unit(g, 1, "C", power=5)
    play(g, "Bonnie and Clyde", 0)
    assert len(g.players[1].field) == 2 and all(u.inst.card.full_name != "A" for u in g.players[1].field[:1])
    g = table()
    unit(g, 1, "A", power=3); unit(g, 1, "B", power=4); unit(g, 1, "C", power=5)
    gig(g, 1, 6, 1); gig(g, 1, 6, 1)
    play(g, "Bonnie and Clyde", (0, 1))
    assert [u.inst.card.full_name for u in g.players[1].field] == ["C"]


def test_bootleg_sells_top_card_and_draws_two_with_even_and_odd():
    g = table()
    gig(g, 0, 6, 2); gig(g, 0, 6, 3)
    eddies, deck = len(g.players[0].eddies), len(g.players[0].deck)
    play(g, "Bootleg Black Sapphire Show")
    assert len(g.players[0].eddies) == eddies + 1 and len(g.players[0].deck) == deck - 3
    assert len(g.players[0].hand) == 2


def test_carnage_cost_reduction_and_target_rule():
    g = table()
    gig(g, 0, 12, 9); gig(g, 0, 10, 8); gig(g, 0, 6, 3)
    inst = g._inst(get_db().get("Carnage at the Colosseum"), 0)
    assert g.cost_of(0, inst) == 4
    unit(g, 0, "Mine", power=5); unit(g, 1, "Weak", power=3); unit(g, 1, "Strong", power=7)
    play(g, "Carnage at the Colosseum")
    assert [u.inst.card.full_name for u in g.players[1].field] == ["Strong"]


def test_carnage_minimum_cost_is_one():
    g = table()
    for _ in range(6):
        gig(g, 0, 12, 9)
    assert g.cost_of(0, g._inst(get_db().get("Carnage at the Colosseum"), 0)) == 1  # 6 - 6 floored at 1


def test_chrome_reverie_blocks_attack_and_calls_for_free():
    g = table()
    gig(g, 0, 6, 1)
    t = unit(g, 1, "T", power=2)
    eddies_ready = sum(not e.spent for e in g.players[0].eddies)
    play(g, "Chrome Reverie", 0)          # target is forced (one rival Unit); then pick the Legend to Call
    assert g.has_mod("cant_attack", t.inst.uid)
    assert g.players[0].called and sum(s.face_up for s in g.players[0].legends) == 1
    assert sum(not e.spent for e in g.players[0].eddies) == eddies_ready - 3    # only the Program's cost
    g.step(Pass())
    assert g.has_mod("cant_attack", t.inst.uid)            # still can't attack on the rival's turn
    while g.turn_player == 1 and g.phase != Phase.ENDED:
        if g.phase == Phase.ROLLIN:
            g.step(g.legal_actions()[0])
        else:
            assert not [a for a in g.legal_actions() if isinstance(a, Attack)]
            g.step(Pass())
    assert not g.has_mod("cant_attack", t.inst.uid)        # expired when my turn started


def test_corporate_surveillance_cost_limit():
    g = table()
    unit(g, 1, "Pricey", cost=5); cheap = unit(g, 1, "Cheap", cost=4)
    play(g, "Corporate Surveillance")
    assert cheap.spent and not g.players[1].field[0].spent


def test_cyberpsychosis_power_and_end_of_turn_defeat():
    g = table()
    u = unit(g, 0, "Geared", power=1, gear=[1, 1])
    gig(g, 1, 6, 3)
    play(g, "Cyberpsychosis")
    assert power_of(g, u) == 1 + 2 + 6
    g.step(Attack(0, Target("gigs")))
    end_react(g)
    g.step(Pass())
    assert not g.players[0].field                          # stole/fought, so defeated at end of turn


def test_cyberpsychosis_unit_survives_if_it_never_fights():
    g = table()
    u = unit(g, 0, "Geared", power=1, gear=[1])
    play(g, "Cyberpsychosis")
    g.step(Pass())
    assert u in g.players[0].field


def test_detonate_only_hits_weak_rival_gear():
    g = table()
    u = unit(g, 1, "Host", gear=[2, 3])
    play(g, "Detonate")
    assert [gi.card.power for gi in u.gear] == [3]
    assert any(i.card.card_type == CardType.GEAR for i in g.players[1].trash)


def test_floor_it_minus_one_power_and_draw_until_end_of_turn():
    g = table()
    t = unit(g, 1, "T", power=4)
    play(g, "Floor It")
    assert power_of(g, t) == 3 and len(g.players[0].hand) == 1
    g.step(Pass())
    assert power_of(g, t) == 4


@pytest.mark.parametrize("choice,hand,trash", [("trash", 2, 2), ("add", 2, 0)])
def test_fool_on_the_hill(choice, hand, trash):
    g = table()
    stack_deck(g, 0, [mk("C1"), mk("C2")])
    play(g, "Fool on the Hill", choice)               # the Rival decides
    names = [i.card.full_name for i in g.players[0].hand]
    if choice == "trash":
        assert len(g.players[0].hand) == 2 and {"C1", "C2"} <= {i.card.full_name for i in g.players[0].trash}
    else:
        assert names == ["C1", "C2"]


def test_gunpoint_diplomacy_both_effects_when_not_behind():
    g = table()
    u = unit(g, 0, "U", power=2)
    play(g, "Gunpoint Diplomacy")
    assert power_of(g, u) == 5 and g.has_mod("attack_ready", u.inst.uid)


def test_gunpoint_diplomacy_rival_chooses_when_behind():
    g = table()
    u = unit(g, 0, "U", power=2)
    gig(g, 1, 6, 5)
    play(g, "Gunpoint Diplomacy", "+3")
    assert power_of(g, u) == 5 and not g.has_mod("attack_ready", u.inst.uid)


def test_gunpoint_attack_ready_unit():
    g = table()
    unit(g, 0, "U", power=2)
    unit(g, 1, "Ready", power=1)
    play(g, "Gunpoint Diplomacy")
    assert Attack(0, Target("rival_unit", 0)) in g.legal_actions()


def test_industrial_assembly():
    g = table()
    gig(g, 0, 10, 6)
    play(g, "Industrial Assembly", "-> 10")
    assert g.players[0].gigs[0].value == 10 and len(g.players[0].hand) == 1


def test_les_elemens_bottom_decks_lowest_power_rival_unit():
    g = table()
    unit(g, 1, "Low", power=1); unit(g, 1, "High", power=6)
    play(g, "Les Élémens")
    assert [u.inst.card.full_name for u in g.players[1].field] == ["High"]
    assert g.players[1].deck[-1].card.full_name == "Low"


def test_live_with_the_aftermath():
    g = table()
    unit(g, 0, "Mine1"); unit(g, 0, "Mine2"); unit(g, 1, "Their1"); unit(g, 1, "Their2")
    play(g, "Live with the Aftermath", "Mine2", "Their1")
    assert [u.inst.card.full_name for u in g.players[0].field] == ["Mine1"]
    assert [u.inst.card.full_name for u in g.players[1].field] == ["Their2"]


def test_memory_relapse_spend_cant_ready_and_even_draw():
    g = table()
    t = unit(g, 1, "T")
    gig(g, 0, 6, 4)
    play(g, "Memory Relapse")
    assert t.spent and len(g.players[0].hand) == 1
    g.step(Pass())
    while g.phase == Phase.ROLLIN:
        g.step(g.legal_actions()[0])
    assert t.spent                                         # didn't ready at the rival's turn start


def test_nocturne_cost_and_modes():
    g = table()
    g.players[0].fixer = [4]
    inst = g._inst(get_db().get("Nocturne OP55 N1"), 0)
    assert g.cost_of(0, inst) == 3
    g.players[0].fixer = []
    assert g.cost_of(0, inst) == 1
    play(g, "Nocturne OP55 N1", "draw")
    assert len(g.players[0].hand) == 2
    g = table()
    t = unit(g, 1, "T")
    play(g, "Nocturne OP55 N1", "can't attack")
    assert g.has_mod("cant_attack", t.inst.uid)


def test_nocturne_go_solo_discount():
    g = table()
    from ctcg.engine import LegendSlot
    legend = LegendSlot(g._inst(mk("L", CardType.LEGEND, cost=6, keywords=["Go Solo"]), 0), face_up=True)
    g.players[0].legends = [legend]
    base = legend.inst.card.cost
    play(g, "Nocturne OP55 N1", "Go Solo")
    assert g.cost_of(0, legend.inst) == max(1, base - 2)


def test_over_the_edge_needs_a_friendly_d20():
    g = table()
    unit(g, 1, "Big", power=9); small = unit(g, 1, "Small", power=3)
    gig(g, 0, 20, 5)
    play(g, "Over the Edge")
    assert [u.inst.card.full_name for u in g.players[1].field] == ["Big"]   # only power <= 5 targets (Small)


def test_over_the_edge_without_d20_does_nothing():
    g = table()
    unit(g, 1, "Small", power=3)
    gig(g, 0, 12, 5)
    play(g, "Over the Edge")
    assert len(g.players[1].field) == 1


def test_peace_offering_sets_value_and_draws_on_value_pair():
    g = table()
    a = gig(g, 0, 8, 2); b = gig(g, 0, 8, 6)
    play(g, "Peace Offering", "set p0 d8 (2) to 6")
    assert a.value == 6 and len(g.players[0].hand) == 1


def test_pyramid_song_choose_one_or_both():
    g = table()
    t = unit(g, 1, "T", power=6)
    play(g, "Pyramid Song", "-4")
    assert power_of(g, t) == 2
    g = table()
    t = unit(g, 1, "T", power=6); z = unit(g, 1, "Z", power=0)
    gig(g, 0, 4, 1)
    play(g, "Pyramid Song", 0)                         # d4 min Gig: both effects (the power-0 target is forced)
    assert power_of(g, t) == 2 and z not in g.players[1].field


def test_reboot_optics_stops_rival_unit_defeating_mine():
    g = table()
    mine = unit(g, 0, "Mine", power=2, spent=True)
    att = unit(g, 1, "Att", power=5)
    g.step(Pass())
    while g.phase == Phase.ROLLIN:
        g.step(g.legal_actions()[0])
    att.lag = False; att.spent = False
    g.players[1].eddies += [g.players[1].eddies[0].__class__(g._inst(mk("E"), 1)) for _ in range(5)]
    g.step(Attack(g.players[1].field.index(att), Target("rival_unit", 0)))
    assert g.phase == Phase.REACT and g.active == 0
    play(g, "Reboot Optics")
    end_react(g)
    assert mine in g.players[0].field and att in g.players[1].field


def test_safety_override_defeats_opposing_unit_when_mine_loses():
    g = table()
    mine = unit(g, 0, "Mine", power=2, spent=True)
    att = unit(g, 1, "Att", power=5)
    g.step(Pass())
    while g.phase == Phase.ROLLIN:
        g.step(g.legal_actions()[0])
    att.lag = False; att.spent = False
    g.step(Attack(g.players[1].field.index(att), Target("rival_unit", 0)))
    play(g, "Safety Override")
    end_react(g)
    assert mine not in g.players[0].field and att not in g.players[1].field      # both gone


def test_shattered_memories_discards_hands_and_draws():
    g = table()
    g.players[0].hand = [g._inst(mk(f"H{i}"), 0) for i in range(2)]
    g.players[1].hand = [g._inst(mk(f"R{i}"), 1) for i in range(4)]
    gig(g, 0, 8, 6)
    play(g, "Shattered Memories", 0, 0)                # both players choose to draw 5
    assert len(g.players[1].hand) == 5
    assert len(g.players[0].hand) == 5 + 2             # 2 + 4 = 6 discarded equals the Gig's value: draw 2 more


def test_synapse_burnout_counts_face_up_legends_while_fighting():
    g = table()
    u = unit(g, 0, "U", power=2)
    for s in g.players[0].legends[:2]:
        s.face_up = True
    play(g, "Synapse Burnout")
    assert g.unit_power(u) == 2 and g.unit_power(u, fighting=True) == 4


def test_take_control_steals_one_fewer_and_draws_for_ai():
    g = table()
    ai = unit(g, 1, "Bot", power=10, traits=["AI"])
    play(g, "Take Control")
    assert len(g.players[0].hand) == 1
    assert g.has_mod("steal_less", ai.inst.uid)


def test_heist_trash_four_and_play_gear_free_when_cost_matches():
    g = table()
    u = unit(g, 0, "Host")
    gig(g, 0, 6, 3)
    stack_deck(g, 0, [mk("G1", CardType.GEAR, cost=3, power=2), mk("X"), mk("Y"), mk("Z")])
    play(g, "The Heist", "play")
    assert [gi.card.full_name for gi in u.gear] == ["G1"]


def test_heist_add_to_hand_when_cost_does_not_match():
    g = table()
    stack_deck(g, 0, [mk("G1", CardType.GEAR, cost=3), mk("X"), mk("Y"), mk("Z")])
    play(g, "The Heist")
    assert [i.card.full_name for i in g.players[0].hand] == ["G1"]


def test_three_mouths_one_desire():
    g = table()
    gig(g, 0, 4, 1)
    stack_deck(g, 0, [mk("A"), mk("B"), mk("C")])
    deck = len(g.players[0].deck)
    play(g, "Three Mouths, One Desire", "A", ("B",))
    assert sorted(i.card.full_name for i in g.players[0].hand) == ["A", "B"]
    assert g.players[0].deck[-1].card.full_name == "C" and len(g.players[0].deck) == deck - 2


def test_towerfall_both_when_behind_on_street_cred():
    g = table()
    a = unit(g, 1, "A", power=5); z = unit(g, 1, "Z", power=0); b = unit(g, 1, "B", power=9)
    gig(g, 1, 6, 5)
    play(g, "Towerfall")
    assert power_of(g, b) == 4 and a not in g.players[1].field and z not in g.players[1].field


def test_towerfall_choose_one_when_not_behind():
    g = table()
    a = unit(g, 1, "A", power=5); z = unit(g, 1, "Z", power=0)
    play(g, "Towerfall", "-5")
    assert z in g.players[1].field and power_of(g, a) == 0


def test_trust_no_one_decrease_and_draw_with_min_gig():
    g = table()
    gig(g, 0, 6, 3)
    play(g, "Trust No One", "3 -> 1")
    assert g.players[0].gigs[0].value == 1 and len(g.players[0].hand) == 1


def test_unlikely_bond_requires_the_first_bottom_deck():
    g = table()
    mine = unit(g, 0, "Mine"); theirs = unit(g, 1, "Theirs", spent=True)
    play(g, "Unlikely Bond")
    assert not g.players[0].field and not g.players[1].field
    g = table()
    unit(g, 0, "Spent", spent=True); theirs = unit(g, 1, "Theirs", spent=True)
    play(g, "Unlikely Bond")
    assert theirs in g.players[1].field


def test_we_gotta_live_together_alt_cost_and_free_units():
    g = table()
    inst = g._inst(get_db().get("We Gotta Live Together"), 0)
    assert g.cost_of(0, inst) == 5
    gig(g, 1, 6, 1); gig(g, 1, 6, 1)
    assert g.cost_of(0, inst) == 3
    g.players[0].trash = [g._inst(mk("T1", cost=3), 0), g._inst(mk("T2", cost=2), 0), g._inst(mk("T3", cost=4), 0)]
    play(g, "We Gotta Live Together", (0, 1))
    assert {u.inst.card.full_name for u in g.players[0].field} == {"T1", "T2"} and all(u.lag for u in g.players[0].field)


def test_wild_in_the_streets_needs_a_spent_unit():
    g = table()
    ready = unit(g, 1, "Ready"); spent = unit(g, 1, "Spent", spent=True)
    play(g, "Wild in the Streets")
    assert ready in g.players[1].field and spent not in g.players[1].field


def test_programs_resolve_into_the_trash_and_conserve_cards():
    g = table()
    play(g, "Wild in the Streets")
    assert g.players[0].trash[-1].card.full_name == "Wild in the Streets" and not g.players[0].limbo


def test_clone_in_the_middle_of_an_effect():
    g = table()
    unit(g, 1, "A", power=3); unit(g, 1, "B", power=4)
    play_inst = g._inst(get_db().get("Wild in the Streets"), 0)
    unit(g, 1, "S1", spent=True); unit(g, 1, "S2", spent=True)
    g.players[0].hand.insert(0, play_inst)
    from ctcg.engine import Play
    g.step([a for a in g.legal_actions() if isinstance(a, Play)][0])
    assert g.phase == Phase.CHOICE
    c = g.clone()
    answer(g, "S1")
    answer(c, "S2")
    assert [u.inst.card.full_name for u in g.players[1].field] == ["A", "B", "S2"]
    assert [u.inst.card.full_name for u in c.players[1].field] == ["A", "B", "S1"]
    assert g.phase == Phase.MAIN and c.phase == Phase.MAIN


def test_random_play_with_effects_keeps_invariants():
    from ctcg.agents.basic import RandomAgent
    from ctcg.cards.deckgen import random_deck
    from ctcg.sim.runner import run_many
    stats = run_many(get_db(), random_deck, lambda i: RandomAgent(i), 300, seed=21, check=True)
    assert stats["games"] == 300
