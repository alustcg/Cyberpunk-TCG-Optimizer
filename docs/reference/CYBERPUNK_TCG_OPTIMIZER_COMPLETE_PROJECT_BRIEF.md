# Cyberpunk TCG Optimizer — Complete Project Brief

## 1. Project Vision

Build a complete, locally running, highly capable competitive deck-building and optimization system for the Cyberpunk Trading Card Game.

The application must be capable of understanding the actual game rules, constructing legal decks, simulating games accurately, evaluating competitive performance, discovering powerful strategies and automatically improving decks through iterative optimization.

The objective is not simply to generate random legal decks or provide basic card recommendations.

The objective is to build an optimizer capable of discovering, testing and explaining genuinely competitive decks, including decks built around Legends explicitly selected by the user.

The finished application should allow the user to:
- Build decks manually.
- Generate competitive decks automatically.
- Optimize existing decks.
- Optimize decks around selected Legends.
- Compare different decks and strategies.
- Evaluate decks against different opponents.
- Run BO1 and BO3 competitive simulations.
- Generate matchup-specific sideboarding recommendations.
- Watch simulated games and understand how decks perform.
- Understand why a deck is effective and how its strategy works.
- Evaluate decks against historical and current rulesets.
- Understand the effects of new rules, card errata, bans and restrictions.
- Discover strategies and combinations created or invalidated by changes to the game.
- Preview the effects of announced future legality changes.

**The application is intended for AI-versus-AI simulation and competitive deck optimization. A human-versus-AI or human-play mode is not required.**

## Status of this document

This brief is a living document. It records the full set of requirements for the project, and it now also records the implementation status of those requirements as of **2026-12-25**, after delivery of **Step 5 (Milestone 3)** — the measured sideboarding package (`SideboardPlanner` + reference suite) and the Ryan Miles filename correction — committed as `97bfcbe` (`97bfcbef7333b2570019a7a13286257e488cc2c1`).

Every original requirement, section, decision and detail in this brief remains in force. Status annotations explain where an area stands; they do not replace, summarise away or rescind any requirement. Where a decision has been superseded, the superseded decision is explained and preserved, not erased.

The following status labels are used throughout this brief and in the final status summary (Section 20):

- **IMPLEMENTED AND VERIFIED** — the feature exists in code, is covered by passing tests, and has been verified against the committed state (commit hash, test counts and verification dates are recorded where relevant).
- **DESIGNED AND APPROVED — NOT YET IMPLEMENTED** — the design has been agreed and is specified in this brief, but no code implements it yet. It remains a requirement of the finished product.
- **PLANNED** — the area is intended for a future milestone and is not yet part of an approved design package.
- **KNOWN LIMITATION** — a conscious, documented gap or debt in the current implementation, with its intended remediation noted.

No area is labelled IMPLEMENTED AND VERIFIED on the basis of commit messages, test names or plan documents alone; each such label in this brief is supported by code, test evidence and (where applicable) a named commit. Details that could not be verified at the time of writing are marked "requires verification".

---

# 2. Accurate Game Rules and Simulation Engine

The foundation of the entire project must be an accurate implementation of the Cyberpunk TCG rules.

Every other system depends on this. An optimizer cannot reliably discover competitive strategies if the underlying simulation is incorrect.

## 2.1 Rules implementation

Implement the actual game rules, including:
- Turn structure and phases.
- Legal player actions.
- Resource generation and expenditure.
- Card costs and requirements.
- Card deployment and removal.
- Combat and damage resolution.
- Card abilities and triggered effects.
- Continuous and temporary effects.
- Card restrictions and interactions.
- Win and loss conditions.
- Legend-specific rules.
- All relevant game-state transitions.

Rules must be implemented consistently throughout the engine, AI agents, deck validator and optimizer.

Avoid approximations that could allow the optimizer to exploit incorrect game mechanics.

## 2.2 Card database

The four card CSV files (Gear, Legend, Program and Unit) are the user-managed source of truth for the supplied card data.

The application must load the supplied data accurately and preserve the meaning of its fields.

Do not silently rewrite, normalize destructively or alter the original CSV data.

The internal card model must correctly represent all relevant card attributes, costs, colours, restrictions, abilities and resource-related properties.

Card identity, physical printing and authoritative game text must be distinguishable internally. Two printings may represent the same underlying card while having different physical characteristics or historical text.

The application must not assume that the text printed on a physical card is necessarily the text currently used for tournament play if an authoritative erratum applies.

### Eddie payment and selling rules

The distinction between `eddie_symbol` and `sell_tag` is mandatory.

They represent two independent mechanics and must never be treated as interchangeable.

**`eddie_symbol`**
- Determines whether a card can be spent as one Eddie.
- Face-up Legends require `eddie_symbol` to be eligible for payment.
- Face-down Legends can always be spent as one Eddie.
- Projects, Units and Gear with `eddie_symbol` can be spent as one Eddie.

**`sell_tag`**
- Determines whether a card can be sold from the player's hand.
- Selling a card moves it into the Eddies area as an available Eddie resource.
- Eligibility to sell and the actual sold state must be represented separately.

The engine must:
- Load `eddie_symbol` from all four CSVs.
- Keep it independent of `sell_tag`.
- Preserve both fields through card models, loading, cloning and determinization.
- Correctly generate legal payments.
- Correctly validate legal actions.
- Correctly execute payments and sales.
- Track available and spent resources separately.
- Refresh spent resources at the correct point in the turn.
- Remove any assumption that every face-up Legend can automatically be spent.

Tests must cover both symbol states, face-up and face-down Legend positions, hand-sale eligibility, actual sale execution and resource refresh.

## 2.3 Deterministic game simulation

The game engine must support reproducible simulations.

Given identical:
- Decks.
- Starting conditions.
- Player positions.
- Random seeds.
- Game configurations.
- Applicable ruleset and card-text versions.

The engine should produce reproducible results.

All relevant randomness must be controlled by explicit seeds.

The ruleset and card-text versions must be part of the recorded simulation configuration. A result produced under one version of the rules must not be silently compared as though it were produced under another.

## 2.4 Game-state cloning and determinization

Implement reliable cloning and determinization of game states.

These capabilities must preserve:
- Card identities and attributes.
- `eddie_symbol` and `sell_tag`.
- Resource states.
- Card positions.
- Public and hidden information.
- Active effects.
- Turn and phase state.
- Player-specific information.
- Applicable card text and ruleset identity.

Cloned and determinized states must remain internally consistent and must not introduce illegal game states.

This is particularly important for MCTS and other search-based agents.

## 2.5 Versioned rules and card mechanics

The rules engine must support versioned, historically traceable game rules and card mechanics.

Rules and mechanics must not be treated as a single permanently hardcoded implementation.

The application must maintain identifiable ruleset versions, including:
- Ruleset identifier and version.
- Source document or authoritative source.
- Publication or announcement date.
- Effective date.
- Applicable formats or environments.
- Changes from the preceding version.
- Relevant explanations and rationale.
- Historical validity period.

The application must be able to distinguish the date a change was announced from the date it becomes effective.

A future change that has been announced but is not yet effective must not be applied prematurely.

The system must support:
- Current rules.
- Previous rules.
- Announced future rules.
- Historical evaluation.
- Comparison between ruleset versions.

A user must be able to ask whether a deck was legal and how it would have performed under the rules applicable on a particular date.

### Mechanics and card-text changes

Card mechanics and authoritative card text must be versioned independently of the physical card database.

The system must distinguish:
- Original printed card text.
- Clarification or printing-error corrections.
- Functional errata that change how a card works.
- Rules changes that affect how a card interacts with other cards.
- Format-specific interpretations where applicable.

The original card identity and physical printing must remain traceable.

An authoritative functional erratum must change the card's effective behaviour without requiring the original CSV or physical printing to be destructively rewritten.

The engine must be capable of applying the appropriate effective text for the selected ruleset and evaluation date.

### Historical preservation

Previous rules and card-text versions must be retained.

A change must not overwrite the historical record or make old simulation results impossible to interpret.

The application must be able to reproduce or appropriately qualify historical results using the rules and card text that applied when those results were generated.

## 2.6 Rules-change impact and strategic reassessment

A rules or mechanics update must trigger a reassessment of the strategic knowledge that depends on the changed mechanics.

The application must identify:
- Existing card interactions that remain valid.
- Existing interactions that no longer work.
- Previously impossible interactions that become possible.
- Combinations that become stronger or weaker.
- Newly viable strategies.
- Strategies that have become less viable.
- Decks and archetypes affected.
- Cards that may become more or less valuable.
- Possible replacement cards and alternative strategies.

The optimizer must not assume that previously discovered synergies, combos or deck recommendations remain correct after a relevant rules change.

Strategic findings must be associated with the ruleset and card-text versions under which they were discovered and tested.

When a change invalidates a previous finding, the application must retain its historical record but mark its current applicability appropriately.

When a change creates a possible new interaction, the application should identify it as a candidate discovery and test it before presenting it as confirmed.

