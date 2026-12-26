# Technical audit (December 2026)

**Scope and sources.** Rules questions were checked only against the supplied Comprehensive Rules, Tournament Rules and card
text (rule numbers are cited). Nothing was taken from other sources. Where the supplied material did not settle a question it
was put to the project owner (section 1.3) instead of being decided. **The audit brief I received stops in the middle of section 3 ("Future
Gig..."), so sections after that point were not covered; please send the rest.**

Evidence standard: a "confirmed defect" is supported by a rule, card wording or demonstrably wrong program behaviour; every
fix has a regression test (`tests/test_audit.py`, `tests/test_ai.py`, `tests/test_engine.py`, `tests/test_tune.py`).

## 1. Game engine

### 1.1 Confirmed defects (fixed)
| # | Defect | Evidence | Fix |
|---|---|---|---|
| E1 | **Two thefts bypassed the theft process.** Appetite for Destruction ("it also steals a Gig") and Gorilla Arms moved Gigs directly, so Alt Cunningham could not prevent them, steal triggers (6th Street Recruits, V Roamer, Wraith Marauders, Maelstrom Goons, Rogue, Evelyn, ...) never fired, "can't steal" restrictions (Chrome Fang, Westbrook) did not apply and "stole this turn" was not recorded. | 11.5.1: stealing is one game process with an actor (11.5.1.1; an effect may name the actor, here "it"); "would be stolen" effects apply to every theft (11.5.1.5); each stolen Gig is separate (11.5.1.6.2) and triggers "when stolen" (11.5.1.7). | One engine method `Game.begin_steal` (+ `Game.stealable` for restrictions) now serves attacks and effects. Prevention is recorded on the theft in progress. Swaps are still not thefts (6.7.2). Tests: `test_appetite_*`, `test_gorilla_arms_*`, `test_effect_thefts_*`, `test_swaps_are_not_thefts_*`. |
| E2 | **Payment enumeration could not express the owner's real choices.** Both payment modes only ever spent the left-most face-down Legends and ignored that the owner may know some of them (Kiroshi Optics, Arasaka Emergency Radioport). The "full" mode was therefore incomplete. | 5.7.2: any Legend in the Legends area may be spent; 5.7.4: a looked-at Legend is known to its owner. | Unknown face-down Legends are interchangeable (count only, left-most first); known face-down and face-up Legends are individual choices. Default mode spends unknown ones first and keeps known/face-up Legends ready. Tests: `test_known_face_down_legends_*`, `test_full_payment_mode_*`. |
| E3 | **A Program caught by the end of the game was left in limbo** (e.g. Shattered Memories drawing from an empty deck). The game was over, so play was unaffected, but card accounting was inconsistent. Found by the new invariants. | Strict invariant `limbo == Programs on the stack`. | `_end_game` sends such Programs to their destination first. Test: `test_a_program_caught_by_the_end_of_the_game_*`. |

### 1.2 Verified against the supplied rules (no change needed)
- **Fights** (11.4): higher power wins; equal power, both lose; a power-0 Unit cannot defeat; fight-win/lose triggers become pending and resolve after the fight; "wins all fights against CORPO" (Johnny) overrides power; fight immunity, Reboot Optics and Safety Override behave as worded.
- **Trigger ordering** (10.11-10.14): the turn player's pending effects resolve first, each player orders their own; new triggers wait for the current effect.
- **Call** (5.7.3, 11.14): once per turn *including Calls granted by effects*; the engine's free Calls (Chrome Reverie, Tyger's Whisper, T-Bug, Radioport, Panam) all respect it.
- **Replacement** (10.24-10.29): Deadman Transmitter (mandatory) is applied before Jackie Welles' optional replacement; only one Deadman per defeat.
- **Gear** (4.12, 11.6): Gear moves with its host to hand/deck/trash; a defeated Legend goes to trash then is removed from the game while its Gear stays; bottom-deck order is random.
- **Overtime and victory** (1.10-1.17, 8.6.1): 7 Gigs checked at the start of the turn before readying; overtime after two consecutive turns begun with an empty fixer; immediate win in overtime; simultaneous = tie; drawing from an empty deck loses.
- **Hidden information in legal-action generation:** actions are generated only for the deciding player from their own information; face-down Legend slots are indistinguishable in `Call` actions. No leak found.
- **Invariants:** the old check covered card counts and dice. It now also checks uid uniqueness across all zones, each card in exactly one zone, owner = zone owner, Gear only on Units/face-up Legends and only Gear cards attached, Legends only in the Legends area or on the field, Gig uid uniqueness, per-die conservation, fixer duplicates, Programs in limbo = Programs on the stack, no leftover work in a settled state. 4,000 random games passed with these checked after every move (`tests/test_audit.py` also proves each check fires on a corrupted state).

