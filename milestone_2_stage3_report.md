# Milestone 2 — Stage 3 Report (Legality policy + NCMW, R11–R22)

**Recorded:** 2026-12-22 (UTC) · **Repo:** `c:\source\CyberpunkTCGOptimizer` · **Plan:** `milestone_2_plan_v1.md` (amended per its log)
**Evidence directory (outside the working tree):** `C:\Users\spenc\AppData\Local\Temp\opencode\cyberpunk_tcg_m2_stage3`
**Stage-0 baselines (F16, recorded not assumed):** A = 107 collected (106P/0F/1S) · B = 362 collected (360P/0F/2S)

## 0. Scope adherence

Stage 3 ONLY, per plan L924–944, L1063–1182, PASS L1254–1283:
- **Stage 4 NOT started** (no `coverage/`, no `ability_spec.json`, no `test_ability_coverage.py`).
- No staging / commit / push — Git history untouched (HEAD unchanged: `e4c16f0`).
- `src/ctcg/optim/genome.py` **byte-identical** to its Stage-0 digest (verified post-run, §9).
- No changes to `value_v4.json`, `docs/RULES_SPEC.md`, `data/decks/` (stays file-less, Amd-9), or the four CSV working copies.
- No weakening or skipping of any test (no `-x`, no deselection, no `skip`/`xfail` edits).
- One environment workaround only, identical to Stage 0: pytest `--basetemp` redirect (stale `pytest-current` reparse point with a corrupted ACL breaks the default temp root).

## 1. Git state at Stage 3 (uncommitted working tree)

| Item | Value |
|---|---|
| HEAD | `e4c16f04e275848fca9bef4e52778470105f191a` — "Update README and remove retired champion deck files" (2026-12-21) — **unchanged by Stage 3** |
| Modified tracked (Stage 3) | `src/ctcg/cards/deckio.py`, `src/ctcg/optim/optimiser.py`, `src/ctcg/sim/match.py`, `src/ctcg/versioning/__init__.py`, `src/ctcg/versioning/errors.py` |
| Modified tracked (NOT Stage 3 — pre-existing working copy) | `data/Legend.csv`, `data/Unit.csv`, `data/Gear.csv`, `data/Program.csv` (Stage-1/2 R7 working-copy), `milestone_2_plan_v1.md` (amendment log) |
| Untracked (Stage 3, new) | `src/ctcg/versioning/policy.py`, `src/ctcg/legality/` (`__init__.py`, `ncmw.py`, `service.py`), `data/policy/synthetic_policy.json` (9,984 B), `data/policy/supplied_policy.json` (1,753 B), `tests/test_legality.py` (650 lines, 44 tests), `tests/test_ncmw.py` (255 lines, 9 tests) |

## 2. Stage-3 implementation surface (what exists, where)

| Component | File(s) | Role |
|---|---|---|
| Five D5 errors | `src/ctcg/versioning/errors.py` L78–125 | `PolicyConflictError`, `TournamentPolicyMissingError` (reasons `NO_APPLICABLE_RECORD`/`NO_VERIFIED_RECORD`), `LegalityStatusError`, `HeatOutOfRangeError`, `PolicyEntryError` — all subclass `VersioningError`; **no sixth** (R22a/Amd-1) |
| Policy records | `src/ctcg/versioning/policy.py` | `LegalityEntry` (strict field validation), `LegalityList` (applicability, tie-break, conflict detection), `load_policy_file` |
| NCMW model | `src/ctcg/legality/ncmw.py` | `NcmwEntry` (frozen; `current_heat` ∈ {1,2,3}, status ⊆ {legal,banned,restricted}), `HeatChange`, `validate_heat` (rejects 0/4/bool/non-int), `validate_ncmw_status` (R14–R17) |
| Resolver + gates | `src/ctcg/legality/service.py` | `LegalityService` (contexts `TOURNAMENT`/`CASUAL_UNRESTRICTED`/`STRUCTURAL_ONLY`, `is_legal`, `max_copies`, `preview_changes`, `scoped_card_db`, `classify_rejection`), `LegalityResolution` (disclosure invariants), `DeckRejection` (result value, **not** an exception), `DeckRejectedError` (plain `Exception` carrier, **not** a `VersioningError`) |
| Chokepoint gates (R15, F12) | `deckio.py` (import/export), `sim/match.py` (`play_match`), `optim/optimiser.py` (`Config.run_context`, `evaluate_task` 10/11-tuple) | all new parameters optional with deferred imports — legacy callers unchanged |
| Fixtures | `data/policy/synthetic_policy.json` (12 records), `data/policy/supplied_policy.json` (1 §3.2 record, unverified) | Amd-5/Amd-6 coverage obligations (verified by `check_fixtures.py`, §8) |

