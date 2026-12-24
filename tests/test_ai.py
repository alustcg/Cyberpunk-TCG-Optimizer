import random

import pytest

from ctcg.agents import make_agent
from ctcg.agents.common import determinize, evaluate, win_prob
from ctcg.cards import validate_deck
from ctcg.cards.deckgen import random_deck
from ctcg.cards.deckio import load_decks, save_decks
from ctcg.engine import Game, Mulligan, Phase, RollGig
from ctcg.sim.runner import play_game
from ctcg.sim.tournament import round_robin, wilson
from helpers import get_db, table, legend


def new_game(seed=1, first=0):
    db = get_db()
    rng = random.Random(seed)
    return Game.new(db, random_deck(db, rng), random_deck(db, rng), seed=seed, first=first)


def _depth1_trace(spec, seed):
    """Play one full seeded game (player 0 = `spec`, player 1 = fixed `random`), logging every decision
    plus player-0's agent RNG streams. The stream covers Mulligan, RollGig, single-action and ordinary
    multi-action decisions, so two agents are equivalent iff these traces are identical."""
    db = get_db()
    drng = random.Random(seed * 7 + 3)
    d0, d1 = random_deck(db, drng), random_deck(db, drng)
    g = Game.new(db, d0, d1, seed=seed, first=seed % 2)
    a0 = make_agent(spec, seed * 31 + 1)
    a1 = make_agent("random", seed * 31 + 2)
    log = []
    for _ in range(600):
        if g.done:
            break
        p = g.active
        acts = g.legal_actions()
        ch = (a0 if p == 0 else a1).choose(g, acts)
        log.append((g.phase.value, p, len(acts), repr(ch),
                    a0.rng.getstate()[1][:3], a0.policy.rng.getstate()[1][:3]))
        g.step(ch)
    log.append(("END", g.winner, g.result, g.turn_number))
    return log


@pytest.mark.parametrize("seed", [1, 7, 42, 1234, 99991])
def test_abdw_depth1_is_compatibility_mode_identical_to_greedy(seed):
    """C1 hard gate: depth-1 `abdw` is a *compatibility mode*, not a literal one-ply minimax. It must equal
    `greedy:2` decision-for-decision — the selected action at every decision AND the agent's rng / policy-rng
    stream after each decision — across Mulligan, RollGig, single-action and ordinary multi-action decisions."""
    abdw = _depth1_trace("abdw:1:2:60", seed)
    greedy = _depth1_trace("greedy:2", seed)
    # The trace really must have exercised every decision category before we can claim equivalence over them.
    mine = [r for r in abdw if r[1] == 0 and r[0] != "ended"]
    assert any(r[0] == "mulligan" for r in mine), "corpus never reached a Mulligan decision"
    assert any(r[0] == "rollin" for r in mine), "corpus never reached a RollGig decision"
    assert any(r[0] == "main" and r[2] > 1 for r in mine), "corpus never reached a multi-action Main decision"
    assert abdw == greedy


# ---------------------------------------------------------------- Stage 3: depth-2+ Model C search


def _abdw_action_trace(depth, seed):
    """Player 0 = `abdw:<depth>`, player 1 = fixed `random`; log every one of player 0's decisions.
    Two identical traces iff the search is fully deterministic for a given seed."""
    db = get_db()
    drng = random.Random(seed * 7 + 3)
    d0, d1 = random_deck(db, drng), random_deck(db, drng)
    g = Game.new(db, d0, d1, seed=seed, first=seed % 2)
    a0 = make_agent("abdw:%d" % depth, seed * 31 + 1)
    a1 = make_agent("random", seed * 31 + 2)
    trace = []
    for _ in range(400):
        if g.done:
            break
        acts = g.legal_actions()
        ch = (a0 if g.active == 0 else a1).choose(g, acts)
        if g.active == 0:
            trace.append((g.phase.value, repr(ch)))
        g.step(ch)
    return trace


def test_abdw_search_is_deterministic():
    """The search uses no unseeded randomness: two runs of the same seed are decision-for-decision identical."""
    a = _abdw_action_trace(2, 11)
    b = _abdw_action_trace(2, 11)
    assert a == b and len(a) >= 3


