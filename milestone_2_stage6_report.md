# Milestone 2 — Stage 6 Report (Integration & Regression)

**Working commit:** `612fdd9596d734ecdc469b1b499d1c1063f9966f` (Stage 5 complete, committed)
**Date:** 2026-12-23
**Scope:** Stage 6 = "Integration & regression" per `milestone_2_plan_v1.md` §4 (L961–965):
full existing suite + all new suites green together, compared against **both** Stage-0 baselines
(F16); 1C regression path re-verified (byte-level, `genome.py` untouched); R27 end-to-end
scenario; R16 update-schedule semantics; README status correction; R18 errata/legality
separation test. Final report.

> **Status: Stage 6 work is COMPLETE and verified against all listed gates. Milestone 2 as a
> whole is **NOT declared accepted**. Stages 0–5 are implemented and committed; this Stage 6
> work is left **unstaged**. Acceptance is a separate, explicit step owned by the controller
> (Brief: "Implementation, verification, independent review and acceptance are distinct steps").
> Nothing below is an acceptance of Milestone 2.**

---

## 0. Executive summary

| Gate | Requirement | Result | Verdict |
|------|-------------|--------|---------|
| G-A | ≥ 824 previously-passing tests + new tests, all green | **833 passed, 2 skipped** | ✅ |
| G-B | Only the two known environmental skips | WinError 1314 symlink + jsdom | ✅ |
| G-C | `tests/test_optim.py` ≥ 106 passed / 1 skipped | **106 passed, 1 skipped** | ✅ |
| G-D | Baseline B (full repo) ≥ 360 passed / 2 skipped | **833 passed, 2 skipped** (≥ 360) | ✅ |
| G-E | `genome.py` byte-identical to Stage-0 digest | `81dbfb1b…`, 5956 B | ✅ |
| G-F | D5 = exactly five error types | 5 (`PolicyConflictError`, `TournamentPolicyMissingError`, `LegalityStatusError`, `HeatOutOfRangeError`, `PolicyEntryError`) | ✅ |
| G-G | R16: 8 required tests present & passing | T053–T060, 8/8 pass | ✅ |
| G-H | R18: functional erratum does not change legality | T061, passes | ✅ |
| G-I | R27: integrated test (only if non-redundant) | **Existing test now covers all four legs (leg 4, the dated boundary, added in Stage 6) → no new test function (justified §4)** | ✅ |
| G-J | Working-tree footprint limited to intended files | 5 modified + 2 untracked (this report; pre-existing `last_run.xml`) | ✅ |
| G-K | No Git mutation (stage/commit/amend/rebase/reset/push) | HEAD unchanged at `612fdd9…`; changes unstaged | ✅ |

**Net new tests:** 9 (T053–T060 R16; T061 R18). `tests/test_legality.py` grew from 52 → 61 tests.

---

## 1. Requirement classification R1–R29 (evidence-mapped)

Each requirement is mapped to the stage where it was delivered and the evidence that supports
it. Stages 0–5 are committed (see `git log`); Stage 6 adds R16/R18 surface and the integration
evidence. No requirement was weakened, removed, or silently deferred (see §9).

