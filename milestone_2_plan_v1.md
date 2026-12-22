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

**Amendment status.** This document (v1) has been amended **in place** after it was written, to
incorporate the final BD-1 (five D5 legality errors incl. `TournamentPolicyMissingError.reason`),
BD-2 (the four-value verification domain and `derived` obligations), BD-3 (context behaviour)
decisions and the resolver-ordering clarification. Amended or added text is tagged inline with
an `**[Amd-N]**` marker (chosen to avoid colliding with the §10 assumption labels A1–A5); the
convention, the full amendment log, and the SHA-256 of the pre-amendment document are recorded
in **§12** (new). No amendment weakens, silently removes, or reinterprets an existing
requirement; unmarked v1 text stands as written. The amendments are plan-only and are **not**
implementation-handoff approval.

---

## 0. Confirmed facts (basis for this plan)

These are verified against the tree at planning start (HEAD `f568da38`, clean except the
untracked `data/decks/bob-champion.json`, which stays untouched):

**[Amd-9 — deck-file reconciliation to the verified current state.]** The tree has since
moved to HEAD `e4c16f0` ("Update README and remove retired champion deck files"), so the
planning-time state above is **stale** with respect to deck files. Verified now:
`data/decks/` is an **empty directory** (zero files); `data/decks/bob-champion.json`
**no longer exists**; the retired champion deck files (`bob3-champion.json`,
`newrun-champion.json`, `opt-champion.json`) were **removed by commit `e4c16f0`**. Every
`bob-champion.json` reference elsewhere in this plan is therefore amended to the current
state (each site carries the **[Amd-9]** marker). **Binding invariant:** under this
milestone **no deck file** is created, restored, modified, staged, or committed;
`data/decks/` remains without deck files; the retired champion deck files **must not be
restored**.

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
  policy) or the operation raises a **typed error** / reports a specific issue. (In the
  legality/policy context, the applicable typed errors are the **D5 set named in R22a**;
  applying an unverified policy in the tournament context is **not** a sixth error type — it is
  governed by the context rules of R22b **[Amd-1]**.)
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
  categories**. A status change is a **historical event**, never a silent overwrite. A status
  value outside this exact six-value domain is rejected with `LegalityStatusError` (R22a)
  **[Amd-1]**.
- **R14.** **NCMW 1–3 Heat** (the user-corrected range — **not 0–5**): store current Heat, every
  historical Heat change, rationale + source per change, review dates/outcomes where published,
  distinguish an announced review expectation from a confirmed legality change, and never present
  a return as guaranteed. Heat is a confidence/review indicator, **not** a card-strength score.
  A Heat value outside {1,2,3} (e.g. `0` or `4`) is rejected with `HeatOutOfRangeError` (R22a)
  **[Amd-1]**.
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
  policy/context is missing, or for which no applicable **verified** record exists after the
  R22b resolver ordering, raises `TournamentPolicyMissingError` carrying the machine-readable
  `reason` — `NO_APPLICABLE_RECORD` or `NO_VERIFIED_RECORD` (R22a) — it never silently degrades
  to structural-only), **casual-unrestricted** (all cards allowed; legality reported, not
  enforced; **does not fail merely because tournament policy is absent** — cards are allowed and
  the policy's verification status is disclosed **[Amd-3]**),
  and **structural-only** (RAM/size/copy checks; **test/legacy use only**; it is **independent of
  tournament policy**, performs structural checks only, and its results are labelled
  structural-only and **never presented as tournament-legal**). Existing structural
  tests keep working via the structural-only context, explicitly. These three context behaviours
  apply **consistently across all six enforcement surfaces** — (1) pool construction
  (`deckgen.legal_pool`/`random_deck`), (2) GA mutation/crossover/repair (incl. the `genome.mutate`
  Legend op), (3) `deck.validate_deck`, (4) `deckio` **import**, (5) the
  **tournament-submission** export, and (6) simulation (`sim.match.play_match`/
  `optim.optimiser.evaluate_task`) — as enumerated in R15/F12, §4 Stage 3 and §6 (the plan's
  surfaces underlying the **10-point bypass-matrix** invariant; §0 GA call graph) **[Amd-4]**. **No legality bypass via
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
- **R22a. D5 legality error set (exactly five — no sixth type)** **[Amd-1].** The legality
  subsystem raises **exactly five** D5 legality errors, each a subclass of the existing
  `VersioningError` in the **existing** `src/ctcg/versioning/errors.py` (a **MODIFY** of that
  Stage-2 file — no new `legality/` error package is created):
  - **`PolicyConflictError`** — **contradictory applicable policy rulings** (a cross-record
    condition), raised per the R22b ordering, even if one or more of the conflicting records is
    itself `unverified`, `derived`, or `conflicting`;
  - **`TournamentPolicyMissingError`** — tournament context after the R22b ordering, when no
    applicable **verified** record exists; carries a **machine-readable `reason`** (a typed
    discriminator, not just message text): **`NO_APPLICABLE_RECORD`** (no applicable policy
    record exists for the requested identity/printing, format and date) or
    **`NO_VERIFIED_RECORD`** (applicable records exist, but none is verified);
  - **`LegalityStatusError`** — a legality status value outside the exact six-value R13 domain;
  - **`HeatOutOfRangeError`** — an NCMW Heat value outside {1,2,3} (R14);
  - **`PolicyEntryError`** — a policy **entry-field** validation failure (an entry's fields are
    malformed/invalid: missing required field, ill-formed identity/status/copy-limit/date, or a
    `SourceRecord` failing the R30/§3.2 source rules).
  Applying an **unverified** policy is **not** a separate sixth error type: in the tournament
  context it is subsumed by `TournamentPolicyMissingError` (reason `NO_VERIFIED_RECORD`), and in
  the non-authoritative contexts it is governed by the labelled-provisional rules of R22b.
- **R22b. Policy resolver ordering (binding, ordered)** **[Amd-2].** Resolving the legality ruling
  for a requested identity/printing, format and date follows this **exact order**:
  1. **Identify all applicable policy records** for the requested identity/printing, format and
     date (effective-date window per R22; format per R17).
  2. **Detect contradictory applicable policy rulings *before* filtering by verification
     status.** Contradictory applicable rulings **must** raise `PolicyConflictError` (R22a),
     **even if one or more** of the records is `unverified`, `derived`, or `conflicting` —
     an applicable **verified** record that contradicts an applicable unverified/derived/
     conflicting record is still a conflict.
  3. A `SourceRecord` whose **own** verification status is `conflicting` must be **explicitly
     surfaced** as such and **never treated as verified** (a per-record status, distinct from a
     cross-record conflict — see step 5).
  4. **Only after contradiction detection** does the resolver determine whether an applicable
     **verified** record exists.
  5. If none exists: in the **tournament** context, raise `TournamentPolicyMissingError` with
     the **correct** reason (step 1 found no records → `NO_APPLICABLE_RECORD`; records exist but
     none verified → `NO_VERIFIED_RECORD`). In the **casual-unrestricted** and
     **structural-only** contexts the resolver may return **explicitly labelled provisional
     results** where permitted (e.g. `derived`- or `unverified`-sourced rulings are allowed
     **only** with their actual verification status disclosed — R22c; `structural-only` remains
     independent of policy entirely).
  6. **Conflation guard:** a `SourceRecord`'s own `conflicting` status (a per-record metadata
     state) is **not** the same as a cross-record `PolicyConflictError` (a contradictory-rulings
     condition). Both are surfaced explicitly; **neither is silently ignored**, and neither is
     treated as verified.
