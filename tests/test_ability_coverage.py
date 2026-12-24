"""Stage 4 (R23–R27) tests — parser section.

Covers the approved ``git status --porcelain=v1 -z`` parser specification
(exact constant sets, strict byte parsing, two-path consumption, the single
allowed transient, fail-closed behaviour, strict UTF-8 serialisation), with
integration tests against real ``git`` output; the four-state auditor (R23);
the R24 fail-loud execution gate (pure ``gate`` decisions, the engine
``Game.new(coverage_ctx=...)`` wiring, and the optimiser task-threading
paths), and the R25–R27 behaviour tests (Go Solo / Blocker through the
shared keyword mechanics, the Deadman Transmitter defeat replacement,
Mantis Blades +2 power, and the R27 banned card ``TST-BAN-001``), all
driven against the real ``data/`` card database.
"""
import json
import subprocess
from pathlib import Path

import pytest

from ctcg.coverage.ability_coverage import (
    ALLOWED_TRANSIENT,
    GIT_STATUS_CMD,
    TWO_PATH_CODES,
    VALID_CODES,
    DirtyEntry,
    GitStatusError,
    capture_git_dirty,
    effective_dirty,
    is_tree_clean,
    parse_porcelain_v1,
    serialize_dirty,
)


def rec(status: bytes, path: bytes) -> bytes:
    """Build one NUL-terminated porcelain v1 record: two status bytes, one
    separator space, the path."""
    assert len(status) == 2
    return status + b" " + path + b"\0"


# ---------------------------------------------------------------------------
# Approved constant sets (exact values)
# ---------------------------------------------------------------------------

def test_valid_codes_are_exactly_the_33_approved_combinations():
    expected = frozenset({
        b" M", b" T", b" D", b" R", b" C",
        b"M ", b"MM", b"MT", b"MD",
        b"T ", b"TM", b"TT", b"TD",
        b"A ", b"AM", b"AT", b"AD", b"AU", b"AA",
        b"D ", b"DD", b"DU",
        b"R ", b"RM", b"RT", b"RD",
        b"C ", b"CM", b"CT", b"CD",
        b"UD", b"UA", b"UU",
    })
    assert VALID_CODES == expected
    assert len(VALID_CODES) == 33
    assert b"??" not in VALID_CODES


def test_two_path_codes_are_exactly_the_10_approved_combinations():
    expected = frozenset({
        b"R ", b"RM", b"RT", b"RD",
        b"C ", b"CM", b"CT", b"CD",
        b" R", b" C",
    })
    assert TWO_PATH_CODES == expected
    assert len(TWO_PATH_CODES) == 10
    # The worktree rename/copy cases must not be omitted.
    assert b" R" in TWO_PATH_CODES and b" C" in TWO_PATH_CODES
    assert TWO_PATH_CODES <= VALID_CODES


def test_allowed_transient_is_exactly_one_approved_entry():
    assert ALLOWED_TRANSIENT == frozenset({(b"??", b"data/coverage/last_run.xml")})


def test_approved_command_is_porcelain_v1_nul_delimited():
    assert GIT_STATUS_CMD == (
        "git", "status", "--porcelain=v1", "-z", "--untracked-files=all")


# ---------------------------------------------------------------------------
# parse_porcelain_v1 — unit tests on hand-built byte streams
# ---------------------------------------------------------------------------

def test_empty_output_yields_empty_tuple():
    assert parse_porcelain_v1(b"") == ()


@pytest.mark.parametrize("code", sorted(VALID_CODES))
def test_every_valid_code_parses(code):
    data = rec(code, b"cards/Legend.csv")
    if code in TWO_PATH_CODES:
        data += b"cards/old_Legend.csv\0"
    entry = parse_porcelain_v1(data)
    if code in TWO_PATH_CODES:
        assert entry == (
            DirtyEntry(code, b"cards/Legend.csv", b"cards/old_Legend.csv"),)
    else:
        assert entry == (DirtyEntry(code, b"cards/Legend.csv", None),)


@pytest.mark.parametrize("code", sorted(TWO_PATH_CODES))
def test_every_two_path_code_consumes_its_source(code):
    data = rec(code, b"new/Legend.csv") + b"old/Legend.csv\0"
    entry = parse_porcelain_v1(data)
    assert entry == (
        DirtyEntry(code, b"new/Legend.csv", b"old/Legend.csv"),)


def test_untracked_status_is_handled_separately_not_via_valid_codes():
    entry = parse_porcelain_v1(rec(b"??", b"data/coverage/last_run.xml"))
    assert entry == (
        DirtyEntry(b"??", b"data/coverage/last_run.xml", None),)


def test_multiple_records_parse_in_order():
    data = (rec(b" M", b"a.txt")
            + rec(b"D ", b"b.txt")
            + rec(b"R ", b"new.txt") + b"old.txt\0"
            + rec(b"??", b"c.txt"))
    entries = parse_porcelain_v1(data)
    assert [e.status for e in entries] == [b" M", b"D ", b"R ", b"??"]
    assert entries[2].path == b"new.txt"
    assert entries[2].source_path == b"old.txt"
    assert entries[0].source_path is None and entries[3].source_path is None


def test_source_consumption_does_not_swallow_next_record():
    # The record after a two-path source must parse as its own record.
    data = rec(b"R ", b"new.txt") + b"old.txt\0" + rec(b" M", b"m.txt")
    entries = parse_porcelain_v1(data)
    assert len(entries) == 2
    assert entries[1] == DirtyEntry(b" M", b"m.txt", None)


@pytest.mark.parametrize("bad", [
    b" M a",                    # missing trailing NUL
    b" M a\0\0",                # NUL with an empty record after it
    b"\0",                      # only a NUL: one empty record
    b"M\0",                     # record shorter than 3 bytes
    b"MMa\0",                   # third byte is not the separator space
    b" M \0",                   # empty path
    b"R  new\0",                # two-path status with no source record
    b"R  new\0\0",              # two-path status with an empty source
    b" X a\0",                  # unknown status code
    b"MX a\0",                  # unknown status code (2nd column variant)
])
def test_malformed_output_fails_closed(bad):
    with pytest.raises(GitStatusError):
        parse_porcelain_v1(bad)


def test_paths_are_not_trimmed_or_normalised():
    entry = parse_porcelain_v1(rec(b" M", b" lead.txt \t"))
    assert entry[0].path == b" lead.txt \t"


def transient_entry():
    return DirtyEntry(b"??", b"data/coverage/last_run.xml", None)


# ---------------------------------------------------------------------------
# Clean-tree decision (the single approved transient exclusion)
# ---------------------------------------------------------------------------

def test_empty_entries_are_clean():
    assert is_tree_clean(()) is True


def test_only_the_approved_transient_is_excluded():
    transient = DirtyEntry(b"??", b"data/coverage/last_run.xml", None)
    assert is_tree_clean((transient,)) is True
    assert effective_dirty((transient,)) == ()


def test_any_other_untracked_or_dirty_path_is_not_excluded():
    other = DirtyEntry(b"??", b"data/coverage/other.xml", None)
    tracked = DirtyEntry(b" M", b"src/ctcg/engine/game.py", None)
    assert is_tree_clean((other,)) is False
    assert is_tree_clean((tracked,)) is False
    assert effective_dirty((other,)) == (other,)
    assert effective_dirty((transient_entry(), other, tracked)) == (other, tracked)


# ---------------------------------------------------------------------------
# serialize_dirty — strict UTF-8
# ---------------------------------------------------------------------------

def test_serialize_decodes_ascii_entries():
    items = serialize_dirty((
        DirtyEntry(b" M", b"src/ctcg/engine/game.py", None),
        DirtyEntry(b"R ", b"new.txt", b"old.txt"),
    ))
    assert items == [
        {"status": " M", "path": "src/ctcg/engine/game.py"},
        {"status": "R ", "path": "new.txt", "source_path": "old.txt"},
    ]


def test_serialize_rejects_invalid_utf8_paths():
    with pytest.raises(GitStatusError):
        serialize_dirty((DirtyEntry(b" M", b"\xff\xfe invalid", None),))


def test_serialize_rejects_invalid_utf8_sources():
    with pytest.raises(GitStatusError):
        serialize_dirty((DirtyEntry(b"R ", b"ok.txt", b"\xff"),))


# ---------------------------------------------------------------------------
# capture_git_dirty — integration tests against real `git` output
# ---------------------------------------------------------------------------

def _git(cwd, *args):
    subprocess.run(("git", *args), cwd=str(cwd), check=True,
                   capture_output=True, text=True)