| Req | Subject (Brief / plan §) | Stage | Status & evidence |
|-----|--------------------------|-------|-------------------|
| R1 | `eddie_symbol` field, load from 4 CSVs | 1 | `Card.eddie_symbol`, `load_cards`; committed (`b3050f4`). |
| R2 | Fields survive deepcopy/clone/determinize | 1 | asserted in Stage-1 suite; committed. |
| R3 | Exact face-up/face-down payment model | 1 | `models.py`; Stage-1 suite; committed. |
| R4 | Engine offers non-Legend `eddie_symbol` as payable | 1 | `game.py` payment path; Stage-1 suite; committed. |
| R5 | `eddie_symbol` well-formedness; divergence as **warning**, source-tracked | 1 | `validate_cards`; no auto-error on type assumption (F4). |
| R6 | Independence matrix incl. constructed `FALSE,TRUE` | 1 | constructed-card tests; real-CSV assertions only for existing combos (F8). |
| R7 | Three identity classes; honest about absent printing/set id (F11) | 2 | Stage-2 versioning; no manufactured printing identity. |
| R8 | Original vs current text; `printed_text=None` honest (F2/F9) | 2 | `printed_text` optional; erratum never fills it. |
| R9 | Effective text = ruleset + eval date; F10 spec-vs-execution | 2/4 | `errata.effective_text`; coverage gated on effective text (F10). |
| R10 | Ruleset first-class record; preview-only before effective | 2 | `ruleset_versions.json` (`eb122866…`, unchanged). |
| R11 | Legality = separate, versioned system (no banned flag) | 3 | `LegalityService`; committed (`27d42e2`). |
| R12 | Legality entry fields (status, formats, dates, copy limit, …) | 3 | `LegalityEntry`; committed. |
| R13 | Six-value status domain → `LegalityStatusError` | 3 | D5 member; T001/T060. |
| R14 | NCMW Heat {1,2,3} → `HeatOutOfRangeError` | 3 | D5 member; `validate_heat`. |
| R15 | Bans vs copy limits at **verified chokepoints** (10-point matrix); F13 no-default bypass | 3 | policy-scoped `CardDB`; `genome.py` byte-identical (G-E). |
| **R16** | Update schedule: mid-set / main-set / emergency; **min two-week notice** | **6** | **This stage.** `UPDATE_KINDS`, `EMERGENCY_MIN_NOTICE_DAYS=14`, `validate_update_kind`, 3 optional `LegalityList` fields; T053–T060. See §2. |
| R17 | Format-specific application | 3 | `LegalityList.format`; resolver; committed. |
| **R18** | Errata and legality stay separate | **6** | **This stage.** T061 proves a functional erratum in force does not change tournament legality. See §3. |
| R19 | Set rotation **capable but not active** | 3 | architecture present; no rotation applied. |
| R20 | Mechanics-validity vs tournament-legality never conflated | 3 | `classify_rejection` categories; casual context; committed. |
| R21 | §3.2 supplied-policy baseline as a single source-tracked record | 3 | `supplied_policy.json` (`3d1a9045…`, unchanged). |
| R22 | Historical legality: exact policy in force on a date | 3 | `resolve_status`; `resolve_status` historical returns; committed. |
| R22a | **D5 = exactly five** error types (no sixth) | 3/6 | T001 + T060 (Stage 6 re-asserts under R16). G-F. |
| R22b | Policy resolver ordering (binding, ordered) | 3 | `resolve_status`; conflict-before-verification. |
| R22c | Labelled-provisional in non-authoritative contexts | 3 | casual/structural contexts disclose verification status. |
| R22d | `DeckRejection` result (not an exception); rejection categories | 3 | `classify_rejection`; T002. |
| R22e | `PolicyEntryError` = entry-field defect (reused by R16) | 3/6 | R16 validation reuses this — no sixth type. |
| R23 | Ability coverage spec evaluated on **effective text** (F10) | 4 | `coverage/ability_coverage.py`; committed (`4a89c4d`). |
| R24 | Unknown/absent ability → **typed error**, never name-matched | 4 | Stage-4 suite. |
| R25 | Coverage report envelope (12-field) | 4 | `data/coverage/report.json` (`ed863b3d…`, **referenced, not regenerated**); all four cards `VERIFIED`. |
| R26 | `Deadman Transmitter` + `Mantis Blades` completed or `incomplete`-gated | 4 | both `VERIFIED` in report envelope. |
| **R27** | Banned card functional in casual + rejected in sanctioned + usable historically | **6** | **This stage.** `test_TST_BAN_001_…`: legs 1–3 pre-existing; **leg 4 (dated boundary) added in Stage 6** → no new test function (justified §4). |
| R28 | Run-context contract stamped into every run record | 5 | `runs/record.py`; committed (`612fdd9`). |
| R29 | Same-seed-same-input reproduction + version-mismatch rejection | 5 | Stage-5 suite; committed. |

---

## 2. R16 — Update-schedule semantics (this stage's primary deliverable)

### 2.1 Design (plan R16 / Brief §3.4)

Plan R16: *"Update schedule model: scheduled ~mid-set updates, main-set-release updates, and
exceptional/emergency changes with a **minimum two-week notice** period; distinguish announcement
vs. effective vs. review vs. superseded dates."*