- **R22c. `derived` verification-status obligations** **[Amd-3].** The four-value
  `verification_status` domain (`verified`, `unverified`, `derived`, `conflicting` — R30/§3.2)
  is preserved exactly. `derived` is a **first-class** status with these binding obligations:
  - `derived` records are eligible **only** for **explicitly labelled provisional results** in
    the **casual-unrestricted** and **structural-only** contexts — **never** for authoritative
    tournament results, and **never applied in the tournament context**;
  - every use of a `derived` record **discloses its actual status** (`derived`) in the
    result/report/run record — it is **never** represented as `verified` or as an authoritative
    ruling, and is **never promoted** to verified by use, time, or context;
  - a `derived` record's `derived_from` is **required and non-empty**, and is **preserved** in
    the record and in any disclosure/provenance chain (consistent with §3.2:
    `derived_from` non-empty **iff** status is `derived`);
  - the per-record `conflicting` status is governed by R22b step 3/6 (surfaced, never treated
    as verified, never conflated with a cross-record `PolicyConflictError`).
- **R22d. Deck-rejection carrier — a distinct typed *result*, separate from the D5 policy-error
  set** **[Amd-10].** Deck/card rejection is a **returned result value**, not a raised policy
  error. A **new distinct type `DeckRejection`** (a plain dataclass in the new
  `src/ctcg/legality` package) is the **only** carrier for banned / restricted / invalid-card /
  structural rejections, with this exact field set:
  - `category` — exactly one of the five R20 classifications
    (`MECHANICALLY_INVALID | STRUCTURALLY_INVALID | TOURNAMENT_ILLEGAL | FORMAT_INCOMPATIBLE |
    LEGAL_BUT_WEAK`);
  - `reason_code` — a machine-readable code from the closed set {`UNKNOWN_CARD`, `BANNED_CARD`,
    `NOT_YET_LEGAL`, `COPY_LIMIT_EXCEEDED`, `FORMAT_INCOMPATIBLE`, `SIZE_VIOLATION`,
    `LEGEND_COUNT_VIOLATION`, `RAM_VIOLATION`} **[Amd-16]**;
  - `offending_cards` — the specific cards, each as `(card_name, printing_or_None, reason_code)`;
  - `context`, `format`, `as_of_date` — the request coordinates the rejection was evaluated under;
  - `policy_record_ids` — the applicable policy record(s) the ruling was drawn from (provenance;
    empty when the rejection is purely structural).
  **Boundary vs. the D5 set (binding):** `DeckRejection` is a **data object, not an exception**,
  and is **not** a sixth D5 error type — the R22a "exactly five / no sixth" invariant applies to
  **raised error types only** and remains intact. Testable: (a) a banned card in the tournament
  context yields `category=TOURNAMENT_ILLEGAL`, `reason_code=BANNED_CARD`, the card in
  `offending_cards`; (b) an over-copy restriction yields `COPY_LIMIT_EXCEEDED` and the card is
  **not** listed as `BANNED_CARD`; (c) a card absent from the `CardDB` yields `UNKNOWN_CARD` in
  **every** context; (d) a card ruled `not-yet-legal` (R13) in the tournament context yields
  `reason_code=NOT_YET_LEGAL` (distinct from `BANNED_CARD`), the card in `offending_cards`
  **[Amd-16]**; (e) an instance check proves `DeckRejection` is **not** a subclass of any
  D5 error, and the raised-D5-error set still contains exactly the five R22a names.
- **R22e. `PolicyEntryError` scope — the R12 entry-field failures it covers, and the exclusions**
  **[Amd-11].** `PolicyEntryError` (R22a) is raised for a policy **entry's field-level**
  validation failures. Over the R12 field list, it covers exactly:
  - **canonical identity** — missing or ill-formed;
  - **printing/set identifiers** — ill-formed (a record claiming printing-specific applicability
    without a well-formed printing/set identifier);
  - **status** — the **field is missing** (a status *value* outside the six-value R13 domain is
    **`LegalityStatusError`, not `PolicyEntryError`**);
  - **affected formats** — empty, or containing an ill-formed format token;
  - **announcement date / effective date** — ill-formed dates; effective date required for
    applicability (missing → `PolicyEntryError`); ordering violation (effective earlier than
    announcement);
  - **superseded/removed date** — ill-formed, or earlier than the entry's effective date;
  - **source & reference** — missing/empty for a non-synthetic record, or a `SourceRecord` that
    fails the R30/§3.2 source rules (e.g. `derived_from` missing while status is `derived`, or
    non-empty while status is not `derived`);
  - **applicable copy limit** — non-integer, or non-positive where a limit is asserted;
  - **review status** — ill-formed value;
  - **related errata** — ill-formed reference;
  - **historical status transitions** — missing/ill-formed transition dates or out-of-order dates,
    or a transition structure missing required fields (a transition *status value* outside the
    R13 six-value domain is **`LegalityStatusError`**, not `PolicyEntryError`).
  **Exclusions (binding):** `HeatOutOfRangeError` (Heat outside {1,2,3}), `LegalityStatusError`
  (status value domain), `PolicyConflictError` (cross-record contradiction) and
  `TournamentPolicyMissingError` (resolution-time absence) are **never** raised as
  `PolicyEntryError`. Testable: one assertion per failure class naming the exact expected type —
  e.g. ill-formed effective date → `PolicyEntryError`; status `"legendary"` →
  `LegalityStatusError`; Heat 0 → `HeatOutOfRangeError`; missing status field →
  `PolicyEntryError`; `derived` record with empty `derived_from` → `PolicyEntryError`.
- **R22f. Same-ruling records — non-ruling metadata differences do NOT conflict** **[Amd-12, Amd-15].**
  A `PolicyConflictError` is defined **strictly over the ruling**: two applicable records for the
  same (identity|printing, format, date window) conflict **iff** they disagree on the asserted
  **status and/or copy limit**. Records asserting the **same ruling** (same status, same copy
  limit) that differ **only in non-ruling metadata** — different rationale, different
  source & reference, different announcement dates, different review status, different historical
  transition lists — create **no** `PolicyConflictError`. The resolver then applies R22b step 4
  (select an applicable **verified** record); when several such records exist it selects
  **exactly one representative record** by this **deterministic precedence** **[Amd-15]**:
  1. **latest applicable `effective_date`**;
  2. on tie, **latest `announced_on` date**;
  3. on further tie, **stable canonical `record_id` ordering — lexicographically ascending** —
     as the final tie-breaker.
  The selection **must be independent** of JSON declaration order, file ordering, dictionary
  iteration order, and platform. **All applicable records and their provenance are preserved** —
  no record is merged or silently discarded and no conflicting source information is lost; the
  selected record is the **representative resolution** (named in the R22g `provenance`), and the
  other applicable same-ruling records remain **traceable**. **Contradictory rulings retain the
  existing R22b behaviour**: the contradiction is detected **before** verification-status
  filtering and `PolicyConflictError` is raised (unchanged). Testable: (a) two applicable
  records, same status + copy limit, different rationale and source → resolution **succeeds**
  (no `PolicyConflictError`) and yields that ruling; (b) same identity, one `legal` and one
  `banned` → `PolicyConflictError`; (c) same status but copy limit 1 vs 2 →
  `PolicyConflictError` (copy limit **is** ruling content); (d) two applicable same-ruling
  records with **equal** `effective_date` and **equal** `announced_on` → the record with the
  lexicographically smaller `record_id` is the selected representative; (e) a fixture set of
  applicable same-ruling records with equal dates, its declaration order **reversed**, produces
  **exactly the same** selected resolution (selection is order-independent); (f) contradictory
  rulings → `PolicyConflictError` **regardless of the records' verification status**
  (unverified/derived/conflicting records conflict just as verified ones do). This
  **preserves** the R22b contradiction definition; nothing in R22b step 2 is re-interpreted.
