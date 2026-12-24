"""Milestone 3, Package 1 — the competitive text-deck importer (ctcg.cards.textdeck).

The 27 EOR 2026 Chicago originals are read *in place* (never copied, renamed or
rewritten).  The suite verifies: resolution through the strict three-rung ladder,
deck sizes, legality via the existing ``validate_deck``, the four known anomalies
(preserved, not repaired), typed error behaviour on malformed input, deterministic
parsing, JSON round-trip and that the on-disk source hashes are untouched.
"""
import hashlib
from pathlib import Path

import pytest

from ctcg.cards import load_cards
from ctcg.cards.textdeck import (
    CardResolver, DeckFormatError, ParsedDeck, UnresolvedCardError,
    build_pool_manifest, load_pool, parse_deck_file, verify_pool_manifest,
)
from helpers import mk

DATA = Path(__file__).resolve().parents[1] / "data"
POOL = DATA / "training_data" / "eor2026" / "chicago"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.fixture(scope="module")
def db():
    return load_cards(DATA)


@pytest.fixture(scope="module")
def pool_decks(db):
    return load_pool(POOL, db)


# ---------------------------------------------------------------- pool contents
def test_pool_has_27_decks(pool_decks):
    assert len(pool_decks) == 27
    assert len({d.filename for d in pool_decks}) == 27


def test_formats_split_20_a_7_b(pool_decks):
    a = [d for d in pool_decks if d.format == "A"]
    b = [d for d in pool_decks if d.format == "B"]
    assert len(a) == 20 and len(b) == 7


def test_all_decks_legal(pool_decks, db):
    for d in pool_decks:
        assert d.issues(db) == [], f"{d.filename}: {d.issues(db)}"


def test_sizes(pool_decks):
    for d in pool_decks:
        assert 40 <= d.main_size <= 50, d.filename
        assert d.sideboard_size == 7, d.filename
    assert sum(1 for d in pool_decks if d.main_size == 40) == 26
    assert [d.filename for d in pool_decks if d.main_size == 41] == ["# Y Y B - SumoTurnip.deck"]


def test_three_legends_each_count_one(pool_decks):
    for d in pool_decks:
        legends = d.legend_lines
        assert len(legends) == 3, d.filename
        assert all(l.count == 1 for l in legends), d.filename
        assert len({l.card_id for l in legends}) == 3, d.filename


def test_source_hashes_preserved(pool_decks):
    """Parsing is read-only: every recorded sha256 matches the untouched file on disk."""
    for d in pool_decks:
        assert d.sha256 == _sha256(POOL / d.filename)


def test_first_line_and_header(pool_decks):
    for d in pool_decks:
        raw = (POOL / d.filename).read_text(encoding="utf-8").splitlines()
        first_nonblank = next(l.strip() for l in raw if l.strip())
        assert d.first_line == first_nonblank
        assert d.header_line_no == 1
        assert len(d.header_colours) == 3, d.filename


# ------------------------------------------------------- known Chicago anomalies
def test_anomaly_a1_phirip_header_colours(pool_decks, db):
    d = next(x for x in pool_decks if "phirip" in x.filename)
    assert d.header_colours == ["R", "R", "G"]          # as printed — preserved, not corrected
    actual = {db.cards[l.card_id].ram_colour.value for l in d.legend_lines}
    assert actual == {"Red", "Green", "Green"}          # the deck's actual legends
    # the deck is still judged by its actual legends and remains legal
    assert d.issues(db) == []


def test_anomaly_a2_ryan_miles_filename(pool_decks):
    names = [d.filename for d in pool_decks]
    assert "# B B G - Ryan Miles.deck" in names                     # now carries the '# ' prefix
    assert sum(1 for n in names if n.startswith("# ")) == 27        # all 27 filenames carry it
    d = next(x for x in pool_decks if "Ryan Miles" in x.filename)
    assert d.header_name == "Ryan Miles"                            # header itself is well-formed