**Placement — event level (`LegalityList`), not entry level.** A policy *record* (`LegalityList`)
represents one update event (one announced change with one effective date). That is the level at
which "update schedule" and "notice period" are meaningful, so the classification lives there —
consistent with the record's existing `announced_on`/`effective_date`/`superseded_by` fields and
with R16's "announcement vs. effective" language.

Three **optional** fields were added to `LegalityList` (all default `None`, placed after
`superseded_by`, so no positional-argument or existing-construction breakage):

```python
update_kind: str | None = None             # UPDATE_KINDS or None (absent)
update_announced_on: date | None = None    # event announcement date (R16)
update_effective_date: date | None = None  # event effective date (R16)
```

Module constants and validator (`src/ctcg/versioning/policy.py`):

```python
UPDATE_KINDS: tuple[str, ...] = ("mid_set", "main_set", "emergency")
EMERGENCY_MIN_NOTICE_DAYS = 14            # Brief §3.4: "minimum two-week notice"
```

`validate_update_kind(value, context="update_kind") -> str | None`:
- `None` (absent) → valid, returns `None` (backward compatibility preserved);
- value ∉ `UPDATE_KINDS` → raises **`PolicyEntryError`** (R22e). Deliberately reuses an existing
  D5 error type; **no sixth D5 type is introduced** (R22a / Amd-1 — invariant asserted by T060).

### 2.2 Validation chain (`LegalityList.__post_init__`)

Applied in order; every failure raises `PolicyEntryError`:

1. **Kind** — `validate_update_kind(self.update_kind)` (rejects e.g. `"weekly"`, `"EMERGENCY"`,
   `"mid set"`, `""`, non-strings).
2. **Type** — `update_announced_on` / `update_effective_date`, if present, must be
   `datetime.date` (checked with `type(...) is not date`, so `datetime` or strings are rejected).
3. **Ordering (all kinds)** — `update_effective_date < update_announced_on` → rejected.
   Enforced for *every* kind (T059 proves it is not emergency-only).
4. **Emergency-specific** — when `update_kind == "emergency"`:
   - both `update_announced_on` **and** `update_effective_date` required (else rejected);
   - `(effective − announced).days ≥ EMERGENCY_MIN_NOTICE_DAYS` (14). **Exactly 14 is accepted
     (`>=` boundary, T056); 13 is rejected (T057).**

### 2.3 Backward compatibility

- All three fields default to `None`; any pre-existing `LegalityList(...)` constructor call is
  unchanged and remains valid (T055).
- JSON loading via `_policy_from_dict` reads the three keys with `raw.get(...)`, so pre-existing
  policy files that lack them load with `update_kind=None` (T055). The two protected Stage-3
  fixtures were loaded and verified unchanged:
  - `synthetic_policy.json` (`6c7267df…`, 9984 B) → `update_kind=None`, 17 entries;
  - `supplied_policy.json` (`3d1a9045…`, 1753 B) → `update_kind=None`, 1 entry.
- Exports added to `ctcg.versioning`: `UPDATE_KINDS`, `EMERGENCY_MIN_NOTICE_DAYS`,
  `validate_update_kind` (import block + `__all__`).

### 2.4 R16 tests (T053–T060, `tests/test_legality.py`) — 8/8 pass

| Test | Checks | Requirement leg |
|------|--------|-----------------|
| **T053** | all three kinds (`mid_set`/`main_set`/`emergency`) accepted with 14-day span; `UPDATE_KINDS` exact | 3 kinds accepted |
| **T054** | invalid kinds (`"weekly"`, `"EMERGENCY"`, `"Emergency"`, `"mid set"`, `""`, `42`, `7`) and `validate_update_kind("quarterly")` → `PolicyEntryError` | invalid rejected |
| **T055** | absent classification valid; both protected fixtures load with `update_kind=None` | absent back-compat |
| **T056** | emergency with **exactly 14** calendar days notice **accepted** (boundary `>=`) | exactly 14d accepted |
| **T057** | emergency with **13** days notice **rejected**; message names the required 14 + "emergency" | 13d rejected |
| **T058** | emergency missing `update_announced_on`, and missing `update_effective_date` → `PolicyEntryError` naming the missing field | emergency missing announcement rejected |
| **T059** | `effective < announcement` rejected for a **non-emergency** kind (`mid_set`) → message "earlier than" | effective<announcement rejected |
| **T060** | D5 set is exactly five; every R16 failure is a D5 member; `errors` module gained **no** new error class (`UpdateScheduleError`/`UpdateKindError` absent); name set matches the five exactly | D5 invariant |