- **R22g. Provisional disclosure — one consistent result structure, never represented as
  verified** **[Amd-13].** The resolver returns **one** result type `LegalityResolution`
  (dataclass) for **both** authoritative and provisional results, with this exact field set:
  - `status` (six-value R13 domain) and `copy_limit` (nullable int) — the ruling;
  - `verification_status` — the chosen record's four-value R30 status
    (`verified`/`unverified`/`derived`/`conflicting`);
  - `provenance` — the chosen record's ID(s) + its source & reference;
  - `derived_from` — the derivation chain, **non-empty iff** `verification_status == derived`
    (R22c preserved), else empty;
  - `context`, `format`, `as_of_date`;
  - `authoritative: bool` — **True iff** `context == tournament` **and**
    `verification_status == verified`; otherwise **False**.
  **Binding invariants (each testable):** (1) any `LegalityResolution` with
  `verification_status != verified` has `authoritative == False` and is labelled provisional in
  **every** user-facing output (run record, UI, export) — no code path may serialise a
  resolution with `verification_status` omitted, elided, or rewritten to `verified`;
  (2) `derived_from` non-empty **iff** status is `derived`; (3) the tournament context **never
  returns** a non-verified resolution — per R22b step 5 it raises
  `TournamentPolicyMissingError` instead — so every `LegalityResolution` with
  `context == tournament` necessarily has `verification_status == verified`; (4) a
  `verification_status == conflicting` record is never the `provenance` of an
  `authoritative == True` resolution.
