import pytest

from ctcg.cards import CardType
from ctcg.engine import (Activate, Attack, Block, Call, Choose, FieldUnit, Pass, Payment, Phase, Play, PlayLegend,
                         StealGig, Target)
from ctcg.engine.abilities import ABILITIES, AURA_POWER, ATTACK_RULES, CANT_ATTACK, CARD_COST, COST_AURA
from ctcg.engine.abilities import FIGHT_WINS_VS, FREE_CALL, RIVAL_ATTACK_BAN, UNBLOCKABLE
from helpers import (answer, end_react, get_db, gig, give, legend, mk, play, real, rival_turn, stack_deck, table,
                     unit)


def test_every_unit_and_legend_with_text_is_implemented():
    registries = [ABILITIES, AURA_POWER, ATTACK_RULES, CANT_ATTACK, CARD_COST, COST_AURA, FIGHT_WINS_VS,
                  RIVAL_ATTACK_BAN, UNBLOCKABLE]
    covered = set().union(*[set(r) for r in registries]) | FREE_CALL
    keyword_only = {"Riding Nomad", "Secondhand Bombus", "Corpo Security", "Goro Takemura - Hands Unclean",
                    "V - Corporate Exile", "Jackie Welles - Mama's Favorite"}
    missing = [c.full_name for c in get_db().cards.values()
               if c.card_type in (CardType.UNIT, CardType.LEGEND) and c.rules_text.strip()
               and c.full_name not in covered and c.full_name not in keyword_only]
    assert missing == []


# --------------------------------------------------------------------------- PLAY effects
def test_adam_smasher_unit_defeats_all_other_units():
    g = table()
    unit(g, 0, "Mine"); unit(g, 1, "A"); unit(g, 1, "B")
    play(g, "Adam Smasher - Metal Over Meat")
    assert [u.inst.card.full_name for u in g.players[0].field] == ["Adam Smasher - Metal Over Meat"]
    assert not g.players[1].field


def test_caliber_play_defeat_and_defeated_discards():
    g = table()
    unit(g, 1, "Cheap", cost=2); unit(g, 1, "Pricey", cost=3)
    play(g, "Caliber - Totentanz's Top Dog")
    assert [u.inst.card.full_name for u in g.players[1].field] == ["Pricey"]
    g = table()
    c = real(g, 0, "Caliber - Totentanz's Top Dog")
    unit(g, 1, "Wall", power=9, spent=True)
    gig(g, 0, 6, 2)
    g.players[1].hand = [g._inst(mk("Two", cost=2), 1), g._inst(mk("Five", cost=5), 1), g._inst(mk("Six", cost=6), 1)]
    g.step(Attack(0, Target("rival_unit", 0)))
    end_react(g)
    answer(g, "Two", 0)                      # the discarded card's cost (2) equals my Gig value: discard 1 more
    assert len(g.players[1].hand) == 1


def test_chrome_fang_caps_gig_value_rivals_can_steal():
    g = table()
    gig(g, 0, 10, 8); gig(g, 0, 6, 3)
    play(g, "Chrome Fang")
    rival_turn(g)
    unit(g, 1, "Thief", power=6)
    g.step(Attack(0, Target("gigs")))
    end_react(g)
    assert [x.value for x in g.players[0].gigs] == [8]      # could only steal the value-3 Gig
    assert [x.value for x in g.players[1].gigs] == [3]


def test_westbrook_stops_rival_legends_stealing_low_gigs():
    g = table()
    gig(g, 0, 6, 2); gig(g, 0, 8, 7)
    play(g, "Westbrook Netrunner")
    rival_turn(g)
    lg = FieldUnit(g._inst(mk("RL", CardType.LEGEND, power=5), 1), lag=False)
    g.players[1].field.append(lg)
    g.step(Attack(0, Target("gigs")))
    end_react(g)
    assert [x.value for x in g.players[0].gigs] == [2]      # the value-2 Gig is below its power 5: protected


def test_delamain_and_field_operator_draw():
    g = table()
    play(g, "Delamain - Rideshare AI")
    assert len(g.players[0].hand) == 2
    g = table()
    gig(g, 0, 6, 4)
    play(g, "Field Operator")
    assert len(g.players[0].hand) == 1
    g = table()
    gig(g, 0, 6, 3)
    play(g, "Field Operator")
    assert len(g.players[0].hand) == 0


