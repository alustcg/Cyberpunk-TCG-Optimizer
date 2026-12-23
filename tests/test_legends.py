import pytest

from ctcg.cards import CardType, Colour
from ctcg.engine import Attack, Block, Pass, Payment, Phase, Play, PlayLegend, StealGig, Target, FieldUnit
from helpers import (FixedRng, activate, answer, call_legend, end_react, get_db, gig, give, legend, mk, play, real,
                     rival_turn, stack_deck, table, unit)


def test_adam_smasher_legend_go_solo_defeats_a_rival_unit():
    g = table()
    s = legend(g, 0, "Adam Smasher - Ender of Legends", replace=True)
    unit(g, 1, "A", power=1)
    g.step([a for a in g.legal_actions() if isinstance(a, PlayLegend)][0])
    assert not g.players[1].field
    fu = g.players[0].field[0]
    assert fu.is_legend and not fu.spent


def test_alt_legend_program_discount_and_replay_from_trash():
    g = table()
    s = legend(g, 0, "Alt Cunningham - Soulkiller Architect", replace=True)
    gig(g, 0, 6, 1); gig(g, 0, 6, 1)
    activate(g, s, 0)
    inst = g._inst(get_db().get("Carnage at the Colosseum"), 0)
    assert g.cost_of(0, inst) == 4                            # 6 - 2 min Gigs
    g = table()
    s = legend(g, 0, "Alt Cunningham - Soulkiller Architect", replace=True)
    g.players[0].trash = [g._inst(get_db().get("Floor It"), 0)]
    unit(g, 1, "T", power=4)
    activate(g, s, 1)
    answer(g, 0)
    assert g.players[0].deck[-1].card.full_name == "Floor It" and len(g.players[0].hand) == 1


def test_dexter_legend_call_choice_and_spend_adjust():
    g = table()
    s = legend(g, 0, "Dexter DeShawn - Off the Grid", face_up=False, replace=True)
    call_legend(g, 0)
    answer(g, "draw")
    assert len(g.players[0].hand) == 1
    gig(g, 0, 8, 3)
    activate(g, s)
    answer(g, "3 -> 5")
    assert g.players[0].gigs[0].value == 5


def test_dum_dum_call_and_quick_power():
    g = table()
    host = unit(g, 0, "Host", gear=[1, 1])
    s = legend(g, 0, "Dum Dum - Maelstrom Triggerman", face_up=False, replace=True)
    call_legend(g, 0)
    answer(g, 0)                                              # defeat one friendly Gear
    assert len(host.gear) == 1 and len(g.players[0].hand) == 2
    activate(g, s)
    assert g.unit_power(host) == 1 + 1 + 1                    # printed 1 + one Gear (1) + 1 per equipped Gear
    g = table()
    s = legend(g, 0, "Dum Dum - Maelstrom Triggerman", face_up=False, replace=True)
    call_legend(g, 0)
    assert len(g.players[0].hand) == 1                        # no Gear to defeat: draw 1


def test_evelyn_legend_readies_eddie_on_corpo_or_ganger_steal_and_forces_attack():
    g = table()
    legend(g, 0, "Evelyn Parker - Beautiful Enigma", replace=True)
    thief = unit(g, 0, "T", power=5, traits=["Ganger"])
    gig(g, 1, 6, 3)
    g.players[0].eddies[0].spent = True
    g.step(Attack(0, Target("gigs")))
    end_react(g)
    assert not g.players[0].eddies[0].spent
    g = table()
    s = legend(g, 0, "Evelyn Parker - Beautiful Enigma", replace=True)
    t = unit(g, 1, "R")
    activate(g, s)
    assert g.has_mod("must_attack", t.inst.uid)


def test_goro_bodyguard_gives_blocker_and_power_with_pair():
    g = table()
    s = legend(g, 0, "Goro Takemura - Vengeful Bodyguard", replace=True)
    u = unit(g, 0, "Cheap", cost=4, power=2)
    gig(g, 0, 6, 3); gig(g, 0, 8, 3)
    activate(g, s, 0)
    assert g.has_keyword(u, "Blocker") and g.unit_power(u) == 3