### 1.3 Rulings received from the project owner (December 2026) - all implemented and tested
| # | Question | Ruling | Engine behaviour / test |
|---|---|---|---|
| 1 | Spending a face-up Legend (rule 5.7.2.2 vs the CSV `sell_tag`) | All Legends are spendable, but only while in the Legends area. | Legends in the Legends area (face-up or face-down) can pay; a Legend that has been played onto the field cannot. `test_ruling_1_*` |
| 2 | Gorilla Arms bonus steal: who is the actor? | Whatever the Gear is equipped to (a Unit, or a Legend on the field). | The host performs the theft, so its steal triggers, prevention and restrictions apply, including Legend-only ones (Rogue Amendiares - Preem Solo, Westbrook). `test_ruling_2_*` |
| 3 | Does "steals N fewer Gigs" (Take Control) apply to effect steals? | Yes. | `Game.steal_count` reduces attack steals and effect steals (Gorilla Arms, Appetite for Destruction) alike; a reduction to zero removes the theft. `test_ruling_3_*` |
| 4 | May the Legend being Called be spent to pay for its own Call? | Yes. | Allowed (already the case). `test_ruling_4_*` |
| 5 | "Once per turn" for Call | Per player per turn; a player may also Call in response when a rival attacks, like declaring a Blocker or a Quick effect. | Already how it worked: one Call per player on each turn, including during the React Step, and effects that Call count toward it. `test_ruling_5_*` |
| 6 | Are cards sold by an effect (Bootleg) revealed? | No. | `EddieSlot.revealed`: cards sold from hand are revealed, effect-created Eddies are not; the AI's hidden-information model counts only revealed ones as seen. `test_ruling_6_*` |

### 1.4 Design trade-offs (kept)
- `canonical` payment mode offers one payment (Eddies, then unknown face-down, known face-down, face-up Legends) to keep the action space small; `full` mode enumerates the rest.
- The rival's replies during an agent's lookahead are chosen with knowledge of the *simulated* world; they are not restricted to what the rival could know about the agent's hidden cards.
- No memory across games of a match beyond the revealed Legends; no time limits; Go Solo only from face-up Legends (confirmed by you).