def test_gilded_maton_and_heywood_defeat_friendly_gear():
    g = table()
    host = unit(g, 0, "Host", gear=[1])
    unit(g, 1, "Cheap", cost=3); unit(g, 1, "Pricey", cost=4)
    play(g, "Gilded Matón", 0)
    assert not host.gear and [u.inst.card.full_name for u in g.players[1].field] == ["Pricey"]
    g = table()
    host = unit(g, 0, "Host", gear=[1])
    host.gear[0].card = mk("G", CardType.GEAR, cost=4)
    gig(g, 0, 6, 4)
    play(g, "Heywood Ripperdoc", 0)
    assert not host.gear and len(g.players[0].hand) == 1


def test_hacked_corpo_and_hanako_search():
    g = table()
    stack_deck(g, 0, [mk("Pg", CardType.PROGRAM), mk("U1"), mk("U2")])
    play(g, "Hacked Corpo")
    assert [i.card.full_name for i in g.players[0].hand] == ["Pg"]
    g = table()
    gig(g, 0, 6, 3)
    stack_deck(g, 0, [mk("Match", cost=3), mk("Nope", cost=2), mk("Match2", cost=3), mk("Also", cost=1)])
    play(g, "Hanako Arasaka - In a Gilded Cage", (0, 1))
    assert sorted(i.card.full_name for i in g.players[0].hand) == ["Match", "Match2"]
    assert {i.card.full_name for i in g.players[0].deck[-2:]} == {"Nope", "Also"}


def test_japantown_jonin_and_valentino_street_racer():
    g = table()
    u = unit(g, 0, "U", power=2)
    play(g, "Japantown Jonin", 0)
    assert g.unit_power(u) == 4
    g = table()
    lagger = unit(g, 0, "Cheap", cost=5, lag=True, power=2)
    unit(g, 0, "Pricey", cost=6, lag=True)
    unit(g, 1, "T", spent=True)
    play(g, "Valentino Street Racer")
    assert g.has_keyword(lagger, "Adrenaline")
    assert any(isinstance(a, Attack) and a.unit == 0 for a in g.legal_actions())


def test_lizzy_wizzy_plays_a_program_from_trash_then_bottom_decks_it():
    g = table()
    g.players[0].trash = [g._inst(get_db().get("Floor It"), 0)]
    unit(g, 1, "T", power=4)
    play(g, "Lizzy Wizzy - Delicate Weapon", 0)
    assert g.players[0].deck[-1].card.full_name == "Floor It"
    assert len(g.players[0].hand) == 1                       # Floor It drew 1


def test_maman_brigitte_discard_two_programs_bottom_decks_unequipped_rival():
    g = table()
    g.players[0].hand = [g._inst(mk(f"P{i}", CardType.PROGRAM), 0) for i in range(2)]
    unit(g, 1, "Bare"); unit(g, 1, "Geared", gear=[1])
    play(g, "Maman Brigitte - Spirit of Death", (0, 1))
    assert [u.inst.card.full_name for u in g.players[1].field] == ["Geared"]
    assert len(g.players[0].hand) == 0


def test_maxtac_av_swaps_gigs_without_triggering_steal():
    g = table()
    a = gig(g, 0, 6, 2); b = gig(g, 1, 8, 7)
    play(g, "MaxTac AV")
    assert b in g.players[0].gigs and a in g.players[1].gigs and b.value == 7


def test_minotaur_and_royce_street_cred_conditions():
    g = table()
    gig(g, 0, 6, 5); gig(g, 1, 6, 2)
    unit(g, 1, "Five", power=5); unit(g, 1, "Six", power=6)
    play(g, "Minotaur")
    assert [u.inst.card.full_name for u in g.players[1].field] == ["Six"]
    g = table()
    unit(g, 1, "Three", power=3)
    play(g, "Royce - Don't Call Me Simon")
    assert len(g.players[1].field) == 1                      # no more ★ than a Rival: only power 2 or less
    g = table()
    gig(g, 0, 6, 5)
    unit(g, 1, "Three", power=3)
    play(g, "Royce - Don't Call Me Simon")
    assert not g.players[1].field


