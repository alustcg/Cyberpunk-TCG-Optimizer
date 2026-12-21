"""Milestone 2 Stage 1: `eddie_symbol` and `sell_tag` are independent card properties.

`sell_tag` gates SELLING: from hand to the Eddies area (shown to the opponent, then face-down).
`eddie_symbol` gates SPENDING: a card with it may be spent for 1 Eddie. Legends stay in the
Legends area, are spendable while face-down always and face-up only with the Eddie symbol, and
are never sold. Neither flag is inferred from the other or from the card type.
"""
import copy
import dataclasses
import json
import random
from pathlib import Path

import pytest

from ctcg.cards import CardType, load_cards, validate_cards
from ctcg.cards.loader import CardDB
from ctcg.engine import EddieSlot, Payment, Play, Sell
from ctcg.agents.common import determinize

from helpers import get_db, mk, table

DATA = Path(__file__).resolve().parents[1] / "data"


@pytest.fixture(scope="module")
def db():
    return load_cards(DATA)


# ------------------------------------------------------------------ R1: the loader reads it
def test_eddie_symbol_is_loaded_from_the_csv(db):
    flat = db.get("MT0D12 Flathead")
    assert flat.eddie_symbol is True and flat.sell_tag is True
    assert all(isinstance(c.eddie_symbol, bool) for c in db.cards.values())
    assert all(c.eddie_symbol and c.sell_tag for c in db.of_type(CardType.GEAR))
    assert all(c.eddie_symbol and c.sell_tag for c in db.of_type(CardType.PROGRAM))
    assert all(c.eddie_symbol for c in db.legends)
    assert not any(c.sell_tag for c in db.legends)
    assert [c.full_name for c in db.of_type(CardType.UNIT) if c.eddie_symbol] == ["MT0D12 Flathead"]


# ------------------------------------------------------------------ R3: the properties
def test_pay_and_sell_follow_their_own_flags():
    for t in (CardType.UNIT, CardType.GEAR, CardType.PROGRAM):
        sellable_only = mk("SellOnly", t, eddie_symbol=False, sell_tag=True)
        assert sellable_only.can_be_sold_from_hand
        assert not sellable_only.can_pay_while_face_up and not sellable_only.can_pay_while_face_down
        payable_only = mk("PayOnly", t, eddie_symbol=True, sell_tag=False)
        assert not payable_only.can_be_sold_from_hand
        assert payable_only.can_pay_while_face_up and payable_only.can_pay_while_face_down
    lg = mk("Legend", CardType.LEGEND, cost=None, power=1, eddie_symbol=False, sell_tag=True)
    assert not lg.can_be_sold_from_hand          # Legends are never sold, even with a Sell Tag
    assert lg.can_pay_while_face_down            # ...and a face-down Legend is always spendable
    assert not lg.can_pay_while_face_up          # ...but face-up only with the Eddie symbol


def test_every_flag_combination_is_independent():
    for t in (CardType.LEGEND, CardType.UNIT, CardType.GEAR, CardType.PROGRAM):
        for eddie_symbol in (False, True):
            for sell_tag in (False, True):
                c = mk(f"C-{t.value}-{eddie_symbol}-{sell_tag}", t,
                       eddie_symbol=eddie_symbol, sell_tag=sell_tag)
                assert c.can_be_sold_from_hand == (sell_tag and t != CardType.LEGEND)
                assert c.can_pay_while_face_down == (t == CardType.LEGEND or eddie_symbol)
                assert c.can_pay_while_face_up == eddie_symbol


def test_payable_not_sellable_and_the_inverse():
    payable_only = mk("PayOnly", CardType.UNIT, eddie_symbol=True, sell_tag=False)
    assert payable_only.can_pay_while_face_down and not payable_only.can_be_sold_from_hand
    sellable_only = mk("SellOnly", CardType.UNIT, eddie_symbol=False, sell_tag=True)
    assert sellable_only.can_be_sold_from_hand and not sellable_only.can_pay_while_face_up


