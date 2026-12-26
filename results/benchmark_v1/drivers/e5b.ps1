# =============================================================================
# STUB — E5b driver (NOT approved, NOT executed) — HEAD ONLY
# Stage 1.5 G2 authoring. Do not run until G3 approval.
# Spec: results/benchmark_v1/specs/E5.md
# =============================================================================
#
# Purpose: abdw (HEAD-only agent) vs greedy, 9-pool round robin, descriptive
# one-sided result. NO base revision run (base has no abdw.py, no registry
# entry) — hence no outputs/e5b_base.
#
# Hard gate (run first, abort E5b on failure):
#   abdw:1:2:60  ==  greedy   for the same seed
#   (depth-1 abdw degenerates to greedy; verified in src/ctcg/agents/abdw.py)
#
# abdw spec grammar: abdw[:depth[:n_det[:max_cands]]];
# defaults depth=2, n_det=2, max_cands=60 (src/ctcg/agents/__init__.py).
#
# Locked shape (s15_e3lock): 36 pairs x 10 games = 360 BO1 + mirror (seat-
# swapped) 360 = 720 games, HEAD only.
#
# Vehicle: external driver — HEAD's --pool flag loads text .deck directories
# (ctcg.cards.textdeck.load_pool), NOT the JSON shared pool; load
# shared_pool.json via ctcg.cards.deckio.load_decks and call
# round_robin(..., spec="greedy", spec1="abdw", seed=S, ...) directly.
#
# Seed band: use the E3 band family (1,000,000+) with a distinct offset so E5b
# seeds never collide with E0/E3 (p, o, m) slots; DO NOT use the
# SideboardPlanner 9,000,000+ probe band (different workstream; see
# seed_map.md section 4/6).
#
# Pseudocode (to be implemented at G3, NOT part of G2):
#   rev = head only
#   db = load_cards(rev_dir / "data")
#   pool, names = load_decks("results/benchmark_v1/shared_pool.json")
#   assert gate: play abdw:1:2:60 vs greedy at fixed seeds -> identical outcomes
#   for p in pairs(9): for m in range(10):
#     S = e5b_seed(p, m)
#     record abdw(P0) vs greedy(P1) at S; mirror greedy(P0) vs abdw(P1) at S'
#   emit per-pair + aggregate win rate + CI vs greedy
#
# Output: results/benchmark_v1/outputs/e5b_head/
# Runtime: ~2-3 min (720 BO1 @ anchor 11.6 games/s + overhead).
#
# APPROVAL GATE: optional experiment; requires explicit G3 approval.
# Until then this file is documentation only.

throw "E5b driver stub — not approved for execution (G2 authoring only)."