- **R22h. Import boundary — where `TournamentPolicyMissingError` originates and how it
  propagates through deck import without silent conversion** **[Amd-14].**
  - **Origin:** raised **only** by the R22b step-5 resolver path (the `LegalityService`
    resolution) in the **tournament** context; it is the **sole** origin of that error type.
  - **Propagates unchanged through the import boundary:** when a deck is imported via the
    `deckio` import boundary (`load_decks`/`deck_from_dict`) in the **tournament** context and
    resolution fails, `TournamentPolicyMissingError` is **propagated unchanged (same type, same
    `reason`)** to the caller. The import gate **must not** catch and convert it into a
    `STRUCTURALLY_INVALID` structural rejection, into a `DeckRejection` (R22d), or into any
    repair/continue path — a **policy-level absence is not a structural deck defect**, and silent
    conversion would disguise a missing policy as a deck problem.
  - **Non-tournament import proceeds:** in **casual-unrestricted** and **structural-only**
    contexts no applicable verified record is **required**; import proceeds, structural checks
    apply (structural failures yield a `DeckRejection` per R22d), and the result is labelled with
    its context and the policy's verification status (R22g) — never presented as
    tournament-legal.
  Testable: (a) tournament-context import with missing policy → `TournamentPolicyMissingError`
  with the correct `reason` is **raised**, and is neither a `DeckRejection` nor
  `STRUCTURALLY_INVALID`; (b) the **same deck** imported in casual-unrestricted succeeds and is
  labelled casual with verification status disclosed; (c) a structural violation in
  casual-unrestricted yields a `DeckRejection` with `category=STRUCTURALLY_INVALID` (proving the
  two failure channels are distinct).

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
  carries real, published source dates (Oct 28 2026, synced Nov 10 2026). **[Amd-5 — correction of
  v1's `verified=true` claim:]** the supplied policy's `SourceRecord` has
  `verification_status =` **`unverified`** — it is based **only on the supplied Brief (§3.2)**,
  cites **no invented source URL** (its reference is the in-repo Brief document
  `docs/reference/CYBERPUNK_TCG_OPTIMIZER_COMPLETE_PROJECT_BRIEF.md`, §3.2; no external
  `source_url` is asserted), and contains **no `derived` records**. It is presented as
  unconfirmed/unverified (per R30's unverified-update rule) and, in the tournament context, it
  therefore does **not** satisfy the "applicable verified record" test of R22b — that is the
  expected, honest behaviour, not a defect to be hidden.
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
  silently alter authoritative legality (R30, Brief §12.6). **[Amd-3:]** `derived` is a
  first-class member of this domain — its full obligations (labelled-provisional eligibility in
  casual-unrestricted/structural-only only, never tournament; status disclosure; required
  non-empty `derived_from`, preserved; never promoted or represented as verified) are R22c; the
  per-record `conflicting` status is distinct from the cross-record `PolicyConflictError`, and
  both must be surfaced (R22b steps 3 and 6).

### 3.3 NCMW model — `src/ctcg/legality/ncmw.py` (new)
- `NcmwEntry` = identity, current_heat ∈ {1,2,3} (**not 0–5**, R14), status (legal/banned/
  restricted), copy_limit, formats, announcement_date, effective_date, review_status,
  review_dates, review_outcomes, return_expectation (informational, never a guarantee),
  publisher_rationale (nullable — **never invented**; if absent, the optimizer's own analysis is
  stored under a distinct `optimizer_assessment` field, clearly labelled, Brief §3.3), and
  `heat_history` (list of dated changes). Heat is stored as confidence metadata only.
- Distinguishes an **announced review expectation** from a **confirmed legality change** (R14).

### 3.4 Legality service — `src/ctcg/legality/service.py` (new)
- **Legal context (typed, F13)** **[Amd-1/Amd-4]**: `LegalityContext` ∈ **tournament** (requires an
  explicit legality policy + format + as-of date; a tournament workflow whose policy/context is
  missing — or for which the **R22b resolver ordering** finds no applicable **verified** record —
  raises **`TournamentPolicyMissingError`** with `reason` `NO_APPLICABLE_RECORD` or
  `NO_VERIFIED_RECORD` (R22a) — it **never** silently degrades to structural-only) |
  **casual-unrestricted** (all cards allowed; legality reported, not enforced; **does not fail
  merely because tournament policy is absent** — the policy's verification status is disclosed) |
  **structural-only** (RAM/size/copy checks; **test/legacy use only**; **independent of
  tournament policy**; its results are labelled structural-only and **never presented as
  tournament-legal**). **No parameter in a tournament code path may default to "RAM-only"** (F13).
- **Resolver** (R22b **[Amd-2]**) implements the exact order: (1) identify all applicable records
  for the requested identity/printing, format and date; (2) detect contradictory applicable
  rulings **before** verification-status filtering → `PolicyConflictError` (R22a), even if one or
  more of the records is `unverified`/`derived`/`conflicting`; (3) surface any per-record
  `conflicting` status, never treating it as verified; (4) only then select an applicable
  **verified** record; (5) else `TournamentPolicyMissingError` (tournament) or a **labelled
  provisional** result (casual-unrestricted/structural-only, per R22c for `derived`);
  **success returns a `LegalityResolution`** (R22g **[Amd-13]**) — ruling + `verification_status`
  + `provenance` + `derived_from` + `authoritative` — and a non-verified ruling is always
  `authoritative == False`, never represented as verified.
- `LegalityService(context, policy, ruleset, as_of_date, format)` →
  - `is_legal(identity|printing, format) -> LegalityResolution` — the R22g structure: ruling
    (`status`/`copy_limit`) + `verification_status` + `provenance` + `derived_from` +
    `authoritative`; a non-verified resolution is always `authoritative == False` (R22g);
  - `max_copies(identity, format) -> int` (R15)
  - `classify_rejection(deck_or_card) -> DeckRejection | None` — `None` when accepted; otherwise
    the R22d typed result (`category` from the R20 five, `reason_code`, `offending_cards`,
    `context`/`format`/`as_of_date`, `policy_record_ids`) — a **result value, not one of the five
    D5 error types** (R22d)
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
  **[Amd-6 — binding coverage obligations:]** the synthetic fixture **must exercise all four**
  `verification_status` values (`verified`, `unverified`, `derived`, `conflicting`), including at
  least one `derived` record with a **non-empty `derived_from`** (its provenance preserved) and at
  least one per-record `conflicting` record that is **surfaced but never treated as verified**; it
  **must** include at least one **cross-record contradiction pair** that drives
  `PolicyConflictError` **even though at least one of the conflicting records is unverified,
  derived, or conflicting** (R22b step 2); at least one identity/format/date with **no applicable
  record** (driving `TournamentPolicyMissingError` reason `NO_APPLICABLE_RECORD`) and at least one
  with **applicable records but none verified** (reason `NO_VERIFIED_RECORD`) (R22a); and at least
  one **effective-date replacement** pair proving an as-of date resolves the record in force and a
  later ban is not applied before its effective date (R22).
- `data/policy/supplied_policy.json` — the **single** §3.2 supplied baseline (real, source-tracked,
  dated; not invented). **[Amd-6 — corrected per Amd-5:]** its `SourceRecord` is
  `verification_status = unverified`, based **only on the supplied Brief §3.2**; it cites **no
  invented source URL** (the reference is the in-repo
  `docs/reference/CYBERPUNK_TCG_OPTIMIZER_COMPLETE_PROJECT_BRIEF.md`, §3.2), contains **no
  `derived` records** (hence no `derived_from` content), and — as an honest consequence of R22b —
  does **not** satisfy the tournament "applicable verified record" test. That is the expected
  behaviour, not a defect.
- `data/rulesets/ruleset_versions.json` — synthetic ruleset-version records (mechanism), plus one
  clearly-labelled record for the *current* ruleset, **content-identified from the real
  `docs/RULES_SPEC.md` (content hash + recorded date) — no invented official version ID, no
  invented future rules (R10/R28).
- No card-CSV modifications. No deck file is created, restored, or modified under
  `data/decks/` (currently an **empty directory**, zero files); the retired champion deck
  files removed by `e4c16f0` are **not restored** **[Amd-9]**.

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
     verified snapshot dir outside the tree) — see §7. **[Amd-9]** Record the verified
     current state of `data/decks/` as the Stage-0 deck-file baseline — **empty directory,
     zero files, `bob-champion.json` absent, retired champion deck files removed by
     `e4c16f0`** — and guard that it is not changed (no deck file created, restored, or
     modified).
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
  tournament workflow whose policy/context is missing raises **`TournamentPolicyMissingError`**
  with its `reason` (`NO_APPLICABLE_RECORD` / `NO_VERIFIED_RECORD`) (F13, S2; R22a **[Amd-1]**).
  The legality service implements the **R22b resolver ordering** (contradiction detection
  *before* verification-status filtering; cross-record contradiction ⇒ `PolicyConflictError` even
  against unverified/derived/conflicting records; per-record `conflicting` surfaced, never
  treated as verified) **[Amd-2]** and the **R22c `derived` obligations** (labelled-provisional
  only in casual-unrestricted/structural-only, status disclosed, `derived_from` required and
  preserved, never promoted, never applied in tournament) **[Amd-3]**.
  Classify rejections (R20). Historical/date tests (R22), including **effective-date
  replacement** of one applicable record by a later one **[Amd-6]**. The §3.2 baseline is a real
  record; everything else is synthetic. **No official status is invented.**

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
| `data/policy/synthetic_policy.json` | synthetic dated policy (test data) — **Amd-6 coverage obligations**: all four `verification_status` values (incl. `derived` with non-empty `derived_from`, per-record `conflicting`), a cross-record contradiction pair (⇒ `PolicyConflictError`), both `TournamentPolicyMissingError` reasons, an effective-date replacement pair (R22a/R22b) | 3 |
| `data/policy/supplied_policy.json` | §3.2 supplied baseline (real, dated) — `verification_status = unverified` (Amd-5), Brief-§3.2-only reference, no invented source URL, no `derived` records | 3 |
| `data/rulesets/ruleset_versions.json` | synthetic ruleset-version records (mechanism) + one clearly-labelled record for the *current* ruleset, content-identified from `docs/RULES_SPEC.md` (no invented official version ID) | 2 |
| `data/eddie_expectations.json` | documented authoritative per-card `eddie_symbol`/`sell_tag` expectations (empty until a source provides them; synthetic test expectations kept separate) (R5) | 1 |
| `tests/test_eddie.py` | R1–R6 (incl. constructed-card full matrix + real-CSV existing combos) | 1 |
| `tests/test_versioning.py` | R7–R10 | 2 |
| `tests/test_legality.py` | R11–R22 (incl. date/historical) + **Amd-7 D5 test obligations**: all four verification statuses exercised; both `TournamentPolicyMissingError` reasons; `PolicyConflictError` on cross-record contradiction (incl. against unverified/derived/conflicting records); per-record `conflicting` surfaced, never verified; `derived` labelled-provisional, never promoted, never in tournament, `derived_from` preserved; `LegalityStatusError` on bad status; `HeatOutOfRangeError` on Heat 0/4; `PolicyEntryError` on malformed entry fields; effective-date replacement + **Amd-10…Amd-14 closure tests**: R22d `DeckRejection` field set + not-a-sixth-D5-error assertion; R22e `PolicyEntryError` field/failure enumeration (exact-type assertions, incl. the `LegalityStatusError` boundary); R22f same-ruling/different-metadata resolves without conflict + copy-limit disagreement conflicts + **Amd-15 deterministic tie-break** (equal dates ⇒ lexicographically smallest `record_id` selected; reversed declaration order ⇒ identical resolution; contradictory rulings ⇒ `PolicyConflictError` regardless of verification status); R22g `LegalityResolution` structure + all four binding invariants; R22h import-boundary propagation (unchanged `TournamentPolicyMissingError`, distinct from `DeckRejection`) | 3 |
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
| `src/ctcg/cards/deckio.py` | legality gate at **import** (`deck_from_dict`/`load_decks`: context, validate against policy, typed errors, no silent repair; **`TournamentPolicyMissingError` propagates unchanged in the tournament context, never converted to a structural rejection** (R22h **[Amd-14]**)); **export** distinguishes the labelled casual/historical artifact (`deck_to_dict`/`save_decks`, permitted) from **tournament-submission** export (legality gate + context + run-record stamp R28) — never conflated (R15, F12) | 3,5 |
| `src/ctcg/sim/match.py` | legality-aware pool (policy-scoped `CardDB`, F12) + legal context (F13) + `run_context` parameter threaded to `Game`/agents + run-record stamp (R15/R28) | 3,5 |
| `src/ctcg/optim/optimiser.py` | `Config.run_context` (default resolves current in-repo rules spec + CSVs + supplied policy) + explicit legality context (tournament with missing policy raises **`TournamentPolicyMissingError`** (R22a, Amd-1), never silently structural-only, F13) + legality-aware search (policy-scoped `CardDB`, F12; no silent fallback) + run-record stamp (R15/R28) | 3,5 |
| `src/ctcg/agents/common.py` | (verify `sellable` feature still correct after R3) | 1 |
| `src/ctcg/ui/server.py` | expose `eddie_symbol` + legality status | 3 |

**NOT TOUCHED (explicit guards):**
- `data/*.csv` (Legend/Unit/Gear/Program) — read-only; never rewritten (Brief §2.2, R8/R9).
- `data/decks/` — **empty directory (zero files) [Amd-9]**; stays without deck files: no deck
  file is created, restored, or modified; the retired champion deck files
  (`bob3-champion.json`, `newrun-champion.json`, `opt-champion.json`) removed by `e4c16f0`
  are **not restored**.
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
- **explicit legal contexts** (F13) **[Amd-1/Amd-4]**: a tournament context with a missing policy
  raises **`TournamentPolicyMissingError`** (never silently degrades to structural-only);
  casual-unrestricted permits all cards, reports legality, and **does not fail merely because
  tournament policy is absent** (verification status disclosed); structural-only works for the
  legacy structural tests, is **independent of tournament policy**, and its results are
  **labelled structural-only**, never presented as tournament-legal; **no tournament code path
  defaults to RAM-only** (F13);
- **D5 error set — exactly five, no sixth** (R22a) **[Amd-1/Amd-7]**: `PolicyConflictError`,
  `TournamentPolicyMissingError` (with `reason`), `LegalityStatusError`, `HeatOutOfRangeError`,
  `PolicyEntryError`; a test asserts **applying an unverified policy is not its own error type**
  — in tournament it surfaces as `TournamentPolicyMissingError` (`NO_VERIFIED_RECORD`), and in
  casual-unrestricted/structural-only as a labelled provisional result (R22c);
- **both `TournamentPolicyMissingError` reasons** (R22a) **[Amd-7]**: an identity/format/date with
  **no applicable record** ⇒ `NO_APPLICABLE_RECORD`; applicable records **but none verified** ⇒
  `NO_VERIFIED_RECORD` — the `reason` is a machine-readable discriminator, asserted on the field,
  not on message text;
- **all four `verification_status` values exercised** by `synthetic_policy.json` **[Amd-7]**:
  `verified`, `unverified`, `derived`, `conflicting`; **`derived`** records return **labelled
  provisional results only** in casual-unrestricted/structural-only, **never** in tournament,
  disclose status `derived`, carry required non-empty `derived_from` (preserved), and are **never
  promoted** to verified; **per-record `conflicting`** is **surfaced, never treated as
  verified** — and is **not conflated** with a cross-record `PolicyConflictError` (R22b steps 3/6);
- **cross-record contradiction** (R22b step 2) **[Amd-7]**: contradictory applicable rulings raise
  `PolicyConflictError` **even when one or more** of the records is `unverified`, `derived`, or
  `conflicting`; a contradiction between an applicable **verified** record and an applicable
  unverified/derived record is still `PolicyConflictError`;
- **`LegalityStatusError`** for a status outside the six-value R13 domain **[Amd-1/Amd-7]**;
- **`PolicyEntryError`** for a policy entry with malformed/invalid fields (missing required field,
  ill-formed identity/status/copy-limit/date, or a `SourceRecord` failing R30/§3.2) **[Amd-1/Amd-7]**;
- **deck-rejection carrier (R22d) [Amd-10]:** rejections are the **`DeckRejection` result value** —
  banned card ⇒ `category=TOURNAMENT_ILLEGAL`, `reason_code=BANNED_CARD`, card in
  `offending_cards`; over-copy ⇒ `COPY_LIMIT_EXCEEDED` (not listed as banned); unknown card ⇒
  `UNKNOWN_CARD` in every context; **asserted not a sixth D5 error type** (not an exception, not a
  `VersioningError` subclass);
- **`PolicyEntryError` scope (R22e) [Amd-11]:** exact-type assertions per failure class — ill-formed
  effective date ⇒ `PolicyEntryError`; missing status **field** ⇒ `PolicyEntryError`; status
  **value** `"legendary"` ⇒ `LegalityStatusError` (boundary); Heat 0 ⇒ `HeatOutOfRangeError`
  (boundary); `derived` record with empty `derived_from` ⇒ `PolicyEntryError`;
- **same-ruling records (R22f) [Amd-12, Amd-15]:** same status + copy limit with differing rationale/source
  ⇒ resolution **succeeds** (no `PolicyConflictError`, deterministic selection); `legal` vs `banned`
  ⇒ `PolicyConflictError`; same status, copy limit 1 vs 2 ⇒ `PolicyConflictError`;
  **deterministic tie-break [Amd-15]**: precedence is (1) latest `effective_date`, (2) latest
  `announced_on`, (3) lexicographically ascending canonical `record_id`; **asserted**: equal
  effective + announcement dates ⇒ lexicographically smaller `record_id` is the selected
  representative; reversing the fixture declaration order produces **exactly the same** selected
  resolution; selection is independent of file ordering / dictionary iteration order / platform;
  all applicable records and provenance preserved (no merge, no silent discard; non-selected
  same-ruling records remain traceable in `provenance`); contradictory rulings ⇒
  `PolicyConflictError` **regardless of verification status**;
- **provisional disclosure (R22g) [Amd-13]:** every resolution is a `LegalityResolution` exposing
  ruling + `verification_status` + `provenance` + `derived_from` + `authoritative`; **asserted**:
  non-verified ⇒ `authoritative == False` and labelled provisional in serialized output;
  `derived_from` non-empty iff `derived`; tournament never returns a non-verified resolution
  (raises instead); `conflicting` provenance never on an `authoritative == True` result;
- **import boundary (R22h) [Amd-14]:** tournament-context import with missing policy ⇒
  `TournamentPolicyMissingError` (correct `reason`) **raised unchanged through `deckio`** — not
  converted to `STRUCTURALLY_INVALID`/`DeckRejection`; same deck in casual-unrestricted imports
  successfully and is labelled casual with verification status disclosed; structural violation in
  casual ⇒ `DeckRejection` `STRUCTURALLY_INVALID` (distinct channel).
- **effective-date replacement** (R22) **[Amd-6/Amd-7]**: a later record supersedes an earlier one
  for the as-of date, a ban in force on its effective date applies from that date, and a future ban
  is not applied before its effective date — both asserted, with historical legality preserved;
- **Heat 1–3** (accept a 1/2/3, reject 0 and 4 with **`HeatOutOfRangeError`** (R22a **[Amd-1]**) —
  guards against the 0–5 misreading, R14);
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
byte-identical check; **deck-file guard — `data/decks/` still contains no deck files
(unchanged from the Stage-0 baseline; retired champion deck files absent) [Amd-9]**.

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
  force-operations; **no deck file** is staged or committed — `data/decks/` remains without
  deck files and the retired champion deck files stay removed **[Amd-9]**.
- **Provenance of the corrected V/Goro validation:** recorded in its own commit/artifact,
  clearly separated from the 1C acceptance record.
- **Re-verification:** at Stage 6, re-verify that the Stage-0 captured digests still match the
  preserved pre-change blobs for the files listed as **NOT TOUCHED**, that `genome.py` is
  byte-identical to its Stage-0 digest, and that `data/decks/` still contains **no deck
  files** with the retired champion deck files still absent **[Amd-9]**.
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
  pre-change identity established; **deck-file baseline recorded — `data/decks/` empty
  (zero files), `bob-champion.json` absent, retired champion deck files removed by
  `e4c16f0`** [Amd-9];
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
  context with a missing policy raises **`TournamentPolicyMissingError`** (reason
  `NO_APPLICABLE_RECORD` or `NO_VERIFIED_RECORD`, R22a **[Amd-1]**) — it never silently degrades
  to structural-only — and no tournament path defaults to RAM-only, while legacy structural tests
  run under the labelled structural-only context (F13); **all five D5 errors exercised** —
  `PolicyConflictError` (cross-record contradiction, incl. against unverified/derived/conflicting
  records), both `TournamentPolicyMissingError` reasons, `LegalityStatusError`,
  `HeatOutOfRangeError`, `PolicyEntryError` — with **no sixth error type introduced** and the
  unverified-policy case covered by those (R22a) **[Amd-7]**; **all four verification statuses
  exercised** on `synthetic_policy.json`, `derived` only as labelled provisional (never promoted,
  `derived_from` preserved), per-record `conflicting` surfaced and never treated as verified
  (R22b/R22c) **[Amd-3/Amd-7]**; **deck-rejection carrier tests green** — `DeckRejection` field
  set, distinct reason codes, asserted **not** a sixth D5 error type (R22d **[Amd-10]**) —;
  **`PolicyEntryError` scope assertions green** incl. the `LegalityStatusError`/
  `HeatOutOfRangeError` boundaries (R22e **[Amd-11]**) —; **same-ruling/different-metadata
  resolution succeeds** while ruling disagreements conflict (R22f **[Amd-12]**) —;
  **deterministic tie-break green** (equal dates ⇒ lexicographically smallest `record_id`
  selected; reversed declaration order ⇒ identical resolution; contradictory rulings ⇒
  `PolicyConflictError` regardless of verification status) (R22f **[Amd-15]**) —;
  **`LegalityResolution` disclosure invariants green** (non-verified never represented as
  verified; `authoritative` iff tournament+verified) (R22g **[Amd-13]**) —; **import-boundary
  propagation green** (`TournamentPolicyMissingError` unchanged through `deckio`, distinct from
  `DeckRejection`) (R22h **[Amd-14]**) —; future ban not early (effective-date replacement
  tested); Heat strictly {1,2,3} — Heat 0 and 4 rejected with `HeatOutOfRangeError` (U4
  confirmed); §3.2 baseline represented as a real dated record (unverified, Amd-5); no invented
  statuses.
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
  F16 — not a remembered count); `genome.py` byte-identical to its Stage-0 digest and
  **`data/decks/` still contains no deck files with the retired champion deck files still
  absent** [Amd-9]; the end-to-end R27 scenario passes; the corrected V/Goro validation is recorded in a
  **separate** artifact; no requirement in §2 was weakened or dropped.

**Milestone ACCEPTED iff Stages 0–6 all PASS and the acceptance criteria in §8 are met in full,
with zero weakened/missing requirements and zero invented official statuses.**

---

## 9. Failure and stop conditions

- **S1 — Regress existing behaviour.** Any change that breaks a Stage-0 baseline test **stops the
  milestone** at that stage (no "fix later"; the change is reverted).
- **S2 — Weaken a mandatory constraint.** Any silent legality repair/fallback, a tournament
  context that **silently degrades to structural-only / RAM-only** when its policy or context is
  missing (F13 — it must raise **`TournamentPolicyMissingError`** (R22a **[Amd-1]**)), a weakened copy limit, a lost mandatory-Legend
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
  `genome.py` is a **stop** and a hard failure; **[Amd-9]** the **restoration, creation, or
  modification of any deck file** under `data/decks/` (including revival of the retired
  champion deck files removed by `e4c16f0`) is likewise a **stop** and a hard failure.
  Corrected V/Goro validation must remain a **separate** artifact.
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
  explicit typed legal contexts** — tournament (missing policy ⇒ `TournamentPolicyMissingError`
  (R22a **[Amd-1]**), never silent structural-only) / casual-unrestricted / structural-only (labelled, test/legacy only) (F13) —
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
- **A5.** `genome.py`, the CSVs, and **deck files** (none present in `data/decks/`; the
  retired champion deck files remain removed and are **not restored** [Amd-9]) are not part
  of this milestone's change surface (S10).

---

## 11. Verdict (v1)

**NOT IMPLEMENTED. PLAN ONLY — STOPPING HERE FOR APPROVAL.**

This document is a plan. No source, test, card-data, historical-result, or checkpoint file has
been modified. The optimiser has not been run. `data/decks/` contains **no deck files**; the
retired champion deck files removed by `e4c16f0` are **not restored** [Amd-9]. `genome.py`,
the CSVs, and all 1C artifacts are untouched. No readiness is claimed from planning alone.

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

---

## 12. Amendment convention and amendment log (new — **[Amd-8]**)

**Convention.** This v1 document was amended **in place** (no separate v2 file). Rules:

1. Amended or added text is tagged inline with an `**[Amd-N]**` marker. The marker scheme is
   deliberately `Amd-N` to avoid colliding with the §10 **assumption** labels `A1`–`A5` (which are
   pre-existing v1 content and are untouched).
2. An `**[Amd-N]**` marker marks a **change or addition** relative to the unamended v1 text.
   Unmarked v1 text stands exactly as written; no amendment weakens, silently removes, or
   reinterprets an existing requirement. Where a v1 claim was *wrong* relative to the binding
   decisions (the R30 `verified=true` claim), the correction is made **explicitly as Amd-5** and
   the original claim is identified as being corrected — never quietly rewritten.
3. Cross-references use the plan's own requirement numbers (R22a/R22b/R22c were added by Amd-1/
   Amd-2/Amd-3; R22d–R22h were added by Amd-10…Amd-14; **R22f was refined by Amd-15** (deterministic
   tie-break precedence); all other R/F/S/U/D numbers are v1
   content, unchanged).
