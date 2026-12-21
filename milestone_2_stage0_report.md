# Milestone 2 — Stage 0 Report (baseline capture & provenance)

**Recorded:** 2026-12-21 (UTC) · **Repo:** `c:\source\CyberpunkTCGOptimizer` · **Plan:** `milestone_2_plan_v1.md` (untracked, unmodified)
**Evidence directory (outside the working tree):** `C:\Users\spenc\AppData\Local\Temp\opencode\cyberpunk_tcg_m2_stage0`

## 0. Scope adherence

Stage 0 ONLY, per plan §4 item 1–4 and §8 (S0 acceptance):
- No Stage 1 work started; no source / CSV / card-data changes; no deck-file modification or movement.
- No commit created, pushed, or amended — Git history untouched (no modified tracked files before or after).
- No optimiser GA simulations run; `baseline_harness.py` behaviour recorded via its CLI interface + the helper-level tests that ran green inside baseline A + the preserved 1C run captures (interpretation flag recorded in `harness_behaviour.json`).
- Two environment workarounds only, neither touching test results: `TEMP`/`TMP` redirect for pytest's temp root (corrupted stale `pytest-current` symlink, see §A.3), and one silent-death background launch re-run in the foreground (see §B).

## 1. Git state at capture

| Item | Value |
|---|---|
| HEAD | `f568da38f445f63bb3fca935c217358037306ead` — "Add complete Cyberpunk TCG Optimizer project brief" (2026-12-20) |
| `git status --porcelain` (before **and** after) | `?? data/decks/bob-champion.json` / `?? data/training_data/` / `?? milestone_2_plan_v1.md` — exactly 3 untracked entries, zero modified |

Because there are no modified tracked files, committed-blob identity (HEAD) equals working-tree content for every tracked file.

## 2. Provenance (plan §7)

**`provenance_method` = Route (b) + git identity (combined):**

- **Route (b) — verified snapshot OUTSIDE the tree:** `cyberpunk_tcg_m2_stage0/snapshot/` — 161 named files (full `src/`, 4 card CSVs, all `data/decks/*.json` incl. `bob-champion.json`, all `tests/` except `__pycache__`, both plans + 1C plans/reports, `pyproject.toml`, `README.md`, `.gitignore`, plus a defensive copy of all 35 preserved 1C evidence files). `snapshot_manifest.json` records per-file path/size/SHA-256 + source path; **copy-verification mismatches: 0** (source hash compared to destination hash before recording).
- **Git identity complement:** `git_state_pre.json` (HEAD, log, porcelain, tracked-file count). Route (a) alone would have required a new commit — forbidden by the Stage-0 boundary — so it is used here only as the tracked-file identity anchor.
- **Full pre-change digests:** `repo_hashes_pre.json` — 622 repository files SHA-256'd (excludes `.git`, `.venv`, `__pycache__`, `.pytest_cache`). This is what Stage 6 re-verifies against (§7 L841).
- **1C evidence digests:** `evidence_1c_hashes_pre.json` — 35 files under `cyberpunk_tcg_1c_snapshot/_stage1/_stage1_verified/_stage2/_stage3`, re-verified after all runs: **0 mismatches**.

## 3. Baseline A — 1C optimiser suite (plan §8/F16, exact command)

**Command (exact, plan L81):** `.venv\Scripts\python.exe -m pytest tests/test_optim.py -q -rs` (workdir `c:\source\CyberpunkTCGOptimizer`)

| Run | Exit code | Result |
|---|---|---|
| Run 1 (default TEMP) | **1** | All tests green (79 dots + `s` printed, i.e. all 107 reached) but **pytest teardown crashed**: `PermissionError [WinError 5]` on stale `C:\Users\spenc\AppData\Local\Temp\pytest-of-spenc\pytest-current` (a reparse point with a corrupted ACL — `Get-Acl` unauthorized, `cmd /c rmdir` access-denied). Final summary line never printed. **Not a test failure.** |
| Run 2 (`TEMP`/`TMP` → `C:\Users\spenc\AppData\Local\Temp\opencode\pytest_tmp`) | **0** | **106 passed, 1 skipped in 412.64s** — full output in `test_output_optim.txt` |

**Counts (recorded, not assumed — F16):** collected 107 = **106 passed / 0 failed / 1 skipped**. The "107" context figure matches the *collected* count; it was used as context only, per F16.

**Skip (pre-existing, environment privilege):** `tests\test_optim.py:1423` — "cannot create symlink in this environment: [WinError 1314] A required privilege is not held by the client" (`test_snapshot_root_resolution_4`).

## 4. `tests/baseline_harness.py` behaviour (Stage-0 item 1a)

