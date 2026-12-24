# AI players and tournaments

## Agents (`ctcg.agents`, `make_agent(spec, seed)`)
| spec | what it does | speed (1 core) |
|---|---|---|
| `random` | uniform random legal action | instant |
| `greedy[:n_det]` | one-move lookahead: tries each candidate action on a re-dealt copy of the game, lets the rival respond, scores the result | ~0.5 s per game |
| `mc[:n_det[:horizon[:top_k]]]` | determinized Monte Carlo: pre-selects candidates with `greedy`, then plays each out for `horizon` turns on `n_det` re-dealt copies | ~3 s per game (4 / 3 / 5) |
| `abdw[:depth[:n_det[:max_cands]]]` | adversarial search: depth 1 delegates exactly to `greedy`; depth 2+ plays each candidate out against a **clairvoyant best-response** opponent (Model C) over `n_det` sampled worlds, with world-local alpha-beta; defaults 2 / 2 / 60 | a few seconds per game (depth 2) |

**ABDW — what the score means.** `abdw` layers a shallow adversarial search over the greedy lookahead. At its own decision nodes it proposes the same candidate actions; at the rival's nodes it answers with **Model C**, a *clairvoyant best response*: it sees the full sampled world and takes the worst (for us) of *every* legal reply, in canonical order, never pruned or weakened for speed. The game is determinized once per decision node into `n_det` full worlds (equal luck for every candidate), and alpha-beta bounds are local to each world (never reused across worlds). Depth 1 is a compatibility mode: `abdw:1:2:60` delegates exactly to `greedy` and is the same agent as `greedy:2`. Read ABDW scores as a **heuristic evaluation under a clairvoyant opponent model** — a **clairvoyant best-response stress test**. It is **not an estimate of ordinary opponent play**, and it is **not a guaranteed lower bound on real-world win rate**. Keep the two opponent concepts separate in any record: the *internal search opponent* (ABDW Model C, or Greedy settle at depth 1) is not the *external match opponent* (the actual rival in a real game).

**Hidden information.** Before any simulation the agent plays on *sampled* worlds (`agents/common.determinize`), never on the rival's real hidden cards: the rival's unrevealed Legends and unseen hand/deck are sampled from what is legal for their Legends; revealed and face-up Legends, public zones, my own hand, my own decklist contents and any top card I know are kept; only the order of my own deck and which of my face-down Legends is which are re-dealt. All candidate actions are judged on the same worlds. (An earlier version shuffled the rival's real cards, which leaked their decklist; see `docs/AUDIT.md`.)

**Evaluation** (`agents/common.evaluate`): Gigs (the win condition) dominate, then board power (ready Units count more than spent ones), cards in hand, Eddie count, face-up Legends, and a penalty for a nearly empty deck. A finished game is worth +/-10,000. `win_prob` maps the difference onto 0..1.

**Follow-through.** After an action, the simulation continues through the agent's own follow-up choices (e.g. which Gig to steal) and lets the rival react as a sensible defender (the reply that is worst for the agent). Without this, the agent judged an attack before its Gig was taken and never attacked.

**Measured strength** (each deck pair played from both sides so deck strength cancels out):
- greedy vs random: 99.5% over 200 games
- mc vs greedy (after the December audit fixes): 30 of 114 games (26%), so Monte Carlo is **worse** than greedy and slower; it is marked experimental. See `docs/AUDIT.md`.

## Tournaments (`ctcg.sim.tournament`)
    python -m ctcg.sim.tournament --decks 16 --games 10 --agent greedy --workers 8 --seed 1 --out results

Every deck plays every other deck `--games` times (each side goes first equally often), spread over all CPU cores; results are identical whatever the worker count. Output in `results/`: `tournament_<seed>.json` (leaderboard with 95% intervals, decks, win/game matrices), `_matrix.csv`, `_decks.json`. The report also lists win rate by Legend and the cards most and least associated with winning.

Cost guide: games take about half a second on one core, so a 16-deck round-robin with 10 games per pairing is 1,200 games (about 10 minutes on one core, much less with several). Win-rate differences of a few points need hundreds of games per deck to be meaningful (see the +/- column).

Decks are saved and loaded as JSON with `ctcg.cards.deckio` (`save_decks`, `load_decks`).

## Experiments on making the player stronger (December 2026)
**1. A learned evaluator (`ctcg.agents.learned`) - trained, tested, not better.** I collected about 9,000 positions from self-play (`collect`) and fitted the hand-tuned score plus a small regularised correction (`train`). It predicts winners from unseen games better than the hand-tuned score alone (validation AUC 0.756 -> 0.809, log-loss 0.59 -> 0.53), but it does **not** play better: head-to-head against the hand-tuned greedy agent it won **98 of 200 games (49%)**, which is parity. Lessons:
- Fitting outcomes confuses cause and effect. A plain logistic model decided that cards in hand, deck size and ready Units were "good" (they track how far ahead or how late a game is) and so it stopped attacking. Excluding clock/resource features and keeping the hand score as the base fixed the worst of this.
- Two bugs in my first versions made it look far worse than it was (a mis-scaled "do nothing" tie-break and a won game scoring below ordinary positions). Both are fixed and a test checks that a model with zero correction plays identically to the hand-tuned agent.
- The model is saved as `data/models/value_v4.json` and is offered as an agent (`greedy@data/models/value_v4.json`). The default stays the hand-tuned evaluation.

**2. Tuning the weights by playing (`ctcg.agents.tune`) - built and tested, not yet run at scale.** Instead of predicting outcomes, SPSA perturbs every evaluation weight, plays the perturbed agents against each other and moves the weights toward the winner, so it optimises winning directly. It needs hundreds of games per iteration to see through the noise, which is a job for all your cores:

    python -m ctcg.agents.tune --iterations 40 --games 40 --workers 8 --out data/models/tuned.json
    # then: greedy@data/models/tuned.json  (shown as an agent in the app; the run ends with a 60-game check vs the defaults)

**3. Monte Carlo (`mc`)** is unchanged: not shown to beat greedy and about six times slower. A real upgrade needs stronger rollouts and many more games to measure.

**Next steps that would use your GPU:** AlphaZero-style self-play with a neural-network evaluator and policy (train on positions from `agents.learned.collect`-style data, with the search providing the training targets rather than game outcomes alone). That is a larger project; the tuner is the cheaper next experiment.
