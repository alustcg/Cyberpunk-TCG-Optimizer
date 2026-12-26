# =============================================================================
# STUB — E6 driver (NOT approved, NOT executed) — spec-only, G3-gated
# Authored 2026-12-26 (specification authoring only; no builder, no
# simulation, no executable integration — per approved decision).
# Spec: results/benchmark_v1/specs/E6.md
# =============================================================================
#
# Purpose: broader sideboard-policy separation + leave-one-deck-out (LODO)
# table-quality measurement on a 12-deck single-revision pool. BO1 only.
# Arms: C0 = NoSideboard (baseline), C1_F = TableSideboard(T_full),
# C1_L = TableSideboard(T_lodo(k)); C2 = FastSideboard (equivalence GATE ONLY,
# planning-only assertion vs TableSideboard; not an arm).
#
# Pool (locked, 12 decks): deck_14, deck_15, deck_17..deck_24
# (10 sideboard-bearing) + empty-sideboard controls deck_16 and pool_01
# (shared_pool index 0, source deck_01_Red-Yellow.json, SHA-256 pinned in
# specs/E6.md). Opponents always play NoSideboard in both competitive arms.
#
# Shape: T_full = 132 ordered-pair BO1 warm-up games (12x11, diagonal
# excluded); T_lodo(k) = T_full with deck k's row and column removed
# (110 game contributions) — REMOVAL-DEFINED; equivalence to a fresh
# reduced-pool rebuild is NOT claimed (see specs/E6.md section 7,
# condition 3 FAIL: index-keyed seeds).
# 2x2 cells X / C1_F / C1_L share the SAME held-out seed per
# (candidate, opponent, repeat): 12 x 11 x 10 = 1,320 seeds, 3,960 BO1 games.
#
# Seed band (seed_map.md section 7): E6_BASE = 40,000,000
#   WU   = E6_BASE + 1000*i + (j+1)                     i,j 0..11, i != j
#   EV   = E6_BASE + 200000 + 10000*(k+1) + 100*(j+1) + r   r 1..10
#   GATE = E6_BASE + 400000 + 100*(k+1) + (j+1)         (reserved)
#   BOOT = 40,600,002
#
# Pseudocode (to be implemented only on G3 approval, NOT part of this
# authoring pass):
#   verify 12-deck pool identities + SHA-256 (specs/E6.md section 4)
#   assert C0 table invariance; assert empty-sideboard no-op (deck_16, pool_01)
#   assert C2 gate: FastSideboard.plan == TableSideboard.plan (planning-only)
#   build T_full (132 WU BO1); derive T_lodo(k) by row/column removal
#   play X / C1_F / C1_L per (k, j, r) at shared EV seeds; opponents NoSideboard
#   paired bootstrap on opponent-deck clusters (unit in specs/E6.md section 9)
#
# Output (on G3 approval): results/benchmark_v1/outputs/e6_head/
#
# APPROVAL GATE: E6 is spec-only until explicit G3 approval. Until then
# this file is documentation only and throws on invocation.

throw "E6 not yet implemented — see specs/E6.md"