The system should explain which rule or card-text change caused the strategic reassessment.

---

# 3. Deck Construction and Tournament Legality

The application must understand and enforce all deck-construction rules.

It must distinguish between:
- Structurally valid decks.
- Rules-legal decks.
- Tournament-legal decks.
- Competitive-ready decks.

A deck must not be presented as legal merely because it can be loaded or simulated.

It is essential to distinguish between **game mechanics legality** and **tournament eligibility**.

A card can be mechanically valid and function correctly in the game while being prohibited in a particular sanctioned tournament format.

Likewise, a card can be tournament-legal while its interactions or effective text have changed through an erratum.

The validator must check:
- Main-deck size.
- Legend requirements.
- Sideboard size.
- Card copy limits.
- Card eligibility.
- Colour and RAM requirements.
- Restrictions on which cards can be included.
- Legend-specific requirements.
- Sideboarding restrictions.
- Format-specific legality.
- Effective card restrictions and errata.
- All other relevant deck-construction rules.

## 3.1 Versioned tournament legality

Tournament legality must be implemented as a separate, versioned system connected to the rules engine.

Legality must never be represented solely by a permanent `banned` flag or a hardcoded list of card names.

The application must support legality evaluation using:
- Tournament format.
- Applicable ruleset.
- Applicable legality-list version.
- Evaluation date.
- Card printing and identity.
- Effective card text.
- Copy restrictions.
- Set eligibility and rotation rules, where applicable.

The system must maintain historical legality records so that a deck can be checked against the exact legality policy that applied at a particular point in time.

### Legality data

Each legality entry should be capable of recording:
- Canonical card identity.
- Relevant physical printing or printing identifiers, where applicable.
- Legality status.
- Affected tournament formats.
- Announcement date.
- Effective date.
- Date removed or superseded, if applicable.
- Source and authoritative reference.
- Rationale or explanation.
- Applicable copy limit, if restricted.
- Review status.
- Related errata or rules changes.
- Historical status transitions.

The system must support statuses such as:
- Legal.
- Banned.
- Restricted or copy-limited.
- Not yet legal.
- Not legal for a particular format.
- Superseded or otherwise inactive historical entries.

The exact status model should reflect authoritative tournament policy rather than inventing unsupported categories.

A status change must be recorded as a historical event, not implemented by silently overwriting the previous state.

## 3.2 Existing tournament legality policy

The current tournament policy supplied for the project must be represented accurately and independently of the game mechanics.

The supplied policy, from the Cyberpunk TCG Tournament Rules, section B, *Current Card Bans & Restrictions*, dated October 28, 2026 and last synced November 10, 2026, establishes the following baseline:

- No card printed in an official expansion is currently banned or restricted under the supplied policy.
- Starting with Welcome to Night City Beta and Retail editions, expansion cards are legal subject to the stated exceptions.
- Alpha Kit cards marked `[ALPHA]` are illegal except for the following:
  - Saburo Arasaka - Stubborn Patriarch (a029).
  - Goro Takemura - Hands Unclean (a030).
  - Yorinobu Arasaka - Embracing Destruction (a031).
- Test prints are illegal.
- Cards marked `N` or otherwise designated NOT LEGAL, such as staff cards, are illegal.
- A textless version becomes legal only once a card with an identical name and subtitle has been printed in an official expansion.
- The supplied current example is Rebecca - Having a Moment.

These rules must be stored as dated, source-tracked legality policy rather than permanently hardcoded into deck validation.

The system must preserve the distinction between:
- A card being mechanically functional.
- A physical printing being eligible.
- A card being legal in a particular tournament format.
- A card being subject to a ban or copy restriction.

If the authoritative policy changes, the application must be able to update its legality data without rewriting the underlying card mechanics.

## 3.3 Night City's Most Wanted — evolving ban and restriction system

The application must support WeirdCo's announced **Night City's Most Wanted (NCMW)** system.

This is a core project requirement, not an optional future enhancement.

NCMW must be modelled as an evolving, source-tracked legality system rather than a static ban list.

It must support:
- Cards being added to the list.
- Cards being removed from the list.
- Changes to Heat ratings.
- Changes to review status.
- Changes to effective dates.
- Historical tracking of all status changes.
- Temporary and potentially permanent bans.
- Copy restrictions where WeirdCo chooses them instead of an outright ban.
- Format-specific application of restrictions.

### Heat ratings

Each NCMW entry must support the announced 1–3 Heat rating system.

**1 Heat**
- Indicates that a ban is expected to be temporary.
- The card is actively reviewed.
- There is greater confidence that it may eventually return to constructed legality.

**2 Heat**
- Indicates that a return is possible.
- Reviews are expected to be less frequent.
- There is less confidence in an early return than with a 1 Heat card.

**3 Heat**
- Indicates very little confidence that the card will return to constructed legality.

Heat is an indication of the publisher's stated confidence and review expectations. It is not a guaranteed return date or promise that a card will become legal again.

The application must:
- Store the current Heat rating.
- Record every historical Heat change.
- Preserve the rationale and source for each change.
- Track review dates and review outcomes where published.
- Distinguish an announced review expectation from a confirmed legality change.
- Avoid predicting a return as though it were guaranteed.

Heat ratings must not be interpreted as a card-strength score or as a measure of how powerful the card is.

### Ban rationale

The system must preserve the publisher's stated reason for each restriction.

Relevant rationale may include:
- Overcentralization of the metagame.
- Excessive influence on deck construction.
- Repetitive or unhealthy gameplay.
- Casual-play concerns.
- Unintended card interactions.
- Insufficient answers or counterplay.
- Other reasons explicitly provided by the publisher.

The application must not invent an official ban rationale where none has been published.

It may independently analyse why a card is problematic, but must label that analysis as the optimizer's assessment rather than the publisher's stated reasoning.

### Bans versus copy restrictions

WeirdCo has indicated a preference for outright bans because they are simpler to communicate and administer.

However, the system must also support restrictions that reduce the maximum number of copies without making a card completely illegal.

Copy limits must be configurable by format and effective date.

The validator and optimizer must enforce the applicable limit throughout deck construction, mutation, crossover, repair, import/export and tournament simulation.

## 3.4 Legality update schedule and effective dates

The legality system must support the announced NCMW update approach.

It must accommodate:
- Scheduled updates approximately halfway between main set releases.
- Updates associated with main set releases.
- Exceptional or emergency changes.
- A minimum two-week notice period for emergency changes, as announced by WeirdCo.

The system must distinguish:
- Announcement date.
- Effective date.
- Review date.
- Date a restriction is superseded or removed.

An announced future restriction must be available for preview without being applied to the current tournament legality check before its effective date.

The application should be able to show:
- What is legal today.
- What will become illegal on a future date.
- What will become legal again.
- Which decks will be affected.
- Which currently registered or saved decks need attention.

The update schedule is a supported policy model, not permission for the application to invent dates. Actual changes and dates must come from authoritative published information.

## 3.5 Errata and legality must remain separate

The application must distinguish between a change to how a card works and a change to whether that card may be used.

It must support:
- Printing-error corrections.
- Clarifying errata.
- Functional errata.
- Bans.
- Copy restrictions.
- Format-specific legality changes.

A functional erratum does not automatically mean that the physical card is banned or that its printing becomes illegal.

In particular, the system must support WeirdCo's stated possibility of applying functional errata to a Legend so that existing physical printings remain legal while the Legend's effective rules text changes.

It must also support the possibility that a Legend being considered for NCMW receives a text change instead of, or in addition to, a ban.

Physical card identity, printed text, authoritative effective text and tournament legality must therefore remain independently traceable.

## 3.6 Future set rotation

Set rotation is not currently an active tournament policy and must not be treated as implemented or certain.

However, the architecture must be capable of supporting it if WeirdCo introduces it in the future.

The system should support:
- Format-specific rotation policies.
- Set eligibility by date.
- Rotation announcements and effective dates.
- Historical rotation records.
- Separate rotating and non-rotating formats.
- Deck validation against the appropriate format and date.

The application must not apply rotation rules until they are officially introduced and their effective dates are known.

## 3.7 Mechanics validity versus tournament legality

The application must never confuse these separate questions:

1. Does this card function correctly under the applicable game rules?
2. Is this card permitted in the selected tournament format on the selected date?
3. Is the resulting deck structurally and competitively valid?

A banned card should not be erased from the game engine or strategic database.

The application must retain its mechanics and allow it to be used in appropriate casual, historical or unrestricted simulations.

Tournament deck generation must exclude it where the applicable legality policy prohibits it.

The application must clearly explain whether a rejected deck is:
- Mechanically invalid.
- Structurally invalid.
- Tournament-illegal.
- Incompatible with a particular format.
- Legal but competitively weak.

## 3.8 Sideboard requirements

Sideboards must support every legal size from zero through seven cards inclusive.

