from pathlib import Path
import pytest
from ctcg.cards import load_cards, validate_cards, Deck, validate_deck, Colour, CardType

DATA = Path(__file__).resolve().parents[1] / "data"


@pytest.fixture(scope="module")
def db():
    return load_cards(DATA)


def test_counts(db):
    assert len(db) == 150
    assert len(db.legends) == 26


def test_no_errors(db):
    assert [i for i in validate_cards(db) if i.severity == "error"] == []


def test_name_split(db):
    c = db.get("Adam Smasher - Ender of Legends")
    assert (c.name, c.subtitle) == ("Adam Smasher", "Ender of Legends")
    assert c.ram_colour == Colour.RED and c.cost == 9 and "Go Solo" in c.keywords


def test_gear_modifier(db):
    assert db.get("Adrenaline Converter").power == 3


def test_ram_limits_and_copies(db):
    legends = [c.full_name for c in db.legends[:3]]
    green = [c for c in db.cards.values() if c.card_type == CardType.UNIT and c.ram_value == 1]
    deck = Deck(legends=legends, main={green[0].full_name: 4})
    codes = {i.code for i in validate_deck(deck, db)}
    assert "COPY_LIMIT" in codes and "MAIN_SIZE" in codes and "SIDEBOARD_SIZE" not in codes


def test_duplicate_legend_name(db):
    lg = db.legends[0].full_name
    assert "LEGEND_DUPLICATE_NAME" in {i.code for i in validate_deck(Deck([lg, lg, lg]), db)}


def test_sell_tags_come_from_the_csv(db):
    from ctcg.cards import CardType
    tagged_units = [c.full_name for c in db.of_type(CardType.UNIT) if c.sell_tag]
    assert tagged_units == ["MT0D12 Flathead"]
    assert all(c.sell_tag for c in db.of_type(CardType.PROGRAM) + db.of_type(CardType.GEAR))
    assert not any(c.sell_tag for c in db.legends)
    flat = db.get("MT0D12 Flathead")
    assert flat.can_be_sold_from_hand and flat.has_sell_tag
    assert not any(c.can_be_sold_from_hand for c in db.legends)
    assert all(c.can_pay_while_face_up for c in db.legends)          # spendable, though not sellable


# --------------------------------------------------------------------------- sideboard sizes 0-7
def _legal_deck_with_sideboard(db: "object", side_size: int) -> Deck:
    """Build a minimal legal deck with exactly `side_size` sideboard cards."""
    from ctcg.cards.deckgen import random_deck
    import random
    rng = random.Random(42)
    return random_deck(db, rng, 40, side_size)


def test_sideboard_size_zero_is_legal(db):
    d = _legal_deck_with_sideboard(db, 0)
    assert sum(d.sideboard.values()) == 0
    assert validate_deck(d, db) == []


def test_sideboard_sizes_1_to_6_are_legal(db):
    for n in range(1, 7):
        d = _legal_deck_with_sideboard(db, n)
        assert sum(d.sideboard.values()) == n, f"sideboard should have {n} cards"
        assert validate_deck(d, db) == [], f"sideboard size {n} must be legal"


def test_sideboard_size_seven_is_legal(db):
    d = _legal_deck_with_sideboard(db, 7)
    assert sum(d.sideboard.values()) == 7
    assert validate_deck(d, db) == []


def test_sideboard_size_eight_is_rejected(db):
    d = _legal_deck_with_sideboard(db, 7)
    # Add one more card to push the sideboard to 8
    pool = [c for c in db.cards.values() if c.card_type != CardType.LEGEND
            and c.ram_colour is not None and c.ram_value is not None]
    existing = set(d.sideboard.keys())
    extra = next(c for c in pool if c.full_name not in existing)
    d.sideboard[extra.full_name] = 1
    codes = {i.code for i in validate_deck(d, db)}
    assert "SIDEBOARD_SIZE" in codes


def test_sideboard_size_over_eight_is_rejected(db):
    d = _legal_deck_with_sideboard(db, 7)
    pool = [c for c in db.cards.values() if c.card_type != CardType.LEGEND
            and c.ram_colour is not None and c.ram_value is not None]
    for c in pool:
        if c.full_name not in d.sideboard and c.full_name not in d.main:
            d.sideboard[c.full_name] = 1
            d.sideboard[c.full_name] = 2  # push to 9 total
            break
    codes = {i.code for i in validate_deck(d, db)}
    assert "SIDEBOARD_SIZE" in codes


def test_sideboard_other_rules_preserved(db):
    """Even with variable sideboard sizes, the other legality rules still apply."""
    d = _legal_deck_with_sideboard(db, 7)
    # Inject a Legend into the sideboard -> should be flagged
    legend = db.legends[0].full_name
    d.sideboard[legend] = 1
    codes = {i.code for i in validate_deck(d, db)}
    assert "LEGEND_IN_SIDEBOARD" in codes


def test_sideboard_copy_limit_still_enforced(db):
    """A card with 3 copies in main + 1 in sideboard = 4 total, should be flagged."""
    d = _legal_deck_with_sideboard(db, 7)
    # Pick a card that is in the main deck and add a 4th copy to sideboard
    main_card = next(iter(d.main))
    # Remove one copy from main to make room, then add 3 to sideboard (total 4)
    d.main[main_card] = d.main.get(main_card, 0) - 1
    d.sideboard[main_card] = d.sideboard.get(main_card, 0) + 3
    codes = {i.code for i in validate_deck(d, db)}
    assert "COPY_LIMIT" in codes


def test_image_paths_use_the_data_card_images_folder(db, tmp_path):
    card = db.get("MT0D12 Flathead")
    assert card.image_file.startswith("../../raw/")                    # the CSV still holds the old path
    assert db.image_path(card) == DATA / "card_images" / Path(card.image_file).name
    imgs = tmp_path / "card_images"
    imgs.mkdir()
    import struct, zlib
    def fake_png(w, h):
        ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
        return b"\x89PNG\r\n\x1a\n" + struct.pack(">I", 13) + b"IHDR" + ihdr + struct.pack(">I", zlib.crc32(b"IHDR" + ihdr))
    cards = list(db.cards.values())
    for c in cards[:-2]:
        (imgs / Path(c.image_file).name).write_bytes(fake_png(733, 1024))
    (imgs / Path(cards[-2].image_file).name).write_bytes(fake_png(100, 100))     # wrong size
    db2 = load_cards(DATA, image_dir=imgs)
    msgs = [i.message for i in validate_cards(db2) if "image" in i.message]
    assert sum("image not found" in m for m in msgs) == 1              # exactly the one card without a file
    assert sum("expected (733, 1024)" in m for m in msgs) == 1         # and one with the wrong dimensions