## 3. Baselines (F16 — recorded, not assumed)

### 3.1 Baseline A — 1C optimiser suite (`tests/test_optim.py`)

| | |
|---|---|
| Command | `.venv\Scripts\python.exe -m pytest tests/test_optim.py -q -rs --basetemp="C:\Users\spenc\AppData\Local\Temp\opencode\pytest_a_s3"` |
| Stage-0 baseline (F16, from Stage-0 report §3) | 107 collected = 106P / 0F / 1S |
| Stage-3 re-run (this session, fresh) | **106 passed, 1 skipped** (107 collected) — matches baseline A exactly |
| Skip (pre-existing, environment) | `tests\test_optim.py:1423` — symlink privilege (WinError 1314), identical to Stage 0 |
| Evidence | `stage3_test_output_baselineA.txt` + `stage3_baselineA_exit.txt` (evidence dir) |

### 3.2 Baseline B — complete repository suite

The Stage-0 recorded baseline B = **362 collected (360P / 0F / 2S)** predates Stage 1/2 test growth (most notably `tests/test_versioning.py`, 188 tests, a new Stage-2 file), so the *current* tree collects more; §3.4 reconciles 362 → 626.

**Fresh Stage-3 run (recorded in the evidence dir):**

| Run | Result |
|---|---|
| `.venv\Scripts\python.exe -m pytest -q -rs --basetemp=...\pytest_s3full` | exit 1 — **2 failed, 622 passed, 2 skipped in 391.84s** (626 collected) |

Skips (2, both pre-existing, environment — identical pair to Stage 0 §5):
1. `tests\test_optim.py:1423` — symlink privilege (WinError 1314).
2. `tests\test_ui.py:153` — jsdom not installed.

The 2 failures are **both the same pre-existing Stage-1/2 data desync**, documented and proven not Stage-3 in §3.3. Evidence: `stage3_test_output_full.txt` + `stage3_full_suite_exit.txt`.

### 3.3 The 2 baseline-B failures — proven pre-existing (NOT Stage 3)

Both failures concern one card — the Jackie Welles Legend — and a working-copy CSV rename from Stage 1/2:

| # | Failing test | Symptom |
|---|---|---|
| 1 | `tests\test_units.py::test_every_unit_and_legend_with_text_is_implemented` | DB card `Jackie Welles - Pour One Out **For Me**` (working-copy CSV) has no `ABILITIES` entry → `missing` contains the card |
| 2 | `tests\test_legends.py::test_jackie_pour_one_out_adjusts_down_and_draws_on_new_min` | test passes the SHORT name `Jackie Welles - Pour One Out`; `CardDB.get(SHORT)` → `None` → `CardInst(card=None)` → `game.py:228` `AttributeError: 'NoneType' object has no attribute 'full_name'` |

**Root cause:** the working-copy `data/Legend.csv` renames the card `Jackie Welles - Pour One Out` → `Jackie Welles - Pour One Out For Me` (visible in `git diff` as a `-`/`+` pair; `git show HEAD:data/Legend.csv` still has the SHORT name). The engine ability registry still keys the SHORT name: `src/ctcg/engine/abilities_legends.py:108` — `reg("Jackie Welles - Pour One Out", ...)`. Hence: the renamed DB card has no registry entry (failure 1), and the SHORT name the test uses resolves to no DB card (failure 2).