The engine must:
- Accept sideboards of sizes 0–7.
- Reject sideboards larger than seven.
- Preserve the original registered card pool during sideboarding.
- Prevent Legends from being sideboarded.
- Enforce legal post-sideboard main-deck sizes.
- Prevent duplication or loss of registered cards through swaps.
- Apply all relevant card copy limits and legality restrictions.

Sideboard validation must be consistent throughout deck generation, mutation, crossover, import/export and match simulation.

Sideboarding must also respect the legality policy applicable to the selected format and date.

---

# 4. Deck Import and Export

The user-facing canonical deck interchange format must be the human-readable text format used by the unofficial online simulator.

Example:

# YYR

// Legends (3)
1 Legend Name
1 Legend Name
1 Legend Name

// Units (16)
2 Card Name
3 Card Name

// Gears (15)
3 Card Name

// Programs (9)
2 Card Name

Requirements:
- Import existing decks using this format.
- Export decks using the same format.
- Preserve quantities and card identities.
- Preserve all three Legends.
- Preserve the sideboard separately using a clearly defined compatible convention.
- Validate imported decks and report errors accurately.
- Handle unresolved or ambiguous card identities without silently substituting different cards.
- Support round-tripping: exporting and re-importing a deck must preserve its contents.
- Allow the user to select the tournament format and legality date for validation.
- Report legality problems separately from card-identity and structural problems.
- Preserve enough identity information to distinguish relevant printings where the format supports it.

JSON may be used internally, but the human-readable simulator-compatible format is the canonical user-facing interchange format.

## 4.1 Import purposes, pool classification, provenance and review workflow

Three separate concepts must be kept distinct in the finished product; none of them may stand in for another:

**A. Import purpose.** Every imported deck must support an explicit import purpose, and a single deck may serve more than one purpose when the user explicitly selects it:

1. **User-created deck for optimisation** — the user's own deck, imported for building, optimization, comparison and sideboarding.
2. **Competitive reference deck for strategic learning** — tournament and organised-play deck lists imported as development and learning data: seeds, benchmarks and tuning input for the optimizer.
3. **Both purposes simultaneously** — a deck that is both the user's own optimisation target and a competitive reference deck for strategic learning. This is an explicit selection, not a default; the system must preserve both roles for the one deck.

Import purpose is a property of the deck record as imported, and is separate from the pool classification below: a deck imported for strategic learning can sit in a development-benchmark pool, while a user-created deck imported for optimisation can sit in no pool at all.

**B. Pool classification.** Pool classification is a separate axis from import purpose. Classifications include:

- Development benchmark (seeds, benchmarks and tuning input during development — the EOR 2026 Chicago pool, §4.2).
- Competitive learning pool (reference decks used for strategic learning).
- Independent validation / holdout pool (deck lists reserved for final competitive evaluation and claims).
- Other explicitly defined classifications where appropriate.

The EOR 2026 Chicago pool is a development benchmark and a learning source, and is **not** an independent holdout (§4.2). Any future independent holdout pool must remain genuinely separate from the development and learning pools, and must be untouched by development, training, tuning or architecture decisions.

**C. Ownership.** Ownership and control of an imported deck is independent of both its import purpose and its pool classification; the governing rule is stated under "Ownership versus pool membership" below.

**Status of the purpose and pool machinery: DESIGNED AND APPROVED — NOT YET IMPLEMENTED.** Pool-level usage modes are declared in code (`POOL_USAGE_MODES = ("development", "competitive")` in `src/ctcg/cards/textdeck.py`, line 355), and the Chicago pool's manifest records its classification (§4.2). However, as of 2026-12-25 there is no per-deck review workflow in the repository: a repo-wide search found no implementation of a `PENDING_REVIEW` state. The workflow below is therefore a design requirement, not a present feature.

Every imported deck pool must record its provenance: where the list came from, the event or format, the date, and whether its authenticity has been confirmed by the user. Provenance is a property of the pool as imported, not of individual decks in isolation.

**Provenance of the EOR 2026 Chicago pool — IMPLEMENTED AND VERIFIED:** `data/pools/eor2026_chicago/manifest.json` records `event.provenance` identifying these decks as genuine EOR 2026 Chicago submissions, user-confirmed, with the original files immutable. Verified against the committed state at `97bfcbe` on 2026-12-25.

**PENDING_REVIEW workflow (DESIGNED AND APPROVED — NOT YET IMPLEMENTED):**

- Imported decks whose card identity cannot be resolved, whose provenance has not been confirmed, or whose internal consistency (header versus legends, sideboard convention) cannot be validated must be marked **PENDING_REVIEW**.
- A PENDING_REVIEW deck must not be used in competitive claims, and must not be used as optimizer seed material until a review pass resolves it.
- Resolving a PENDING_REVIEW deck must record what was reviewed, what changed, and when.
- As of 2026-12-25, no code in the repository implements a PENDING_REVIEW state (repo-wide search found no matches); the mechanism above is a requirement of the finished product, not a present feature.

**Ownership versus pool membership (DESIGNED AND APPROVED — NOT YET IMPLEMENTED):**

- A deck file being present on the user's machine (owned or imported) is not the same thing as that deck being a member of a classified pool.
- Removing a deck from a development or competitive learning pool must not automatically delete the original user-owned deck file, and must not remove that deck's eligibility for optimisation.
- Pool membership (development versus competitive holdout) — not file ownership — determines which performance claims a deck may support.
- A deck may be owned and locally importable without ever being a member of either pool.

## 4.2 Deck pool classification — EOR 2026 Chicago

**Status: IMPLEMENTED AND VERIFIED** (recorded in the pool manifest and suite data; verified against the committed state at `97bfcbe` on 2026-12-25).

The EOR 2026 Chicago pool — 27 imported deck files covering 18 legend-trio keys — is classified as a **development benchmark pool** and is explicitly **not** an independent competitive holdout:

- `data/pools/eor2026_chicago/manifest.json` records `holdout_status: development_benchmark`.
- The manifest's `holdout_note` (the `DEVELOPMENT_BENCHMARK_NOTE` constant at `src/ctcg/cards/textdeck.py`, line 357) states that the optimiser may use these decks as seeds, benchmarks and tuning input during Milestone 3; they are **not** reserved for competitive evaluation, and final competitive claims must be made against a `competitive_holdout` pool.
- `event.provenance` records that the submissions are genuine EOR 2026 Chicago lists, user-confirmed, with the original files immutable.
- The suite identity that carries this provenance is verified in code: `ReferenceSuite.verify_identity()` re-hashes the suite's 12 pinned files against their stored SHA-256 hashes and passes for all 18 keys (verified directly on 2026-12-25), and the Step 5 planner's report carries the suite provenance (test: `test_planner_report_carries_suite_provenance`, passing at delivery).

Consequences for the finished product:

- Any win-rate, sideboard or synergy claim derived from the Chicago pool is a development-benchmark claim and must be labelled as such in reports.
- An independent validation / holdout pool (concept B in §4.1) remains a requirement of the finished product; no such pool is supplied by any data in the repository as of 2026-12-25, and any future such pool must remain genuinely separate and untouched by development, training, tuning or architecture decisions.

## 4.3 Imported deck record — Ryan Miles filename correction (EOR 2026 Chicago)

**Status: IMPLEMENTED AND VERIFIED** (verified on-disk on 2026-12-25; the filename correction is part of Step 5, commit `97bfcbe`).

- The EOR 2026 Chicago pool originally contained a deck file whose filename lacked the `# ` prefix carried by the other 26 files. This was recorded as pool anomaly **A2** in `data/pools/eor2026_chicago/manifest.json` and in the importer's `known_anomalies` table in `src/ctcg/cards/textdeck.py`.
- Step 5 corrected the on-disk filename to **`# B B G - Ryan Miles.deck`**. The file contents are byte-for-byte unchanged: SHA-256 `b12a968b218e53029864910a145ffbe7f28afb159c39ad87d0783d09c93db4ff` (re-verified against the on-disk file on 2026-12-25).
- The `.deck` file remains excluded from version control by the `.gitignore` rule `*.deck` and is therefore local-only; it is **not** part of any commit, including `97bfcbe`. What Step 5 committed for this deck is the suite and manifest record that references the corrected filename.
- All 18 suite keys resolve, and the reference suite's `verify_identity()` passes (verified directly on 2026-12-25).

**KNOWN LIMITATION:** the A2 anomaly description at `src/ctcg/cards/textdeck.py` line 504 (the `known_anomalies` table) and the corresponding manifest entry still describe the file as lacking the `# ` prefix — that is, the anomaly record is stale relative to the corrected on-disk filename. This was intentionally left untouched in Step 5. Re-baselining the anomaly record (`textdeck.py` + manifest) is a deferred, approval-gated item and is tracked here as a known limitation, not a silent change.

---

# 5. Automatic Deck Generation

The optimizer must be capable of constructing decks from the available card pool without requiring the user to specify every card.

Deck generation should consider:
- Legend combinations.
- Colour compatibility.
- RAM requirements.
- Card costs.
- Resource curves.
- Card synergies.
- Abilities and interactions.
- Strategic archetypes.
- Win conditions.
- Consistency.
- Matchup performance.
- Sideboard opportunities.
- Applicable tournament format and legality date.
- Effective card text and current ruleset.