def test_mox_inciters_forces_an_attack_next_turn():
    g = table()
    t = unit(g, 1, "T", power=3)
    play(g, "Mox Inciters")
    rival_turn(g)
    gig(g, 0, 6, 3)
    acts = g.legal_actions()
    assert not any(isinstance(a, Pass) for a in acts)
    g.step(Attack(0, Target("gigs")))
    end_react(g)
    assert any(isinstance(a, Pass) for a in g.legal_actions())


def test_offduty_malfini_pacifica_and_tygers_whisper():
    g = table()
    r = unit(g, 1, "R")
    m = play(g, "Offduty Malfini")
    assert r.spent and g.players[0].field[0].spent
    g = table()
    t = unit(g, 1, "T", spent=True)
    gig(g, 0, 6, 4)
    play(g, "Pacifica Netrunner")
    assert g.has_mod("cant_ready", t.inst.uid)
    g = table()
    play(g, "Tyger's Whisper", 0)
    assert g.players[0].called and sum(s.face_up for s in g.players[0].legends) == 1


def test_sandayu_spends_a_rival_unit_per_value_pair_and_attacks_units_when_lagging():
    g = table()
    gig(g, 0, 6, 3); gig(g, 0, 8, 3)
    a, b = unit(g, 1, "A"), unit(g, 1, "B")
    play(g, "Sandayu Oda - Hanako's Guardian", 0)
    assert a.spent != b.spent                                 # exactly one value-pair: one Unit spent
    sandayu = g.players[0].field[-1]
    assert sandayu.lag
    spent = [i for i, u in enumerate(g.players[1].field) if u.spent][0]
    assert Attack(len(g.players[0].field) - 1, Target("rival_unit", spent)) in g.legal_actions()
    assert Attack(len(g.players[0].field) - 1, Target("gigs")) not in g.legal_actions()


def test_viktor_pinch_equips_cyberware_from_trash_to_another_unit():
    g = table()
    other = unit(g, 0, "Other")
    g.players[0].trash = [g._inst(mk("Cyber", CardType.GEAR, cost=2, power=2), 0)]
    g.players[0].trash[0].card = type(g.players[0].trash[0].card)(**{
        **g.players[0].trash[0].card.__dict__, "traits": ("Cyberware",)})
    play(g, "Viktor Vektor - You Might Feel a Little Pinch")
    assert [gi.card.full_name for gi in other.gear] == ["Cyber"]


def test_yorinobu_unit_plays_a_unit_and_draws_on_first_arasaka_defeat():
    g = table()
    g.players[0].hand = [g._inst(mk("Cheap", cost=4), 0)]
    play(g, "Yorinobu Arasaka - Steel Dragon", 0)
    names = [u.inst.card.full_name for u in g.players[0].field]
    assert "Cheap" in names
    cheap = g.players[0].field[names.index("Cheap")]
    assert cheap.lag and g.has_mod("attack_units_lag", cheap.inst.uid)
    g = table()
    real(g, 0, "Yorinobu Arasaka - Steel Dragon")
    a1 = unit(g, 1, "A1", traits=["Arasaka"]); a2 = unit(g, 1, "A2", traits=["Arasaka"])
    from ctcg.engine.fx import defeat_unit
    defeat_unit(g, a1.inst.uid); defeat_unit(g, a2.inst.uid)
    g._pump()
    assert len(g.players[0].hand) == 1                        # only the first each turn


# ------------------------------------------------------------------------- ATTACK effects
def attack_gigs(g, i=0):
    g.step(Attack(i, Target("gigs")))


def test_dexter_unit_adjusts_on_play_and_attack_and_draws_when_defeated():
    g = table()
    gig(g, 0, 6, 3)
    play(g, "Dexter DeShawn - One Last Chance", "3 -> 4")
    assert g.players[0].gigs[0].value == 4
    g = table()
    real(g, 0, "Dexter DeShawn - One Last Chance")
    unit(g, 1, "Wall", power=9, spent=True)
    gig(g, 0, 20, 15); gig(g, 1, 6, 2)
    g.step(Attack(0, Target("rival_unit", 0)))
    answer(g, 0)                                              # attack trigger: pick an adjustment
    end_react(g)
    assert len(g.players[0].hand) == 2                        # ★ differs by 10+: draw 2 on defeat