def test_hanako_legend_swap_and_start_of_turn_draw():
    g = table()
    s = legend(g, 0, "Hanako Arasaka - Daughter of the Emperor", replace=True)
    a = gig(g, 0, 6, 2); b = gig(g, 1, 8, 5)
    activate(g, s, 0)
    answer(g, 0)
    assert b in g.players[0].gigs and a in g.players[1].gigs
    g = table()
    legend(g, 0, "Hanako Arasaka - Daughter of the Emperor", replace=True)
    gig(g, 0, 6, 3); gig(g, 0, 8, 3)
    g.step(Pass())
    while g.phase == Phase.ROLLIN:
        g.step(g.legal_actions()[0])
    before = len(g.players[0].hand)
    g.step(Pass())
    while g.phase == Phase.ROLLIN:
        g.step(g.legal_actions()[0])
    assert len(g.players[0].hand) == before + 1 + 1           # normal draw + 1 value-pair


def test_jackie_mamas_favorite_can_take_a_defeat_for_a_friendly_unit():
    g = table()
    jackie = real(g, 0, "Jackie Welles - Mama's Favorite")
    mine = unit(g, 0, "Mine", power=1)
    unit(g, 1, "Wall", power=9, spent=True)
    g.step(Attack(1, Target("rival_unit", 0)))
    end_react(g)
    answer(g, 0)                                              # pay 1 Eddie: defeat Jackie instead
    assert mine in g.players[0].field and jackie not in g.players[0].field
    assert any(i.card.full_name.startswith("Jackie Welles - Mama") for i in g.players[0].removed)
    g = table()
    jackie = real(g, 0, "Jackie Welles - Mama's Favorite")
    mine = unit(g, 0, "Mine", power=1)
    unit(g, 1, "Wall", power=9, spent=True)
    g.step(Attack(1, Target("rival_unit", 0)))
    end_react(g)
    answer(g, 1)                                              # decline
    assert mine not in g.players[0].field and jackie in g.players[0].field


def test_jackie_pour_one_out_adjusts_down_and_draws_on_new_min():
    g = table()
    legend(g, 0, "Jackie Welles - Pour One Out For Me", replace=True)
    gig(g, 0, 6, 2)
    g.players[0].hand = [g._inst(mk("BlueU", colour=Colour.BLUE), 0)]
    g.step([a for a in g.legal_actions() if isinstance(a, Play)][0])
    answer(g, "2 -> 1")
    assert g.players[0].gigs[0].value == 1 and len(g.players[0].hand) == 1


def test_johnny_legend_grants_attacks_on_spent_units_and_rocker_power():
    g = table()
    s = legend(g, 0, "Johnny Silverhand - Rocking Renegade", replace=True)
    gig(g, 0, 10, 9); gig(g, 0, 12, 12)                      # two 8+ Gigs: the activation is free
    u = unit(g, 0, "Rocker", lag=True, traits=["Rocker"], power=2)
    unit(g, 1, "T", spent=True)
    ready = sum(not e.spent for e in g.players[0].eddies)
    activate(g, s, 0)
    assert sum(not e.spent for e in g.players[0].eddies) == ready
    assert g.unit_power(u) == 4 and Attack(0, Target("rival_unit", 0)) in g.legal_actions()


def test_judy_legend_braindance_power_and_spend_trash_top():
    g = table()
    s = legend(g, 0, "Judy Álvarez - Braindance Maestro", replace=True)
    u = unit(g, 0, "U", power=2)
    play(g, "Afterparty at Lizzie's")                         # a BRAINDANCE Program
    assert g.unit_power(u) == 3
    stack_deck(g, 0, [mk("Pg", CardType.PROGRAM)])
    activate(g, s)
    answer(g, 0)                                              # may add the trashed Program to hand
    assert [i.card.full_name for i in g.players[0].hand] == ["Pg"]


def test_kerry_legend_reroll_and_min_max_draw():
    g = table()
    legend(g, 0, "Kerry Eurodyne - Axe, Attitude, Audience", replace=True)
    g.rng = FixedRng([1, 4])
    g.players[0].fixer = [6]
    hand = len(g.players[0].hand)
    g._roll(0, 6)
    g._pump()
    while g.phase == Phase.CHOICE:
        d = g.decision
        if d.prompt.startswith("choose which pending"):
            answer(g, 0)
        else:
            answer(g, 0)                                      # reroll it
    assert g.players[0].gigs[0].value == 4                    # rerolled to 4
    assert len(g.players[0].hand) == hand + 1                 # the first roll was a min: drew 1