It must produce legal decks rather than merely plausible-looking card combinations.

The generator should support:
- Unrestricted deck generation.
- Generation around specified Legends.
- Generation around a chosen strategy or archetype where supported.
- Generation from an existing deck as a starting point.
- Multiple candidate decks for comparison.
- Historical or casual generation where the user selects an appropriate card pool and ruleset.
- Future-legality previews for announced changes.

Random generation should be a starting mechanism, not the finished optimization process.

---

# 6. Multi-Legend-Centred Deck Building and Optimization

This is a core feature of the completed product.

The user must be able to select either **one, two or three Legends** and instruct the optimizer to build the strongest possible competitive deck around those mandatory selections.

The selected Legends are hard constraints, not suggestions.

## 6.1 Mode 1 — One selected Legend

The user selects one eligible Legend.

The optimizer must:
- Preserve the selected Legend.
- Discover the strongest combinations of two additional Legends.
- Explore different viable strategies around the selected Legend.
- Find the most effective supporting cards.
- Evaluate different Legend combinations and supporting-card configurations.
- Optimize the resulting decks competitively.

The optimizer must not simply select the first two compatible Legends.

It must explore combinations and evaluate their actual competitive value.

## 6.2 Mode 2 — Two selected Legends

The user selects two eligible Legends.

The optimizer must:
- Preserve both selected Legends.
- Discover the strongest possible third Legend.
- Evaluate different third-Legend combinations.
- Explore viable strategies around the mandatory pair.
- Find the strongest supporting card configuration.
- Optimize the resulting deck competitively.

The optimizer must not replace either selected Legend during any stage of optimization.

## 6.3 Mode 3 — Three selected Legends

The user selects three eligible Legends.

All three are mandatory and must remain fixed.

The optimizer must:
- Evaluate the compatibility of the exact selected trio.
- Analyze their combined colours, RAM requirements, abilities and restrictions.
- Discover the strongest supporting cards.
- Explore different strategic approaches.
- Optimize the remaining deck around the exact Legend combination.

It must not replace a selected Legend simply because another combination performs better.

## 6.4 Shared requirements across all three modes

Selected Legends must survive:
- Initial population generation.
- Deck construction.
- Genetic crossover.
- Mutation.
- Repair.
- Candidate evaluation.
- Evolution.
- Final champion selection.

The optimizer must enforce these constraints throughout the entire search process.

A candidate that loses a mandatory Legend must be rejected or repaired without violating the user's selection.

## 6.5 Genuine strategic exploration

The optimizer must look beyond colour matching.

It must analyze:
- Legend abilities and interactions.
- Shared and complementary strategies.
- Resource and RAM requirements.
- Card synergies.
- Important combinations.
- Tempo and resource efficiency.
- Defensive and offensive capabilities.
- Different win conditions.
- Matchup strengths and weaknesses.
- Current legality and format restrictions.
- The effects of relevant rules and card-text changes.

It should discover distinct viable archetypes and strategic approaches rather than prematurely converging on one build.

## 6.6 Feasibility versus competitive performance

The optimizer must distinguish between:

**Impossible or illegal combinations**

A selected combination cannot satisfy the actual deck-construction rules or cannot produce a legal deck.

**Legal but competitively weak combinations**

A legal deck can be constructed, but its performance is poor.

The optimizer must not incorrectly label a legal combination impossible merely because its first attempts perform badly.

It should report the distinction clearly and explain the reasons.

It must also distinguish a combination that is mechanically valid but tournament-illegal from one that cannot function under the game rules.

## 6.7 Results presented to the user

For every Legend-centred optimization, report:
- The mandatory selected Legends.
- Any additional Legends chosen by the optimizer.
- Why the combination works or where it struggles.
- The applicable ruleset and tournament legality version.
- The strongest resulting deck.
- Alternative viable builds.
- Important synergies and card interactions.
- Strategic lines of play.
- Win conditions.
- Competitive results.
- Matchup performance.
- Weaknesses and limitations.
- Relevant upcoming legality changes, where applicable.

The feature should provide meaningful comparisons between alternative strategies, not simply return a single decklist.

---

# 7. Genetic and Evolutionary Optimization

The optimizer must use a capable evolutionary search system to discover and improve competitive decks.

The genetic algorithm should operate on legal deck representations and support:
- Initial population generation.
- Selection.
- Mutation.
- Crossover.
- Repair.
- Elitism.
- Population diversity.
- Adaptive search.
- Fitness evaluation.
- Champion selection.
- Held-out evaluation.

All genetic operations must respect mandatory Legends, deck-construction rules and the applicable tournament legality policy.

## 7.1 Fitness evaluation

Fitness must reflect competitive performance rather than simplistic card scores.

It should consider:
- Win rate.
- Match results.
- Performance against different opponents.
- BO1 and BO3 results.
- Matchup consistency.
- Competitive reliability.
- Sideboard effectiveness.
- Statistical confidence.
- Generalization against opponents not used during selection.
- Performance under the selected ruleset and format.

The optimizer should avoid overfitting to a small group of opponents or a particular random seed.

## 7.2 Diversity and exploration

The optimizer must maintain meaningful population diversity.

It should:
- Explore different archetypes.
- Avoid premature convergence.
- Preserve strategically distinct candidates.
- Adjust mutation and exploration when progress stalls.
- Avoid repeatedly producing nearly identical decks.

## 7.3 Multi-objective optimization

Where useful, the system should balance multiple objectives rather than relying exclusively on one aggregate score.

For example:
- Overall win rate.
- Matchup coverage.
- Consistency.
- Sideboard effectiveness.
- Strategic diversity.
- Performance against difficult opponents.

The system should make trade-offs visible rather than concealing them inside an unexplained score.

## 7.4 Reproducibility

Every optimization run must record:
- Random seed.
- Configuration.
- Population size.
- Generation count.
- Agent configurations.
- Opponent sets.
- Evaluation results.
- Ruleset identity.
- Effective card-text version.
- Tournament format.
- Legality-list version.
- Evaluation date.

The same configuration, seed and versioned inputs should allow a run to be reproduced.

## 7.5 Adaptation after changes

The optimizer must be able to reassess its search space when rules, card text or tournament legality changes.

It must not continue recommending cards or decks as tournament-legal after they become prohibited.

It must also avoid unnecessarily discarding useful strategic knowledge when only tournament legality changes.

For example, a banned card may remain mechanically useful in casual or historical analysis even though it must be excluded from current sanctioned deck generation.

---

# 8. AI Agents

The project should support multiple AI agents with different levels of sophistication.

## Random Agent

A basic legal-action agent used for smoke testing, baseline comparisons and engine validation.

## Greedy Agent

An agent that evaluates available actions and makes locally strong decisions, including useful lookahead where appropriate.

## MCTS Agent

A Monte Carlo Tree Search agent capable of exploring possible future game states.

It must use correct game-state cloning and determinization, respect hidden information and avoid illegal actions.

Its search configuration should be adjustable, including:
- Search iterations.
- Candidate action limits.
- Rollout depth.
- Evaluation functions.
- Computational budget.

## LearnedEval Agent

An agent that uses a trained evaluation model to assess game states and actions.

The project should support:
- Training data generation.
- Model training.
- Model evaluation.
- Model persistence.
- Integration with the simulation engine.
- Comparisons against other agents.

A trained model must be validated before being treated as an improvement.

Training data and learned models must be associated with the ruleset and card-text versions under which they were generated.

When relevant mechanics change, the system must assess whether existing training data and models remain applicable or require retraining, fine-tuning or validation.

## Reversible learning and retraction

Learned data must be reversible without destroying the record of what was learned.

When a training-data batch, a learned model, or a derived strategic finding must be withdrawn — for example because it was generated under the wrong ruleset or card-text version, or because evaluation data leaked into training — the system must:

- Move the affected record to **RETRACTION_PENDING** rather than deleting it, so that the withdrawal is explicit and auditable.
- Release a RETRACTION_PENDING record to final retraction only after an audit pass has confirmed the reason and recorded the decision.
- Leave a permanent **audit tombstone** for every retracted record: what was retracted, when, by whom or by which process, why, and what depended on it. A tombstone must never be deleted or overwritten.
- Distinguish retraction of a record from deletion of a file: file deletion is a storage action, retraction is a knowledge action, and the two must not be conflated.

**Status: PLANNED.** As of 2026-12-25, no code in the repository implements RETRACTION_PENDING or an audit-tombstone mechanism (a repo-wide search found no implementation matches); this is a design requirement for the finished product, not a present feature.

## Agent comparison

The application must allow the agents to compete against one another and produce comparative performance reports.

Agents must use the same underlying rules and legal-action system.

---

# 9. Competitive Simulation and Tournament Evaluation

The optimizer must be capable of evaluating decks in realistic competitive conditions.

## 9.1 BO1