def test_el_sombreron_pays_two_for_power_equal_to_a_max_gig():
    g = table()
    u = real(g, 0, "El Sombrerón - La Venganza Lenta")
    gig(g, 0, 8, 8); gig(g, 1, 6, 3)
    ready = sum(not e.spent for e in g.players[0].eddies)
    g.step(Attack(0, Target("gigs")))
    answer(g, 0)
    assert sum(not e.spent for e in g.players[0].eddies) == ready - 2 and g.unit_power(u) == 4 + 8


def test_evelyn_unit_draws_then_discards_if_ahead():
    g = table()
    real(g, 0, "Evelyn Parker - Scheming Siren")
    gig(g, 0, 6, 5); gig(g, 1, 6, 2)
    g.players[0].hand = [g._inst(mk("H"), 0)]
    g.step(Attack(0, Target("gigs")))
    answer(g, 0)
    assert len(g.players[0].hand) == 1


def test_goro_unit_gets_plus_five_when_all_legends_face_up():
    g = table()
    u = real(g, 0, "Goro Takemura - Losing His Way")
    gig(g, 1, 6, 2)
    for s in g.players[0].legends:
        s.face_up = True
    g.step(Attack(0, Target("gigs")))
    assert g.unit_power(u) == 4 + 5


def test_jackie_unit_power_per_even_gig_and_draw_per_odd_gig_when_defeated():
    g = table()
    u = real(g, 0, "Jackie Welles - Ride or Die Choom")
    gig(g, 0, 6, 2); gig(g, 0, 6, 4); gig(g, 0, 6, 3); gig(g, 1, 6, 2)
    unit(g, 1, "Wall", power=20, spent=True)
    g.step(Attack(0, Target("rival_unit", 0)))
    assert g.unit_power(u, True) == 8 + 4
    end_react(g)
    assert len(g.players[0].hand) == 1                        # one odd Gig


def test_panam_unit_free_call_and_attack_draw_per_face_up_legend():
    g = table()
    real(g, 0, "Panam Palmer - Strength Through Family")
    assert any(isinstance(a, Call) and a.pay == Payment() for a in g.legal_actions())
    g.players[0].legends[0].face_up = True; g.players[0].legends[1].face_up = True
    g.players[0].hand = [g._inst(mk("H"), 0)]
    gig(g, 1, 6, 2)
    g.step(Attack(0, Target("gigs")))
    assert len(g.players[0].hand) == 2                        # discarded the only card, drew 2


def test_pepe_readies_merc_legends_with_a_value_pair():
    g = table()
    real(g, 0, "Pepe Najarro - Working Doubles")
    s = legend(g, 0, "Jackie Welles - Mama's Favorite", spent=True, replace=True)
    gig(g, 0, 6, 3); gig(g, 0, 8, 3); gig(g, 1, 6, 2)
    g.step(Attack(0, Target("gigs")))
    answer(g, (0,))
    assert not s.spent


def test_placide_discards_a_program_to_bottom_deck_a_rival_unit():
    g = table()
    real(g, 0, "Placide - Voodoo Sentinel")
    unit(g, 1, "T")
    g.players[0].hand = [g._inst(mk("Pg", CardType.PROGRAM), 0)]
    gig(g, 1, 6, 2)
    g.step(Attack(0, Target("gigs")))
    answer(g, 0)
    assert not g.players[1].field


def test_sketchy_ripper_and_swordwise_huscle():
    g = table()
    real(g, 0, "Sketchy Ripper")
    gig(g, 1, 6, 2)
    stack_deck(g, 0, [mk("U"), mk("G", CardType.GEAR), mk("V")])
    g.step(Attack(0, Target("gigs")))
    assert [i.card.full_name for i in g.players[0].hand] == ["G"]
    g = table()
    real(g, 0, "Swordwise Huscle", gear=["Mantis Blades"])    # power 3 + 2 = 5
    gig(g, 1, 6, 2)
    g.step(Attack(0, Target("gigs")))
    assert len(g.players[0].hand) == 1


# ---------------------------------------------------------------------- DEFEATED effects
def test_screw_and_t_bug_defeated_effects():
    g = table()
    real(g, 0, "Screw - Lovelorn Fool")
    g.players[0].trash = [g._inst(mk("Back"), 0)]
    unit(g, 1, "Wall", power=20, spent=True)
    g.step(Attack(0, Target("rival_unit", 0)))
    end_react(g)
    assert [i.card.full_name for i in g.players[0].hand] == ["Back"]
    g = table()
    real(g, 0, "T-Bug - Amateur Philosopher")
    unit(g, 1, "Wall", power=20, spent=True)
    g.step(Attack(0, Target("rival_unit", 0)))
    end_react(g)
    assert all(s.known for s in g.players[0].legends)
    answer(g, 0)
    assert g.players[0].called