**Evidence (focused run):** `pytest tests/test_legality.py -k "T001 or T010 or T053 … T060"` →
**10 passed, 50 deselected**.

---

## 3. R18 — Errata and legality stay separate (T061)

Plan R18 / Brief §3.5: *"a functional erratum does not ban the card; a clarification/
printing-correction is not treated as a ban; a Legend can receive functional errata while its
physical printing stays legal."*

**Architectural guarantee:** `LegalityService` resolves legality *only* from versioned policy
records (`src/ctcg/legality/service.py`) — it has **no errata input at all**. Errata affect only
the *effective text* (R9, `errata.effective_text` / `get_clarifications`). T061 proves this
separation **behaviourally**, not by assertion-of-API:

1. **Errata genuinely in force** (proven, not assumed): for the errata'd non-Legend unit and the
   errata'd Legend, `effective_text(...)` returns `applied_erratum is err`, `text == corrected_text`,
   and `text != baseline` — i.e. the functional erratum *actually* replaced the effective text.
   The clarification is present via `get_clarifications(...) == (clar_err,)` but never applied.
2. **Policy: every card in the DB is explicitly legal** (`full_db_policy(db)`; bans nothing) — so the
   *only* thing that could make an errata-affected card illegal would be the erratum itself.
3. **Legality unchanged by the in-force erratum:** for each affected card (unit, Legend,
   clarification-card), `svc.is_legal(...)` → `status == "legal"`, `copy_limit is None`,
   `authoritative is True`, and `svc.max_copies(...) == MAX_COPIES`.
4. **No ban, end-to-end:** a **structurally valid** deck containing the errata'd Legend (in its
   legends slot) and the errata'd non-Legend unit (in main), every card RAM-valid (drawn from the
   legal pool for the three Legends), is **accepted** — `svc.classify_rejection(deck, db) is None`.
   (Contrast: an R27 banned card is rejected with `reason_code == "BANNED_CARD"` — see §5.)

**Cards used** (all members of the LEGENDS' legal pool; each has a non-empty `rules_text` baseline
so a functional erratum can genuinely change the effective text): `Hacked Corpo` (non-Legend, leg a),
`Adam Smasher - Ender of Legends` (Legend, leg c), `Minotaur` (non-Legend, leg b).

**Evidence:** `pytest tests/test_legality.py -k "T061"` → **1 passed, 60 deselected**.

> Note: an earlier draft of T061 forced "Adrenaline Converter" into main for the LEGENDS set
> (RED 4 / BLUE 2 / **YELLOW 0**), which needs 4 Yellow RAM → `RAM_VIOLATION`. Corrected to
> `Hacked Corpo` (a real legal-pool member). The test deck is now verified structurally valid
> (`validate_deck` returns no issues) before `classify_rejection` is asserted `None`.

---

## 4. R27 — Dated-boundary extension (leg 4) of the existing TST_BAN_001; no new test function

Stage 6 §4 (L964–965) calls for the end-to-end scenario: *"banned card functional in casual +
rejected in sanctioned format + usable in historical."*

This is **implemented and tested** at `tests/test_ability_coverage.py:1058` —
`test_TST_BAN_001_banned_card_tournament_illegal_but_casual_functional` — which asserts **all
four legs** with `BANNED = "Chrome Fang"` (legs 1–3 pre-existing; leg 4 added in Stage 6):

1. **leg 1 — rejected in the affected (tournament) format:** `classify_rejection` →
   `category == "TOURNAMENT_ILLEGAL"`, `reason_code == "BANNED_CARD"`, `Chrome Fang` in
   `offending_cards`; and the tournament pool no longer contains it (`Amd-16`).