def test_muamar_call_and_adjust_by_exactly_one():
    g = table()
    s = legend(g, 0, "Muamar Reyes - El Capitán", face_up=False, replace=True)
    u = unit(g, 0, "U")
    call_legend(g, 0)
    answer(g, "can't be defeated")
    assert g.has_mod("fight_immune", u.inst.uid)
    gig(g, 0, 8, 3)
    activate(g, s)
    assert {l.split("-> ")[1] for l in g.decision.labels} == {"2", "4"}


def test_padre_call_and_set_gig():
    g = table()
    s = legend(g, 0, "Padre - Man of the Cross", face_up=False, replace=True)
    t = unit(g, 1, "T")
    call_legend(g, 0)
    answer(g, "spend")
    assert t.spent
    a = gig(g, 0, 8, 6); b = gig(g, 1, 6, 2)
    activate(g, s)
    answer(g, "set p0 d8 (6) to 2")
    assert a.value == 2


def test_panam_legend_moves_gear_and_readies_and_readies_five_equipped_at_end_of_turn():
    g = table()
    s = legend(g, 0, "Panam Palmer - Nomad Cavalry", replace=True)
    s.gear.append(g._inst(mk("G", CardType.GEAR, power=1), 0))
    bare = unit(g, 0, "Bare", spent=True)
    activate(g, s, 0)
    assert bare.gear and not s.gear and not bare.spent
    g = table()
    s = legend(g, 0, "Panam Palmer - Nomad Cavalry", replace=True)
    us = [unit(g, 0, f"U{i}", spent=True, gear=[1]) for i in range(5)]
    g.step(Pass())
    assert not any(u.spent for u in us)


def test_river_ward_plays_cheap_gear_free_and_searches_on_equipped_defeat():
    g = table()
    s = legend(g, 0, "River Ward - Detective on the Hunt", replace=True)
    host = unit(g, 0, "Host")
    g.players[0].hand = [g._inst(mk("CheapGear", CardType.GEAR, cost=2, power=1), 0)]
    ready = sum(not e.spent for e in g.players[0].eddies)
    activate(g, s)
    answer(g, "Host")                                         # the face-up Legend is also a legal target
    assert [gi.card.full_name for gi in host.gear] == ["CheapGear"]
    assert sum(not e.spent for e in g.players[0].eddies) == ready
    g = table()
    legend(g, 0, "River Ward - Detective on the Hunt", replace=True)
    u = unit(g, 0, "Geared", gear=[1], power=1)
    unit(g, 1, "Wall", power=20, spent=True)
    stack_deck(g, 0, [mk("Top1"), mk("Top2")])
    g.step(Attack(0, Target("rival_unit", 0)))
    end_react(g)
    answer(g, "Top2")
    assert any(i.card.full_name == "Top2" for i in g.players[0].trash)


def test_rogue_preem_solo_rewards_a_legend_steal():
    g = table()
    legend(g, 0, "Rogue Amendiares - Preem Solo", replace=True)
    lg = FieldUnit(g._inst(mk("L", CardType.LEGEND, power=5), 0), lag=False)
    g.players[0].field.append(lg)
    gig(g, 1, 6, 4)
    g.step(Attack(0, Target("gigs")))
    end_react(g)
    assert len(g.players[0].hand) == 1                        # even value: draw 1
    g = table()
    legend(g, 0, "Rogue Amendiares - Preem Solo", replace=True)
    lg = FieldUnit(g._inst(mk("L", CardType.LEGEND, power=5), 0), lag=False)
    g.players[0].field.append(lg)
    gig(g, 1, 6, 3)
    g.players[1].hand = [g._inst(mk("Held"), 1)]
    g.step(Attack(0, Target("gigs")))
    end_react(g)
    assert not g.players[1].hand                              # odd value: a Rival discards 1


