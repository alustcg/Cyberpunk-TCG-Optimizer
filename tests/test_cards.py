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
