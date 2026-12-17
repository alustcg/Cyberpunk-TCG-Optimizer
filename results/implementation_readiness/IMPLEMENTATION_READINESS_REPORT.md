# Cyberpunk TCG Optimizer — Implementation Readiness Report

**Date:** 2026-12-13  
**Assessment Type:** Read-only readiness assessment  
**Machine:** Intel Core Ultra 7 265K (8P+12E), 64 GB RAM, RTX 4090 24 GB  
**Python:** 3.15.3, pytest 9.2.0

---

## 1. Executive Summary

The Cyberpunk TCG Optimizer is a **mechanically complete and well-tested** card game optimization tool. The rules engine, simulation harness, tournament framework, and genetic algorithm optimiser are all functional and verified by 262 passing tests and a completed Phase 6.3 benchmark (1,980/1,980 decisive games).

**However, the strategic intelligence layer is largely absent.** The optimizer can build decks and evaluate them, but it cannot explain *why* a deck works, recommend sideboarding, or provide strategy guidance. The UI is functional but reads as a development tool rather than a product.

### Overall Assessment: ~65% Implemented

| Tier | Status | Detail |
|---|---|---|
| **Core Mechanics** (engine, rules, simulation) | ✅ Complete | 262/264 tests pass, 1,980/1,980 decisive games |
| **Competitive Tools** (tournament, BO1/BO3, sideboard) | ✅ Complete | Phase 6.3 delivered, Wilson scoring, matchup matrix |
| **Optimization** (GA, deck generation) | ✅ Functional | Works correctly, not tuned for speed |
| **Strategic Intelligence** (explanations, recommendations, synergy) | ❌ Missing | No strategy engine, no LLM integration, no card synergy scoring |
| **UI / Product Readiness** | ⚠️ Partial | Functional web UI, no polish, no mobile, no dark mode |

---

## 2. Capability Area Assessment

### 2.1 Card DB & Rules Engine — PARTIAL (complete for in-scope cards)

**What works:**
- `engine/game.py`: Deterministic rules engine with `step()` and `pump()` lifecycle
- `engine/state.py`: Plain-data state (no hidden mutable state)
- `engine/actions.py`: Legal action generation
- `engine/effects.py`: Effect resolution
- `engine/programs.py`: Program/trigger system
- `engine/abilities.py`, `abilities_legends.py`, `abilities_units.py`: Per-card ability implementations
- `engine/steps.py`: Step ordering
- `cards/models.py`: Card dataclass
- `cards/loader.py`: CardDB with JSON loading

**Evidence:**
- 262 tests pass covering engine steps, actions, effects, programs, abilities
- Phase 6.3: 1,980/1,980 decisive games (0 drawn, 0 incomplete)
- Independent verification passed

**Gaps:**
- No support for new card types not yet implemented
- No automatic rule-consistency checker (verify all card JSON fields are used by the engine)
- 5 unresolved Jackie Welles identities (data issue, not engine issue)

**Assessment:** The engine is the most mature component. It is deterministic, tested, and complete for the current card set.

---

### 2.2 Deck Construction & Validation — IMPLEMENTED

**What works:**
- `cards/deck.py`: Deck dataclass, legality rules (40-50 main, max 7 sideboard, uniqueness)
- `cards/validate.py`: Deck validation
- `cards/deckgen.py`: `random_deck()` for optimiser gauntlet and benchmarks
- `cards/deckio.py`: `deck_from_dict()`, `deck_to_dict()`, `load_decks()`

**Evidence:**
- Tests for deck construction, validation, round-trip import/export
- Phase 6.3: 12 valid decks, no legality errors

**Gaps:**
- No deck construction UI with drag-and-drop
- No real-time legality feedback in the web UI
- No import from external deck sites (cyberpunktcg.com)

**Assessment:** Deck objects are immutable value objects. Validation is thorough. DeckIO round-trip is verified.

---

### 2.3 Legend-Centered Building — IMPLEMENTED (mechanical only)

**What works:**
- `cards/models.py`: Legend type
- `engine/abilities_legends.py`: Legend-specific ability implementations
- `deckgen.py`: Random deck generation respects legend constraints
- `ui/server.py`: Legend picker in deck builder

**Evidence:**
- Legend abilities tested
- Phase 6.3: all 12 decks have valid legends
- BO1/BO3 logic includes legend reveal (game 1 hidden)

**Gaps:**
- No legend-specific strategy suggestions
- No legend synergy scoring (which cards pair best with which legend)
- No automatic legend recommendation based on card pool

**Assessment:** Legend-centered building is enforced by the rules engine. Strategic intelligence for legend selection is absent.

---

### 2.4 Optimization Engine — IMPLEMENTED (basic GA)