**Proof Stage 3 is not involved:**
- `git status --porcelain` (evidence: `stage3_git_status.txt`): none of `tests/test_units.py`, `tests/test_legends.py`, `tests/helpers.py`, `data/Legend.csv`, or any engine file (`abilities*.py`, `game.py`, `loader.py`) is a Stage-3 modification; the Stage-3 change set is exactly the set in §1.
- The failing tests and their imports do not import any Stage-3 module (`ctcg.legality` / `ctcg.versioning.policy`) — grep-verified clean.
- Working-copy CSV mtime **2026-12-21 21:49 UTC** (Stage-1/2 window) is earlier than the earliest Stage-3 file write (**2026-12-22 00:28 UTC**).
- Diagnostic script `diag_jackie.py` (evidence: `stage3_diag_jackie.txt`, exit 0) prints: DB has the FULL name (not SHORT); registry has the SHORT name (not FULL); `CardDB.get(SHORT)` → `None`.

**Disposition:** left in place and documented — per the "no weakening/skipping of tests" discipline and Stage-3 scope (R11–R22 only). Fixing the Stage-1/2 rename desync is out of Stage-3 scope.

### 3.4 362 → 626 reconciliation (collected, fresh `--collect-only -q`)

| File | Tests | Source |
|---|---:|---|
| `tests/test_versioning.py` | 188 | Stage 2 (new file) |
| `tests/test_optim.py` | 107 | pre-existing (baseline A — unchanged count) |
| `tests/test_units.py` | 50 | pre-existing file (Stage-1/2 growth) |
| `tests/test_programs.py` | 49 | pre-existing file (Stage-1/2 growth) |
| `tests/test_legality.py` | 44 | **Stage 3 (new)** |
| `tests/test_gear.py` | 28 | pre-existing file (Stage-1/2 growth) |
| `tests/test_engine.py` | 24 | pre-existing file |
| `tests/test_eddie.py` | 23 | pre-existing file |
| `tests/test_legends.py` | 22 | pre-existing file |
| `tests/test_audit.py` | 20 | pre-existing file |
| `tests/test_ai.py` | 16 | pre-existing file |
| `tests/test_cards.py` | 15 | pre-existing file |
| `tests/test_match.py` | 13 | pre-existing file |
| `tests/test_ui.py` | 10 | pre-existing file |
| `tests/test_ncmw.py` | 9 | **Stage 3 (new)** |
| `tests/test_tune.py` | 8 | pre-existing file |
| **Total** | **626** | |

**Decomposition:** 626 = 362 (Stage-0 B) + **188** (Stage-2 `test_versioning.py`) + **53** (Stage-3: 44 `test_legality.py` + 9 `test_ncmw.py`) + **23** (Stage-1/2 growth in pre-existing files; the per-file Stage-0 split was not itemised in the Stage-0 report, so this residual is derived: 626 − 362 − 188 − 53 = 23).

## 4. R11–R22 test matrix — 53 tests, all green

**Run (evidence: `stage3_test_output_53.txt`):** `.venv\Scripts\python.exe -m pytest tests/test_legality.py tests/test_ncmw.py -q -rs` → **53 passed in 0.57s**, exit 0.

### 4.1 `tests/test_legality.py` (T001–T044)