@pytest.fixture()
def git_repo(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init")
    _git(repo, "config", "user.email", "test@example.com")
    _git(repo, "config", "user.name", "Test")
    (repo / "tracked.txt").write_text("v1\n", encoding="utf-8")
    _git(repo, "add", "tracked.txt")
    _git(repo, "commit", "-m", "initial")
    return repo


def test_capture_on_clean_repo_yields_empty_clean_tree(git_repo):
    entries = capture_git_dirty(git_repo)
    assert entries == ()
    assert is_tree_clean(entries) is True


def test_capture_sees_modified_and_untracked_files(git_repo):
    (git_repo / "tracked.txt").write_text("v2\n", encoding="utf-8")
    (git_repo / "untracked.txt").write_text("new\n", encoding="utf-8")
    entries = capture_git_dirty(git_repo)
    assert DirtyEntry(b" M", b"tracked.txt", None) in entries
    assert DirtyEntry(b"??", b"untracked.txt", None) in entries
    assert is_tree_clean(entries) is False


def test_capture_sees_deletion_and_rename_two_path_records(git_repo):
    (git_repo / "gone.txt").write_text("x\n", encoding="utf-8")
    _git(git_repo, "add", "gone.txt")
    _git(git_repo, "commit", "-m", "add gone.txt")
    _git(git_repo, "mv", "tracked.txt", "renamed.txt")  # staged rename
    (git_repo / "gone.txt").unlink()                    # worktree delete
    entries = capture_git_dirty(git_repo)
    rename = [e for e in entries if e.status == b"R "]
    assert len(rename) == 1
    assert rename[0].path == b"renamed.txt"
    assert rename[0].source_path == b"tracked.txt"
    assert DirtyEntry(b" D", b"gone.txt", None) in entries
    assert is_tree_clean(entries) is False


def test_transient_is_captured_then_excluded_by_the_clean_check(git_repo):
    (git_repo / "data" / "coverage").mkdir(parents=True)
    (git_repo / "data" / "coverage" / "last_run.xml").write_text(
        "<testsuites/>\n", encoding="utf-8")
    entries = capture_git_dirty(git_repo)
    assert DirtyEntry(b"??", b"data/coverage/last_run.xml", None) in entries
    assert effective_dirty(entries) == ()
    assert is_tree_clean(entries) is True


def test_transient_does_not_mask_real_dirtiness(git_repo):
    (git_repo / "data" / "coverage").mkdir(parents=True)
    (git_repo / "data" / "coverage" / "last_run.xml").write_text(
        "<testsuites/>\n", encoding="utf-8")
    (git_repo / "stray.txt").write_text("x\n", encoding="utf-8")
    entries = capture_git_dirty(git_repo)
    assert is_tree_clean(entries) is False
    assert effective_dirty(entries) == (DirtyEntry(b"??", b"stray.txt", None),)


def test_capture_fails_closed_outside_a_git_repo(tmp_path):
    with pytest.raises(GitStatusError):
        capture_git_dirty(tmp_path)


def test_capture_uses_exactly_the_approved_command(git_repo, monkeypatch):
    calls = []

    def fake_run(argv, **kwargs):
        calls.append((list(argv), kwargs))
        return subprocess.CompletedProcess(list(argv), 0, stdout=b"", stderr=b"")

    monkeypatch.setattr(subprocess, "run", fake_run)
    assert capture_git_dirty(git_repo) == ()
    assert calls == [
        (["git", "status", "--porcelain=v1", "-z", "--untracked-files=all"],
         {"cwd": str(git_repo), "capture_output": True, "check": False}),
    ]


# ---------------------------------------------------------------------------
# Four-state auditor (R23)
# ---------------------------------------------------------------------------

from ctcg.coverage.ability_coverage import (  # noqa: E402
    INCOMPLETE,
    PASSED,
    STUB,
    UNREGISTERED,
    VERIFIED,
    AbilitySpec,
    AbilityState,
    BehaviourSpec,
    SpecError,
    classify,
    classify_all,
    load_spec,
)

_AB = object()  # registry sentinel: only its presence/emptiness is inspected


def beh(behaviour: str) -> BehaviourSpec:
    return BehaviourSpec(
        behaviour=behaviour,
        nodeid=f"tests/test_ability_coverage.py::test_{behaviour}",
        description=behaviour,
    )


def spec(card: str, behaviours=()) -> AbilitySpec:
    return AbilitySpec(card=card, behaviours=tuple(behaviours))


REGISTRY = {
    # V - Corporate Exile and Goro Takemura are deliberately ABSENT
    # (keyword-only Legends, unregistered in the real ABILITIES registry).
    "Mantis Blades": [],                  # stub (empty entry)
    "Deadman Transmitter": [],            # stub (empty entry)
    "Arasaka Emergency Radioport": [_AB],  # implemented (non-empty entry)
}


# -- tokens ---------------------------------------------------------------

def test_state_tokens_are_canonical_uppercase():
    assert UNREGISTERED == "UNREGISTERED"
    assert STUB == "STUB"
    assert INCOMPLETE == "INCOMPLETE"
    assert VERIFIED == "VERIFIED"
    assert PASSED == "PASSED"
    assert len({UNREGISTERED, STUB, INCOMPLETE, VERIFIED}) == 4


# -- load_spec ------------------------------------------------------------

VALID_SPEC = [
    {
        "card": "Mantis Blades",
        "source": "data/Gear.csv (MS01 #025): power '+2'",
        "behaviours": [
            {"behaviour": "power_bonus_plus_two",
             "nodeid": "tests/test_ability_coverage.py::test_mantis",
             "description": "grants +2 Power"},
        ],
    },
    {"card": "V - Corporate Exile", "behaviours": []},
]


def write_spec(tmp_path, data) -> Path:
    p = tmp_path / "ability_spec.json"
    p.write_text(json.dumps(data), encoding="utf-8")
    return p


def test_load_spec_valid_file(tmp_path):
    specs = load_spec(write_spec(tmp_path, VALID_SPEC))
    assert [s.card for s in specs] == ["Mantis Blades", "V - Corporate Exile"]
    assert specs[0].source.startswith("data/Gear.csv")
    assert specs[0].behaviours[0].behaviour == "power_bonus_plus_two"
    assert specs[0].behaviours[0].nodeid == \
        "tests/test_ability_coverage.py::test_mantis"
    assert specs[0].behaviours[0].description == "grants +2 Power"
    assert specs[1].behaviours == ()
    assert specs[1].source == ""


def test_load_spec_real_repo_spec_file_is_valid():
    """The checked-in spec for the four target cards loads and is complete."""
    specs = load_spec(
        Path(__file__).resolve().parents[1] / "data/coverage/ability_spec.json")
    assert [s.card for s in specs] == [
        "V - Corporate Exile",
        "Goro Takemura - Hands Unclean",
        "Deadman Transmitter",
        "Mantis Blades",
    ]
    for s in specs:
        assert s.behaviours, s.card
        assert s.source, s.card
        for b in s.behaviours:
            assert b.nodeid.startswith("tests/test_ability_coverage.py::")
    assert sum(len(s.behaviours) for s in specs) == 9


@pytest.mark.parametrize("entry", [
    {},
    {"behaviours": []},
    {"card": ""},
    {"card": "   "},
    {"card": 42},
    {"card": "X", "source": 7},
    {"card": "X", "behaviours": "nope"},
    {"card": "X", "behaviours": [{}]},
    {"card": "X", "behaviours": [{"behaviour": "", "nodeid": "n"}]},
    {"card": "X", "behaviours": [{"behaviour": "b", "nodeid": ""}]},
    {"card": "X", "behaviours": [{"behaviour": "b", "nodeid": "n", "description": 1}]},
    {"card": "X", "behaviours": [{"behaviour": "b", "extra": 1, "nodeid": "n"}]},
])
def test_load_spec_rejects_bad_entries(tmp_path, entry):
    with pytest.raises(SpecError):
        load_spec(write_spec(tmp_path, [entry]))


def test_load_spec_rejects_missing_file(tmp_path):
    with pytest.raises(SpecError):
        load_spec(tmp_path / "nope.json")


def test_load_spec_rejects_invalid_json(tmp_path):
    with pytest.raises(SpecError):
        load_spec(write_spec(tmp_path, "{not json"))


def test_load_spec_root_must_be_array(tmp_path):
    with pytest.raises(SpecError):
        load_spec(write_spec(tmp_path, {"card": "X"}))
    with pytest.raises(SpecError):
        load_spec(write_spec(tmp_path, "string"))


def test_load_spec_rejects_unknown_card_key(tmp_path):
    with pytest.raises(SpecError):
        load_spec(write_spec(
            tmp_path, [{"card": "X", "behaviours": [], "extra": 1}]))


def test_load_spec_rejects_duplicate_cards(tmp_path):
    with pytest.raises(SpecError):
        load_spec(write_spec(
            tmp_path, [
                {"card": "X", "behaviours": []},
                {"card": "X", "behaviours": []},
            ]))


def test_load_spec_rejects_duplicate_behaviour_ids(tmp_path):
    with pytest.raises(SpecError):
        load_spec(write_spec(tmp_path, [{
            "card": "X",
            "behaviours": [
                {"behaviour": "b", "nodeid": "n1"},
                {"behaviour": "b", "nodeid": "n2"},
            ],
        }]))


# -- classify -------------------------------------------------------------

def test_unregistered_without_passed_tests_is_unregistered():
    st = classify(spec("V - Corporate Exile", [beh("a"), beh("b")]),
                  REGISTRY, frozenset())
    assert st.state == UNREGISTERED
    assert st.registered is False
    assert st.implemented is False
    assert [o.behaviour for o in st.outcomes] == ["a", "b"]
    assert all(o.passed is False for o in st.outcomes)


def test_unregistered_earns_verified_when_every_behaviour_test_passes():
    specs = spec("V - Corporate Exile", [beh("a"), beh("b")])
    passed = frozenset({
        "tests/test_ability_coverage.py::test_a",
        "tests/test_ability_coverage.py::test_b",
    })
    st = classify(specs, REGISTRY, passed)
    assert st.state == VERIFIED
    assert [o.nodeid for o in st.outcomes] == sorted(passed)
    assert all(o.passed is True for o in st.outcomes)


def test_unregistered_partial_pass_stays_unregistered():
    st = classify(spec("V - Corporate Exile", [beh("a"), beh("b")]),
                  REGISTRY,
                  frozenset({"tests/test_ability_coverage.py::test_a"}))
    assert st.state == UNREGISTERED
    assert st.outcomes[0].passed is True
    assert st.outcomes[1].passed is False


def test_stub_earns_verified_when_every_behaviour_test_passes():
    passed = frozenset({"tests/test_ability_coverage.py::test_d"})
    st = classify(spec("Deadman Transmitter", [beh("d")]), REGISTRY, passed)
    assert st.state == VERIFIED
    assert st.registered is True
    assert st.implemented is False


def test_stub_is_reported_as_stub_not_verified_when_a_test_fails():
    st = classify(spec("Deadman Transmitter", [beh("d")]), REGISTRY,
                  frozenset())
    assert st.state == STUB
    assert st.state != VERIFIED


def test_stub_with_no_declared_behaviours_stays_stub():
    assert classify(spec("Mantis Blades"), REGISTRY, frozenset()).state == STUB


def test_incomplete_stays_incomplete_when_a_test_fails():
    st = classify(spec("Arasaka Emergency Radioport", [beh("r")]),
                  REGISTRY, frozenset())
    assert st.state == INCOMPLETE
    assert st.registered is True
    assert st.implemented is True


def test_incomplete_earns_verified_when_every_test_passes():
    passed = frozenset({"tests/test_ability_coverage.py::test_r"})
    st = classify(spec("Arasaka Emergency Radioport", [beh("r")]),
                  REGISTRY, passed)
    assert st.state == VERIFIED


def test_registry_membership_alone_never_verifies():
    """A non-empty (implemented) registry entry with no passing behavioural
    tests must be reported INCOMPLETE, never VERIFIED — membership and
    self-claim are not evidence (plan L580–583)."""
    st = classify(spec("Arasaka Emergency Radioport", [beh("r"), beh("s")]),
                  REGISTRY, frozenset({"tests/test_ability_coverage.py::test_r"}))
    assert st.state == INCOMPLETE


def test_zero_declared_behaviours_never_verifies():
    """No declared required behaviour => no evidence possible => base state."""
    st = classify(spec("Arasaka Emergency Radioport"), REGISTRY,
                  frozenset({"tests/test_ability_coverage.py::test_anything"}))
    assert st.state == INCOMPLETE


def test_classify_all_preserves_spec_order_and_covers_every_card():
    specs = (
        spec("V - Corporate Exile", [beh("a")]),
        spec("Deadman Transmitter", [beh("d")]),
        spec("Mantis Blades"),
        spec("Arasaka Emergency Radioport", [beh("r")]),
    )
    passed = frozenset({"tests/test_ability_coverage.py::test_d",
                        "tests/test_ability_coverage.py::test_r"})
    states = classify_all(specs, REGISTRY, passed)
    assert [s.card for s in states] == [s.card for s in specs]
    assert [s.state for s in states] == [UNREGISTERED, VERIFIED, STUB, VERIFIED]
    assert all(isinstance(s, AbilityState) for s in states)


# ---------------------------------------------------------------------------
# Fail-loud execution gate (R24 / F14)
# ---------------------------------------------------------------------------

import copy
import pickle
import random
from types import SimpleNamespace

from ctcg.cards import CardType
from ctcg.cards.deckgen import random_deck
from ctcg.engine import Attack, Block, EddieSlot, Game, Mulligan, Payment, PlayLegend, Phase, RollGig, Target
from ctcg.engine.errors import (
    AbilityNotImplementedError,
    AllUnevaluableError,
    CoverageFailureError,
    EngineError,
)
from ctcg.coverage.ability_coverage import (
    CoverageContext,
    GateView,
    UNREGISTERED,
    gate,
)
from ctcg.agents import RandomAgent
from ctcg.optim import optimiser as optimiser_mod
from ctcg.optim.optimiser import Config, Optimiser, evaluate_task
import ctcg.sim.match as match_mod
from ctcg.optim.genome import key
from ctcg.optim.matchup import MatchupTable
from ctcg.engine.abilities import ABILITIES, KEYWORD_GRANTS
from helpers import end_react, get_db, gig, legend, mk, play, real, rival_turn, table, unit

VCE = "V - Corporate Exile"
HANAKO = "Hanako Arasaka - Daughter of the Emperor"
GORO = "Goro Takemura - Hands Unclean"
DMT = "Deadman Transmitter"
MANTIS = "Mantis Blades"

DATA_DIR = str(Path(__file__).resolve().parents[1] / "data")


def full_states(**overrides):
    """All four target cards unverified (the pre-earn-path baseline), with
    per-test overrides."""
    base = {VCE: UNREGISTERED, GORO: UNREGISTERED, DMT: STUB, MANTIS: STUB}
    base.update(overrides)
    return base


# -- gate: the pure decision function ---------------------------------------

def test_gate_allows_non_target_cards_with_no_disclosure():
    ctx = CoverageContext("casual", full_states())
    view = gate(ctx, "6th Street Recruits")
    assert view == GateView("6th Street Recruits", None, "allow")
    assert view.decision == "allow"
    assert ctx.disclosures == []


def test_gate_allows_verified_targets_in_every_mode():
    for mode in ("casual", "competitive"):
        ctx = CoverageContext(mode, {VCE: VERIFIED})
        view = gate(ctx, VCE)
        assert view.decision == "allow"
        assert view.state == VERIFIED
        assert ctx.disclosures == []


def test_gate_competitive_blocks_every_unverified_state_with_typed_error():
    for state in (UNREGISTERED, STUB, INCOMPLETE):
        ctx = CoverageContext("competitive", {VCE: state})
        with pytest.raises(AbilityNotImplementedError) as excinfo:
            gate(ctx, VCE)
        err = excinfo.value
        assert isinstance(err, EngineError)
        assert err.card == VCE
        assert err.state == state
        assert err.missing
        assert VCE in str(err) and state in str(err)
        assert ctx.disclosures == []          # a block never records a disclosure


def test_gate_casual_proceeds_and_records_one_disclosure_per_card():
    ctx = CoverageContext("casual", full_states())
    for card, state in sorted(full_states().items()):
        view = gate(ctx, card)
        assert view.decision == "disclose"
        assert view.state == state
    assert ctx.disclosures == [(card, state, 0) for card, state in sorted(full_states().items())]


def test_gate_decision_is_pure_in_mode_and_state():
    """The decision is a pure function of (mode, state) — identical for any
    card, deterministic across repeated calls (R24: no weakened determinism)."""
    for mode, state, expected in (
        ("casual", UNREGISTERED, "disclose"),
        ("casual", STUB, "disclose"),
        ("casual", INCOMPLETE, "disclose"),
        ("casual", VERIFIED, "allow"),
        ("competitive", VERIFIED, "allow"),
    ):
        for card in (VCE, MANTIS):
            assert gate(CoverageContext(mode, {card: state}), card).decision == expected
    for state in (UNREGISTERED, STUB, INCOMPLETE):
        with pytest.raises(AbilityNotImplementedError):
            gate(CoverageContext("competitive", {VCE: state}), VCE)


def test_coverage_context_rejects_unknown_mode():
    with pytest.raises(ValueError):
        CoverageContext("ranked", {})


def test_coverage_context_rejects_unknown_state():
    with pytest.raises(ValueError):
        CoverageContext("casual", {VCE: "GOLDEN"})


def test_coverage_context_is_pickle_and_deepcopy_safe():
    ctx = CoverageContext("competitive", full_states(), disclosures=[(VCE, STUB, 0)])
    for clone in (pickle.loads(pickle.dumps(ctx)), copy.deepcopy(ctx)):
        assert clone.mode == "competitive"
        assert clone.states == full_states()
        assert clone.disclosures == [(VCE, STUB, 0)]
        with pytest.raises(AbilityNotImplementedError) as excinfo:
            gate(clone, VCE)
        assert excinfo.value.card == VCE
        assert excinfo.value.state == UNREGISTERED


# -- gate: engine wiring (Game.new(coverage_ctx=...)) ------------------------

def table_ctx(ctx=None):
    """The same table as ``helpers.table`` (10 ready Eddies, empty boards,
    player 0's Main phase) but constructed through
    ``Game.new(..., coverage_ctx=...)`` so the R24 kwarg wiring is exercised
    directly (``ctx=None`` reproduces the historical default exactly)."""
    db = get_db()
    rng = random.Random(3)
    g = Game.new(db, random_deck(db, rng), random_deck(db, rng),
                 seed=3, first=0, coverage_ctx=ctx)
    g.step(Mulligan(False))
    g.step(Mulligan(False))
    if g.phase == Phase.ROLLIN:
        g.step(RollGig(4))
    for p in (0, 1):
        ps = g.players[p]
        ps.hand, ps.gigs, ps.fixer = [], [], []
        ps.eddies = [EddieSlot(g._inst(mk("Eddie"), p)) for _ in range(10)]
    return g


def test_engine_competitive_gate_blocks_legend_play_before_payment():
    ctx = CoverageContext("competitive", full_states())
    g = table_ctx(ctx)
    ps = g.players[0]
    legend(g, 0, VCE, replace=True)
    eddies = [e.spent for e in ps.eddies]
    with pytest.raises(AbilityNotImplementedError) as excinfo:
        g.step(PlayLegend(0, Payment(eddies=5)))
    assert excinfo.value.card == VCE
    assert excinfo.value.state == UNREGISTERED
    # zero side effects: blocked before any payment, removal, or unit creation
    assert [e.spent for e in ps.eddies] == eddies
    assert len(ps.legends) == 1
    assert ps.field == []


def test_engine_casual_gate_proceeds_and_records_disclosure():
    ctx = CoverageContext("casual", full_states())
    g = table_ctx(ctx)
    ps = g.players[0]
    legend(g, 0, VCE, replace=True)
    g.step(PlayLegend(0, Payment(eddies=5)))
    fu = ps.field[-1]
    assert fu.is_legend and fu.attack_override and not fu.spent
    assert sum(1 for e in ps.eddies if e.spent) == 5
    assert ctx.disclosures == [(VCE, UNREGISTERED, 0)]


def test_engine_gate_blocks_gear_play_before_equipping():
    ctx = CoverageContext("competitive", {DMT: STUB, MANTIS: STUB})
    g = table_ctx(ctx)
    u = unit(g, 0, "U", power=3)
    inst = g._inst(get_db().get(DMT), 0)
    with pytest.raises(AbilityNotImplementedError) as excinfo:
        g.play_gear(0, inst, ("unit", u.inst.uid))
    assert excinfo.value.card == DMT
    assert excinfo.value.state == STUB
    assert u.gear == []          # never equipped: the gate fires before fx.equip
    assert ctx.disclosures == []


def test_engine_casual_gate_allows_gear_play_and_discloses():
    ctx = CoverageContext("casual", {MANTIS: STUB})
    g = table_ctx(ctx)
    u = unit(g, 0, "U", power=2)
    inst = g._inst(get_db().get(MANTIS), 0)
    g.play_gear(0, inst, ("unit", u.inst.uid))
    assert u.gear[0].card.full_name == MANTIS
    assert g.unit_power(u) == 4
    assert ctx.disclosures == [(MANTIS, STUB, 0)]


def test_engine_gate_allows_verified_target_in_competitive_mode():
    ctx = CoverageContext("competitive", {DMT: VERIFIED})
    g = table_ctx(ctx)
    u = unit(g, 0, "U", power=3)
    inst = g._inst(get_db().get(DMT), 0)
    g.play_gear(0, inst, ("unit", u.inst.uid))   # VERIFIED: allowed even under competitive
    assert u.gear[0].card.full_name == DMT
    assert ctx.disclosures == []


def test_engine_without_coverage_context_preserves_historical_behaviour():
    g = table_ctx()                        # Game.new default: coverage_ctx=None
    assert g.coverage_ctx is None
    ps = g.players[0]
    legend(g, 0, VCE, replace=True)        # a target card, played un-gated, as before
    g.step(PlayLegend(0, Payment(eddies=5)))
    fu = ps.field[-1]
    assert fu.is_legend and fu.attack_override and not fu.spent
    affordable = [c for c in get_db().of_type(CardType.UNIT)
                  if c.full_name not in ABILITIES and c.full_name not in KEYWORD_GRANTS]
    affordable.sort(key=lambda c: (c.cost, c.full_name))      # cheapest first: payable from the 5 ready Eddies left
    play(g, affordable[0].full_name)
    assert len(ps.field) == 2


# -- gate: optimiser task threading (10 / 11 / 12-element tasks) -------------

def _decks(seed=3):
    db = get_db()
    rng = random.Random(seed)
    return random_deck(db, rng, 40, 7), random_deck(db, rng, 40, 7)


class _FakeRunContext:
    """Stands in for the Stage-3 ``LegalityService`` run-context: gates both
    decks (returns no rejection) and passes the CardDB through unchanged."""

    def __init__(self, events):
        self.events = events

    def classify_rejection(self, deck, db=None):
        self.events.append("classify_rejection")
        return None

    def scoped_card_db(self, db):
        return db


def _base_task(cand, opp):
    return (DATA_DIR, 0, 1, cand, opp, 1, 7, "bo1", "random",
            MatchupTable().to_dict())


def _fake_play_match(monkeypatch, captured):
    def fake_play_match(db, cand, opp, fmt, agent, seed, pol_a, pol_b, coverage_ctx=None):
        captured["ctx"] = coverage_ctx
        return SimpleNamespace(points=1.0, records=[])
    monkeypatch.setattr(optimiser_mod, "play_match", fake_play_match)


def test_evaluate_task_10_element_task_preserves_historical_behaviour(monkeypatch):
    cand, opp = _decks()
    captured = {}
    _fake_play_match(monkeypatch, captured)
    res = evaluate_task(_base_task(cand, opp))
    assert captured["ctx"] is None
    assert res == {"ci": 0, "oi": 1, "points": 1.0, "matches": 1, "records": []}


def test_evaluate_task_11_element_task_threads_run_context_only(monkeypatch):
    cand, opp = _decks()
    events, captured = [], {}
    _fake_play_match(monkeypatch, captured)
    res = evaluate_task(_base_task(cand, opp) + (_FakeRunContext(events),))
    assert events == ["classify_rejection", "classify_rejection"]   # both decks gated
    assert captured["ctx"] is None
    assert res["points"] == 1.0


def test_evaluate_task_12_element_task_threads_both_gates_by_position(monkeypatch):
    cand, opp = _decks()
    events, captured = [], {}
    ctx = CoverageContext("casual", full_states())
    _fake_play_match(monkeypatch, captured)
    res = evaluate_task(_base_task(cand, opp) + (_FakeRunContext(events), ctx))
    assert events == ["classify_rejection", "classify_rejection"]
    assert captured["ctx"] is ctx
    assert res["points"] == 1.0


def _small_cfg(tmp_path):
    return Config(data_dir=DATA_DIR, fmt="bo1", agent="random", population=2, offspring=2,
                  generations=1, gauntlet=2, matches=1, holdout=2, holdout_matches=1,
                  holdout_every=1, workers=1, seed=3, out=str(tmp_path / "o"))


def test_optimiser_keeps_the_two_contexts_as_separate_symbols(tmp_path):
    ctx = CoverageContext("competitive", full_states())
    events = []
    rc = _FakeRunContext(events)
    opt = Optimiser(_small_cfg(tmp_path), run_context=rc, coverage_ctx=ctx)
    assert opt.run_context is rc
    assert opt.coverage_ctx is ctx
    assert opt.run_context is not opt.coverage_ctx   # never overloaded
    opt2 = Optimiser(_small_cfg(tmp_path), coverage_ctx=ctx)
    assert opt2.coverage_ctx is ctx and opt2.run_context is None
    opt3 = Optimiser(_small_cfg(tmp_path), run_context=rc)
    assert opt3.run_context is rc and opt3.coverage_ctx is None


def test_optimiser_play_threads_coverage_ctx_in_fixed_12th_slot(tmp_path, monkeypatch):
    ctx = CoverageContext("competitive", full_states())
    opt = Optimiser(_small_cfg(tmp_path), coverage_ctx=ctx)
    cands = [random_deck(opt.db, random.Random(1), 40, 7)]
    opps = [random_deck(opt.db, random.Random(2), 40, 7)]
    seen = []

    def capture(tasks):
        seen.extend(tasks)
        return [{"ci": t[1], "oi": t[2], "points": 0.0, "matches": t[5], "records": []}
                for t in tasks]

    monkeypatch.setattr(opt, "_run", capture)
    opt.play(cands, opps, matches=1, seed=5)
    assert len(seen) == 1
    task = seen[0]
    assert len(task) == 12
    assert task[10] is None          # no run-context → None occupies the 11th slot
    assert task[11] is ctx           # coverage context in the 12th slot


# ---------------------------------------------------------------------------
# Step 2 (Milestone 3 / v3.2) — COVERAGE_FAILURE and all-unevaluable semantics
# ---------------------------------------------------------------------------
# A casual candidate that *discloses* an unverified target while evaluated is
# UN-evaluable: ``fitness = None`` (no loss / penalty / zero / substitute),
# excluded from ranking, selection and the hall of fame.  An all-unevaluable
# generation is a typed HARD failure (``AllUnevaluableError``).  Rules/sim
# errors and the competitive blocked play are NEVER converted into either.

def _goro_deck(seed=11):
    """A 40-card deck that CARRIES the UNREGISTERED Legend (GORO) but — unless
    the gate says otherwise — may never play it."""
    return random_deck(get_db(), random.Random(seed), 40, 7, legends=[VCE, HANAKO, GORO])


def _primed_step(tmp_path, monkeypatch, population, disclosures=None, fitness=None,
                 ctx=None):
    """An Optimiser primed to drive a single, deterministic ``step()``.

    ``disclosures`` maps candidate index → its ``(card, state, player)``
    triples (the casual gate fired for that candidate); ``fitness`` the raw
    per-candidate score the (fake) evaluation produced.  Breeding is
    suppressed (``_breed`` no-opped) and file writes are no-opped, so only the
    Step-2 semantics under test are exercised.
    """
    opt = Optimiser(_small_cfg(tmp_path), coverage_ctx=ctx)
    n = len(population)
    fit = list(fitness) if fitness is not None else [0.5] * n
    disc = [None] * n
    for i, pairs in (disclosures or {}).items():
        disc[i] = list(pairs)

    def fake_play(cands, opps, matches, seed, learn=True):
        return (list(fit), [0.0] * len(opps), list(disc))

    opt.population = list(population)
    opt.fitness = []
    opt.generation = 0
    opt.hof = []
    opt.initial = list(population)
    monkeypatch.setattr(opt, "play", fake_play)
    monkeypatch.setattr(opt, "gauntlet", lambda gen: [random_deck(opt.db, random.Random(9), 40, 7)])
    monkeypatch.setattr(opt, "_breed", lambda: [])        # suppress offspring → candidate set == population
    monkeypatch.setattr(opt, "_save_generation", lambda *a, **k: None)
    return opt


def test_disclosed_casual_candidate_receives_no_score_of_any_kind(tmp_path, monkeypatch):
    a, b = _decks(1)
    # ``a`` is evaluable (even at a 0.0 score — a legitimate outcome); ``b``
    # disclosed an unverified target → UN-evaluable: no loss, no penalty, no
    # zero, no substitute score — it is EXCLUDED, not scored.
    opt = _primed_step(tmp_path, monkeypatch, [a, b],
                       disclosures={1: [[GORO, UNREGISTERED, 0]]},
                       fitness=[0.0, 0.0],
                       ctx=CoverageContext("casual", {GORO: UNREGISTERED}))
    opt.step()
    pop_keys = {key(d) for d in opt.population}
    assert key(a) in pop_keys         # a's 0.0 is a real (evaluable) score → retained
    assert key(b) not in pop_keys     # b got no score of any kind → excluded
    assert opt.fitness == [0.0]       # only a's score persists; no None, no substitute
    assert all(isinstance(f, float) for f in opt.fitness)


def test_disclosed_candidate_excluded_from_ranking_selection_and_hof(tmp_path, monkeypatch):
    a, b = _decks(1)
    ctx = CoverageContext("casual", {GORO: UNREGISTERED})
    # b carries the HIGHEST raw fitness but disclosed → it must NOT be ranked,
    # selected or admitted to the hall of fame; a (lower, evaluable) wins.
    opt = _primed_step(tmp_path, monkeypatch, [a, b],
                       disclosures={1: [[GORO, UNREGISTERED, 0]]},
                       fitness=[0.3, 0.9],
                       ctx=ctx)
    row = opt.step()
    pop_keys = {key(d) for d in opt.population}
    assert key(b) not in pop_keys
    assert opt.population == [a]                 # a is selected as the survivor
    assert opt.fitness == [0.3]
    assert opt.hof == [a]                        # best (a) enters the HOF
    assert key(b) not in {key(d) for d in opt.hof}
    assert row["best"] == 0.3                    # the generation row never scores b


def test_anomaly_card_presence_alone_does_not_invalidate_candidate(tmp_path, monkeypatch):
    goro_a, goro_b = _goro_deck(11), _goro_deck(13)
    # Both CARRY the UNREGISTERED GORO Legend but neither plays it (no
    # disclosure): presence alone must not invalidate — both remain ordinary,
    # evaluable candidates under the coverage policy.
    opt = _primed_step(tmp_path, monkeypatch, [goro_a, goro_b])
    opt.step()
    pop_keys = {key(d) for d in opt.population}
    assert key(goro_a) in pop_keys and key(goro_b) in pop_keys
    assert len(opt.population) == 2


def test_anomaly_card_touched_and_unverified_makes_candidate_unevaluable(tmp_path, monkeypatch):
    goro, other = _decks(2)
    ctx = CoverageContext("casual", {GORO: UNREGISTERED})
    # ``other`` (which may carry the card) did not play it → evaluable; a
    # candidate that BOTH carries and PLAYED the unverified card is unevaluable.
    touched = _goro_deck(15)
    opt = _primed_step(tmp_path, monkeypatch, [touched, other],
                       disclosures={0: [[GORO, UNREGISTERED, 0]]},
                       ctx=ctx)
    opt.step()
    pop_keys = {key(d) for d in opt.population}
    assert key(touched) not in pop_keys          # touched-but-unverified → unevaluable
    assert key(other) in pop_keys                # present-but-untouched → evaluable


def test_all_unevaluable_generation_raises_typed_hard_failure(tmp_path, monkeypatch):
    a, b = _decks(1)
    ctx = CoverageContext("casual", {GORO: UNREGISTERED})
    opt = _primed_step(tmp_path, monkeypatch, [a, b],
                       disclosures={0: [[GORO, UNREGISTERED, 0]],
                                    1: [[GORO, UNREGISTERED, 0]]},
                       ctx=ctx)
    with pytest.raises(AllUnevaluableError) as ei:
        opt.step()
    exc = ei.value
    # a typed HARD failure, never a silent skip / zero / substitute
    assert isinstance(exc, EngineError)
    assert not isinstance(exc, (CoverageFailureError,))
    # every unevaluable candidate is recorded with its identity + offending pairs
    assert len(exc.failures) == 2
    by_candidate = {key(f.candidate): f for f in exc.failures}
    assert set(by_candidate) == {key(a), key(b)}
    for deck, f in ((a, by_candidate[key(a)]), (b, by_candidate[key(b)])):
        assert f.candidate is deck
        assert f.offending == [[GORO, UNREGISTERED, 0]]
        assert isinstance(f, CoverageFailureError)
    # the run-level disclosure backlog retention (never dropped on an
    # all-unevaluable failure) is asserted in test_run_record.py — this unit
    # test's fake ``play`` deliberately bypasses the gate so no disclosure is
    # appended here.


def test_all_unevaluable_error_payload_is_attributable():
    # CoverageFailureError carries the candidate identity and offending pairs;
    # AllUnevaluableError aggregates one per candidate and is an EngineError.
    cand, other = _decks(1)
    cfe = CoverageFailureError(cand, [(GORO, UNREGISTERED), (DMT, "STUB")])
    assert cfe.candidate is cand
    assert cfe.offending == [(GORO, UNREGISTERED), (DMT, "STUB")]
    assert isinstance(cfe, EngineError)

    aue = AllUnevaluableError([cfe, CoverageFailureError(other, [(GORO, UNREGISTERED)])])
    assert len(aue.failures) == 2
    assert isinstance(aue, EngineError)
    # the per-candidate identity + offending survive the aggregate
    assert {key(f.candidate) for f in aue.failures} == {key(cand), key(other)}


def test_rules_error_propagates_unconverted_to_coverage_failure(monkeypatch):
    cand, opp = _decks()
    ctx = CoverageContext("casual", {GORO: UNREGISTERED})
    raised = EngineError("simulation crash (rules/sim error — never a coverage failure)")
    def boom(*a, **k):
        raise raised
    monkeypatch.setattr(optimiser_mod, "play_match", boom)
    task = _base_task(cand, opp) + (None, ctx)   # 12-element task (casual ctx)
    with pytest.raises(EngineError) as ei:
        evaluate_task(task)
    assert ei.value is raised                    # same object — propagated, not converted
    assert type(ei.value) is EngineError
    assert not isinstance(ei.value, (CoverageFailureError, AllUnevaluableError,
                                     AbilityNotImplementedError))
    assert ctx.disclosures == []                 # a rules error is never a disclosure


def test_competitive_blocked_play_propagates_unmodified(monkeypatch):
    cand, opp = _decks()
    ctx = CoverageContext("competitive", {GORO: UNREGISTERED})
    raised = AbilityNotImplementedError(GORO, UNREGISTERED,
                                        "no ability is registered for this card")
    def block(*a, **k):
        raise raised
    monkeypatch.setattr(optimiser_mod, "play_match", block)
    task = _base_task(cand, opp) + (None, ctx)   # 12-element task (competitive ctx)
    with pytest.raises(AbilityNotImplementedError) as ei:
        evaluate_task(task)
    assert ei.value is raised                    # same object — unmodified through the pipeline
    assert type(ei.value) is AbilityNotImplementedError
    assert ei.value.card == GORO and ei.value.state == UNREGISTERED
    assert not isinstance(ei.value, (CoverageFailureError, AllUnevaluableError))
    assert ctx.disclosures == []                 # competitive never discloses


# ---------------------------------------------------------------------------
# Step 2 (Fix 1) — disclosure ownership through the REAL pipeline
# ---------------------------------------------------------------------------
# These drive the real pipeline: ``step → play → _run → evaluate_task →
# play_match → play_game``.  Only the agent-loop layer (``play_game``) is
# replaced: the engine drives a real Main phase and then executes the forced
# play, so ``Game._gate_card`` and ``CoverageContext.gate`` — including the
# player-attributed disclosure recording — run as production code.  The
# ``_primed_step`` fake ``play`` bypasses exactly the code under test here, so
# it is deliberately not used.
#
# Spawn isolation: the ``match_mod.play_game`` monkeypatch applies to the main
# process only, so these run serial (``workers=1``); the multiprocessing path
# is covered by the pool-lifecycle tests below.

def _forced_play_game(monkeypatch, plays):
    """Patch ``match_mod.play_game`` to force ``plays`` through the real
    engine.  ``plays`` is an ordered list of ``(player, legend_full_name)``
    and the forced side must CARRY that Legend.  Everything below the agent
    loop — deck build, ``Game``, ``_gate_card``, ``gate`` — is unchanged
    production code."""
    def fake_play_game(game, agents, max_steps=20000, check=False):
        game.validate = False
        # Drive the REAL engine to a Main phase.
        game.step(Mulligan(False))
        game.step(Mulligan(False))
        if game.phase == Phase.ROLLIN:
            game.step(RollGig(4))
        for p, target in plays:
            # Make the forced player the acting player.
            game._set_base(Phase.MAIN, p)
            ps = game.players[p]
            # Inject Eddies so the Legend payment can be made.
            ps.eddies = [EddieSlot(game._inst(mk("Eddie"), p)) for _ in range(10)]
            slot = next((i for i, lg in enumerate(ps.legends)
                         if lg.inst.card.full_name == target), None)
            assert slot is not None, (
                f"{target} not in player {p} legends: "
                + str([lg.inst.card.full_name for lg in ps.legends]))
            cost = game.cost_of(p, ps.legends[slot].inst) or 0
            game.step(PlayLegend(slot, Payment(eddies=cost)))
        return game
    monkeypatch.setattr(match_mod, "play_game", fake_play_game)


def _real_step(tmp_path, monkeypatch, population, opp, ctx=None, holdout=None):
    """An Optimiser wired to drive one REAL ``step()`` — the full evaluation
    path (``play → _run → evaluate_task → play_match``) against the single
    opponent ``opp`` — with breeding and file writes no-oped.  ``holdout``
    overrides the holdout deck when the forced play needs the OPPONENT side
    of the holdout game to carry a target Legend."""
    cfg = Config(data_dir=DATA_DIR, fmt="bo1", agent="random",
                 population=len(population), offspring=0, generations=1,
                 gauntlet=1, matches=1, holdout=1, holdout_matches=1,
                 holdout_every=1, workers=1, seed=3, out=str(tmp_path / "o"))
    opt = Optimiser(cfg, coverage_ctx=ctx)
    opt.population = list(population)
    opt.fitness = []
    opt.generation = 0
    opt.hof = []
    opt.initial = list(population)
    if holdout is not None:
        opt.holdout = list(holdout)
    monkeypatch.setattr(opt, "gauntlet", lambda gen: [opp])
    monkeypatch.setattr(opt, "_breed", lambda: [])
    monkeypatch.setattr(opt, "_save_generation", lambda *a, **k: None)
    return opt


def test_real_pipeline_candidate_own_casual_disclosure_is_unevaluable(tmp_path, monkeypatch):
    """T1: the candidate (player 0) plays the unverified target under casual
    evaluation → the real gate records the disclosure attributed to player 0
    → ``fitness = None`` (no loss) → an all-unevaluable generation is a typed
    HARD failure carrying the candidate's OWN disclosure."""
    cand = _goro_deck(11)
    ctx = CoverageContext("casual", {GORO: UNREGISTERED})
    _forced_play_game(monkeypatch, [(0, GORO)])
    opt = _real_step(tmp_path, monkeypatch, [cand], _decks(2)[1], ctx=ctx)
    with pytest.raises(AllUnevaluableError) as ei:
        opt.step()
    exc = ei.value
    assert isinstance(exc, EngineError)
    assert not isinstance(exc, AbilityNotImplementedError)
    assert len(exc.failures) == 1
    f = exc.failures[0]
    assert isinstance(f, CoverageFailureError)
    assert f.candidate is cand
    # attribution: the candidate's OWN (player 0) disclosure — exactly one
    assert f.offending == [(GORO, UNREGISTERED, 0)]
    # the disclosure backlog retained on the shared context (run-record input)
    assert ctx.disclosures == [(GORO, UNREGISTERED, 0)]


def test_real_pipeline_opponent_casual_disclosure_does_not_invalidate(tmp_path, monkeypatch):
    """T2: only the OPPONENT (player 1) plays the unverified target under
    casual evaluation → the gate records it attributed to player 1 → the
    candidate is fully evaluable; the opponent's disclosure is retained in
    the backlog for reporting but never invalidates."""
    cand = _decks(2)[1]                    # plain candidate; does not carry GORO
    opp = _goro_deck(22)                   # the opponent carries the target
    ctx = CoverageContext("casual", {GORO: UNREGISTERED})
    _forced_play_game(monkeypatch, [(1, GORO)])
    opt = _real_step(tmp_path, monkeypatch, [cand], opp, ctx=ctx,
                     holdout=[_goro_deck(53)])
    row = opt.step()
    assert key(cand) in {key(d) for d in opt.population}
    assert all(isinstance(f, float) for f in opt.fitness)
    assert opt.hof and key(opt.hof[-1]) == key(cand)
    # the opponent's disclosure is RETAINED (gauntlet game + holdout game)…
    assert ctx.disclosures == [(GORO, UNREGISTERED, 1), (GORO, UNREGISTERED, 1)]
    # …yet never attributed to the candidate: the row scores normally.
    assert isinstance(row["best"], float)


def test_real_pipeline_both_sides_disclose_only_candidate_own_counts(tmp_path, monkeypatch):
    """T3: BOTH sides play the unverified target (casual) → both disclosures
    are recorded with their acting player → the candidate's unevaluability is
    attributable to its OWN (player 0) disclosure only, never to the
    opponent's (player 1) one."""
    cand, opp = _goro_deck(11), _goro_deck(22)
    ctx = CoverageContext("casual", {GORO: UNREGISTERED})
    _forced_play_game(monkeypatch, [(0, GORO), (1, GORO)])
    opt = _real_step(tmp_path, monkeypatch, [cand], opp, ctx=ctx)
    with pytest.raises(AllUnevaluableError) as ei:
        opt.step()
    assert len(ei.value.failures) == 1
    f = ei.value.failures[0]
    assert f.candidate is cand
    # the opponent's (player 1) disclosure IS present in the backlog…
    assert ctx.disclosures == [(GORO, UNREGISTERED, 0), (GORO, UNREGISTERED, 1)]
    # …but ONLY the candidate's own (player 0) disclosure invalidates it.
    assert f.offending == [(GORO, UNREGISTERED, 0)]
    assert not any(d[2] == 1 for d in f.offending)


def test_real_pipeline_presence_of_unverified_target_alone_stays_evaluable(tmp_path, monkeypatch):
    """T4: the candidate CARRIES the unverified target but plays a different
    (non-target) Legend → the gate never fires → no disclosure → the
    candidate remains fully evaluable (presence alone never invalidates)."""
    cand = _goro_deck(11)
    ctx = CoverageContext("casual", {GORO: UNREGISTERED})
    _forced_play_game(monkeypatch, [(0, HANAKO)])
    opt = _real_step(tmp_path, monkeypatch, [cand], _decks(2)[1], ctx=ctx)
    row = opt.step()
    assert key(cand) in {key(d) for d in opt.population}
    assert all(isinstance(f, float) for f in opt.fitness)
    assert opt.hof and key(opt.hof[-1]) == key(cand)
    assert ctx.disclosures == []            # a non-target play never discloses
    assert isinstance(row["best"], float)


def test_real_pipeline_competitive_blocked_play_stays_fatal(tmp_path, monkeypatch):
    """T5: the candidate plays the unverified target under COMPETITIVE
    evaluation → the real gate raises ``AbilityNotImplementedError`` → fatal
    (never converted to COVERAGE_FAILURE / AllUnevaluable, never scored,
    never disclosed)."""
    cand = _goro_deck(11)
    ctx = CoverageContext("competitive", {GORO: UNREGISTERED})
    _forced_play_game(monkeypatch, [(0, GORO)])
    opt = _real_step(tmp_path, monkeypatch, [cand], _decks(2)[1], ctx=ctx)
    with pytest.raises(AbilityNotImplementedError) as ei:
        opt.step()
    assert isinstance(ei.value, EngineError)
    assert ei.value.card == GORO and ei.value.state == UNREGISTERED
    assert not isinstance(ei.value, (CoverageFailureError, AllUnevaluableError))
    assert ctx.disclosures == []            # a block never records a disclosure


# ---------------------------------------------------------------------------
# Step 2 (Fix 2) — pool shutdown on every exit path of Optimiser.run()
# ---------------------------------------------------------------------------
# ``workers=2`` gives a real ``ProcessPoolExecutor`` (``self.pool``); its
# ``shutdown`` is spied so the lifecycle is asserted without masking
# semantics.  On the failure paths ``step`` is stubbed to raise (``step`` is
# where every one of the three exit paths' exceptions surfaces), so the tests
# isolate run()'s except/finally behaviour — the real pool round-trip is
# exercised end-to-end by the success smoke below.

def _pool_optimiser(tmp_path, monkeypatch, steps_exc=None):
    """An Optimiser with a real worker pool (``workers=2``); ``step`` raises
    ``steps_exc`` (or no-ops).  Returns (optimiser, shutdown-spy calls)."""
    cfg = Config(data_dir=DATA_DIR, fmt="bo1", agent="random",
                 population=1, offspring=0, generations=1, gauntlet=1,
                 matches=1, holdout=1, holdout_matches=1, holdout_every=1,
                 workers=2, seed=3, out=str(tmp_path / "o"))
    opt = Optimiser(cfg)
    assert opt.pool is not None
    calls = []
    monkeypatch.setattr(opt.pool, "shutdown", lambda *a, **k: calls.append(True))
    if steps_exc is not None:
        def boom():
            raise steps_exc
        monkeypatch.setattr(opt, "step", boom)
    return opt, calls


def test_run_success_shuts_pool_down(tmp_path, monkeypatch):
    """End-to-end multiprocessing smoke (``workers=2``): the pool is created,
    used by the real evaluation path, and shut down EXACTLY ONCE on the
    success exit path."""
    cfg = Config(data_dir=DATA_DIR, fmt="bo1", agent="random",
                 population=1, offspring=0, generations=1, gauntlet=1,
                 matches=1, holdout=1, holdout_matches=1, holdout_every=1,
                 workers=2, seed=3, out=str(tmp_path / "o"))
    opt = Optimiser(cfg)
    assert opt.pool is not None
    calls = []
    monkeypatch.setattr(opt.pool, "shutdown", lambda *a, **k: calls.append(True))
    res = opt.run(progress=False)
    assert isinstance(res, dict)
    assert calls == [True]                    # exactly one shutdown


def test_run_all_unevaluable_shuts_pool_down_preserving_exception(tmp_path, monkeypatch):
    """AllUnevaluableError exit path: the pool is still shut down AND the
    ORIGINAL exception object propagates unchanged (cleanup never masks it)."""
    raised = AllUnevaluableError(
        [CoverageFailureError(_decks(1)[0], [(GORO, UNREGISTERED, 0)])])
    opt, calls = _pool_optimiser(tmp_path, monkeypatch, steps_exc=raised)
    with pytest.raises(AllUnevaluableError) as ei:
        opt.run(progress=False)
    assert ei.value is raised                 # same object — never swallowed/masked
    assert calls == [True]


def test_run_competitive_block_shuts_pool_down_preserving_exception(tmp_path, monkeypatch):
    """AbilityNotImplementedError exit path: the pool is still shut down, the
    failed run is recorded, and the ORIGINAL exception propagates unchanged."""
    raised = AbilityNotImplementedError(GORO, UNREGISTERED,
                                        "no registered behaviour for this card")
    opt, calls = _pool_optimiser(tmp_path, monkeypatch, steps_exc=raised)
    with pytest.raises(AbilityNotImplementedError) as ei:
        opt.run(progress=False)
    assert ei.value is raised
    assert ei.value.card == GORO and ei.value.state == UNREGISTERED
    assert calls == [True]
    # a failed run is still a run: the failure record was written
    rec = json.loads(Path(tmp_path / "o" / "run_record.json").read_text(encoding="utf-8"))
    assert rec["status"] == "failed"
    assert rec["failure"]["type"] == "AbilityNotImplementedError"
    assert rec["failure"]["card"] == GORO


def test_run_propagated_error_shuts_pool_down_preserving_exception(tmp_path, monkeypatch):
    """Any other propagated exception: the pool is still shut down and the
    ORIGINAL exception (type AND message) survives cleanup — a no-raise
    shutdown in ``finally`` must never mask it."""
    raised = ValueError("simulated infrastructure failure (must survive cleanup)")
    opt, calls = _pool_optimiser(tmp_path, monkeypatch, steps_exc=raised)
    with pytest.raises(ValueError) as ei:
        opt.run(progress=False)
    assert ei.value is raised
    assert type(ei.value) is ValueError
    assert str(ei.value) == "simulated infrastructure failure (must survive cleanup)"
    assert calls == [True]


# ---------------------------------------------------------------------------
# Shared-mechanic behaviour tests (R25) — VCE & Goro
# ---------------------------------------------------------------------------
# These run the *actual* database-backed ``data/Legend.csv`` records for the two
# Go Solo Legends through the engine's shared keyword mechanics (Go Solo
# ready-on-play / attack-this-turn / removal-from-game, and Goro's Blocker via
# the REACT window) inside a real simulated game — no card-specific handlers
# (S6).  If any of these cannot be satisfied by the shared engine mechanics the
# stage is a STOP (A3).

def _play_go_solo_legend(g, p, name):
    """Play the (real, database-backed) Legend with Go Solo and return the
    resulting field Unit.  Shared-mechanic only — the engine reads the
    ``Go Solo`` keyword off the card, there is no per-card code."""
    legend(g, p, name, replace=True)
    ps = g.players[p]
    cost = g.cost_of(p, ps.legends[0].inst)
    g.step(PlayLegend(0, Payment(eddies=cost)))
    return ps.field[-1]


# --- V - Corporate Exile (Go Solo) -----------------------------------------

def test_vce_go_solo_plays_ready():
    g = table()
    fu = _play_go_solo_legend(g, 0, VCE)
    assert fu.is_legend
    assert fu.attack_override                 # Go Solo → ready, attack this turn
    assert not fu.spent


def test_vce_go_solo_attacks_this_turn():
    g = table()
    fu = _play_go_solo_legend(g, 0, VCE)
    unit(g, 1, "Rival", power=1, spent=True)  # a (spent) valid target; weaker than V (power 8)
    # A normally-played (lagged) Unit cannot attack the turn it is played;
    # Go Solo grants the attack (engine mechanism: ``attack_override``).
    assert [a for a in g.legal_actions() if isinstance(a, Attack)], \
        "V cannot attack the turn it is played"
    g.step(Attack(0, Target("rival_unit", 0)))
    end_react(g)
    assert fu in g.players[0].field           # V attacked and survived the fight
    assert g.players[1].field == []           # the rival was defeated by the attack


def test_vce_go_solo_removed_from_game():
    g = table()
    fu = _play_go_solo_legend(g, 0, VCE)
    big = unit(g, 1, "Big", power=12, spent=True)   # stronger than V (power 8); spent = a valid target
    g.step(Attack(0, Target("rival_unit", 0)))
    end_react(g)
    # V lost the fight → it leaves the field; Go Solo removes it from the game.
    assert fu not in g.players[0].field
    assert [i for i in g.players[0].removed if i.card.full_name == VCE], \
        "V must be removed from the game, not trashed"
    assert not [i for i in g.players[0].trash if i.card.full_name == VCE]
    assert big in g.players[1].field          # the defender survived


# --- Goro Takemura - Hands Unclean (Go Solo + Blocker) ----------------------

def test_goro_go_solo_plays_ready():
    g = table()
    fu = _play_go_solo_legend(g, 0, GORO)
    assert fu.is_legend
    assert fu.attack_override                 # Go Solo → ready, attack this turn
    assert not fu.spent


def test_goro_go_solo_attacks_this_turn():
    g = table()
    fu = _play_go_solo_legend(g, 0, GORO)
    unit(g, 1, "Rival", power=1, spent=True)  # a (spent) valid target; weaker than Goro (power 7)
    assert [a for a in g.legal_actions() if isinstance(a, Attack)], \
        "Goro cannot attack the turn he is played"
    g.step(Attack(0, Target("rival_unit", 0)))
    end_react(g)
    assert fu in g.players[0].field           # Goro attacked and survived the fight
    assert g.players[1].field == []


def test_goro_go_solo_removed_from_game():
    g = table()
    fu = _play_go_solo_legend(g, 0, GORO)
    unit(g, 1, "Big", power=12, spent=True)   # stronger than Goro (power 7); spent = a valid target
    g.step(Attack(0, Target("rival_unit", 0)))
    end_react(g)
    assert fu not in g.players[0].field
    assert [i for i in g.players[0].removed if i.card.full_name == GORO], \
        "Goro must be removed from the game, not trashed"
    assert not [i for i in g.players[0].trash if i.card.full_name == GORO]


def test_goro_blocker_redirects_attack():
    """During REACT, Goro may be spent to redirect a rival Unit's attack onto
    himself instead of its target (the shared Blocker mechanic, keyword read
    from the real ``data/Legend.csv`` record — no per-card handler)."""
    g = table()
    fu = _play_go_solo_legend(g, 0, GORO)     # ready (Go Solo) → may spend to Block
    gig(g, 0, 4, 3)                           # a Gig the rival is trying to steal
    rival_turn(g)                             # now the rival's turn; Goro stays ready
    attacker = unit(g, 1, "Att", power=2)     # weaker than Goro (power 7)
    g.step(Attack(0, Target("gigs")))         # the rival attacks p0's Gig
    assert g.phase == Phase.REACT and g.active == 0
    assert Block(0) in g.legal_actions(), "Goro (ready, Blocker) cannot block"
    g.step(Block(0))                          # spend Goro to redirect onto himself
    end_react(g)
    assert len(g.players[0].gigs) == 1        # the Gig was not stolen
    assert fu in g.players[0].field           # Goro (power 7) beat the attacker (2)
    assert fu.spent                           # blocking spent him
    assert g.players[1].field == []           # the attacker was defeated


# ---------------------------------------------------------------------------
# Shared-mechanic behaviour tests (R26) — Deadman Transmitter & Mantis Blades
# ---------------------------------------------------------------------------
# Both cards are the *actual* database-backed ``data/Gear.csv`` records; their
# behaviour comes from the shared engine mechanics (the defeat-replacement in
# ``_defeat`` and the gear power bonus in ``unit_power``) — no per-card code.

def test_deadman_transmitter_defeats_instead_of_host():
    g = table()
    unit(g, 0, "Att", power=6)                 # the stronger attacker (turn player)
    host = unit(g, 1, "Host", power=2, spent=True)   # weaker host, equipped with DMT
    dm = g._inst(get_db().get(DMT), 1)
    host.gear.append(dm)
    assert dm.card.full_name == DMT            # the real database card
    g.step(Attack(0, Target("rival_unit", 0)))
    end_react(g)
    assert host in g.players[1].field          # the host survives the fight it lost
    assert dm in g.players[1].trash            # …the Deadman Transmitter was defeated instead
    assert not host.gear
    assert not [i for i in g.players[1].trash if i.card.full_name == "Host"]


def test_mantis_blades_grants_plus_two_power():
    g = table()
    host = real(g, 0, "Emergency Atlus")       # a real Unit (power 4, no abilities)
    assert g.unit_power(host) == 4
    mb = g._inst(get_db().get(MANTIS), 0)
    host.gear.append(mb)
    assert mb.card.full_name == MANTIS         # the real database card (power column 2)
    assert g.unit_power(host) == 6             # +2 power while equipped


# ---------------------------------------------------------------------------
# R27 — banned card (TST-BAN-001)
#
# A banned card may remain *mechanically functional* while being *rejected in
# the affected format* (tournament), and it stays usable in an appropriate
# casual / historical simulation.  ``test_legality.py::test_T030`` already pins
# the tournament rejection for the Stage-3 matrix; R27 re-asserts the exact
# reason code from the Stage-4 coverage suite and adds the
# functional-in-casual leg (format-scoped pool + a real simulated game).
# ---------------------------------------------------------------------------
from datetime import date as _date  # noqa: E402

from ctcg.legality import CASUAL_UNRESTRICTED, TOURNAMENT  # noqa: E402
from test_legality import BANNED, build_deck, full_policy_overrides, service  # noqa: E402


def test_TST_BAN_001_banned_card_tournament_illegal_but_casual_functional():
    """TST-BAN-001 (R27) — ``Chrome Fang`` is banned: rejected in the
    tournament format with ``reason_code == "BANNED_CARD"`` (category
    ``TOURNAMENT_ILLEGAL``), yet still present in the casual pool and
    mechanically functional in a casual/historical simulation."""
    db = get_db()
    banned_policy = full_policy_overrides(db, **{BANNED: ("banned", None)})

    # -- leg 1: rejected in the affected (tournament) format -----------------
    svc_t = service(TOURNAMENT, banned_policy, db=db)
    rej = svc_t.classify_rejection(build_deck(db, card=BANNED), db=db)
    assert rej is not None
    assert rej.category == "TOURNAMENT_ILLEGAL"
    assert rej.reason_code == "BANNED_CARD"
    assert BANNED in {c[0] for c in rej.offending_cards}
    # the tournament card pool no longer contains the banned card (Amd-16)
    assert BANNED.lower() not in svc_t.scoped_card_db(db).by_full_name

    # -- leg 2: still available in the casual / historical pool --------------
    svc_c = service(CASUAL_UNRESTRICTED, banned_policy, db=db)
    casual_db = svc_c.scoped_card_db(db)
    assert casual_db is db                       # casual context does not scope the DB
    assert BANNED.lower() in casual_db.by_full_name

    # -- leg 3: mechanically functional in a casual simulated game -----------
    g = table()
    fu = real(g, 0, BANNED)                      # the real database card (power 6)
    assert g.unit_power(fu) == 6
    unit(g, 1, "Rival", power=1, spent=True)     # a valid target, weaker than the banned card
    assert [a for a in g.legal_actions() if isinstance(a, Attack)], \
        "the banned card cannot attack in casual play"
    g.step(Attack(0, Target("rival_unit", 0)))
    end_react(g)
    assert fu in g.players[0].field              # played, attacked, and survived by power
    assert g.players[1].field == []              # the rival was defeated: mechanics intact

    # -- leg 4: date-gated — legal before the ban's effective date -----------
    # The supplied policy's ban is dated: it becomes effective 2026-01-01.
    # On a date before that, the ban record does not yet apply, so the same
    # card resolves as *legal* (no ban in force).  This is the pre-effective
    # counterpart of leg 1 (banned in the affected format today) and proves
    # the dated policy's boundary rather than a timeless ban.
    #
    # The resolution is verified against the real legality API: in the casual
    # (non-enforcing) context this resolves ``status == "legal"`` and, like
    # every casual resolution, ``authoritative is False`` (the tournament
    # context is the one that enforces and returns ``authoritative=True``).
    svc_c_hist = service(CASUAL_UNRESTRICTED, banned_policy,
                         as_of=_date(2025, 12, 31), db=db)
    res_hist = svc_c_hist.is_legal(BANNED)
    assert res_hist.status == "legal"
    assert res_hist.authoritative is False
    # The very next day the ban is in force: the same query now returns
    # ``banned`` (verified: tournament 2026-01-01 -> banned/authoritative).
    svc_t_eff = service(TOURNAMENT, banned_policy,
                        as_of=_date(2026, 1, 1), db=db)
    assert svc_t_eff.is_legal(BANNED).status == "banned"


# ---------------------------------------------------------------------------
# Report envelope (the approved 12-field schema) — generator + runtime loader
#
# The generator builds the envelope from live evidence (plan file, the 13
# provenance files, last_run.xml, the frozen spec, the registry); the
# runtime loader re-verifies everything live — and never invokes Git and
# never reads last_run.xml (its digest is format-checked only).
# ---------------------------------------------------------------------------
import datetime as _dt  # noqa: E402
import hashlib  # noqa: E402

from ctcg.coverage.ability_coverage import (  # noqa: E402
    ENVELOPE_FIELDS,
    EVIDENCE_MODEL,
    LAST_RUN_XML_PATH,
    PLAN_PATH,
    PROVENANCE_PATHS,
    SCHEMA_VERSION,
    SPEC_PATH,
    TARGET_CARDS,
    ReportError,
    ReportView,
    canonical_envelope_sha256,
    generate_report,
    load_report,
)
from ctcg.engine.abilities import ABILITIES  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
FIXED_NOW = _dt.datetime(2026, 12, 23, 12, 0, 0, tzinfo=_dt.timezone.utc)
FAKE_HEAD = "e" * 40


def _load_real_spec():
    return load_spec(REPO / SPEC_PATH)


def _spec_nodeids(specs):
    return tuple(b.nodeid for a in specs for b in a.behaviours)


def _write(tmp: Path, rel: str, data: bytes) -> Path:
    p = tmp / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data)
    return p


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _junit(cases) -> bytes:
    inner = {"pass": "", "fail": '<failure message="boom"/>',
             "skip": "<skipped/>"}
    parts = ["<?xml version='1.0' encoding='utf-8'?>", "<testsuites>"]
    for classname, name, status in cases:
        parts.append(
            f'<testcase name="{name}" classname="{classname}" '
            f'time="0.01">{inner[status]}</testcase>')
    parts.append("</testsuites>")
    return "\n".join(parts).encode("utf-8")