**What works:**
- `optim/optimiser.py`: GA with mutation+crossover, ProcessPoolExecutor, Bo1/Bo3 sideboarding, Wilson score, held-out champion test, gauntlet opponents
- `optim/matchup.py`: MatchupTable (prior=12.0), card-vs-Legend learning
- `optim/genome.py`: GA operators (crossover, mutate, diff, key, copy_deck)

**Evidence:**
- GA operators tested
- Phase 6.3: 1,980 matches completed
- Optimiser produces legal decks (mutation+crossover preserve legality)
- Held-out champion test validates overfitting guard

**Gaps:**
- No convergence analysis (fitness plateau detection)
- No adaptive mutation rate
- No multi-objective optimization
- No GPU acceleration (CPU-only)
- No checkpoint/resume for long GA runs

**Assessment:** GA is functional but basic. The bottleneck is per-game simulation (CPU-bound), not the GA loop itself.

---

### 2.5 Game Simulation & AI — IMPLEMENTED (4 agent tiers)

**What works:**
- `agents/basic.py`: RandomAgent
- `agents/greedy.py`: GreedyAgent with lookahead
- `agents/mcts.py`: MonteCarloAgent (n_det=6, top_k=6, horizon_turns=1, MAX_ROLLOUT_STEPS=800)
- `agents/learned.py`: LearnedEval (logistic regression, JSON model, no numpy needed)
- `agents/common.py`: DEFAULT_WEIGHTS, hidden-info handling
- `sim/runner.py`: `play_game()`, `run_many()`, max_steps=20000 guard
- `sim/match.py`: BO1/BO3 with tournament rules, sideboarding, pick_first, hidden legend

**Evidence:**
- All 4 agent types tested
- BO1/BO3 match logic tested
- Phase 6.3: 1,980 decisive games
- MCTS is deterministic (seeded)

**Gaps:**
- No trained LearnedEval model ships with the project
- MCTS rollout horizon is limited (1 turn)
- No policy gradient or RL training pipeline
- No self-play training loop
- No model export/import standard
- No GPU acceleration for MCTS rollouts

**Assessment:** Agent hierarchy is complete (random → greedy → MCTS → learned). MCTS is the strongest agent but is CPU-bound. LearnedEval is a placeholder — no training infrastructure exists.

---

### 2.6 Competitive Evaluation (BO1/BO3/Sideboard) — IMPLEMENTED

**What works:**
- `sim/match.py`: BO1/BO3 with tournament rules, sideboard policy, pick_first semantics, hidden legend game 1
- `sim/tournament.py`: `round_robin()`, TournamentResult, wilson(), leaderboard(), card_effectiveness(), legend_effectiveness(), to_json(), matrix_csv(), print_report()
- `sim/runner.py`: `play_game()`, `run_many()`

**Evidence:**
- BO1/BO3 tested
- Sideboard logic tested
- Phase 6.3: 1,980 matches (BO1 and BO3 mixed)
- Tournament harness tested
- Wilson score computation tested
- Final report delivered: P0 wins 981 (49.5%), P1 wins 999 (50.5%)

**Gaps:**
- No ELO rating system
- No head-to-head confidence intervals in the UI
- No tournament bracket (single/double elimination)
- No meta analysis (which cards appear most in top decks)
- No historical trend tracking

**Assessment:** The tournament harness is the core competitive tool. It is complete and tested.

---

### 2.7 Sideboarding — IMPLEMENTED (mechanical)

**What works:**
- `sim/match.py`: Sideboard policy (swap cards between main and sideboard, re-sideboard from original list before game 3)
- `optim/optimiser.py`: Bo3 sideboarding in GA fitness function
- `optim/matchup.py`: MatchupTable tracks per-(card, legend) and per-legend points/games

**Evidence:**
- Sideboard logic tested
- Phase 6.3 BO3 matches include sideboarding
- Optimiser uses sideboard-aware fitness

**Gaps:**
- No human-readable sideboard recommendations
- No sideboard optimization independent of the GA
- No sideboard strategy explanation in the UI

**Assessment:** Sideboarding is mechanically correct and integrated into the competitive evaluation. The strategic intelligence layer is absent.

---

### 2.8 Strategy Explanations — PARTIAL (basic action descriptions)

**What works:**
- `ui/describe.py`: Human-readable action descriptions
- `ui/trace.py`: `play_traced()` with MAX_FRAMES=2500, action descriptions, option count, state snapshot, optional explain scoring
- `agents/common.py`: DEFAULT_WEIGHTS evaluation for quick policy scoring

**Evidence:**
- Action descriptions tested
- Trace frames tested
- UI server exposes trace endpoint