# -------------------------------------------------------------------------- END OF TURN
def test_delamain_cab_readies_an_eddie_only_if_it_stole():
    g = table()
    real(g, 0, "Delamain Cab")
    gig(g, 1, 6, 2)
    g.players[0].eddies[0].spent = True
    g.step(Attack(0, Target("gigs")))
    end_react(g)
    g.step(Pass())
    assert not g.players[0].eddies[0].spent


def test_maxtac_squadron_misty_kusanagi_muramasa_saul_roamer_end_of_turn():
    g = table()
    real(g, 0, "MaxTac Squadron", spent=True)
    s = legend(g, 0, "Goro Takemura - Vengeful Bodyguard", spent=True, replace=True)
    g.step(Pass())
    assert not s.spent
    g = table()
    k = real(g, 0, "Modded Kusanagi")
    g.step(Pass())
    assert not g.players[0].field and any(i.card.full_name == "Modded Kusanagi" for i in g.players[0].hand)
    g = table()
    m = real(g, 0, "Modded Muramasa", spent=True)
    gig(g, 1, 6, 5)
    g.step(Pass())
    assert not m.spent
    g = table()
    a = real(g, 0, "Saul Bright - Stormrider", spent=True); b = unit(g, 0, "B", spent=True); c = unit(g, 0, "C", spent=True)
    g.step(Pass())
    answer(g, (0, 1, 2))
    assert not (a.spent or b.spent or c.spent)
    g = table()
    real(g, 0, "V - Roamer of the Badlands")
    gig(g, 0, 10, 9); gig(g, 0, 12, 12)
    g.step(Pass())
    assert len(g.players[0].hand) == 1


def test_misty_end_of_turn_reveal():
    g = table()
    real(g, 0, "Misty Olszewski - Mender of Broken Spirits")
    stack_deck(g, 0, [mk("TopUnit")])
    g.players[0].eddies[0].spent = True
    g.step(Pass())
    answer(g, "Unit")
    assert [i.card.full_name for i in g.players[0].hand] == ["TopUnit"] and not g.players[0].eddies[0].spent


# -------------------------------------------------------------------- persistent attack rules
def test_cant_attack_rules():
    g = table()
    real(g, 0, "Corpo Security"); real(g, 0, "Misty Olszewski - Mender of Broken Spirits")
    gig(g, 1, 6, 2)
    assert not [a for a in g.legal_actions() if isinstance(a, Attack)]
    g = table()
    real(g, 0, "Jacked-In Voodoo Boy")
    gig(g, 1, 6, 2)
    assert not [a for a in g.legal_actions() if isinstance(a, Attack)]
    g.players[0].hand = [g._inst(mk("Pg", CardType.PROGRAM, cost=1), 0)]
    g.step([a for a in g.legal_actions() if isinstance(a, Play)][0])
    assert [a for a in g.legal_actions() if isinstance(a, Attack)]


def test_ruthless_lowlife_only_attacks_units():
    g = table()
    real(g, 0, "Ruthless Lowlife")
    gig(g, 1, 6, 2); unit(g, 1, "T", spent=True)
    kinds = {a.target.kind for a in g.legal_actions() if isinstance(a, Attack)}
    assert kinds == {"rival_unit"}


def test_nadia_attacks_gig_area_while_lagging_if_rival_has_more_gigs():
    g = table()
    real(g, 0, "Nadia - Fighting Through Grief", lag=True)
    gig(g, 1, 6, 2)
    assert Attack(0, Target("gigs")) in g.legal_actions()
    gig(g, 0, 6, 2)
    assert not [a for a in g.legal_actions() if isinstance(a, Attack)]


def test_valentino_guerrera_attacks_ready_blockers_when_ahead():
    g = table()
    real(g, 0, "Valentino Guerrera")
    unit(g, 1, "Blk", keywords=["Blocker"]); unit(g, 1, "Plain")
    assert not [a for a in g.legal_actions() if isinstance(a, Attack)]
    gig(g, 0, 6, 3)
    atk = [a for a in g.legal_actions() if isinstance(a, Attack)]
    assert [a.target.index for a in atk] == [0]