| Test | Requirement (plan line) |
|---|---|
| `T001_raised_d5_set_is_exactly_five` | D5 set exactly five, no sixth (L1084, R22a/Amd-1) |
| `T002_deck_rejection_is_not_a_d5_error` | `DeckRejection` asserted **not** a sixth D5 error type (L1109, R22d/Amd-10) |
| `T003_tournament_policy_missing_carries_machine_readable_reason` | `reason` is a machine-readable field, asserted on the field not message text (L1089–1092) |
| `T004_all_six_legality_statuses_accepted` | six-value status domain (R13) |
| `T005_status_value_outside_domain_is_legality_status_error` | out-of-domain status ⇒ `LegalityStatusError` (L1103) |
| `T006_missing_status_field_is_policy_entry_error` | missing status **field** ⇒ `PolicyEntryError` (L1104–1105, L1112) |
| `T007_illformed_effective_date_is_policy_entry_error` | ill-formed effective date ⇒ `PolicyEntryError` (L1111) |
| `T008_derived_with_empty_derived_from_is_rejected` | `derived` requires non-empty `derived_from` (L1096) |
| `T009_copy_limit_must_be_positive_int` | invalid copy-limit ⇒ `PolicyEntryError` (L1105) |
| `T010_effective_before_announcement_is_policy_entry_error` | `SourceRecord` failing R30/§3.2 ⇒ `PolicyEntryError` (L1105) |
| `T011_tournament_no_applicable_record_raises_no_applicable` | `NO_APPLICABLE_RECORD` (L1089) |
| `T012_tournament_no_verified_record_raises_no_verified` | `NO_VERIFIED_RECORD` (L1090) |
| `T013_conflation_guard_per_record_conflicting_never_raises_conflict` | per-record `conflicting` ≠ cross-record `PolicyConflictError` (L1097–1098) |
| `T014_cross_record_conflict_detected_before_verification_filtering` | contradiction raises even with unverified/derived records (L1099–1102) |
| `T015_conflicting_copy_limits_are_a_conflict` | copy limit 1 vs 2 ⇒ `PolicyConflictError` (L1116–1117) |
| `T016_same_ruling_different_source_is_not_a_conflict` | same ruling, different rationale/source ⇒ succeeds (L1115–1116) |
| `T017_tiebreak_ordering_and_independence` | deterministic tie-break; declaration-order independence (L1118–1125, Amd-15) |
| `T018_casual_without_records_permits_all_labelled_provisional` | casual permits all, disclosure (L1079–1080) |
| `T019_structural_only_is_independent_of_policy` | structural-only independent of tournament policy (L1080–1082) |
| `T020_authoritative_only_tournament_and_verified` | `authoritative` iff tournament+verified (L1126–1130) |
| `T021_derived_stays_provisional_with_derived_from_preserved` | derived provisional, `derived_from` preserved, never promoted (L1094–1096) |
| `T022_all_four_verification_statuses_accepted` | all four `verification_status` values (L1093–1094) |
| `T023_effective_date_replacement_fixture_and_in_memory` | effective-date replacement; future ban not early; historical preserved (L1136–1138) |
| `T024_max_copies_follows_the_ruling` | copy restriction enforced without treating as banned (L1068) |
| `T025_preview_changes_lists_only_future_unwithdrawn_changes` | scheduled future changes only (R22 preview) |
| `T026_format_specific_applicability` | format-specific application (L1144, R17) |
| `T027_review_metadata_is_informational_never_a_conflict` | review-status vs confirmed-change distinction (L1142, R14/R16) |
| `T028_rotation_fields_present_but_inert` | rotation present but not applied (L1144, R19) |
| `T029_supplied_policy_is_unverified_and_fails_tournament_gate` | §3.2 baseline as real dated record, unverified (L1145, R21; Amd-5) |
| `T030_banned_card_is_tournament_illegal_banned_card` | banned ⇒ `TOURNAMENT_ILLEGAL`/`BANNED_CARD` (L1106–1107) |
| `T031_restricted_over_copy_is_copy_limit_not_banned` | over-copy ⇒ `COPY_LIMIT_EXCEEDED`, not banned (L1108) |
| `T032_unknown_card_is_unknown_in_every_context` | `UNKNOWN_CARD` in every context (L1109) |
| `T033_structural_violations_rejected_in_casual_and_structural` | structural violation ⇒ `STRUCTURALLY_INVALID` (L1135) |
| `T034_casual_and_structural_report_do_not_enforce` | casual reports legality, does not fail on absent policy (L1079–1080) |
| `T035_tournament_missing_policy_never_degrades_at_gate` | tournament never degrades to structural-only (L1077–1078) |
| `T036_tournament_conflict_propagates_from_gate` | conflict propagates through the gate (L1099–1102) |
| `T037_not_legal_for_format_is_format_incompatible` | format-incompatibility category (R22d domain) |
| `T038_deckio_gate_rejects_banned_and_history_unchanged_without_gate` | `deckio` import typed rejection; historical path unchanged (L1073–1075, R22h/Amd-14) |
| `T039_play_match_run_context_gate` | `play_match` rejected in tournament, usable in casual (L1075–1076) |
| `T040_evaluate_task_10_and_11_tuples` | `evaluate_task` chokepoint; 10/11-tuple compatibility (L1075) |
| `T041_optimiser_run_context_scopes_the_db_and_never_degrades` | GA policy-scoped `CardDB`; never degrades (L1069–1072, F13) |
| `T042_scoped_card_db_rules` | policy scope applied to the `CardDB` input (L927–929) |
| `T043_genome_repair_never_reintroduces_removed_cards_over_scoped_db` | `genome.repair` refill over scoped DB (L1071) |
| `T044_deckgen_over_scoped_db_never_selects_removed_cards` | `deckgen.legal_pool`/`random_deck` over scoped DB (L1070) |