def _build_workdir(tmp: Path, fail_nodeid=None, drop_nodeid=None):
    """A tmp workdir holding every evidence file the envelope references.

    The spec carries the real frozen nodeids; ``last_run.xml`` marks every
    spec nodeid PASSED unless ``fail_nodeid`` / ``drop_nodeid`` say so.
    Returns the loaded spec (identical content to the real one).
    """
    specs = _load_real_spec()
    for rel in dict.fromkeys((*PROVENANCE_PATHS, PLAN_PATH, LAST_RUN_XML_PATH)):
        if rel == SPEC_PATH:
            _write(tmp, rel, (REPO / SPEC_PATH).read_bytes())
        else:
            _write(tmp, rel, f"evidence for {rel}\n".encode("utf-8"))
    cases = []
    for nid in _spec_nodeids(specs):
        module, name = nid.split("::")
        if drop_nodeid is not None and nid == drop_nodeid:
            continue
        status = "fail" if (
            fail_nodeid is not None and nid == fail_nodeid) else "pass"
        cases.append((module[:-3].replace("/", "."), name, status))
    _write(tmp, LAST_RUN_XML_PATH, _junit(cases))
    return specs


def _generate(tmp: Path, **kw) -> dict:
    base = dict(workdir=tmp, git_head=FAKE_HEAD, git_dirty=(),
                pytest_version=pytest.__version__, now=FIXED_NOW,
                spec=_load_real_spec(), registry=ABILITIES)
    base.update(kw)
    return generate_report(**base)