# ------------------------------------------------------------------ R4: the engine honours it
def test_a_face_up_legend_without_the_eddie_symbol_cannot_pay():
    g = table()
    ps = g.players[0]
    ps.eddies = []
    for s in ps.legends:
        s.spent = False
    ps.legends[0].inst.card = mk(ps.legends[0].inst.card.full_name, CardType.LEGEND, cost=None,
                                 power=1, sell_tag=False, eddie_symbol=False)
    ps.legends[0].face_up = True
    assert g.payments(0, 3) == []                                     # only two of the three can pay
    assert g.payments(0, 2) == [Payment(0, (1, 2))]


def test_eddies_area_cards_without_the_symbol_cannot_be_spent():
    g = table()
    ps = g.players[0]
    ps.eddies = [EddieSlot(g._inst(mk("NoSymbol", eddie_symbol=False), 0))]
    for s in ps.legends:
        s.spent = True
    assert g.payments(0, 1) == []                                     # in the Eddies area, but no symbol
    ps.eddies.append(EddieSlot(g._inst(mk("WithSymbol"), 0)))
    assert g.payments(0, 1) == [Payment(1, ())]                       # the symbol-bearing one pays


def test_a_sellable_unit_without_the_symbol_is_sold_but_never_spent():
    g = table()
    ps = g.players[0]
    ps.eddies = []
    for s in ps.legends:
        s.spent = True
    card = mk("Sellable", CardType.UNIT, eddie_symbol=False, sell_tag=True)
    ps.hand = [g._inst(card, 0)]
    sells = [a for a in g.legal_actions() if isinstance(a, Sell)]
    assert len(sells) == 1
    g.step(sells[0])
    assert len(ps.eddies) == 1 and not ps.eddies[0].spent            # "sold": hand -> Eddies area
    assert g.payments(0, 1) == []                                     # ...but it can never be "spent"


def test_pay_consumes_only_the_symbol_bearing_eddie_mixed_order():
    """D1 regression: a symbolless Eddie-area card must never be consumed as an Eddie,
    even when it sits before the only spendable card."""
    g = table()
    ps = g.players[0]
    no_sym = EddieSlot(g._inst(mk("NoSymbol", eddie_symbol=False, sell_tag=True), 0))
    with_sym = EddieSlot(g._inst(mk("WithSymbol", eddie_symbol=True, sell_tag=True), 0))
    ps.eddies = [no_sym, with_sym]
    for s in ps.legends:
        s.spent = True
    ps.hand = [g._inst(mk("Cheap", cost=1), 0)]
    pay = [a for a in g.legal_actions() if isinstance(a, Play)][0]
    assert pay.pay.eddies == 1
    g.step(pay)
    assert no_sym.spent is False                        # the symbolless card is untouched
    assert with_sym.spent is True                       # ...the symbol-bearing one was consumed
    assert g.payments(0, 1) == []                       # a further payment cannot use the symbolless card


def test_pay_consumes_only_the_symbol_bearing_eddie_reverse_order():
    """D1 regression (inverse slot order): consumption honours the symbol regardless of order."""
    g = table()
    ps = g.players[0]
    with_sym = EddieSlot(g._inst(mk("WithSymbol", eddie_symbol=True, sell_tag=True), 0))
    no_sym = EddieSlot(g._inst(mk("NoSymbol", eddie_symbol=False, sell_tag=True), 0))
    ps.eddies = [with_sym, no_sym]
    for s in ps.legends:
        s.spent = True
    ps.hand = [g._inst(mk("Cheap", cost=1), 0)]
    pay = [a for a in g.legal_actions() if isinstance(a, Play)][0]
    assert pay.pay.eddies == 1
    g.step(pay)
    assert with_sym.spent is True
    assert no_sym.spent is False
    assert g.payments(0, 1) == []


def test_pay_still_uses_a_face_down_legend_when_the_eddie_slot_lacks_the_symbol():
    """The separate face-down Legend payment route is untouched by the symbol gate."""
    g = table()
    ps = g.players[0]
    ps.eddies = [EddieSlot(g._inst(mk("NoSymbol", eddie_symbol=False, sell_tag=True), 0))]
    ps.legends[0].spent = False
    for s in ps.legends[1:]:
        s.spent = True
    assert not ps.legends[0].face_up and not ps.legends[0].known     # a face-down Legend the owner has not looked at
    ps.hand = [g._inst(mk("Cheap", cost=1), 0)]
    pay = [a for a in g.legal_actions() if isinstance(a, Play)][0]
    assert pay.pay == Payment(0, (0,))                               # the Legend pays, not the symbolless Eddie
    g.step(pay)
    assert ps.eddies[0].spent is False
    assert ps.legends[0].spent is True


