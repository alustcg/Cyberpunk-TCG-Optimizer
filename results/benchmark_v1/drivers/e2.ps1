# =============================================================================
# STUB — E2 driver (NOT approved, NOT executed)
# Stage 1.5 G2 authoring. Do not run until G3 approval.
# Spec: results/benchmark_v1/specs/E2.md
# =============================================================================
#
# Purpose: seeded 9-deck pool evaluation per revision (population = exactly the
# 9 shared pool decks, 1 generation, 0 offspring). Output = per-deck gauntlet
# win rate in gen_001.json. Workload: 462 BO3 + 66 BO1 (510/528 note in spec).
#
# Primary command (locked, s15_e3lock; --out remapped to G2 stubs):
#   base : cd C:\source\CPTCG-a632c62
#   head : cd C:\source\CyberpunkTCGOptimizer
#   python -m ctcg.optim.optimiser --data data --fmt bo3 --agent greedy
#     --population 9 --offspring 0 --generations 1 --matches 3
#     --seed-decks results\benchmark_v1\shared_pool.json
#     --benchmark-decks results\benchmark_v1\shared_pool.json
#     --holdout 8 --holdout-matches 2 --holdout-every 2 --hof 4 --gauntlet 6
#     --workers 20 --seed 1 --out results\benchmark_v1\outputs\e2_<rev>
#
# NOTE: the base worktree C:\source\CPTCG-a632c62 does NOT contain
# results\benchmark_v1\ (G2 writes are scoped to the main worktree). At G3,
# either copy shared_pool.json into that worktree byte-identical (verify
# SHA-256 of shared_pool.json and of all 9 source decks before each run) or
# pass the HEAD worktree's copy by absolute path (read-only). Do not modify
# either worktree's source/ or data/.
#
# Discrepancy: an earlier E2 variant (s15_510msg.txt L86) used --gauntlet 10,
# no --benchmark-decks, no --hof, --holdout-every 5. Use the primary command
# above; the variant is documented in specs/E2.md for the record only.
#
# Output: results/benchmark_v1/outputs/e2_<rev>/
# Runtime: ~2-4 min per revision (anchor 11.6 games/s @ 20 workers; paired
# report phase is sequential ~66 BO1).
#
# APPROVAL GATE: requires G3 sign-off. Until then this file is documentation only.

throw "E2 driver stub — not approved for execution (G2 authoring only)."