def test_mt0d12_cannot_be_blocked_when_behind_on_street_cred():
    g = table()
    real(g, 0, "MT0D12 Flathead")
    gig(g, 1, 6, 4)
    blk = unit(g, 1, "Blk", keywords=["Blocker"])
    g.step(Attack(0, Target("gigs")))
    assert Block(0) not in g.legal_actions()


def test_maxtac_suppression_team_blocks_rival_units_attacking_the_turn_they_are_played():
    g = table()
    real(g, 0, "MaxTac Suppression Team")
    rival_turn(g)
    unit(g, 1, "New", lag=True, keywords=["Adrenaline"]).entered_turn = g.turn_number
    gig(g, 0, 6, 2)
    assert not [a for a in g.legal_actions() if isinstance(a, Attack)]
    old = unit(g, 1, "Old")
    assert [a for a in g.legal_actions() if isinstance(a, Attack)]


# ------------------------------------------------------------------------------ costs
def test_cost_reductions():
    g = table()
    for v in (8, 9):
        gig(g, 0, 12, v)
    assert g.cost_of(0, g._inst(get_db().get("Octant"), 0)) == 5
    unit(g, 1, "A"); unit(g, 1, "B")
    assert g.cost_of(0, g._inst(get_db().get("MaxTac Heavy"), 0)) == 5
    g.players[0].trash = [g._inst(mk(f"T{i}"), 0) for i in range(10)]
    assert g.cost_of(0, g._inst(get_db().get("Trauma Team Operatives"), 0)) == 1


def test_viktor_drop_your_illusions_discounts_first_cyberware_gear_each_turn():
    g = table()
    real(g, 0, "Viktor Vektor - Drop Your Illusions")
    cyber = g._inst(mk("Cy", CardType.GEAR, cost=5), 0)
    cyber.card = type(cyber.card)(**{**cyber.card.__dict__, "traits": ("Cyberware",)})
    assert g.cost_of(0, cyber) == 2
    g.turn_flags[("cyber", 0)] = True
    assert g.cost_of(0, cyber) == 5


# ------------------------------------------------------------------------------- auras
def test_saul_bright_and_meredith_auras():
    g = table()
    saul = real(g, 0, "Saul Bright - Stormrider")
    other = unit(g, 0, "O", power=3)
    unit(g, 1, "T", power=1, spent=True)
    assert g.unit_power(other) == 3
    g.step(Attack(1, Target("rival_unit", 0)))
    assert g.unit_power(other) == 5 and g.unit_power(saul) == 14
    g = table()
    m = real(g, 0, "Meredith Stout - Stone Cold Corpo")
    assert g.unit_power(m) == 5 and g.unit_power(m, fighting=True) == 7


def test_johnny_unit_wins_against_corpo_and_readies_after_first_win():
    g = table()
    j = real(g, 0, "Johnny Silverhand - Never Stop Fighting")
    unit(g, 1, "Corp", power=99, traits=["Corpo"], spent=True)
    g.step(Attack(0, Target("rival_unit", 0)))
    end_react(g)
    assert not g.players[1].field and j in g.players[0].field and not j.spent


# ----------------------------------------------------------------------------- steals
def make_thief(g, name, power_gear=()):
    u = real(g, 0, name, gear=power_gear)
    return u


def steal_once(g, idx=0):
    g.step(Attack(idx, Target("gigs")))
    end_react(g)


def test_6th_street_recruits_adjusts_after_a_friendly_steal():
    g = table()
    real(g, 0, "6th Street Recruits")
    thief = unit(g, 0, "Thief", power=5)
    gig(g, 1, 6, 4)
    g.step(Attack(1, Target("gigs")))
    end_react(g)
    answer(g, 0)
    assert len(g.players[0].gigs) == 1