Support best-of-one matches, including:
- Correct starting conditions.
- Correct player positions.
- Correct starting-player handling.
- Known-opponent sideboard decisions before the round where permitted.
- Reproducible match seeds.
- Applicable tournament legality.

## 9.2 BO3

Support best-of-three matches, including:
- Correct game sequencing.
- Correct starting-player rules.
- Correct Legend information and reveal timing.
- Match scores.
- Sideboarding between games.
- Correct match termination.
- Draw handling.
- Applicable tournament legality.

## 9.3 Matchup evaluation

Evaluate decks against:
- Other generated decks.
- Existing competitive deck submissions.
- Representative archetypes.
- Difficult matchup opponents.
- Held-out opponents.

Produce matchup tables and detailed performance reports.

The system should identify when a matchup result is tied to a particular ruleset or legality environment.

## 9.4 Tournament simulation

Support tournament-style evaluation with:
- Multiple decks.
- Multiple rounds.
- Match results.
- Standings.
- Win rates.
- Matchup statistics.
- Reproducible seeds.
- Format-specific legality checks.

Tournament simulations should be useful for assessing how well a deck performs across a field, rather than only against one opponent.

---

# 10. Functional Sideboarding and Optimization

Sideboarding must be a genuine competitive capability.

It is not sufficient for the engine merely to accept a sideboard or validate swaps.

## 10.1 Sideboarding policies

Support:
- No-sideboard baseline.
- Matchup-table-driven sideboarding.
- State-aware sideboarding.

## 10.2 BO1 sideboarding

For BO1, the optimizer must be able to configure a deck before the match based on the known opponent, where permitted by the rules.

## 10.3 BO3 sideboarding

For BO3, the optimizer must make sideboarding decisions between games using:
- Known opponent Legends.
- Current match score.
- Game number.
- Relevant matchup information.

Each sideboarding decision must be legal and derived from the original registered decklist, as required by the rules.

## 10.4 Sideboard optimization

The genetic optimizer must be able to discover useful sideboard compositions and select decks whose sideboards improve competitive performance.

It must evaluate:
- Which cards should be removed.
- Which cards should be brought in.
- Which matchups justify particular swaps.
- Whether a swap improves performance.
- Whether sideboard cards are worth occupying limited sideboard space.
- Whether any card has become restricted or illegal under the applicable format.

## 10.5 Sideboard performance reporting

Provide comparisons between:
- Main-deck-only performance.
- Sideboard-enabled performance.
- Matchup-specific sideboard performance.

Use reproducible paired evaluations where possible, with identical seeds and conditions.

Report win-rate differences and confidence intervals.

Do not confuse a sideboard-enabled result with evidence that the sideboard itself caused the improvement unless the comparison isolates that variable.

## 10.6 Measured sideboarding — Step 5 (Milestone 3) architecture

**Status: IMPLEMENTED AND VERIFIED.** Delivered in Step 5 (Milestone 3) as commit `97bfcbe` (`97bfcbef7333b2570019a7a13286257e488cc2c1`, parent `0179cf05557a2fad352af635c642cc548970fe4c`); 12 files changed (+1,326/−22). Full test suite at delivery: 950 collected — 948 passed, 2 skipped, 0 failed, exit 0 (run 2026-12-24). Every code fact below was verified directly against the committed sources on 2026-12-25. This section extends the §10 requirements above; it does not replace any of them.

### Sideboarding policy classes (`src/ctcg/optim/matchup.py`)

- **NoSideboard** — never swaps; always plays the registered main deck. Its `pick_first` implements Tournament Rule 3.4.1 for a player with no strategy. Behaviour is identical for BO1 and for every BO3 game.
- **TableSideboard** — matchup-table-driven sideboarding. `MatchupTable` tracks per-card statistics against opponent legends using `card||legend` keys with a prior of 12.0 (`prior=12.0`), and supports `add_side`, `add_game`, `delta`, `score`, `to_dict`, `from_dict`. **A TableSideboard must never silently fall back to FastSideboard:** when the table has no usable data for a matchup, the decision must be explicit (no-swap, or an explicit error), not an implicit substitution of the heuristic policy.
- **FastSideboard** — a fast heuristic policy for use when measured data is unavailable. It is a distinct, explicitly-selected policy, never a silent fallback.

### Measured SideboardPlanner (`src/ctcg/optim/sideboard_plan.py`)

- A **Move** is a frozen dataclass (`card`, `to`, `copies`, `order=True`) with direction constants `TO_SIDE="side"` and `TO_MAIN="main"`.
- **`_enumerate_moves`** enumerates the full space of legal single moves deterministically, bounded by zone sizes: main deck 40–50 cards (Rule 3.4.4, via `MAIN_MAX`) and sideboard 0–7 cards (via `SIDEBOARD_MAX`).
- **`apply_move`** returns a new `Deck` (the input is not mutated) and asserts Rule 3.4.4 zone legality of the result — unreachable for moves produced by `_enumerate_moves`, whose exhaustiveness is the guarantee.
- **Probe:** for each enumerated candidate move, the planner runs paired BO1 simulations — greedy versus greedy, `HAND_EVAL` evaluation, opponent policy `NoSideboard` — for **both seats**, using deterministic per-seat seeds derived from the suite key index and seat (disjoint seed bands per seat; verified by `test_seed_formula_and_disjoint_bands`), measuring each candidate against the unmodified-deck baseline. A probe consumes `2 + 2 × (number of candidates)` games.
- **Selection** is partial-exclusion then ordering: every candidate below the gain gate (default 0.5) is dropped; survivors are ranked by measured gain descending, then canonical move order ascending. If nothing survives the gate, the planner reports NO_IMPROVEMENT and keeps the deck unchanged rather than forcing a move (`test_planner_no_improvement_keeps_deck_and_reports_none`).
- **Budget:** the planner takes an explicit game budget. Exhausting the budget is **fail-loud**: it raises `SideboardBudgetError` (defined in `src/ctcg/optim/__init__.py`, imported by `sideboard_plan.py`) rather than returning a partial or best-effort plan (`test_planner_budget_exhaustion_raises_explicitly`, `test_scripted_rng_fail_loud_exhaustion`). A candidate set with no legal swaps consumes zero games (`test_planner_no_legal_swaps_consumes_zero_games`).
- **Round 2:** a second planning round is **opt-in only**; the default is a single round (`test_planner_round2_default_off_single_round`, `test_planner_round2_opt_in_second_round_runs_on_updated_deck`). The `max_moves` parameter is a source-compatibility limit, not a claim of optimality (`test_planner_max_moves_is_source_compatibility_only`).
- **Provenance and identity:** the planner's report carries the reference-suite provenance (suite id, version, canonical rule; `test_planner_report_carries_suite_provenance`), and the planner **refuses to plan on a stale or changed suite identity** (`test_planner_refuses_to_plan_on_stale_identity`).

### Reference suite (`src/ctcg/optim/reference_suite.py`, `data/pools/eor2026_chicago/reference_suite_v1.json`)

- **`key_from_legends`:** a suite key is the three sorted full legend names joined by `|` (example: `Alt Cunningham - Soulkiller Architect|Hanako Arasaka - Daughter of the Emperor|Jackie Welles - Pour One Out For Me`).
- The EOR 2026 Chicago suite contains **18 legend-trio keys covering the 27 imported decks, with 12 pinned representative files** whose on-disk SHA-256 hashes are stored in the suite and actually verified against disk (`test_reference_suite_pinned_files_actually_hashed`).
- **`canonical_rule`** is `"lexicographically first matching filename"`: for the B B G key this selects the Jan Moy deck (SHA-256 `51f48fc1c778df01d946a9b04168e295acc548c0f69dcc0ff2a762eca5211a48`) as the canonical deck, with the Ryan Miles deck (see §4.3) and the Tyguy deck as same-key variants.
- **Fail-closed:** a missing suite file raises `ReferenceSuiteError` (default suite path `data/pools/eor2026_chicago/reference_suite_v1.json`); an unknown key, a changed identity, or a missing pool file each fail closed rather than degrading to a guess (`test_reference_suite_fail_closed_unknown_key`, `test_reference_suite_fail_closed_identity_change`, `test_reference_suite_fail_closed_missing_pool_file`).
- `verify_identity()` re-hashes the pinned files against the stored suite identity and passes for all 18 keys (verified directly on 2026-12-25).
- The suite is generated idempotently by `scripts/make_reference_suite.py` (`SUITE_ID: eor2026_chicago`, `SUITE_VERSION: 1`).

### Step 5 test evidence (`tests/test_optim.py`, lines 1222–1493)