def test_royce_legend_and_saburo_auras():
    g = table()
    r = real(g, 0, "Royce - Psycho on the Edge", gear=["Mantis Blades", "Mantis Blades"])
    assert g.unit_power(r) == 6 + 4 + 4                       # printed 6 + gear 2+2 + 2 per equipped Gear
    g = table()
    legend(g, 0, "Saburo Arasaka - Stubborn Patriarch", replace=True)
    a = unit(g, 0, "A", power=3, traits=["Arasaka"]); b = unit(g, 0, "B", power=3)
    unit(g, 1, "T", spent=True)
    g.step(Attack(0, Target("rival_unit", 0)))
    assert g.unit_power(a) == 4 and g.unit_power(b) == 3


def test_sasha_attack_reveal_and_defeated_discard():
    g = table()
    real(g, 0, "Sasha Yakovleva - Won't Let You Down")
    stack_deck(g, 0, [mk("Top", cost=3)])
    gig(g, 1, 6, 2)
    g.step(Attack(0, Target("gigs")))
    assert [i.card.full_name for i in g.players[0].hand] == ["Top"]
    assert g.unit_power(g.players[0].field[0]) == 0 + 3       # printed power 0 + the revealed card's cost
    g = table()
    real(g, 0, "Sasha Yakovleva - Won't Let You Down")
    unit(g, 1, "Wall", power=30, spent=True)
    g.players[1].hand = [g._inst(mk("Held"), 1)]
    g.step(Attack(0, Target("rival_unit", 0)))
    end_react(g)
    assert not g.players[1].hand


def test_v_streetkid_viktor_legend_and_wakako_calls():
    g = table()
    legend(g, 0, "V - Streetkid", face_up=False, replace=True)
    stack_deck(g, 0, [mk("X"), mk("Y"), mk("Z")])
    g.players[0].trash = [g._inst(get_db().get("Afterparty at Lizzie's"), 0)]
    call_legend(g, 0)
    assert [i.card.full_name for i in g.players[0].hand] == ["Afterparty at Lizzie's"]
    g = table()
    legend(g, 0, "Viktor Vektor - Sit Down and Relax", face_up=False, replace=True)
    stack_deck(g, 0, [mk("G1", CardType.GEAR, cost=2), mk("U"), mk("G2", CardType.GEAR, cost=2),
                      mk("G3", CardType.GEAR, cost=3), mk("V")])
    call_legend(g, 0)
    answer(g, (0, 1))
    assert sorted(i.card.full_name for i in g.players[0].hand) == ["G1", "G2"]
    g = table()
    s = legend(g, 0, "Wakako Okada - Peace and Harmony", face_up=False, replace=True)
    t = unit(g, 1, "T", power=5)
    call_legend(g, 0)
    answer(g, "-2")
    assert g.unit_power(t) == 3
    gig(g, 0, 8, 6)
    activate(g, s)
    answer(g, "6 -> 4")
    assert g.players[0].gigs[0].value == 4


def test_yorinobu_legend_draws_on_first_arasaka_attack_and_discards_if_low():
    g = table()
    legend(g, 0, "Yorinobu Arasaka - Embracing Destruction", replace=True)
    unit(g, 0, "A1", traits=["Arasaka"]); unit(g, 0, "A2", traits=["Arasaka"])
    gig(g, 1, 6, 2); gig(g, 1, 6, 3); gig(g, 1, 6, 4)
    g.players[0].hand = [g._inst(mk("H"), 0)]
    g.step(Attack(0, Target("gigs")))
    answer(g, 0)                                              # discard 1 of the 2 cards (under 20 ★)
    end_react(g)
    g.step(StealGig(0))
    assert len(g.players[0].hand) == 1
    g.step(Attack(1, Target("gigs")))
    end_react(g)
    assert len(g.players[0].hand) == 1                        # second attack: no trigger


def test_maelstrom_zealots_defeat_the_opposing_unit_when_they_lose():
    g = table()
    real(g, 0, "Maelstrom Zealots")
    unit(g, 1, "Wall", power=20, spent=True)
    g.step(Attack(0, Target("rival_unit", 0)))
    end_react(g)
    assert not g.players[0].field and not g.players[1].field