def test_anomaly_a3_keagan_header_name(pool_decks):
    d = next(x for x in pool_decks if "Keagan" in x.filename)
    assert d.header_name is None                                    # name only in the filename
    assert d.first_line == "# G G Y"


def test_anomaly_a4_sumoturnip_main_41(pool_decks, db):
    d = next(x for x in pool_decks if "SumoTurnip" in x.filename)
    assert d.main_size == 41                                        # legal (40-50), recorded not corrected
    assert d.issues(db) == []


# ------------------------------------------------------------- resolution ladder
def test_resolution_counts_reproducible(pool_decks):
    """Per-deck rung usage matches the audited inventory (copy-counted)."""
    expected = {
        "# B B G - HomieChan.deck": {"exact": 39, "exact2": 0, "canon": 11},
        "# B G G - LuvSic.deck":    {"exact": 35, "exact2": 15, "canon": 0},
        "# R R G - phirip.deck":    {"exact": 32, "exact2": 18, "canon": 0},
        "# G G Y - PlusTwo_Keagan.deck": {"exact": 41, "exact2": 0, "canon": 9},
    }
    for d in pool_decks:
        if d.filename in expected:
            assert d.resolution_counts() == expected[d.filename], d.filename
    # every deck resolves entirely through the ladder — nothing left unresolved
    assert all(sum(d.resolution_counts().values()) > 0 for d in pool_decks)


def test_resolution_rungs_used_match_source_separators(pool_decks):
    """Format B (em-dash + set codes) needs exact2; Format A (colon) resolves on canon rung."""
    for d in pool_decks:
        if d.format == "B":
            assert d.resolution_counts()["exact2"] > 0, d.filename
        else:
            assert d.resolution_counts()["exact2"] == 0, d.filename


def test_resolver_exact_beats_canon_collision():
    from ctcg.cards.loader import CardDB
    cards = [mk("Test Card - Alpha"), mk("Test Card: Alpha")]   # identical canonical key, two printings
    db = CardDB(cards={c.card_id: c for c in cards},
                by_full_name={c.full_name.lower(): c for c in cards})
    r = CardResolver(db)
    # exact rung wins even though both cards collide canonically
    cid, rung = r.resolve("Test Card - Alpha")
    assert rung == "exact" and cid == "test card - alpha"
    # a name that is not stored exactly must then fail: the canonical key is ambiguous
    with pytest.raises(UnresolvedCardError) as e:
        r.resolve("TEST CARD: alpha (XYZ)")
    assert len(e.value.candidates) == 2


def test_resolver_unknown_card_is_typed_error():
    from ctcg.cards.loader import CardDB
    card = mk("Only Card")
    db = CardDB(cards={"only card": card}, by_full_name={"only card": card})
    with pytest.raises(UnresolvedCardError) as e:
        CardResolver(db).resolve("Not A Card (ABC)")
    assert e.value.candidates == ()


# ----------------------------------------------------------- deterministic parse
def test_deterministic_parse(pool_decks, db):
    for d in pool_decks:
        again = parse_deck_file(POOL / d.filename, db)
        assert again.to_dict() == d.to_dict(), d.filename


def test_json_round_trip(pool_decks):
    for d in pool_decks:
        assert ParsedDeck.from_dict(d.to_dict()) == d, d.filename


def test_to_deck_matches_composition(pool_decks, db):
    from ctcg.cards import validate_deck
    for d in pool_decks:
        deck = d.to_deck()
        assert deck.legends == [l.card_id for l in d.legend_lines]
        assert sum(deck.main.values()) == d.main_size
        assert sum(deck.sideboard.values()) == d.sideboard_size
        # and the converted deck passes the existing legality gate
        assert validate_deck(deck, db) == []


# ------------------------------------------------------------ typed error paths
@pytest.fixture()
def synth_db():
    from ctcg.cards.loader import CardDB
    cards = [mk("Only Card"), mk("Unit One")]
    return CardDB(cards={c.card_id: c for c in cards},
                  by_full_name={c.full_name.lower(): c for c in cards})