All of the following tests were passing at delivery (948 passed / 2 skipped / 0 failed, exit 0, 2026-12-24): `test_reference_suite_pinned_files_actually_hashed`; `test_reference_suite_fail_closed_unknown_key`; `test_reference_suite_fail_closed_identity_change`; `test_reference_suite_fail_closed_missing_pool_file`; `test_seed_formula_and_disjoint_bands`; `test_select_partial_exclusion_gate_and_ordering`; `test_planner_planned_applies_single_best_gated_move`; `test_planner_no_improvement_keeps_deck_and_reports_none`; `test_planner_no_legal_swaps_consumes_zero_games`; `test_planner_budget_exhaustion_raises_explicitly`; `test_planner_round2_opt_in_second_round_runs_on_updated_deck`; `test_planner_round2_default_off_single_round`; `test_planner_max_moves_is_source_compatibility_only`; `test_planner_report_carries_suite_provenance`; `test_planner_refuses_to_plan_on_stale_identity`; `test_scripted_rng_fail_loud_exhaustion`.

---

# 11. Strategy and Synergy Analysis

The application must explain why a deck works.

A decklist and a win-rate number are not sufficient.

The optimizer should identify:
- Important card synergies.
- Combinations that create powerful effects.
- Resource interactions.
- Strategic advantages.
- Key cards and their contributions.
- Important sequences of play.
- Win conditions.
- Alternative lines of play.
- Vulnerabilities.
- Matchup-specific strengths and weaknesses.

It should explain how the deck is intended to play and what it is trying to accomplish.

Explanations must be grounded in actual card text, game rules and simulation evidence.

The system must distinguish:
- Confirmed game mechanics.
- Observed simulation results.
- Inferred strategic explanations.
- Hypotheses that still require testing.

It must not invent card abilities or claim that a combination works without evidence.

To make that distinction operational, the system must label card interactions with one of three graduated evidence tiers plus a hypothesis state, explicitly, in every report that mentions an interaction:

- **CO-OCCURRENCE** — the cards appear together in a deck or pool. Co-occurrence alone is not evidence that the cards interact.
- **IMPLEMENTED INTERACTION** — the interaction is implemented in the rules engine and can be verified mechanically from the implemented card text and engine resolution.
- **DEMONSTRATED SYNERGY** — the interaction has been measured: paired simulations, under a stated seed, agent and evaluation configuration, show a positive contribution beyond what the cards achieve separately.
- **HYPOTHESIS** — a proposed interaction or synergy that has not yet been implemented or measured. Hypotheses must be reported as hypotheses and queued for testing; they must never be presented as findings.

A report may upgrade a HYPOTHESIS to DEMONSTRATED SYNERGY only by recording the measurement evidence that supports the upgrade; a DEMONSTRATED SYNERGY must be demoted — not deleted — when a later ruleset or card-text change invalidates it (see §11.1–11.2).

**Status: PLANNED.** As of 2026-12-25, no code in the repository implements or labels these evidence tiers (a repo-wide search for the tier names found no implementation matches); the tier scheme above is a design requirement for the finished product.

## 11.1 Version-aware strategic knowledge

Every discovered synergy, combination, line of play, win condition and archetype must be associated with the rules and card-text versions under which it was identified and tested.

The application must be able to determine whether a previous strategic finding is:
- Still valid under the current mechanics.
- Valid but not yet retested.
- Potentially affected by a change.
- Invalidated by a rules or card-text change.
- Valid mechanically but unsuitable or illegal for a particular tournament format.

A tournament ban must not automatically invalidate the underlying mechanical interaction.

The system must retain strategic knowledge for historical and casual analysis even when a card becomes tournament-illegal.

## 11.2 Automatic discovery and reassessment

When a relevant rule or card-text change occurs, the system must reassess its strategic knowledge.

It should:
- Re-evaluate known interactions affected by the change.
- Identify combinations that may no longer work.
- Identify previously impossible combinations that may now work.
- Search for new synergies and strategic lines.
- Identify affected archetypes and decklists.
- Identify cards whose strategic value may have changed.
- Generate new candidate strategies for testing.
- Reassess existing recommendations.

The optimizer should be capable of discovering new strategies rather than merely updating existing decklists.

It must distinguish a newly identified possibility from a combination that has been verified through actual rules analysis and simulation.

## 11.3 Strategy-change explanations

When a strategy or recommendation changes, explain:
- What changed.
- Which rule, erratum or legality update caused the change.
- Which cards and interactions are affected.
- Which previous recommendations are no longer applicable.
- What new possibilities have emerged.
- What testing supports the revised conclusion.

The system should retain a history of important strategic discoveries and changes.

---

# 12. Rules, Legality and Metagame Change Impact

This is a core capability of the completed application.

The optimizer must not be a static deck-building system that only understands the card pool and rules as they existed when it was first developed.

It must be capable of adapting its game knowledge as the game evolves.

## 12.1 Separate but connected systems

The architecture must maintain distinct systems for:

1. **Rules and mechanics:** determines how the game and cards function.
2. **Tournament legality:** determines which cards and decks are permitted in a selected format at a particular date.
3. **Strategic knowledge:** records discovered interactions, synergies, combinations, lines, win conditions, archetypes and strategic evaluations.
4. **Change-impact analysis:** connects changes in rules, card text and legality to the affected strategic knowledge, decks and recommendations.

These systems must exchange information but must not be collapsed into one set of hardcoded card flags.

## 12.2 Legality-change impact analysis

When a card is banned, restricted, unbanned or otherwise changes legality, the application should identify:
- Saved decks containing the affected card.
- Generated decks that rely on it.
- Tournament formats affected.
- Sideboards affected.
- Archetypes that may lose an important component.
- Cards that may become more valuable as replacements.
- Alternative strategies that do not depend on the restricted card.
- Historical results that remain valid under the previous policy.

The system should recommend legal replacements and alternative builds where possible.

It must not automatically modify a user's saved deck without permission.

## 12.3 Rules and errata impact analysis

When mechanics or card text change, the application should identify:
- Affected card interactions.
- Affected combos and sequences.
- Affected strategic lines.
- Affected win conditions.
- Affected decks and archetypes.
- Previously invalid interactions that may now become possible.
- New candidates for simulation and strategic discovery.

The system should prioritize reassessment according to the scope and likely impact of the change.

## 12.4 Metagame reassessment

A legality or mechanics change can affect the wider competitive environment.

The optimizer should be capable of:
- Reassessing the viability of existing archetypes.
- Identifying likely beneficiaries and losers.
- Testing replacement strategies.
- Re-evaluating matchup tables.
- Re-running relevant competitive benchmarks.
- Identifying new deck-generation opportunities.

Any predictions about the metagame must be labelled as predictions until supported by sufficient evidence.

## 12.5 Change previews

The application should support previewing announced changes before they become effective.

For a future ban, restriction, erratum or rules update, it should be possible to compare:
- Current rules and legality.
- Announced future rules and legality.
- Decks affected on the effective date.
- Strategic findings likely to need reassessment.
- Potential replacement cards and strategies.

The user should be able to see the likely consequences of a change without prematurely changing the current live tournament environment.

## 12.6 Source tracking and update verification

All externally sourced rules, legality updates, errata and NCMW changes must be traceable to their source.

The application should record:
- Source name.
- Source URL or reference.
- Publication date.
- Retrieval or verification date.
- Effective date.
- Relevant extracted information.
- Version or update identifier.
- Whether the information has been verified.

The application must not silently invent or assume an official change.

Where an update cannot be verified, it must be presented as unconfirmed and must not silently alter authoritative tournament legality.

The user should be able to inspect and approve externally sourced updates before they affect the active project data, unless a separately authorised automatic update policy is explicitly configured.

---

# 13. Game Playback and Analysis

The application should allow users to inspect simulated games through an interactive, two-player playmat-style game viewer.

The viewer must reproduce the actual game state and provide a clear visual representation of both players' cards, resources and game zones.

Provide:

Game-by-game action history.

Turn and phase information.

Card actions.

Resource changes.

Damage and combat events.

Triggered abilities.

Important game-state changes.

Match results.

Interactive inspection of individual cards and game objects.

Clear identification of the active player and current game phase.

The user should be able to understand how a deck actually performed rather than seeing only the final outcome.

## 13.1 Two-player playmat game presentation

The game viewer must use a horizontal two-player playmat layout based on the agreed visual reference.

The playmat must resemble an actual tabletop TCG playing surface, with two opposing player areas arranged horizontally in the same viewing orientation.

**Both players' cards must remain readable from the user's viewing position. The upper player's cards must not be rotated 180 degrees.**

The layout must include clearly defined areas for:

- Each player's Legends.
- Main deck.
- Trash or discard area.
- Units.
- Gear.
- Programs.
- Eddies and resource state.
- Gigs and their progress.
- Other game zones required by the actual rules.

The layout should preserve the spatial organisation and visual proportions of the agreed two-player playmat reference.

Card zones must be visually distinct and labelled appropriately. Card counts and relevant resource information should be visible without requiring the user to open individual panels.

The interface must accommodate different numbers of cards in each zone without overlapping cards, hiding important information or making the board difficult to understand.

## 13.2 Live game-state visualisation

The playmat must be driven directly by the actual game state maintained by the simulation engine.

It must not be a decorative mock-up or a separate simulation of what the game engine believes is happening.

The viewer must accurately reflect:

- Card positions and zone changes.
- Cards entering and leaving play.
- Card deployment and removal.
- Resource generation and expenditure.
- Eddie availability and spent state.
- Legend positions and status.
- Damage and combat changes.
- Active and temporary effects.
- Triggered abilities.
- Turn and phase progression.
- Game-ending conditions.

When an action occurs, the board should update to reflect the resulting game state.

Visual transitions and animations may be used to communicate card movement, resource changes and important game events, but must never misrepresent the underlying rules or delay the presentation of the actual resolved state.

## 13.3 Game inspection and playback controls

The viewer must support:

- Pause and resume.
- Step forward through individual game actions.
- Step backward through recorded actions where supported.
- Replay completed games.
- Restart playback.
- Navigate between turns.
- Inspect the action history.
- Select individual cards to view their full details.
- Inspect relevant card abilities and effective rules text.
- Inspect the reasoning behind an AI agent's decisions where recorded.
- Identify important events and interactions.

The user should be able to follow a game at their own pace rather than being forced to watch the simulation at a fixed speed.

## 13.4 Strategic analysis during playback

Game playback should help identify:

- Why a deck won or lost.
- Poor action choices.
- Inefficient resource usage.
- Important card combinations.
- Strategic weaknesses.
- Potential improvements.
- Alternative actions that could have been considered.
- Important turning points in the game.

Where available, the viewer should allow the user to inspect why an AI agent selected a particular action.

It should distinguish the agent's recorded reasoning from any retrospective analysis generated by the application.

Playback records must identify the ruleset and effective card-text versions used in the simulation.

---

# 14. Local User Interface

The completed product should have a practical, accessible local web interface.

It should not require the user to interact with Python scripts or command-line tools for ordinary use.

## Main areas

### Card Browser

- Browse all available cards.

- Search and filter cards.

- View card details.

- Inspect colours, costs, abilities and restrictions.

- Inspect relevant physical printings.

- View original and current effective card text.

- View relevant errata and legality history.

### Deck Builder

- Build decks manually.

- Import and export decks.

- Validate deck legality.

- View Legend combinations.

- Inspect main deck and sideboard.

- Select tournament format and evaluation date.

- See mechanical validity and tournament legality separately.

### Automatic Deck Generation

- Generate legal decks.

- Generate multiple candidates.

- Select optional strategy constraints where supported.

- Select format and legality date.

- Preview upcoming legality changes.

### Legend-Centred Optimizer

- Select one, two or three mandatory Legends.

- Start constrained deck optimization.

- View progress.

- Compare alternative strategies.

- Inspect the strongest resulting deck and explanations.

### Deck Optimizer

- Optimize an existing deck.

- Preserve mandatory constraints.

- Configure optimization parameters.

- Compare before-and-after performance.

### Matchup Analysis

- View matchup tables.

- Compare BO1 and BO3 results.

- Inspect sideboard recommendations.

- Review confidence intervals.

### Game Viewer

The Game Viewer must use the agreed horizontal two-player playmat layout.

Its design must be based on the supplied visual reference and the subsequently approved presentation:

- Two opposing player areas, one at the top and one at the bottom.

- Both players' cards readable from the same viewing position.

- No 180-degree rotation of the upper player's cards.

- Clearly separated and labelled game zones.

- Dedicated Legend, main deck, trash, Units, Gear, Programs, Eddies and Gigs areas, as applicable to the rules.

- A central information area displaying the current turn, active player, phase, score and relevant game status.

- Visible resource counts and relevant card-zone information.

- An overtime indicator when applicable under the game rules.

The playmat must represent the actual simulation state, with cards, resources and game information updating as the game progresses.

The viewer must provide:

- Pause and resume.

- Step-through action playback.

- Turn navigation.

- Replay and restart.

- Action history.

- Full card inspection.

- Inspection of relevant effects and game events.

- AI decision explanations where available.

The playmat is the actual game-board presentation, not merely a background behind a conventional game log.

The layout should remain clear and usable when the two players have different numbers of cards in their respective zones.

The viewer should make it easy to understand the board state at a glance while allowing detailed inspection of individual cards and actions.

### Strategy and Explanation Panel

- View deck synergies.

- Understand win conditions.

- Review important combinations.

- See strategic strengths and weaknesses.

- Compare alternative builds.

- See which rules and card-text versions support the findings.

### Rules and Legality Centre

- View current tournament legality.

- Browse NCMW entries.

- Inspect Heat ratings and published review information.

- View ban and restriction history.

- Inspect errata and rules changes.

- Compare historical legality versions.

- Preview announced future changes.

- Identify affected decks and strategies.

- Inspect the sources supporting each update.

### Optimization Dashboard

- View generation progress.

- View population diversity.

- Track fitness improvements.

- Compare candidates.

- Inspect final evaluation results.

- The interface should present complex information clearly without overwhelming the user.

---

# 15. Performance and Resource Utilization

The application should make effective use of the available workstation hardware.

The target development machine includes:
- Intel Core Ultra 7 265K.
- NVIDIA RTX 4090 24 GB.
- 64 GB system RAM.

The optimizer should exploit CPU parallelism for independent simulation and evaluation tasks.

For suitable CPU-intensive workloads, use 18 workers as the initial target, then benchmark actual throughput and memory usage.

Do not assume more workers always means faster execution.

The application should:
- Support configurable worker counts.
- Benchmark parallel performance.
- Avoid unnecessary serialization overhead.
- Reuse expensive data where practical.
- Make effective use of multiprocessing.
- Keep memory usage controlled.
- Avoid starving the operating system and other running applications.

GPU acceleration should be used where it genuinely improves performance, particularly for suitable learned evaluation or model workloads.

Do not force GPU usage into tasks where CPU execution is more efficient.

**Status note (as of 2026-12-25):**

