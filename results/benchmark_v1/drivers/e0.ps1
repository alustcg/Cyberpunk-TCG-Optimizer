# =============================================================================
# STUB — E0 driver (NOT approved, NOT executed)
# Stage 1.5 G2 authoring. Do not run until G3 approval.
# Spec: results/benchmark_v1/specs/E0.md
# =============================================================================
#
# Purpose: 17-BO3 per-deck completion anchor per revision (8 candidates x 2
# directions + 1 deck_01 self-match), zero-incomplete gate, seat coverage.
#
# Revisions:
#   base : C:/source/CPTCG-a632c62  (a632c6232f93fab0b3bef9842f13a3c942c06489)
#   head : C:/source/CyberpunkTCGOptimizer (47fdd4ea3463393f3c14a6c9bca8631135959da9)
#
# Shape (locked):
#   anchor = deck_01 (pool_01); 17 BO3 per revision; 17/17 decisive required.
#   per-deck: >=1 decisive match as first seat AND as second seat.
#   failure -> G5 abort, no substitutes.
#
# Execution vehicle (locked): E3 driver with a single pairing set, matches=1 —
# a direct play_match driver with the injective E3-band seed formula:
#   seed(p, o, m) = 1,000,000 + 10,000*p + 1,000*o + 10*m
#   (see results/benchmark_v1/seed_map.md)
#
# Pseudocode (to be implemented at G3, NOT part of G2):
#   for rev in (base, head):
#     db = load_cards(rev_dir / "data")
#     pool, names = load_decks(rev_dir / "results/benchmark_v1/shared_pool.json")
#     schedule = e0_schedule()          # 17 (p, o, m) slots incl. the self-match
#     for (p, o, m) in schedule:
#       S = 1_000_000 + 10_000*p + 1_000*o + 10*m
#       r = play_match(db, deck0, deck1, "bo3", "greedy", seed=S,
#                      policy0=NoSideboard(), policy1=NoSideboard())
#       record(...)
#     assert zero_incomplete and seat_coverage
#
# Output: results/benchmark_v1/outputs/e0_<rev>/
# Runtime: ~40 games per revision (< 1 min compute + startup).
#
# APPROVAL GATE: requires G3 sign-off. Until then this file is documentation only.

throw "E0 driver stub — not approved for execution (G2 authoring only)."
