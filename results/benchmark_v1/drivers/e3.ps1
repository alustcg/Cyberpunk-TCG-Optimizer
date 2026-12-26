# =============================================================================
# STUB — E3 driver (NOT approved, NOT executed)
# Stage 1.5 G2 authoring. Do not run until G3 approval.
# Spec: results/benchmark_v1/specs/E3.md
# =============================================================================
#
# Purpose: 720-BO3 full 9x9 pool pairwise matrix per revision (win rates,
# seat effects, per-revision incomplete counts). Within-revision claims only.
#
# Revisions:
#   base : C:/source/CPTCG-a632c62  (a632c6232f93fab0b3bef9842f13a3c942c06489)
#   head : C:/source/CyberpunkTCGOptimizer (47fdd4ea3463393f3c14a6c9bca8631135959da9)
#
# Locked shape:
#   P0..P8 = pool_01, pool_02, pool_04, pool_06, pool_07, pool_09, pool_10,
#            pool_11, pool_13 (fixed order)
#   pairs p = 0..35 (lexicographic i<j); orientations o in {0,1}; m = 0..9
#   36 x 2 x 10 = 720 BO3 per revision (1,440-2,160 games)
#
# Seed formula (spec-locked, injective over all 720 slots):
#   seed(p, o, m) = 1,000,000 + 10,000*p + 1,000*o + 10*m
#   actual maximum 1,351,090 (p=35, o=1, m=9)
#
# Per match (both revisions):
#   play_match(db, deck0, deck1, fmt="bo3", agent="greedy", seed=S,
#              policy0=NoSideboard(), policy1=NoSideboard())
#
# Why a driver (not the --pool CLI flag): HEAD's --pool loads text .deck files
# (ctcg.cards.textdeck.load_pool) and base has no --pool flag at all; the shared
# pool is a JSON array consumed by ctcg.cards.deckio.load_decks. An external
# Python driver is the only vehicle that works in BOTH revisions without source
# changes.
#
# Incomplete handling: HEAD may raise AbilityNotImplementedError — catch per
# match, record INCOMPLETE (reason, card/state), exclude from win-rate
# denominator, count toward the zero-incomplete gate. base silently drops
# unevaluable abilities (never incomplete).
#
# Pseudocode (to be implemented at G3, NOT part of G2):
#   for rev in (base, head):
#     db = load_cards(rev_dir / "data")
#     pool, names = load_decks(rev_dir / "results/benchmark_v1/shared_pool.json")
#     for p, (i, j) in enumerate(pairs(P=9)):
#       for o in (0, 1):
#         deck0, deck1 = (pool[i], pool[j]) if o == 0 else (pool[j], pool[i])
#         for m in range(10):
#           S = 1_000_000 + 10_000*p + 1_000*o + 10*m
#           record = safe_play_match(db, deck0, deck1, "bo3", "greedy", S)
#           aggregate(p, o, record)
#     emit matrix + seat effects + incomplete list
#
# Output: results/benchmark_v1/outputs/e3_<rev>/
# Runtime: ~3-5 min per revision @ 20 workers (anchor 11.6 games/s).
#
# APPROVAL GATE: requires G3 sign-off. Until then this file is documentation only.

throw "E3 driver stub — not approved for execution (G2 authoring only)."