- The hardware list above (Intel Core Ultra 7 265K; NVIDIA RTX 4090 24 GB — the target workstation's card is the RTX 4090 Strix 24 GB; 64 GB system RAM) is a **target development-workstation specification**, not a statement of implemented functionality. It records the machine the project is developed and benchmarked on.
- The GPU-acceleration requirement (the two preceding paragraphs) is **PLANNED — NOT YET IMPLEMENTED**. As of 2026-12-25 no code path in the repository uses the GPU. Verified evidence: the results documentation states "GPU | RTX 4090 24 GB (not used — all simulation is CPU)" and "No GPU acceleration (CPU-only)"; `requirements.txt` marks the neural-network-evaluator GPU dependency as "not yet used by the code"; and the only other GPU mentions in source are documentation comments (`src/ctcg/agents/learned.py` line 7: "The same data format can be used to train a neural network on a GPU later"; `docs/AI.md` line 45: next steps that would use the GPU). The implemented execution model is CPU parallelism via the process pool.

---

# 16. Testing, Validation and Reliability

The project must have comprehensive automated tests.

Testing must cover:
- Card loading.
- Card attribute preservation.
- Game rules.
- Legal actions.
- Resource generation and spending.
- Eddie payment and selling.
- Game-state cloning.
- Determinization.
- Deck legality.
- Historical legality evaluation.
- Effective-date handling.
- Ban and unban transitions.
- NCMW Heat ratings and history.
- Copy restrictions.
- Format-specific legality.
- Set eligibility and future rotation support.
- Card printing identity.
- Errata and effective card text.
- Ruleset versioning.
- Deck import/export.
- Random deck generation.
- Genetic operations.
- Mandatory Legend preservation.
- Sideboard legality.
- Sideboard policy execution.
- BO1 and BO3 behaviour.
- AI agent legality.
- Simulation reproducibility.
- Tournament evaluation.
- Optimization fitness.
- Statistical reporting.
- Strategy discovery.
- Strategy reassessment after mechanics changes.
- Legality-change impact analysis.
- Historical deck evaluation.
- Future-change previews.
- UI functionality.

Tests must cover edge cases, not just ordinary successful scenarios.

Every important mechanic should have tests proving that it works and tests proving that illegal behaviour is rejected.

In particular, tests must demonstrate that:
- A banned card can remain mechanically functional while being rejected in the affected tournament format.
- The same card can still be used in an appropriate casual or historical simulation.
- A future ban does not apply before its effective date.
- A ban becoming effective does not erase historical legality.
- A copy restriction is enforced without incorrectly treating the card as completely banned.
- A functional erratum changes effective card behaviour without destructively changing the original card data.
- A clarification or printing correction is not incorrectly treated as a ban.
- A Legend can receive functional errata while its physical printing remains legal, where the authoritative policy says so.
- Historical simulation results remain associated with their original rules and card-text versions.
- A mechanics change can invalidate an old interaction or create a new candidate interaction.
- A tournament legality change does not automatically invalidate an otherwise mechanically valid synergy.

The project should maintain a clear distinction between:
- Verified functionality.
- Partially implemented functionality.
- Known limitations.
- Unresolved defects.

Do not describe a feature as complete merely because its classes or interfaces exist.

A feature is complete when it is implemented, integrated, tested and demonstrated to work through the actual application.

---

# 17. Reporting and Explainability

The optimizer must produce useful reports rather than just terminal output.

Reports should include:
- Run configuration.
- Random seed.
- Decklists.
- Legend combinations.
- Fitness progression.
- Population diversity.
- Matchup performance.
- BO1 and BO3 results.
- Sideboard performance.
- Statistical confidence.
- Important synergies.
- Strategic explanations.
- Final recommendations.
- Known limitations.
- Ruleset and card-text versions.
- Tournament format and legality-list version.
- Relevant restrictions and errata.
- Source references for rules and legality decisions.

Change-impact reports should additionally include:
- The change that triggered reassessment.
- Announcement and effective dates.
- Affected cards and decks.
- Affected synergies and strategic findings.
- Previously valid findings that are no longer applicable.
- Newly discovered candidate interactions.
- Recommended replacements and alternative strategies.
- Evidence supporting each conclusion.
- Outstanding tests or uncertainties.

Results must be reproducible and traceable to the simulation runs and versioned source data that produced them.

The optimizer should retain sufficient evaluation information to allow comparisons between versions and configurations.

---

# 18. Development Principles and Project Integrity

The following principles apply throughout development.

1. Accuracy of the game engine takes priority over optimization sophistication.
2. The supplied card CSV files remain the source of truth for their supplied data and must not be silently modified.
3. Legal deck construction must be enforced throughout the system.
4. Game mechanics and tournament legality must remain separate but connected systems.
5. Rules, card text and tournament legality must be versioned and historically traceable.
6. Announced future changes must not be applied before their effective dates.
7. Selected Legends must be treated as mandatory constraints.
8. The genetic optimizer must optimize actual competitive performance, not superficial card scores.
9. Simulations must be reproducible.
10. Sideboarding must be genuinely functional and included in competitive evaluation.
11. Strategy explanations must be supported by evidence.
12. Rules and mechanics changes must trigger appropriate strategic reassessment.
13. Tournament bans must not erase underlying mechanical or historical strategic knowledge.
14. Existing validated data and historical evaluation results must be preserved.
15. Changes must be tested before being accepted.
16. Avoid unnecessary rewrites of working systems.
17. Keep implementation modular so that improvements to agents, optimization and reporting do not compromise game rules.
18. Distinguish implemented functionality from planned functionality.
19. Avoid large simulations until the underlying mechanics and test coverage justify them.
20. External rules and legality updates must be source-tracked and must not be invented or silently assumed.
21. Preserve the distinction between official publisher statements, verified game mechanics, simulation observations, optimizer analysis and untested hypotheses.
22. Do not silently modify saved user decks in response to rules or legality changes; present the impact and recommendations for user review.

---

# 19. Definition of the Finished Product

The project is considered complete when it can reliably:

1. Load and understand the supplied Cyberpunk TCG card database.
2. Simulate the game accurately under the actual rules.
3. Generate and validate legal decks.
4. Import and export decks in the required human-readable format.
5. Generate competitive decks automatically.
6. Optimize existing decks.
7. Build competitive decks around one, two or three user-selected mandatory Legends.
8. Explore different viable Legend combinations and strategies.
9. Preserve mandatory Legends through every stage of optimization.
10. Use genetic and evolutionary optimization to improve deck performance.
11. Evaluate decks using capable AI agents.
12. Run reproducible BO1 and BO3 simulations.
13. Perform actual opponent-aware and match-state-aware sideboarding.
14. Optimize and evaluate sideboard compositions.
15. Produce meaningful matchup and tournament reports.
16. Explain card synergies, strategic combinations and win conditions.
17. Allow users to inspect simulated games.
18. Present the functionality through a usable local web interface.
19. Make effective use of available workstation hardware.
20. Produce reliable, repeatable and evidence-based competitive recommendations.
21. Maintain separate, connected rules, mechanics, tournament legality and strategic knowledge systems.
22. Track historical rules, card-text versions, errata, bans, restrictions and legality changes.
23. Correctly evaluate decks against the rules and tournament legality applicable on a selected historical or current date.
24. Support the Night City's Most Wanted system, including Heat ratings, review history, bans, removals and copy restrictions.
25. Support announced future legality changes and preview their effects before their effective dates.
26. Distinguish physical card printings from authoritative effective card text.
27. Support functional errata without unnecessarily invalidating physical printings.
28. Remain architecturally capable of supporting future set rotation and separate rotating and non-rotating formats if officially introduced.
29. Identify decks, cards, archetypes and strategies affected by rules, errata and legality changes.
30. Reassess previous synergies, combos, strategic lines and win conditions when relevant mechanics change.
31. Discover and test newly possible interactions and strategies created by changes to the game.
32. Identify formerly valid interactions that no longer work.
33. Recommend alternative cards, decks and strategies when existing tournament recommendations become obsolete.
34. Explain why recommendations have changed and identify the authoritative rule, erratum or legality update responsible.
35. Preserve historical strategic knowledge and evaluation results without confusing them with current tournament recommendations.
36. Provide an interactive, accurate two-player playmat-style Game Viewer using the agreed horizontal layout, with both players' cards readable from the same viewing position, clearly defined game zones, live visualisation of the actual simulation state, card inspection, action history, pause, replay and step-through playback. The viewer must accurately represent the underlying rules engine and must not be merely a decorative playmat or static representation.

**The ultimate objective is a complete competitive Cyberpunk TCG deck-building and optimization platform that understands the game as it exists, preserves how it existed, adapts as it changes, discovers strong strategies, builds legal decks, tests them rigorously, improves them iteratively and explains the reasoning behind its results.**

---

# 20. Implementation Status Summary (as of 2026-12-25)

This section consolidates the status of the areas added or clarified in this revision of the brief. It does not replace any requirement above: where this summary and an earlier section differ, the earlier section governs and this summary is a status annotation, not an amendment.

| # | Area | Brief location | Status as of 2026-12-25 |
|---|------|----------------|-------------------------|
| A | Import purposes (three, including simultaneous selection), pool classification, provenance, PENDING_REVIEW workflow, ownership vs. pool membership | §4.1 | DESIGNED AND APPROVED — NOT YET IMPLEMENTED (pool-level provenance and the `development`/`competitive` usage modes for the Chicago pool are recorded in the manifest; repo-wide search found no `PENDING_REVIEW` implementation) |
| B | Reversible learning and retraction (RETRACTION_PENDING, audit tombstone) | §8 | PLANNED (repo-wide search found no `RETRACTION_PENDING` implementation) |
| C | Evidence tiers: CO-OCCURRENCE / IMPLEMENTED INTERACTION / DEMONSTRATED SYNERGY, plus HYPOTHESIS | §11 | PLANNED (repo-wide search found no implementation or tier labelling) |
| D | EOR 2026 Chicago pool classification: development benchmark, not an independent competitive holdout | §4.2 | IMPLEMENTED AND VERIFIED (manifest `holdout_status: development_benchmark`; user-confirmed provenance; suite identity verified) |
| E | Step 5 measured sideboarding: SideboardPlanner, NoSideboard/TableSideboard/FastSideboard, reference suite, deterministic seeds, both seats, budgets, fail-loud exhaustion, opt-in round 2 | §10.6 | IMPLEMENTED AND VERIFIED (commit `97bfcbe`; 948 passed / 2 skipped / 0 failed, exit 0, 2026-12-24; code verified 2026-12-25) |
| F | Ryan Miles filename correction; SHA-256 preservation; stale A2 anomaly record | §4.3 | IMPLEMENTED AND VERIFIED (on-disk filename and SHA-256 verified); KNOWN LIMITATION (stale A2 description at `src/ctcg/cards/textdeck.py` line 504 + manifest; deferred re-baseline) |
| G | GPU requirements vs. target hardware | §15 | GPU: PLANNED — NOT YET IMPLEMENTED (CPU-only, verified in results docs and code search); hardware list: target specification, not implemented functionality |

Cross-cutting facts:

- Reference commit for every IMPLEMENTED AND VERIFIED label in this revision: `97bfcbe` (`97bfcbef7333b2570019a7a13286257e488cc2c1`), 12 files, +1,326/−22, parent `0179cf05557a2fad352af635c642cc548970fe4c`.
- Full test suite at Step 5 delivery: 950 collected — 948 passed, 2 skipped, 0 failed, exit 0 (run 2026-12-24).
- The 27 Chicago decks are a development benchmark pool: usable as seeds, benchmarks and tuning input (Milestone 3), **not** an independent competitive holdout (§4.2).
- Deferred, approval-gated open items: push `main` to the remote (1 commit ahead); re-baseline the stale A2 anomaly description (`src/ctcg/cards/textdeck.py` line 504 + manifest); disposition of the untracked `data/coverage/last_run.xml`.
- No status in this brief was assigned on the basis of commit messages, test names or plan documents alone; each IMPLEMENTED AND VERIFIED label is supported by the code, tests and verification dates cited in the relevant section. No detail in this revision remains marked "requires verification".