def test_maelstrom_goons_wraith_marauders_v_roamer_on_their_own_steals():
    g = table()
    real(g, 0, "Maelstrom Goons", gear=["Mantis Blades"])
    gig(g, 1, 6, 4)
    g.players[1].hand = [g._inst(mk("H"), 1)]
    steal_once(g)
    assert not g.players[1].hand
    g = table()
    real(g, 0, "Wraith Marauders")
    ready = unit(g, 0, "Ready", power=4, spent=True)
    gig(g, 1, 6, 4)
    steal_once(g)
    assert not ready.spent
    g = table()
    r = real(g, 0, "V - Roamer of the Badlands")
    gig(g, 1, 8, 2)
    steal_once(g)
    answer(g, "-> 7")
    assert g.players[0].gigs[0].value == 7


def test_rogue_unit_readies_eddies_when_another_unit_steals_a_cheap_gig():
    g = table()
    real(g, 0, "Rogue Amendiares - Queen of the Afterlife")
    thief = unit(g, 0, "Thief", power=9)
    gig(g, 1, 6, 4)
    for e in g.players[0].eddies[:3]:
        e.spent = True
    g.step(Attack(1, Target("gigs")))
    end_react(g)
    assert sum(not e.spent for e in g.players[0].eddies) == 7 + 2 - 0


def test_alt_unit_prevents_a_steal_by_discarding_a_matching_card():
    g = table()
    real(g, 1, "Alt Cunningham - Mother of Daemons")
    g.players[0].eddies = g.players[0].eddies
    unit(g, 0, "Thief", power=5)
    gig(g, 1, 6, 4)
    g.players[1].hand = [g._inst(mk("Four", cost=4), 1), g._inst(mk("Nine", cost=9), 1)]
    g.step(Attack(0, Target("gigs")))
    end_react(g)
    answer(g, "Four")
    assert len(g.players[1].gigs) == 1 and not g.players[0].gigs


def test_alt_unit_draws_when_an_equipped_friendly_unit_is_spent():
    g = table()
    real(g, 0, "Alt Cunningham - Mother of Daemons")
    u = unit(g, 0, "Geared", gear=[1])
    gig(g, 1, 6, 2)
    g.step(Attack(1, Target("gigs")))
    assert len(g.players[0].hand) == 1


# -------------------------------------------------------------------- spend / blocker
def test_blocker_triggers_negotiators_and_la_llorona():
    g = table()
    gig(g, 0, 6, 3)
    real(g, 0, "Augmented Negotiators")
    rival_turn(g)
    unit(g, 1, "Att", power=1)
    g.players[1].hand = [g._inst(mk("Held"), 1)]
    g.step(Attack(0, Target("gigs")))
    g.step(Block(0))
    assert not g.players[1].hand                              # "a Rival discards 1"
    g = table()
    real(g, 0, "La Llorona - Ghost of the Past")
    gig(g, 0, 6, 3)
    rival_turn(g)
    unit(g, 1, "Att", power=1)
    g.step(Attack(0, Target("gigs")))
    g.step(Block(0))
    answer(g, "3 -> 6")
    assert g.players[0].gigs[0].value == 6


def test_rita_wheeler_draws_then_discards_first_time_spent():
    g = table()
    rita = real(g, 0, "Rita Wheeler - No Stupid Questions")
    g.players[0].hand = [g._inst(mk("H"), 0)]
    gig(g, 1, 6, 2)
    g.step(Attack(0, Target("gigs")))
    answer(g, 0)
    assert len(g.players[0].hand) == 1


def test_kerry_unit_and_judy_unit_activations():
    g = table()
    real(g, 0, "Kerry Eurodyne - The Last Rockerboy")
    gig(g, 0, 10, 9)
    act = [a for a in g.legal_actions() if isinstance(a, Activate)][0]
    g.step(act)
    assert len(g.players[0].hand) == 2
    g = table()
    real(g, 0, "Judy Álvarez - Nothing to Doubt")
    stack_deck(g, 0, [mk("TopUnit", cost=1)])
    act = [a for a in g.legal_actions() if isinstance(a, Activate)][0]
    g.step(act)
    answer(g, 0)
    assert any(u.inst.card.full_name == "TopUnit" for u in g.players[0].field)


def test_rogue_unit_quick_activation_reduces_a_rival_units_power():
    g = table()
    rogue = real(g, 0, "Rogue Amendiares - Queen of the Afterlife")
    t = unit(g, 1, "T", power=10)
    act = [a for a in g.legal_actions() if isinstance(a, Activate)][0]
    g.step(act)
    assert g.unit_power(t) == 10 - 4