Recorded in `harness_behaviour.json`:
- **CLI interface** (via `--help`, exit 0, no side effects): `baseline_harness.py {stage1,stage2,stage3}`, each with `--out/--stage1?/--seed/--population/--generations` (required per argparse).
  - `stage1` — pre-implementation capture (MUST precede the constrained code change); writes `stage1_capture.json`.
  - `stage2` — post-implementation re-run + comparison vs Stage 1 (provenance re-verify + `genome.py` unchanged required).
  - `stage3` — genuinely constrained in-process run + `_verify_constrained_collection` over the full collection (population, initial population, HOF, best deck); raises `AssertionError` on any failure.
- **Tested in baseline A:** 31 references in `tests/test_optim.py` exercise the harness' helper surface (`_verify_constrained_collection`, `_validate_out_dir_location`, `_snapshot_root`, `_git_commit`/`_establish_provenance`, `_sha256_of`, stage2 post-hash ordering, v51 M1C Defect B sites) — all green within the 106 passed.
- **Simulation boundary:** the harness' GA executions were **not** re-run — consistent with the "no optimiser simulations beyond what Stage 0 requires" boundary. Recorded with an explicit interpretation flag. The 1C run captures remain hashed + defensively copied in the snapshot.

## 5. Baseline B — complete repository test suite

**Command:** `.venv\Scripts\python.exe -m pytest -q -rs` (`testpaths=["tests"]` from `pyproject.toml`); same TEMP redirect.

| Run | Exit code | Result |
|---|---|---|
| Run 1 (background) | — | **Died silently** (no process, no output file, empty shell-stream log). Discarded; not a test result. |
| Run 2 (foreground) | **0** | **360 passed, 2 skipped in 418.62s** — full output in `test_output_full.txt` |

**Counts (recorded):** collected 362 = **360 passed / 0 failed / 2 skipped**.

**Skips (both pre-existing, environment):**
1. `tests\test_optim.py:1423` — symlink privilege (WinError 1314), as in baseline A.
2. `tests\test_ui.py:153` — "jsdom not installed (cd tests/ui && npm install)".

## 6. R23 pre-change ability-coverage "before" report (Stage-0 item 3)

Recorded in `ability_coverage_before.json` (90-entry `ABILITIES` registry, `src/ctcg/engine/abilities.py`; lookup by `card.full_name` at `game.py` L335/L339/L344/L348).

| Card | Classification | Basis |
|---|---|---|
| **V - Corporate Exile** | **unregistered** | No `ABILITIES` entry; no partial-name match. Authoritative text: `data/Legend.csv` L70 — **GO SOLO** only. Go Solo is a shared engine keyword, but this card has no card-specific registry entry and no behavioural test. |
| **Goro Takemura - Hands Unclean** | **unregistered** | No entry (the registry *does* hold the other two Goro Legends: "Losing His Way", "Vengeful Bodyguard"). Text: `data/Legend.csv` L19–21 — **GO SOLO + BLOCKER** (both shared engine keywords; no card-specific entry, no behavioural test). |
| **Deadman Transmitter** | **stub** | `abilities.py` L214 — `_add("Deadman Transmitter")` bare entry, **0 abilities** (comment: replacement effect handled in `Game._defeat`; that behaviour IS implemented at `game.py` L867–868 per CR [10.24]). Text: `data/Gear.csv` L8–10. |
| **Mantis Blades** | **stub** | `abilities.py` L227 — bare entry, **0 abilities**. Text: `data/Gear.csv` L23 — equip restriction + `+2` power; nothing else declared. |

Counts: **2 unregistered Legends, 2 stubs, 0 incomplete, 0 behaviourally-verified** (that state is earned by passing behavioural tests, which do not exist for these four at Stage 0). This is evidence, not a fix.

## 7. `NullEffects.unimplemented_plays` counter (Stage-0 item 4)

Recorded in `unimplemented_plays_record.json` as **HISTORICAL BASELINE EVIDENCE ONLY**:
- `effects.py` L6–16: class attribute `unimplemented_plays = 0`; `on_play` increments iff `inst.card.rules_text` is non-empty; `on_call/on_attack/on_defeated` are no-ops.
- Wiring: `game.py` L117 is the **only** effects object in `src/`/`tests/` (grep-confirmed). `on_play` call sites: `play_unit` L695, `play_gear` L704, `_play` UNIT branch L732, `_play_legend` L747 (→ fires for VCE and Goro-HU).
- **Fires also for fully-implemented cards** (test is presence of printed `rules_text`, not implementation state); **never read** by any source or test (grep: only definition L8 + increment L12); **misses Program plays** (`play_program` L706–721 makes no `on_play` call) and any other non-`on_play` dispatch route.
- Verdict (per plan §8): **not a reliable no-op detector, not a competitive-evaluation gate**. Recorded, not acted on.