### 4.2 `tests/test_ncmw.py` (T101–T109)

| Test | Requirement (plan line) |
|---|---|
| `T101_heat_domain_is_exactly_one_two_three` | Heat strictly {1,2,3}; 0/4 rejected `HeatOutOfRangeError` (L1139–1140, R14) |
| `T102_ncmw_status_subset_is_legal_banned_restricted` | NCMW status subset (R14–R17) |
| `T103_ncmw_entry_is_frozen_and_heat_is_confidence_metadata_only` | heat is confidence metadata only (R14) |
| `T104_ncmw_entry_field_failures_are_policy_entry_error` | `PolicyEntryError` scope (L1111–1114, R22e/Amd-11) |
| `T105_heat_change_endpoints_are_in_domain_and_dated` | heat history endpoints in-domain and dated (L1141) |
| `T106_heat_history_and_rationale_and_source_are_preserved_never_invented` | rationale + source preserved, no invented rationale (L1141, R14) |
| `T107_announced_review_is_distinct_from_a_confirmed_change` | announced review ≠ confirmed change (L1142, R14/R16) |
| `T108_ncmw_entry_supports_format_specific_applicability` | format-specific applicability (L1144, R17) |
| `T109_ncmw_failures_use_the_d5_error_set_not_a_sixth` | NCMW failures use the D5 set, no sixth (L1084–1088) |

## 5. D5 error set — exactly five, all exercised, no sixth (R22a, Amd-1/Amd-7)

**Code fact** (verified at runtime this session): `src/ctcg/versioning/errors.py` adds exactly five `VersioningError` subclasses — `PolicyConflictError`, `TournamentPolicyMissingError`, `LegalityStatusError`, `HeatOutOfRangeError`, `PolicyEntryError`; `all(issubclass(e, VersioningError))` → True; count → 5. `DeckRejection` is a frozen result dataclass (never an exception); `DeckRejectedError` is a plain `Exception` carrier of `.rejection`, **not** a `VersioningError` (R22d/Amd-10).

| D5 error | Raised/verified by |
|---|---|
| `PolicyConflictError` | T014, T015 (copy 1 vs 2), T036 (propagates through gate); negative control T016 (same ruling ≠ conflict) |
| `TournamentPolicyMissingError` — `NO_APPLICABLE_RECORD` | T011, T035 (gate), T041 (Optimiser construction) |
| `TournamentPolicyMissingError` — `NO_VERIFIED_RECORD` | T012, T029 (supplied §3.2 policy fails the tournament gate) |
| `LegalityStatusError` | T005 (status value outside the six-value domain) |
| `HeatOutOfRangeError` | T101 (0 and 4 rejected; 1/2/3 accepted) |
| `PolicyEntryError` | T006 (missing status field), T007 (ill-formed date), T008 (empty `derived_from`), T009 (copy limit), T010 (effective < announced), T104 (NCMW field failures) |

