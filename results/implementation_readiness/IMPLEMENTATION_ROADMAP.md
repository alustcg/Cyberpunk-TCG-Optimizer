# Implementation Roadmap

**Date:** 2026-12-13  
**Based on:** Read-only implementation readiness assessment of the Cyberpunk TCG Optimizer

---

## Current State Summary

| Area | Status | Maturity |
|---|---|---|
| Card DB & Rules Engine | Partial (complete for in-scope cards) | High — 262 tests pass, 1,980/1,980 decisive games |
| Deck Construction & Validation | Implemented | High — round-trip tested, legality enforced |
| Legend-Centered Building | Implemented (mechanical only) | Medium — no strategic intelligence |
| Optimization Engine | Implemented (basic GA) | Medium — functional but not tuned |
| Game Simulation & AI | Implemented (4 agent tiers) | High — all agent types tested |
| Competitive Evaluation | Implemented (BO1/BO3/sideboard) | High — Phase 6.3 complete |
| Sideboarding | Implemented (mechanical) | Medium — no human-readable recommendations |
| Strategy Explanations | Partial (basic action descriptions) | Low — no strategic narrative |
| Deck Import/Export | Implemented (JSON only) | Medium — local use only |
| UX / User Interface | Partial (functional, minimal) | Low — development tool, not product |

**Overall: ~65% of the intended product is implemented and tested.**

The mechanical core (engine, rules, simulation, tournament, optimiser) is solid and verified. The strategic intelligence layer (explanations, recommendations, synergy analysis) is largely absent. The UI is functional but not polished.

---

## Top 5 Remaining Tasks (Prioritized)

### 1. Strategy Explanation Engine
**Why first:** The optimizer produces decks but cannot explain *why*. This is the single biggest gap between a working tool and a useful product.

**Scope:**
- Build a rule-based strategy engine that scores each card's contribution to the deck (synergy with legend, coverage of opponent archetypes, tempo/value ratio)
- Generate per-legend strategy guides (key combos, win conditions, common matchups)
- Add win-probability estimation per turn (using LearnedEval or Monte Carlo sampling)
- End-game analysis: "Player 1 is ahead because of X, Y, Z"
- UI integration: strategy panel in the deck detail view

**Effort:** 2–3 weeks  
**Dependencies:** LearnedEval training pipeline (see task 2), describe.py (existing)

---

### 2. LearnedEval Training Pipeline
**Why second:** The learned agent is a placeholder. Without a trained model, the "learned" tier is non-functional. This also enables win-probability estimation for task 1.

**Scope:**
- Training data generator: play N games with mixed agents, collect state snapshots + outcomes
- Feature engineering pipeline: convert game state to feature vector (NAMES features exist)
- Training script: logistic regression (existing) or upgrade to small MLP
- Model evaluation: validation split, accuracy metrics, comparison vs greedy/MCTS
- Model shipping: include a pre-trained model in the project
- GPU support: optional CUDA training path (RTX 4090 available)

**Effort:** 2–3 weeks  
**Dependencies:** None (self-contained)  
**Blocks:** Task 1 (strategy explanations)

---

### 3. Sideboard Recommendation Engine
**Why third:** Sideboarding is mechanically correct but produces no human-readable output. Users cannot act on the optimizer's sideboard decisions.

**Scope:**
- Per-legend sideboard recommendations: "vs Legend X: remove A, B, C; add D, E, F"
- Rationale generation: explain why each card is removed/added (matchup stats from MatchupTable)
- Sideboard strategy per opponent archetype
- UI integration: sideboard panel in the deck detail view
- Integration with tournament results: auto-generate sideboard guide from matchup matrix

**Effort:** 1–2 weeks  
**Dependencies:** MatchupTable (existing), tournament harness (existing)

---

### 4. Deck Synergy Analysis & Legend Scoring
**Why fourth:** Deck construction is mechanical (legality check) but has no strategic depth. Users cannot discover which cards pair well together.

**Scope:**
- Card synergy scoring: for each card pair, compute win rate lift when both are in the deck
- Legend-card affinity: which cards pair best with which legend (from tournament data)
- Deck score: composite metric combining synergy, coverage, tempo
- UI: synergy heatmap in the deck builder, legend recommendation based on card pool
- "What if" analysis: show how replacing one card affects deck score

**Effort:** 1–2 weeks  
**Dependencies:** Tournament results (existing), MatchupTable (existing)

---

### 5. UI Polish & Product Readiness
**Why fifth:** The UI is functional but reads as a development tool. A polished UI is needed for the product to be usable by non-developers.

**Scope:**
- Responsive design (mobile/tablet)
- Dark mode
- Deck builder with drag-and-drop, real-time legality feedback
- Game playback with pause/step/speed controls
- A/B deck comparison view
- Onboarding tutorial
- Keyboard shortcuts
- Accessibility (ARIA labels)
- i18n (at minimum, English + one other language)

**Effort:** 3–4 weeks  
**Dependencies:** None (self-contained)

---

## Recommended Sequence

```
Week 1-3:   Task 2 — LearnedEval Training Pipeline
            (unblocks strategy explanations and win probability)

Week 3-5:   Task 1 — Strategy Explanation Engine
            (requires trained model from Task 2)

Week 5-6:   Task 3 — Sideboard Recommendation Engine
            (can start in parallel with Task 1, uses existing data)

Week 6-8:   Task 4 — Deck Synergy Analysis & Legend Scoring
            (builds on tournament data, independent of Tasks 1-3)

Week 8-12:  Task 5 — UI Polish & Product Readiness
            (integrates all previous work into a cohesive product)
```

**Total estimated timeline: 10–12 weeks to product readiness.**

---

## What Can Be Delivered First (Immediate Value)

The following can be delivered within **1 week** and provides immediate user value:

1. **Sideboard recommendation generator** (Task 3, partial)
   - Script that reads tournament results and outputs per-legend sideboard recommendations
   - ~3 days to implement
   - Immediate value: users get actionable sideboard advice from existing data

2. **Deck score report** (Task 4, partial)
   - Script that scores a deck using existing tournament data
   - ~2 days to implement
   - Immediate value: users get a quick quality assessment of their deck

3. **Win probability estimator** (Task 1, partial)
   - Simple Monte Carlo win probability estimate per turn
   - ~2 days to implement
   - Immediate value: users get a "who is ahead" indicator during game playback

---

## Risks & Mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| LearnedEval model is too weak (logistic regression) | Strategy explanations lack depth | Upgrade to small MLP or gradient-boosted trees; GPU training available |
| Tournament data is limited (12 decks) | Synergy analysis may not generalize | Expand deck pool before running synergy analysis |
| UI scope creep | Timeline extends beyond 12 weeks | Strictly scope Task 5; defer i18n and accessibility to v2 |
| New cards added without engine support | Engine breaks | Add card-onboarding checklist; engine tests cover all card types |
| 5 unresolved Jackie Welles identities | Data integrity concern | Track as known issue; do not resolve in this phase |

---

## Success Criteria for Product Readiness

| Criterion | Target |
|---|---|
| Test suite | 100% pass (264/264) |
| Trained LearnedEval model | Included in project, accuracy > 70% on validation set |
| Strategy explanations | Every deck has a strategy panel with card-level rationale |
| Sideboard recommendations | Every deck has per-legend sideboard guide |
| Deck scoring | Every deck has a composite score (0-100) with breakdown |
| UI | Responsive, dark mode, drag-and-drop deck builder, game playback |
| Documentation | README with setup, usage, and strategy guide |