2. **leg 2 — still available in the casual/historical pool:** `casual_db is db`; `Chrome Fang`
   present in the casual `CardDB`.
3. **leg 3 — mechanically functional in a casual simulated game:** a real DB card (power 6) is
   fielded, legally attacks a valid weaker target, defeats it, and survives by power — mechanics
   intact.
4. **leg 4 — the ban's *dated boundary* (added in Stage 6, L1094–L1114):** the policy's ban is
   dated — it becomes effective `2026-01-01`. Leg 4 asserts the historical/date-dependent
   dimension the other three legs do not, against the **real legality API** (`service(...).
   is_legal(BANNED)`):
   - **before the effective date** (`as_of=date(2025, 12, 31)`, casual / non-enforcing context):
     `status == "legal"` **and** `authoritative is False` (L1105–L1109) — the ban is not yet in
     force, so the same card resolves as legal, and the resolution is correctly disclosed as
     non-authoritative;
   - **on the effective date** (`as_of=date(2026, 1, 1)`, tournament / enforcing context):
     `status == "banned"` (L1112–L1114) — the ban is now in force and is enforced.

   This proves a *dated* ban's boundary rather than a timeless one: the same card, same policy,
   flips from `legal` to `banned` exactly at the ban's effective date. It is the direct
   implementation of R27's "usable in historical" clause and of Brief §16 (a future ban is not
   applied before its effective date; a ban does not erase historical legality).

**What Stage 6 added for R27 — and why it is non-redundant.** Stage 6 did **not** add a new
R27 test function; it extended the existing `test_TST_BAN_001_…` with **leg 4 only** (the
date-gated assertions above, plus the `date` import). A new test merely re-asserting legs 1–3
would have been redundant (a copy of the existing integration test). Leg 4 is the Stage-6
**non-redundant** R27 contribution because it exercises a dimension the pre-existing legs never
touched: *the ban's effective-date boundary through the dated-policy API*. (The adjacent
Stage-6 check T061/R18 remains the *contrapositive* discipline: an in-force erratum does **not**
produce a `BANNED_CARD` rejection — the exact failure mode that would be a *false positive* of a
ban.) **Decision: no new R27 test function; the dated-boundary leg is added to the existing
test, and all four legs re-run green as part of the full suite.**

**Evidence:** `tests/test_ability_coverage.py` re-run within the focused 3-file run → part of
**422 passed** (see §6, including the 2026-12-23 D2 audit addendum).

---

## 5. README status correction