def test_abdw_root_uses_only_the_supplied_legal_actions():
    """Root boundary (hard requirement): the root's candidate set is *exactly* the legal actions the caller
    supplied — never derived from hidden live-game information. We prove this by feeding the agent a strict
    subset of the legal options and asserting it can only ever choose from that subset. Every chosen action
    must also be legal in the full action list."""
    db = get_db()
    seed = 1007
    drng = random.Random(seed * 7 + 3)
    d0, d1 = random_deck(db, drng), random_deck(db, drng)
    g = Game.new(db, d0, d1, seed=seed, first=0)
    g.validate = True
    a0 = make_agent("abdw:2", 1)
    a1 = make_agent("random", 2)
    checked = 0
    for _ in range(600):
        if g.done:
            break
        p = g.active
        acts = g.legal_actions()
        agent = a0 if p == 0 else a1
        ch = agent.choose(g, acts)
        assert ch in acts                                        # legality at every decision
        if p == 0 and len(acts) >= 3 and not isinstance(acts[0], (Mulligan, RollGig)):
            sub = acts[:2]                                       # a strict subset: the agent must not reach beyond it
            assert agent.choose(g, sub) in sub
            checked += 1
        g.step(ch)
    assert checked >= 3, "corpus did not exercise several multi-action decisions"


def _ref_minimax(g, me, d, ev):
    """Reference full-enumeration minimax (no alpha-beta): the ground truth our pruned search must match."""
    if g.done or d == 0:
        return ev.score(g, me)
    acts = g.legal_actions()
    if not acts:
        return ev.score(g, me)
    vals = [_ref_minimax((lambda c: (c.step(a), c)[1])(g.clone()), me, d - 1, ev) for a in acts]
    return max(vals) if g.active == me else min(vals)


@pytest.mark.parametrize("seed", [1, 8])
@pytest.mark.parametrize("max_depth", [3, 2])
def test_abdw_alpha_beta_matches_full_minimax_reference(seed, max_depth):
    """Alpha-beta must not change the value: on a determinized world it must equal the full-enumeration minimax,
    for every depth up to `max_depth` (small states exercise the deepest chain; the busy state the shallower one)."""
    db = get_db()
    drng = random.Random(seed * 7 + 3)
    d0, d1 = random_deck(db, drng), random_deck(db, drng)
    g = Game.new(db, d0, d1, seed=seed, first=seed % 2)
    g.step(Mulligan(False)); g.step(Mulligan(False))
    while g.phase != Phase.MAIN:
        g.step(g.legal_actions()[0])
    me = g.active
    ev = make_agent("abdw:2", 5).ev
    agent = make_agent("abdw:2", 5)
    w = determinize(g, me, random.Random(1))
    for D in range(0, max_depth + 1):
        got = agent._search(w.clone(), me, D, float("-inf"), float("inf"))
        want = _ref_minimax(w.clone(), me, D, ev)
        assert abs(got - want) < 1e-6, (seed, D, got, want)


def test_abdw_model_c_min_node_takes_min_over_all_legal_opponent_actions():
    """Model C (C2): at an opponent node it takes the min over *every* legal opponent action — no opponent-side
    pruning. So the depth-1 value of an opponent node equals the min, over all its legal actions, of the score."""
    db = get_db()
    seed = 9
    drng = random.Random(seed * 7 + 3)
    d0, d1 = random_deck(db, drng), random_deck(db, drng)
    g = Game.new(db, d0, d1, seed=seed, first=seed % 2)
    g.step(Mulligan(False)); g.step(Mulligan(False))
    while g.phase != Phase.MAIN:
        g.step(g.legal_actions()[0])
    me = g.active
    ev = make_agent("abdw:2", 5).ev
    agent = make_agent("abdw:2", 5)
    checked = 0
    for wseed in (1, 2):
        w = determinize(g, me, random.Random(wseed))
        for a in w.legal_actions()[:4]:
            w2 = w.clone(); w2.step(a)
            if w2.done or w2.active == me:
                continue
            opp_acts = w2.legal_actions()
            if len(opp_acts) < 2:
                continue
            got = agent._search(w2.clone(), me, 1, float("-inf"), float("inf"))
            want = min((lambda c: (c.step(o), ev.score(c, me))[1])(w2.clone()) for o in opp_acts)
            assert abs(got - want) < 1e-6, (wseed, repr(a), got, want)
            checked += 1
    assert checked >= 2, "corpus did not exercise several opponent (min) nodes"


def test_abdw_depth2_determinizes_once_per_decision_node():
    """Determinize-once: each decision node samples exactly `n_det` worlds, shared by all its candidates — not
    once per candidate. (Mirrors the existing greedy invariant test, for the ABDW search root.)"""
    import ctcg.agents.greedy as gr
    db = get_db()
    seed = 31337
    drng = random.Random(seed * 7 + 3)
    d0, d1 = random_deck(db, drng), random_deck(db, drng)
    g = Game.new(db, d0, d1, seed=seed, first=0)
    a0 = make_agent("abdw:2", 1)
    a1 = make_agent("random", 2)
    calls = []
    real = gr.determinize
    gr.determinize = lambda game, me, rng: (calls.append(1), real(game, me, rng))[1]
    try:
        for _ in range(600):
            if g.done:
                break
            acts = g.legal_actions()
            ch = (a0 if g.active == 0 else a1).choose(g, acts)
            g.step(ch)
    finally:
        gr.determinize = real
    n_dec = a0.stats["decisions"]
    assert n_dec >= 3, "corpus did not exercise several decisions"
    assert len(calls) == n_dec * a0.n_det, (len(calls), n_dec, a0.n_det)