def test_flathead_full_pipeline_sell_then_spend(db):
    g = table()
    ps = g.players[0]
    ps.eddies = []
    for s in ps.legends:
        s.spent = True
    flat = db.get("MT0D12 Flathead")
    assert flat.sell_tag and flat.eddie_symbol                        # the one real card with both
    ps.hand = [g._inst(flat, 0), g._inst(mk("Cheap", cost=1), 0)]
    g.step([a for a in g.legal_actions() if isinstance(a, Sell)][0])
    assert len(ps.eddies) == 1
    pay = [a for a in g.legal_actions() if isinstance(a, Play)][0]
    assert pay.pay.eddies == 1
    g.step(pay)
    assert ps.eddies[0].spent and ps.field                            # sold, then spent for 1 Eddie


def test_legends_are_never_sold_into_the_eddies_area(db):
    g = table()
    ps = g.players[0]
    assert not any(c.can_be_sold_from_hand for c in db.legends)
    for c in db.legends:
        ps.hand.append(g._inst(c, 0))
    assert not [a for a in g.legal_actions() if isinstance(a, Sell)]


# ------------------------------------------------------------------ G1: resource refresh
def test_refresh_re_readies_spent_eddies_and_legends_but_never_makes_symbolless_cards_payable():
    g = table()
    ps = g.players[0]
    sym = EddieSlot(g._inst(mk("WithSymbol", eddie_symbol=True, sell_tag=True), 0))
    no_sym = EddieSlot(g._inst(mk("NoSymbol", eddie_symbol=False, sell_tag=True), 0))
    ps.eddies = [sym, no_sym]
    ps.legends[0].spent = False
    for s in ps.legends[1:]:
        s.spent = True
    assert not ps.legends[0].face_up and not ps.legends[0].known
    ps.hand = [g._inst(mk("CostTwo", cost=2), 0)]
    pay = [a for a in g.legal_actions() if isinstance(a, Play)][0]
    assert pay.pay == Payment(1, (0,))            # the symbol Eddie + the face-down Legend; the symbolless card is skipped
    g.step(pay)
    assert sym.spent and ps.legends[0].spent and not no_sym.spent
    g.turn_number = 2                             # past the first-turn rule under which spent Legends stay spent
    g._turn_ready(0)                              # the ready step (8.6.3)
    assert not sym.spent                          # a legitimately spent Eddie is available again next turn
    assert not ps.legends[0].spent                # face-down Legends refresh; their payment route is intact
    assert g.payments(0, 4) == [Payment(1, (0, 1, 2))]   # symbol Eddie + refreshed Legends, symbolless slot still skipped
    g._pay(0, Payment(1, (0, 1, 2)))
    assert not no_sym.spent                       # consuming the payment never touches the symbolless card
    assert g.payments(0, 1) == []                 # only the symbolless card is left unspent: it cannot be paid


# ------------------------------------------------------------------ R2: the field survives transformations
def test_eddie_symbol_survives_copy_and_clone():
    c = mk("Sym", eddie_symbol=True)
    assert copy.deepcopy(c) is c and c.eddie_symbol is True
    g = table()
    ps = g.players[0]
    ps.hand.append(g._inst(mk("HandCard", eddie_symbol=False, sell_tag=True), 0))
    ps.eddies.append(EddieSlot(g._inst(mk("EddieNoSym", eddie_symbol=False), 0)))
    ps.legends[0].inst.card = mk("L", CardType.LEGEND, cost=None, power=1, sell_tag=False,
                                 eddie_symbol=False)
    g2 = g.clone()
    assert g2.players[0].hand[-1].card.eddie_symbol is False
    assert g2.players[0].eddies[-1].inst.card.eddie_symbol is False
    assert g2.players[0].legends[0].inst.card.eddie_symbol is False
    assert g2.players[0].legends[1].inst.card.eddie_symbol is True    # real data still True