4. Amendments are **plan-only**: they change this document and nothing else. They are **not**
   implementation-handoff approval; Stage 3 implementation remains gated on separate explicit
   approval.

**Pre-amendment identity.** SHA-256 of `milestone_2_plan_v1.md` before these amendments:
`F5D85F924831D841B43369895FFC9CDF5CCBB4BE2AE7142E8F9613CB4D891D90`.

**Amendment log.**

| ID | Subject | Location(s) |
|---|---|---|
| Amd-1 | Exactly **five** D5 legality errors — `PolicyConflictError`, `TournamentPolicyMissingError` (machine-readable `reason` ∈ {`NO_APPLICABLE_RECORD`, `NO_VERIFIED_RECORD`}), `LegalityStatusError`, `HeatOutOfRangeError`, `PolicyEntryError` — all subclasses of the existing `VersioningError` in the existing `src/ctcg/versioning/errors.py` (**MODIFY**, no new error package); **no sixth error type** (the candidate sixth name is rejected; the unverified-policy case is subsumed by the named errors) | new **R22a** (§2.3); §1.4 constraint note; R13; R14; §3.4 resolver note; §4 Stage 3; §5 manifest (`optimiser.py` row); §6 Stage-3 test bullets (D5 set, both reasons, `LegalityStatusError`, `PolicyEntryError`, Heat error); §8 Stage-3 PASS; §9 S2; §10 bypass-matrix design block |
| Amd-2 | **Resolver ordering (binding, ordered)**: (1) identify all applicable records; (2) detect contradictory applicable rulings **before** verification-status filtering → `PolicyConflictError` even if records are unverified/derived/conflicting; (3) per-record `conflicting` surfaced, never treated as verified; (4) only then select an applicable verified record; (5) else `TournamentPolicyMissingError` (tournament) or labelled provisional result (casual-unrestricted/structural-only); (6) conflation guard between per-record `conflicting` and cross-record `PolicyConflictError` | new **R22b** (§2.3); §3.4 `LegalityService` resolver; §4 Stage 3 |
| Amd-3 | **`derived` obligations**: first-class in the four-value domain (`verified`/`unverified`/`derived`/`conflicting` preserved); eligible only for **labelled provisional results** in casual-unrestricted and structural-only, **never** tournament; status disclosed as `derived`; `derived_from` required non-empty and preserved; **never promoted or represented as verified** | new **R22c** (§2.3); §3.2 `source.py` domain note; §3.4; §4 Stage 3; §6 test bullets |
| Amd-4 | **Context behaviour across the six enforcement surfaces**: tournament fails closed with `TournamentPolicyMissingError` + reason; casual-unrestricted **does not fail merely because tournament policy is absent** (cards allowed, verification status disclosed); structural-only **independent of tournament policy**, structural checks only, results never presented as tournament-legal; applied consistently across the six surfaces (pool construction; GA mutation/crossover/repair; `deck.validate_deck`; `deckio` import; tournament-submission export; simulation) and the 10-point bypass-matrix invariant | §2.3 explicit-contexts paragraph; §3.4 |
| Amd-5 | **Correction of the v1 R30 `verified=true` claim**: the supplied policy's `SourceRecord` is `verification_status = unverified`, based only on the supplied Brief §3.2, cites **no invented source URL** (in-repo Brief reference), contains **no `derived` records**; in tournament context it therefore does not satisfy the R22b verified-record test (expected honest behaviour) | §2.6 **R30**; §3.7 `supplied_policy.json` row; §5 manifest row; §8 Stage-3 PASS |
| Amd-6 | **Fixture obligations**: `synthetic_policy.json` must exercise all four verification statuses (incl. `derived` with non-empty preserved `derived_from` and a per-record `conflicting` record), a cross-record contradiction pair (⇒ `PolicyConflictError` even against unverified/derived/conflicting records), **both** `TournamentPolicyMissingError` reasons, and an effective-date replacement pair (R22); `supplied_policy.json` fixed per Amd-5 | §3.7; §4 Stage 3 (effective-date replacement); §5 manifest rows; §6 test bullets (effective-date replacement) |
| Amd-7 | **Test obligations** (`tests/test_legality.py`, Stage-3 gate): all four verification statuses; both `TournamentPolicyMissingError` reasons asserted on the machine-readable `reason` field; `PolicyConflictError` incl. against unverified/derived/conflicting records and against a verified+unverified contradiction; per-record `conflicting` surfaced, never verified, not conflated; `derived` labelled-provisional/never-promoted/`derived_from` preserved/never tournament; `LegalityStatusError`; `HeatOutOfRangeError` (Heat 0/4); `PolicyEntryError`; effective-date replacement; and an assertion that **applying an unverified policy is not its own sixth error type** | §5 manifest (`tests/test_legality.py` row); §6 Stage-3 test bullets; §8 Stage-3 PASS |
| Amd-8 | This amendment-convention section and log; marker-scheme clarification (vs. §10 assumptions A1–A5) | header note (L27–34); this §12 |
| Amd-9 | **Deck-file reconciliation to the verified current state**: HEAD is now `e4c16f0` ("Update README and remove retired champion deck files"); `data/decks/` is an **empty directory** (zero files); `bob-champion.json` **no longer exists**; retired champion deck files (`bob3-champion.json`, `newrun-champion.json`, `opt-champion.json`) were **removed by `e4c16f0`** and **must not be restored**; binding invariant — under this milestone **no deck file** is created, restored, modified, staged, or committed; all 13 stale `bob-champion.json` references amended (the §0 planning-time record is preserved and flagged stale) | §0 (planning-time record + Amd-9 note); §3.7/Stage-0 constraint; Stage-0 step 2 (deck-file baseline); §5 NOT-TOUCHED; Stage-3 guard; §7 commit discipline; §7 re-verification; §8 Stage-0 PASS; §8 Stage-6 PASS; §9 S5; §10 A5; §11 verdict; §12 invariants |
| Amd-10 | **R22d — deck-rejection carrier**: new distinct typed **result** `DeckRejection` (dataclass in `src/ctcg/legality/`) with exact field set (`category` from R20 five, `reason_code` from closed set, `offending_cards`, `context`/`format`/`as_of_date`, `policy_record_ids`); **separate from the five D5 policy errors** — a data object, not an exception, **not a sixth error type** (R22a invariant intact, applies to raised error types only) | new **R22d** (§2.3); §3.4 `LegalityService` signatures; §6 Stage-3 test bullets; §8 Stage-3 PASS |
| Amd-11 | **R22e — `PolicyEntryError` scope**: exact enumeration of the R12 entry fields it covers (identity, printing/set identifiers, missing status field, formats, dates incl. ordering, source/reference + R30 `SourceRecord` rules, copy limit, review status, related errata, transition structure) and the **exclusions** (`LegalityStatusError`, `HeatOutOfRangeError`, `PolicyConflictError`, `TournamentPolicyMissingError` are never raised as `PolicyEntryError`); exact-type test assertions per class | new **R22e** (§2.3); §6 Stage-3 test bullets; §8 Stage-3 PASS |
| Amd-12 | **R22f — same-ruling records**: `PolicyConflictError` defined **strictly over the ruling** (status and/or copy limit); **differing non-ruling metadata alone (rationale, source, dates, review status, transitions) does NOT create a conflict**; deterministic selection by latest effective/announcement date; R22b contradiction definition **preserved** | new **R22f** (§2.3); §6 Stage-3 test bullets; §8 Stage-3 PASS |
| Amd-13 | **R22g — provisional disclosure**: one consistent result structure `LegalityResolution` (ruling + `verification_status` + `provenance` + `derived_from` + `context`/`format`/`as_of_date` + `authoritative`); **four binding invariants**: non-verified ⇒ `authoritative == False` and labelled provisional everywhere; `derived_from` non-empty iff `derived`; tournament never returns non-verified (raises instead); `conflicting` provenance never on an `authoritative == True` result | new **R22g** (§2.3); §3.4 `is_legal` signature; §6 Stage-3 test bullets; §8 Stage-3 PASS |
| Amd-14 | **R22h — import boundary**: `TournamentPolicyMissingError` originates **only** in the R22b step-5 resolver path (tournament context); at the `deckio` import boundary it **propagates unchanged** (same type, same `reason`) — **never** caught/converted to `STRUCTURALLY_INVALID` or `DeckRejection`; non-tournament import proceeds (structural failures ⇒ `DeckRejection`, results labelled with context + verification status) | new **R22h** (§2.3); §3.4; §6 Stage-3 test bullets; §8 Stage-3 PASS |
 | Amd-15 | **R22f — deterministic tie-break (closes the selection ambiguity)**: when several applicable same-ruling records exist, the representative record is selected by fixed precedence — (1) latest applicable `effective_date`; (2) on tie, latest `announced_on` date; (3) on further tie, **stable canonical `record_id` ordering, lexicographically ascending** — and the selection **must be independent** of JSON declaration order, file ordering, dictionary iteration order, and platform; **all applicable records and provenance preserved** (no merge, no silent discard; non-selected same-ruling records remain traceable); R22b contradictory-ruling behaviour **preserved** (`PolicyConflictError` before verification filtering, regardless of verification status) | **R22f** refined (§2.3, marker **[Amd-12, Amd-15]**); §5 manifest (`tests/test_legality.py` row); §6 Stage-3 test bullets (tie-break + order-independence + contradiction obligations); §8 Stage-3 PASS |
