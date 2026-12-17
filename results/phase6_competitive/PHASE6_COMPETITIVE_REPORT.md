# Phase 6 — Competitive Benchmark Report

**Status: STOP — Step Two hard gate failed. No evaluation run. No fabricated benchmark pool.**

Date: Sat 12 Dec 2026
Deck under test: `results/phase5_baseline/champion_deck.json` (Phase 5 champion)
Report location: `results/phase6_competitive/`

---

## A. Executive Summary

Phase 6 was intended to test the Phase 5 GA-optimised champion deck (43-card main +
7-card sideboard, 3 legends) against 5–10 genuinely competitive benchmark decks
(tournament lists, community lists, documented hand-built lists) using the existing
BO3 engine, a fresh matchup table, and a GreedyAgent baseline.

**The hard gate on Step Two — establish provenance for every benchmark deck and
pass legality verification before any evaluation — could not be satisfied.**
No legitimately-sourced competitive deck exists anywhere in this repository, and
the Phase 5 champion (the deck under test) is itself a GA-generated candidate with
no competitive-construction provenance. Per the user's instruction — "if there are
not enough decks, stop and report exactly what's missing. Do not invent decks" —
this report is the deliverable, and no evaluation was run.

Three concrete findings:

1. **Zero benchmark decks qualify.** Every deck file in the repository
   (`data/decks/*.json`, `results/phase5_baseline/*.json`, `results/optim/*/best_deck.json`)
   is either a GA-generated candidate, a tournament output from a pool of GA-generated
   decks, or a Phase 5 champion optimised against random decks. None is a tournament
   list, community list, or documented hand-built competitive list.
2. **One of the three `data/decks` candidates is illegal.** `data/decks/opt-champion.json`
   fails `validate_deck` with `RAM_LIMIT: The Relic - Experimental Biochip needs 4
   Yellow RAM; Legends provide 2`. The other two (`newrun-champion`, `bob3-champion`)
   pass legality but still fail the provenance gate.
3. **The card database does exist in this checkout** (the earlier assumption that
   `data/cards/` was missing was wrong): `data/{Legend,Unit,Gear,Program}.csv`
   are present (150 cards total). Legality verification via the project's own
   `validate_deck` + `sideboarding_problems` **was executed** for every candidate.

---

## B. What Was Checked, and How

### B.1 Source sweep (Step One)

All locations that could contain a competitive deck list were enumerated and each
candidate was examined:

| Location | Contents | Competitive provenance? |
|---|---|---|
| `data/decks/*.json` | 3 GA-generated champions (opt-champion, newrun-champion, bob3-champion) | **No** — GA output, no documented competitive construction |
| `results/phase5_baseline/*.json` | Phase 5 champion deck (the deck under test) | **No** — GA output, optimised vs. random decks |
| `results/optim/*/best_deck.json`, `report.md` | Past GA optimisation runs | **No** — GA reports (fitness + random-deck holdout), not competitive-construction documentation |
| `results/optim/*_tournament/` | Tournament outputs | **No** — tournament of GA-generated candidates, not a competitive list |
| `docs/AI.md`, `AUDIT.md`, `OPTIMISER.md`, `RULES_SPEC.md`, `UI.md` | Project documentation | **No** — describes the engine, rules, and how the optimiser works; no competitive lists |
| `tests/` | Test fixtures | **No** — random/legal test decks only |
| `src/ctcg/cards/loader.py`, `deck.py`, `deckio.py`, `validate.py` | Engine code (read-only) | N/A |
| `src/ctcg/optim/matchup.py`, `sim/match.py`, `sim/runner.py`, `agents/` | Engine code (read-only) | N/A |

A case-insensitive grep across `docs/` for "tournament", "competitive list",
"hand-built", "metagame", "ranked", "ladder", "deck design" returned only references
to the engine's own tournament module and the sideboarding rules — no competitive
lists.