def _write_report(tmp: Path, env: dict | None = None) -> Path:
    if env is None:
        env = _generate(tmp)
    out = tmp / "data" / "coverage" / "report.json"
    out.write_text(json.dumps(env, indent=2), encoding="utf-8")
    return out


def _mutate(env: dict, **changes) -> dict:
    """Return a copy with the given top-level changes, the canonical
    ``envelope_sha256`` recomputed so that exactly the intended check is
    exercised (not the hash check)."""
    env = dict(env)
    env.update(changes)
    env["envelope_sha256"] = canonical_envelope_sha256(env)
    return env


# -- constants ---------------------------------------------------------------

def test_envelope_fields_are_exactly_the_12_approved_fields():
    assert len(ENVELOPE_FIELDS) == 12
    assert set(ENVELOPE_FIELDS) == {
        "schema_version", "generated_at", "git_head", "git_dirty",
        "pytest_version", "plan", "last_run_xml", "provenance",
        "card_states", "testcases", "evidence_model", "envelope_sha256"}
    assert ENVELOPE_FIELDS[-1] == "envelope_sha256"


def test_provenance_paths_are_exactly_the_13_approved_paths():
    assert len(PROVENANCE_PATHS) == 13
    # the fixed 10-file Stage-4 manifest ...
    manifest = {
        "src/ctcg/engine/errors.py",
        "src/ctcg/coverage/__init__.py",
        "src/ctcg/coverage/ability_coverage.py",
        "data/coverage/ability_spec.json",
        "tests/test_ability_coverage.py",
        "src/ctcg/engine/abilities_legends.py",
        "tests/test_legends.py",
        "src/ctcg/engine/game.py",
        "src/ctcg/sim/match.py",
        "src/ctcg/optim/optimiser.py",
    }
    # ... plus the three evidence-input files
    assert set(PROVENANCE_PATHS) == manifest | {
        "data/Legend.csv", "data/Gear.csv", "docs/rules_spec.md"}
    assert list(PROVENANCE_PATHS) == sorted(PROVENANCE_PATHS)