| Amd-16 | **R22d — `NOT_YET_LEGAL` added to the closed reason-code set**: the closed set is exactly {`UNKNOWN_CARD`, `BANNED_CARD`, `NOT_YET_LEGAL`, `COPY_LIMIT_EXCEEDED`, `FORMAT_INCOMPATIBLE`, `SIZE_VIOLATION`, `LEGEND_COUNT_VIOLATION`, `RAM_VIOLATION`}; a card ruled `not-yet-legal` (R13) in the **tournament** context yields `reason_code=NOT_YET_LEGAL` (distinct from `BANNED_CARD`) with the card listed in `offending_cards`, enforced consistently across all three chokepoints (`max_copies` = 0; excluded from the tournament-scoped `CardDB`; `classify_rejection` rejects); casual-unrestricted / structural-only remain permissive (reported, not enforced) | R22d closed set + testable (d) (§2.3, marker **[Amd-16]**); §12.1 verification record |

**Invariants confirmed unchanged by these amendments** (re-verified in §12.1):

- Six `LegalityStatus` values: `legal`, `banned`, `restricted`, `not-yet-legal`,
  `not-legal-for-format`, `superseded` (R13).
- Exactly three contexts: `tournament`, `casual-unrestricted`, `structural-only` (F13).
- Heat strictly {1,2,3}; 0 and 4 rejected (R14, U4).
- Four-value `verification_status` domain: `verified`/`unverified`/`derived`/`conflicting`
  (R30/§3.2).
