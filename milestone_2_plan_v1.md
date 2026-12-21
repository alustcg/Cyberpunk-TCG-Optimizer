# Milestone 2 — Rule-Correctness & Data-Integrity Foundation

**PLAN ONLY.** This document is a plan, not an implementation. No source, test, card-data,
historical-result, or checkpoint file is modified by this document. The optimiser is not run.
The Milestone 1C acceptance (seed=1, population=8, generations=3, offspring=population, BO3,
greedy, gauntlet=6, matches=2, holdout 8/2, HOF=4, workers=1, `PYTHONHASHSEED="0"`, mandatory
Legend `V - Corporate Exile`; result **106 passed / 1 skipped of 107 cases**) is **preserved
unchanged** and is a recovery point, not a baseline to be retro-fitted. Any corrected validation
produced under this milestone is recorded **separately** and is **not** used to alter the 1C
acceptance record.

**Authority.** `docs/reference/CYBERPUNK_TCG_OPTIMIZER_COMPLETE_PROJECT_BRIEF.md` (the "Brief")
is the primary and controlling authority for every requirement below. Where this plan and the
Brief appear to conflict, the Brief wins and the plan must be corrected (not the other way round).
`milestone_1c_plan_v59.md` is the format/contract reference (rigour, staged independence,
acceptance criteria, stop conditions, provenance discipline) — this plan mirrors that contract,
not its specific 1C subject matter.

**Scope posture.** This is a **foundation** milestone. It makes the *rules*, the *card data
integrity* (Eddie/sell-tag, identity/printing/set, versioned text & errata), *tournament
legality + NCMW*, and *ability coverage / no-silent-no-op* correct and verifiable, and stamps
reproducible runs with rules+policy versions. It deliberately does **not** deliver the broader
UI, MCTS/Learned agents, strategy-discovery, or reporting milestones. No requirement is weakened
or approximated; anything not fully deliverable in-scope is recorded as an unresolved question
(§10) or a stop condition (§9), never silently dropped.

---

## 0. Confirmed facts (basis for this plan)

These are verified against the tree at planning start (HEAD `f568da38`, clean except the
untracked `data/decks/bob-champion.json`, which stays untouched):

- **CSV columns** (all four files): `card_name, card_type, image_id, image_file, eddie_symbol,
  sell_tag, cost_eddies, ram_value, power, ram_colour, current_traits, current_keywords,
  current_rules_text`. The `eddie_symbol` column is **present but not loaded**.
- **`src/ctcg/cards/models.py`**: `Card` carries `sell_tag: bool` but **no `eddie_symbol`**.
  `can_pay_while_face_up` (lines 51–55) is **hard-coded to `card_type == CardType.LEGEND`** — the
  "every face-up Legend is spendable" assumption the Brief forbids. `can_be_sold_from_hand`
  (48–49) is `sell_tag`-based (correct and independent).
- **`src/ctcg/cards/loader.py:142`**: loads `sell_tag` only; `eddie_symbol` is dropped. Text is
  read from the `current_*` columns into `rules_text` (no versioning applied).
- **`src/ctcg/engine/game.py`**:
  - Payments (277–305): face-up Legends gated by `can_pay_while_face_up` (line 291); face-down
    Legends (`fd_unknown`/`fd_known`) are always spendable (consistent with the Brief). **No
    non-Legend (Gear/Program/Unit) Eddie-spend path exists.**
  - Ability dispatch: `ABILITIES.get(card.full_name)` (e.g. `sources()` 335–350, and the
    unregistered-Program → zero-step path) returns `None` for unregistered cards — a **silent
    no-op**, not a fail-loud error.
  - `Deadman Transmitter` (867–871): **stub** — only the "defeated instead" replacement; the full
    ability is not implemented.
- **Ability coverage (registry membership ≠ correctness)**: 25/26 Legends, 67/73 Units, 17/17
  Gear, 34/34 Programs are registered in `ABILITIES`. **`V - Corporate Exile`** and **`Goro
  Takemura - Hands Unclean`** have **no card-specific registry entry** — but both are *keyword-only*
  cards and **shared keyword mechanics already exist in the engine** (verified at planning start):
  Go Solo entry/ready/attack in `game.py:_play_legend` (743–745, keyword-generic for any played
  Legend), Go Solo surcharge/discount hooks (`abilities.py:38`, `programs.py:237`, `game.py:234`)
  and validation (`validate.py:36–40`); Blocker redirection in the REACT step
  (`game.py:400–408`, offered for any ready unit carrying the `Blocker` keyword, unblockable
  exclusion at 403–404). Their present behaviour therefore comes from the shared keyword paths —
  the Stage-4 question is whether those shared mechanics fully implement the CR semantics, **not**
  whether bespoke card-specific handlers are needed (F15). `Mantis Blades` (Unit) is truly empty.
- **Deck import/export (verified, F12)**: `src/ctcg/cards/deckio.py` — **export** is
  `save_decks` → `deck_to_dict` (plain JSON write) and **import** is `load_decks` →
  `deck_from_dict`; **neither validates anything nor stamps any context** — no legality gate, no
  run-record, and no distinction between an artifact and a tournament submission.
- **GA card-selection call graph (verified, F12)**: `genome.repair` → `legal_pool` +
  `validate_deck` (assert, `genome.py:63`); `genome.mutate` → `legal_pool` + `_random_card`, but
  its `legend` op selects **directly from `db.legends`** (`genome.py:108`) with **no** pool or
  legality filter; `genome.crossover` → `repair`; `deckgen.random_deck` →
  `rng.sample(db.legends, 3)` + `legal_pool`. Consequence: pool-level filtering alone **cannot**
  cover Legend selection — the legality scope must be applied to the **`CardDB` input** itself
  (every selection path reads only from the `db` object it is given); that is the R15 design, and
  it keeps `genome.py` byte-identical.
- **No** ban / NCMW / dated-legality / copy-restriction / format / set-rotation / errata /
  ruleset-version / Pareto logic exists anywhere in `src/` (grep-confirmed).
- **`src/ctcg/cards/deck.py`**: `validate_deck` enforces size/Legend/copy/RAM only;
  `sideboarding_problems` enforces 0–7 sideboard, no Legends, pool preservation. No legality.
- **`src/ctcg/cards/validate.py`**: validates `sell_tag` only; no `eddie_symbol` or
  data-vs-rule divergence checks.
- **Test baseline**: `.venv\Scripts\python.exe -m pytest tests/test_optim.py -q -rs` → 1C
  result 106 passed / 1 skipped / 107. `tests/baseline_harness.py` also present. The **actual
  current collected count must be re-measured at Stage 0** (see §6/§8); the plan does not assume
  any historical count. **Neither the 1C optimiser-suite count nor the complete repository
  test-suite count is currently measured**, so Stage 0 captures **both** baselines
  (collected/passed/failed/skipped); 107 is historical context, not a gate (F16).
- **1C evidence preserved** under `C:\Users\spenc\AppData\Local\Temp\opencode\cyberpunk_tcg_1c_*`
  (stage dirs, snapshot, `audit_stage3_verify.py`). These are recovery artifacts and must not be
  modified or re-interpreted.

---

## 1. Objectives and scope

### 1.1 Objectives (in priority order)
1. **Eddie/sell-tag correctness** — load `eddie_symbol`, keep it independent of `sell_tag`, and
   enforce the Brief's exact payment model (face-down Legends always spendable; face-up Legends
   only if `eddie_symbol`; Gear/Program/Unit with `eddie_symbol` spendable), without weakening
   selling rules.
2. **Ability coverage & no-silent-no-op** — a *declarative* coverage spec (per ability: required
   behaviours + the behavioural tests that verify them) with a 4-state auditor
   (unregistered / stub / incomplete / **behaviourally-verified** — verified is *earned* by
   passing behavioural tests, not claimed by registry membership), and a fail-loud dispatch that
   never silently no-ops an unimplemented ability; an **execution gate by context** (F14) —
   competitive evaluation is never silently scored while a relevant ability is unimplemented, and
   casual/test execution discloses; correctness of `V - Corporate Exile` and
   `Goro Takemura - Hands Unclean` **via their shared Go Solo / Blocker keyword mechanics**
   (no card-specific handler absent a proven, documented CR gap — F15), and completion of known
   stubs.
3. **Tournament legality + NCMW, versioned & dated** — a separate, versioned legality system
   (never a permanent `banned` flag or hard-coded name list) supporting dated statuses, NCMW
   1–3 Heat, review status/cadence, copy restrictions, format-specific application, and
   historical/superseded records — built and tested first on **synthetic** policy data.
4. **Card-text / ruleset / errata versioning** — distinguish card identity vs. physical printing
   vs. set identity vs. original-printed text vs. current effective text vs. errata, and apply the
   effective text for a selected ruleset + evaluation date without destructively rewriting the
   CSV.
5. **Reproducible run records** — stamp every optimiser/match/agent run with ruleset version,
   card-text version, legality-list version, format, and evaluation date.

### 1.2 In scope (this milestone)
- Data-model and loader changes for `eddie_symbol`, identity/printing/set, and versioned text.
- Engine payment path and no-silent-no-op enforcement (including the context-dependent execution
  gate, F14); correctness of the two named Legends via their **shared Go Solo/Blocker keyword
  mechanics** (no card-specific handler without a proven CR gap, F15) and completion of known
  stubs.
- A new, self-contained legality + NCMW + errata/ruleset-version subsystem (new modules +
  synthetic fixtures + the single §3.2 supplied-policy baseline).
- Coverage auditor, fail-loud dispatch, and per-stage tests.
- Version-stamped run records.

### 1.3 Out of scope (explicitly deferred; see §10 for dependencies)
- **Full UI work** (Card Browser / Legality Centre / Dashboards / Game Viewer — Brief §13, §14).
- **Agent training / comparison** (MCTS / LearnedEval agents and agent comparisons — Brief §8).
- **Strategy discovery & synergy analytics** (Brief §11): identifying synergies/lines/win
  conditions and their explanations. M2 delivers only the **version-aware hook** (§11.1, §18.11):
  every run result and any future strategic finding is stamped with the ruleset + card-text
  version under which it was produced (R28/R29) — the knowledge *store* and *discovery* are later
  milestones.