def test_target_cards_are_exactly_the_4_stage4_cards():
    assert TARGET_CARDS == frozenset({
        "V - Corporate Exile",
        "Goro Takemura - Hands Unclean",
        "Deadman Transmitter",
        "Mantis Blades"})


def test_envelope_constants_are_the_approved_values():
    assert SCHEMA_VERSION == "1"
    assert PLAN_PATH == "milestone_2_plan_v1.md"
    assert SPEC_PATH == "data/coverage/ability_spec.json"
    assert LAST_RUN_XML_PATH == "data/coverage/last_run.xml"
    assert isinstance(EVIDENCE_MODEL, str) and EVIDENCE_MODEL
    assert "not a guarantee" in EVIDENCE_MODEL
    assert "cryptographic authenticity" in EVIDENCE_MODEL


# -- canonical hashing --------------------------------------------------------

def test_canonical_envelope_sha256_is_sorted_compact_utf8():
    body = {"b": [1, 2], "a": {"z": "é", "y": "x"}}
    expected = hashlib.sha256(
        json.dumps(body, sort_keys=True,
                   separators=(",", ":")).encode("utf-8")).hexdigest()
    # key order must not matter (sorted), and a pre-set (wrong) digest is
    # excluded from the body
    got = canonical_envelope_sha256({"a": body["a"], "b": body["b"],
                                     "envelope_sha256": "f" * 64})
    assert got == expected