## 8. Protected-file confirmations (before → after)

- **`data/decks/bob-champion.json`:** untracked (both sides of the run); **SHA-256 `28cebc0396ca2d2b020dc89888ea894aa148e15d6d0ffd3d5b40286077268603`, 1,081 B — byte-identical before and after** (re-hashed post-run; `Get-FileHash` cross-check matches). Note: byte-identity against the 1C snapshot itself cannot be verified — `cyberpunk_tcg_1c_snapshot` contains only `src/ctcg/optim/*`; the verifiable claim is the before/after self-hash, which holds.
- **4 card CSVs** (Legend/Unit/Gear/Program): unchanged. **`src/ctcg/optim/genome.py`** (1C regression guard): unchanged.
- **14 protected files total:** 14/14 byte-identical post-run (0 mismatches); **35/35** preserved 1C evidence files intact.
- **Milestone plans/reports** (`milestone_2_plan_v1.md` 1102 lines; 1C plans v58/v59; 1A/1B reports): unchanged.

## 9. Stage-0 acceptance (plan §8 S0) — all met

| Acceptance criterion | Status |
|---|---|
| Both actual baselines recorded, each as collected/passed/failed/skipped (107 context-only, F16) | ✅ A: 107 = 106P/0F/1S · B: 362 = 360P/0F/2S |
| Pre-change identity established (`provenance_method` recorded) | ✅ Route (b) snapshot (161 files, 0 mismatches) + git HEAD identity |
| `bob-champion.json` untracked + byte-identical | ✅ (hash in §8) |
| "Before" ability-coverage report naming 2 unregistered Legends + 2 stubs | ✅ `ability_coverage_before.json` |
| `unimplemented_plays` behaviour recorded as historical evidence, not a gate | ✅ `unimplemented_plays_record.json` |

## 10. Evidence index — `C:\Users\spenc\AppData\Local\Temp\opencode\cyberpunk_tcg_m2_stage0`