@pytest.mark.parametrize("spec", ["random", "greedy", "greedy:2", "mc:2:1:3"])
def test_every_agent_finishes_a_legal_game(spec):
    g = new_game(seed=7)
    g.validate = True                                   # every chosen action must be legal
    agents = [make_agent(spec, 1), make_agent(spec, 2)]
    while not g.done:
        g.step(agents[g.active].choose(g, g.legal_actions()))
    assert g.winner is not None or g.result in ("tie", "timeout")


def test_determinize_never_uses_the_rivals_real_hand_or_deck():
    from collections import Counter
    g = new_game(seed=3)
    real = Counter(i.card.full_name for i in g.players[1].hand + g.players[1].deck)
    real_uids = {i.uid for i in g.players[1].hand + g.players[1].deck}
    differs = 0
    for k in range(6):
        d = determinize(g, 0, random.Random(k))
        rv = d.players[1]
        assert len(rv.hand) == len(g.players[1].hand) and len(rv.deck) == len(g.players[1].deck)
        assert not real_uids & {i.uid for i in rv.hand + rv.deck}          # every card is freshly sampled
        differs += Counter(i.card.full_name for i in rv.hand + rv.deck) != real
    assert differs == 6                                                    # the rival's decklist is not leaked


def test_determinized_rival_cards_are_legal_for_their_legends_and_respect_copy_limits():
    from collections import Counter
    from ctcg.cards import ram_limits
    from ctcg.cards.deckgen import legal_pool
    g = new_game(seed=4)
    for k in range(5):
        d = determinize(g, 0, random.Random(k))
        rv = d.players[1]
        names = [s.inst.card.full_name for s in rv.legends]
        assert len({n.split(" - ")[0] for n in names}) == 3                # three distinct Legends
        allowed = {c.full_name for c in legal_pool(get_db(), names)}
        cards = Counter(i.card.full_name for i in rv.hand + rv.deck)
        assert set(cards) <= allowed and max(cards.values()) <= 3


def test_determinize_keeps_what_is_genuinely_known():
    g = new_game(seed=5)
    me, rv = g.players[0], g.players[1]
    me.legends[0].known = True
    rv.legends[1].face_up = True                                           # the rival has called one Legend
    rv.legends[2].revealed = True                                          # and one is revealed to me
    keep_me, keep_up, keep_rev = me.legends[0].inst.uid, rv.legends[1].inst.uid, rv.legends[2].inst.uid
    hidden_real = rv.legends[0].inst.card.full_name
    my_deck = sorted(i.card.full_name for i in me.deck)
    me.known_top_uid = me.deck[0].uid
    top = me.deck[0].uid
    ident = []
    for seed in range(10):
        d = determinize(g, 0, random.Random(seed))
        assert d.players[0].legends[0].inst.uid == keep_me                 # a Legend I looked at
        assert d.players[1].legends[1].inst.uid == keep_up and d.players[1].legends[2].inst.uid == keep_rev
        assert sorted(i.card.full_name for i in d.players[0].deck) == my_deck   # I know my own decklist
        assert d.players[0].deck[0].uid == top                                  # and the top card I know
        assert [i.uid for i in d.players[0].hand] == [i.uid for i in me.hand]    # my hand is exactly as it is
        ident.append(d.players[1].legends[0].inst.card.full_name)
    assert len(set(ident)) > 1 or ident[0] != hidden_real                  # the unrevealed Legend is re-sampled
    me.known_top_uid = top + 999                                            # a stale marker is ignored
    orders = {tuple(i.uid for i in determinize(g, 0, random.Random(s)).players[0].deck[:3]) for s in range(6)}
    assert len(orders) > 1


def test_rival_public_cards_are_untouched_and_counted_as_seen():
    g = new_game(seed=6)
    rv = g.players[1]
    from helpers import unit
    for _ in range(3):
        rv.trash.append(rv.deck.pop(0))
    trash_names = [i.card.full_name for i in rv.trash]
    d = determinize(g, 0, random.Random(1))
    assert [i.card.full_name for i in d.players[1].trash] == trash_names
    from collections import Counter
    total = Counter(i.card.full_name for i in d.players[1].hand + d.players[1].deck + d.players[1].trash)
    assert max(total.values()) <= 3                                         # seen copies count toward the limit