- **D5 raised-error set is exactly five** (R22a); the deck-rejection carrier `DeckRejection`
  (R22d **[Amd-10]**) is a distinct **result value**, not a sixth exception type, and the
  `LegalityResolution` disclosure structure (R22g **[Amd-13]**) is a result type, not an error.
- The 10-point bypass-matrix / verified-chokepoint invariant, incl. the `CardDB`-scoped design
  and `genome.py` byte-identical (R15/F12/S10).
- Implementation manifest (§5) and the 7-stage sequence (§4: Stages 0–6); integration order
  (§4 dependency graph); dual Stage-0 regression baselines (F16); protected files
  (CSVs, `data/decks/` — no deck files, retired champion decks not restored [Amd-9],
  `genome.py`, 1C artifacts).

### 12.1 Verification performed on this amendment (plan-only)

- **SHA-256 before amendment** (pre-amendment v1 document):
  `F5D85F924831D841B43369895FFC9CDF5CCBB4BE2AE7142E8F9613CB4D891D90`.
- **SHA-256 after amendment** (this amended document): recorded in the amendment report
  accompanying this change.
- **Round Amd-9…Amd-14 (this reconciliation round):** SHA-256 before amendment
  `79AE02EF6015C7DCCEC15CB8FB75679ED9F8F1B572D83134C202FB99B3B8013C`; SHA-256 after amendment:
  `8E608F9B9F7EB6B679A5AEDBBB7AA2870C5DF6120103F92686429346B28F08D7`.