## 2. AI agents
| Question in the brief | Finding | Action / evidence |
|---|---|---|
| Random candidate pruning | Real: in a sample of 627 multi-option decisions, 14.7% had more than the 14-candidate cap (90th percentile 18 options, maximum 48), so random pruning discarded real options in the busy turns. | Cap raised to 60 and pruning, when needed, is by action type (attacks, plays, activations before calls and sales), never random; Pass/EndReact always kept. **Measured effect: none detectable** (new vs cap-14 agent: 51.1% over 90 games). Kept because it is strictly more correct. |
| One determinisation | Default `n_det=1` kept (cost); the real problem was that each candidate got its own random world. | Worlds are created once per decision and shared by all candidates (`GreedyAgent.worlds`); Monte Carlo also reseeds its rollout stream per world. Test: `test_greedy_judges_every_candidate_on_the_same_worlds`. |
| Hidden-information leakage | **Confirmed.** The old re-deal shuffled the rival's *real* hand and deck together and shuffled their real face-down Legends, so the agent knew the rival's exact remaining cards and Legend set. | `determinize` rewritten: the rival's unrevealed Legends and unseen cards are *sampled* from what is legal for their Legends (3-copy limit counting seen cards); revealed/face-up Legends, public zones and my own hand are kept; my own deck keeps its contents and any known top card (Tetratronic Rippler "keep on top"). Match code marks Legends as revealed in Bo1 and after game 1. Tests in `tests/test_ai.py`. |
| Preserving only genuinely known information | Done as above. | `LegendSlot.revealed`, `PlayerState.known_top_uid` (stale markers are ignored). |
| Horizons at turn boundaries; truncation | **Confirmed:** rollouts stopped when a turn *counter* was reached, possibly mid-decision. A step-limit stop was silent. | Rollouts now stop at the first Main decision of the agent's own next turn (`horizon_turns` = own turn starts to play through); truncation is counted in `agent.stats["truncated"]` (and `settle_truncated` for greedy). Tests. |
| Pass and EndReact | Pass is scored as "no change" minus a small tie-break, others after the rival's response. EndReact is stepped like any action (the fight resolves and is scored). | Left as is: consistent for a one-move lookahead, and passing never prevents acting later. A fuller Pass (simulating the rival's turn) is only worth it inside a better search. |
| Opponent responses | The greedy lookahead already assumes a sensible defender (the reply worst for the agent). Monte Carlo rollouts use weighted-random play for both sides. | Greedy kept. See the Monte Carlo result below. |
| Reproducibility | Games were already deterministic for fixed seeds (`test_determinism_and_clone`); noise between candidates was the issue. | Common worlds / common random numbers as above. |
| **Does Monte Carlo add value?** | **No. It is significantly worse.** | `mc:4:1:5` vs greedy, decks swapped: 9/24 and 21/90 games, **30/114 = 26%** (95% interval about +/- 8 points), at roughly 1.3x the time per game. Its rollouts are weighted-random play, so ranking candidates by those futures discards the greedy lookahead's better judgement. Marked experimental in the app and docs; do not use it for results. A redesign (strong rollout policy, using the greedy score as a prior) needs far more games than this sandbox can run. |

## 3. Position evaluation
`WeightedEval` values Gigs, Units (base + power, spent Units less), hand size, Eddies (first five more), Legends and deck-out risk.
Gaps found: it ignores whether Eddies/Legends are still **ready** (resources that can react on the rival's turn), **keywords** (BLOCKER,
ADRENALINE), **attached Gear** beyond its power, and **dice still in the fixer** (Gigs still to come); card abilities are not valued.
Added as weights that default to 0 (behaviour unchanged, test-verified): `ready_eddy`, `ready_legend`, `blocker`, `adrenaline`, `gear`, `fixer_die`.
Hand-picked values did **not** help in play: reaction resources 45% (80 games), keywords/Gear 39.7% (68 games) against the default. So the
defaults stay at 0; these features are for `ctcg.agents.tune`, which sets weights by playing games (zero-default weights start at 0.2 there).
A learned correction (earlier experiment, `docs/AI.md`) also reached only parity. **The brief's text about further evaluation topics ("Future Gig...") is cut off.**

## 4. Prioritised plan
1. **Rulings**: all six answered and implemented (1.3).
2. **Run the weight tuner and the optimiser on your cores** (benchmark first); only then judge the new evaluation features.
3. **Monte Carlo**: retire it or redesign it with a strong rollout policy; needs hundreds of games per comparison.
4. **Optional engine work**: knowledge carried across the games of a Bo3 (cards seen in game 1), simulating the rival's replies with only what they could know. (Harness-level groundwork exists: `StateAwareSideboard` (`ctcg/optim/matchup.py`) already receives per-game match state for Bo3 sideboarding; the played-card knowledge it still lacks is the open item tracked as T6 in `results/benchmark_v1/specs/E7.md` §11 and `unresolved.md`.)
5. **Send the rest of the brief** (it ended mid-sentence in section 3).

## 5. Things the brief suggested that I left alone (and why)
- Reproducible seeding and determinism: already present and tested.
- Pass/EndReact treatment: existing design is consistent for a one-move lookahead (above).
- Greedy's best-defender assumption: already better than random replies; kept.
- Legal-action generation: no leak found, so unchanged.