# -- generator ----------------------------------------------------------------

def test_generate_report_produces_the_full_verified_envelope(tmp_path):
    specs = _build_workdir(tmp_path)
    env = _generate(tmp_path)

    assert set(env) == set(ENVELOPE_FIELDS)          # exactly 12 fields
    assert env["schema_version"] == SCHEMA_VERSION == "1"
    assert env["generated_at"] == "2026-12-23T12:00:00Z"
    assert env["git_head"] == FAKE_HEAD
    assert env["git_dirty"] == []                     # always present
    assert env["pytest_version"] == pytest.__version__

    plan_file = (tmp_path / PLAN_PATH).read_bytes()
    assert env["plan"] == {
        "path": PLAN_PATH, "sha256": _sha256_bytes(plan_file)}
    lr_file = (tmp_path / LAST_RUN_XML_PATH).read_bytes()
    assert env["last_run_xml"] == {
        "path": LAST_RUN_XML_PATH, "sha256": _sha256_bytes(lr_file)}

    assert [e["path"] for e in env["provenance"]] == list(PROVENANCE_PATHS)
    for entry in env["provenance"]:
        assert entry["sha256"] == _sha256_bytes(
            (tmp_path / entry["path"]).read_bytes())

    nodeids = _spec_nodeids(specs)
    assert env["testcases"] == [
        {"nodeid": nid, "outcome": "PASSED"} for nid in nodeids]

    cards = sorted(TARGET_CARDS)
    assert env["card_states"] == [
        {"card": c, "state": "VERIFIED"} for c in cards]

    assert env["evidence_model"] == EVIDENCE_MODEL
    assert env["envelope_sha256"] == canonical_envelope_sha256(env)
    assert len(env["envelope_sha256"]) == 64