| File | Purpose |
|---|---|
| `stage0_capture.json` | Machine-readable capture index (this report's structured form; commands, exit codes, counts, hashes, `provenance_method`) |
| `repo_hashes_pre.json` (110,952 B) | 622-file full pre-change repository SHA-256 digests |
| `git_state_pre.json` | HEAD, log, porcelain, tracked count |
| `evidence_1c_hashes_pre.json` | 35 preserved 1C evidence digests |
| `snapshot/` + `snapshot_manifest.json` (59,949 B) | 161 named files, per-file hash + source, 0 mismatches (route b) |
| `protected_hashes_pre.json` | 14 protected-file digests (before; re-verified after: 0 mismatches) |
| `test_output_optim.txt` | Baseline A full output (run 2) |
| `test_output_full.txt` | Baseline B full output (run 2) |
| `harness_behaviour.json` | Harness CLI/stage interface + boundary interpretation |
| `ability_coverage_before.json` | R23 "before" coverage report (90-entry registry dump + 4 named cards) |
| `unimplemented_plays_record.json` | Counter behaviour record |

---

**STATUS: Stage 0 complete. All S0 acceptance criteria met. Stopping for review — Stage 1 has NOT been started.**

## 11. Checkpoint additions (committed with the Stage 0 checkpoint, 2026-12-21)

This committed report = the external `stage0_report.md` (SHA-256 `6c37c895ae9f8bb7b1d163ad854aa73f30f530e671e47accd7bc755c5f53cc59`) plus this Section 11. The external Stage-0 record is **preserved in place** at `C:\Users\spenc\AppData\Local\Temp\opencode\cyberpunk_tcg_m2_stage0`; the full provenance snapshot is **not** copied into Git.

### 11.1 External evidence manifest (SHA-256 as verified at commit time)

| External file | Size (B) | SHA-256 |
|---|---|---|
| `ability_coverage_before.json` | 7,189 | `fcabd0094501439efb4e1c6ba42b991dffb3c6bcf39cfa68255758f1de8e6640` |
| `evidence_1c_hashes_pre.json` | 6,469 | `32cb99df7a015459df9b00fe12545c7007c87b898e7193acfccf3be69d2f60d4` |
| `git_state_pre.json` | 394 | `741e57e99a4f3023fbf8e6b724317f980b625532c22e8c811ae69487d200efd5` |
| `harness_behaviour.json` | 3,679 | `7d101ba505d09ac4de8608e53014810b981b0ce98fddbfb9602335f81812e973` |
| `protected_hashes_pre.json` | 1,947 | `2adc3ca3d8b281cf9433e1a0b516a2a9c32cef5f4650ef44de4a42b322c3c15c` |
| `repo_hashes_pre.json` | 110,952 | `83387c2892a4bde7a38175dd2cda41c333a43ac25bdbada6778dbd7adb8610cf` |
| `snapshot_manifest.json` | 59,949 | `bb0cf446e994e31b1c18cb09d0cb83a8095ed2153ad16ec343c07f46f90ba435` |
| `stage0_capture.json` | 6,890 | `26624b6c1af02b926e6c616d658287d5c3f6ef835b0febaa081c5419ae67588d` |
| `stage0_report.md` | 11,547 | `6c37c895ae9f8bb7b1d163ad854aa73f30f530e671e47accd7bc755c5f53cc59` |
| `test_output_full.txt` | 1,135 | `3e3e4481b22c548328ced3716b48ad27f61b29fa600fab3a8e6a91cf740ed5a1` |
| `test_output_optim.txt` | 707 | `e9c0e398ae724ad9ff53e57e2b1f918fc26ccde3cbccd75b2b8a5b1411dcbb60` |
| `unimplemented_plays_record.json` | 2,539 | `5cdaf34e92e552147a744f09cf7ef8d7c06c38580676289fbeefcdd0b03f166d` |

**Provenance snapshot (route b):** `C:\Users\spenc\AppData\Local\Temp\opencode\cyberpunk_tcg_m2_stage0\snapshot\` — 161 named files with per-file path/size/SHA-256 and source path in `snapshot_manifest.json` (SHA-256 above). Verification at commit time: **161/161 present, 0 hash mismatches** (source-vs-destination hashes compared at creation; re-verified at checkpoint).

### 11.2 Committed machine-readable records (byte-identical to the external originals)

| Committed file | = external | SHA-256 |
|---|---|---|
| `milestone_2_stage0_capture.json` | `stage0_capture.json` | `26624b6c1af02b926e6c616d658287d5c3f6ef835b0febaa081c5419ae67588d` |
| `milestone_2_stage0_ability_coverage_before.json` | `ability_coverage_before.json` | `fcabd0094501439efb4e1c6ba42b991dffb3c6bcf39cfa68255758f1de8e6640` |
| `milestone_2_stage0_unimplemented_plays_record.json` | `unimplemented_plays_record.json` | `5cdaf34e92e552147a744f09cf7ef8d7c06c38580676289fbeefcdd0b03f166d` |
| `milestone_2_stage0_harness_behaviour.json` | `harness_behaviour.json` | `7d101ba505d09ac4de8608e53014810b981b0ce98fddbfb9602335f81812e973` |
| `milestone_2_stage0_git_state_pre.json` | `git_state_pre.json` | `741e57e99a4f3023fbf8e6b724317f980b625532c22e8c811ae69487d200efd5` |

### 11.3 Working-tree state at checkpoint (change after Stage-0 completion)

After Stage-0 completed (evidence dir LastWriteTime ~11:45; `data\decks` directory LastWriteTime **2026-12-21 11:50:10**), the working-tree `data\decks\` files were removed. At checkpoint:
- `data/decks/bob-champion.json` (untracked, protected) — **no longer present in the working tree**; preserved byte-identical at `snapshot\repo\data\decks\bob-champion.json` (SHA-256 `28cebc0396ca2d2b020dc89888ea894aa148e15d6d0ffd3d5b40286077268603`, 1,081 B).
- `data/decks/bob3-champion.json` (SHA-256 `ef2655e8ebd0f7003a16cda4b05de9012cd2dbd7138ef6fdfc93ad0fabe9289b`), `newrun-champion.json` (SHA-256 `0d40f28b6e14f17fb545e01a32e9817fb54f195fa4c399bcd2fac6f1f292532e`), `opt-champion.json` (SHA-256 `d9bcbab4cd643ce0f7ba125acada6198b107afbe800e673eb4a11c35846091fa`) — tracked; deleted in the working tree (unstaged); **unmodified in git HEAD and `origin/main`**, and preserved byte-identical in the snapshot.
- All four are fully recoverable from the external snapshot; per the user's checkpoint decision they are **not restored** and are **not part of this commit**.
- `data/training_data/` (untracked user-owned competitive data, including the 27 Chicago `.deck` submissions under `eor2026/chicago/`) — **not staged, not committed**.

Everything else in Sections 1–10 stands as recorded: baselines, provenance, coverage, counter record, and protected-file confirmations.