**Gaps:**
- No strategic narrative (why this move, what the plan is)
- No end-game analysis (who is ahead and why)
- No win probability estimation per turn
- No card synergy explanations
- No legend strategy guide

**Assessment:** `describe.py` is a basic action describer. It is not a strategic engine. No LLM integration or rule-based strategy engine exists.

---

### 2.9 Deck Import/Export — IMPLEMENTED (JSON only)

**What works:**
- `cards/deckio.py`: `deck_from_dict()`, `deck_to_dict()`, `load_decks()`
- `ui/server.py`: Deck list, deck detail endpoints

**Evidence:**
- Round-trip tested
- UI exposes deck list and detail endpoints
- Phase 6.3 used decks loaded from data/ directory

**Gaps:**
- No export to external formats (JSON is the only format)
- No import from cyberpunktcg.com or other deck sites
- No deck sharing (URL-based)
- No deck versioning/history
- No deck comparison UI

**Assessment:** DeckIO is functional for local use. No external interoperability.

---

### 2.10 UX / User Interface — PARTIAL (functional, minimal)

**What works:**
- `ui/server.py`: Local web app (127.0.0.1:8765), card browser, deck builder, game viewer, optimiser dashboard
- `ui/describe.py`: Action descriptions
- `ui/trace.py`: Game trace
- `tests/ui/`: Browser smoke test (skipped — no node/jsdom)

**Evidence:**
- UI server tested (1 env failure)
- Card browser, deck builder, game viewer, optimiser dashboard all functional
- Binds to 127.0.0.1 only (no external access)

**Gaps:**
- No mobile-responsive design
- No dark mode
- No keyboard shortcuts
- No deck building with drag-and-drop
- No real-time game playback with pause/step
- No A/B deck comparison
- No strategy guide page
- No onboarding/tutorial
- No i18n
- No accessibility (ARIA)

**Assessment:** UI is functional but minimal. It is a local development tool, not a polished product.

---

## 3. Test Evidence

| Metric | Value |
|---|---|
| Tests collected | 264 |
| Tests passed | **262** (99.2%) |
| Tests failed | 1 (environment permission issue) |
| Tests skipped | 1 (node/jsdom unavailable) |
| Duration | 18.77 s |
| Phase 6.3 | 1,980/1,980 decisive games (0 drawn, 0 incomplete) |

**Conclusion:** The codebase is well-tested. The single failure is an environment issue, not a code defect. All core logic is verified.

---

## 4. Performance Profile

| Metric | Value |
|---|---|
| Throughput (18 workers) | 15.68 games/s |
| Throughput (4 workers) | 4.21 games/s |
| Scaling efficiency (4→18) | 82.8% |
| Memory per worker | ~30 MB |
| Memory (18 workers, peak) | ~520 MB |
| GPU usage | None (all CPU) |

**Conclusion:** The optimizer is CPU-bound. The parallelism model (ProcessPoolExecutor) scales well up to 12 workers. 18 workers is the optimal configuration for this machine. Memory is not a constraint.

---

## 5. What's Missing for Product Readiness

| Priority | Gap | Effort |
|---|---|---|
| 1 | Strategy explanation engine | 2-3 weeks |
| 2 | LearnedEval training pipeline | 2-3 weeks |
| 3 | Sideboard recommendation engine | 1-2 weeks |
| 4 | Deck synergy analysis & legend scoring | 1-2 weeks |
| 5 | UI polish & product readiness | 3-4 weeks |

**Total: 10-12 weeks to product readiness.**

---

## 6. Risks

| Risk | Impact | Mitigation |
|---|---|---|
| LearnedEval model too weak | Strategy explanations lack depth | Upgrade to MLP; GPU training available |
| Limited tournament data (12 decks) | Synergy analysis may not generalize | Expand deck pool |
| UI scope creep | Timeline extends | Strictly scope; defer i18n to v2 |
| New cards without engine support | Engine breaks | Card-onboarding checklist |
| 5 unresolved Jackie Welles identities | Data integrity concern | Track as known issue |

---

## 7. Recommendation

The project is in a **strong mechanical foundation** state. The engine, simulation, and tournament tools are production-quality for the current card set.

**To reach product readiness**, the focus should shift from "make it work" to "make it explain":

1. **Train a LearnedEval model** (2-3 weeks) — unblocks win probability and strategy
2. **Build a strategy explanation engine** (2-3 weeks) — the biggest differentiator
3. **Generate sideboard recommendations** (1-2 weeks) — immediate user value
4. **Add deck synergy scoring** (1-2 weeks) — strategic depth
5. **Polish the UI** (3-4 weeks) — product readiness

**Total: 10-12 weeks to a usable, explainable product.**

The 5 unresolved Jackie Welles identities should be tracked as a known data issue and resolved separately from the roadmap.