def test_greedy_judges_every_candidate_on_the_same_worlds():
    import ctcg.agents.greedy as gr
    g = new_game(seed=7)
    g.step(Mulligan(False)); g.step(Mulligan(False))
    while g.phase != Phase.MAIN:
        g.step(g.legal_actions()[0])
    calls = []
    real = gr.determinize
    gr.determinize = lambda game, me, rng: (calls.append(1), real(game, me, rng))[1]
    try:
        agent = make_agent("greedy:3", 1)
        acts = g.legal_actions()
        assert len(acts) > 3
        agent.choose(g, acts)
    finally:
        gr.determinize = real
    assert len(calls) == 3                                                  # n_det worlds per decision, not per candidate


def test_pruning_is_informed_and_only_happens_above_the_cap():
    from ctcg.agents.common import prune
    from ctcg.engine import Attack, Pass, Play, Payment, Sell, Target, Call
    acts = [Pass()] + [Sell(i) for i in range(30)] + [Attack(0, Target("gigs")), Play(0, Payment()), Call(0, Payment())]
    assert prune(acts, 50, random.Random(1)) == acts                        # nothing dropped under the cap
    kept = prune(acts, 6, random.Random(1))
    assert Pass() in kept and any(isinstance(a, Attack) for a in kept) and any(isinstance(a, Play) for a in kept)
    assert sum(isinstance(a, Sell) for a in kept) <= 2                      # sales are the least informative


def test_monte_carlo_rollouts_stop_at_the_start_of_my_next_turn_and_truncation_is_counted():
    g = new_game(seed=8)
    g.step(Mulligan(False)); g.step(Mulligan(False))
    while g.phase != Phase.MAIN:
        g.step(g.legal_actions()[0])
    me = g.active
    agent = make_agent("mc:1:1:2", 1)
    w = determinize(g, me, random.Random(1))
    start = w.turn_number
    agent._rollout(w, me)
    assert w.done or (w.phase == Phase.MAIN and w.active == me and w.turn_player == me and w.turn_number == start + 2)
    assert agent.stats["truncated"] == 0
    agent.MAX_ROLLOUT_STEPS = 3                                              # force truncation: it must be recorded
    agent._rollout(determinize(g, me, random.Random(2)), me)
    assert agent.stats["truncated"] == 1


def test_evaluation_prefers_more_gigs_and_is_decisive_when_the_game_ends():
    g = table()
    base = evaluate(g, 0)
    from helpers import gig
    gig(g, 0, 6, 3)
    assert evaluate(g, 0) > base and evaluate(g, 1) < evaluate(g, 0)
    assert 0.5 < win_prob(g, 0) < 1.0
    g._end_game(0, "gigs")
    assert evaluate(g, 0) > 1000 and evaluate(g, 1) < -1000


def test_greedy_clearly_beats_random_with_decks_swapped():
    db = get_db()
    rng = random.Random(11)
    wins = games = 0
    for i in range(10):
        d0, d1 = random_deck(db, rng), random_deck(db, rng)
        for swap in (0, 1):
            decks = (d0, d1) if not swap else (d1, d0)
            g = Game.new(db, decks[0], decks[1], seed=100 + i * 2 + swap, first=swap)
            play_game(g, [make_agent("greedy", i), make_agent("random", i + 50)])
            wins += g.winner == 0
            games += 1
    assert wins / games >= 0.8


def test_round_robin_counts_and_outputs(tmp_path):
    db = get_db()
    rng = random.Random(2)
    decks = [random_deck(db, rng) for _ in range(3)]
    res = round_robin(str(get_db().image_dir.parent), decks, 2, "random", workers=1, seed=4)
    for i in range(3):
        for j in range(3):
            assert res.games[i][j] == (0 if i == j else 2)
            assert res.wins[i][j] + res.wins[j][i] + res.ties[i][j] == res.games[i][j]
    lb = res.leaderboard()
    assert len(lb) == 3 and lb[0][1] >= lb[-1][1]
    res.to_json(tmp_path / "t.json")
    res.matrix_csv(tmp_path / "m.csv")
    assert (tmp_path / "t.json").exists() and (tmp_path / "m.csv").read_text().startswith("deck,")
    assert res.legend_effectiveness() and isinstance(res.card_effectiveness(min_decks=1), list)


def test_deck_json_round_trip(tmp_path):
    db = get_db()
    rng = random.Random(3)
    decks = [random_deck(db, rng) for _ in range(2)]
    save_decks(decks, tmp_path / "d.json", ["a", "b"])
    back, names = load_decks(tmp_path / "d.json")
    assert names == ["a", "b"] and [d.main for d in back] == [d.main for d in decks]
    assert all(not validate_deck(d, db) for d in back)


def test_wilson_interval_shrinks_with_more_games():
    assert wilson(0.5, 400) < wilson(0.5, 40) < wilson(0.5, 4)
    assert wilson(0.5, 0) == 1.0