def test_eddie_symbol_stays_with_the_card_through_determinization():
    g = table()
    ps = g.players[0]
    ps.legends[0].inst.card = mk("L", CardType.LEGEND, cost=None, power=1, sell_tag=False,
                                 eddie_symbol=False)
    before = sorted((s.inst.card.full_name, s.inst.card.eddie_symbol) for s in ps.legends)
    g2 = determinize(g, 0, random.Random(7))
    after = sorted((s.inst.card.full_name, s.inst.card.eddie_symbol) for s in g2.players[0].legends)
    assert after == before                                            # re-sampled slots, symbols intact


# ------------------------------------------------------------------ R5: validation
def _synth_db(cards):
    return CardDB(cards={c.card_id: c for c in cards},
                  by_full_name={c.full_name.lower(): c for c in cards})


def test_validate_cards_errors_on_malformed_eddie_symbol():
    bad = dataclasses.replace(mk("Bad"), raw={"eddie_symbol": "MAYBE"})
    errs = [i for i in validate_cards(_synth_db([bad])) if i.severity == "error" and "eddie_symbol" in i.message]
    assert errs


def test_validate_cards_errors_when_the_loaded_value_disagrees_with_the_csv():
    bad = dataclasses.replace(mk("Mismatch"), raw={"eddie_symbol": "FALSE"})   # loaded as True by mk()
    errs = [i for i in validate_cards(_synth_db([bad])) if i.severity == "error" and "eddie_symbol" in i.message]
    assert errs


def test_validate_cards_errors_on_a_non_bool_eddie_symbol():
    bad = dataclasses.replace(mk("BadBool"), eddie_symbol="yes")
    errs = [i for i in validate_cards(_synth_db([bad])) if i.severity == "error" and "eddie_symbol" in i.message]
    assert errs


def test_validate_cards_passes_well_formed_constructed_cards():
    good = [mk("GoodTrue", eddie_symbol=True), mk("GoodFalse", eddie_symbol=False)]
    assert not [i for i in validate_cards(_synth_db(good)) if i.severity == "error" and "eddie_symbol" in i.message]


def test_divergence_from_expectations_is_a_warning_only(tmp_path):
    db = get_db()
    flat = db.get("MT0D12 Flathead")
    exp_file = tmp_path / "eddie_expectations.json"
    exp_file.write_text(json.dumps({
        flat.full_name: {"eddie_symbol": True, "sell_tag": False},    # sell_tag diverges from the data
        "No Such Card": {"eddie_symbol": True},
    }), encoding="utf-8")
    issues = validate_cards(db, None, exp_file)
    div = [i for i in issues if i.card == flat.full_name and "expectations say" in i.message]
    assert [i for i in div if "sell_tag" in i.message]                # flagged...
    assert not [i for i in div if "eddie_symbol" in i.message]        # ...but the matching flag is not
    assert all(i.severity == "warning" for i in div)                  # ...and only as warnings
    assert any("No Such Card" in i.card and "not found" in i.message for i in issues)


def test_matching_expectations_raise_no_divergence(tmp_path):
    db = get_db()
    flat = db.get("MT0D12 Flathead")
    exp_file = tmp_path / "eddie_expectations.json"
    exp_file.write_text(json.dumps({flat.full_name: {"eddie_symbol": flat.eddie_symbol,
                                                     "sell_tag": flat.sell_tag}}), encoding="utf-8")
    issues = validate_cards(db, None, exp_file)
    assert not [i for i in issues if "expectations say" in i.message]


def test_expectations_are_never_inferred_from_card_type(tmp_path):
    db = get_db()
    unit = next(c for c in db.of_type(CardType.UNIT) if not c.eddie_symbol)
    exp_file = tmp_path / "eddie_expectations.json"
    exp_file.write_text(json.dumps({unit.full_name: {"eddie_symbol": True}}), encoding="utf-8")
    issues = validate_cards(db, None, exp_file)
    assert any(i.severity == "warning" and unit.full_name in i.card and "eddie_symbol" in i.message
               for i in issues)


def test_a_missing_expectations_file_is_ignored(tmp_path):
    db = get_db()
    issues = validate_cards(db, None, tmp_path / "absent.json")
    assert not [i for i in issues if "expectations" in i.message]