def _write(tmp_path: Path, name: str, body: str) -> Path:
    p = tmp_path / name
    p.write_text(body, encoding="utf-8")
    return p


def test_bad_header_rejected(tmp_path, synth_db):
    with pytest.raises(DeckFormatError):
        parse_deck_file(_write(tmp_path, "x.deck", "// Legends\n1 Only Card\n"), synth_db)


def test_card_before_section_rejected(tmp_path, synth_db):
    with pytest.raises(DeckFormatError):
        parse_deck_file(_write(tmp_path, "x.deck", "# R R G - t\n1 Only Card\n// Legends\n"), synth_db)


def test_unknown_section_rejected(tmp_path, synth_db):
    with pytest.raises(DeckFormatError):
        parse_deck_file(_write(tmp_path, "x.deck", "# R R G - t\n// Vamps (3)\n1 Only Card\n"), synth_db)


def test_zero_copy_rejected(tmp_path, synth_db):
    with pytest.raises(DeckFormatError):
        parse_deck_file(_write(tmp_path, "x.deck", "# R R G - t\n// Legends\n0 Only Card\n"), synth_db)


def test_duplicate_legends_rejected(tmp_path, synth_db):
    with pytest.raises(DeckFormatError):
        parse_deck_file(_write(tmp_path, "x.deck",
                               "# R R G - t\n// Legends\n1 Only Card\n// Legends (3)\n1 Only Card\n"), synth_db)


def test_empty_file_rejected(tmp_path, synth_db):
    with pytest.raises(DeckFormatError):
        parse_deck_file(_write(tmp_path, "x.deck", ""), synth_db)


def test_unresolved_card_carries_line_number(tmp_path, synth_db):
    p = _write(tmp_path, "x.deck", "# R R G - t\n// Legends\n1 Only Card\n// Main Deck\n1 Not A Card\n")
    with pytest.raises(UnresolvedCardError) as e:
        parse_deck_file(p, synth_db)
    assert e.value.line_no == 5 and e.value.filename == "x.deck"


def test_pool_directory_must_exist(synth_db):
    with pytest.raises(DeckFormatError):
        load_pool(POOL.parent / "does_not_exist", synth_db)


def test_pool_loader_sorts_and_skips_nothing(synth_db, db, pool_decks):
    again = load_pool(POOL, db)
    assert [d.filename for d in again] == sorted(d.filename for d in pool_decks)


# -------------------------------------------------------------------- manifest
def test_manifest_builds_and_verifies(db, tmp_path):
    manifest = build_pool_manifest(POOL, DATA)
    assert manifest["holdout_status"] == "development_benchmark"
    assert manifest["pool_stats"]["decks"] == 27
    assert manifest["pool_stats"]["format_a"] == 20
    assert manifest["pool_stats"]["format_b"] == 7
    assert sum(1 for e in manifest["decks"] if e["legal"]) == 27
    out = tmp_path / "manifest.json"
    from ctcg.cards.textdeck import write_pool_manifest
    write_pool_manifest(manifest, out)
    assert verify_pool_manifest(out, DATA) == []


def test_manifest_anomaly_flags():
    manifest = build_pool_manifest(POOL, DATA)
    flags = {e["filename"]: e["anomalies"] for e in manifest["decks"]}
    assert "header_colours_mismatch_actual" in flags["# R R G - phirip.deck"]
    assert "header_missing_player_name" in flags["# G G Y - PlusTwo_Keagan.deck"]
    assert "main_size_41_not_40" in flags["# Y Y B - SumoTurnip.deck"]
    # the other 24 decks carry no structural anomaly flags
    others = [f for f in flags if f not in ("# R R G - phirip.deck", "# G G Y - PlusTwo_Keagan.deck",
                                            "# Y Y B - SumoTurnip.deck")]
    assert len(others) == 24
    assert all(flags[f] == [] for f in others), {f: flags[f] for f in others if flags[f]}