**No-sixth assertions:** T001 (raised D5 set is exactly five), T002 (`DeckRejection` is not a D5 error), T109 (NCMW failures stay inside the D5 set). Applying an *unverified* policy is asserted not to be its own error type — it surfaces as `TournamentPolicyMissingError(NO_VERIFIED_RECORD)` in tournament (T012/T029) and as a labelled provisional result in casual/structural (T018/T021).

## 6. Banned-card lifecycle at every verified chokepoint (R15, F12) + contexts (F13)

One structurally-valid deck containing the banned card, one tournament `LegalityService`, five chokepoints (plan L1069–1076, L927–929):

| Chokepoint | Banned card in tournament | Casual / legacy path | Evidence |
|---|---|---|---|
| `LegalityService.classify_rejection` (gate) | `DeckRejection` `TOURNAMENT_ILLEGAL` / `BANNED_CARD`, card in `offending_cards` | casual-unrestricted & structural-only: **accepted** (legality reported, not enforced) | T030, T034 |
| `deckio` import (`deck_from_dict`) | typed `DeckRejectedError`, never silently repaired | without gate: historical behaviour unchanged | T038 |
| `deckio` **tournament-submission export** (`save_decks`/`deck_to_dict` with service) | typed `DeckRejectedError` (`TOURNAMENT_ILLEGAL`/`BANNED_CARD`) | **labelled casual/historical artifact export permitted** — `save_decks(..., label="casual-artifact")` round-trips, label preserved in file | T038 (never conflated, F12) |
| `sim.match.play_match` | `DeckRejectedError` before any game is scored | no `run_context` → historical: the match simply plays | T039 |
| `optim.optimiser.evaluate_task` | 11-tuple (with service): `DeckRejectedError` | 10-tuple: exactly the previous behaviour — plays | T040 |
| GA `CardDB` input (pool + `genome.repair` refill + `genome.mutate` Legend op) | banned card absent from `opt.db.by_full_name` / `.cards`; `genome.py` untouched | n/a — scoping is input-side, so `genome.py` stays byte-identical | T041, T042, T043, T044 |

**F13 (no silent degradation, no RAM-only default):** tournament + missing policy raises `TournamentPolicyMissingError` at the gate (T035) and at `Optimiser` construction (T041) — it never degrades to structural-only; structural-only context is independent of tournament policy and its results are labelled structural-only, never tournament-legal (T019); no tournament code path defaults to RAM-only (gate design: tournament without a resolvable verified policy raises — `scoped_card_db` F13 rule, T042).

## 7. Chokepoint verification (fresh run, this session)

`check_chokepoints.py` (evidence: `stage3_chokepoints.txt`, exit 0):

```
1. classify_rejection ok
2. deckio gates ok
3. play_match gate ok (banned deck blocked; legacy plays)
4. Optimiser scope ok
5. evaluate_task gate ok
ALL CHOKEPOINT CHECKS PASSED
```

All new gate parameters are optional with deferred imports — legacy callers (10-tuple `evaluate_task`, no-`service` `deckio`, no-`run_context` `play_match`, bare `Optimiser`) keep their exact historical behaviour, as asserted in T038–T041.

## 8. Policy fixtures — Amd-5 / Amd-6 obligations (fresh run, this session)

`check_fixtures.py` (evidence: `stage3_fixtures.txt`, exit 0):

```
A supplied tourn  : raised TournamentPolicyMissingError
B supplied card   : raised TournamentPolicyMissingError
C supplied casual : ok provisional unverified
D preview_changes : ok (SYN-FB-BAN scheduled)
E order-independence: ok; representative: SYN-LEGAL-003
ALL FIXTURE CHECKS PASSED
```