def test_generate_report_keeps_dirty_entries_verbatim(tmp_path):
    _build_workdir(tmp_path)
    env = _generate(tmp_path, git_dirty=(
        DirtyEntry(status=b" M", path=b"src/x.py", source_path=None),
        DirtyEntry(status=b"R ", path=b"src/new.py",
                   source_path=b"src/old.py")))
    assert env["git_dirty"] == [
        {"status": " M", "path": "src/x.py"},
        {"status": "R ", "path": "src/new.py", "source_path": "src/old.py"}]
    assert env["envelope_sha256"] == canonical_envelope_sha256(env)


def test_generate_report_fails_closed_when_a_spec_nodeid_failed(tmp_path):
    specs = _load_real_spec()
    _build_workdir(tmp_path, fail_nodeid=_spec_nodeids(specs)[0])
    with pytest.raises(ReportError, match="not PASSED"):
        _generate(tmp_path)


def test_generate_report_fails_closed_when_a_spec_nodeid_is_missing(tmp_path):
    specs = _load_real_spec()
    _build_workdir(tmp_path, drop_nodeid=_spec_nodeids(specs)[-1])
    with pytest.raises(ReportError, match="not PASSED"):
        _generate(tmp_path)


def test_generate_report_fails_closed_when_a_provenance_file_is_missing(tmp_path):
    _build_workdir(tmp_path)
    (tmp_path / "data/Legend.csv").unlink()
    with pytest.raises(ReportError, match="provenance file not found"):
        _generate(tmp_path)