- **Change-impact analysis & metagame reassessment** (Brief §12.2–§12.4): identifying affected
  saved/generated decks, recommending legal replacements, metagame beneficiaries/losers, and
  automated strategic reassessment. M2 delivers the **separate-but-connected data model**
  (§12.1), the **change-preview query** (§12.5, `preview_changes`), and **source tracking** (§12.6,
  R30) that those capabilities consume; the analysis/reporting themselves are later milestones.
- **Full sideboard policies / optimization / performance reporting** (Brief §10.1–§10.5:
  matchup-table & state-aware policies, sideboard composition optimization, paired
  win-rate/confidence reporting). M2 delivers only the **legality-enforcement** part (§10.4 "whether
  any card has become restricted or illegal under the applicable format") — copy limits and
  format/date legality applied to sideboards (R15, §1.4), not the *policy/optimization* capability.
- **Reporting / exports beyond run-record stamps** (Brief §17 reports, §18.16).
- **Set rotation *application*** (Brief §3.6): the architecture must be *capable* of it (R19);
  rotation is not active policy and is not applied.
- **Inventing any official card status, ban, Heat, date, or erratum.** All real policy data must
  come from an authoritative, source-tracked entry (Brief §3.4: "must come from authoritative
  published information"; §12.6: "must not silently invent or assume an official change").

### 1.4 Non-negotiable constraints (carried from 1C + Brief; none weakened)
- Mandatory Legends are **hard constraints** resolved by `Card.full_name`; distinct-Legend
  counting by `Card.name`; mandatory-Legend preservation in mutation/crossover/repair is
  unchanged.
- **No silent legality repairs/fallbacks**: a banned/restricted card is never silently dropped,
  substituted, or "repaired into legality." Either it is legally present (per the applicable
  policy) or the operation raises a **typed error** / reports a specific issue.
- **Original registered card pool preserved** through sideboarding (0–7, no Legends, no new
  cards, no loss/duplication).
- **`eddie_symbol` ≠ `sell_tag`**: two independent fields; never interchangeable.
- **Existing tests are preserved** and remain a green regression gate at every stage.
- **Version-aware rules**: results under one ruleset/card-text version are never silently
  compared as if under another.
- **Separate but connected systems** (Brief §12.1, §18.4): rules/mechanics, tournament legality,
  and (future) strategic knowledge stay distinct systems that exchange information — **never
  collapsed into one set of hardcoded card flags** (Brief §18.4).
- **No silent modification of saved user decks** (Brief §12.2, §18.22): a legality change never
  auto-edits a user's saved deck; the impact is *presented* for user review (ties to the
  no-silent-repair rule above and the §12.5 preview).

---

## 2. Exact technical requirements

Each requirement cites its Brief source. "R#" ids are referenced by stages (§4), files (§5), and
tests (§6).

### 2.1 Eddie & sell-tag (Brief §2.2 "Eddie payment and selling rules")
- **R1.** Add `eddie_symbol: bool` to `Card`, default `False`; load it from all four CSVs in
  `load_cards()` (currently dropped at `loader.py:142`).
- **R2.** Preserve both fields through `Card` (frozen), `__deepcopy__`, cloning and
  determinization (they are plain dataclass fields → carried automatically, but must be asserted).
- **R3.** Replace the hard-coded `can_pay_while_face_up` (models.py:51–55) with the Brief's
  exact model:
  - `can_pay_while_face_down` → `True` for Legends (always), else `eddie_symbol`.
  - `can_pay_while_face_up` → `eddie_symbol` for Legends; `eddie_symbol` for Gear/Program/Unit
    (i.e. for a face-up card, the *symbol* governs, not the type).
  - Selling stays `can_be_sold_from_hand` = `sell_tag` (and Legend-in-hand exclusion unchanged).
- **R4.** The engine payment path must offer **non-Legend** cards with `eddie_symbol` as payable
  (currently `payments()` only offers Legends — `game.py:277–305`); the Legend ordering in
  canonical mode is retained.
- **R5.** `validate_cards()` must (a) check `eddie_symbol` is a well-formed TRUE/FALSE
  (well-formedness failures are errors). For (b) **data-vs-rule divergence**, the ONLY valid basis
  is a **documented authoritative expectation for that specific card/printing** (e.g. the Brief's
  per-card expectation list, §3.2-style source-tracked records — stored under a dedicated
  expectations fixture, R30-source-tracked): a divergence is reported as a **warning** naming the
  card, the expected value, and its source. **Never** auto-error on a value merely because it
  differs from a type-based assumption (e.g. "Gear should usually have the symbol" is **not** a
  basis for any warning); `eddie_symbol` and `sell_tag` remain independent fields with independent
  validation (F4).
- **R6.** `eddie_symbol` and `sell_tag` independence is provable via **constructed test cards**
  that separately cover the full `eddie_symbol` × `sell_tag` × card-type matrix (all four
  (symbol, sell) combinations per Legend/Unit/Gear/Program — **including the `FALSE,TRUE`
  combination, which does not exist in the real CSV and must therefore come from constructed
  cards**). **Separately**, real-CSV tests assert only the combinations that actually exist
  (e.g. the single `MT0D12 Flathead` Unit with `eddie_symbol=TRUE, sell_tag=TRUE`): they must
  never assert the absence or behaviour of a combination the CSV does not contain (F8).

### 2.2 Card identity, printing, set, and versioned text (Brief §2.2, §2.5, §3.1, §3.5)
- **R7.** Internally distinguish **three identity classes**, and represent **honestly** what the
  current data actually supports (F11):
  - **canonical card identity** (known): name + subtitle = `full_name`;
  - **physical printing identity** (known **only** where an authoritative printing identifier
    exists — it does not in the current data: `card_id` is derived from `full_name`, and
    `image_id`/`image_file` are asset references; **no authoritative printing identity is
    currently distinguishable**);
  - **set identity** (the expansion a printing belongs to — **not available** in the current CSVs;
    see U1).
  The plan **does not manufacture** an authoritative printing identity out of `full_name`,
  `image_id`, or filenames: a derived `printing_key` is permitted **only** as a stable internal
  handle, explicitly labelled as derived (or `synthetic` inside synthetic tests), and the model
  retains the ability to accept an authoritative printing/set identifier **when one is supplied**
  (D3/U1), recorded with its source (R30). Two printings may map to the same identity with
  different physical characteristics or historical text.
- **R8.** Distinguish **original printed text** from **current effective text**, and never let an
  erratum destructively overwrite the original. Where the original printed text is **known** from
  an authoritative source, it is retained. Where it is **unknown** — the present case, since the
  CSVs carry only `current_rules_text` — it is represented **honestly as unknown**
  (`printed_text: str | None` = `None`), **not** by copying the current text into the original
  field and presenting it as the original. `current_rules_text` is always preserved as the current
  effective text. **No fabricated text history** (F2). `printed_text=None` means only that the
  *original printing* is unknown — it **never** means "no effective text": the effective-text
  baseline is always the current effective text (`rules_text`, from `current_rules_text`), and an
  applicable functional erratum may override that baseline for the selected ruleset/date (R9).
  `printed_text` is a **separate historical field**, populated **only** from an authoritative
  source documenting the original printing; an erratum is **not** evidence of original printed
  text and never fills it (F9).
- **R9.** The rules engine applies the **effective text for the selected ruleset + evaluation
  date** (Brief §2.5). An authoritative functional erratum changes effective behaviour without
  rewriting the CSV.
  - **Effective text ↔ registered abilities (F10).** Resolving the *text in force* is a distinct
    capability from *executing* the mechanics that text describes. A functional erratum that
    changes an ability's text changes the **required behaviours** that ability must implement: the
    coverage spec (R23) is evaluated against the **effective text in force**, and an ability whose
    declared behaviours no longer hold is re-classified (`incomplete` or lower) and gated per
    R24/F14. If the effective text in force requires behaviour for which no valid implementation
    exists, the engine **fails explicitly** (typed error, R24) — it never silently uses a
    different or merely name-matched (e.g. pre-erratum) implementation. The milestone does **not**
    claim historical/version-specific mechanic execution unless those version-specific behaviours
    are implemented and behaviourally verified (R23).
- **R10.** Ruleset identity and versioning are first-class records: `ruleset_id`, `version`,
  `applicable_formats` (open tuple; empty means all formats), `effective_date`, `expiry_date`
  (half-open `[effective_date, expiry_date)` window; `None` means no expiry), `announced_on`
  (`None` means no announcement date is known; a future preview requires a known announcement
  date), `source: SourceRecord`, and `notes` (consolidated changes, rationale and labels)
  (Brief §2.5). An announced-but-not-yet-effective ruleset is available for **preview** only and
  is never applied before its effective date; only an effective ruleset is eligible for
  resolution (Brief §2.5, §3.4).

### 2.3 Tournament legality + NCMW (Brief §3.1–§3.7)
- **R11.** Legality is a **separate, versioned system** connected to the rules engine — never a
  permanent `banned` flag or hard-coded name list.
- **R12.** Legality entries support: canonical identity, relevant printing/set identifiers,
  status, affected formats, announcement date, effective date, superseded/removed date, source
  & reference, rationale, applicable copy limit, review status, related errata, and historical
  status transitions.
- **R13.** Statuses supported: `legal`, `banned`, `restricted` (copy-limited), `not-yet-legal`,
  `not-legal-for-format`, `superseded`/inactive — reflecting authoritative policy, **no invented
  categories**. A status change is a **historical event**, never a silent overwrite.
- **R14.** **NCMW 1–3 Heat** (the user-corrected range — **not 0–5**): store current Heat, every
  historical Heat change, rationale + source per change, review dates/outcomes where published,
  distinguish an announced review expectation from a confirmed legality change, and never present
  a return as guaranteed. Heat is a confidence/review indicator, **not** a card-strength score.
- **R15.** **Bans vs. copy restrictions**: support both; copy limits are configurable by format
  and effective date. Enforcement is placed at the **actual, verified** chokepoints (F12 — the
  GA delegation to `legal_pool` is real for *pool* selection but **not** for Legend selection):
  - **construction**: `deckgen.legal_pool` / `deckgen.random_deck` (both also draw Legends
    directly from `db.legends`);
  - **mutation/crossover/repair**: `genome.repair` → `legal_pool` + `validate_deck`
    (`genome.py:63`); `genome.mutate` → `legal_pool` + `_random_card`, **plus a `legend` op that
    selects directly from `db.legends` with no pool filter** (`genome.py:108`);
    `genome.crossover` → parent Legends + `repair`. Because a Legend can enter a deck
    *bypassing* `legal_pool`, pool-level filtering alone is insufficient: the ban/restriction
    scope is applied to the **`CardDB` input** the GA receives (a policy-scoped `CardDB` view), so
    **every** selection path — pool and Legend alike — reads only legal cards, and `genome.py`
    stays byte-identical;
  - **import/export**: the actual boundary functions are `deckio.deck_from_dict` /
    `deckio.load_decks` (**import**) and `deckio.deck_to_dict` / `deckio.save_decks`
    (**export**). Exporting a deck as a **historical/casual artifact** (plain `save_decks` JSON)
    is permitted and is *labelled as such*; a **tournament-submission** export must pass the
    legality gate for the explicit tournament context (policy + format + as-of date) and carry the
    run-record stamp (R28). The two are never conflated, and an artifact file is never presented
    as a valid tournament submission;
  - **simulation**: `sim.match.play_match` / `optim.optimiser.evaluate_task`.
  **Explicit legal contexts (F13)** — enforcement is driven by a typed context, never by
  defaulted parameters: **tournament** (requires a legality policy; a tournament workflow whose
  policy/context is missing raises a **typed error** — it never silently degrades to
  structural-only), **casual-unrestricted** (all cards allowed; legality reported, not enforced),
  and **structural-only** (RAM/size/copy checks; **test/legacy use only**, its results are
  labelled structural-only and **never presented as tournament-legal**). Existing structural
  tests keep working via the structural-only context, explicitly. **No legality bypass via
  defaults** (F13): an optional parameter that defaults to "RAM-only" in a tournament code path is
  prohibited. If implementing full enforcement turns out to require changing the protected
  `genome.py` (e.g. a selection path that the scoped-`CardDB` design cannot cover), **stop and
  report the conflict** (S2/S5) — R15 is **not** weakened and `genome.py` is not edited (F12).
- **R16.** **Update schedule** model: scheduled ~mid-set updates, main-set-release updates, and
  exceptional/emergency changes with a **minimum two-week notice** period; distinguish
  announcement vs. effective vs. review vs. superseded dates.
- **R17.** **Format-specific** application of restrictions and legality.
- **R18.** **Errata and legality stay separate**: a functional erratum does not ban the card; a
  clarification/printing-correction is not treated as a ban; a Legend can receive functional
  errata while its physical printing stays legal (Brief §3.5).
- **R19.** **Set rotation** is *capable but not active*: architecture supports format-specific
  rotation policies, set eligibility by date, rotation announcements/effective dates, historical
  rotation records, rotating/non-rotating formats — but **no rotation is applied** until
  officially introduced (Brief §3.6).
- **R20.** **Mechanics validity vs. tournament legality** never conflated: a banned card stays
  mechanically functional and usable in casual/historical/unrestricted play (the
  casual-unrestricted context, F13); tournament deck generation (via R15's verified chokepoints —
  the policy-scoped `CardDB` input, `deck.validate_deck`, `deckio` import, and the
  tournament-submission export) excludes it where prohibited; rejected decks are classified
  (mechanically invalid / structurally invalid / tournament-illegal / format-incompatible /
  legal-but-weak) (Brief §3.7).
- **R21.** The **§3.2 supplied-policy baseline** (no expansion bans; Alpha `[ALPHA]` illegal except
  a029/a030/a031; test prints illegal; `N`/NOT-LEGAL illegal; textless version legal only once an
  identical name+subtitle is printed in an official expansion; example `Rebecca - Having a
  Moment`) is represented as a **single, source-tracked, dated legality policy record**, distinct
  from synthetic test data.
- **R22.** Historical legality: a deck can be checked against the **exact policy in force on a
  given date**; a ban becoming effective does not erase historical legality; a future ban is not
  applied before its effective date (Brief §3.1, §3.4, §16).

### 2.4 Ability coverage & no-silent-no-op (Brief §2.1, §16; 1C decisions)
- **R23.** A **declarative ability-coverage specification** + **coverage auditor**. For every
  registered ability the spec declares, per ability: the **required behaviours** (the observable
  game-state effects the ability must produce under named scenarios, derived from the card's
  authoritative text / Comprehensive Rules — **not** from the implementation) and the **behavioural
  test(s)** that verify each required behaviour. The auditor then classifies every ability into
  exactly one of four states:
  - `unregistered` — no registry entry at all;
  - `stub` — entry present but trivially incomplete (e.g. empty body);
  - `incomplete` — entry present but one or more declared required behaviours lack an
    implementation or fail their behavioural test;
  - `behaviourally-verified` — **every** declared required behaviour passes its behavioural test.

  Registry membership and "implemented" claims alone are **not** evidence of correctness; the
  highest state is *earned* by passing behavioural tests, not by self-report. The auditor reports
  per-ability state **with the specific required behaviours and which of their tests fail/pass**,
  and is surfaced (not swallowed). A registered stub is reported as `stub`, never as verified.
- **R24.** **Fail-loud dispatch**: when a card's ability is invoked but has no valid
  implementation, the engine raises a **typed error** (not a silent `None` no-op / zero-step
  `EffectRun`), with the card identity and the missing behaviour in the message. This must not
  weaken determinism or the preserved 1C path (see §9 for the interaction).
  - **Execution gate by context (F14)**: *tournament/competitive* evaluation that would proceed
    while a relevant ability is in state `unregistered`/`stub`/`incomplete` is **blocked** (typed
    error) or its results are **explicitly classified as unsupported/incomplete** — competitive
    results are not trustworthy while relevant card abilities are unimplemented, and such results
    must never be silently produced or scored; *casual/test* execution may proceed but must
    **disclose** the affected card(s) and state in its output/run record, never hidden. The four
    coverage states (R23) are unchanged, and `behaviourally-verified` is still earned **only** by
    passing all declared behavioural tests — no behavioural-verification claim without passing
    them.
- **R25.** Implement **`V - Corporate Exile`** (currently without a card-specific registry entry)
  and **`Goro Takemura - Hands Unclean`** (currently without a card-specific registry entry)
  correctly, per their authoritative card text. Both are **keyword-only** cards in `Legend.csv`:
  `V` carries the single keyword `Go Solo`; `Goro` carries `Go Solo; Blocker`.
  **Generic-mechanics first (F15):** Go Solo and Blocker are **generic keyword mechanics already
  implemented in the engine** (verified at planning start, §0: Go Solo entry/ready/attack and the
  surcharge/discount hooks are keyword-generic paths, and Blocker redirection is offered to any
  ready unit carrying the keyword). Stage 4 therefore **verifies these shared mechanics against
  the CR semantics and, where they fall short, fixes/completes the *shared* mechanic — it does
  not add card-specific handlers for V/Goro merely because they appear in the coverage report**
  (a bespoke handler is justified only by a proven, documented CR gap, and such a gap would be
  reported, not papered over). The required behaviours to be implemented/verified are therefore
  exactly the **keyword semantics defined by the Comprehensive Rules** as carried in
  `docs/RULES_SPEC.md` (its stated source: "Comprehensive Rules… Treated as authoritative"):
  §7 *Paying & playing* (CR [4.5], [11.7], [11.11]) for **Go Solo** (pay the Legend's cost from
  the Legends area; enters as a ready Unit that can attack this turn; removed from the game if it
  leaves the field; offered only for face-up Legends, per the RULES_SPEC note), and §8 *Attack*
  step 3 (CR [9.x]) for **Blocker** (spend a ready Unit with Blocker to redirect a rival Unit's
  attack to it), with §9 (CR [10.x]) listing both keywords. **No card-specific effect is
  invented.** The coverage spec (R23) declares these keyword behaviours as the required
  behaviours, and the Stage-4 behavioural tests verify each in a real simulated game.
  **Actual-card behavioural tests (audit closure):** the Stage-4 tests for these two Legends
  must run the **actual database-backed card records** (`V - Corporate Exile` and
  `Goro Takemura - Hands Unclean`, from `data/Legend.csv`) through the **shared engine
  mechanics** — no bespoke handlers added merely to make the tests pass — and must assert
  **actual outcomes**, not merely registration, identity, legality or successful game
  completion: for `V - Corporate Exile`, Go Solo readying on play, attack permission this turn,
  and removal-from-game when defeated; for `Goro Takemura - Hands Unclean`, the same Go Solo
  behaviour plus **Blocker availability through REACT** (redirecting an opponent Unit's attack
  to it). The original 1C harness Stage-3 pass (constrained dispatch, mandatory identity,
  distinct Legends, structural legality) is **not** behavioural evidence for either Legend and
  **must not count** toward `behaviourally-verified` status (note the naming collision: the 1C
  harness "Stage 3" is distinct from this plan's Stage 3, which covers legality + NCMW). The
  explicit dependencies (D1) are: (a) the Comprehensive Rules via `docs/RULES_SPEC.md`; (b) a
  clarification source (published Clarifications / project-owner confirmations already recorded
  in `docs/RULES_SPEC.md` notes) if the rules text is ambiguous — if unavailable or conflicting,
  S6 applies (stop and report unresolved; do not ship a silently-incomplete implementation).
- **R26.** Complete known stubs at minimum **`Deadman Transmitter`** (`game.py:867–871`) and
  **`Mantis Blades`** — i.e. satisfy their declared required behaviours and pass their behavioural
  tests (R23) — or, where full fidelity cannot be guaranteed in-scope, explicitly mark them
  `incomplete` in the coverage report (never claimed `behaviourally-verified`) and gate them per §9.
- **R27.** A banned card can remain **mechanically functional** while being **rejected in the
  affected format**, and still **usable in an appropriate casual/historical simulation** (Brief
  §16 "in particular" list).

### 2.5 Reproducible run records (Brief §7.4)
- **R28.** **Run-context contract.** Every optimization run resolves, at start, a single
  `RunContext` that is stamped into **every run record**:
  - `ruleset` — the in-repo Comprehensive-Rules spec `docs/RULES_SPEC.md` (source: Cyberpunk TCG
    Comprehensive Rules, per `docs/RULES_SPEC.md` line 2), identified by a **content-derived
    identifier** (git blob hash / content hash of the spec file) + its recorded source/effective
    date, from the ruleset-version record (R10);
  - `card_text_version` — the four card CSVs (file identity + content hashes) plus the IDs of any
    applied errata records (R9);
  - `legality_policy` — the policy file identity (e.g. `data/policy/supplied_policy.json`) + its
    record version + effective date + source dates (R30);
  - `format` — `bo1` / `bo3`;
  - `evaluation_date`.
  The run record additionally carries: seed, full configuration, population size, generation
  count, agent configs, opponent sets, evaluation results, and — wherever the execution gate
  (F14) fired — the **context** (tournament/casual-unrestricted/structural-only) plus the blocked or
  disclosed ability states (card + state), so that no competitive result can hide an
  unimplemented relevant ability. Every identifier must be **real and
  resolvable** (an actual file, content hash, or recorded date). **No invented placeholder version
  IDs** — a version string not backed by a real artifact (e.g. a fabricated "ruleset v2.1") must
  never appear in a run record (F5).
- **R29.** Same configuration + seed + versioned inputs ⇒ reproducible result; results under one
  version are never silently compared as if under another (Brief §2.3, §7.4).

### 2.6 Source tracking and system separation (Brief §12.6, §12.1, §18.20, §18.22)
- **R30.** **Source tracking** — every externally sourced rules/legality/errata/NCMW record carries
  the full §12.6 field set: `source_name`, `source_url_or_reference`, `publication_date`,
  `retrieval_or_verification_date`, `effective_date`, `version_or_update_identifier`, and a
  `verified` flag. An update that **cannot be verified** is stored/presented as **unconfirmed** and
  **must not silently alter authoritative legality**. Externally sourced updates are **inspected and
  approved by the user before affecting active project data**, unless an explicitly configured
  auto-update policy authorizes otherwise (Brief §12.6). The §3.2 `supplied_policy.json` record
  carries real, published source dates (Oct 28 2026, synced Nov 10 2026) and `verified=true`.
- **R31.** **Separate-but-connected systems** (Brief §12.1, §18.4): rules/mechanics, tournament
  legality, (future) strategic knowledge, and (future) change-impact analysis remain **distinct
  systems that exchange information but are never collapsed into one set of hardcoded card
  flags**. M2 delivers the rules + legality foundation and the version-hooks (R28/R29) that the
  strategic-knowledge and change-impact systems will later consume.

---

## 3. Architecture and data models

New subsystem under `src/ctcg/` (all new modules are **additive**; no existing module's public
behaviour is changed except where R1–R6 / R23–R24 require it). A `versioning` package groups the
three versioned concerns; `legality` consumes them.

### 3.1 `Card` model extension — `src/ctcg/cards/models.py`
- Add `eddie_symbol: bool = False` (R1/R2).
- Keep `sell_tag: bool` as-is (independent, R6).
- Add identity/printing/set fields (R7, F11): retain `card_id`, `full_name`, `name`, `subtitle`,
  `image_id`, `image_file`; add `set_id: str | None` (expansion identity; populated **only** if
  an authoritative source is supplied — see §10 U1) and a `printing_key` that is stable for a
  physical printing **only as a derived internal handle, explicitly labelled as derived (or
  `synthetic` inside synthetic tests) — never presented as an authoritative printing identity**,
  while `full_name` stays the canonical identity (R7).
- Add text-version fields (R8/R9/R18): `printed_text: str | None` — the **original** text, set
  **only** when an authoritative source actually documents the original printing; **`None`
  (unknown) otherwise — the current case, since the CSVs carry only `current_rules_text` and no
  original text is asserted** (no fabricated history, F2). An erratum is **not** a source of
  original printed text and never fills `printed_text` (F9, R8); it never rewrites the CSV and
  never invents an original to fill the gap. `rules_text: str` — the current effective text,
  always set (sourced from `current_rules_text`) — **`printed_text=None` never means "no
  effective text"** (F9, R8).
- Replace `can_pay_while_face_up` (R3) with:
  - `can_pay_while_face_down -> bool`
  - `can_pay_while_face_up -> bool`
  - keep `can_be_sold_from_hand`, `has_sell_tag`.
- `Card` remains `frozen` and `__deepcopy__`-shared; the new fields are plain values so they are
  carried through cloning/determinization (asserted in tests, R2).

### 3.2 `versioning` package (new) — `src/ctcg/versioning/`
- **`ruleset.py`** (R10): `RulesetVersion` = `ruleset_id`, `version`, `applicable_formats`
  (open tuple; empty means all formats), `effective_date`, `expiry_date` (half-open
  `[effective_date, expiry_date)` window; `None` means no expiry), `announced_on` (`None` means
  no announcement date is known; a future preview requires a known announcement date),
  `source: SourceRecord`, `notes` (consolidated changes, rationale and labels).
  Resolution: `resolve_ruleset(rulesets, format, as_of_date)` → the version in force on
  `as_of_date`; announced-but-future versions are exposed for **preview** only and never applied
  early.
- **`errata.py`** (R8/R9/R18): `ErrataRecord` = `errata_id`, `card_full_name`,
  `kind` (exactly `functional` or `clarification`), `applicable_formats` (open tuple; empty means
  all formats), `effective_date`, `corrected_text`, `clarification`, `source: SourceRecord` (R30).
  Functional errata provide the complete replacement text through `corrected_text`; clarifications
  use `clarification`, do **not** alter the effective card text, and are retrieved separately (they
  are never applied as functional errata).
  `effective_text(card, ruleset, as_of_date)` returns the text in force, falling back to the
  **current effective text (`rules_text`, sourced from `current_rules_text`)** — **never** to
  `printed_text`, which is a separate historical field that may itself be `None` (unknown) (R8,
  F9); never mutates `Card`. An erratum record is **not** a source of original printed text (F9),
  and resolving effective text is a distinct capability from executing the mechanics it describes
  (R9/F10 — a required behaviour with no valid implementation fails explicitly, R24).
- **`policy.py`** (R11–R13, R16, R19): `LegalityEntry` (all fields in R12) +
  `LegalityList` (version, format, entries, superseded_by). Status enum exactly {`LEGAL`,
  `BANNED`, `RESTRICTED`, `NOT_YET_LEGAL`, `NOT_LEGAL_FOR_FORMAT`, `SUPERSEDED`} (R13) — no more.
  `resolve_status(identity|printing, format, as_of_date)` → the entry in force; returns a
  **historical** entry for past dates (R22). Rotation fields present but inert unless a
  rotation policy record exists (R19).
- **`source.py`** (R30): a shared `SourceRecord` = `description`, `source_url`, `source_document`,
  `verification_status` (`verified`, `unverified`, `derived`, or `conflicting`), `verified_on`,
  `retrieved_on`, `derived_from`. `derived_from` is non-empty **if and only if** the status is
  `derived`. A `verified` source must cite a valid `source_url` or a repository-relative
  `source_document`; `source_url` and `source_document` are optional individually, but at least
  one is required for `verified`. Validation checks metadata syntax and structure; it does not
  independently prove the source's claims. `LegalityEntry`, `NcmwEntry`, `ErrataRecord` and
  `RulesetVersion` each **carry a `SourceRecord`** (single canonical source type). `unverified` and `derived` records are non-authoritative and
  must not be applied as verified evidence; `conflicting` records must be surfaced explicitly as
  conflicts and must not be silently ignored or treated as verified. None of these statuses may
  silently alter authoritative legality (R30, Brief §12.6).

### 3.3 NCMW model — `src/ctcg/legality/ncmw.py` (new)
- `NcmwEntry` = identity, current_heat ∈ {1,2,3} (**not 0–5**, R14), status (legal/banned/
  restricted), copy_limit, formats, announcement_date, effective_date, review_status,
  review_dates, review_outcomes, return_expectation (informational, never a guarantee),
  publisher_rationale (nullable — **never invented**; if absent, the optimizer's own analysis is
  stored under a distinct `optimizer_assessment` field, clearly labelled, Brief §3.3), and
  `heat_history` (list of dated changes). Heat is stored as confidence metadata only.
- Distinguishes an **announced review expectation** from a **confirmed legality change** (R14).

### 3.4 Legality service — `src/ctcg/legality/service.py` (new)
- **Legal context (typed, F13)**: `LegalityContext` ∈ **tournament** (requires an explicit
  legality policy + format + as-of date; a tournament workflow whose policy/context is missing
  raises a **typed error** — it **never** silently degrades to structural-only) |
  **casual-unrestricted** (all cards allowed; legality reported, not enforced) |
  **structural-only** (RAM/size/copy checks; **test/legacy use only**; its results are labelled
  structural-only and **never presented as tournament-legal**). **No parameter in a tournament
  code path may default to "RAM-only"** (F13).
- `LegalityService(context, policy, ruleset, as_of_date, format)` →
  - `is_legal(identity|printing, format) -> Status`
  - `max_copies(identity, format) -> int` (R15)
  - `classify_rejection(deck_or_card) -> (MECHANICALLY_INVALID | STRUCTURALLY_INVALID |
    TOURNAMENT_ILLEGAL | FORMAT_INCOMPATIBLE | LEGAL_BUT_WEAK, reason)` (R20)
  - `preview_changes(after_date) -> [...]` (R22, "what will become illegal/legal")
  - `scoped_card_db(CardDB) -> CardDB` (policy-scoped view, F12): the GA and every other
    selection path read only legal cards from the `db` object they are given — covering pool
    selection **and** the unfiltered `genome.mutate` Legend op (`genome.py:108`) — leaving
    `genome.py` byte-identical.
- Enforced (not just reported) at the **actual, verified** chokepoints (R15, F12): the policy
  scope is applied to the **`CardDB` input** the GA receives (covers `deckgen.legal_pool`,
  `deckgen.random_deck`, and the direct `db.legends` selection in the GA's Legend ops), plus
  `deck.validate_deck` (context-aware), the `deckio` **import** boundary
  (`deck_from_dict`/`load_decks`) and the **tournament-submission export** path
  (`deck_to_dict`/`save_decks` with context + R28 stamp; plain casual/historical artifact export
  stays permitted and labelled, never conflated with a tournament submission), and
  `sim.match.play_match`/`optim.optimiser.evaluate_task` (simulation) (see §4 Stage 3).

### 3.5 Coverage auditor — `src/ctcg/coverage/ability_coverage.py` (new)
- Holds the **declarative ability-coverage specification** (R23): per registered ability, the
  declared **required behaviours** (observable effects under named scenarios, derived from the
  card's authoritative text / Comprehensive Rules — not from the implementation) and the
  **behavioural test** verifying each one.
- Loads `ABILITIES` registry + the four CSVs → per-ability classification:
  `unregistered` / `stub` / `incomplete` / `behaviourally-verified`, **with the specific required
  behaviours and which of their behavioural tests fail/pass** (R23). Emits a structured report
  (list + counts) and a **fail mode** (raise) when an invoked ability is `stub`/`incomplete`/
  `unregistered` (R24). Never reports `behaviourally-verified` on registry membership alone —
  that state is earned only by passing the behavioural tests.
- **Execution gate by context (F14/R24)**: at execution time the gate consults the coverage
  state — *tournament/competitive* evaluation with a relevant ability in `unregistered`/`stub`/
  `incomplete` state is **blocked** (typed error) or classified **unsupported/incomplete** (never
  silently scored); *casual/test* execution may proceed but **discloses** the affected card(s)
  and state in its output/run record. Required behaviours are always evaluated against the
  **effective text in force** (R9/F10).

### 3.6 Run-context & run-record — `src/ctcg/runs/record.py` (new)
- `RunContext` (R28 fields above) is **resolved once** in the `Optimiser` (new optional
  `Config.run_context` field; when absent, it resolves to the current in-repo rules spec + the
  four CSVs + the supplied policy, all content-identified) and is **threaded through the whole
  pipeline**: `Optimiser` → `evaluate_task` → `sim.match.play_match` (new optional `run_context=`
  parameter, backward-compatible) → `Game.new` / `make_agent` (new optional parameters,
  backward-compatible) → **stamped into every `RunRecord` and each `MatchResult`**.
- `RunRecord` carries R28's full field set. Existing 1C record fields are a **subset** of this;
  nothing existing is renamed, only added. A run record that omits any R28 component is a
  **defect**, not a default.

### 3.7 Data / fixtures
- `data/policy/synthetic_policy.json` — **synthetic** dated policy for machinery tests (bans,
  restrictions, date transitions, Heat history, errata) — clearly labelled synthetic (R-scope §1.3).
- `data/policy/supplied_policy.json` — the **single** §3.2 supplied baseline (real, source-tracked,
  dated; not invented).
- `data/rulesets/ruleset_versions.json` — synthetic ruleset-version records (mechanism), plus one
  clearly-labelled record for the *current* ruleset, **content-identified from the real
  `docs/RULES_SPEC.md` (content hash + recorded date) — no invented official version ID, no
  invented future rules (R10/R28).
- No card-CSV modifications. No `data/decks/bob-champion.json` modification.

---

## 4. Staged, independently-verifiable sequence

Every stage is **independently verifiable**: it has a scoped code surface, a test gate (§6), and
pass/fail acceptance (§8). A stage either passes fully or the milestone stops at that stage (§9).
Stages are ordered so that each builds only on a green prior stage; the 1C path stays green
throughout (existing tests preserved).

- **Stage 0 — Baseline capture & provenance (read-mostly).**
  1. Re-measure the **actual** current test baseline into a Stage-0 capture file — **both**
     (F16): (a) the **1C optimiser suite** (`tests/test_optim.py`, and record
     `tests/baseline_harness.py` behaviour) and (b) the **complete repository test suite** (all
     of `tests/`) — each as collected/passed/failed/skipped. This is the "existing tests
     preserved" reference; the plan does **not** assume any historical count (107 is context, not
     a gate).
  2. Establish a pre-change independently-verifiable identity (git commit + clean tree, or a
     verified snapshot dir outside the tree) — see §7. Confirm `data/decks/bob-champion.json`
     remains untracked and byte-identical.
  3. Produce a **pre-change ability-coverage report** (R23) of the *current* registry as the
     "before" state (documents `V - Corporate Exile`, `Goro - Hands Unclean` as unimplemented;
     `Deadman Transmitter`, `Mantis Blades` as stubs). This is evidence, not a fix.
  4. Record the **existing `NullEffects.unimplemented_plays` counter** (`effects.py`) as
     **historical baseline evidence of current behaviour** — recorded accurately, not as a
     validity claim: it increments **only** through `NullEffects.on_play` when the played card's
     `rules_text` is non-empty; it therefore increments for `V - Corporate Exile` /
     `Goro - Hands Unclean` plays, **but also** for cards whose mechanics are fully implemented
     elsewhere; it is **never read** by any current source or test; and it **misses Program
     plays and other dispatch routes** (those paths make no `on_play` call). It is therefore
     **not a reliable measure of unimplemented ability execution and not a valid no-op
     detector**, and it **must not be used as a competitive-evaluation gate** (the F14 execution
     gate is earned by the R23/R24 coverage machinery, not by this counter). This is a Stage-0
     *recording* of the counter's existing behaviour, **not** a dispatch-system redesign; any
     future diagnostic mechanism must be separately justified by the existing requirements and
     evidence.

- **Stage 1 — Eddie & sell-tag correctness (R1–R6).**
  Model + loader + `validate_cards` + engine payment path (Legend ordering preserved; add
  non-Legend `eddie_symbol` payable path; face-down Legends always spendable). All existing tests
  remain green. New Eddie tests (both symbol states × face-up/face-down × sell × refresh).

- **Stage 2 — Versioning: ruleset + errata + text (R7–R10).**
  `versioning/` package + `Card` identity/printing/set/text fields + `effective_text()` resolution
  + preview-without-applying. No legality yet; no CSV rewrite. Tests for current vs. previous vs.
  announced-future, errata-independence, and no-destructive-overwrite.

- **Stage 3 — Legality + NCMW (R11–R22).**
  `legality/` service (with the **typed legal contexts** — tournament / casual-unrestricted /
  structural-only, F13) + NCMW model + `synthetic_policy.json` + `supplied_policy.json`. Enforce
  at the **actual, verified** chokepoints (R15, F12): apply the policy scope to the **`CardDB`
  input** the GA receives (covers pool selection **and** the `genome.mutate` Legend op that
  bypasses `legal_pool`, `genome.py:108`), so `genome.py` stays byte-identical; plus
  `deck.validate_deck` (context-aware), the `deckio` import boundary and the
  **tournament-submission** export (the casual/historical artifact export stays permitted and
  labelled, never conflated with a tournament submission), and
  `sim.match.play_match`/`optim.optimiser.evaluate_task` — no silent repair/fallback, and a
  tournament workflow whose policy/context is missing raises a **typed error** (F13, S2).
  Classify rejections (R20). Historical/date tests (R22). The §3.2 baseline is a real record;
  everything else is synthetic. **No official status is invented.**

- **Stage 4 — Ability coverage, no-silent-no-op, V + Goro (R23–R27).**
  `coverage/ability_coverage.py` + fail-loud dispatch + **execution gate by context** (F14).
  V/Goro (F15): **verify the shared Go Solo / Blocker keyword mechanics against the CR semantics
  and fix/complete the *shared* mechanic where it falls short — no card-specific handler for
  V/Goro absent a proven, documented CR gap** (S6 applies if a gap cannot be resolved). Complete
  `Deadman Transmitter`/`Mantis Blades` or mark `incomplete`. Re-run the coverage report (R23)
  and diff against Stage 0. **Corrected validation is recorded separately** from the preserved 1C
  result (see §9 S5).

- **Stage 5 — Run-record version stamps (R28–R29).**
  `runs/record.py`; attach stamps to optimizer/match/agent results; same-seed-same-input
  reproduction test; version-mismatch rejection test.

- **Stage 6 — Integration & regression.**
  Full existing suite + all new suites green together, compared against **both** Stage-0
  baselines (F16); 1C path re-verified as a regression (byte-level where claimed, e.g. `genome.py`
  untouched); end-to-end "banned card functional in casual + rejected in sanctioned format +
  usable in historical" scenario (R27). Final report.

Dependency graph: 0 → 1 → 2 → 3 → 4 → 5 → 6 (Stage 4 depends on Stage 1 for payment correctness
if V/Goro spend Eddie; Stage 5 depends on 2 & 3 for the version fields to stamp).

---

## 5. Exact file manifest

**ADD (new files):**
| File | Purpose | Stage |
|---|---|---|
| `src/ctcg/versioning/__init__.py` | package | 2 |
| `src/ctcg/versioning/ruleset.py` | `RulesetVersion` + resolution (R10) | 2 |
| `src/ctcg/versioning/errata.py` | `ErrataRecord` + `effective_text()` (R8/R9/R18) | 2 |
| `src/ctcg/versioning/source.py` | shared `SourceRecord` (R30) used by all versioned records | 2 |
| `src/ctcg/versioning/policy.py` | `LegalityEntry`/`LegalityList` + statuses (R11–R13, R16, R19) | 3 |
| `src/ctcg/legality/__init__.py` | package | 3 |
| `src/ctcg/legality/ncmw.py` | `NcmwEntry`, Heat 1–3 (R14) | 3 |
| `src/ctcg/legality/service.py` | `LegalityService` (R15, R20, R22) | 3 |
| `src/ctcg/coverage/__init__.py` | package | 4 |
| `src/ctcg/coverage/ability_coverage.py` | 4-state auditor + fail mode (R23/R24) | 4 |
| `data/coverage/ability_spec.json` | declarative per-ability spec: required behaviours + behavioural-test ids (R23) | 4 |
| `src/ctcg/runs/__init__.py` | package | 5 |
| `src/ctcg/runs/record.py` | `RunRecord` (R28) | 5 |
| `data/policy/synthetic_policy.json` | synthetic dated policy (test data) | 3 |
| `data/policy/supplied_policy.json` | §3.2 supplied baseline (real, dated) | 3 |
| `data/rulesets/ruleset_versions.json` | synthetic ruleset-version records (mechanism) + one clearly-labelled record for the *current* ruleset, content-identified from `docs/RULES_SPEC.md` (no invented official version ID) | 2 |
| `data/eddie_expectations.json` | documented authoritative per-card `eddie_symbol`/`sell_tag` expectations (empty until a source provides them; synthetic test expectations kept separate) (R5) | 1 |
| `tests/test_eddie.py` | R1–R6 (incl. constructed-card full matrix + real-CSV existing combos) | 1 |
| `tests/test_versioning.py` | R7–R10 | 2 |
| `tests/test_legality.py` | R11–R22 (incl. date/historical) | 3 |
| `tests/test_ncmw.py` | R14–R17, R20 | 3 |
| `tests/test_ability_coverage.py` | R23–R27 | 4 |
| `tests/test_run_record.py` | R28–R29 | 5 |

**MODIFY (existing files — minimal, targeted):**
| File | Change | Stage |
|---|---|---|
| `src/ctcg/cards/models.py` | +`eddie_symbol`; identity/printing/set + text fields; `can_pay_while_face_up/down` (R1/R3/R7/R8) | 1,2 |
| `src/ctcg/cards/loader.py` | load `eddie_symbol` (R1); load/derive `set_id` if a source exists (R7); keep `current_*` → text split (R8) | 1,2 |
| `src/ctcg/cards/validate.py` | `eddie_symbol` well-formedness (error) + divergence warnings **only** against documented per-card expectations, never type assumptions (R5) | 1 |
| `src/ctcg/engine/game.py` | non-Legend `eddie_symbol` payable path (R4); fail-loud ability dispatch + execution gate by context (R24, F14); fix/complete the **shared Go Solo / Blocker keyword mechanics** where the CR semantics are not fully met (R25, F15) — no card-specific handler for V/Goro without a proven documented CR gap; complete Deadman Transmitter / Mantis Blades (R26) | 1,4 |
| `src/ctcg/engine/abilities_legends.py` | card-specific entries for `V - Corporate Exile` / `Goro - Hands Unclean` **only if** a proven, documented CR gap makes the shared keyword mechanics insufficient (R25, F15); default expectation is shared-mechanic fix only (no bespoke handler) | 4 |
| `src/ctcg/cards/deckgen.py` | `legal_pool`/`random_deck` gain the ban/copy-limit filter driven by the **explicit legal context** (F13) — **no default that bypasses legality in a tournament path**; structural-only is an explicit, labelled test/legacy context; GA coverage incl. Legend selection via the policy-scoped `CardDB` (F12) — **`genome.py` stays byte-identical** (R15) | 3 |
| `src/ctcg/cards/deck.py` | legality-aware `validate_deck` (bans/copy limits via `legality/service`, **context-aware** — structural-only vs tournament, F13); rejection classification (R15/R20); sideboard legality | 3 |
| `src/ctcg/cards/deckio.py` | legality gate at **import** (`deck_from_dict`/`load_decks`: context, validate against policy, typed errors, no silent repair); **export** distinguishes the labelled casual/historical artifact (`deck_to_dict`/`save_decks`, permitted) from **tournament-submission** export (legality gate + context + run-record stamp R28) — never conflated (R15, F12) | 3,5 |
| `src/ctcg/sim/match.py` | legality-aware pool (policy-scoped `CardDB`, F12) + legal context (F13) + `run_context` parameter threaded to `Game`/agents + run-record stamp (R15/R28) | 3,5 |
| `src/ctcg/optim/optimiser.py` | `Config.run_context` (default resolves current in-repo rules spec + CSVs + supplied policy) + explicit legality context (tournament with missing policy raises a **typed error**, never silently structural-only, F13) + legality-aware search (policy-scoped `CardDB`, F12; no silent fallback) + run-record stamp (R15/R28) | 3,5 |
| `src/ctcg/agents/common.py` | (verify `sellable` feature still correct after R3) | 1 |
| `src/ctcg/ui/server.py` | expose `eddie_symbol` + legality status | 3 |

**NOT TOUCHED (explicit guards):**
- `data/*.csv` (Legend/Unit/Gear/Program) — read-only; never rewritten (Brief §2.2, R8/R9).
- `data/decks/bob-champion.json` — untracked; stays byte-identical and untracked.
- `src/ctcg/optim/genome.py` — out of 1C scope; must remain byte-identical (regression guard).
- `milestone_1c_plan_v59.md`, `milestone_1c_plan_v58.md`, and all 1C evidence under
  `C:\Users\spenc\AppData\Local\Temp\opencode\cyberpunk_tcg_1c_*` — preserved; not modified.
- `tests/test_optim.py` — **existing** cases preserved (may be imported/extended, never broken).

---

## 6. Test and regression strategy

**Strategy.** (a) **Existing tests are a non-negotiable green gate** at the end of every stage —
measured against the Stage-0 **dual baseline** (the 1C optimiser suite **and** the complete
repository test suite, each as collected/passed/failed/skipped), not a remembered count (F16).
(b) **Synthetic-first** legality:
all NCMW/legality/errata machinery is proven on `synthetic_policy.json` (clearly labelled), with
the §3.2 `supplied_policy.json` as the single real baseline record. (c) **Edge cases over happy
paths** (Brief §16). (d) **Positive + negative** pairs for every mechanic. (e) **Corrected
validation is recorded separately** from the preserved 1C result.

**Stage 1 — `tests/test_eddie.py` (R1–R6):** load of `eddie_symbol`; **constructed-card matrix
covering every `eddie_symbol` × `sell_tag` × card-type combination — including `eddie_symbol=False,
sell_tag=True`, which the real CSV never contains, so these must come from constructed cards**
(R6); **separately**, real-CSV tests asserting only the combinations that actually exist (e.g.
`MT0D12 Flathead` Unit, `TRUE,TRUE`); face-down Legend always spendable; face-up Legend spendable
iff `eddie_symbol`; Gear/Program/Unit with `eddie_symbol` spendable; selling unaffected by
`eddie_symbol`; resource refresh; **divergence warning fires only against a documented
authoritative per-card expectation (synthetic expectation fixture) and never on a type-based
assumption — never an error** (R5); regression: existing payment tests still pass.

**Stage 2 — `tests/test_versioning.py` (R7–R10):** identity ≠ printing ≠ set; **original text is
reported as unknown (`None`) where no authoritative source provides it, and as the true original
where one does — never a copy of the current text presented as the original** (R8); `rules_text`
(current effective) always present; **`printed_text=None` never means "no effective text"** — the
effective-text baseline is the current effective text, with an applicable functional erratum
overriding it for the selected ruleset/date; an erratum is **not** evidence of original printed
text (R8/F9); **a functional erratum that changes an ability's text changes its required
behaviours** — the coverage spec is evaluated against the effective text in force and a required
behaviour with no valid implementation fails explicitly, never silently using a name-matched
(e.g. pre-erratum) implementation (R9/F10); **derived `printing_key` is labelled as derived (or
`synthetic` in tests), never presented as an authoritative printing identity** (R7/F11);
`effective_text()` for current/previous/announced-future (future not applied early); functional
erratum changes behaviour without CSV rewrite; clarification ≠ ban.

**Stage 3 — `tests/test_legality.py` + `tests/test_ncmw.py` (R11–R22):**
- banned card **mechanically functional** but **rejected in the sanctioned format** (R27);
- same card **usable in casual/historical** play (R20/R27);
- **future ban not applied before its effective date**; **effective ban does not erase historical
  legality** (R22);
- **copy restriction enforced** without treating the card as banned (R15);
- **enforced at every verified chokepoint** (R15, F12), synthetic policy: banned card / over-copy
  deck is excluded from the GA via the **policy-scoped `CardDB`** — covering `deckgen.legal_pool`,
  `deckgen.random_deck`, `genome.repair` refill, **and the `genome.mutate` Legend op
  (`genome.py:108`) that bypasses `legal_pool`** — rejected by `deck.validate_deck` in the
  tournament context, rejected by `deckio` **import** with a typed error (**not** silently
  repaired), **tournament-submission export** rejected while the **labelled casual/historical
  artifact export** is permitted (never conflated), and rejected by `sim.match.play_match` in the
  tournament context while remaining usable in casual;
- **explicit legal contexts** (F13): a tournament context with a missing policy raises a **typed
  error** (never silently degrades to structural-only); casual-unrestricted permits all cards and
  reports legality; structural-only works for the legacy structural tests and its results are
  **labelled structural-only**, never presented as tournament-legal; **no tournament code path
  defaults to RAM-only** (F13);
- **Heat 1–3** (accept a 1/2/3, reject 0 and 4 — guards against the 0–5 misreading, R14);
- Heat history + rationale + source preserved; no invented rationale (R14);
- review-status vs. confirmed-change distinction (R14/R16);
- mid-set / main-set / emergency (≥2-week notice) update records (R16);
- format-specific application (R17); **rotation present but not applied** (R19);
- errata-independence of legality (R18); §3.2 baseline (Alpha a029/a030/a031 legal; test prints /
  `N` illegal; textless-version rule) represented as a real dated record (R21).

**Stage 4 — `tests/test_ability_coverage.py` (R23–R27):** the declarative spec is present per
ability (required behaviours + their behavioural tests); the report distinguishes
`unregistered` / `stub` / `incomplete` / `behaviourally-verified`; **a registered stub is
reported as stub, not verified**; an ability reaches `behaviourally-verified` **only when every
declared required behaviour passes its behavioural test** (membership/self-claim never suffices);
invoking an unimplemented ability **raises a typed error** (no silent no-op); **execution gate
(F14)**: competitive/tournament evaluation with a relevant ability in `unregistered`/`stub`/
`incomplete` state is **blocked (typed error) or classified unsupported/incomplete — never
silently scored**, while casual/test execution proceeds and **discloses** card + state in its
run record; `V - Corporate Exile` and `Goro - Hands Unclean` reach `behaviourally-verified` via
their **keyword semantics** (Go Solo; Goro also Blocker) verified in a real simulated game
**against the *shared* Go Solo/Blocker mechanics** (fixed/completed where they fall short) —
**no card-specific handler added without a proven, documented CR gap** (R23/R25, F15); `Deadman
Transmitter`/`Mantis Blades` either complete or explicitly `incomplete`; Stage-0 "before" report
vs. Stage-4 "after" diff shows the two Legends flip to `behaviourally-verified` (or `incomplete`,
honestly).

**Stage 5 — `tests/test_run_record.py` (R28–R29):** run record carries **every** R28 component
(ruleset identity + content-derived identifier, card-text version, legality-policy identity +
dates, format, evaluation date, seed, config, results), and — wherever the execution gate (F14)
fired — the **legal context** (tournament / casual-unrestricted / structural-only) plus the blocked or
disclosed ability states (card + state); **the context is proven to flow**
Optimiser → `evaluate_task` → `play_match` → `Game`/agent → record (a test calls `play_match`
with a `RunContext` and asserts the stamp lands in `MatchResult`/records, and a test runs the
`Optimiser` and asserts its records carry the resolved context); **no invented version IDs**
(every version field in a record resolves to a real file/hash/date — a fabricated version string
fails the record's validation); same config+seed+versioned-inputs ⇒ reproducible; a run under a
different ruleset/text/legality version is **not silently compared** as if identical (mismatch
rejected).

**Regression (F16):** at Stage 6 the **entire** existing + new suite is green together, compared
against **both** Stage-0 baselines (the 1C optimiser suite **and** the complete repository test
suite, each as collected/passed/failed/skipped) — not a remembered count; `genome.py`
byte-identical check; `bob-champion.json` byte-identical check.

**Recorded separately (1C preservation):** the corrected 1C-scenario validation (e.g. re-running
the mandatory-Legend scenario now that `V - Corporate Exile` is implemented) is written to a
**separate** corrected-validation artifact and report. It is **never** used to modify the 1C
acceptance record (106 passed / 1 skipped / 107) or its preserved evidence.

---

## 7. Provenance and Git procedures

- **Pre-change identity (before any Stage 1 edit):** either (a) a qualifying Git commit + clean
  working tree whose committed blobs match recorded digests, or (b) a verified snapshot directory
  **outside** the working tree (named files + `snapshot_manifest.json`). This is content identity
  and integrity, **not chronology**; the route must be established **before implementation
  begins**. Recorded as `provenance_method` in the Stage-0 capture.
- **Per-stage commit discipline:** one logical commit per stage (Stage 1…Stage 6), each with a
  message naming the stage and the R-ids it satisfies; no cross-stage entanglement; no
  force-operations; no staging/committing of `data/decks/bob-champion.json`.
- **Provenance of the corrected V/Goro validation:** recorded in its own commit/artifact,
  clearly separated from the 1C acceptance record.
- **Re-verification:** at Stage 6, re-verify that the Stage-0 captured digests still match the
  preserved pre-change blobs for the files listed as **NOT TOUCHED**, and that `genome.py` and
  `bob-champion.json` are byte-identical to their Stage-0 digests.
- **`PYTHONHASHSEED`** pinning for any cross-process determinism test is set in the child's `env`
  before start (mirrors the 1C discipline); the value is recorded in the run record (R28).
- **No destructive ops** (no `git push --force`, no history rewrite) without explicit user
  confirmation.

---

## 8. Per-stage acceptance criteria

**Cross-stage principle (F6).** Every stage distinguishes three separate states and reports each
honestly: **(1) architecture-implemented** (the mechanism is built and proven, on synthetic data
where real data does not exist), **(2) authoritative-data-available** (real source data exists and
is recorded with its R30 source), and **(3) historical-records-complete** (real historical
transitions/records exist). Where state (2) or (3) is unavailable, the stage report states
"state (2)=absent" / "state (3)=not claimed" explicitly — the stage is **not** failed for the
missing data, and the data is **never** faked to claim it. U1 and U2 are the standing instances
of this principle.

- **Stage 0 (PASS if):** **both** actual baselines recorded (F16): the 1C optimiser suite
  (`tests/test_optim.py`, + `baseline_harness.py` behaviour) **and** the complete repository test
  suite — each as collected/passed/failed/skipped (no assumed count; 107 is context only);
  pre-change identity established; `bob-champion.json` confirmed untracked + byte-identical;
  "before" ability-coverage report produced naming the two unimplemented Legends and the two
  stubs; the existing `unimplemented_plays` counter behaviour recorded as historical baseline
  evidence (increments only via `on_play` on non-empty `rules_text`; fires for VCE/Goro **and**
  for fully implemented cards; never read by current code or tests; misses Program plays and
  other dispatch routes) — explicitly **not** a valid no-op detector and **not** a
  competitive-evaluation gate (§4 Stage 0).
- **Stage 1 (PASS if):** all R1–R6 tests green **and** the full existing suite (Stage-0 baseline)
  still green; **constructed** cards demonstrate `eddie_symbol=True, sell_tag=False`
  (payable-not-sellable) and the inverse `sell_tag=True, eddie_symbol=False`
  (sellable-not-face-up-payable) for each card type — the inverse is impossible from the real CSV
  and must be constructed (R6); no existing payment behaviour regressed.
- **Stage 2 (PASS if):** all R7–R10 tests green + existing suite green; announced-future rule is
  preview-only and never applied early; errata does not rewrite the CSV; `effective_text()` is
  date+ruleset-correct; **original printed text is reported as unknown where no authoritative
  source provides it (never a copy of the current text presented as the original)** (R8);
  **`printed_text=None` never means "no effective text"** — the effective-text baseline is the
  current effective text, an applicable functional erratum overriding it for the selected
  ruleset/date, and an erratum is **not** evidence of original printed text (R8/F9); a functional
  erratum that changes an ability's text changes its required behaviours, and a required behaviour
  with no valid implementation fails explicitly (R9/F10); any derived `printing_key` is labelled
  as derived (or `synthetic` in tests), never presented as an authoritative printing identity
  (R7/F11).
- **Stage 3 (PASS if):** all R11–R22 tests green + existing suite green; a banned card is
  functional in casual, rejected in sanctioned format (including via the GA — **policy-scoped
  `CardDB`**, covering the `genome.mutate` Legend op — and via `deckio` import);
  **tournament-submission export** of an illegal deck is rejected while the **labelled
  casual/historical artifact export** remains permitted (never conflated) (F12); a tournament
  context with a missing policy raises a **typed error** — it never silently degrades to
  structural-only — and no tournament path defaults to RAM-only, while legacy structural tests run
  under the labelled structural-only context (F13); future ban not early; Heat strictly {1,2,3} —
  Heat 0 and 4 rejected (U4 confirmed); §3.2 baseline represented as a real dated record; no
  invented statuses.
- **Stage 4 (PASS if):** all R23–R27 tests green + existing suite green; the declarative
  per-ability spec (required behaviours + behavioural tests) is present; coverage report honestly
  classifies the two Legends as `behaviourally-verified` (or, honestly, `incomplete`); no ability
  is reported verified on registry membership alone; invoking an unimplemented ability raises a
  typed error (no silent no-op); **execution gate honoured (F14)** — competitive evaluation with a
  relevant ability `unregistered`/`stub`/`incomplete` is blocked or classified unsupported, never
  silently scored, while casual/test runs proceed with disclosure; **V/Goro correctness achieved
  via the shared Go Solo / Blocker keyword mechanics** (fixed/completed where short), with
  **no card-specific handler absent a proven, documented CR gap** (R25/F15); **actual-card
  behavioural tests present and green** — the actual database-backed card records exercised
  through the shared keyword mechanics, asserting actual outcomes (VCE: Go Solo readying,
  attack permission, removal-from-game on defeat; Goro-HU: Go Solo plus Blocker via REACT),
  not merely registration/identity/legality/completion, with the original 1C harness Stage-3
  pass **excluded** from behavioural evidence (R25); Stage-0 → Stage-4
  diff shows the expected flip.
- **Stage 5 (PASS if):** all R28–R29 tests green + existing suite green; run record complete —
  **every R28 component present and real (no invented version IDs)**; the context is proven to
  flow Optimiser → match → agent → record; version mismatch is rejected, not silently accepted.
- **Stage 6 (PASS if):** the **entire** existing + new suite is green together, compared against
  **both** Stage-0 baselines (the 1C optimiser suite **and** the complete repository test suite,
  F16 — not a remembered count); `genome.py` and `bob-champion.json` byte-identical to Stage-0
  digests; the end-to-end R27 scenario passes; the corrected V/Goro validation is recorded in a
  **separate** artifact; no requirement in §2 was weakened or dropped.

**Milestone ACCEPTED iff Stages 0–6 all PASS and the acceptance criteria in §8 are met in full,
with zero weakened/missing requirements and zero invented official statuses.**

---

## 9. Failure and stop conditions

- **S1 — Regress existing behaviour.** Any change that breaks a Stage-0 baseline test **stops the
  milestone** at that stage (no "fix later"; the change is reverted).
- **S2 — Weaken a mandatory constraint.** Any silent legality repair/fallback, a tournament
  context that **silently degrades to structural-only / RAM-only** when its policy or context is
  missing (F13 — it must raise a typed error), a weakened copy limit, a lost mandatory-Legend
  constraint, a sideboard of 8+, a Legend sideboarded, or an `eddie_symbol`↔`sell_tag` conflation
  is a **stop** — fix-and-retest, or stop.
- **S3 — Invented policy.** Any attempt to fabricate an official status, ban, Heat, date, or
  erratum is a **stop**; the offending record is removed and the stage re-baselined.
- **S4 — Incomplete ability claimed verified / silently scored.** Any stage that reports a
  stub/incomplete card as `behaviourally-verified` (without every declared required behaviour
  passing its behavioural test) **or lets a competitive/tournament evaluation silently score while
  a relevant ability is `unregistered`/`stub`/`incomplete`** (F14 — it must be blocked with a
  typed error or classified unsupported/incomplete) is a **stop** (violates R23/R24). The honest
  `incomplete` label is the only allowed representation of a not-fully-implemented card.
- **S5 — 1C alteration.** Any modification to the 1C acceptance record, its evidence, or
  `genome.py`/`bob-champion.json` is a **stop** and a hard failure. Corrected V/Goro validation
  must remain a **separate** artifact.
- **S6 — V/Goro not verifiably correct.** If `V - Corporate Exile` or `Goro - Hands Unclean`
  cannot be implemented against their authoritative text with confidence in-scope, **stop** and
  report as an unresolved item (§10) — do not ship a silently-incomplete implementation.
- **S7 — No pre-change identity.** If neither provenance route (Git commit + clean tree, or
  verified outside snapshot) is established before Stage 1, **implementation does not begin**.
- **S8 — Cross-version conflation.** If a Stage 5 run record allows a result under one
  ruleset/text/legality version to be silently compared as another, **stop**.
- **S9 — Brief/plan conflict.** If the Brief and this plan conflict, **stop and correct the plan**
  (Brief is controlling); do not proceed on the weaker interpretation.
- **S10 — Scope creep / data mutation.** Any change touching `data/*.csv`, the 1C plan/evidence,
  or the deferred out-of-scope systems (§1.3) is a **stop**.

---

## 10. Dependencies and unresolved questions

**Dependencies (external / user-supplied; not invented):**
- **D1.** Authoritative basis for `V - Corporate Exile` and `Goro Takemura - Hands Unclean`:
  (a) their card text in `Legend.csv` (keywords `Go Solo` / `Go Solo; Blocker` — both
  keyword-only); (b) the Comprehensive Rules keyword semantics as carried in
  `docs/RULES_SPEC.md` (§7 [4.5]/[11.7]/[11.11] for Go Solo; §8 step 3 [9.x] for Blocker; §9
  [10.x] keyword list); (c) a clarification source for any ambiguity (published Clarifications /
  project-owner confirmations already recorded in `docs/RULES_SPEC.md` notes). Implementation
  (R25) must match (a)+(b); if the text is ambiguous or clearly unimplementable, or the needed
  clarification is unavailable, **S6 applies** (stop and report unresolved).
- **D2.** Authoritative source for any **real** legality/Heat/erratum data beyond the §3.2
  baseline — the plan will not invent it; `supplied_policy.json` is limited to §3.2.
- **D3.** A source for **set identity / expansion** if R7/R19/R21 require distinguishing printings
  (see U1).

**Unresolved questions (must be answered before the affected stage, or the stage stops):**
- **U1 — Printing/set identity (three separate states).** (1) *Architecture-implemented:* the
  R7/R19/R21 mechanisms (set field, rotation-policy support, textless-version rule) are built and
  tested on **synthetic** data. (2) *Authoritative-data-available:* **NOT available** — the CSVs
  carry `image_id`/`image_file` but **no explicit set/expansion column**, and `card_id` is
  `slugify(full_name)` (identity conflated with printing); no authoritative set source is on file
  (D3). (3) *Historical-records-complete:* **not claimed** — the plan never claims complete
  historical set/rotation records. **Question:** is a set/expansion identifier available from an
  authoritative source? If not, real set-dependent behaviour (set rotation application; R21
  textless-version-by-set, e.g. `Rebecca - Having a Moment`) is **absent in state (2) and
  reported honestly as data-unavailable** — the stage is not failed for the missing data, but
  the data is also never faked, and the report must state state (2)=absent explicitly.
- **U2 — Original printed text (three separate states).** (1) *Architecture-implemented:* the
  `printed_text` field, the non-destructive errata mechanism (R9), and `effective_text()` are
  built and tested with synthetic errata. (2) *Authoritative-data-available:* **NOT available** —
  the CSVs carry only `current_rules_text`; no authoritative source provides the original printed
  text, so `printed_text=None` (unknown) is the honest current data state (R8), and no original
  text is fabricated to fill the gap. (3) *Historical-records-complete:* **not claimed.**
  **Question:** is the original printed text available from an authoritative source? If not, the
  milestone passes with state (2)=absent (honestly reported); if yes, it is stored per R8 with
  its R30 source record.
**Resolved / reclassified during planning (F17; listed here for audit, not open):**
- **U3 — Fail-loud vs. determinism / 1C path + V/Goro dispatch (CLOSED by the completed U3
  audit: U3a CONFIRMED, U3b resolved; no longer an open question).** R24 (fail-loud dispatch)
  could interact with simulations that previously ran fine because unimplemented abilities
  silently no-oped; the audit closed both halves.
  - **U3a — no accepted-test dependency on the silent no-op: CONFIRMED.** No accepted test or
    harness check depends on `V - Corporate Exile` / `Goro - Hands Unclean` silently doing
    nothing. Evidence: the VCE/Goro references in `tests/test_optim.py` are mandatory-identity
    fixtures and synthetic-card tests, not ability-behaviour assertions; `tests/test_units.py`
    (L12–21) uses a `keyword_only` allowlist — a coverage classification, not proof of
    behaviour; `tests/baseline_harness.py` Stage 3 verifies constrained dispatch, mandatory
    identity, three distinct Legends and structural legality — it does **not** verify ability
    behaviour, and is stated explicitly **not to be behavioural evidence for either Legend**;
    the shared Go Solo / Blocker tests (`tests/test_engine.py`) use synthetic or other-card
    instances. The Stage-0 baseline and the 1C regression path may include simulations
    involving `V - Corporate Exile` or `Goro - Hands Unclean` in which the missing ability
    behaviour may have affected results; no accepted test or harness acceptance criterion
    depends on the silent no-op, and the corrected V/Goro validation is still recorded
    separately per S5.
  - **U3b — V/Goro dispatch: resolved by audit finding, diagnostics distinguished.** Source
    inspection indicates the relevant card text of both Legends is **intended to be
    handled** by the **shared keyword mechanics**, not by bespoke card-specific ability
    handlers: **Go Solo** — readying on play,
    attack permission this turn, and removal from the game when defeated; **Blocker** — the
    shared REACT/blocking mechanics; plus the shared Go Solo surcharge/discount modifiers. No
    bespoke handler exists or is required (consistent with R25/F15); the Stage-4
    actual-card behavioural tests must establish that these shared mechanics produce the
    required outcomes for both Legends. The diagnostic counter
    `NullEffects.unimplemented_plays` is **not** a valid gate on this question (see §4 Stage 0
    item 4 and R24), and its readings do not support this resolution. **No official
    Comprehensive-Rules validation is claimed as completed by this audit:** the in-repository
    card text was the basis of the audit, and authoritative rules verification remains subject
    to the plan's existing requirements (R25/D1, `docs/RULES_SPEC.md`).
- **U4 — Heat semantics boundary (CONFIRMED — F17; no longer an open question).** Heat is stored
  and validated **strictly as {1,2,3}**; Heat `0` and Heat `4` are **rejected** (R14). No code
  path interprets Heat as a strength score or a return promise. Residual (non-blocking): the
  "review cadence / return expectation" fields are informational — they are **left null** unless
  an authoritative source supplies them (S3/D2 apply if any value is asserted without one).
- **U5 — Legality enforcement context design (RESOLVED in the plan — F12/F13; user approval
  requested, not an open technical question).** The verified call graph shows pool-level
  filtering alone is insufficient: `genome.mutate`'s `legend` op selects **directly from
  `db.legends`** (`genome.py:108`), bypassing `legal_pool`. The design therefore applies the
  policy scope to the **`CardDB` input** every selection path receives (R15/F12), with **three
  explicit typed legal contexts** — tournament (missing policy ⇒ typed error, never silent
  structural-only) / casual-unrestricted / structural-only (labelled, test/legacy only) (F13) —
  and the `deckio` import gate plus the distinguished tournament-submission export (F12).
  `genome.py` remains byte-identical **if and only if** this CardDB-scoped design is sufficient;
  if any stage finds enforcement *requires* a `genome.py` change, that is a **stop-and-report
  conflict** (S5/S9 territory), not a silent edit. Residual: user approval of this context design
  (it replaces the earlier "optional `legal_pool` params defaulting to RAM-only" idea, which F13
  forbids in tournament paths).
- **U6 — Test baseline exactness (RECLASSIFIED — F17; a Stage-0 *measurement operation*, not a
  user decision).** Stage 0 must capture the **actual** baseline — **both** (F16): the 1C
  optimiser suite (`tests/test_optim.py`, plus `baseline_harness.py` behaviour) **and** the
  complete repository test suite, each as collected/passed/failed/skipped — as the "existing
  tests preserved" reference. No historical count (107 is context, not a gate) is assumed; the
  captured numbers *are* the gate, and Stage 6 compares against both baselines.

**Assumptions (state explicitly; each is falsifiable and, if wrong, routes to a stop condition):**
- **A1.** The `eddie_symbol` CSV column is authoritative for the R3 payment model (the Brief's own
  §2.2 mandates this mapping).
- **A2.** `data/policy/synthetic_policy.json` and `data/rulesets/ruleset_versions.json` are test
  fixtures with no claim to represent real policy; the only real record is `supplied_policy.json`
  (§3.2).
- **A3.** `V - Corporate Exile` and `Goro - Hands Unclean` are the only two currently
  unimplemented Legends, and `Deadman Transmitter`/`Mantis Blades` are the known stubs (per Stage
  0 "before" report; the auditor, not this assumption, is authoritative at Stage 4).
- **A4.** The 1C acceptance record and its evidence are immutable (S5).
- **A5.** `genome.py`, the CSVs, and `bob-champion.json` are not part of this milestone's change
  surface (S10).

---

## 11. Verdict (v1)

**NOT IMPLEMENTED. PLAN ONLY — STOPPING HERE FOR APPROVAL.**

This document is a plan. No source, test, card-data, historical-result, or checkpoint file has
been modified. The optimiser has not been run. `data/decks/bob-champion.json` remains untracked
and byte-identical. `genome.py`, the CSVs, and all 1C artifacts are untouched. No readiness is
claimed from planning alone.

**What this plan commits to (if approved):** a staged, independently-verifiable foundation that
makes Eddie/sell-tag correct (R1–R6), establishes versioned ruleset/errata/text with honest
original-vs-effective text and labelled derived identities (R7–R10, F9/F10/F11), adds a versioned
legality + NCMW (1–3 Heat, confirmed U4) system built on synthetic data with the §3.2 real
baseline, explicit typed legal contexts, and the verified chokepoints including a policy-scoped
`CardDB` so `genome.py` stays byte-identical (R11–R22, F12/F13), delivers honest ability coverage
with no-silent-no-op, a context-dependent execution gate, and correct `V - Corporate Exile`
+ `Goro - Hands Unclean` via their shared keyword mechanics (R23–R27, F14/F15), stamps
reproducible runs (R28–R29), and provides source-tracking + the separate-but-connected system
separation that future strategic-knowledge and change-impact systems consume (R30–R31) — measured
against both Stage-0 baselines (F16) and preserving every 1C hard requirement and the 1C
acceptance record (S1–S10).

**Open before implementation (user-side, F17):** U1 (printing/set identity source), U2 (original
printed text availability), and U5 (approval of the CardDB-scoped legality-context design).
**Resolved / reclassified:** U3 is **CLOSED by the completed U3 audit** (U3a CONFIRMED — no
accepted test depends on the silent no-op; U3b — V/Goro dispatch intended to be covered by the
shared keyword mechanics, with Stage-4 behavioural verification of the required outcomes;
see §10), U4 is **CONFIRMED** (Heat strictly {1,2,3}; 0 and 4 rejected), and U6 is a
**Stage-0 measurement operation** (dual-baseline capture, F16), not an open question. None of the open items is a
silent assumption: each gates its stage or routes to a stop condition.

**Next action on approval:** begin Stage 0 (dual-baseline capture — the 1C optimiser suite **and**
the complete repository test suite, F16 — + provenance + "before" coverage report), then Stage 1.
Nothing is implemented until the user gives explicit approval **and** answers U1/U2/U5 (U3 is
closed — see §10);
nothing is staged, committed, or pushed.