- **Round Amd-15 (deterministic tie-break closure, this round):** SHA-256 before amendment
  `8E608F9B9F7EB6B679A5AEDBBB7AA2870C5DF6120103F92686429346B28F08D7`; SHA-256 after amendment:
  recorded in the amendment report accompanying this change.
- **Round Amd-16 (`NOT_YET_LEGAL` into the R22d closed set, this round):** SHA-256 before amendment
  `DE5162D245A64855046966C0C6CFB4E12EFF8BA40F872D6BB3DD776FF15B9387`; SHA-256 after amendment:
  `73D98E8B3B2EDEDEC1418BF4C06C6A2627AF91F64854393F9185B34154F90150`.
- **Resolver-ordering consistency**: the R22b ordering is stated once, in full, in §2.3, and is
  referenced identically (not re-stated differently) in §1.4 (via R22a/R22b), §2.6 (R30/Amd-5),
  §3.2 (Amd-3 note), §3.4 (resolver), §3.7 (Amd-6), §4 Stage 3, §5 (manifest rows), §6 (test
  bullets), and §8 Stage-3 PASS — all consistent with the six-step order above, with
  contradiction detection **preceding** verification-status filtering at every occurrence.
- **Invariants unchanged**: see the table above; each was re-checked against the amended text and
  found unmodified.
- **Scope**: only this plan file was modified. No source, test, CSV, fixture, or run artifact was
  touched; nothing was staged, committed, or pushed; the optimiser/tests were not run.