### B.2 Legality verification (executed)

Card DB: `data/{Legend,Unit,Gear,Program}.csv` — 150 cards.
Validator: project's own `ctcg.cards.validate_deck` + `sideboarding_problems`
(Tournament Rule 3.4.4 enforced).

| Deck | main/side | Legal? | Issues |
|---|---|---|---|
| `results/phase5_baseline/champion_deck.json` (deck under test) | 43 / 7 | **PASS** | — |
| `data/decks/opt-champion.json` | 41 / 7 | **FAIL** | `RAM_LIMIT: The Relic - Experimental Biochip needs 4 Yellow RAM; Legends provide 2` |
| `data/decks/newrun-champion.json` | 40 / 7 | PASS | — |
| `data/decks/bob3-champion.json` | 40 / 7 | PASS | — |

Full output: `legality_gate.txt`, `legality_gate.json` (same directory).
Script: `legality_gate.py` (read-only on the engine; only loads decks and runs the
project's own validators — no games, no optimiser, no deck modification).

### B.3 Phase 5 champion sideboard (newly confirmed)

```
Swordwise Huscle           x1
Johnny Silverhand - Never Stop Fighting  x2
Deadman Transmitter        x1
All is Lost                x1
Yorinobu Arasaka - Steel Dragon           x1
Meredith Stout - Stone Cold Corpo         x1
```

All 7 cards are a subset of the registered deck (no new cards, no legend changes),
consistent with Tournament Rule 3.4.4 and `sideboarding_problems`.

---

## C. Provenance Gate — Why None Qualify

Phase 6's benchmark pool must contain decks with **genuine competitive-construction
provenance**, in priority order:

1. Actual tournament lists (published results, placings, or documented tournament play).
2. Community / public competitive lists (forum posts, deck sites, with author + date + context).
3. Documented hand-built lists with written competitive-construction rationale
   (why these legends, why these cards, what they beat).
4. Existing project decks with competitive-construction evidence.

**None of the decks in this repository satisfy (1), (2), or (3).** Category (4)
would apply only to a deck in this project that was constructed with the explicit
intent of being competitive and documented as such. The three `data/decks` candidates
are GA outputs; the Phase 5 champion was optimised against random decks (Phase 5.1
verified: gauntlet = fresh random decks; holdout = random decks; no competitive
benchmark was used). `OPTIMISER.md` itself states: "The champion won ... against
12 held-out decks" where those decks are random — and explicitly warns: "The quick-agent
result shows the optimiser improves decks *for random-ish play*; it does not yet show
those decks are strong for a skilled player."

Therefore, **no deck in this repository qualifies as a "genuinely competitive
benchmark"** under the Phase 6 criteria.

---

## D. Exactly What Is Missing (Step Two deliverable)

To proceed with a legitimate Phase 6 evaluation, the following source material is
required (in priority order):

1. **One or more actual Cyberpunk TCG tournament results** — a published result
   (tournament name, date, placing, full list) that a specific deck achieved in a
   real competitive setting. This would qualify as category (1) provenance.
2. **Or one or more community / public competitive lists** — a forum post, deck-site
   entry, or similar with author, date, and the list, from a recognised
   competitive community (e.g. a Cyberpunk TCG forum, Discord, or deck-sharing
   site). This would qualify as category (2) provenance.
3. **Or one or more documented hand-built lists** — a deck with written
   competitive-construction rationale (legends chosen, card inclusions, strategy,
   what the deck targets). This would qualify as category (3) provenance.

Each deck must also:
- Pass the project's own `validate_deck` + `sideboarding_problems` against the card
  DB (legality). `data/decks/opt-champion.json` fails this; the other two pass.
- Be documented in `results/phase6_competitive/` with: name, provenance source
  (URL / file / author / date), archetype, 3 legends, main/sideboard sizes,
  legality result, stated strategy, and any uncertainty notes.

**Additionally**, if the user wishes to use an existing project deck as a
benchmark under category (4), it must be accompanied by written
competitive-construction evidence (i.e. why it is competitive, not just "it was
the GA champion"). Without that, it fails the provenance gate.

---

## E. What Was NOT Done

Per the user's instruction — "READ-ONLY with respect to the engine/optimizer:
no GA runs, no champion changes, no retraining, no changes to rules/card data,
no inventing new competitive decks" — and the hard gate:

- ❌ No evaluation runs (no `play_match`, no BO3, no greedy-agent matches).
- ❌ No sideboard instrumentation (no games were played, so no sideboard decisions were made).
- ❌ No new competitive decks invented.
- ❌ No engine code modified (all work is in `results/phase6_competitive/`).

Note: Section F.1 does record card-DB-verified facts about the champion's
legends and key cards (confirmed vs. plausible vs. unverified). This is static
card-data reading, not strategy analysis based on game outcomes.
- ❌ No Phase 5 artifacts touched.

The only code produced is `legality_gate.py`, which is read-only with respect to
the engine: it imports `ctcg.cards` validators and runs them against the existing
card DB and deck files. It does not modify any engine code, card data, or deck
files.

---

## F. Champion Analysis (read-only, for the record)

Although no evaluation was run, the champion's claimed card interactions can be
checked against the card DB for the record. (No game results, no sideboard
behaviour, no match-point statistics.)

### F.1 Confirmed facts (verified against card DB)

| Fact | Card-DB evidence |
|---|---|
| Legend identities and traits. | `Kerry Eurodyne - Axe, Attitude, Audience`: Yellow legend, traits **Rocker; Samurai**. `Dexter DeShawn - Off the Grid`: Red legend, trait **Fixer** (call/spend keyword). `Royce - Psycho on the Edge`: Red legend, traits **Ganger; Maelstrom** (GO SOLO keyword). |
| The "Rockerboy" unit is **not** a legend. | `Kerry Eurodyne - The Last Rockerboy` is a **Unit** (Red, Rocker; Samurai), not one of the three legends in the deck. |
| The deck's card axis is **Red / Ganger / Maelstrom / combat**, not "Rockerboy". | Main-deck samples verified against `Unit.csv`/`Program.csv`: `Chrome Fang` (Ganger; Netrunner; Tyger Claws), `Gunpoint Diplomacy` (Ganger; Plan), `6th Street Recruits` (6th Street; Ganger), `Carnage at the Colosseum` (Braindance; Extreme), `Valentino Guerrera` (Ganger; Valentino), `La Llorona` (Ganger; Valentino). Sideboard: `Swordwise Huscle` (Merc). |
| Sideboard is legal under Tournament Rule 3.4.4. | `sideboarding_problems` returns no issues; all sideboard cards are a subset of the registered deck (no new cards, no legend changes). |

### F.2 Plausible but unverified interactions

- "The sideboard is tuned for specific matchups" — cannot be verified without a
  documented benchmark pool and an actual evaluation run. The sideboard cards
  (Swordwise Huscle, Johnny Silverhand, etc.) are thematically coherent with the
  main deck, but whether they *help* against a specific opponent is an
  empirical question that requires matches.
- "The deck beats the random-deck holdout at ~84.4%" — this is a Phase 5
  measurement (0.8444 = 84/90), not a Phase 6 competitive result. It does not
  transfer to a competitive field.

### F.3 Unverified claims (no card-DB or rules evidence)

- Any specific win-rate against a named competitive deck.
- Any specific sideboard swap "helping" against a named opponent.
- Any meta-level statement about which archetypes this deck beats.

---

## G. Raw Data & Reproduction

All Phase 6 artifacts are in `results/phase6_competitive/`:

| File | Description |
|---|---|
| `legality_gate.py` | Read-only legality verification script (imports project validators) |
| `legality_gate.txt` | Human-readable legality results |
| `legality_gate.json` | Machine-readable legality results |
| `PHASE6_COMPETITIVE_REPORT.md` | This report |

Card DB: `data/{Legend,Unit,Gear,Program}.csv` (150 cards).
Deck under test: `results/phase5_baseline/champion_deck.json` (43 main + 7 sideboard).
Candidate benchmark decks examined: `data/decks/*.json` (3 files).

---

## H. Match / Game / BO3 Definitions (for the record)

Per the user's instruction to "distinguish between game result / BO3 match result
/ match points / aggregate match-point score":

- **Game result**: outcome of a single game (win/loss/draw).
- **BO3 match result**: outcome of a best-of-3 series (first to 2 games wins).
- **Match points**: the 1 point awarded for winning a BO3 match (0 for losing).
- **Aggregate match-point score**: sum of match points across multiple opponents.

No matches were played, so no game results, BO3 results, match points, or
aggregate scores exist for Phase 6. The Phase 5 measurements (GA fitness 0.800
gen-30, holdout 0.875 gen-30, 0.8444 = 84/90 independent) are distinct and must
not be conflated with any Phase 6 result (there is none).

---

## I. Sideboard Instrumentation (not performed)

Per the user's instruction to instrument sideboarding (wrapper preferred, not
engine modification), recording: planning decisions, actual swaps, which cards,
which game, whether matchup info was available, and separating "sideboard has
cards" from "policy chose" from "swaps applied" from "swaps helped" — **no
sideboard instrumentation was performed** because no evaluation was run.

The Phase 5.1 verification (already done) confirmed that:
- `TableSideboard` is active under GA/holdout.
- `optimiser.py` L112 `add_game` learning loop exists.
- `MatchupTable` prior 12.0 shrinks toward zero.
- Per-match seed is `seed + m` (pairwise CRN only).
- The independent Phase 5 evaluation used an empty table → no real sideboard
  exercises occurred in that evaluation.

These facts are carried forward but were not re-verified in Phase 6 (read-only
scope; no engine modification permitted).

---

## J. Champion Card Interactions (cross-checked)

See Section F. In summary:
- **Confirmed**: legend identities, card types, sideboard legality, thematic
  coherence of the Rockerboy/combat axis.
- **Plausible**: sideboard tuning for specific matchups (unverified without
  matches).
- **Unverified**: any specific win-rate, sideboard-swap effectiveness, or
  meta-level statements.

---

## K. Limitations

1. **No competitive benchmark pool exists in this repository.** This is the
   primary limitation and the reason Phase 6 stopped at Step Two.
2. **One candidate deck is illegal** (`opt-champion`, RAM limit violation). It
   would have been excluded even if it had passed the provenance gate.
3. **The Phase 5 champion was optimised against random decks.** Its ~84.4%
   win rate vs. random decks does not predict its performance against a
   competitive field. A "successful" Phase 6 does not require a high win rate;
   it requires a legitimate benchmark pool, which does not exist.
4. **No evaluation was run**, so there are no Phase 6 game results, BO3 results,
   match points, or aggregate scores.
5. **No sideboard instrumentation was performed** (no evaluation to instrument).

---

## L. Next Steps

To proceed with a legitimate Phase 6 evaluation:

1. **Supply one or more genuinely competitive benchmark decks** (see Section D).
   Each must have documented provenance (tournament result, community list, or
   documented hand-build) and pass the project's legality check.
2. **Document each deck** in `results/phase6_competitive/` with: name, provenance
   source, archetype, 3 legends, main/sideboard sizes, legality result, strategy,
   and uncertainty notes.
3. **Re-run the legality gate** (`legality_gate.py`) on the new benchmark pool to
   confirm all decks pass.
4. **Run the evaluation** (BO3, fresh matchup table, GreedyAgent baseline, ≥10
   BO3/opponent or a time-budgeted pilot) with the Phase 5 champion vs. each
   verified benchmark deck.
5. **Instrument sideboarding** (wrapper preferred) to record planning decisions,
   actual swaps, and whether they helped.
6. **Write the full Phase 6 report** (sections A–L) with raw data sufficient for
   reproduction.

Until step 1 is satisfied, no evaluation should be run. Fabricating a benchmark
pool is explicitly forbidden by the user's instruction.

---

## Appendix: Phase 5 Champion Deck (for reference)

**Legends:**
1. Kerry Eurodyne - Axe, Attitude, Audience
2. Dexter DeShawn - Off the Grid
3. Royce - Psycho on the Edge

**Main (43 cards):**
```
Chrome Fang                 x3
Deadman Transmitter         x1
Royce - Don't Call Me Simon x1
Minotaur                    x2
Arasaka Emergency Radioport x1
Japantown Jonin             x1
Valentino Guerrera          x3
Jackie Welles - Ride or Die Choom x1
Meredith Stout - Stone Cold Corpo x2
Afterparty at Lizzie's      x1
Animals Wrecker             x1
Carnage at the Colosseum    x2
Gunpoint Diplomacy          x3
V - Roamer of the Badlands  x1
Satori - Sword of Saburo    x2
Octant                      x2
Kerry Eurodyne - The Last Rockerboy x1
La Llorona - Ghost of the Past x3
Appetite for Destruction    x1
Yorinobu Arasaka - Steel Dragon x1
Industrial Assembly         x2
Over the Edge               x1
6th Street Recruits         x3
Bonnie and Clyde            x2
El Sombrerón - La Venganza Lenta x2
```

**Sideboard (7 cards):**
```
Swordwise Huskle            x1
Johnny Silverhand - Never Stop Fighting x2
Deadman Transmitter         x1
All is Lost                 x1
Yorinobu Arasaka - Steel Dragon x1
Meredith Stout - Stone Cold Corpo x1
```

---

## Status Addendum — Phase 6.2.5 (added 13 Dec 2026)

**Phase 6.2.5 is COMPLETE.** The "STOP" status above reflects the state of the
original Phase 6 Step Two hard gate (Sat 12 Dec 2026), before the benchmark pool
was expanded (Phase 6.2) and subsequently audited (Phase 6.2.5). That status is
historical context; it is superseded as to Phase 6.2.5 by the entry below.

On 13 Dec 2026, the user gave final sign-off on the Phase 6.2.5 competitive deck
audit. The full deliverable set (13 files) in
`results/phase6_competitive/phase6_2_5_final_verification/` was verified
SHA-256-clean against `PHASE6_2_5_FINAL_SHA256_MANIFEST.txt`:

| Deck classification | Count | Decks |
|---------------------|-------|-------|
| LEGAL & engine-ready | 12 | 01, 02, 04, 06, 07, 08, 09, 10, 11, 13, 16, 19 |
| LEGAL, engine-rejected (sideboard size 1–6) | 6 | 14, 17, 18, 20, 22, 23 |
| INDETERMINATE (Jackie Welles identity unresolved) | 5 | 03, 05, 15, 21, 24 |
| ILLEGAL_RAM | 1 | 12 |

**Outstanding limitations (recorded, not resolved):**
- 5 Jackie Welles – Pour One Out For Me identity ambiguities remain open by
  design (decks 03, 05, 15, 21, 24); no card substitutions made.
- 6 decks (14, 17, 18, 20, 22, 23) use sideboard sizes of 1–6, which the
  engine rejects (`SIDEBOARD_SIZES = (0, 7)`) though the user-supplied rule
  text (§3.4.4) permits 0–7 inclusive.
- Deck 12 is ILLEGAL_RAM on known legends (Goro Takemura – Vengeful Bodyguard).

**No further work was started.** The Phase 6 evaluation run remains unstarted;
any Phase 7 work, optimisation runs, or source-code changes require separate
explicit authorisation.