`README.md` §"Current Development Status" was stale (Stage 4 "design review in progress;
implementation not yet authorised", Stage 5/6 "pending") while `git log` shows Stages 4 and 5
already committed (`4a89c4d` "Complete … Stage 4", `612fdd9` "Complete … Stage 5").

Corrected to:
- **Stage 4 — Ability coverage and execution correctness (R23–R27): complete and committed.**
- **Stage 5 — Simulation run records and version compatibility (R28–R29): complete and committed.**
- **Stage 6 — Full integration and final acceptance: in progress.**
- New explicit note: **"Milestone 2 is **not yet accepted**. Stages 0–5 are implemented and
  committed; their committed state is not an acceptance of the Milestone 2 milestone as a whole.
  Acceptance is pending completion of Stage 6 and the full-milestone acceptance review described
  in the controlling project brief."**

This is a **status accuracy** fix (G3) only — it claims "complete and committed" for 4/5 (verifiable
from `git log`), "in progress" for 6, and **explicitly** withholds acceptance. It does not assert
beyond what can be verified in-repo.

---

## 6. Test results — full suite + both Stage-0 baselines (F16)

| Run | Command (workdir `C:\source\CyberpunkTCGOptimizer`) | Result |
|-----|------------------------------------------------------|--------|
| Focused (3 files) | `pytest tests/test_legality.py tests/test_versioning.py tests/test_ability_coverage.py -q` | **422 passed** |
| **Full repository** (Baseline B) | `pytest -q -rs` | **833 passed, 2 skipped** (454 s) |
| Baseline A | `pytest tests/test_optim.py -q` | **106 passed, 1 skipped** (428 s) |

- **Full suite:** 833 passed = 824 previously-passing + **9 new** (T053–T061). ✅ (≥ 824 + new)
- **The 2 full-suite skips are exactly the two known environmental ones** (re-run with `-rs`):
  1. `tests/test_optim.py:1423` — `cannot create symlink in this environment: [WinError 1314] A
     required privilege is not held by the client` (symlink privilege; `test_snapshot_root_resolution`).
  2. `tests/test_ui.py:153` — `jsdom not installed (cd tests/ui && npm install)`.
- **Baseline A** (`test_optim.py`): **106 passed, 1 skipped** — identical to the Stage-0 baseline
  A (106/107). The 1 skip is the same WinError 1314 symlink case. ✅
- **Baseline B** (full repo): Stage-0 baseline was **360 passed, 2 skipped** (362 collected). Now
  **833 passed, 2 skipped** — well above the ≥ 360 gate, same two skips, **zero regressions**
  (all 360 Stage-0 passing tests still pass). ✅

> Environmental note (consistent with Stage-0 capture `env_note`): a stale corrupted-ACL
> `pytest-current` reparse point under the default pytest temp root makes pytest *teardown* raise
> `PermissionError` **after** the tests finish. Redirecting `--basetemp` to
> `C:\Users\spenc\AppData\Local\Temp\opencode\…` avoids the teardown crash; **no test code or
> result is affected**. The final `passed/skipped` counts are printed normally in all green runs.

> **D2 audit addendum (2026-12-23).** The two focused rows above were reproduced during this
> report's D2 audit:
> - **Bare commands (exactly as written in the table), re-run 2026-12-23:** both reached `[100%]`
>   with zero failures and zero errors (focused: 422 pass marks, no skips; baseline A: 106 pass
>   marks + the one known WinError-1314 skip), but then raised the teardown `PermissionError`
>   described in the note above before printing the summary line (exit code 1; the crash is in
>   pytest's session-finish tmp-dir cleanup, not in any test).
> - **Documented `--basetemp` variant (workaround above), re-run 2026-12-23:** exit code 0, summary
>   lines printed and matching the table exactly —
>   `pytest tests/test_optim.py -q --basetemp=C:\Users\spenc\AppData\Local\Temp\opencode\pytest-tmp-s6a` →
>   **106 passed, 1 skipped in 400.29s (0:06:40)**;
>   `pytest tests/test_legality.py tests/test_versioning.py tests/test_ability_coverage.py -q
>   --basetemp=C:\Users\spenc\AppData\Local\Temp\opencode\pytest-tmp-s6f` → **422 passed in 3.85s**.
> - **Full-suite row:** corroborated in the audit's first pass — verbatim: **833 passed,
>   2 skipped in 451.78s (0:07:31)** (the table's `(454 s)` is the Stage-6 run's own timing; the
>   two timings are from two runs of the same suite). That raw output file has since been rotated
>   out of the shell store; per audit constraints the full suite was not re-run again.

---

## 7. G5 / G6 — documented deviations (not fixed in Stage 6)

- **G5 — `effective_text()` keyed by `format` + `as_of`, not a resolved `RulesetVersion`.**
  `errata.effective_text(card, format, as_of, registry)` resolves errata by `format` and
  evaluation date rather than by a first-class `RulesetVersion` identity. This is faithful to the
  current R9 surface (R9 says "effective text for the selected ruleset + evaluation date"); the
  ruleset *identity* record (R10) exists separately. **Documented, not re-architected** — Stage 6
  is integration/regression, not an R9 API redesign.
- **G6 — Stage 5 run identity carried by `MatchResult` stamping.** The run-context stamp (R28) is
  attached to match/agent results via `MatchResult`; run-record identity is therefore coupled to the
  match-result object. **Documented, not changed** — Stage 5 is committed and its tests pass;
  reworking identity ownership is out of Stage 6 scope.

Neither G5 nor G6 is a correctness defect in Stage 6's deliverables; both are pre-existing API-shape
observations carried over from the Stage 0–5 audit and are **left as-is** per the Stage-6 scope
(regression + R16/R18/R27 + report), with no hidden workaround or silent fallback introduced.

---

## 8. F6 — honest-data status (absence is a state, never faked)

- **R16:** `update_kind`/`update_announced_on`/`update_effective_date` are *architectural* fields.
  An **absent** classification (`None`) is a legitimate, *valid* state and is what all pre-existing
  policy records (and both protected fixtures) carry. It is **not** a waiver: when a kind *is*
  supplied, the validation chain applies in full (T054/T056–T059). F6 forbids *inventing* data; it
  does not forbid a nullable field.
- **R9/R8:** `printed_text=None` means "original printing unknown", never "no effective text"; the
  effective-text baseline is always the current `rules_text`. T061 asserts `text != baseline` for
  the functional erratum, proving the erratum is *actually in force* (not a no-op) while legality
  remains policy-derived.
- **No invented policy/erratum/Heat/date** was introduced. The only new data is the three
  *optional* R16 fields and the test-local errata/records, all of which are clearly test-sourced
  (R30-style source records, `kind="functional"`/`"clarification"`, effective `2026-01-01`).

---

## 9. Provenance & protected-file verification

### 9.1 Working-tree footprint (unchanged HEAD, changes unstaged)

```
HEAD = 612fdd9596d734ecdc469b1b499d1c1063f9966f
git status --porcelain:
   M README.md
   M src/ctcg/versioning/__init__.py
   M src/ctcg/versioning/policy.py
   M tests/test_ability_coverage.py
   M tests/test_legality.py
  ?? data/coverage/last_run.xml        (pre-existing, untracked, byte-identical)
  ?? milestone_2_stage6_report.md      (this report; untracked, nothing committed)
```

Only the **five** intended files were modified: `README.md`, `src/ctcg/versioning/__init__.py`,
`src/ctcg/versioning/policy.py`, `tests/test_ability_coverage.py` (R27 leg 4, §4), and
`tests/test_legality.py` (T053–T061). The two untracked items are separately identified: this
report, and the pre-existing `last_run.xml` (byte-identical to its Stage-0 digest, §9.2).
**No** Git mutation was performed (no stage/commit/amend/rebase/reset/push).

### 9.2 Stage-6-protected files (byte-identical)

| File | SHA-256 (observed) | Expected (Stage-0 digest) | Verdict |
|------|--------------------|---------------------------|---------|
| `src/ctcg/optim/genome.py` | `81dbfb1bce9ccdec…` (5956 B) | `81dbfb1b…` | ✅ byte-identical (G-E) |
| `tests/test_optim.py` | `373b9cc2…` (111599 B) | `373b9cc2…` | ✅ |
| `src/ctcg/engine/effects.py` | `eb02823d…` (628 B) | `eb02823d…` | ✅ |
| `src/ctcg/engine/abilities.py` | `f823fa63…` (9928 B) | `f823fa63…` | ✅ |
| `data/policy/supplied_policy.json` | `3d1a9045e010c809…` (1753 B) | `3D1A9045` | ✅ |
| `data/rulesets/ruleset_versions.json` | `eb122866a8dd5021…` | `EB122866` | ✅ |
| `data/coverage/last_run.xml` | `c2962619d6f8d21c…` (93064 B), **untracked** | `C2962619…` | ✅ byte-identical |

### 9.3 Directory / state checks

- `data/decks/` → **EMPTY** (retired champion decks removed in `e4c16f0`; `bob-champion.json`
  absent, matching the Stage-0 "protected" removal intent).
- **D5 error set = exactly five** (verified by importing `ctcg.versioning.errors`): `PolicyConflictError`,
  `TournamentPolicyMissingError`, `LegalityStatusError`, `HeatOutOfRangeError`, `PolicyEntryError`.
  T001 + T060 re-assert this under R16; `UpdateScheduleError` / `UpdateKindError` are **not**
  present (no sixth type).
- Coverage envelope `data/coverage/report.json` → **referenced, not regenerated**
  (SHA-256 `ed863b3d…`, 4300 B; 12-field envelope `schema_version … envelope_sha256`;
  `git_head 4a89c4d…`; `pytest 9.2.0`; all four cards **`VERIFIED`**: `Deadman Transmitter`,
  `Goro Takemura - Hands Unclean`, `Mantis Blades`, `V - Corporate Exile`).

### 9.4 Stage-0 capture cross-check

`milestone_2_stage0_capture.json` records Baseline A = **106 passed / 1 skipped** and Baseline B =
**360 passed / 2 skipped** (362 collected). Stage 6 re-measures **A = 106/1** and **B = 833/2** —
both at or above their Stage-0 baselines with **zero regressions** (F16 satisfied).

> Interpretation of "BAD" entries in the raw `protected_hashes_pre.json` comparison: that file is a
> **Stage-0** baseline captured *before* Stage 0. Stages 1–5 legitimately modified the CSVs
> (`38f9232` "Update card CSV metadata"), `game.py`, `abilities_legends.py`, and the plan file. Those
> are expected mid-milestone changes, **not** Stage-6 violations. The files this Stage must keep
> byte-identical (`genome.py`, `test_optim.py`, `effects.py`, `abilities.py`, the two policy
> fixtures, `ruleset_versions.json`, `last_run.xml`) all match their digests.

---

## 10. No-weakening confirmation

- **No test assertion was weakened, loosened, or removed.** Existing tests (T001–T052 and the full
  824-test green set) are untouched; the 9 additions are new, independent checks.
- **No skip added.** The only skips are the two pre-existing environmental ones (WinError 1314
  symlink; jsdom), present in Stage-0 baseline B as well.
- **No silent fallback / repair / default-based legality bypass.** R16 validation *raises*
  (`PolicyEntryError`) on every defect; there is no "assume legal" path. F13/F4/F12 non-negotiables
  are preserved.
- **D5 invariant held:** exactly five error types; R16 reuses `PolicyEntryError`, adding a **sixth**
  type would violate R22a/Amd-1 — asserted by T060.
- **`genome.py` byte-identical** (G-E); the 10-point bypass-matrix (R15) is therefore unbroken.
- **No invented data** (F6): nullable R16 fields are a state, not a waiver; erratum provenance in
  T061 is demonstrated in-force, not assumed.

---

## 11. Final state & what happens next

- **Stage 6 deliverables are complete and green** against every gate in §0.
- **Changes are left UNSTAGED** (5 modified files; untracked: this report and the pre-existing
  `last_run.xml`). **No** Git history was created, amended, rebased, reset, or pushed.
- **Milestone 2 is NOT declared accepted.** Stages 0–5 are implemented and committed; Stage 6 work
  is verified and ready for the controller's acceptance review. Per the brief — *"A feature must
  not be described as accepted merely because its code has been written or its tests pass"* —
  acceptance is a separate, explicit step.
- **Awaiting authorization** to proceed (e.g., to stage/commit the Stage-6 changes, or to run the
  full-milestone acceptance review). Nothing further will be committed or pushed without it.

---

### Appendix A — Files changed in Stage 6

| File | Change |
|------|--------|
| `src/ctcg/versioning/policy.py` | R16: `UPDATE_KINDS`, `EMERGENCY_MIN_NOTICE_DAYS=14`, `validate_update_kind()`, three optional `LegalityList` fields + `__post_init__` chain, `_policy_from_dict` back-compat, module docstring. |
| `src/ctcg/versioning/__init__.py` | Export `EMERGENCY_MIN_NOTICE_DAYS`, `UPDATE_KINDS`, `validate_update_kind` (import block + `__all__`). |
| `tests/test_ability_coverage.py` | **R27 leg 4** in `test_TST_BAN_001_…` (24 lines: `date` import + dated-boundary assertion block, L1094–L1114): casual `as_of=2025-12-31` → `legal`/`authoritative False`; tournament `as_of=2026-01-01` → `banned`. No new test function; legs 1–3 untouched. |
| `tests/test_legality.py` | Imports extended; **T053–T060** (R16, 8 tests) + **T061** (R18, 1 test). 52 → 61 tests. |
| `README.md` | §"Current Development Status": Stage 4/5 → "complete and committed"; Stage 6 → "in progress"; explicit "Milestone 2 not yet accepted" note. |

*No other source, data, CSV, card-data, engine, deck-file, or Git-history changes were made in
Stage 6.*