def test_generate_report_fails_closed_when_the_plan_is_missing(tmp_path):
    _build_workdir(tmp_path)
    (tmp_path / PLAN_PATH).unlink()
    with pytest.raises(ReportError, match="plan file not found"):
        _generate(tmp_path)


def test_generate_report_fails_closed_on_bad_git_head(tmp_path):
    _build_workdir(tmp_path)
    with pytest.raises(ReportError, match="40-hex"):
        _generate(tmp_path, git_head="nothex")
    with pytest.raises(ReportError, match="40-hex"):
        _generate(tmp_path, git_head="E" * 40)   # uppercase is not canonical


def test_generate_report_fails_closed_on_bad_pytest_version(tmp_path):
    _build_workdir(tmp_path)
    with pytest.raises(ReportError, match="pytest_version"):
        _generate(tmp_path, pytest_version="")


# -- loader -------------------------------------------------------------------

def test_load_report_accepts_a_generated_report(tmp_path):
    _build_workdir(tmp_path)
    report = _write_report(tmp_path)
    view = load_report(report, workdir=tmp_path, registry=ABILITIES)

    assert isinstance(view, ReportView)
    assert view.schema_version == "1"
    assert view.git_head == FAKE_HEAD
    assert view.git_dirty == ()
    assert view.plan == (PLAN_PATH,
                         _sha256_bytes((tmp_path / PLAN_PATH).read_bytes()))
    assert view.last_run_xml[0] == LAST_RUN_XML_PATH
    assert len(view.provenance) == 13
    assert {c for c, _ in view.card_states} == set(TARGET_CARDS)
    assert all(state == "VERIFIED" for _, state in view.card_states)
    assert view.state_of("V - Corporate Exile") == "VERIFIED"
    assert view.state_of("Mantis Blades") == "VERIFIED"
    with pytest.raises(KeyError):
        view.state_of("not a target card")
    assert len(view.testcases) == 9
    assert all(outcome == "PASSED" for _, outcome in view.testcases)
    assert view.evidence_model == EVIDENCE_MODEL


def test_load_report_never_reads_last_run_xml(tmp_path):
    _build_workdir(tmp_path)
    report = _write_report(tmp_path)
    load_report(report, workdir=tmp_path, registry=ABILITIES)
    (tmp_path / LAST_RUN_XML_PATH).unlink()      # the file is no longer there
    # ... yet the loader still succeeds: the digest was format-checked only
    view = load_report(report, workdir=tmp_path, registry=ABILITIES)
    assert view.last_run_xml[0] == LAST_RUN_XML_PATH


def test_load_report_rejects_a_tampered_provenance_file(tmp_path):
    _build_workdir(tmp_path)
    report = _write_report(tmp_path)
    (tmp_path / "data/Legend.csv").write_bytes(b"tampered\n")
    with pytest.raises(ReportError, match="provenance.sha256"):
        load_report(report, workdir=tmp_path, registry=ABILITIES)


def test_load_report_rejects_a_tampered_plan_file(tmp_path):
    _build_workdir(tmp_path)
    report = _write_report(tmp_path)
    (tmp_path / PLAN_PATH).write_bytes(b"tampered\n")
    with pytest.raises(ReportError, match="plan.sha256"):
        load_report(report, workdir=tmp_path, registry=ABILITIES)


def test_load_report_rejects_an_unhashable_provenance_entry(tmp_path):
    _build_workdir(tmp_path)
    env = _generate(tmp_path)
    env = _mutate(env, provenance=[
        dict(e, sha256="0" * 64) for e in env["provenance"]])
    with pytest.raises(ReportError, match="provenance.sha256"):
        load_report(_write_report(tmp_path, env), workdir=tmp_path,
                    registry=ABILITIES)


@pytest.mark.parametrize("bad", [
    "2026-12-23 12:00:00Z",        # not T-separated
    "2026-12-23T12:00:00",         # no UTC marker
    "2026-12-23T12:00:00+02:00",   # not UTC
    "2026-13-01T00:00:00Z",        # impossible month
    1700000000,                    # not a string
])
def test_load_report_rejects_bad_generated_at(tmp_path, bad):
    _build_workdir(tmp_path)
    env = _mutate(_generate(tmp_path), generated_at=bad)
    with pytest.raises(ReportError, match="generated_at"):
        load_report(_write_report(tmp_path, env), workdir=tmp_path,
                    registry=ABILITIES)


@pytest.mark.parametrize("bad", ["Z" * 40, "e" * 39, "e" * 41])
def test_load_report_rejects_bad_git_head(tmp_path, bad):
    _build_workdir(tmp_path)
    env = _mutate(_generate(tmp_path), git_head=bad)
    with pytest.raises(ReportError, match="git_head"):
        load_report(_write_report(tmp_path, env), workdir=tmp_path,
                    registry=ABILITIES)


def test_load_report_rejects_a_provenance_set_mismatch(tmp_path):
    _build_workdir(tmp_path)
    # fewer than 13 entries: the length guard fires first
    env0 = _generate(tmp_path)
    env = _mutate(env0, provenance=env0["provenance"][:-1])
    with pytest.raises(ReportError, match="13 entries"):
        load_report(_write_report(tmp_path, env), workdir=tmp_path,
                    registry=ABILITIES)
    # same count, wrong set (one path swapped for an unapproved file):
    # reaches the set-equality check
    swapped = _generate(tmp_path)
    data = b"an unapproved file\n"
    (tmp_path / "extra.txt").write_bytes(data)
    prov = [dict(e) for e in swapped["provenance"]]
    prov[-1] = {"path": "extra.txt", "sha256": _sha256_bytes(data)}
    swapped = _mutate(swapped, provenance=prov)
    with pytest.raises(ReportError, match="13-path list"):
        load_report(_write_report(tmp_path, swapped), workdir=tmp_path,
                    registry=ABILITIES)


def test_load_report_rejects_a_testcase_nodeid_mismatch(tmp_path):
    _build_workdir(tmp_path)
    env = _generate(tmp_path)
    env = _mutate(env, testcases=env["testcases"][:-1])
    with pytest.raises(ReportError, match="frozen nodeids"):
        load_report(_write_report(tmp_path, env), workdir=tmp_path,
                    registry=ABILITIES)


def test_load_report_rejects_a_non_passed_outcome(tmp_path):
    _build_workdir(tmp_path)
    env = _generate(tmp_path)
    tcs = [dict(e) for e in env["testcases"]]
    tcs[0]["outcome"] = "FAILED"
    env = _mutate(env, testcases=tcs)
    with pytest.raises(ReportError, match="PASSED"):
        load_report(_write_report(tmp_path, env), workdir=tmp_path,
                    registry=ABILITIES)


def test_load_report_rejects_a_wrong_card_state(tmp_path):
    _build_workdir(tmp_path)
    env = _generate(tmp_path)
    cs = [dict(e) for e in env["card_states"]]
    cs[0]["state"] = "STUB"          # the live auditor says VERIFIED
    env = _mutate(env, card_states=cs)
    with pytest.raises(ReportError, match="live auditor output"):
        load_report(_write_report(tmp_path, env), workdir=tmp_path,
                    registry=ABILITIES)


def test_load_report_rejects_a_missing_target_card(tmp_path):
    _build_workdir(tmp_path)
    env = _generate(tmp_path)
    env = _mutate(env, card_states=env["card_states"][:-1])
    with pytest.raises(ReportError, match="4 entries"):
        load_report(_write_report(tmp_path, env), workdir=tmp_path,
                    registry=ABILITIES)


def test_load_report_rejects_wrong_evidence_model(tmp_path):
    _build_workdir(tmp_path)
    env = _mutate(_generate(tmp_path),
                  evidence_model=EVIDENCE_MODEL[:-1] + "X")
    with pytest.raises(ReportError, match="evidence_model"):
        load_report(_write_report(tmp_path, env), workdir=tmp_path,
                    registry=ABILITIES)


def test_load_report_rejects_a_bad_envelope_sha256(tmp_path):
    _build_workdir(tmp_path)
    env = _generate(tmp_path)
    env["envelope_sha256"] = ("0" if env["envelope_sha256"][0] != "0"
                              else "1") + env["envelope_sha256"][1:]
    with pytest.raises(ReportError, match="envelope_sha256"):
        load_report(_write_report(tmp_path, env), workdir=tmp_path,
                    registry=ABILITIES)


def test_load_report_rejects_extra_or_missing_keys(tmp_path):
    _build_workdir(tmp_path)
    env = _mutate(_generate(tmp_path), sneaky="extra")
    with pytest.raises(ReportError, match="12 approved fields"):
        load_report(_write_report(tmp_path, env), workdir=tmp_path,
                    registry=ABILITIES)
    env2 = _generate(tmp_path)
    del env2["plan"]
    with pytest.raises(ReportError, match="12 approved fields"):
        load_report(_write_report(tmp_path, env2), workdir=tmp_path,
                    registry=ABILITIES)


def test_load_report_rejects_a_bad_schema_version(tmp_path):
    _build_workdir(tmp_path)
    env = _mutate(_generate(tmp_path), schema_version="2")
    with pytest.raises(ReportError, match="schema_version"):
        load_report(_write_report(tmp_path, env), workdir=tmp_path,
                    registry=ABILITIES)


def test_load_report_rejects_git_dirty_that_is_not_an_array(tmp_path):
    _build_workdir(tmp_path)
    env = _mutate(_generate(tmp_path), git_dirty="clean")
    with pytest.raises(ReportError, match="git_dirty"):
        load_report(_write_report(tmp_path, env), workdir=tmp_path,
                    registry=ABILITIES)


def test_load_report_rejects_non_json(tmp_path):
    _build_workdir(tmp_path)
    report = tmp_path / "data" / "coverage" / "report.json"
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text("{not json", encoding="utf-8")
    with pytest.raises(ReportError, match="JSON"):
        load_report(report, workdir=tmp_path, registry=ABILITIES)