| Obligation | Fixture state |
|---|---|
| **Amd-6** `synthetic_policy.json` (12 records) | all four `verification_status` values present; ≥1 `derived` with non-empty `derived_from`; ≥1 per-record `conflicting` that is never treated as verified; a cross-record contradiction pair; a `NO_APPLICABLE_RECORD` case; a `NO_VERIFIED_RECORD` case; an effective-date replacement pair; a future-ban pair (`SYN-FB-BAN`) — future ban is scheduled (preview_changes) but not applied before its effective date |
| **Amd-5** `supplied_policy.json` (1 record) | single §3.2 baseline record, `unverified`, cites the in-repo brief (no invented URL), no `derived`; fails the tournament gate (A/B above), passes casual as labelled provisional unverified (C) |
| Tie-break fixture | same ruling, different source — representative `SYN-LEGAL-003` wins by lexicographic `record_id` regardless of declaration order (E; also T017) |

## 9. Protected-file audit (Stage-0 digests → Stage-3 end state)

`verify_protected.py` (evidence: `stage3_verify_protected.txt`):

| File | Stage-3 status |
|---|---|
| `src/ctcg/optim/genome.py` | **OK — byte-identical** (the Stage-3-protected 1C regression guard) |
| `tests/test_optim.py`, `src/ctcg/engine/effects.py`, `abilities.py`, `abilities_legends.py` | OK — byte-identical |
| `milestone_1c_plan_v58.md`, `milestone_1c_plan_v59.md` | OK — byte-identical |
| `data/Legend.csv`, `Unit.csv`, `Gear.csv`, `Program.csv` | MISMATCH vs Stage-0 digest — **pre-existing Stage-1/2 R7 working-copy** (`set_id`/`card_number` columns + the Jackie rename); mtimes 2026-12-21 21:49–21:59 UTC, before any Stage-3 write; **untouched by Stage 3** (not in the §1 change set) |
| `src/ctcg/engine/game.py` | MISMATCH — Stage-1 change (52,053 B vs 51,914 B), not Stage 3 |
| `milestone_2_plan_v1.md` | MISMATCH — amendment-log additions only (permitted by the plan's own log) |
| `data/decks/bob-champion.json` | MISSING — retired by HEAD commit `e4c16f0` ("remove retired champion deck files"), per Amd-9; `data/decks/` contains no deck files, as required |

**Net:** every deviation from the Stage-0 digest is attributable to Stages 0–2 or the Amd-9 retirement; **none is a Stage-3 modification**. The one file Stage 3 is bound to keep byte-identical — `genome.py` — is OK.

## 10. Stage-3 PASS criteria (plan L1254–1283) — checklist

| PASS criterion (plan L1254–1283) | Status | Evidence |
|---|---|---|
| All R11–R22 tests green + existing suite green | ✅ 53/53 green; full suite 622 passed — the only 2 failures proven pre-existing Stage-1/2 desync | §3.2–3.4, §4 |
| Banned card functional in casual, rejected in sanctioned — incl. GA via **policy-scoped `CardDB`** (covering `genome.mutate` Legend op) and `deckio` import | ✅ | §6 (T030/T034, T038–T044) |
| **Tournament-submission export** of illegal deck rejected; **labelled casual/historical artifact export** permitted, never conflated (F12) | ✅ | T038 (§6) |
| Tournament missing policy ⇒ `TournamentPolicyMissingError` (`NO_APPLICABLE_RECORD`/`NO_VERIFIED_RECORD`, R22a/Amd-1); never degrades to structural-only; no RAM-only default; legacy structural tests under labelled structural-only (F13) | ✅ | T011/T012/T019/T035/T041/T042 (§5–§6) |
| All five D5 errors exercised, **no sixth**, `DeckRejection` never an exception; unverified-policy case covered (R22a/Amd-7) | ✅ | §5 (T001/T002/T012/T029, T109) |
| All four verification statuses exercised; `derived` only provisional, `derived_from` preserved; per-record `conflicting` surfaced, never verified (R22b/R22c, Amd-3/Amd-7) | ✅ | T013/T014/T021/T022 (§8) |
| Deck-rejection carrier: banned ⇒ `TOURNAMENT_ILLEGAL`/`BANNED_CARD`; over-copy ⇒ `COPY_LIMIT_EXCEEDED` (not banned); unknown ⇒ `UNKNOWN_CARD` in every context; asserted not a sixth D5 (R22d/Amd-10) | ✅ | T002, T030–T033, T037 |
| `PolicyEntryError` scope assertions incl. `LegalityStatusError`/`HeatOutOfRangeError` boundaries (R22e/Amd-11) | ✅ | T005–T010, T101, T104 |
| Same-ruling/different-metadata succeeds; ruling disagreements conflict (R22f/Amd-12) | ✅ | T015, T016 |
| Deterministic tie-break (equal dates ⇒ lexicographically smallest `record_id`; order-independent; contradiction ⇒ `PolicyConflictError` regardless of verification) (R22f/Amd-15) | ✅ | T017 + fixture check E (§8) |
| `LegalityResolution` disclosure invariants (non-verified never represented as verified; `authoritative` iff tournament+verified) (R22g/Amd-13) | ✅ | T018, T020, T021 |
| Import-boundary propagation (`TournamentPolicyMissingError` unchanged through `deckio`, distinct from `DeckRejection`) (R22h/Amd-14) | ✅ | T038 |
| Future ban not early; effective-date replacement; historical legality preserved | ✅ | T023 + fixture check D (`SYN-FB-BAN`) |
| Heat strictly {1,2,3}; Heat 0 and 4 rejected with `HeatOutOfRangeError` (R14, U4) | ✅ | T101 |
| §3.2 baseline as real dated record (unverified, Amd-5); no invented statuses | ✅ | T029 + fixture checks A–C (§8) |

## 11. Environment workarounds, evidence inventory, disposition

**Workaround (identical to Stage 0):** pytest `--basetemp` redirect (a corrupted ACL on the default temp root's `pytest-current` reparse point breaks the default root); no effect on test results.

**Evidence inventory** — `C:\Users\spenc\AppData\Local\Temp\opencode\cyberpunk_tcg_m2_stage3\`:

| File | Contents |
|---|---|
| `stage3_test_output_53.txt` | 53/53 Stage-3 tests, `53 passed in 0.57s` |
| `stage3_test_output_baselineA.txt` / `stage3_baselineA_exit.txt` | fresh baseline-A run (test_optim.py) |
| `stage3_test_output_full.txt` / `stage3_full_suite_exit.txt` | fresh full suite: `2 failed, 622 passed, 2 skipped in 391.84s` |
| `stage3_chokepoints.txt` | `ALL CHOKEPOINT CHECKS PASSED` |
| `stage3_fixtures.txt` | `ALL FIXTURE CHECKS PASSED` |
| `stage3_diag_jackie.txt` | exit 0 — proves both baseline-B failures are the Stage-1/2 rename desync |
| `stage3_verify_protected.txt` | protected-file digests (genome.py OK; deviations explained §9) |
| `stage3_git_status.txt` / `stage3_git_head.txt` | working-tree change set; HEAD `e4c16f0` unchanged |
| `check_chokepoints.py`, `check_fixtures.py`, `diag_jackie.py`, `verify_protected.py` | the scripts themselves (`C:\Users\spenc\AppData\Local\Temp\opencode\`) |

**Disposition:** Stage 3 **PASS** per plan L1254–1283 (with the two pre-existing, non-Stage-3 baseline-B failures documented per the no-weakening discipline). All changes left **uncommitted** (no staging/commit/push). **Stops here — Stage 4 (R23–R27 ability coverage) not started.**
