# Milestone 1C — v59 Targeted Corrections (of the v58 plan)

**PLAN ONLY.** No source, test, data, historical result or checkpoint file is modified; the optimiser
is not run. **v59 is a targeted correction of the v58 plan** — it supersedes v58, which remains preserved unchanged as the recovery point; v57, v56, v55, and v54 remain preserved unchanged as prior recovery points — and
retains every sound v57/v56/v55/v54/v53/v52/v51/v50 decision (the v57 F14–F17 clarifications, the v56 F13 five-call reconciliation of the §7.4 `_establish_provenance()` pseudocode with test #29, the v55 F11/F12 corrections, the v54 F10 project-root pin of the five §7.4 provenance Git subprocess call sites and its test #29 (one function / four per-helper cases), the v53 finalisation of the F9 test #27 contract as the single `scenario` dimension, v52's F8 project-root anchor for the in-tree snapshot test and its F9 fully-enumerated test #27 contract, v51's F6 project-root/cwd pin and positive no-repo classification and its F7 test #27, v50's F5 test-#26 worked-example/8-field contract and its F6
independent-project-root three-situation split, v49's separate-states F1 and its F5 test-#26
parametrization, v47's `out_dir` location requirement and `ScriptedRng` hardening, v46's post-removal
capacity correction, v45's case-count reconciliation, v44's F1–F3 corrections, and v43's F1/F2,
v42's F1–F7, and v41/v40/v39/v38's). The plan's targeted corrections accumulate **F1–F17**
(originating in §11j, refined through §11k, §11l, §11m, §11n, §11o, §11p, and **§11q**; **F5** and **F6** are re-stated in
v50; **F6** is re-stated and **F7** is added in v51; **F8** and **F9** are added in v52, and the **F9** row-27 single-`scenario`-dimension contract is finalised in v53; **F10** is added in v54; **F11** and **F12** are added in v55; **F13** is added in v56; **F14**–**F17** are added in v57). The **v58 pass adds a new, independently numbered findings series F1–F10** (recorded in §11t; v58's F-numbers form a **new series distinct from the F1–F17 lineage above** and are always written "v58 (Fn)" to avoid confusion). **v58 (F1)** makes `_sha256_of()` CWD-independent (resolved against the project root, with a new dedicated test); **(F2)** makes `PROVENANCE_SNAPSHOT` absolute-only (a relative value fails loudly); **(F3)** makes `_establish_provenance()` return one complete result that Stage 1 reuses without re-querying; **(F4)** designates the §3.2 F14 block as the single canonical 6-step capacity definition (no formula change); **(F5)** requires the `initial` key on constrained checkpoints (typed rejection + non-destructive negative test); **(F6)** writes `stage2_post_hashes.json` only after the Stage 2 run completes; **(F7)** reconciles the §7.2 CLI flag count with §7.4's 15-flag helper and the 19-flag argparse; **(F8)** verifies the chronology wording (already correct — hashes prove identity, re-verification proves match, chronology is the B1 process gate); **(F9)** corrects test #14/N6 to `TypeError` from a scalar `main` (the v57 `AttributeError`/list example was wrong: `dict([1,2,3])` raises `ValueError`, which the handler catches); **(F10)** states the `ScriptedRng` contract as a **required method subset** with the explicitly unsupported forms enumerated (the subset is not extended). **v58 was not an architectural revision; v59 is likewise a targeted correction pass, not an architectural revision.** **v44 (F1)** it corrects
the pre-`repair()` capacity check so that it models **every**
`repair()` removal in exact order (genome.py:41–56) — out-of-pool deletion, over-3 trim, `MAIN_MAX`
trim, target trim — before computing the remaining sizes, the refill, and the addable copies under
the shared 3-copy limit, so it can no longer reject a repairable child (worked example and
counterexample in §3.2); **(F2)** Stage 2 accepts `working_tree_clean` **only as the Boolean
literal `True`** (`prov1.get("working_tree_clean") is True`), rejecting missing, `None`, `False`,
`1`, `"true"`, `"false"`, and any other non-Boolean value with a clear message (§7.5, §7.8,
**retained from v48**);
**(F3)** it corrects the categorical "cannot pass" claim: Stage 2's re-verification proves
**content identity and integrity**, not evidence **creation time** — the pre-implementation
preservation gate **B1** is the mandatory process gate and the **sole hard pre-implementation
blocker** (§7.7); **(F4)** it supplies the full `ScriptedRng` argument-validation table for all
five methods — `sample` (`k` int-not-bool, `0 <= k <= len(seq)`), `choices` (`k` int-not-bool,
`k >= 0` only, with-replacement), `randint` (both bounds int-not-bool, `a <= b`), `randrange`
(`n` int-not-bool, `n > 0`), `choice` (non-empty) — validating before any scripted value is
consumed, `TypeError`/`ValueError`, no queue/counter advance on failure, per-method queues,
fail-loud exhaustion, no fallback, the weighted-`choices()` unsupported-method contract, and
call-site citations for the coverage claims (§9.1–§9.3); **(F5)** (v50) it rewrites the §10.2 row for test #26 as **one function with 4 parametrized
cases** — `mutate_constrained` × {accept, reject} and `crossover_constrained` × {accept,
reject} — exercising **both** operators' rejection path (shortfall,
`InfeasibleDeckError(reason="pool_insufficient")`, **all 8 `exc.details` fields** asserted with
values/types, `repair()` NOT called) **and** the acceptance path via the worked example
`addable=0`, `freed_by_trim=3`, `required=3`, proving `freed_by_trim` is **necessary** (accept
via `addable + freed_by_trim >= required`; `addable` alone, `0 < 3`, is insufficient) —
pseudocode identity alone is **not** proof (§10.2, §3.2, §4.2);
**(F6)** (v50; **re-stated in v51**) it documents the `out_dir` helper's behavior accurately
(absolute/relative, resolved/symlinked, non-existent path allowed **only when its resolved location
is safe**, existing non-empty refused by the stage guard, in/outside the **project root**) with the
location validated against a **project root established independently of Git** and — **v51** — with
**every Git subprocess call pinned to that root via an explicit `cwd=project_root`** (the Git-state
determination is made at the project root, never at the process CWD), and split into **3 situations,
all fail-closed**: (1) repository **positively detected** (`git rev-parse --show-toplevel` rc 0 at
`cwd=project_root`) → in-root **accept only on `git check-ignore -q` success** (at `cwd=project_root`),
**any** failed `check-ignore` **rejects**; (2) "not a repository" **positively established**
(**v51** — the probe returns non-zero **and** its stderr carries Git's "not a git repository"
diagnostic, matched case-insensitively) → in-root **reject** (limitation stated), outside accept;
(3) Git **unavailable** (execution failure) **or an unexpected non-zero without that positive
no-repo diagnostic** (**v51** — ambiguous → Situation 3, **never** Situation 2) → **not** proof of
no-repo (a state **distinct** from (2)), the **independent project-root check still applies**
(in-root **reject**, fail-closed), outside accept. Situations 2 and 3 are reported as **distinct**
states with **distinct messages**. The provenance snapshot exclusion is **unconditional-first** and
the before-any-output-write placement is retained; there is **no fail-open fallback** on Git state
(§7.2, §7.4).
**(F7)** (v51, **new**) it adds a **dedicated parametrized test** `test_validate_out_dir_location`
(§10.2 row 27) — **one function with 7 parametrized cases** — covering: in-root git-ignored
**accepted**; in-root non-ignored **rejected**; positive no-repo **rejected**; Git executable
unavailable **rejected**; unexpected Git execution failure **rejected AND distinguished from
no-repo** (Situation 3 message, not the Situation 2 message); provenance snapshot path **rejected
regardless of Git state**; and a safe outside-project path **accepted** — and it verifies **every**
Git command is run with **`cwd=project_root`** (the project root, not the process CWD). **The test
totals are now 29 new functions / 48 new cases and 57 functions / 83 cases total** (v51 (F7) adds
test #27 ×7; v52 (F8) adds test #28 ×5; v54 (F10) adds test #29 ×4; v55 (F11) completes the test #29 contract without changing its collected count; the existing 28 functions / 35 cases are unchanged).
**(F8)** (v52, **new**) it anchors `_snapshot_root()`'s in-tree test (§7.4) to the project root
`Path(__file__).resolve().parents[1]` — the **same project-root identity as §7.2** — so **any snapshot
inside the project root is rejected regardless of the process CWD** (symlink resolution, safe path
handling, and the unconditional output-directory exclusion are all preserved), and it adds a
dedicated parametrized test `test_snapshot_root_independent_of_cwd` (§10.2 row 28) — **one function,
five parametrised cases** (CWD at root → reject; CWD in a subdirectory → reject; in-repo snapshot
outside the CWD subdirectory → reject; genuine external → accept; symlink resolving inside the repo
→ reject). **(F9)** (v52, **new**; **finalised in v53**) it completes the test #27 contract: it fully enumerates
the parametrization as **exactly one parameterised dimension — `scenario` — with 7 values** (the
location/Git situation under test), **each `scenario` value self-configuring its own mocked
`subprocess.run` response (the return code, the stderr text, or the exception to raise), and no
second, four-value, Git-state parametrised fixture existing or being required** (→ 7 collected case
IDs), states the strengthened assertions per case (ordered `git rev-parse
--show-toplevel` / `git check-ignore -q` calls with exact args and `cwd=project_root`; probe-occurred
**and** distinct-diagnostic assertions for the three fail-closed states; **zero** subprocess calls
for the snapshot/outside early returns; no vacuous `all(...)` over an empty call list), and
reconciles every live total to the 28/44 and 56/79 figures (the v53 state; test #27's collected count is
unchanged: 7). See §11k (v48→v49), **§11l (v49→v50)**, **§11m (v50→v51)**, **§11n (v51→v52)**, **§11o (v52→v53)**, **§11p (v53→v54)**, and **§11q (v54→v55)**. **(F10)** it pins **all five §7.4 provenance
Git subprocess call sites** — `_git_commit()` (`git rev-parse HEAD`), `_git_clean()` (`git
status --porcelain`), `_reverify_git_commit()` (`git cat-file -e {sha}^{commit}`, `git show
{sha}:{rel}`), and `_establish_provenance()` (`git show {sha}:{rel}`) — to the project root
with an explicit **`cwd=_PROJECT_ROOT`** (reusing the §7.2 identity `Path(__file__).resolve().parents[1]`,
no new definition): without the pin, HEAD, clean-tree, and blob identity depend on the
**process CWD** (unlike the CWD-independent SHA-256 digests), whereas §7.2's location check is
already cwd-pinned (F6) and §7.4's `_snapshot_root()` is already project-root-anchored (F8). It
adds **test #29** `test_git_provenance_subprocesses_anchored_to_project_root` (§10.2 row 29: one
function, **4 parametrised cases** — one per provenance helper), run with the CWD **outside** the
project root, asserting **every** provenance Git subprocess receives `cwd=_PROJECT_ROOT` with
the exact command list — separate from test #27 (the location-check calls) and test #28
(`_snapshot_root()`). This updates every live total to **29 new functions / 48 new cases and
57 functions / 83 cases total** (the existing 28 functions / 35 cases are unchanged). It is
**not** an architectural revision: the verdict remains **NOT READY FOR IMPLEMENTATION** until
the B1 provenance gate is independently satisfied. See **§11p (v53→v54)**. **(F11)** (v55, **new**) it completes the test #29 coverage of `_establish_provenance()`: §10.2 row 29 now states that the `_establish_provenance()` parametrised case **exercises the real helper path, including its calls to `_git_commit()` and `_git_clean()`** (only `subprocess.run` is mocked — those helpers are **not** mocked or bypassed in a way that avoids their actual Git subprocess calls), and the test asserts **every** provenance Git subprocess — the **complete ordered sequence of calls, not one representative call per helper** — received `cwd=_PROJECT_ROOT` with the exact command list, per case: `_git_commit()` → `git rev-parse HEAD`; `_git_clean()` → `git status --porcelain`; `_reverify_git_commit()` → `git cat-file -e {sha}^{commit}` **followed by all three** `git show {sha}:{rel}` calls (one per `SNAPSHOT_FILES`, in `SNAPSHOT_FILES` order); `_establish_provenance()` → `git rev-parse HEAD`, then `git status --porcelain`, then `git show {sha}:{rel}` for each of the three `SNAPSHOT_FILES` (in `SNAPSHOT_FILES` order). All four cases run with the process CWD **outside** the project root. The four-case, one-function parametrization is retained unchanged and **no test function or case is added or removed** — every live total is unchanged (**29 new functions / 48 new cases, 57 functions / 83 cases total**; the existing 28 functions / 35 cases are unchanged). (Figures as of v57; **v58 changes the live totals to 31 new functions / 52 new cases, 59 functions / 87 cases total** — §11t.) It is **not** an architectural revision: the verdict remains **NOT READY FOR IMPLEMENTATION** until the B1 provenance gate is independently satisfied. See **§11q (v54→v55)**. **v56 (F13)** completes the reconciliation: the §7.4 `_establish_provenance()` helper now calls `_git_commit()` exactly once on the successful Git path (`sha = _git_commit()`; `if sha and _git_clean():`), reusing that SHA for all three `git show` calls, so the helper pseudocode and test #29 specify the identical successful sequence — exactly five subprocess calls: one `git rev-parse HEAD`, one `git status --porcelain`, and the three `git show {sha}:{rel}` calls in `SNAPSHOT_FILES` order — with no test function or case added or removed. See **§11r (v55→v56)**. **(F12)** (v55, **new**) it corrects the stale temporal wording that still described v45, v46, v47, and v48 as "the four most recent passes" — they are now **four earlier correction passes** (v49–v55 are later passes); the historical correction details (v45's count reconciliation §11g, v46's post-removal capacity correction §11h, v47's three targeted corrections §11i, v48's six targeted corrections §11j, each retained as a correction — not a rewrite — of the plan) are **preserved unchanged**. See **§11q (v54→v55)**. **v57 (F14–F17)** completes the clarification pass of v56: **(F14)** confirms the §3.2 capacity model — after the over-3 trim every card is at most 3 copies, so each MAIN_MAX/target-trim removal releases exactly one addable copy and `addable` + `freed_by_trim` is exactly the post-trim addable count (disjoint; no formula change), with a clarifying note in §3.2; **(F15)** updates the current-document self-references from v55 to v57 (title, opening, §13 verdict heading, preservation statement) while leaving the §11q/§11r historical references unchanged; **(F16)** aligns §12 B3 and §13 gate 8 on the identical complete removal sequence (out-of-pool → over-3, main-first → MAIN_MAX/target trims) with the F14-established quantities; **(F17)** reconciles §5.3's `SystemExit` wording to the pseudocode's `AssertionError`, clarifies that the parent validates the child-reported seed line **after** `subprocess.run(..., capture_output=True)` returns, and disambiguates the Git provenance subprocesses (not optimizer launches; no `PYTHONHASHSEED` pinning required). No test function or case is added or removed — the test totals are unchanged (**29 new functions / 48 new cases, 57 functions / 83 cases total**; the existing 28 functions / 35 cases are unchanged), and the verdict remains **NOT READY FOR IMPLEMENTATION** until the B1 provenance gate is independently satisfied. See **§11s (v56→v57)**.

v47, the version v48 supersedes, was itself a targeted correction of the v46 plan, retaining every
sound v46 decision.

The v44 audit re-verified v43's provenance *verification mechanism* — the §7.4 helpers
(`_reverify_snapshot`, `_reverify_git_commit`, `_establish_provenance`) and the §7.5 Stage 2
rejection block — against v43's own F1/F2 requirements and against the §7.4 capture contract. It
confirmed that v43's **policy was correct** — identity-based provenance, independently re-verified
after the change; genuinely subprocess Stage 1/2 with a fixed `PYTHONHASHSEED` — but the
verification as written was **weaker than the policy claimed** (the snapshot check re-proved only
that the manifest *file* was unchanged; the Git check only that the commit *exists*), and the §12
B1 prose **overclaimed** the `genome.py` hash as a detection mechanism. The audit found
**three genuine findings** in the v43 plan, which v44 now fixes, in full (the full correction
table is §11):

- **F1 — Snapshot re-verification is now substantive, not formal.** v43's `_reverify_snapshot`
  checked only that the preserved manifest file (outside the tree) still exists and its hash still
  equals the recorded `snapshot_hash` — i.e. only that the *manifest file* is unchanged; it never
  checked that the manifest contains **exactly** the 3 snapshot files, that digests are valid
  SHA-256, that the preserved files still match their digests, or that the capture's recorded
  source digests match the manifest at all. **v44 fix:** `PROVENANCE_SNAPSHOT` now names a
  **directory** outside the working tree (the 3 snapshot files + `snapshot_manifest.json`), and
  `_reverify_snapshot(recorded_hash, recorded_digests)` requires all six: manifest present at
  `<root>/snapshot_manifest.json` with the root outside the working tree; manifest contains
  **exactly** the 3 `SNAPSHOT_FILES` (missing or extra entries rejected); every digest a valid
  SHA-256; each preserved file's recomputed hash equals its manifest digest; the manifest's
  recomputed file hash equals the recorded `snapshot_hash`; and the capture's 3 recorded source
  digests equal the manifest's digests. Stage 1's capture performs the same verification against
  in-tree files (that is what "verified at capture" means), and Stage 2 **independently repeats**
  every check — it does not trust Stage 1's claim.
- **F2 — Git re-verification is now blob-level, with an explicit commit-timing process gate.**
  v43's `_reverify_git_commit` checked only that the recorded commit still exists — a commit
  created *after* the implementation, with a clean tree, passes existence alone. **v44 fix:**
  `_reverify_git_commit(recorded_sha, recorded_digests)` additionally requires
  `git show <sha>:<path>` for each of the 3 `SNAPSHOT_FILES` to yield a blob whose SHA-256 equals
  the capture's recorded digest — the capture's recorded digests must match the **committed file
  identities** (enforced at capture by `_establish_provenance()` and re-verified at Stage 2).
  **Commit timing is a process gate, not harness proof:** that the baseline commit predates the
  implementation rests on process discipline (commit first, implement second); a post-implementation
  commit with a clean tree satisfies the checks but does **not** thereby become a valid baseline,
  and no repository state alone proves historical commit timing without trusted external evidence
  — this plan does not claim the harness can. **Both provenance routes** (the verified snapshot and
  the qualifying Git baseline) establish independently verifiable **content identity and integrity,
  not chronology**: neither hash re-verification nor the harness independently proves *when* the
  content was preserved. Without trusted external timestamp evidence, pre-change timing rests on
  process discipline — the snapshot must be preserved, or the qualifying Git commit created,
  **before implementation begins**. If neither pre-change preservation route is established,
  implementation must not begin.
- **F3 — The `genome.py` detection claim is corrected.** v43's §12 B1 (and related prose) claimed
  Stage 2 "detects a post-change Stage 1 (mismatched `genome.py` hash)". But `genome.py` is
  **out of** the 4-file manifest: its byte-identity check is a **regression/scope guard** (an
  out-of-scope file must not be touched) and does **not** independently prove that Stage 1 ran
  pre-change; pre-change identity comes **only** from the re-verified provenance evidence (the
  verified 3-file snapshot or the qualifying Git baseline). **v44 fix:** §7.4, §7.5, §7.7, §7.8,
  and §12 B1 now state this precisely, and post-change hashes (recorded in
  `stage2_post_hashes.json`) are **never** claimed as establishing pre-change identity.

Carried forward from v43: F1's identity-based provenance re-verification (now made **substantive**
by v44 F1/F2) and F2's genuinely subprocess-based Stage 1/2 launches (`PYTHONHASHSEED="0"` in the
child's `env` dict, child self-report as first action, parent asserts before capture/comparison,
Stage 2 actively rejects a missing/malformed/mismatched `pythonhashseed`).

Carried forward from v42 **unchanged** (re-verified, not re-derived): the 4-file manifest; the
bounded constrained init/breeding design (v41 defect-1 acceptance fix, v42 F6 budget-before-selection
ordering, v42 F5 addable-copy pre-check); v42 F1's `reason` keyword-only discipline (13 verified
raise sites); the `PYTHONHASHSEED` value and the §5.3 six-point policy (now *implemented* by the v43
F2 subprocess mechanism); v42 F3's provenance *verification at capture* (now *substantively
re-verified* by the v44 F1/F2 mechanism); v42 F4's Stage 3 `deck_to_dict()` conversion; v42 F7's provenance-snapshot/
4-file-manifest disambiguation; `Card.full_name` mandatory identity; the `CheckpointIdentityError`
explicit constructor (8 reconciled call sites); the Level A/B (not C) determinism scope; the
`ScriptedRng` contract; the test counts (existing **28 fns / 35 cases**, new **31 fns / 52 cases**,
total **59 fns / 87 cases** — v46 added test #26; v49 F5 parametrises it; v51 (F7) adds test #27; v52 (F8) adds test #28; v54 (F10) adds test #29; v55 (F11) completes the test #29 contract and v55 (F12) is editorial — no collected count changes; **v58: (F1) adds test #31, (F2) extends the snapshot-root test from 5 to 7 cases, (F5) adds checkpoint function 9 — §11t**);
and B1 as the **sole genuine pre-implementation blocker** (B3 is an unresolved *design* item — see
§12 — not a pre-implementation blocker).

**Manifest (unchanged):** `src/ctcg/optim/optimiser.py`, `src/ctcg/optim/__init__.py`,
`tests/test_optim.py`, `tests/baseline_harness.py`.

**v44 scope note.** v44 is a correction pass over the v43 plan: it fixes the three findings above —
substantive snapshot re-verification (F1), blob-level Git re-verification with the commit-timing
process gate (F2), and the `genome.py` detection-claim correction (F3) — and reconciles every
count, gate, and cross-reference. It is **not** an architectural revision: the four-file manifest,
the bounded constrained initialisation/breeding design, the `Card.full_name` mandatory identity,
the `CheckpointIdentityError` explicit constructor, the Level A/B (not C) determinism scope, the
v43 F2 subprocess mechanism, and Stage 3's in-process population construction (§7.6 — an explicit
design decision, unaffected) are all preserved. `genome.py` remains **untouched** by the four-file
manifest (out of scope); B3 remains UNRESOLVED (v42 F5's honest retraction, unchanged in v44; the residual is refined by v46, then by v48 (F1) and v49 (F1) — see §12, §11h–§11k).

**v46 scope note.** v46 is a correction pass over the v45 plan: it corrects the pre-`repair()` refill-capacity check (v42 F5, retained in v45) so that it models `repair()`'s removals before its refill (post-removal addable capacity, §3.2, §4.2), removes the over-`MAX_COPIES` false-positive pre-check raise, and adds one test (§10.2 #26). It is **not** an architectural revision: the four-file manifest (`optimiser.py`, `__init__.py`, `test_optim.py`, `baseline_harness.py`), the bounded constrained init/breeding design, the `CheckpointIdentityError` constructor, the Level A/B (not C) determinism scope, the v43 F2 subprocess mechanism, the v44 F1/F2 provenance gates, Stage 3's in-process population construction (§7.6), and the `ScriptedRng` contract are all preserved. `genome.py` remains **untouched** (out of scope); B3 remains UNRESOLVED, with its residual narrowed to bounded random refill (genome.py:57-62) and operator defects, both surfacing as `AssertionError`, re-raised as-is.

**v48 scope note.** v48 is a correction pass over the v47 plan: it corrects the pre-`repair()`
capacity check so that it models **every** `repair()` removal in exact order before computing the
addable copies (F1, §3.2, §4.2), makes the Stage 2 `working_tree_clean` gate strict-Boolean (F2,
§7.5), corrects the content-identity/creation-time claim so that **B1 stands as the mandatory
process gate and sole hard pre-implementation blocker** (F3, §7.7), supplies the full
five-method `ScriptedRng` argument-validation table with the corrected `choices()` bounds (F4,
§9.1–§9.3), rewrites the test #26 row to pin **both operators' rejection paths** (F5, §10.2),
and completes the `out_dir` location contract with the **provenance-snapshot exclusion** (F6,
§7.2, §7.4). It is **not** an architectural revision: the four-file manifest (`optimiser.py`,
`__init__.py`, `test_optim.py`, `baseline_harness.py`), the bounded constrained init/breeding
design, the `Card.full_name` mandatory identity, the `CheckpointIdentityError` constructor, the
Level A/B (not C) determinism scope, the v43 F2 subprocess mechanism, the v44 F1/F2 provenance
gates, Stage 3's in-process population construction (§7.6), the `ScriptedRng` fail-loud contract,
and the test totals are all preserved. `genome.py` remains **untouched** (out of scope); B3
remains UNRESOLVED; **B1 remains the sole hard pre-implementation blocker**.

**v50 scope note.** v50 is a correction pass over the v49 plan. It makes three targeted
corrections, recorded in §11l: **(F5)** it strengthens the §10.2 test #26 row so that the
acceptance cases use the worked example (`addable=0`, `freed_by_trim=3`, `required=3`) and prove
`freed_by_trim` is **necessary** (accept via `addable + freed_by_trim >= required`; `addable`
alone is insufficient), and the rejection cases assert **all 8 `exc.details` fields** with
values/types (test #26 stays one function / 4 parametrized cases; the totals are unchanged);
**(F6)** it reworks the §7.2/§7.4 `out_dir` location check so that the location is validated
against a **project root established independently of Git**, with **three situations that are all
fail-closed** (repository detected; "not a repository" positively established; Git unavailable /
command execution failed) and **no fail-open fallback** on Git state — a Git error or a missing
repository can no longer be treated as proof that the location is safe; and **(scope wording)** it
corrects the preservation statement so that `repair()` is correctly located in
`src/ctcg/optim/genome.py` (not `optimiser.py`) while `genome.py` remains **out of scope and
byte-identical**, and states that the Stage 1/2 `genome.py` hash is a **regression/scope guard
only, not independent proof of chronology**. It is **not** an architectural revision: the four-file
manifest (`optimiser.py`, `__init__.py`, `test_optim.py`, `baseline_harness.py`) is unchanged,
`genome.py` remains **untouched** (out of scope), the test totals remain **26 new functions / 32
new cases** and **54 / 67 total**, **B1 remains the sole hard pre-implementation blocker**, and
**B3 remains UNRESOLVED**.

**v51 scope note.** v51 is a correction pass over the v50 plan. It makes **two** targeted
corrections, recorded in §11m: **(F6, re-stated)** it corrects the §7.2/§7.4 `out_dir` location
check so that (a) every Git subprocess call is pinned to the independently established project
root via an explicit **`cwd=project_root`** (the Git-state determination is made *at the project
root*, never at the process CWD), (b) "not a repository" is **positively established** by the
`git rev-parse` probe returning non-zero **with Git's own "not a git repository" diagnostic on
stderr** (matched case-insensitively) — any other non-zero or any execution failure is **not**
proof of no-repo, and (c) ambiguous Git states are classified into **Situation 3 (Git
unavailable / unexpected failure), never Situation 2 (positive no-repo)**, and are reported with a
**distinct** message; and **(F7, new)** it adds a **dedicated parametrized test**
`test_validate_out_dir_location` (one function, **7 parametrized cases**) covering all three
situations, the provenance-snapshot exclusion, an accepted outside-project path, and the
`cwd=project_root` verification for every Git command. **The test totals are now 29 new
functions / 48 new cases and 57 functions / 83 cases total** (v51 (F7) adds test #27 ×7; v52 (F8) adds test #28 ×5; v54 (F10) adds test #29 ×4; the existing 28 functions / 35 cases are unchanged; v52 (F9) completes the test #27 contract without changing its collected count; v55 (F11) completes the test #29 contract without changing its collected count). It is **not** an architectural revision: the four-file
manifest is unchanged, `genome.py` remains **untouched** (out of scope, byte-identical), the F5
test-#26 contract is unchanged, the Level A/B determinism scope is unchanged, **B1 remains the
sole hard pre-implementation blocker**, and **B3 remains UNRESOLVED**.

**Confirmed data condition (v37 §1, no longer a residual risk).** `data/Legend.csv` has **26 rows /
23 distinct `Card.name` values**, with three collision groups (verified against the live DB):
- `Goro Takemura` → `Goro Takemura - Hands Unclean`, `Goro Takemura - Vengeful Bodyguard`
- `Jackie Welles` → `Jackie Welles - Mama's Favorite`, `Jackie Welles - Pour One Out`
- `V` → `V - Corporate Exile`, `V - Streetkid`

Every code path that samples or selects Legends must therefore **deduplicate candidates by
`Card.name` before sampling**, and **mandatory membership must compare resolved exact canonical
identity (`Card.full_name`)**, not `Card.name` — so that a different row with the same `Card.name`
(e.g. `V - Streetkid`) does **not** satisfy a mandatory pin on `V - Corporate Exile`.

Source evidence verified for this plan: `optimiser.py` (Config 57–77, `Optimiser.__init__` 81–97,
`_init_population` 126–131, `_breed` 133–148, `step` 150–184, `run` 186–204, `_save_generation`
237–251, `_load` 253–261, `finish` 207–226, `_write_report` 289–311, `main` 314–344),
`genome.py` (1–133), `deckgen.py` (10–45), `deck.py` (10–94), `loader.py` (81–110, `db.get` 94–96),
`models.py` (20–58), `deckio.py` (9–24), `tests/test_optim.py` (441 lines, 28 test functions /
35 test cases — one `@pytest.mark.parametrize` ×8), `tests/helpers.py` (133–145 `FixedRng`),
`data/Legend.csv` (26 rows / 23 names).

---

## 1. Corrected contract (v38; supersedes v37)

1. **Mandatory Legends.** `Optimiser.mandatory: list[str] | None` holds **1, 2, or 3** Legends.
   `Config.mandatory_legends` stores the user's input (card ids or full names);
   `Optimiser.mandatory` stores **resolved canonical `Card.full_name` strings**, all verified as
   `CardType.LEGEND`, all with **distinct `Card.name`**. `None` = unconstrained mode.
2. **Every deck** produced in constrained mode contains **exactly three** Legends with **three
   distinct `Card.name`** values; the mandatory set is a subset (order-insensitive, matched by
   **canonical `full_name` identity** — a different row with the same `Card.name` does NOT satisfy a
   mandatory pin). The remaining `3 - len(mandatory)` slots are **free slots**: optimisable in
   generation 0, in mutation, and in crossover; mandatory Legends are never replaced.
3. **Free-slot mutation** is one operation **inside** the 1–2 operation budget: it replaces one free
   Legend with another legal Legend (distinct `Card.name` against the other two, not a mandatory
   `Card.name`, **deduplicated by `Card.name` before selection**), followed by `repair()`.
4. **Free-slot crossover** builds a union candidate pool of free Legends from **both** parents,
   **deduplicated by `Card.name`**, selects `k = 3 - len(mandatory)` for the child via a
   deterministic ordering (no unordered set iteration consuming RNG); it may inherit a free Legend
   present in only one parent; it never inherits or replaces a mandatory Legend.
5. **Bounded initialisation.** Finite attempt budget (`Config.max_init_attempts`, default 200, ≥1),
   deterministic for a fixed seed, with explicit diagnostics distinguishing *proven infeasible*
   (structural `ValueError` from `random_deck`) from *budget exhaustion*. Seed decks are
   **deduplicated by `key()`** and **capped at `cfg.population`** using a single shared `seen` set
   for seeds and generated decks alike. The unbounded `while len(pop) < population` loop is removed.
6. **No illegal intermediate state.** Every constrained mutation operation is size-preserving or
   bounded; the final `repair()` is called with **explicit targets**
   (`main_target=sum(deck.main.values())`, `side_target=sum(deck.sideboard.values())`) and asserts
   legality (genome.py:63).
7. **Checkpoint identity.** Constrained checkpoints carry an 8th key `legends` (canonical
   `full_name` of the mandatory set, serialized in sorted order). `_load` verifies **population,
   hall-of-fame, and initial** decks against the mandatory set (exact `full_name` membership),
   three distinct `Card.name`, and calls `validate_deck()` for structural legality;
   `CheckpointIdentityError` on mismatch. Unconstrained checkpoints carry 7 keys and are rejected by
   a constrained optimizer, and vice versa.
8. **Exceptions.** `InfeasibleDeckError` and `CheckpointIdentityError` are defined in
   `src/ctcg/optim/__init__.py`. **Import order is corrected** so `optimiser.py` imports them from
   the package without a circular import (see §2.1).
9. **Config.** Two new **optional** fields, `mandatory_legends: list[str] | None = None` and
   `max_init_attempts: int = 200`. All existing Config fields — including `seed_decks`,
   `benchmark_decks`, `paired_report` (optimiser.py:75–77) — are retained and semantically
   unchanged. Structural validation happens in `Config.__post_init__`; DB-backed resolution happens
   in `Optimiser.__init__`.
10. **Harness.** `tests/baseline_harness.py` (new file) implements the staged baseline workflow with
    **independently invocable stages**, refuses to overwrite existing captures, and uses only real
    CLI flags. **v38:** source-file classification — only `genome.py` (out-of-scope) is *required* to
    keep its Stage 1 hash; `optimiser.py` / `__init__.py` are recorded as **post-implementation**
    hashes (not compared to Stage 1); behavioural parity is established by the **output** comparisons.
    Stage 3 **genuinely constructs `Config(mandatory_legends=...)` and runs `Optimiser` in-process**,
    and verifies the **full collection** (population + HOF + best + initial) via the shared helper
    `_verify_constrained_collection` (§7.6).
11. **ScriptedRng.** Implements the **required method subset** used by the production code paths it
    is injected into (§9: constrained paths require `randint(a, b)`, `choice(seq)`, `sample(seq, k)`,
    and `random()`; unweighted `choices(pop, k)` and `randrange(n)` are supported for existing
    unconstrained paths only), with **per-method queues**, **strict value validation**
    (booleans explicitly rejected from `randint`/`randrange` bounds and from `choices`' `k`,
    because `bool` is a subclass of `int`), **unambiguous exhaustion accounting** (separate
    attempted-call and consumed-value counters), and **fail-loud exhaustion**
    (`ScriptedRngExhaustedError`); **no silent default**. `randint` is a **required** method (used
    by `mutate_constrained`'s 1–2 operation budget). **v58 (F10):** the contract is a **required
    method subset**, not a full `random.Random` emulation — the explicitly unsupported
    methods/forms are `shuffle(x)` and `choices(pop, weights=..., k)`, both of which raise
    `ScriptedRngUnsupportedMethodError` (`shuffle()` on contact; weighted `choices()` **before** any
    exhaustion check). **v59 (F10)** corrects the summary omission: `random()` is a required
    constrained-path method already implemented in §9.1/§9.2; no new method is added.
    `randrange`/`choices` are scoped to the existing unconstrained paths only (§9).
12. **Determinism.** Every constrained code path that iterates an unordered collection (set, dict)
    before consuming RNG is **replaced with a sorted or list-ordered iteration** (Level A, §5.1).
    **v38:** the guarantee is **narrowed to three levels** — Level A (ordering) and Level B
    (operator cross-process) are claimed; **Level C (full run) is NOT claimed** (depends on
    `time.time()`, ProcessPool, scheduler). `workers=1` is required for the comparisons that are
    claimed (§6.2).

---

## 2. Config, import order, run lifecycle, and harness (corrected)

### 2.1 `src/ctcg/optim/__init__.py` (new content) — import order corrected

v36's `__init__.py` defined the exceptions **after** `from .optimiser import Config, Optimiser`.
If `optimiser.py` then did `from . import InfeasibleDeckError` (or `from . import CheckpointIdentityError`)
at module top level, the import of `ctcg.optim.optimiser` triggered during that `from .optimiser import ...`
would re-enter the half-initialised `ctcg.optim` package and find the exceptions **not yet defined**
→ `ImportError`. The safe ordering is: **define the exceptions first, then import `optimiser`**.
Because `optimiser.py` imports the exceptions from the package (`from . import InfeasibleDeckError,
CheckpointIdentityError`), and the package has already defined them before the `from .optimiser import ...`
line runs, the import succeeds. No new file is added; the manifest is unchanged.

```python
"""Optimiser public API and exceptions.

Import order matters: the exceptions are defined BEFORE `from .optimiser import ...` so that
`optimiser.py` can `from . import InfeasibleDeckError, CheckpointIdentityError` at module top level
without hitting a circular-import / AttributeError (the package is partially initialised when
`optimiser` is imported, but the exceptions are already present in the package namespace).
"""
from __future__ import annotations


class InfeasibleDeckError(RuntimeError):
    """Raised when a mandatory-Legend configuration cannot produce a legal deck.

    v40: `reason` is one of the fixed identifiers:
      - "infeasible"          — a mandatory Legend is missing/invalid (Config init)
      - "pool_insufficient"   — the legal pool is too small to reach the required zone sizes
                                (init; and the pre-`repair()` capacity check, v46: post-removal
                                addable copies < required refill)
      - "budget_exhausted"    — init attempt budget exhausted without a legal deck
      - "breeding_exhausted"  — _breed() attempt budget exhausted without a legal child (v40)
    """

    def __init__(self, message: str, *, reason: str = "infeasible", **details) -> None:
        super().__init__(message)
        self.reason = reason                      # "infeasible" | "pool_insufficient" | "budget_exhausted" | "breeding_exhausted"
        self.details = details                    # diagnostics dict


class CheckpointIdentityError(RuntimeError):
    """Raised when a checkpoint's saved identity does not match the requested mandatory Legends,
    or when a deck in the checkpoint fails mandatory-membership / structural-legality verification.

    Explicit constructor (v39): stores `message`, `reason`, and `details` as instance attributes.
    `reason` is one of the fixed rejection-case identifiers (see §8.7 call-site table).
    `details` carries structured diagnostic data (requested/saved sets, label, index, problems).
    Distinct from `InfeasibleDeckError` (init-time infeasibility) and from each other."""

    def __init__(self, message: str, *, reason: str = "identity_mismatch", **details) -> None:
        super().__init__(message)
        self.reason = reason
        self.details = details


# --- imports AFTER the exception definitions (safe: they are already in the package namespace) ---
from .optimiser import Config, Optimiser        # noqa: F401  (public re-export)
from . import genome                             # noqa: F401  (mutate/crossover/repair/key for tests)

__all__ = ["Config", "Optimiser", "InfeasibleDeckError", "CheckpointIdentityError"]
```

**Notes:**
- `optimiser.py` must import the exceptions as `from . import InfeasibleDeckError, CheckpointIdentityError`
  (package-level import), NOT `from .exceptions import ...` (no such module exists; that would add a
  file outside the manifest).
- `db.get(key)` returns `Card | None` (loader.py:94–96) — it **never raises**. All code in this plan
  therefore checks `is None`; no `try/except KeyError` is written anywhere.
- No broad exception catches are introduced anywhere in this plan.

### 2.2 `Config` (optimiser.py:57–77) — actual implementation

Existing fields **retained verbatim** (data_dir, fmt, agent, population, offspring, generations,
gauntlet, matches, holdout, holdout_matches, holdout_every, hof, seed, workers, out, resume,
seed_decks, benchmark_decks, paired_report). Two fields added, one method added:

```python
@dataclass
class Config:
    # ... existing 19 fields unchanged (optimiser.py:59-77) ...
    mandatory_legends: list[str] | None = None    # 1-3 mandatory Legends (card ids or full names)
    max_init_attempts: int = 200                  # finite attempt budget for constrained initialisation

    def __post_init__(self) -> None:
        # Structural validation only — no DB access here (Config holds no DB reference).
        if self.population < 1:
            raise ValueError("population must be >= 1")
        if self.max_init_attempts < 1:
            raise ValueError("max_init_attempts must be >= 1")
        ml = self.mandatory_legends
        if ml is not None:
            if not isinstance(ml, (list, tuple)) or not 1 <= len(ml) <= 3:
                raise ValueError("mandatory_legends must be a list of 1, 2, or 3 Legends")
            names = []
            for entry in ml:
                if not isinstance(entry, str) or not entry.strip():
                    raise ValueError("each mandatory Legend must be a non-empty string")
                names.append(entry.strip().split(" - ")[0].strip())   # Card.name portion (models.py:24)
            if len(set(names)) != len(names):
                raise ValueError("mandatory Legends must have distinct Card.name values")
```

### 2.3 `Optimiser.__init__` — DB-backed canonical resolution (stage 2) + exact identity

Inserted after `self.db = _db(str(cfg.data_dir))` (optimiser.py:83), before `self.rng`:

```python
        self.db = _db(str(cfg.data_dir))
        # Stage 2: resolve mandatory Legends against the DB (db.get returns Card | None; it never raises).
        # Identity: each resolved Card's full_name is the canonical mandatory identity (models.py:24).
        # Distinctness: Card.name must be distinct (validate_deck LEGEND_DUPLICATE_NAME, deck.py:56-59).
        # A different row with the same Card.name (e.g. "V - Streetkid" vs "V - Corporate Exile")
        # does NOT satisfy a mandatory pin — only the exact full_name match counts.
        if cfg.mandatory_legends is None:
            self.mandatory: list[str] | None = None
        else:
            resolved: list[str] = []
            seen_names: set[str] = set()
            seen_fullnames: set[str] = set()
            for entry in cfg.mandatory_legends:
                card = self.db.get(entry.strip())
                if card is None:
                    raise InfeasibleDeckError(f"mandatory Legend not found in DB: {entry!r}",
                                              reason="infeasible")
                if card.card_type != CardType.LEGEND:
                    raise InfeasibleDeckError(f"{card.full_name!r} is not a Legend", reason="infeasible")
                if card.name in seen_names:
                    raise InfeasibleDeckError(
                        f"duplicate mandatory Legend name {card.name!r} "
                        f"({card.full_name!r} conflicts with an earlier entry)",
                        reason="infeasible")
                if card.full_name in seen_fullnames:
                    raise InfeasibleDeckError(
                        f"duplicate mandatory Legend {card.full_name!r}",
                        reason="infeasible")
                seen_names.add(card.name)
                seen_fullnames.add(card.full_name)
                resolved.append(card.full_name)          # canonical identity (models.py:24)
            self.mandatory = resolved
        self.rng = random.Random(cfg.seed)
        ...
```

**Exact-identity guarantee.** `self.mandatory` is a list of `Card.full_name` strings. Every
downstream check (`_deck_mandatory_ok`, `_random_free_legends`, `mutate_constrained`,
`crossover_constrained`, `_load`) resolves entries through `db.get()` and compares `card.full_name`,
**not** `card.name`, for mandatory membership. The separate three-Legend uniqueness rule continues
to compare `Card.name` (deck.py:56–59).

### 2.4 `_init_population` dispatch + bounded constrained initialisation (v38: pinned exception API, clean infeasible/budget distinction)

The original body (optimiser.py:126–131) is preserved **byte-for-byte** in the unconstrained branch;
a dispatch is added. v37 introduced **seed deduplication via `key()`** and **population capping**
using a single shared `seen` set for seeds and generated decks; v38 **pins the exception constructor
signature** (v37 left it implicit), and **v41 fixes the prose that had described `reason` as the
second positional argument** — `reason` is **keyword-only** in `__init__(self, message, *,
reason="infeasible", **details)`, so passing it positionally is **illegal** (`TypeError`) — **cleans
the `infeasible` vs `budget_exhausted` distinction**, and makes the seed-can-fill-without-generation
accounting explicit.

```python
    def _init_population(self) -> None:
        if self.mandatory is None:
            self._init_population_unconstrained()       # original loop, unchanged RNG call order
        else:
            self._init_population_constrained()

    def _init_population_unconstrained(self) -> None:
        c = self.cfg
        self.population = [d for d in c.seed_decks if not validate_deck(d, self.db)]
        while len(self.population) < c.population:
            self.population.append(random_deck(self.db, self.rng, 40, 7))
        self.initial = list(self.population)

    def _init_population_constrained(self) -> dict:
        c = self.cfg
        assert c.mandatory_legends is not None and self.mandatory is not None
        diag = {"requested": c.population, "accepted": 0, "generated": 0,
                "duplicate_rejections": 0, "infeasible_combinations": 0, "attempts": 0,
                "free_slot_count": 3 - len(self.mandatory)}
        seen: set[tuple] = set()                          # shared key() set for seeds AND generated decks

        # 1) seed decks: must already contain the full mandatory set (exact full_name identity)
        #    and be structurally legal; deduplicated by key(); capped at c.population.
        for sd in c.seed_decks:
            if len(self.population) >= c.population:
                break                                     # never accept more than c.population
            if validate_deck(sd, self.db):
                continue                                  # illegal seed: skip
            if not self._deck_mandatory_ok(sd):
                diag["infeasible_combinations"] += 1      # seed lacks mandatory Legends
                continue
            k = key(sd)
            if k in seen:
                diag["duplicate_rejections"] += 1         # seed duplicates an earlier seed or gen deck
                continue
            seen.add(k)
            self.population.append(sd)
            diag["accepted"] += 1

        # 2) bounded generation loop (replaces the unbounded while-loop of v35/v36).
        budget = c.max_init_attempts
        while len(self.population) < c.population and diag["attempts"] < budget:
            diag["attempts"] += 1
            legends = self._random_free_legends()
            if legends is None:
                diag["infeasible_combinations"] += 1
                continue
            try:
                d = random_deck(self.db, self.rng, 40, 7, legends=legends)
            except ValueError:
                # Proven structural infeasibility of THIS combination (deckgen.py:28-31).
                diag["infeasible_combinations"] += 1
                continue
            diag["generated"] += 1
            k = key(d)
            if k in seen:
                diag["duplicate_rejections"] += 1
                continue
            seen.add(k)
            self.population.append(d)
            diag["accepted"] += 1

        if len(self.population) < c.population:
            # v41: `reason` is a KEYWORD-ONLY argument of InfeasibleDeckError
            # (signature pinned in §2.1: __init__(self, message, *, reason="infeasible", **details)).
            # The `*` barrier forbids passing `reason` positionally (TypeError); call sites must use
            # reason="...". **diag binds into **details and is stored as exc.details.
            if diag["generated"] == 0 and diag["infeasible_combinations"] == diag["attempts"]:
                raise InfeasibleDeckError(
                    f"every mandatory-Legend combination sampled is structurally infeasible "
                    f"({diag['infeasible_combinations']} of {diag['attempts']} attempts raised "
                    f"'not enough legal cards for these Legends')",
                    reason="infeasible", **diag)
            raise InfeasibleDeckError(
                f"could not build a population of {c.population}: {len(self.population)} accepted "
                f"within the {budget}-attempt budget (legal candidates may exist)",
                reason="budget_exhausted", **diag)
        self.initial = list(self.population)
        self.init_diagnostics = diag
        return diag

    def _deck_mandatory_ok(self, deck: Deck) -> bool:
        """True iff deck.legends contain the exact canonical full_name of every mandatory Legend.

        v37: compares full_name (exact identity), not Card.name. A different row with the same
        Card.name (e.g. 'V - Streetkid' when 'V - Corporate Exile' is mandatory) does NOT satisfy
        the pin. Also requires exactly three distinct Card.name values (validate_deck LEGEND rule).
        """
        got_fullnames: set[str] = set()
        got_names: set[str] = set()
        for entry in deck.legends:
            card = self.db.get(entry)
            if card is None or card.card_type != CardType.LEGEND:
                return False
            got_fullnames.add(card.full_name)
            got_names.add(card.name)
        # Exact mandatory identity (full_name match).
        need_fullnames = set(self.mandatory)
        if not need_fullnames <= got_fullnames:
            return False
        # Three distinct Card.name (validate_deck LEGEND_DUPLICATE_NAME, deck.py:56-59).
        if len(got_names) != 3:
            return False
        return True

    def _random_free_legends(self) -> list[str] | None:
        """Sample (3 - len(mandatory)) free Legends, deduplicated by Card.name before sampling.

        v37: the pool is deduplicated by Card.name (known collision groups: Goro Takemura,
        Jackie Welles, V). rng.sample then selects k distinct-by-name candidates. Returns None
        when fewer than k distinct-name candidates exist (caller counts it infeasible).
        """
        k = 3 - len(self.mandatory)
        mand_fullnames = set(self.mandatory)
        mand_names = {self.db.get(m).name for m in self.mandatory}
        # Deduplicate by Card.name: keep the first occurrence (deterministic order from db.cards).
        pool: list[Card] = []
        seen_names: set[str] = set()
        for lg in self.db.legends:                        # db.legends: list, loader.py:108-110
            if lg.name in mand_names:
                continue                                  # mandatory: exclude
            if lg.full_name in mand_fullnames:
                continue                                  # exact mandatory row: exclude
            if lg.name in seen_names:
                continue                                  # duplicate Card.name: dedup
            seen_names.add(lg.name)
            pool.append(lg)
        if k == 0:
            return list(self.mandatory)
        if len(pool) < k:
            return None
        chosen = self.rng.sample(pool, k)          # k distinct-by-name candidates (pool already deduped)
        return list(self.mandatory) + [lg.full_name for lg in chosen]
```

**Boundedness proof sketch.** The loop increments `diag["attempts"]` on every iteration and terminates
when either `len(self.population) >= c.population` or `diag["attempts"] >= budget`. `budget` is a
fixed positive integer (`max_init_attempts >= 1` enforced by `Config.__post_init__`). There is no path
that loops while incrementing nothing. When `c.population` exceeds the number of unique legal decks for
the mandatory set, the loop simply ends at the budget and raises `budget_exhausted` (not
"proven infeasible") — satisfying "no infinite loop when unique legal decks < requested population".

**Exception signature alignment (v41 fix).** The two raise sites above pass `reason=` **as a keyword**
and expand `**diag` into the constructor's `**details`. This binds only against the signature pinned in
§2.1 — `__init__(self, message, *, reason: str = "infeasible", **details)` — where the `*` barrier makes
`reason` **keyword-only** with a default. Passing `reason` positionally is therefore **illegal**
(`TypeError: InfeasibleDeckError() takes 1 positional argument but 2 were given`); the call sites must
use `reason="..."`. `**diag` binds into `**details`. `exc.reason` is the string; `exc.details` is the
diagnostics dict. **Any constructor signature that lets `reason` be passed positionally
(e.g. `(self, message, reason, **diag)`) is a mismatch and must be rejected at review.** v41 corrects the
v40 prose that had described `reason` as a second positional argument; the actual call sites already pass
it as a keyword, which is the only legal form.

**Seed-fill accounting (v38 explicit).** If `cfg.seed_decks` already contains `c.population` distinct,
structurally-legal, mandatory-satisfying decks, the seed phase fills the population and Phase 2's
`while` condition is false at entry: **zero** generation attempts are consumed
(`diag["attempts"] == 0`, `diag["generated"] == 0`). `diag["accepted"] == c.population`, all from seeds.
The budget accounting stays clean: `attempts` counts only Phase-2 `random_deck()` calls, never seed
acceptances. This is the answer to "can seeds alone fill the population?" — **yes**, and the diagnostics
reflect it unambiguously.

**infeasible vs budget_exhausted (v38 clean).** `infeasible` is raised **only** when *every* sampled
combination was structurally infeasible (`diag["generated"] == 0` and
`diag["infeasible_combinations"] == diag["attempts"]`). `budget_exhausted` is raised when some
candidates were legal (or generated) but the budget ran out before the population filled. Both carry
the full `diag` via `exc.details`. Diagnostics include `requested`, `accepted`, `generated`,
`duplicate_rejections`, `infeasible_combinations`, `attempts`, `free_slot_count`. Legal-pool
information: the caller can derive the per-combination pool size from `len(legal_pool(db, legends))`
(deckgen.py:10–14); the diagnostics record how many combinations were infeasible vs sampled, which
distinguishes "no legal pool" (infeasible) from "pool exists but too small to fill the population"
(budget_exhausted).

**Seed dedup and cap (v37 §6).** The `seen` set is shared between the seed phase and the generation
phase. Seeds are checked against `seen` (which is empty at the start of the seed phase, so the first
seed is always accepted if valid); generated decks are checked against the same `seen` (which now
contains all accepted seed keys). The `if len(self.population) >= c.population: break` guard ensures
never more than `c.population` seeds are accepted. `self.initial = list(self.population)` preserves
deterministic ordering (seeds in input order, then generated decks in acceptance order).

**Feasibility distinction (corrected §3.2 for/else bug, retained from v36).** No `for/else`;
duplicate detection is a direct set test (`len(set(names)) != len(names)` in `Config.__post_init__`;
the `card.name in seen_names` test in `Optimiser.__init__`; `lg.name in seen_names` dedup in
`_random_free_legends`). A duplicate mandatory/free `Card.name` **rejects the whole proposed
combination before `random_deck()` is called** (the `pool` filter happens prior to sampling), and
the outer loop retries with a fresh combination. A valid alternative combination can therefore
still be found.

### 2.5 `run()` lifecycle — unchanged signature, constrained path proven reachable

`run(self, progress: bool = True) -> dict` (optimiser.py:186–204) is **not modified**. Its sequence is:
`if c.resume and checkpoint exists: self._load()` → `if not self.population: self._init_population()`
→ generation loop → `finish()`. Because `_init_population` now dispatches on `self.mandatory`, a
constrained `Config` **does** reach `_init_population_constrained()` through the real `run()` entry
point. The unrestricted path and its RNG call sequence is untouched:
`_init_population_unconstrained` is the original body verbatim.

---

## 3. Mutation (corrected §2 of v36) — `rng.randint(1, 2)` operation budget, free-Legend rotation inside budget

### 3.1 The defect in v36

v36 proposed `k = 1 if rng.random() < 0.25 else 2` (25 % / 75 % split). The **existing** code at
`genome.py:81` uses a different (and different-intent) mechanism:

```python
ops = rng.choices([...], weights=[8, 3, 3, 1, 1], k=2 if rng.random() < 0.25 else 1)
```

This is a **weighted** choice of 1 or 2 operations (75 % one op, 25 % two ops), with operation
*types* drawn from a weighted distribution. v36's replacement (`rng.random() < 0.25` for a binary
1-or-2 decision) is **not** what the codebase actually does, and it drops the weighted op-type
selection entirely.

The v37 correction **preserves the existing `mutate()` behaviour exactly** (it is the reference
behaviour the baseline harness in Stage 1/2 compares against) and adds a **separate**
`mutate_constrained()` for the constrained path. The constrained variant must:

1. Use **`rng.randint(1, 2)`** for the operation count (not `rng.random() < 0.25`), matching the
   requirement that the test double (`ScriptedRng`) implement `randint` with scripted-index semantics.
2. Treat **free-Legend rotation as one of the ≤ 2 operations**, not an appended optional mutation
   that would create a third operation.
3. Never touch mandatory Legends.
4. Call `repair()` with **explicit targets** (see §4.3).

### 3.2 `mutate_constrained` — corrected implementation

```python
def mutate_constrained(deck: Deck, db: CardDB, rng: random.Random,
                       mandatory: list[str]) -> Deck:
    """Constrained mutation: 1-2 operations via rng.randint(1, 2).

    Operations:
      - "body": swap one main card, swap one sideboard card, or move a card between main and
        sideboard (size-preserving; the same op types as mutate(), restricted to legal cards).
      - "free_legend": replace one FREE Legend with another legal Legend (deduplicated by Card.name,
        distinct Card.name against the other two Legends, not a mandatory Card.name).

    Mandatory Legends are never touched. repair() is called with explicit targets (main_target,
    side_target) to preserve the deck's current zone sizes.
    """
    d = copy_deck(deck)
    mand_names = {db.get(m).name for m in mandatory}
    mand_fullnames = set(mandatory)
    body_ops = ["swap_main", "swap_side", "main_side"]

    k = rng.randint(1, 2)          # 1 or 2 operations (v37: randint, not random()<0.25)
    for _ in range(k):
        # Recompute free_indices each iteration: a prior free_legend op may have changed
        # which indices are free (v37: indices depend on current d.legends, not the original).
        free_indices = [i for i, l in enumerate(d.legends) if l not in mand_fullnames]
        can_body = (d.main or d.sideboard)
        can_free = bool(free_indices)
        if can_body and can_free:
            op = rng.choice(["body", "free_legend"])
        elif can_body:
            op = "body"
        elif can_free:
            op = "free_legend"
        else:
            break                   # no legal operation available (should not happen for a valid deck)

        if op == "body":
            sub_ops = [o for o in body_ops
                       if (o != "main_side" or (d.main and d.sideboard))]
            sub = rng.choice(sorted(sub_ops))     # sorted for determinism (v37 §12)
            if sub == "swap_main" and d.main:
                out = rng.choice(sorted(d.main))   # sorted for determinism
                new = _random_card(d, legal_pool(db, d.legends), rng, exclude=out)
                if new:
                    _add(d.main, out, -1); _add(d.main, new)
            elif sub == "swap_side" and d.sideboard:
                out = rng.choice(sorted(d.sideboard))
                new = _random_card(d, legal_pool(db, d.legends), rng, exclude=out)
                if new:
                    _add(d.sideboard, out, -1); _add(d.sideboard, new)
            elif sub == "main_side" and d.main and d.sideboard:
                m, s = rng.choice(sorted(d.main)), rng.choice(sorted(d.sideboard))
                if m != s:
                    _add(d.main, m, -1); _add(d.sideboard, m)
                    _add(d.sideboard, s, -1); _add(d.main, s)
        else:  # free_legend
            i = rng.choice(free_indices)
            names = {db.get(l).name for j, l in enumerate(d.legends) if j != i}
            # Deduplicate by Card.name before selection (v37 §1): the db.legends pool contains
            # collision groups (Goro Takemura, Jackie Welles, V) — keep the first occurrence
            # of each Card.name in db.legends order (deterministic).
            options: list[str] = []
            seen_opt_names: set[str] = set()
            for lg in db.legends:
                if lg.name in names or lg.full_name in mand_fullnames:
                    continue
                if lg.name in seen_opt_names:
                    continue        # duplicate Card.name: dedup
                seen_opt_names.add(lg.name)
                options.append(lg.full_name)
            if options:
                d.legends[i] = rng.choice(options)

    # v46 (F1): pre-`repair()` capacity check — computed on the POST-removal deck state.
    # repair() removes BEFORE it refills (genome.py:41–56): (a) out-of-pool cards are deleted
    # from both zones (L41–44), (b) over-3 copies are trimmed, main zone first (L45–49), and
    # (c) main is trimmed to MAIN_MAX then both zones to their targets (L52–56). Only then does
    # it refill (L57–62), adding a card only while _total(d, c) < 3 (L61), guarded at 5000.
    # So the refill demand is `target − (zone size after removals)` — NOT `target − pre-removal
    # size` (the v42-F5/v45 defect), and addable copies must be counted on the post-removal state.
    # v45's over-MAX_COPIES raise is removed: repair() trims over-3 deterministically (L45–49),
    # so an over-3 child is repairable, not infeasible.
    main_target = sum(deck.main.values())          # parent's zone sizes (v37 §4.3)
    side_target = sum(deck.sideboard.values())

    if len(d.legends) != LEGEND_COUNT:             # repair() never touches d.legends
        raise InfeasibleDeckError(
            f"mutation produced {len(d.legends)} legends (expected {LEGEND_COUNT})",
            reason="pool_insufficient",
        )

    pool = legal_pool(db, d.legends)
    allowed = {c.full_name for c in pool}

    # v49 (F1): model repair()'s removals in their EXACT order (genome.py:41–56):
    #   (a) out-of-pool deletion from both zones                    (L41–44)
    #   (b) over-3 trim, main zone first, then sideboard            (L45–49)
    #   (c) main trimmed to MAIN_MAX, then to main_target;
    #       sideboard trimmed to side_target                        (L52–56)
    # (a)–(b) are deterministic. Step (c) removes copies one at a time via rng.choice
    # (L53, L55), so WHICH cards it removes is random — but after (b) every card's total
    # is <= MAX_COPIES and the refill gate is _total < 3 (L61), so EACH copy removed by
    # (c) releases exactly one addable copy (headroom 3 -> 2 -> 1 -> 0), independent of
    # which card. The deterministic pre-check therefore needs only the COUNT of copies (c)
    # removes, not their identities. v47 folded (c) into the `required` bound via
    # min(S0, MAIN_MAX, target) WITHOUT adding back the copies (c) frees, so a zone ABOVE
    # its target while the other is BELOW it (reachable in crossover, §4.2) was rejected
    # although repair() would have refilled it.
    def _post_removal(main: dict[str, int], side: dict[str, int]):
        m = {n: c for n, c in main.items() if n in allowed}          # (a) genome.py:41–44
        s = {n: c for n, c in side.items() if n in allowed}          # (a) genome.py:41–44
        for name in list(m):                        # (b) main zone trimmed first (L45–49)
            over = m[name] + s.get(name, 0) - MAX_COPIES
            if over > 0:
                m[name] -= min(over, m[name])
                if m[name] <= 0:
                    del m[name]
        for name in list(s):                        # (b) sideboard zone second
            over = m.get(name, 0) + s[name] - MAX_COPIES
            if over > 0:
                s[name] -= min(over, s[name])
                if s[name] <= 0:
                    del s[name]
        return m, s

    main_after, side_after = _post_removal(d.main, d.sideboard)
    s0_main = sum(main_after.values())
    s0_side = sum(side_after.values())

    # (c) final zone sizes after the MAIN_MAX/target trims (genome.py:52–56, in order:
    # main to MAIN_MAX, then main to main_target, then sideboard to side_target —
    # the composition of successive "trim to X" steps is min(S0, ...) regardless of order).
    s_main_final = min(s0_main, MAIN_MAX, main_target)
    s_side_final = min(s0_side, side_target)
    required_main = max(0, main_target - s_main_final)
    required_side = max(0, side_target - s_side_final)
    required = required_main + required_side
    freed_by_trim = (s0_main - s_main_final) + (s0_side - s_side_final)   # copies (c) removes

    # addable copies under the shared 3-copy limit: pool cards with post-(a)+(b) total < 3
    # contribute (3 - total) each (the exact refill gate, genome.py:61), PLUS one addable
    # copy released per copy removed by the (c) trims (freed_by_trim above).
    addable = 0
    for c in pool:
        t = main_after.get(c.full_name, 0) + side_after.get(c.full_name, 0)
        if t < MAX_COPIES:
            addable += MAX_COPIES - t

    if addable + freed_by_trim < required:
        raise InfeasibleDeckError(
            f"post-removal main/side sizes {s0_main}/{s0_side} (final {s_main_final}/"
            f"{s_side_final}) cannot be refilled to targets {main_target}/{side_target}: "
            f"need {required} copies, pool ({len(pool)} cards) offers {addable} addable "
            f"plus {freed_by_trim} freed by the MAIN_MAX/target trims",
            reason="pool_insufficient",
            required_copies=required,
            addable_copies=addable,
            pool_size=len(pool),
            main_after=s0_main,
            side_after=s0_side,
            main_target=main_target,
            side_target=side_target,
            freed_by_trim=freed_by_trim,
        )

    # repair with explicit targets to preserve zone sizes (v37 §4.3).
    return repair(d, db, rng, main_target=main_target, side_target=side_target)
```

**v46 pre-repair check (corrected).** The three checks above (legend count, main-deck
refill capacity, max copies) are performed **before** `repair()` is called. If the deck is not
repairable, a typed `InfeasibleDeckError` is raised. **v42 correction (F5):** the capacity check
now counts **addable copies** (`3 - total copies` per pool card with total < 3), the exact condition under which `repair()`'s refill loop can add a card (genome.py:61).
**v46 correction (F1):** v42-F5/v45 computed both the required refill and the addable copies on
the *pre-removal* deck state; because `repair()` removes cards (out-of-pool, over-3, and the
`MAIN_MAX`/target cap — genome.py:41–56) before it refills, v46 recomputes both on the
**post-removal** state, counting only pool cards whose post-removal `_total < 3` as addable. v46
also drops the v45 over-`MAX_COPIES` raise (a false positive — `repair()` trims over-3
deterministically). v41's
`len(pool)` check was weaker — it could pass while `repair()` still failed to refill, letting a
*legitimate* infeasibility reach the `assert`. **Honesty note:** even the strengthened check is
not an absolute guarantee — `repair()`'s refill is a guard-limited (5000-iteration) random draw
(genome.py:57-62) and `genome.py` cannot be modified (out of scope), so a nonzero residual risk
remains; see §3.4 and §12 B3 (**UNRESOLVED**).

**v49 (F1) correction — the `MAIN_MAX`/target trims are now modeled, with their freed copies
counted, and `addable` / `freed_by_trim` kept as separate named states.** v47's `_post_removal` modeled only steps (a) and (b) and folded step (c) — the
`MAIN_MAX`/target trims (genome.py:52–56) — into the `required` bound via
`min(S0, MAIN_MAX, target)`, without adding back the copies those trims **release** under the
shared 3-copy limit. v49 models all four removal phases in `repair()`'s exact order
(out-of-pool → over-3 trim main-first → main trim to `MAIN_MAX`, then to target → sideboard
trim to target) and keeps `addable` and `freed_by_trim` as **two separate named states** (v48's
`addable += freed_by_trim` merge is removed); the check is `addable + freed_by_trim >= required`
and the error detail keeps `addable_copies` and `freed_by_trim` as **separate fields**. Because
step (b) has already capped every card at 3 copies, each copy step (c) removes releases exactly
one addable copy, so the effective check reduces to `addable(a,b) + (s0_main + s0_side) ≥
main_target + side_target` (this equality is exact because the operator targets are the legal
parents' zone sizes, so `main_target ≤ MAIN_MAX` and `side_target ≤ SIDE`). The defect is reachable in
**both** operators: in `mutate_constrained`, a side→main move pushes the main zone one copy
above `main_target` while the sideboard falls one below `side_target` (e.g. parent 50/7 →
child 51/6 — repairable, v47 rejected it when `addable(a,b) = 0`); in
`crossover_constrained`, the union construction can place either zone above its target (main
even above `MAIN_MAX`). Both operators now carry the identical corrected check. The two
consequences are pinned by a worked example and a counterexample:

- **Worked example — a trim frees a refill-usable copy (ACCEPT, separate states).** Pool of 19 cards, all
  present in the child at exactly 3 copies (57 copies total; steps (a) and (b) are no-ops):
  `s0_main = 53`, `s0_side = 4`; targets `main_target = 50`, `side_target = 7` (parent zone
  sizes; MAIN_MAX = 50, sideboard max 7). v49 (separate states): `s_main_final = min(53, 50, 50) = 50`,
  `s_side_final = 4`, so `required = 0 + 3 = 3`; `freed_by_trim = (53 − 50) + 0 = 3`;
  `addable = 0` (all 19 pool cards full); check `addable + freed_by_trim >= required` →
  `0 + 3 ≥ 3` → **accepted** (both remain separate named states; v48's
  `addable += freed_by_trim` merge no longer happens). `repair()` then trims
  main 53→50 — each of the 3 removed copies frees one addable copy — and refills the
  sideboard 4→7, capacity-exact. v47 (defect): `required = max(0, 50 − min(53, 50, 50)) +
  max(0, 7 − 4) = 0 + 3 = 3`, `addable = 0`, no trim release counted → `0 < 3` →
  **rejected although `repair()` would have succeeded** — a repairable child wrongly rejected.
- **Counterexample — `freed_by_trim` insufficient (REJECT).** Pool of 3 cards (max 9 copies
  under the shared 3-copy limit); targets `main_target = 50`, `side_target = 7`;
  `s0_main = 9`, `s0_side = 0` (all 9 copies, 3 of each card). v49 (separate states):
  `s_main_final = 9`,
  `s_side_final = 0`, so `required = 41 + 7 = 48`; `freed_by_trim = 0` (no trim to free copies
  — main is already within its cap); `addable = 0` (all 3 pool cards full); check
  `0 + 0 >= 48` fails
  → **rejected** with `InfeasibleDeckError(reason="pool_insufficient")` and `details`
  `required_copies=48, addable_copies=0, pool_size=3, main_after=9, side_after=0,
  main_target=50, side_target=7, freed_by_trim=0`. The pool physically cannot supply 48
  copies, so the rejection is correct; v47 rejected this same case too, showing the fix does
  not weaken the typed-rejection path.

**v57 (F14) clarification — `addable` and `freed_by_trim` are disjoint; their sum is exactly
the post-(c) addable count (no formula change).** **v58 (F4): this block is the single
CANONICAL statement of the 6-step capacity definition** — (1) remove out-of-pool cards from
both zones (genome.py:41–44); (2) trim over-3 copies, main zone first then sideboard, so every
card is ≤ 3 (genome.py:45–49); (3) trim main to `MAIN_MAX` (50), then to `main_target`, and
sideboard to `side_target` (genome.py:52–56); (4) compute `addable` — the pool-copy headroom
under the refill gate of genome.py:61, measured on the post-(1)+(2) state;
(5) compute `freed_by_trim = (s0_main − s_main_final) + (s0_side − s_side_final)` — exactly the
copies step (3) removes, each removal freeing exactly +1 addable copy;
(6) check `addable + freed_by_trim >= required` (reject on `<`). The §4.2 pre-check, §12 B3,
and §13 gate 8 cite this identical definition; the two terms are disjoint, and their sum is
the exact post-(3) addable count.** Both quantities are measured on the
**post-(a)+post-(b)** deck state (after the out-of-pool deletion, genome.py:41–44, and the
over-3 trim, genome.py:45–49, but before the MAIN_MAX/target trims, genome.py:52–56):
- `addable` = the sum, over pool cards `c` whose post-(a)+(b) `_total(d, c) < 3`, of
   `3 - _total(d, c)` — the copies the refill gate (genome.py:61) could add **before** step (c)
   runs (pre-existing headroom);
- `freed_by_trim` = `(s0_main - s_main_final) + (s0_side - s_side_final)` — exactly the number
   of copies the MAIN_MAX/target trims (step (c)) will remove.

They cannot overlap, and neither is omitted: after step (b) **every** card is at most 3 copies
across both zones (genome.py:45–49 removes exactly the copies above 3, main-first). Step (c)
can therefore only remove copies from cards holding at least one, and removing one copy from a
card with `k` copies (`k ≤ 3`, `k ≥ 1`) changes its addable contribution from
`max(0, 3-k)` to `max(0, 3-(k-1))` — exactly **+1**. So the addable count *after* step (c) is
**exactly** `addable + freed_by_trim`: the two terms count **different** copies (pre-existing
headroom vs. headroom created by the trim), no copy is counted twice and none is missed, and
`addable + freed_by_trim >= required` is an exact count-based sufficiency check against the
refill gate of genome.py:61 (each of the `required` refill copies must come from a pool card
whose total is then `< 3`). Both worked examples above verify against `repair()`
(genome.py:36–64) with exactly this arithmetic: the ACCEPT case frees 3 copies (main 53→50)
and needs 3 (sideboard 4→7) → `0 + 3 ≥ 3`; the REJECT case frees 0 and needs 48 →
`0 + 0 < 48`.

**Key properties (v37 §2, §4, §12):**
- `k = rng.randint(1, 2)` — the test double `ScriptedRng` **must** implement `randint(a, b)` and
  return scripted values in `[a, b]`. The scripted-index semantics: the Nth call to `randint`
  returns the Nth value in the script (clamped to `[a, b]`). This is documented in the `ScriptedRng`
  contract (§9).
- Free-Legend rotation is **one of the k ≤ 2 operations**, not an appended optional mutation.
  There is no third operation.
- `free_indices` is **recomputed each iteration** from the current `d.legends`, so a prior
  `free_legend` op that replaced a free Legend does not leave a stale index in the list.
- All dict iterations that feed RNG use `sorted()` (v37 §12 determinism audit):
  `rng.choice(sorted(d.main))`, `rng.choice(sorted(d.sideboard))`, `rng.choice(sorted(sub_ops))`.
  List-based iterations (`free_indices`, `options`, `["body", "free_legend"]`) are already in
  deterministic order (deck order, `db.legends` order, literal) and need no sorting.
- Free-Legend replacement options are **deduplicated by `Card.name`** before `rng.choice`
  (v37 §1, confirmed data condition).
- `repair()` is called with `main_target` and `side_target` set to the **parent's** zone sizes
  (v37 §4.3), so the mutation is size-preserving in expectation.
- Mandatory Legends are never selected as the free-index target.
- `db.get(m)` returns `Card | None` (loader.py:94–96) — never raises; all lookups are checked with
  `is None` where the value is used.

### 3.3 Dispatch in `_breed` (optimiser.py:133–148) — v41 corrected

The existing `_breed()` is modified to dispatch on `self.mandatory`.

**v40→v41: constrained-path attempt budget, typed rejection, and corrected acceptance.** The
constrained branch is wrapped in a bounded retry loop. If `mutate_constrained` or
`crossover_constrained` (after their internal `repair()` calls) produces a child that fails
`validate_deck`, or if the attempt budget is exhausted without producing enough legal children,
`_breed()` raises `InfeasibleDeckError` with `reason="breeding_exhausted"`. An `AssertionError`
from the constrained operators is treated as an **unhandled defect** (not a silent infeasibility
signal) and is re-raised as-is. The unconstrained branch is **byte-for-byte identical** to the
original.

> **v41 corrections to the v40 code in this section** (v40's prose/Notes were already correct; the
> code contradicted them and has now been made consistent):
> - **Acceptance was inverted.** v40 appended the child when `validate_deck(kid, self.db)` was
>   **non-empty** — i.e. when the child was *invalid* — and skipped legal children. v41 accepts a
>   child only when `not validate_deck(kid, self.db)` (legal) **and** `key(kid) != key(a)`
>   (distinct from parent A, matching the original acceptance at optimiser.py:146).
> - **Budget off-by-one in the report.** v40 incremented `attempts` to `max_attempts + 1` before
>   aborting and then reported `attempts_used = max_attempts + 1` while the message said "failed
>   after {max_attempts} attempts". v41 checks the budget **before** incrementing, so the stated
>   maximum is never exceeded and `attempts_used` reports the **exact** number of attempts actually
>   performed (`max_attempts`), consistently in both the message and `details`.

```python
    def _breed(self) -> list[tuple[Deck, Deck | None]]:
        kids = []

        def pick():
            cands = self.rng.sample(range(len(self.population)), min(3, len(self.population)))
            return self.population[max(cands, key=lambda i: self.fitness[i] if self.fitness else 0)]

        max_attempts = self.cfg.offspring * 3   # v41: finite budget (stated maximum)
        attempts = 0
        while len(kids) < self.cfg.offspring:
            if self.mandatory is not None:
                # Constrained: bounded attempt budget (v41).
                # Check BEFORE incrementing so the stated maximum is never exceeded and
                # attempts_used reports the exact number of attempts actually performed.
                # v42 (F6): the check also runs BEFORE parent selection (`a = pick()`)
                # so an exhausted budget consumes NO RNG state — `pick()`'s
                # `self.rng.sample` is never reached once the budget is spent.
                # (v41 placed the check AFTER `a = pick()`, so the final iteration
                # still consumed RNG state for an attempt that is never performed.)
                if attempts >= max_attempts:
                    raise InfeasibleDeckError(
                        f"constrained breeding failed after {attempts} attempts",
                        reason="breeding_exhausted",
                        offspring_requested=self.cfg.offspring,
                        attempts_used=attempts,
                    )
            a = pick()
            if self.mandatory is not None:
                attempts += 1
                try:
                    if self.rng.random() < 0.25 and len(self.population) > 1:
                        kid = crossover_constrained(a, pick(), self.db, self.rng, self.mandatory)
                    else:
                        kid = mutate_constrained(a, self.db, self.rng, self.mandatory)
                except AssertionError:
                    # v41: AssertionError from constrained operators = unhandled defect.
                    # Do NOT convert to InfeasibleDeckError; let it propagate.
                    raise
                if not validate_deck(kid, self.db):   # v41: accept only a LEGAL child
                    if key(kid) != key(a):
                        kids.append((kid, a))
                # else: child invalid — retry (budget already incremented above)
            else:
                # Unconstrained: original code, unchanged (genome.py:75-111, 114-124).
                if self.rng.random() < 0.25 and len(self.population) > 1:
                    kid = crossover(a, pick(), self.db, self.rng)
                else:
                    kid = mutate(a, self.db, self.rng)
                if key(kid) != key(a):
                    kids.append((kid, a))
        return kids
```

**Notes:**
- The unconstrained branch is **byte-for-byte identical** to the original (optimiser.py:142–145).
- The constrained branch does **not** alter the RNG call order of the unconstrained path.
- **`validate_deck(kid, self.db)`** is a post-`repair()` legality check. If the child is invalid,
  the loop retries (consuming one attempt). This is the **bounded fallback** — not a silent
  swallow. The attempt budget is finite; exhaustion raises `InfeasibleDeckError`.
- **v42 (F6): budget check precedes parent selection.** The `if attempts >= max_attempts` check
  now runs **before** `a = pick()`, so an exhausted budget consumes **no RNG state** (`pick()`'s
  `self.rng.sample` is never reached). v41's placement (check after `a = pick()`) consumed RNG
  state on the final, never-performed iteration and is superseded. This is observable in
  `ScriptedRng` tests: a budget-exhaustion scenario must leave the `sample` queue untouched at
  the point of failure.
- **`AssertionError`** from `mutate_constrained`/`crossover_constrained` (originating from
  `repair()`'s `assert not validate_deck(...)`) is **re-raised as-is**. It is an **unhandled
  defect** in the constrained operators, not a legitimate infeasibility signal. The plan does
  **not** blanket-convert `AssertionError` to `InfeasibleDeckError`.
- **Honesty note (v41, re-verified):** If `genome.py` cannot be modified (out of scope per the
  4-file manifest), `repair()` remains assert-based. The `_breed()` wrapper above provides the
  bounded fallback and typed exhaustion at the **caller** level. The `AssertionError` path is a **residual
  implementation-time verification requirement**: the implementation must confirm that
  `mutate_constrained` and `crossover_constrained` never produce a child that reaches `repair()`'s
  `assert` in a state that would raise `AssertionError` for a *legitimate* infeasibility (as
  opposed to a genuine defect). If such a state is found, `genome.py` must be modified (adding a
  typed rejection) and the 4-file manifest must be extended.

### 3.4 Constrained `repair()` assertion contract (v41, re-verified from v40)

**The contract.** `mutate_constrained` and `crossover_constrained` call `repair(d, db, rng)` at the
end of their operation. `repair()` ends with `assert not validate_deck(d, db)` (genome.py:63). If
the deck is still illegal after `repair()`'s repair steps, `AssertionError` is raised.
`validate_deck()` **returns a list of issues — an empty list means the deck is legal** (deck.py:41);
a non-empty list means at least one rule is violated. The pre-`repair()` and post-`repair()` checks
below are written against that contract.

**v41 resolution (3 layers, re-verified from v40):**

1. **Pre-`repair()` legality check (inside `mutate_constrained`/`crossover_constrained`).**
   Before calling `repair()`, the constrained operators check whether the deck is *repairable*:
   - Legend count is exactly `LEGEND_COUNT` (3).
   - The deck cannot be refilled to the operator's zone-size targets. **v46 supersedes the v42-F5/v45 pre-removal check** (v42 F5 superseded
     the v41 `len(pool)` check): `repair()` removes before it refills, so the operative condition is **post-removal addable copies** — for each pool
     card, `MAX_COPIES - (main + sideboard copies)` when that total is < 3. (v46 form: the operator requires `addable >= required`, with
      `required = max(0, target - min(post-removal size, MAIN_MAX, target))`, per zone; v42-F5,
      superseded, required
     `addable ≥ MAIN_MIN - sum(d.main.values())`. `repair()` only adds while `_total(d, c) < 3`
     (genome.py:61), so a pool of the right *size* can still lack addable copies because the deck
     already holds 3 copies of much of it. The §3.2/§4.2 code now uses this post-removal form.
   - (v46) an over-`MAX_COPIES` total is **not** a pre-check failure: `repair()` trims over-3
      deterministically (genome.py:45-49), so v46 no longer raises on it before `repair()`.
   If the deck is **not repairable** (e.g., too few cards in the pool to reach `MAIN_MIN` after
   removing a card that was the only copy of a mandatory Legend), the operator raises
   `InfeasibleDeckError(reason="pool_insufficient")` **before** calling `repair()`. This prevents
   the `assert` from firing in a predictable, typed way.

2. **Post-`repair()` validation in `_breed()` (bounded fallback).**
   Even after `repair()` succeeds (no `AssertionError`), `_breed()` validates the child with
   `validate_deck(kid, self.db)`. If invalid, the child is **not** added to the population and
   the loop retries (within the finite attempt budget). This is the **bounded fallback** — no
   silent swallow, no infinite loop.

3. **Typed exhaustion.** If the attempt budget is exhausted, `_breed()` raises
   `InfeasibleDeckError(reason="breeding_exhausted")`. No invalid child is ever added to the
   population, HOF, champion, or checkpoint.

**v42 reassessment (F5) — is B3 actually closed? No.** Re-verified against the actual
`repair()` (genome.py:36-64), `validate_deck()` (deck.py:41-94), `legal_pool()` (deckgen.py:10-14),
and `ram_limits()` (deck.py:33-38), per failure mode:

| `validate_deck` issue | Can `repair()` fix it? | Pre-check coverage | Residual risk to the `assert` |
|---|---|---|---|
| `RAM_LIMIT` | **Yes, by removal.** `repair()` drops every card not in `legal_pool()` (genome.py:41-44), and `legal_pool()` already excludes RAM-over-limit cards (deckgen.py:13-14). v41's claim that a "RAM-limit violation `repair()` cannot fix" can reach the assert is **inaccurate** — the violation itself is removed. | Indirectly: the resulting main-deck shortfall is covered by the addable-copy check. | Only the shortfall case, below. |
| `MAIN_SIZE` (below MIN) | Partially: refill loop (genome.py:57-62). | **v42 addable-copy check** covers the deterministic shortfall. | **Residual:** the refill is a *random* draw guarded at 5000 iterations — even with sufficient addable capacity it can theoretically exhaust the guard, and `genome.py` cannot be changed to fail typed. |
| `MAIN_SIZE` (above MAX) | Yes: shrink loop (genome.py:52-56). | Not needed. | None. |
| `SIDEBOARD_SIZE` (> 7) | Yes: shrink to `side_target` (≤ 7 for legal parents). | Not needed. | None. |
| `COPY_LIMIT` | Yes: enforced to 3 across both zones (genome.py:45-49). | The explicit max-copies check is belt-and-braces; `repair()` enforces it anyway. | None. |
| `LEGEND_COUNT` | No: `repair()` never touches `d.legends`. | Pre-check `len(d.legends) != LEGEND_COUNT`. | Operator bug producing wrong count → `AssertionError` is the *correct* defect signal. |
| `LEGEND_DUPLICATE_NAME` (after replacement) | No. | Constrained operators deduplicate replacement options by `Card.name` (§3.2/§4.2). | Operator bug → `AssertionError` is the correct defect signal. |
| `UNKNOWN_CARD` / `LEGEND_IN_*` | Yes (removal) / unreachable from legal parents + RAM-filtered pool. | — | None. |

**Conclusion (honest, v42):** The deterministic gaps in v41's pre-check (pool size vs. addable
copies; the inaccurate RAM claim) are **fixed in v42**. But an **absolute** in-scope guarantee
that no legitimate infeasibility can reach `repair()`'s `assert` is **not achievable**: the
guard-limited random refill (genome.py:57-62) leaves a nonzero residual probability even when
capacity is sufficient, and `genome.py` is out of the four-file manifest, so `repair()` cannot be
made to fail typed. The plan therefore does **not** claim B3 is fixed. **B3 is UNRESOLVED**
(§12): the 3-layer contract reduces the risk to (a) a low-probability guard exhaustion and
(b) operator defects, both of which surface as `AssertionError`, which `_breed()` re-raises as
an unhandled defect. Fully closing B3 would require extending the manifest to `genome.py`
(typed failure in `repair()`), which the plan does **not** do.

**What is NOT claimed:**
- The plan does **not** claim that `repair()` itself raises a typed error. `repair()` remains
  assert-based (genome.py is out of scope).
- The plan does **not** claim that `mutate_constrained`/`crossover_constrained` never raise
  `AssertionError` for a *legitimate* infeasibility (residual guard-exhaustion risk above).
  `AssertionError` from an operator *defect* (e.g., wrong legend count) is **correct** behaviour
  and is re-raised as-is. B3 (UNRESOLVED, §12) tracks this.

---

## 4. Crossover (corrected §3 of v36) — `sorted(set(...))` iteration, explicit repair targets

### 4.1 The defects in v36

1. **Unordered iteration.** v36's crossover used `for name in set(pa) | set(pb)`, which iterates a
   `set` in hash-dependent order. On CPython with a fixed seed, this *happens* to be deterministic
   for a given dict contents, but it is **not guaranteed** across Python versions or hash-seed
   settings (`PYTHONHASHSEED`). The requirement is: same seed → same result across **separate
   processes**. v37 replaces this with `sorted(set(pa) | set(pb))`.

2. **Repair targets.** v36's crossover called `repair(d, db, rng)` without explicit targets,
   relying on `repair()`'s internal defaults (`max(MAIN_MIN, min(MAIN_MAX, sum(d.main.values())))`).
   This is **incorrect** for constrained crossover: the union of two parents' cards may exceed the
   parent's main-deck size, and `repair()` will shrink to `MIN(50, union_size)` rather than to
   the **parent's** main size. The requirement is `main_target=sum(a.main.values())`,
   `side_target=sum(a.sideboard.values())`.

### 4.2 `crossover_constrained` — corrected implementation

```python
def crossover_constrained(a: Deck, b: Deck, db: CardDB, rng: random.Random,
                          mandatory: list[str]) -> Deck:
    """Constrained crossover: body cards from union of both parents (sorted), free Legends from a
    deduplicated-by-Card.name union pool, mandatory Legends inherited from parent a (deterministic).

    repair() is called with main_target=sum(a.main.values()) and side_target=sum(a.sideboard.values())
    (v37 §4.3).
    """
    mand_fullnames = set(mandatory)
    mand_names = {db.get(m).name for m in mandatory}

    # --- Legends: mandatory from parent a (deterministic), free from a deduplicated union pool.
    #     v37: free-Legend pool is deduplicated by Card.name before sampling (v37 §1).
    free_pool: list[Card] = []
    seen_names: set[str] = set()
    for lg in (list(a.legends) + list(b.legends)):
        card = db.get(lg)
        if card is None or card.card_type != CardType.LEGEND:
            continue
        if card.full_name in mand_fullnames:
            continue                     # mandatory: already fixed
        if card.name in mand_names:
            continue                     # mandatory's Card.name: exclude
        if card.name in seen_names:
            continue                     # duplicate Card.name: dedup (v37 §1)
        seen_names.add(card.name)
        free_pool.append(card)

    k = 3 - len(mandatory)
    if k == 0:
        legends = list(mandatory)
    else:
        if len(free_pool) < k:
            raise ValueError(
                f"crossover: only {len(free_pool)} distinct-name free Legends available, "
                f"need {k}")
        # Sort pool by full_name before sampling (v37 §12 determinism audit).
        pool_sorted = sorted(free_pool, key=lambda c: c.full_name)
        if len(free_pool) == k:
            chosen = pool_sorted          # no stochasticity needed (only one way to choose)
        else:
            chosen = rng.sample(pool_sorted, k)   # deterministic for fixed seed
        legends = list(mandatory) + [c.full_name for c in chosen]

    d = Deck(legends=legends, main={}, sideboard={})

    # --- Body cards: union of both parents, sorted for determinism (v37 §12).
    for zone_name in ("main", "sideboard"):
        pa, pb = getattr(a, zone_name), getattr(b, zone_name)
        out = getattr(d, zone_name)
        for name in sorted(set(pa) | set(pb)):     # v37: sorted (was set(...) in v36)
            n = pa.get(name, 0) if rng.random() < 0.5 else pb.get(name, 0)
            if n:
                out[name] = n

    # v46 (F1): pre-`repair()` capacity check — computed on the POST-removal deck state.
    # repair() removes BEFORE it refills (genome.py:41–56): (a) out-of-pool cards are deleted
    # from both zones (L41–44), (b) over-3 copies are trimmed, main zone first (L45–49), and
    # (c) main is trimmed to MAIN_MAX then both zones to their targets (L52–56). Only then does
    # it refill (L57–62), adding a card only while _total(d, c) < 3 (L61), guarded at 5000.
    # So the refill demand is `target − (zone size after removals)` — NOT `target − pre-removal
    # size` (the v42-F5/v45 defect), and addable copies must be counted on the post-removal state.
    # v45's over-MAX_COPIES raise is removed: repair() trims over-3 deterministically (L45–49),
    # so an over-3 child is repairable, not infeasible.
    main_target = sum(a.main.values())              # parent a's zone sizes (v37 §4.3)
    side_target = sum(a.sideboard.values())

    if len(d.legends) != LEGEND_COUNT:             # repair() never touches d.legends
        raise InfeasibleDeckError(
            f"crossover produced {len(d.legends)} legends (expected {LEGEND_COUNT})",
            reason="pool_insufficient",
        )

    pool = legal_pool(db, d.legends)
    allowed = {c.full_name for c in pool}

    # v49 (F1): model repair()'s removals in their EXACT order (genome.py:41–56):
    #   (a) out-of-pool deletion from both zones                    (L41–44)
    #   (b) over-3 trim, main zone first, then sideboard            (L45–49)
    #   (c) main trimmed to MAIN_MAX, then to main_target;
    #       sideboard trimmed to side_target                        (L52–56)
    # (a)–(b) are deterministic. Step (c) removes copies one at a time via rng.choice
    # (L53, L55), so WHICH cards it removes is random — but after (b) every card's total
    # is <= MAX_COPIES and the refill gate is _total < 3 (L61), so EACH copy removed by
    # (c) releases exactly one addable copy (headroom 3 -> 2 -> 1 -> 0), independent of
    # which card. The deterministic pre-check therefore needs only the COUNT of copies (c)
    # removes, not their identities. v47 folded (c) into the `required` bound via
    # min(S0, MAIN_MAX, target) WITHOUT adding back the copies (c) frees, so a zone ABOVE
    # its target while the other is BELOW it (reachable in crossover, §4.2) was rejected
    # although repair() would have refilled it.
    def _post_removal(main: dict[str, int], side: dict[str, int]):
        m = {n: c for n, c in main.items() if n in allowed}          # (a) genome.py:41–44
        s = {n: c for n, c in side.items() if n in allowed}          # (a) genome.py:41–44
        for name in list(m):                        # (b) main zone trimmed first (L45–49)
            over = m[name] + s.get(name, 0) - MAX_COPIES
            if over > 0:
                m[name] -= min(over, m[name])
                if m[name] <= 0:
                    del m[name]
        for name in list(s):                        # (b) sideboard zone second
            over = m.get(name, 0) + s[name] - MAX_COPIES
            if over > 0:
                s[name] -= min(over, s[name])
                if s[name] <= 0:
                    del s[name]
        return m, s

    main_after, side_after = _post_removal(d.main, d.sideboard)
    s0_main = sum(main_after.values())
    s0_side = sum(side_after.values())

    # (c) final zone sizes after the MAIN_MAX/target trims (genome.py:52–56, in order:
    # main to MAIN_MAX, then main to main_target, then sideboard to side_target —
    # the composition of successive "trim to X" steps is min(S0, ...) regardless of order).
    s_main_final = min(s0_main, MAIN_MAX, main_target)
    s_side_final = min(s0_side, side_target)
    required_main = max(0, main_target - s_main_final)
    required_side = max(0, side_target - s_side_final)
    required = required_main + required_side
    freed_by_trim = (s0_main - s_main_final) + (s0_side - s_side_final)   # copies (c) removes

    # addable copies under the shared 3-copy limit: pool cards with post-(a)+(b) total < 3
    # contribute (3 - total) each (the exact refill gate, genome.py:61), PLUS one addable
    # copy released per copy removed by the (c) trims (freed_by_trim above).
    addable = 0
    for c in pool:
        t = main_after.get(c.full_name, 0) + side_after.get(c.full_name, 0)
        if t < MAX_COPIES:
            addable += MAX_COPIES - t

    if addable + freed_by_trim < required:
        raise InfeasibleDeckError(
            f"post-removal main/side sizes {s0_main}/{s0_side} (final {s_main_final}/"
            f"{s_side_final}) cannot be refilled to targets {main_target}/{side_target}: "
            f"need {required} copies, pool ({len(pool)} cards) offers {addable} addable "
            f"plus {freed_by_trim} freed by the MAIN_MAX/target trims after crossover",
            reason="pool_insufficient",
            required_copies=required,
            addable_copies=addable,
            pool_size=len(pool),
            main_after=s0_main,
            side_after=s0_side,
            main_target=main_target,
            side_target=side_target,
            freed_by_trim=freed_by_trim,
        )

    # repair with explicit targets (v37 §4.3).
    return repair(d, db, rng, main_target=main_target, side_target=side_target)
```

**v46 pre-repair check (corrected).** The capacity check above is performed **before** `repair()`
is called in `crossover_constrained`. It models all three of `repair()`'s deterministic removal
classes — out-of-pool deletion, over-3 trim (main zone first), and the `MAIN_MAX`/target trim
(genome.py:41–56) — and compares the required refill (`target − post-removal zone size`) against
the pool's **post-removal** addable copies (pool cards whose post-removal `_total < 3`, the exact
refill gate at genome.py:61). A deterministic capacity shortfall raises a typed
`InfeasibleDeckError(reason="pool_insufficient")` before `repair()` is ever called. **v46
correction (F1):** v42-F5/v45 measured both the required refill and the addable copies on the
*pre-removal* deck state; because `repair()` removes cards before it refills, the true demand can
exceed that value, so v46 recomputes both on the post-removal state. v46 also drops the v45
over-`MAX_COPIES` raise (a false positive — `repair()` trims over-3 deterministically). **v49
(F1) correction:** the v48 `addable += freed_by_trim` merge is removed — `addable` and
`freed_by_trim` remain two **separate named states**, and the check is
`addable + freed_by_trim >= required` (§3.2). **v58 (F4):** the §4.2 pre-check is the
**identical 6-step capacity definition** as the §3.2 F14 canonical block (same removal order,
same two disjoint named states, same sufficiency check) — cited here by reference, not
restated. **Honesty
note:** the check covers the *deterministic* capacity shortfall only; `repair()`'s refill is a
guard-limited (5000-iteration) random draw (genome.py:57–62) and `genome.py` cannot be modified
(out of the 4-file manifest), so a nonzero residual risk remains — the bounded random refill and
any operator-defect `AssertionError` both surface as `AssertionError`, which `_breed()` re-raises
as an unhandled defect (see §3.3, §3.4; B3, §12).

**Key properties (v37 §1, §4, §12):**
- `sorted(set(pa) | set(pb))` — deterministic across processes (v37 §12).
- Free-Legend pool is **deduplicated by `Card.name`** before sampling (v37 §1, confirmed data
  condition: Goro Takemura, Jackie Welles, V each appear twice).
- Mandatory Legends are **inherited deterministically** (not sampled), preserving exact `full_name`
  identity.
- `repair()` is called with `main_target=sum(a.main.values())` and
  `side_target=sum(a.sideboard.values())` — **correct code, not a comment** (v37 §3).
- No unordered set iteration feeds RNG in any new constrained path (v37 §12 audit complete).

### 4.3 `repair()` targets — why explicit values are required

`repair()` (genome.py:36–64) computes its targets internally:

```python
# genome.py:50-51
main_target = main_target if main_target is not None else max(MAIN_MIN, min(MAIN_MAX, sum(d.main.values())))
side_target = side_target if side_target is not None else max(0, min(SIDE, sum(d.sideboard.values())))
```

For a union of two parents' cards, `sum(d.main.values())` may exceed `MAIN_MAX` (50), so the
internal default clamps to 50. But the **parent's** main deck may have been 40. The child should
inherit the parent's size, not the clamped union size. Passing `main_target=sum(a.main.values())`
and `side_target=sum(a.sideboard.values())` ensures the child's zone sizes match parent `a`'s,
which is the correct semantic for a crossover child.

`repair()` still asserts legality at line 63 (`assert not validate_deck(d, db)`) as a safety net,
but the explicit targets are the **primary** mechanism for size preservation (v37 §6).

---

## 5. Determinism audit (v37 §4) — `sorted()` for all unordered iterations feeding RNG

### 5.1 Audit of all new constrained code paths

| Path | Unordered iteration? | v37 fix |
|------|---------------------|---------|
| `mutate_constrained` — `rng.choice(d.main)` | Yes (dict) | `rng.choice(sorted(d.main))` |
| `mutate_constrained` — `rng.choice(d.sideboard)` | Yes (dict) | `rng.choice(sorted(d.sideboard))` |
| `mutate_constrained` — `rng.choice(sub_ops)` | No (list, but sorted) | `rng.choice(sorted(sub_ops))` |
| `mutate_constrained` — `rng.choice(["body", "free_legend"])` | No (literal list) | Already deterministic; no fix needed |
| `mutate_constrained` — `rng.choice(free_indices)` | No (list) | Indices in deck order; no fix needed |
| `mutate_constrained` — `rng.choice(options)` | No (list) | Options built in `db.legends` order (deterministic); name-dedup applied |
| `crossover_constrained` — `for name in set(pa) \| set(pb)` | Yes (set) | `for name in sorted(set(pa) \| set(pb))` |
| `crossover_constrained` — `rng.sample(pool, k)` | No (sorted list) | `pool_sorted = sorted(pool, key=lambda c: c.full_name)` before sample |
| `_random_free_legends` — `rng.sample(pool, k)` | No (list) | Pool is in `db.legends` order (deterministic); name-dedup applied |
| `_deck_mandatory_ok` — set membership | No RNG | N/A |
| `_init_population_constrained` — `seen` set | No RNG (membership test only) | N/A |

### 5.2 Guarantee (Level A — ordering; see §6.2 for the full three-level scope)

After the fixes above, **no new constrained code path iterates an unordered collection (set, dict
without sorted()) before consuming RNG**. This establishes **Level A** determinism (ordering within
a path) for all new constrained paths. The existing unconstrained code (`mutate()`, `crossover()` in
genome.py) is **not modified** — their existing behaviour is the baseline the harness compares
against.

**Cross-process determinism (Level B).** For a fixed `seed`, the `random.Random(seed)` instance
produces the same sequence of values regardless of process. The only source of cross-process
non-determinism in the constrained paths was unordered set/dict iteration feeding RNG; that is now
eliminated (§5.1). This establishes **Level B** (operator cross-process) for `mutate_constrained`
and `crossover_constrained`, verified by `test_crossover_constrained_deterministic_across_processes`
(§10.2#6). **Level C (full run) is NOT claimed** — see §6.2.

---

## 6. Seed dedup and capping (v37 §6) + narrowed determinism guarantee (v38 §6.2)

### 6.1 Seed dedup and capping — already implemented in §2.4

The corrected `_init_population_constrained()` in §2.4 implements:
- Single shared `seen` set (`key()`) for seeds AND generated decks.
- `if len(self.population) >= c.population: break` — never accept more than `c.population`.
- `self.initial = list(self.population)` — exactly the accepted population.
- Dedup check: `k = key(d); if k in seen: continue`.

This is complete. No additional code is needed beyond §2.4.

### 6.2 Determinism guarantee (v38: three levels, narrowly claimed)

v37 implied **full-run determinism** (same seed → identical output for a whole optimiser run). v38
narrower this to **three levels**, claiming only the first two and explicitly **not** claiming the third:

| Level | Claim | Basis |
|-------|-------|-------|
| **A — ordering within a path** | **Guaranteed** for all new constrained paths. | Every constrained path that iterates an unordered collection (set, dict) before consuming RNG is replaced with `sorted()` or a list-ordered iteration (§5.1 audit). The `random.Random(seed)` sequence is consumed in a fixed order, so the same seed produces the same values. |
| **B — operator cross-process** | **Guaranteed** for constrained mutation and crossover. | `mutate_constrained` and `crossover_constrained` are pure functions of (deck, db, rng, mandatory) for a fixed seed. Two separate Python processes invoking the same operator with the same seed produce the same `key()`. Verified by `test_mutate_constrained_deterministic_across_processes` (§10.2#5) and `test_crossover_constrained_deterministic_across_processes` (§10.2#6). Each test runs the operator in a **genuinely separate Python subprocess** (via `subprocess.run([sys.executable, "-c", script])`), supplies the DB path, input decks, seed, and RNG setup via a JSON-serialisable payload, and compares the resulting deck `key()` **byte-for-byte**. Non-zero exit, malformed output, or timeout fail the test. |
| **C — full run** | **NOT claimed.** | A full optimiser run depends on `time.time()` (generation timing in `history.csv` / `report.md`), ProcessPool scheduling (`workers > 1`), and the OS scheduler. Even with `workers=1`, the timing fields make a byte-identical full-run output non-deterministic. The Stage 1/2 comparison **normalises** timing (`(Xs)` → `({seconds}s)`) before hashing, so it does **not** claim Level C — it claims the **deterministic fields only** (best-deck hash, normalised report SHA-256, holdout winrate, holdout CI). |

**`workers=1` is required** for the comparisons that are claimed (Stage 2 parity, cross-process
operator determinism). With `workers > 1`, ProcessPool scheduling introduces non-determinism that
even Level B does not guarantee for the full run.

**Cross-process tests (v39 correction 3; inline, B2).** Two tests —
`test_mutate_constrained_deterministic_across_processes` (§10.2#5) and
`test_crossover_constrained_deterministic_across_processes` (§10.2#6) — each run the operator in a
**genuinely separate Python subprocess** via `subprocess.run([sys.executable, "-c", script], ...)`.
The child script:
1. Receives a JSON-serialisable payload on stdin (DB path, input deck dicts, seed, ScriptedRng
   queues, mandatory set) or via a temp-file path passed as an argument.
2. Reconstructs the DB, decks, and RNG setup, invokes the operator with a `ScriptedRng`, and
   serialises the result deck to a stable representation (sorted JSON of card keys).
3. Prints the stable representation to stdout.

The parent:
1. Captures stdout and compares it **byte-for-byte** to the in-process result.
2. Fails the test on non-zero exit, malformed/empty stdout, or timeout (default 60 s).

This does **not** require a separate `deterministic_ops_check.py` script (which would add a 5th file).
The inline `-c` script is generated by the test function at runtime. This keeps the 4-file manifest
intact (B2 resolved).

**Honest scope.** The plan does **not** claim that two full optimiser runs with the same seed produce
byte-identical output. It claims that (A) the ordering of RNG consumption within each constrained path
is deterministic, and (B) the constrained operators are cross-process deterministic for a fixed seed.
Level C is out of scope and is not claimed. This is stated honestly in the §13 verdict (gate 9).

### 5.3 `PYTHONHASHSEED` policy (v40)

**The issue.** Python's `PYTHONHASHSEED` environment variable controls hash randomization for
`str`, `bytes`, and other hashable types. When `PYTHONHASHSEED` is not set (or set to `"random"`),
each Python process uses a different hash seed, which affects the iteration order of `set` and
`dict` (when iteration order is not explicitly controlled). This is a **cross-process variation
source** that can affect any code path that iterates an unordered collection.

**The v40 policy.**

1. **Fixed value.** The plan mandates a **fixed `PYTHONHASHSEED` value** (e.g., `"0"`) for all
   Stage 1 and Stage 2 subprocess launches. The value is defined in the harness configuration and
   is the same for both processes.

2. **Set before process start.** `PYTHONHASHSEED` must be set in the **environment** of the
   subprocess **before** the process starts. Setting it inside the running process (e.g., via
   `os.environ` after startup) is **ineffective** — the hash seed is fixed at interpreter
   initialization. The harness uses `subprocess.run(..., env={...})` with
   `PYTHONHASHSEED="0"` in the `env` dict.

3. **Recorded in Stage 1 capture.** The Stage 1 capture (harness output) must include the
   `PYTHONHASHSEED` value that was used: `"pythonhashseed": HASHSEED`. This is part of the
   **configuration identity** record. A Stage 1 capture **missing the field is a Stage 2
   failure**, not a default — see point 4.

4. **Part of Stage 1/2 configuration identity (active rejection).** The Stage 2 harness reads
   the Stage 1 capture, extracts the recorded `"pythonhashseed"` value, and verifies it matches
   the current `HASHSEED` constant **and** that the same value is present in the `env` dict the
   harness is about to pass to the Stage 2 subprocess. **Any of the three failing — field absent,
   recorded value mismatched, or the subprocess `env` dict missing the key — makes the Stage 2
   run fail with a clear error before the optimiser is launched.** This is an **active
   rejection**, not a warning: the harness must not fall back to the ambient environment.

5. **Applied by the harness to both launched optimizer processes — enforced in code.** Every
   optimizer-launch `subprocess.run` call in `tests/baseline_harness.py` — the
   `_run_optimiser_subprocess` launch (§7.4) and the two cross-process determinism test
   launches (§10.2#5/#6) — builds its `env` dict as
   `env = {**os.environ, "PYTHONHASHSEED": HASHSEED}` **before** launch. This is the
   **enforcement** mechanism: the value enters the child environment at process start (where
   Python reads it), so it is effective. A harness that omits the key from the `env` dict — even
   if `HASHSEED` is defined at module level — is a **policy violation** and must be caught at
   review; the constant alone enforces nothing. **v57 (F17):** this policy scopes to the
   optimizer launches only. The §7.4 Git provenance subprocesses (`_git_commit()`,
   `_git_clean()`, `_reverify_git_commit()`) are **not** optimizer launches: the §7.4
   pseudocode passes them **no** `env` override, they inherit the ambient environment, and
   they require **no** `PYTHONHASHSEED` pinning — the seed self-report/verification
   discipline of points 2 and 6 applies to the optimizer subprocesses, not to Git provenance
   calls.

6. **Verified in the launched process (Stage 1 self-check).** The Stage 1 child script, as its
   first action, prints a self-verification line:
   `print("PYTHONHASHSEED=" + os.environ.get("PYTHONHASHSEED", "<unset>"))`. The parent
   runs the child as a genuinely separate process (`subprocess.run(..., capture_output=True,
   check=True)`, §7.4 `_run_optimiser_subprocess`) and, **after `subprocess.run` returns**,
   takes the **first line** of the captured `stdout` and **asserts** it equals
   `PYTHONHASHSEED=0` (i.e. `PYTHONHASHSEED={HASHSEED}`) — the child self-reports the seed it
   actually received, and the parent verifies the child-reported value from the captured
   output **before** the rest of the run's output is accepted (**v57 (F17)** timing: the
   verification happens **after** `subprocess.run` returns — the child reports, the parent
   checks the captured line — not "before the output is captured"). Because `PYTHONHASHSEED`
   is read by the interpreter at startup, a child that reports `<unset>` or a different value
   proves the `env` dict was not applied — and the Stage 1 capture is **discarded as
   invalid** (not recorded). This converts point 5 from a code-review convention
   into a runtime-verified property.

**Scope and limitations.**
- This policy controls **one** cross-process variation source (hash randomization). It does
  **not** guarantee full optimiser determinism (Level C is still not claimed).
- The policy is **mandatory** for the Stage 1/2 baseline comparisons. The harness must fail
  loudly if the `PYTHONHASHSEED` value is not set or is inconsistent between Stage 1 and
  Stage 2.
- The `PYTHONHASHSEED` value is **not** a secret or sensitive configuration; it is a
  reproducibility control. The recommended value is `"0"` (deterministic hash seed), but any
  fixed value works as long as it is consistent.

**Implementation requirement.**
- `tests/baseline_harness.py` must define `HASHSEED = "0"` (or equivalent) at module level.
- All optimizer-launch `subprocess.run` calls in the harness (the `_run_optimiser_subprocess`
  launch and the §10.2#5/#6 cross-process test launches; **v57 (F17):** the §7.4 Git provenance
  subprocesses are **excluded** — no `env` override, no `PYTHONHASHSEED` pinning) must pass
  `env={**os.environ, "PYTHONHASHSEED": HASHSEED}`.
- The Stage 1 capture JSON must include `"pythonhashseed": HASHSEED`.
- The Stage 2 harness must read `"pythonhashseed"` from the Stage 1 capture and verify it matches
  the current `HASHSEED` constant. Mismatch → `AssertionError` with a clear message
  (**v57 (F17):** reconciled to the executable pseudocode, which raises `AssertionError` in
  §7.4 (`_run_optimiser_subprocess`) and §7.5 (Stage 2 seed check) — the pseudocode is the
  spec; the earlier `SystemExit` wording is superseded).

**Test coverage and verification (v42 F2: made explicit).**
- **Enforcement** is in the harness `env` dict (point 5); **verification** has two independent
  layers, not just an implicit side-effect of the determinism tests:
  - **Stage 1 runtime self-check** (point 6): the child reports its `PYTHONHASHSEED`; the
    parent asserts it equals `HASHSEED` before recording the capture. This is an **explicit**
    runtime check, not an assumption.
  - **Stage 2 active rejection** (point 4): a capture missing `"pythonhashseed"` or carrying a
    mismatched value fails Stage 2 loudly.
- The cross-process determinism tests (§10.2#5/#6) remain a **secondary** signal: they also set
  `PYTHONHASHSEED="0"` in their `env` dict and compare byte-for-byte, so an unset/inconsistent
  seed would surface there too — but they are **not** the enforcement or the primary verification.
- The Stage 1 capture format **must** include `"pythonhashseed"` (enforced by the Stage 2 active
  rejection, point 4), not merely documented.

---

## 7. Baseline harness (corrected §7 of v36, then §7 of v37) — real staged workflow

### 7.1 The defects (v36 pseudocode + v37 source-hash contradiction)

v36's harness was **pseudocode** that did not:
1. **Capture Stage 1 pre-implementation.** v36 did not specify *when* (pre-change) or *how*
   (immutable file) to do it. If Stage 1 is captured with post-change code, it is not a valid baseline.
2. **Compare Stage 2 explicitly.** v36 did not specify **which fields** to compare (best-deck hash,
   normalised `report.md`, other specified fields).
3. **Construct Stage 3 genuinely constrained.** v36 did not show the actual `Config(...)` +
   `Optimiser(...)` construction, leaving ambiguity about whether it was a real constrained run.
4. **Independently invocable stages.** v36 did not make clear that Stage 1 must be captured against
   pre-change evidence (the qualifying commit or snapshot established before the change is applied;
   v48 F3: Stage 2's identity checks alone cannot prove creation time — the pre-implementation
   preservation gate B1 is the process control).

**v37's residual defect (corrected by v38).** v37's Stage 2 required `optimiser.py`, `genome.py`,
**and** `__init__.py` all to keep their Stage 1 SHA-256. That is a **design contradiction**: the
implementation (the thing under test) modifies `optimiser.py` (new `_init_population_constrained`,
`_breed` dispatch, `_save_generation` `legends` key, `_load` verification, `Config.mandatory_legends`,
`max_init_attempts`) and `__init__.py` (new exceptions + re-export), so those hashes *will* change.
Only `genome.py` is expected to be **unchanged** — the new constrained functions live in
`optimiser.py` per the four-file manifest. v38 classifies the files (out-of-scope vs in-scope),
requires only `genome.py` to keep its Stage 1 hash, records the other two as **post-change**
provenance (not compared), and establishes behavioural parity by the **output** comparisons.

### 7.2 Harness design + source-file classification (`tests/baseline_harness.py`, new file)

The harness is a **script** (not a pytest test) invoked with subcommands:

```
python tests/baseline_harness.py stage1 --out <dir> --seed <int> --population <int> --generations <int>
python tests/baseline_harness.py stage2 --stage1 <dir> --out <dir> --seed <int> --population <int> --generations <int>
python tests/baseline_harness.py stage3 --out <dir> --seed <int> --population <int> --generations <int> --legends <L1> [L2 L3]
```

Only **real CLI flags** are used (from `optimiser.py` `main()`, optimiser.py:314–344, which
defines **19** flags). The harness's `_optimiser_cli()` (§7.4) passes **15** of them — exactly
the flags that carry the shared configuration values: `--data`, `--fmt`, `--agent`,
`--population`, `--offspring`, `--generations`, `--gauntlet`, `--matches`, `--holdout`,
`--holdout-matches`, `--holdout-every`, `--hof`, `--seed`, `--workers`, `--out`. The remaining
**4** flags (`--resume`, `--seed-decks`, `--benchmark-decks`, `--no-paired-report`) are all
optional with defaults and are **correctly omitted** (default behaviour is what the harness
needs). The harness does **not** invent new CLI flags; it constructs `Config` and `Optimiser`
in-process for Stage 3. **(v58 (F7): the v57 "4 flags" sentence was stale — it listed only
`--population`, `--generations`, `--seed`, `--out` while §7.4's `_optimiser_cli()` passed 15;
this sentence now matches §7.4 and the actual argparse exactly.)**

**v48 (F6): `out_dir` location requirement (v47 F3, completed).** The Stage 1
output (capture files, `best_deck.json`, `report.md`, etc.) is written to `out_dir` by the
optimiser subprocess. If `out_dir` is inside the repository and not git-ignored, the generated
files appear as untracked entries in `git status --porcelain`, causing the clean-tree check
(`_git_clean()`, §7.4) to fail. The same requirement applies to Stage 2 and Stage 3 `out_dir`
(their outputs are also written to the filesystem and could contaminate the working tree).
`_validate_out_dir_location()` (§7.4) enforces this at entry to `stage1()`, `stage2()`, and
`stage3()` — **before any output write** — alongside each stage's existing non-empty "refuse
to overwrite" guard (both guards run before the first filesystem write; neither creates or
modifies a file).

**v49 (F6) precise behavior.** The location check is on the *location*, not on existence:
- **Absolute or relative:** `out_dir` is resolved with `resolve()` before comparison; a relative
  path is interpreted against the process CWD and judged by its resolved absolute form.
- **Symlinked:** `resolve()` follows symlinks, so a symlink is judged by its resolved target's
  location, not its literal position.
- **Non-existent path:** allowed — the check is on the *location*, not existence; each stage
  creates the directory on first write. A non-existent path is allowed **only when its resolved
  location is safe** (outside the project root, or inside it and proven ignored). An **existing
  non-empty** directory is a separate concern and is rejected by the stage's non-empty guard, not
  by the location check.
- **Outside the project root:** accepted (subject to the snapshot exclusion below).
- **Project root (established independently of Git, v50 (F6); `cwd` pin, v51 (F6)):** the root is
  `Path(__file__).resolve().parents[1]` — this file is `tests/baseline_harness.py`, so the
  project root is its grandparent directory. It does **not** depend on Git, so a missing or
  failing repository can never bypass it. **v51 (F6):** every Git subprocess call in
  `_validate_out_dir_location()` is pinned to this root with an explicit **`cwd=project_root`** —
  the Git-state determination (repository detection, ignore check) is made *at the project
  root*, never at the process CWD, so the outcome is independent of where the harness happens
  to be invoked from. **v52 (F8):** the same project-root identity (`Path(__file__).resolve().parents[1]`) now anchors `_snapshot_root()` as well, so the provenance-snapshot exclusion and this location check use the identical root and are both independent of the process CWD.
- **3-situation split (v50 (F6); mechanism v51 (F6)), distinguished from one another and
  fail-closed:**
  - **Situation 1 — repository positively detected (`git rev-parse --show-toplevel` rc 0, run
    at `cwd=project_root`):** inside the project root, **accept only on `git check-ignore -q`
    success** (rc 0 at `cwd=project_root`, covered by `.gitignore` or `.git/info/exclude`);
    **any** failed `check-ignore` (rc != 0, including a Git failure) **rejects (fail-closed)**.
    Outside the project root: accept (subject to the snapshot exclusion).
  - **Situation 2 — "not a repository" **positively established** (v51 (F6)):** the `git
    rev-parse --show-toplevel` probe (at `cwd=project_root`) returns **non-zero AND its stderr
    carries Git's own "not a git repository" diagnostic** (matched case-insensitively). This
    positive establishment — **not** a bare non-zero return code — is what qualifies a state as
    "no repository". Inside the project root, **reject (fail-closed)** — there is no repository
    here to prove ignore, so an in-root location cannot be proven safe (limitation stated).
    Outside the project root: accept (subject to the snapshot exclusion).
  - **Situation 3 — Git unavailable / command execution failed / unexpected non-zero WITHOUT
    the positive no-repo diagnostic (v51 (F6)):** the executable could not be started, or the
    probe failed in a way Git's own diagnostics do not identify as "not a git repository".
    This is **not** proof of "no repository" (it is an execution failure or an ambiguous
    failure, a state **distinct** from Situation 2). **An ambiguous outcome is classified here,
    never in Situation 2.** The **independent project-root check still applies**: inside the
    project root, **reject (fail-closed)**; outside, accept (subject to the snapshot exclusion).
    Situations 2 and 3 are reported with **distinct messages** (each names its own situation),
    but BOTH reject an in-root location — neither is a fail-open pass.
- **Provenance snapshot exclusion (v48, retained, now unconditional-first):** `out_dir` must
  **not** fall inside the independently preserved provenance snapshot directory (the root
  returned by `_snapshot_root()`, §7.4). Writing stage outputs into the preserved pre-change
  evidence would corrupt exactly the evidence Stage 2 re-verifies. This exclusion applies
  **unconditionally in all three situations** above — it runs first, independently of the
  Git-state outcome.

There is **no fail-open fallback**: when the Git state cannot be established (situations 2 or 3),
the location is still judged against the independent project root, and an in-root location is
**rejected** rather than accepted.

This does **not** weaken the clean-tree gate — it ensures the gate's precondition (no untracked
files in the tree) is achievable and that the provenance evidence stays untouched. **Tests:** the
three-situation contract, the `cwd=project_root` pin, and the provenance-snapshot exclusion are
genuinely uncovered by the existing suite (test #26 covers the pre-`repair()` capacity check, not
`out_dir` location). v51 (F7) therefore adds a **dedicated parametrized test**
`test_validate_out_dir_location` (§10.2 row 27: one function, **7 parametrized cases** — in-root
git-ignored **accept**; in-root non-ignored **reject**; positive no-repo **reject**; Git
unavailable **reject**; unexpected execution failure **reject, distinguished from no-repo**
(Situation 3 message, not the Situation 2 message); snapshot path **reject regardless of Git
state**; safe outside-project **accept** — and it verifies **every** Git command is run with
**`cwd=project_root`**). The test totals are **29 new functions / 48 new cases** and **57
functions / 83 cases total** (v51 (F7) adds test #27 ×7; v52 (F8) adds test #28 —
`test_snapshot_root_independent_of_cwd`, §10.2 row 28; v54 (F10) adds test #29 —
`test_git_provenance_subprocesses_anchored_to_project_root`, §10.2 row 29; the existing 28 functions / 35 cases are
unchanged). v52 (F9) completes the test #27 contract (parametrization enumeration, collected case
IDs, per-case strengthened assertions) without changing its collected count (7); v55 (F11) completes the test #29 contract — the `_establish_provenance()` case now exercises the real helper path, including its calls to `_git_commit()` and `_git_clean()`, with the complete ordered per-case command lists and `cwd=_PROJECT_ROOT` asserted for every provenance Git subprocess — without changing its collected count (4).

**Source-file classification (the v38 fix for the hash contradiction).** The implementation modifies
`optimiser.py` and `__init__.py`; it must **not** modify `genome.py` (the new constrained functions
live in `optimiser.py` per the manifest). v38 therefore treats the three files differently:

| File | Class | Stage 1 records | Stage 2 checks |
|------|-------|-----------------|----------------|
| `src/ctcg/optim/genome.py` | **out-of-scope (must be unchanged)** | pre-change SHA-256 | **must equal** Stage 1 (byte-identical) |
| `src/ctcg/optim/optimiser.py` | in-scope (expected to change) | pre-change SHA-256 (provenance) | record **post-change** SHA-256 **separately**; do NOT compare to Stage 1 |
| `src/ctcg/optim/__init__.py` | in-scope (expected to change) | pre-change SHA-256 (provenance) | record **post-change** SHA-256 **separately**; do NOT compare to Stage 1 |

The **behavioural parity** of the unrestricted path is established by the **output** comparisons
(best-deck hash, normalised `report.md` SHA-256, holdout win rate, holdout CI, and the deterministic
extras below), **not** by requiring modified source files to have identical hashes. Source provenance
(what the source was at each stage) is recorded **separately** from behavioural equivalence. v37
conflated these two distinct claims; v38 no longer does.

### 7.3 Shared configuration (v39: Stage 1/2 identity check)

Stages 1 and 2 must run with **identical** Config parameters. v39 defines a single shared config
dict that both stages use, and Stage 2 verifies the Stage 1 capture's config against the current
config before running. A mismatch is a **configuration-identity failure** and the Stage 2 run does
not proceed.

```python
def baseline_config(seed: int, population: int, generations: int, out_dir: Path) -> dict:
    """The single shared configuration for Stages 1 and 2. Stage 2 verifies this against the
    Stage 1 capture before running. Any mismatch is a configuration-identity failure."""
    return {
        "seed": seed,
        "population": population,
        "offspring": population,
        "generations": generations,
        "format": "bo3",
        "agent": "greedy",
        "gauntlet": 6,
        "matches": 2,
        "holdout": 8,
        "holdout_matches": 2,
        "holdout_interval": 2,
        "HOF_size": 4,
        "workers": 1,
    }

def assert_config_identity(capture_config: dict, current_config: dict) -> None:
    """Verify that the Stage 1 capture config matches the current config. Raises
    AssertionError on any mismatch (configuration-identity failure)."""
    for key in ("seed", "population", "offspring", "generations", "format", "agent",
                "gauntlet", "matches", "holdout", "holdout_matches", "holdout_interval",
                "HOF_size", "workers"):
        if capture_config.get(key) != current_config.get(key):
            raise AssertionError(
                f"Configuration identity FAILED: {key} "
                f"stage1={capture_config.get(key)!r} current={current_config.get(key)!r}")
```

**Key property (v39 correction 4):** one shared configuration definition is used by both Stage 1
and Stage 2. The fields are: `seed`, `population`, `offspring`, `generations`, `format`, `agent`,
`gauntlet`, `matches`, `holdout`, `holdout_matches`, `holdout_interval`, `HOF_size`, `workers`.
Stage 2 calls `assert_config_identity(capture1["config"], baseline_config(...))` **before** running
the optimiser. A mismatch is a configuration-identity failure and the Stage 2 run does not proceed.

### 7.4 Stage 1 — pre-implementation capture (immutable, provenance; v42 F3: established, verifiable identity)

**v42 (F3).** The Stage 1 capture must record an **independently verifiable pre-change
identity** — not merely hashes. The helper below *establishes* the method at capture time and
*verifies* it (a "verified" snapshot whose per-file hashes do not match the in-tree files is
not accepted; an empty result is recorded as `""`, which Stage 2 then **actively rejects** —
§7.5). Stage 2 additionally enforces method-specific verifiability: a method string that lacks
its backing recorded fields is rejected.

```python
import hashlib, json, os, re, subprocess

HASHSEED = "0"   # v43 F2 / §5.3: fixed PYTHONHASHSEED for all Stage 1/2 subprocess launches

def _optimiser_cli(cfg_dict: dict, out_dir: Path) -> list[str]:
    """Translate the shared configuration (§7.3) into the real CLI flags of optimiser
    main() (optimiser.py:314–344). The harness uses only real flags — it does not invent
    new ones (§7.2)."""
    return ["--data", str(Path(__file__).resolve().parents[1] / "data"),
            "--fmt", cfg_dict["format"],
            "--agent", cfg_dict["agent"],
            "--population", str(cfg_dict["population"]),
            "--offspring", str(cfg_dict["offspring"]),
            "--generations", str(cfg_dict["generations"]),
            "--gauntlet", str(cfg_dict["gauntlet"]),
            "--matches", str(cfg_dict["matches"]),
            "--holdout", str(cfg_dict["holdout"]),
            "--holdout-matches", str(cfg_dict["holdout_matches"]),
            "--holdout-every", str(cfg_dict["holdout_interval"]),
            "--hof", str(cfg_dict["HOF_size"]),
            "--seed", str(cfg_dict["seed"]),
            "--workers", str(cfg_dict["workers"]),
            "--out", str(out_dir)]

def _run_optimiser_subprocess(cfg_dict: dict, out_dir: Path) -> None:
    """v43 F2: run the optimiser as a SEPARATE Python subprocess (not in-process), with
    PYTHONHASHSEED fixed in the child's environment (§5.3, point 5). The child's FIRST
    action is to report the actual PYTHONHASHSEED value it received; the parent asserts
    the value before the run's output may be accepted (point 6). In-process execution of
    Stage 1 or Stage 2 is a policy violation: it is indistinguishable from a run whose
    hash seed was never fixed."""
    import sys
    boot = ("import os, sys\n"
            "print('PYTHONHASHSEED=' + os.environ.get('PYTHONHASHSEED', '<unset>'), flush=True)\n"
            "from ctcg.optim.optimiser import main\n"
            "main(sys.argv[1:])\n")
    r = subprocess.run([sys.executable, "-c", boot, *_optimiser_cli(cfg_dict, out_dir)],
                       env={**os.environ, "PYTHONHASHSEED": HASHSEED},
                       capture_output=True, text=True, check=True)
    first = r.stdout.splitlines()[0] if r.stdout.strip() else "<no output>"
    if first != f"PYTHONHASHSEED={HASHSEED}":
        raise AssertionError(
            f"Subprocess seed self-check FAILED: child reported {first!r}, expected "
            f"'PYTHONHASHSEED={HASHSEED}'. The env dict was not applied at process start — "
            "this run's output is invalid and must not be captured or compared.")

def _git_commit() -> str:
    """SHA of the current HEAD, or "" if not inside a Git repository."""
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"],
                              capture_output=True, text=True, check=True,
                              cwd=_PROJECT_ROOT).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return ""

def _git_clean() -> bool:
    """True only when the working tree has no uncommitted changes (tracked or untracked)."""
    try:
        r = subprocess.run(["git", "status", "--porcelain"],
                           capture_output=True, text=True, check=True,
                           cwd=_PROJECT_ROOT)
        return r.stdout.strip() == ""
    except (OSError, subprocess.CalledProcessError):
        return False

def _validate_out_dir_location(out_dir: Path) -> None:
    """v50 (F6) / v51 (F6): `out_dir` is validated against a project root established
    INDEPENDENTLY of Git (this file is tests/baseline_harness.py, so the project root is
    its grandparent directory), and must not fall inside the provenance snapshot
    directory. A missing or failing Git repository can therefore NEVER bypass the
    project-root check. The check is fail-closed: an in-root location is rejected unless
    a working `git check-ignore -q` PROVES it is ignored; there is no fail-open fallback.

    v51 (F6) mechanism (re-statement of v50 (F6)):
      * Every Git subprocess call passes an explicit `cwd=project_root` — the Git-state
        determination is made AT the project root, never at the process CWD.
      * "Not a repository" is POSITIVELY established only when the `git rev-parse
        --show-toplevel` probe returns non-zero AND its stderr carries Git's own
        "not a git repository" diagnostic (matched case-insensitively). A bare
        non-zero return code is NOT a positive establishment.
      * Git unavailable (execution failure), or an unexpected non-zero WITHOUT the
        positive no-repo diagnostic, is SITUATION 3 — an ambiguous failure that is
        NEVER classified as Situation 2.
      * Situations 2 and 3 are DISTINCT states, reported with distinct messages.

    Rationale: the optimiser subprocess writes output files (best_deck.json, report.md,
    etc.) to `out_dir`. If `out_dir` is inside the project root and not git-ignored,
    those files appear as untracked entries in `git status --porcelain`, which would
    fail the clean-tree check (`_git_clean()`) at the B1 precondition. v50 (F6)
    additionally excludes the provenance snapshot directory: writing stage outputs into
    the independently preserved pre-change snapshot would corrupt exactly the evidence
    Stage 2 re-verifies.

    Behavior — three situations, distinguished from one another:
      * Snapshot exclusion (unconditional, runs FIRST, independent of Git state):
          `out_dir` must not fall inside the provenance snapshot directory. Applies in
          every situation below.
      * Absolute or relative: `out_dir` is resolved with `resolve()` before comparison;
          a relative path is interpreted against the process CWD and judged by its
          resolved absolute form.
      * Symlinked: `resolve()` follows symlinks, so a symlink is judged by the location
          of its resolved target, not its literal position.
      * Non-existent path: allowed — the check is on the *location*, not existence; an
          existing NON-EMPTY directory is a separate concern, rejected by the stage's
          non-empty refuse-to-overwrite guard, not by this location check. A
          non-existent path is allowed only when its RESOLVED location is safe
          (outside the project root, or inside it and proven ignored).
      * SITUATION 1 — a repository IS positively detected (`git rev-parse
          --show-toplevel` rc 0, at `cwd=project_root`):
            - inside the project root: accepted ONLY on `git check-ignore -q` success
              (returncode 0 at `cwd=project_root` — covered by `.gitignore` or
              `.git/info/exclude`); ANY failed check-ignore (rc != 0, or a
              check-ignore execution failure) REJECTS, fail-closed.
            - outside the project root: accepted, subject to the snapshot exclusion.
      * SITUATION 2 — "not a repository" POSITIVELY established (v51 (F6)): the probe
          (at `cwd=project_root`) returns non-zero AND its stderr carries Git's own
          "not a git repository" diagnostic (matched case-insensitively):
            - inside the project root: REJECTED — there is no repository here to prove
              ignore, so an in-root output location cannot be proven safe (limitation
              stated).
            - outside the project root: accepted, subject to the snapshot exclusion.
      * SITUATION 3 — Git UNAVAILABLE / command execution failed / unexpected non-zero
          WITHOUT the positive no-repo diagnostic (v51 (F6)): this is NOT proof of
          "no repository"; an AMBIGUOUS outcome is classified HERE, never in Situation
          2. The independent project-root check is still applied: an in-root location
          is REJECTED (fail-closed), an outside location is accepted subject to the
          snapshot exclusion.

          SITUATION 2 and SITUATION 3 are DISTINCT states (a positive "no repository"
          determination vs. an execution/ambiguous failure) and are reported with
          DISTINCT messages; BOTH reject an in-root location — neither is a fail-open
          pass.

    Raises FileExistsError if the location is invalid (inside the snapshot directory, or
    inside the project root without proven ignore). Does NOT raise for a non-existent
    path when its resolved location is safe. Runs at stage entry, BEFORE any output
    write. There is NO fail-open fallback on Git unavailability.
    """
    resolved = out_dir.resolve()
    # (0) Snapshot exclusion — unconditional, runs FIRST, independent of Git state.
    # Stage outputs must never be written into the preserved pre-change evidence. Uses
    # the same root the provenance helpers use (`_snapshot_root()`) so the two checks
    # stay consistent.
    snap_root = _snapshot_root()
    if snap_root is not None:
        try:
            resolved.relative_to(snap_root)
            raise FileExistsError(
                f"Stage output directory {out_dir} is inside the provenance snapshot "
                f"directory {snap_root}. Stage outputs must not be written into the "
                f"preserved pre-change evidence. Choose a different output location.")
        except ValueError:
            pass  # not under the snapshot root — OK
    # Project root established INDEPENDENTLY of Git (v50 F6): this file is
    # tests/baseline_harness.py, so the project root is its grandparent directory.
    project_root = Path(__file__).resolve().parents[1]
    inside_root = False
    try:
        resolved.relative_to(project_root)
        inside_root = True
    except ValueError:
        inside_root = False
    if not inside_root:
        # Outside the project root (situation 1/2/3 "outside"): accepted — subject only
        # to the snapshot exclusion above, which has already run unconditionally.
        return
    # Inside the project root: the location must be PROVEN git-ignored, and the Git
    # state must be classified so that a fail-open pass can never occur.
    #
    # v51 (F6): EVERY Git subprocess call in this function passes an explicit
    # `cwd=project_root` — the Git-state determination is made AT the project root,
    # never at the process CWD.
    try:
        probe = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            capture_output=True, text=True,
            cwd=project_root)
    except OSError:
        # SITUATION 3: the Git executable itself was unavailable (execution failure).
        # This is NOT a "not a repository" determination and is NOT proof of no-repo —
        # the independent project-root check still applies: in-root => fail-closed.
        raise FileExistsError(
            f"Stage output directory {out_dir} is inside the project root "
            f"{project_root} and ignore could not be proven because the Git executable "
            f"was unavailable (an execution failure, NOT a 'not a repository' "
            f"determination). Place the output directory outside the project root, or "
            f"make Git available and git-ignore the directory.")
    if probe.returncode == 0:
        # SITUATION 1: a repository IS positively detected — prove ignore via
        # check-ignore (also at cwd=project_root, v51 (F6)).
        try:
            r = subprocess.run(
                ["git", "check-ignore", "-q", str(resolved)],
                capture_output=True, text=True,
                cwd=project_root)
        except OSError:
            # ANY failed check-ignore (here: an execution failure) REJECTS —
            # fail-closed.
            raise FileExistsError(
                f"Stage output directory {out_dir} is inside the project root "
                f"{project_root} and not proven git-ignored (git check-ignore could not "
                f"be executed). Place the output directory outside the project root "
                f"or add it to .gitignore.")
        if r.returncode != 0:
            # A failed check-ignore is NOT proof of ignore — REJECTED (fail-closed).
            raise FileExistsError(
                f"Stage output directory {out_dir} is inside the project root "
                f"{project_root} and not proven git-ignored (git check-ignore failed). "
                f"Its generated files would appear as untracked entries and fail the "
                f"clean-tree check. Place the output directory outside the project root "
                f"or add it to .gitignore.")
        # proven ignored — OK
    else:
        # v51 (F6): classify the non-zero probe. "Not a repository" is POSITIVELY
        # established only when Git's OWN diagnostic appears on stderr (matched
        # case-insensitively); a bare non-zero return code is NOT a positive
        # establishment, and an ambiguous failure is NEVER Situation 2.
        stderr_lower = (probe.stderr or "").lower()
        if "not a git repository" in stderr_lower:
            # SITUATION 2: Git ran and positively reported "not a git repository" —
            # a positive determination of the repo state (DISTINCT from situation 3's
            # execution/ambiguous failure). There is no repository here to prove
            # ignore, so an in-root output location cannot be proven safe —
            # REJECTED (fail-closed), limitation stated.
            raise FileExistsError(
                f"Stage output directory {out_dir} is inside the project root "
                f"{project_root} and there is no Git repository here to prove ignore; an "
                f"in-root output location cannot be proven safe (limitation stated). Place "
                f"the output directory outside the project root, or run inside a "
                f"git-ignored location under a repository.")
        # SITUATION 3: unexpected non-zero WITHOUT the positive no-repo diagnostic —
        # an AMBIGUOUS failure. It is NOT proof of no-repo and is NEVER classified as
        # Situation 2; the independent project-root check still applies: in-root =>
        # fail-closed. Reported with a message DISTINCT from Situation 2.
        raise FileExistsError(
            f"Stage output directory {out_dir} is inside the project root "
            f"{project_root} and the Git state is ambiguous (git rev-parse failed "
            f"unexpectedly and did NOT report 'not a git repository'); ignore could "
            f"not be proven (an ambiguous Git failure, NOT a 'not a repository' "
            f"determination). Place the output directory outside the project root.")

SNAPSHOT_FILES = (                          # the exact 3-file provenance snapshot (v42 F7)
    "src/ctcg/optim/genome.py",
    "src/ctcg/optim/optimiser.py",
    "src/ctcg/optim/__init__.py",
)
_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")   # v44 F1: digest format check

def _sha256_of(rel_path: str) -> str:
    """SHA-256 of an in-tree file. **v59 (F1):** relative paths are anchored to
    `_PROJECT_ROOT`, never the process CWD; absolute paths are accepted only when their
    resolved target is inside the project root. Resolve the candidate in BOTH cases before
    checking containment, so `..` traversal and symlinks cannot escape the root. A missing
    file raises `FileNotFoundError`; an unreadable file raises `PermissionError`; an outside
    target raises `ValueError` — fail-loud, never a digest of an out-of-tree file."""
    supplied = Path(rel_path)
    candidate = supplied if supplied.is_absolute() else (_PROJECT_ROOT / supplied)
    root = _PROJECT_ROOT.resolve()
    target = candidate.resolve()
    try:
        target.relative_to(root)
    except ValueError:
        raise ValueError(
            f"_sha256_of: resolved path {target!s} is outside the project root "
            f"({root}); only in-tree files are hashable")
    return hashlib.sha256(target.read_bytes()).hexdigest()

_PROJECT_ROOT = Path(__file__).resolve().parents[1]  # v52 F8: project-root anchor, independent of the process CWD (same identity as §7.2)

def _snapshot_root() -> Path | None:
    """Root directory of the independently preserved snapshot, named via
    PROVENANCE_SNAPSHOT. The evidence must live OUTSIDE the working tree — a
    snapshot inside the tree is not independent evidence. The in-tree test
    anchors to `_PROJECT_ROOT` (`Path(__file__).resolve().parents[1]` — the
    same project-root identity as §7.2's `_validate_out_dir_location()`), so
    the verdict is independent of the process CWD (v52 F8); symlinks are
    resolved before the in-tree check. None when the variable is unset or the
    path is not an existing directory outside the tree (v44 F1, point 1;
    v52 F8). **v58 (F2):** the variable value must be an ABSOLUTE path — a relative
    value raises `ValueError` (fail-loud; it is never resolved against the process CWD).
    """
    raw = os.environ.get("PROVENANCE_SNAPSHOT")
    # Only an absent or exactly empty environment value means "unset". Do not use
    # Path.name as an emptiness test: Path(".") and Path("/") both have an empty name.
    if raw is None or raw == "":
        return None
    p = Path(raw)
    if not p.is_absolute():
        # v58 (F2): a RELATIVE snapshot root is a configuration error, not a CWD-dependent
        # guess. Reject loudly — never silently resolve against the process CWD (a relative
        # root would make the evidence location depend on where the harness happens to be
        # invoked, defeating its independence). The snapshot exclusion in
        # _validate_out_dir_location() is retained: a relative root now fails loudly there too.
        raise ValueError(
            "PROVENANCE_SNAPSHOT must be an ABSOLUTE path (got relative "
            f"{p!s}); a relative snapshot root is CWD-dependent and is not independent "
            "evidence")
    root = p.resolve()
    try:
        root.relative_to(_PROJECT_ROOT)   # inside (or equal to) the project root (v52 F8: CWD-independent)
    except ValueError:
        return root if root.is_dir() else None
    return None

def _snapshot_hash() -> str:
    """SHA-256 of the preserved snapshot manifest file
    (<PROVENANCE_SNAPSHOT>/snapshot_manifest.json), or "" when absent.
    Stage 2 (v44 F1, point 5) requires this to equal the manifest's recomputed
    hash and to be non-empty when provenance_method is "verified_snapshot"."""
    root = _snapshot_root()
    if root is None:
        return ""
    m = root / "snapshot_manifest.json"
    if not m.is_file():
        return ""
    return hashlib.sha256(m.read_bytes()).hexdigest()

def _manifest_ok(manifest) -> str:
    """v44 F1 (points 2–3): the manifest is a JSON object containing EXACTLY
    the 3 snapshot files, each with a valid lowercase 64-hex SHA-256 digest.
    Returns "" when the structure is sound, otherwise an error string."""
    if not isinstance(manifest, dict):
        return "the snapshot manifest is not a JSON object mapping path → digest"
    if set(manifest) != set(SNAPSHOT_FILES):
        missing = sorted(set(SNAPSHOT_FILES) - set(manifest))
        extra = sorted(set(manifest) - set(SNAPSHOT_FILES))
        return (f"the manifest must contain EXACTLY the 3 snapshot files "
                f"({sorted(SNAPSHOT_FILES)}); missing={missing}, unexpected={extra}")
    for rel, digest in manifest.items():
        if not (isinstance(digest, str) and _SHA256_RE.match(digest)):
            return f"manifest digest for {rel} is not a valid SHA-256: {digest!r}"
    return ""

def _reverify_snapshot(recorded_hash: str, recorded_digests: dict) -> str:
    """v44 F1: Stage 2 INDEPENDENT re-verification of the preserved snapshot
    evidence. A non-empty recorded field is NOT re-verification — the preserved
    evidence itself is re-checked against what still exists.
    INPUTS:
      recorded_hash      — the Stage 1 capture's snapshot_hash (the SHA-256 of
                           the manifest file), or "" if the capture has none;
      recorded_digests   — the Stage 1 capture's per-file SHA-256 digests for
                           the 3 snapshot files (rel_path → digest).
    OUTPUT:
      "" when the evidence is intact and internally consistent, otherwise a
      diagnostic error string (first failure wins).
    Checks, in order (v44 F1, points 1–6):
      1. the manifest exists at <root>/snapshot_manifest.json and the root is
         OUTSIDE the working tree (_snapshot_root);
      2. the manifest contains EXACTLY the 3 SNAPSHOT_FILES — no missing, no
         extra entries;
      3. every manifest digest is a valid SHA-256;
      4. each of the 3 preserved snapshot files exists under the root and its
         SHA-256 EXACTLY equals the manifest's digest for that file;
      5. the manifest file's own SHA-256 equals the recorded snapshot_hash
         (recomputed now);
      6. each of the capture's 3 recorded source digests equals the manifest's
         digest for that file — the capture's claims must match the evidence,
         not merely themselves (this closes the loop with Stage 1's point-7
         verification: at capture, the manifest's digests were required to
         match the in-tree files, and the capture records exactly those
         in-tree digests).
    Stage 2 performs every check itself; it does not trust Stage 1's claim
    that it verified anything (v44 F1, point 8)."""
    root = _snapshot_root()
    if root is None:
        return ("PROVENANCE_SNAPSHOT is unset or does not point to a directory "
                "OUTSIDE the working tree — no independent snapshot evidence")
    manifest_path = root / "snapshot_manifest.json"
    if not manifest_path.is_file():
        return f"the snapshot manifest is no longer present at {manifest_path}"
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        return f"the snapshot manifest is unreadable or not JSON: {e}"
    err = _manifest_ok(manifest)
    if err:
        return err
    for rel in SNAPSHOT_FILES:
        fpath = root / rel
        if not fpath.is_file():
            return f"the preserved snapshot file for {rel} is no longer present"
        now = hashlib.sha256(fpath.read_bytes()).hexdigest()
        if now != manifest[rel]:
            return (f"preserved snapshot file {rel} no longer matches its manifest "
                    f"digest (manifest={manifest[rel][:16]}… now={now[:16]}…)")
    if not (isinstance(recorded_hash, str) and _SHA256_RE.match(recorded_hash)):
        return f"the recorded snapshot_hash is malformed: {recorded_hash!r}"
    now_manifest = hashlib.sha256(manifest_path.read_bytes()).hexdigest()
    if now_manifest != recorded_hash:
        return (f"the snapshot manifest changed between Stage 1 and Stage 2 "
                f"(recorded={recorded_hash[:16]}… now={now_manifest[:16]}…)")
    for rel in SNAPSHOT_FILES:
        rec = recorded_digests.get(rel)
        if not (isinstance(rec, str) and _SHA256_RE.match(rec)):
            return f"the capture's recorded digest for {rel} is malformed: {rec!r}"
        if rec != manifest[rel]:
            return (f"the capture's recorded {rel} digest differs from the manifest's — "
                    f"the capture is not consistent with the preserved evidence "
                    f"(recorded={rec[:16]}… manifest={manifest[rel][:16]}…)")
    return ""

def _reverify_git_commit(recorded_sha: str, recorded_digests: dict) -> str:
    """v44 F2: Stage 2 INDEPENDENT re-verification of the Git baseline.
    INPUTS:
      recorded_sha       — the Stage 1 capture's git_commit (full 40-hex
                           SHA-1), or "" if the capture has none;
      recorded_digests   — the Stage 1 capture's per-file SHA-256 digests for
                           the 3 SNAPSHOT_FILES (rel_path → digest).
    OUTPUT:
      "" when the evidence is intact, otherwise a diagnostic error string.
    Checks, in order (v44 F2):
      1. recorded_sha is a full 40-hex SHA-1;
      2. the commit still exists in the repository;
      3. for each of the 3 SNAPSHOT_FILES, `git show <sha>:<path>` yields a
         blob whose SHA-256 EXACTLY equals the capture's recorded pre-change
         digest for that file. The committed blob — not the current
         working-tree file — is what establishes pre-change identity, and the
         Stage 1 hashes must match the committed file identities.
    NOTE (timing is a process gate, not harness proof): that this commit was
    made BEFORE the implementation is established by process discipline (B1:
    commit first, implement second; the implementation commit, if any, is a
    distinct later commit). No repository state alone proves historical commit
    timing without trusted external evidence (e.g., an independently signed
    timestamp), and this plan does not claim it can. A post-implementation
    commit with a clean tree satisfies checks 1–3 and does NOT thereby become
    a valid baseline — that is a process judgment, not a hash check."""
    if not re.fullmatch(r"[0-9a-f]{40}", recorded_sha or ""):
        return f"the recorded git_commit is not a full 40-hex SHA-1: {recorded_sha!r}"
    try:
        subprocess.run(["git", "cat-file", "-e", recorded_sha + "^{commit}"],
                       capture_output=True, text=True, check=True,
                       cwd=_PROJECT_ROOT)
    except (OSError, subprocess.CalledProcessError):
        return (f"the recorded pre-change commit {recorded_sha[:12]}… no longer "
                f"exists in the repository")
    for rel in SNAPSHOT_FILES:
        try:
            r = subprocess.run(["git", "show", f"{recorded_sha}:{rel}"],
                               capture_output=True, check=True,
                               cwd=_PROJECT_ROOT)
        except (OSError, subprocess.CalledProcessError) as e:
            return f"cannot read {rel} from commit {recorded_sha[:12]}…: {e}"
        blob = hashlib.sha256(r.stdout).hexdigest()
        rec = recorded_digests.get(rel)
        if not (isinstance(rec, str) and _SHA256_RE.match(rec)):
            return f"the capture's recorded digest for {rel} is malformed: {rec!r}"
        if blob != rec:
            return (f"committed {rel} at {recorded_sha[:12]}… does not match the "
                    f"capture's recorded pre-change digest (recorded={rec[:16]}… "
                    f"committed={blob[:16]}…)")
    return ""

from collections import namedtuple
ProvenanceResult = namedtuple("ProvenanceResult",
                              ["method", "sha", "clean", "snapshot_hash", "digests"])
# v58 (F3): ONE complete provenance result — method, HEAD SHA, clean-tree verdict,
# snapshot manifest hash, and the three in-tree SNAPSHOT_FILES digests — so Stage 1
# reuses it verbatim instead of re-querying _git_commit() / _git_clean() /
# _snapshot_hash() / _sha256_of() (no redundant provenance query).

def _establish_provenance() -> ProvenanceResult:
    """v42 F3 + v44 F1 (point 7): actively establish the pre-change identity at
    Stage 1. **v58 (F3): returns ONE complete `ProvenanceResult`** (method, sha,
    clean, snapshot_hash, digests); Stage 1 must reuse it — it must not re-query
    `_git_commit()`, `_git_clean()`, `_snapshot_hash()`, or `_sha256_of()`. The
    successful Git path is exactly **five subprocess calls** (one `git rev-parse
    HEAD`, one `git status --porcelain`, three `git show {sha}:{rel}`) — this
    five-call scope is at the HELPER level, not across all of Stage 1 (Stage 1's
    optimiser launch is a separate subprocess, outside this scope). Methods:
      "git_commit"        — a Git commit exists AND the working tree is clean,
                            AND the commit's blobs for the 3 SNAPSHOT_FILES hash
                            to the in-tree digests (so the capture's recorded
                            digests match the committed file identities);
      "verified_snapshot" — a preserved snapshot OUTSIDE the tree passes the
                            structure check (exactly the 3 files, valid
                            digests), its preserved files match the manifest
                            digests, AND the manifest digests match the
                            IN-TREE file digests right now ("verified" is
                            enforced at capture against the tree Stage 1 is
                            about to run, not assumed);
      ""                  — neither established. Stage 2 (§7.5) ACTIVELY
                            REJECTS a capture whose provenance_method is "".
    A method is returned only when its evidence verifies NOW — never on the
    strength of a field's non-emptiness. Stage 2 independently REPEATS the
    equivalent verification against the preserved evidence (v44 F1 point 8 /
    v44 F2); it does not trust this function's result."""
    sha = _git_commit()          # v56 (F13) + v58 (F3): capture HEAD's SHA exactly once; reuse for the three git show calls
    clean = _git_clean() if sha else False
    digests = {rel: _sha256_of(rel) for rel in SNAPSHOT_FILES}   # v58 (F3): computed once; reused by Stage 1
    snap_hash = _snapshot_hash()   # v58 (F3): computed once (== what Stage 1 always recorded)
    if sha and clean:
        for rel in SNAPSHOT_FILES:
            try:
                r = subprocess.run(["git", "show", f"{sha}:{rel}"],
                                   capture_output=True, check=True,
                                   cwd=_PROJECT_ROOT)
            except (OSError, subprocess.CalledProcessError):
                return ProvenanceResult("", sha, clean, snap_hash, digests)
            if hashlib.sha256(r.stdout).hexdigest() != digests[rel]:
                return ProvenanceResult("", sha, clean, snap_hash, digests)
        return ProvenanceResult("git_commit", sha, clean, snap_hash, digests)
    root = _snapshot_root()
    if root is not None:
        manifest_path = root / "snapshot_manifest.json"
        if manifest_path.is_file():
            try:
                manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                return ProvenanceResult("", sha, clean, snap_hash, digests)
            if not _manifest_ok(manifest):
                return ProvenanceResult("", sha, clean, snap_hash, digests)
            ok = True
            for rel in SNAPSHOT_FILES:
                fpath = root / rel
                if not fpath.is_file():
                    ok = False
                elif hashlib.sha256(fpath.read_bytes()).hexdigest() != manifest[rel]:
                    ok = False
                # v44 F1 point 7: the SAME digests must also match the in-tree
                # files right now — the capture records exactly these in-tree
                # digests, so Stage 2's later "capture digest == manifest
                # digest" check is a check against the pre-change tree, not
                # against itself.
                elif digests[rel] != manifest[rel]:
                    ok = False
            if ok:
                # v58 (F3): the manifest hash is part of the complete result
                # (a file read, not a provenance Git subprocess).
                return ProvenanceResult("verified_snapshot", sha, clean, snap_hash, digests)
    return ProvenanceResult("", sha, clean, snap_hash, digests)

def stage1(out_dir: Path, seed: int, population: int, generations: int) -> None:
    """Capture the current unrestricted optimiser output. MUST be run BEFORE the constrained
    code change is applied. The output directory is immutable once created (overwrite refused)."""
    out_dir = Path(out_dir)
    if out_dir.exists() and any(out_dir.iterdir()):
        raise FileExistsError(f"Stage 1 output directory {out_dir} is not empty; refusing to overwrite.")

    # v47 (F3) / v50 (F6) / v51 (F6): out_dir must be OUTSIDE the project root
    # (established independently of Git) or PROVEN git-ignored, and must NOT fall
    # inside the provenance snapshot directory. Every Git call inside the validator
    # runs at cwd=project_root; "no repository" must be positively established, and
    # any ambiguous Git state is Situation 3 (distinct), never Situation 2. Fail-closed
    # (there is no fail-open pass). Runs before any output write (the non-empty guard
    # above is the other pre-write guard).
    _validate_out_dir_location(out_dir)

    import hashlib, json

    # v39: use the shared configuration (see §7.3).
    cfg_dict = baseline_config(seed, population, generations, out_dir)

    # v43 F2 (§5.3, points 5–6): Stage 1 MUST run the optimiser as a separate Python
    # subprocess with PYTHONHASHSEED fixed in the child's environment. The child reports
    # the seed it actually received as its first action; _run_optimiser_subprocess raises
    # if the reported value is missing, malformed, or different from HASHSEED. In-process
    # execution is not permitted for Stage 1.
    _run_optimiser_subprocess(cfg_dict, out_dir)

    # Capture: best_deck hash, normalised report.md, holdout + baseline fields.
    best = json.loads((out_dir / "best_deck.json").read_text(encoding="utf-8"))
    report = (out_dir / "report.md").read_text(encoding="utf-8")
    # Normalise: strip generation-specific timing (seconds) for comparison stability.
    import re
    report_norm = re.sub(r'\((\d+\.\d+)s\)', '({seconds}s)', report)
    best_deck_hash = hashlib.sha256(json.dumps(best["best_deck"], sort_keys=True).encode()).hexdigest()

    # Source PROVENANCE (not a parity requirement): record all three files at capture time.
    # genome.py is the out-of-scope file whose hash Stage 2 must match; the other two are provenance.
    # v58 (F3): establish provenance ONCE and reuse the complete result — Stage 1 must
    # not re-query _git_commit() / _git_clean() / _snapshot_hash() / _sha256_of()
    # individually (no redundant provenance query). The five-call scope is at the
    # helper level (see _establish_provenance), not across all of Stage 1.
    prov = _establish_provenance()
    capture = {
        "config": cfg_dict,    # v39: shared configuration for Stage 2 identity check (§7.3)
        "seed": seed,
        "population": population,
        "generations": generations,
        "pythonhashseed": HASHSEED,   # v43 F2 / §5.3: child-reported value, verified equal to
                                      # HASHSEED by _run_optimiser_subprocess before this capture
                                      # is written; Stage 2 actively rejects its absence/mismatch
        "best_deck_hash": best_deck_hash,
        "report_md_sha256": hashlib.sha256(report_norm.encode()).hexdigest(),
        "report_md_normalised": report_norm,
        "best_deck": best["best_deck"],
        "holdout_winrate": best["holdout_winrate"],
        "holdout_ci95": best["holdout_ci95"],
        "holdout_matches": best.get("holdout_matches"),
        "baseline_winrate": best.get("baseline_winrate"),
        "baseline_ci95": best.get("baseline_ci95"),
        "source_provenance": {
            # v39/v42 F3: provenance method is EXPLICIT. One of:
            #   "git_commit" — a Git commit exists, the tree is clean, AND the commit's blobs
            #     for the 3 SNAPSHOT_FILES hash to the in-tree digests (v44 F2: the capture's
            #     recorded digests match the committed file identities)
            #   "verified_snapshot" — an independently preserved snapshot OUTSIDE the working
            #     tree (root named by PROVENANCE_SNAPSHOT: the 3 snapshot files +
            #     snapshot_manifest.json) passes the structure check (EXACTLY the 3 files,
            #     valid digests), its preserved files match the manifest digests, AND the
            #     manifest digests match the in-tree files (v44 F1 point 7: "verified" is
            #     enforced at capture)
            #   "" — NEITHER was established; Stage 2 will reject this capture
            "provenance_method": prov.method,     # see §7.8 process gate (B1); v42 F3 + v44 F1/F2; v58 (F3): from the single _establish_provenance() result
            "git_commit": prov.sha,               # "" if no git repo (full 40-hex SHA-1); v58 (F3): reused, not re-queried
            "working_tree_clean": prov.clean,     # False if no git repo; v58 (F3): reused, not re-queried
            "snapshot_hash": prov.snapshot_hash,  # SHA-256 of the manifest file ("" when git_commit); v58 (F3): reused, not re-queried
            # v44 F3: the 3 recorded pre-change source digests. genome.py is the out-of-scope
            # regression/scope guard (its Stage 1 hash must still hold at Stage 2); the other
            # two are pre-change provenance records — never compared to post-change files to
            # "prove" anything, and their Stage 1 values do not independently prove that
            # Stage 1 ran pre-change. v58 (F3): all three come from prov.digests (computed
            # once inside _establish_provenance), not from fresh _sha256_of() calls here.
            "genome_sha256": prov.digests["src/ctcg/optim/genome.py"],        # out-of-scope: regression/scope guard
            "optimiser_sha256": prov.digests["src/ctcg/optim/optimiser.py"],  # in-scope: pre-change provenance record
            "init_sha256": prov.digests["src/ctcg/optim/__init__.py"],        # in-scope: pre-change provenance record
        },
    }
    (out_dir / "stage1_capture.json").write_text(json.dumps(capture, indent=2), encoding="utf-8")
```

**Key properties (v39 corrected; v43 F2):**
- **Overwrite refusal:** `FileExistsError` if the output directory is non-empty.
- **Subprocess execution with verified seed (v43 F2).** Stage 1 runs the optimiser as a
  **separate Python subprocess** with `PYTHONHASHSEED=HASHSEED` in the child's environment
  (set via the `env` dict before process start, so the interpreter actually reads it — §5.3
  point 5). The child reports the seed it received as its first action; the parent asserts
  the value before the capture below is written (§5.3 point 6). In-process execution of
  Stage 1 is a policy violation: it cannot be distinguished from a run whose hash seed was
  never fixed, and the v43 harness never does it.
- **Provenance is established AND verified at capture (v39 correction B1; v42 F3; v43 F1; v44 F1/F2).**
  `_establish_provenance()` (defined above) *actively establishes* the method at Stage 1 and
  returns the method it can actually back with verifiable evidence — never on the strength of a
  field's non-emptiness:
  - `"git_commit"` — a Git commit exists AND the working tree is clean AND the commit's blobs
    for the 3 `SNAPSHOT_FILES` hash to the in-tree digests (v44 F2: the capture's recorded
    digests must match the committed file identities);
  - `"verified_snapshot"` — an independently preserved snapshot **outside** the working tree
    (root named by `PROVENANCE_SNAPSHOT`, holding the 3 snapshot files plus
    `snapshot_manifest.json`) passes the structure check (the manifest contains EXACTLY the 3
    files, each with a valid SHA-256 digest), its preserved files match the manifest digests,
    AND the manifest digests match the in-tree files *at capture time* (v44 F1 point 7 — that
    is what "verified" means);
  - `""` — neither was established. **Stage 2 actively rejects this capture** (a missing or
    empty `provenance_method` is an active `AssertionError`, not a silent comparison).
  Recording hashes alone does **not** prevent a post-change Stage 1: the hashes are a *detection*
  mechanism, not a *prevention* mechanism. The prevention is the process gate (B1): a pre-change
  Git commit + clean tree, or a verified snapshot, is the precondition for a valid Stage 1.
  Stage 2 additionally enforces **method-specific verifiability** of the recorded fields and
  then **independently re-verifies** the preserved evidence (v43 F1; v44 F1/F2; §7.5) — it does
  not trust this function's result.
- **Source provenance:** records the provenance method, Git commit, working-tree cleanliness,
  and the SHA-256 of all three source files (the recorded pre-change digests). `genome.py` is
  the out-of-scope file — its hash is a **regression/scope guard** (it must still hold at
  Stage 2); `optimiser.py` and `__init__.py` are recorded as pre-change provenance, **not** as
  a parity requirement, and their hashes do not by themselves prove that Stage 1 ran
  pre-change (v44 F3).
- **Normalised report:** timing (`seconds`) is stripped before hashing; no unstable timing field is
  ever compared.
- **Additional deterministic fields** (beyond the four required) are recorded for a stronger parity
  check: `holdout_matches`, `baseline_winrate`, `baseline_ci95`. These are deterministic for a fixed
  seed + `workers=1` and add a meaningful unrestricted-mode parity signal.
- **Pre-implementation:** this function must be called **before** the constrained code change is
  applied (process gate, §7.8). The `genome.py` hash in the capture is a regression/scope guard
  (v44 F3); the *pre-change identity* of the snapshot files comes from the verified method
  evidence (the commit's blobs, or the preserved snapshot), not from the hashes alone.

### 7.5 Stage 2 — post-implementation comparison (v38: no contradiction; v42 F3/F7 + v43 F1 + v44 F1/F2 active provenance rejection and re-verification)

```python
def stage2(stage1_dir: Path, out_dir: Path, seed: int, population: int, generations: int) -> None:
    """Re-run the unrestricted optimiser with post-change code and compare against Stage 1.

    v38: only genome.py (out-of-scope) is REQUIRED to keep its Stage 1 hash — a
    regression/scope guard (v44 F3). optimiser.py and __init__.py are expected to change;
    their post-change hashes are recorded separately (not compared to Stage 1). Behavioural
    parity is established by the output comparisons. v44 F1/F2: provenance is method-checked,
    backing-checked, and independently re-verified BEFORE the comparison runs; the genome.py
    scope guard is checked after the provenance evidence has been re-verified."""
    out_dir = Path(out_dir)
    if out_dir.exists() and any(out_dir.iterdir()):
        raise FileExistsError(f"Stage 2 output directory {out_dir} is not empty; refusing to overwrite.")
    # v47 (F3) / v50 (F6) / v51 (F6): out_dir location check — outside the project root
    # (independent of Git) or proven git-ignored, and outside the provenance snapshot
    # directory; every Git call at cwd=project_root; "no repository" positively
    # established, ambiguous Git state = Situation 3 (distinct), never Situation 2;
    # fail-closed (runs before any write).
    _validate_out_dir_location(out_dir)

    capture1 = json.loads((stage1_dir / "stage1_capture.json").read_text(encoding="utf-8"))
    prov1 = capture1["source_provenance"]

    # v43 F2 (§5.3, point 4): the Stage 1 capture must record the PYTHONHASHSEED that was
    # used. Missing, malformed, or mismatched value is an ACTIVE rejection — Stage 2 must
    # not proceed, and there is no fallback to the ambient environment. Checked FIRST —
    # §7.8 lists the Stage 2 check order: seed → config identity → method → backing fields
    # → independent re-verification → genome.py scope guard.
    recorded_seed = capture1.get("pythonhashseed")
    if recorded_seed != HASHSEED:
        raise AssertionError(
            f"Stage 1 capture 'pythonhashseed' is {recorded_seed!r}, the harness requires "
            f"{HASHSEED!r} (missing, malformed, or mismatched). Stage 2 will not proceed — "
            "the Stage 1 run is not a valid baseline (§5.3, point 4).")

    # v39 (correction 4): configuration identity check.
    # Stage 2 MUST use the same config as Stage 1. Verify before running.
    cfg_dict = baseline_config(seed, population, generations, out_dir)
    assert_config_identity(capture1.get("config", {}), cfg_dict)

    # v39 (correction 1); v42 (F3); v44 (F1/F2): provenance method must be established,
    # backed by its recorded fields, and INDEPENDENTLY RE-VERIFIED against what still
    # exists. Recording hashes alone does not prevent a post-change Stage 1; the provenance
    # method is the prevention mechanism (B1 process gate).
    prov_method = prov1.get("provenance_method", "")
    if prov_method not in ("git_commit", "verified_snapshot"):
        raise AssertionError(
            f"Stage 1 provenance method is {prov_method!r} — a valid Stage 1 requires "
            f"'git_commit' (Git commit + clean tree + matching committed blobs) or "
            f"'verified_snapshot' (independently preserved verified source snapshot). "
            f"See §7.8 process gate (B1).")
    # v42 (F3): method-specific verifiability — a method string alone is not provenance.
    # Each method must be backed by the recorded fields that make it independently
    # verifiable; missing backing fields are an ACTIVE rejection, not a warning.
    # v48 (F2): working_tree_clean is accepted ONLY as the Boolean literal True, i.e. the
    # gate is `prov1.get("working_tree_clean") is True`. A truthiness check is defective:
    # it accepts 1 (a non-Boolean truthy value) and ANY non-empty string — including
    # "false", the string that means "NOT clean". So a capture that recorded cleanliness
    # as the string "false" (or 1, or any non-Boolean marker) would have passed. The
    # `is True` gate rejects missing, None, False, 1, "true", "false", and every other
    # non-Boolean value. git_commit and snapshot_hash keep their non-empty checks: no
    # defect is demonstrated for them (they are recorded as non-empty strings, where
    # truthiness is the intended semantics).
    if prov_method == "git_commit" and not prov1.get("git_commit"):
        raise AssertionError(
            f"provenance_method='git_commit' but no git_commit is recorded "
            f"(git_commit={prov1.get('git_commit')!r}) — unverifiable provenance. "
            f"See §7.8 process gate (B1).")
    if prov_method == "git_commit" and prov1.get("working_tree_clean") is not True:
        raise AssertionError(
            f"provenance_method='git_commit' but working_tree_clean="
            f"{prov1.get('working_tree_clean')!r} — Stage 2 requires the Boolean literal "
            f"True; the gate rejects missing, None, False, 1, and strings such as "
            f"'true'/'false' (a truthiness check would wrongly accept them). "
            f"See §7.8 process gate (B1).")
    if prov_method == "verified_snapshot" and not prov1.get("snapshot_hash"):
        raise AssertionError(
            f"provenance_method='verified_snapshot' but no snapshot_hash is recorded — "
            f"unverifiable provenance. See §7.8 process gate (B1).")

    # v43 F1; v44 F1/F2: independent RE-verification of the preserved evidence — the recorded
    # fields are re-checked against what still exists (the preserved snapshot outside the
    # working tree, or the committed blobs), not merely checked for non-emptiness. Both
    # helpers take the capture's recorded per-file digests and require them to equal the
    # evidence's digests, so a capture made against DIFFERENT source contents cannot pass
    # against this tree. v48 (F3): these are CONTENT-IDENTITY checks — they do not prove
    # WHEN the evidence was created: a post-implementation capture whose contents match the
    # pre-change source would pass every check below, so pre-implementation preservation is
    # enforced by the B1 process gate (§7.7, §7.8), not by Stage 2. Stage 2 performs every
    # check itself; it does not trust Stage 1's claim that it verified anything (v44 F1
    # point 8). Post-change hashes (recorded in stage2_post_hashes.json below) are
    # post-change provenance ONLY and are never claimed as establishing pre-change identity
    # (v44 F3).
    recorded_digests = {
        "src/ctcg/optim/genome.py":    prov1.get("genome_sha256"),
        "src/ctcg/optim/optimiser.py": prov1.get("optimiser_sha256"),
        "src/ctcg/optim/__init__.py":  prov1.get("init_sha256"),
    }
    err = (_reverify_git_commit(prov1["git_commit"], recorded_digests)
           if prov_method == "git_commit"
           else _reverify_snapshot(prov1.get("snapshot_hash", ""), recorded_digests))
    if err:
        raise AssertionError(f"Stage 1 provenance re-verification FAILED: {err}. "
                             "See §7.8 process gate (B1).")

    # (a) OUT-OF-SCOPE regression/scope guard (v44 F3): genome.py must be byte-identical to
    #     Stage 1. This is the ONLY source hash that is *required* to match, but it is a
    #     scope guard on an out-of-scope file — NOT the mechanism that proves Stage 1 ran
    #     pre-change (that is the re-verified provenance evidence above).
    genome_now = _sha256_of("src/ctcg/optim/genome.py")
    if genome_now != prov1["genome_sha256"]:
        raise AssertionError(
            f"genome.py changed between Stage 1 and Stage 2 (out-of-scope file must be unchanged): "
            f"stage1={prov1['genome_sha256'][:16]}… now={genome_now[:16]}…")

    # (b) Record POST-implementation hashes separately (do NOT compare to Stage 1).
    # v58 (F6): the post-hash VALUES are computed in memory before the run (they describe
    # the tree as it exists pre-run), but the FILE is written only AFTER
    # _run_optimiser_subprocess() completes (step (c) below): a failed or interrupted run
    # must not leave stage2_post_hashes.json behind — the file's existence means the
    # post-change run completed. Output-dir handling is otherwise unchanged (created before
    # the first write, as in v57).
    post = {
        "genome_sha256": genome_now,
        "optimiser_sha256": _sha256_of("src/ctcg/optim/optimiser.py"),
        "init_sha256": _sha256_of("src/ctcg/optim/__init__.py"),
        "git_commit": _git_commit(),
        "working_tree_clean": _git_clean(),
        "provenance_method": prov_method,
    }
    # (v58 (F6): the stage2_post_hashes.json write moved to after the run — see step (c).)

    # (c) BEHAVIOURAL parity: run unrestricted post-change and compare deterministic outputs.
    # v39: use the shared configuration (already verified identical to Stage 1).
    # v43 F2 (§5.3): SAME subprocess + PYTHONHASHSEED discipline as Stage 1 — the child
    # self-reports the seed it received and is verified before this run's output is
    # compared. In-process execution is not permitted for Stage 2 either.
    _run_optimiser_subprocess(cfg_dict, out_dir)
    # v58 (F6): write the post-hashes file ONLY after the run completed (the `post` dict
    # holds the pre-run values computed in step (b)); a failed run leaves no file.
    (out_dir / "stage2_post_hashes.json").write_text(json.dumps(post, indent=2), encoding="utf-8")

    best = json.loads((out_dir / "best_deck.json").read_text(encoding="utf-8"))
    import re, hashlib
    report_norm = re.sub(r'\((\d+\.\d+)s\)', '({seconds}s)',
                         (out_dir / "report.md").read_text(encoding="utf-8"))
    best_deck_hash = hashlib.sha256(json.dumps(best["best_deck"], sort_keys=True).encode()).hexdigest()

    checks = {
        # required fields
        "best_deck_hash": (best_deck_hash, capture1["best_deck_hash"]),
        "report_md_sha256": (hashlib.sha256(report_norm.encode()).hexdigest(), capture1["report_md_sha256"]),
        "holdout_winrate": (best["holdout_winrate"], capture1["holdout_winrate"]),
        "holdout_ci95": (best["holdout_ci95"], capture1["holdout_ci95"]),
        # deterministic extras (v38)
        "holdout_matches": (best.get("holdout_matches"), capture1.get("holdout_matches")),
        "baseline_winrate": (best.get("baseline_winrate"), capture1.get("baseline_winrate")),
        "baseline_ci95": (best.get("baseline_ci95"), capture1.get("baseline_ci95")),
    }
    failures = {k: v for k, v in checks.items() if v[0] != v[1]}
    if failures:
        raise AssertionError(f"Stage 2 behavioural parity FAILED vs Stage 1: {json.dumps(failures, indent=2)}")
    print("Stage 2: genome.py unchanged; behavioural parity PASSED (unrestricted path unchanged).")
```

**Key properties (v38 corrected; v43 F2):**
- **Subprocess + verified seed (v43 F2).** Stage 2 **actively rejects** a Stage 1 capture
  whose `pythonhashseed` field is missing, malformed, or mismatched (§5.3 point 4), and runs
  the post-change optimiser as a separate Python subprocess with the same verified
  `PYTHONHASHSEED` value — identical discipline to Stage 1, so the two runs are comparable.
- **No contradiction:** only `genome.py` (out-of-scope) is *required* to keep its Stage 1 hash.
  `optimiser.py` and `__init__.py` are recorded as **post-implementation** hashes in a separate file
  (`stage2_post_hashes.json`) and are **not** compared to Stage 1.
- **Source provenance vs behavioural equivalence are distinct:** provenance is recorded per stage;
  equivalence is established by the output comparisons.
- **Behavioural parity** is the actual unrestricted-mode test: best-deck hash, normalised
  `report.md` SHA-256, holdout win rate, holdout CI (the four required), plus `holdout_matches`,
  `baseline_winrate`, `baseline_ci95` (deterministic extras). No unstable timing field is compared.
- **Overwrite refusal** and **independent invocability** unchanged (Stage 2 reads Stage 1's capture;
  it does not re-run Stage 1).

### 7.6 Stage 3 — genuinely constrained run (v38: full-collection verification via shared helper; v42 F4: `deck_to_dict` conversion)

v37's Stage 3 verified **only the best deck** (and even then only its Legends). v38 verifies the
**entire constrained collection** — population, Hall of Fame, best deck, and initial population —
using **one shared helper** so the Stage 3 harness and the unit tests (`tests/test_optim.py`, §10)
exercise the *same* code, eliminating the "two divergent verifiers" defect. The helper resolves
Legend entries through `db.get()` (loader.py:94–96, returns `Card | None`) and compares
`card.full_name` — **not** `card.name` — for mandatory membership, and checks the three-distinct
`Card.name` rule and structural legality via `validate_deck()`.

**Shared helper (defined once, used by Stage 3 and the §10 tests):**

```python
def _verify_constrained_collection(decks: list[dict], mandatory_fullnames: list[str], db) -> list[str]:
    """Verify EVERY deck in a constrained collection. Returns a list of human-readable failure
    strings (empty list == all decks pass). Resolves Legends via db.get() and compares
    full_name for mandatory membership; checks 3 distinct Card.name and structural legality.

    - `decks`: list of deck dicts (keys: legends, main, sideboard), as produced by deck_to_dict.
    - `mandatory_fullnames`: the exact Card.full_name strings the run was required to include
      (== sorted(Optimiser.mandatory) for an in-process run; the harness passes its own list).
    - `db`: a CardDB (loader.py:81-110).

    A deck FAILS if any of: (a) it lacks a mandatory full_name; (b) its Legends resolve to fewer
    than 3 distinct Card.name (any None resolution is itself a failure); (c) validate_deck() finds
    a structural violation. Returns one string per (deck, check) failure.
    """
    failures: list[str] = []
    mand = set(mandatory_fullnames)
    for i, deck in enumerate(decks):
        legends = deck.get("legends", [])
        resolved = []
        for key in legends:
            card = db.get(key)                      # Card | None (loader.py:94-96); never raises
            if card is None:
                failures.append(f"deck[{i}]: legend {key!r} not found in DB")
            else:
                resolved.append(card)
        got_fullnames = {c.full_name for c in resolved}
        if not mand <= got_fullnames:
            failures.append(f"deck[{i}]: missing mandatory Legends {sorted(mand - got_fullnames)}")
        names = {c.name for c in resolved}
        if len(names) != 3:
            failures.append(f"deck[{i}]: expected 3 distinct Card.name, got {len(names)}: {sorted(names)}")
        try:
            from ctcg.cards.deckio import deck_from_dict
            from ctcg.cards import validate_deck
            problems = validate_deck(deck_from_dict(deck), db)
        except (ValueError, KeyError) as e:
            # v39 (correction 5): narrow exception handling. Catch ONLY the expected
            # validation/conversion exceptions. db.get() returns Card|None (never raises);
            # KeyError can come from deck_from_dict if a key is missing. ValueError can
            # come from validate_deck on malformed input. Unexpected errors (AttributeError,
            # TypeError, etc.) propagate — they indicate a harness bug, not a deck problem.
            failures.append(f"deck[{i}]: validate_deck raised {type(e).__name__}: {e}")
        else:
            if problems:
                failures.append(f"deck[{i}]: validate_deck -> {problems}")
    return failures
```

**v39 correction 5 — Stage 3 verifier negative tests.** The shared helper
`_verify_constrained_collection` must have **explicit negative tests** in `tests/test_optim.py`:

| # | Test | What it verifies |
|---|------|-----------------|
| N1 | `test_verify_rejects_invalid_deck_in_population` | A deck with an unknown card in `main` (not in DB) → `failures` is non-empty; the failure string names the deck index |
| N2 | `test_verify_rejects_invalid_deck_in_hof` | A deck with 2 Legends (not 3) in the HOF → `failures` is non-empty; names "expected 3 distinct Card.name" |
| N3 | `test_verify_rejects_invalid_deck_in_initial` | A deck with a Legend in `main` (illegal) in the initial population → `failures` is non-empty; names "validate_deck" |
| N4 | `test_verify_rejects_structurally_legal_deck_missing_mandatory_legend` | A deck that passes `validate_deck()` (structurally legal) but has a different Legend than the mandatory set → `failures` is non-empty; names "missing mandatory Legends" |
| N5 | `test_verify_accepts_fully_compliant_collection` | All decks have the mandatory Legends, 3 distinct names, and pass `validate_deck()` → `failures == []` |
| N6 | `test_verify_catches_unexpected_error_propagation` | A deck that causes a `TypeError` in `deck_from_dict` — **v58 (F9):** `main` is a **scalar** (e.g. `"main": 42`), so `dict(d["main"])` (deckio.py:14) raises `TypeError` ('int' object is not iterable); the v57 example (`main` a list) was wrong — `dict([1, 2, 3])` raises `ValueError`, which the `(ValueError, KeyError)` handler **would** catch and report as a deck failure, defeating the test — → the `TypeError` **propagates** (is NOT caught by the `(ValueError, KeyError)` handler); the test asserts `pytest.raises(TypeError)` |

> **Key (v39 correction 5):** the verifier's `except` clause catches **only** `(ValueError, KeyError)`.
> Unexpected exceptions (e.g., `AttributeError`, `TypeError`) are **not** swallowed — they propagate
> to the caller, making harness bugs loud instead of silently reported as "deck failures."
> Test N6 verifies this: a malformed deck structure that triggers an unexpected error type must
> propagate, not be caught.

**Stage 3 (uses the shared helper over the full collection):**

```python
def stage3(out_dir: Path, seed: int, population: int, generations: int, legends: list[str]) -> None:
    """Run the constrained optimiser in-process and verify the ENTIRE constrained collection
    (population, HOF, best, initial) with the shared helper. This is NOT a relabelled
    unrestricted run: Config(mandatory_legends=...) dispatches to the constrained paths."""
    out_dir = Path(out_dir)
    if out_dir.exists() and any(out_dir.iterdir()):
        raise FileExistsError(f"Stage 3 output directory {out_dir} is not empty; refusing to overwrite.")
    # v47 (F3) / v50 (F6) / v51 (F6): out_dir location check — outside the project root
    # (independent of Git) or proven git-ignored, and outside the provenance snapshot
    # directory; every Git call at cwd=project_root; "no repository" positively
    # established, ambiguous Git state = Situation 3 (distinct), never Situation 2;
    # fail-closed (runs before any write).
    _validate_out_dir_location(out_dir)

    from ctcg.optim.optimiser import Config, Optimiser
    from ctcg.cards import load_cards
    import json

    data_dir = Path(__file__).resolve().parents[1] / "data"
    cfg = Config(data_dir=str(data_dir), fmt="bo3", agent="greedy",
                 population=population, offspring=population,
                 generations=generations, gauntlet=6, matches=2,
                 holdout=8, holdout_matches=2, holdout_every=2,
                 hof=4, seed=seed, workers=1,
                 out=str(out_dir),
                 mandatory_legends=legends)          # <-- genuinely constrained
    opt = Optimiser(cfg)
    assert opt.mandatory is not None, "Optimiser.mandatory is None — constrained path NOT taken"

    opt.run(progress=False)

    db = load_cards(data_dir)
    mand_fullnames = list(opt.mandatory)             # exact Card.full_name list (sorted)

    # Gather the FULL constrained collection from the in-process Optimiser.
    from ctcg.cards.deckio import deck_to_dict   # deckio.py:9-10 (unmodified)
    best = json.loads((out_dir / "best_deck.json").read_text(encoding="utf-8"))
    # v42 (F4): opt.population / opt.hof / opt.initial hold Deck objects, NOT dicts —
    # the helper consumes dicts only. Convert each entry with deck_to_dict (the same
    # conversion _save_generation uses, optimiser.py:212-247) so all four collections
    # have the uniform {legends, main, sideboard} shape.
    collection = {
        "population": [deck_to_dict(d) for d in opt.population],
        "hof":        [deck_to_dict(d) for d in opt.hof],
        "best":       [best["best_deck"]],     # already a dict (deckio.py JSON on disk)
        "initial":    [deck_to_dict(d) for d in opt.initial],
    }

    failures: list[str] = []
    for label, decks in collection.items():
        for f in _verify_constrained_collection(decks, mand_fullnames, db):
            failures.append(f"[{label}] {f}")
    if failures:
        raise AssertionError("Stage 3 full-collection verification FAILED:\n  " + "\n  ".join(failures))

    print(f"Stage 3: constrained run PASSED. Mandatory: {legends}. "
          f"Best deck legends: {best['best_deck']['legends']}. "
          f"Holdout winrate: {best['holdout_winrate']}")
```

**Note on deck representation (v42 F4: resolved in code).** `opt.population`, `opt.hof`, and
`opt.initial` hold **`Deck` objects**, not dicts — passing them raw to
`_verify_constrained_collection` would fail (it reads `deck["legends"]` etc.). The Stage 3 code above
now **converts every entry through `deck_to_dict()`** (deckio.py:9–10, unmodified; the same
conversion `_save_generation` uses at optimiser.py:212–247) before the helper is called, so all
four collections — population, HOF, initial, and `best["best_deck"]` (already a dict, having been
JSON-serialised to `best_deck.json`) — arrive in the uniform `{legends, main, sideboard}` shape.
The helper is written against the **dict** shape only and does not branch on type; one verifier
serves Stage 3 and the §10 unit tests alike.

**Key properties (v38 corrected):**
- **Full-collection verification:** population, HOF, best deck, and initial population are all
  verified — not just the best deck. A constrained run that leaked an unrestricted deck into the
  HOF or initial population is now caught (v37 checked only best).
- **One shared helper:** `_verify_constrained_collection` is the single source of truth for
  "is this deck constrained-and-legal", used by both Stage 3 and the §10 unit tests. No duplicated
  logic.
- **DB-backed canonical identity:** mandatory membership is `Card.full_name` (exact row) via
  `db.get()`; three-distinct is `Card.name`. `db.get()` returns `Card | None` and never raises, so
  the `None` case is an explicit failure.
- **Genuinely constrained:** `Config(mandatory_legends=legends)` → `self.mandatory` →
  `_init_population_constrained`; not a relabelled unrestricted run.
- **Overwrite refusal** and **independent invocability** unchanged (Stage 3 does not depend on
  Stage 1/2).
- **Deliberately in-process (v43 F2 scope note):** unlike Stage 1/2, Stage 3 constructs
  `Config`/`Optimiser` and calls `.run()` **inside the harness process**. This is an explicit
  design decision, not a contradiction of v43 F2: the `PYTHONHASHSEED` subprocess requirement
  exists to make the Stage 1/2 *cross-run comparison* reproducible (the child's seed must be fixed
  and verified before its output is recorded or compared). Stage 3 performs a single constrained
  run whose *entire* in-memory collection must be inspected (population, HOF, initial, best) —
  only an in-process run exposes `opt.population`/`opt.hof`/`opt.initial` directly. v43 F2 applies
  to Stage 1 and Stage 2 only.

### 7.7 Stage independence

| Stage | Depends on | Can be invoked independently? |
|-------|-----------|------------------------------|
| Stage 1 | Pre-change source state | Yes (must be run before change) |
| Stage 2 | Stage 1 capture file + unchanged source | Yes (reads Stage 1's JSON) |
| Stage 3 | Post-change source state | Yes (no dependency on Stage 1/2) |

**v48 (F3) correction — content-identity verification does not prove creation time.** The v47
claim that Stage 1 "cannot be re-created with post-change code and pass Stage 2" overstated what
the checks prove. Stage 2's re-verification (`_reverify_git_commit` / `_reverify_snapshot`, v43
F1; v44 F1/F2) and the `genome.py` scope guard (v44 F3) all prove **content identity and
integrity**: the capture's recorded digests equal the digests of the evidence that still exists,
and the in-scope sources still equal the committed / pre-snapshot state. None of these checks
establishes **when** the evidence was created. A snapshot taken *after* implementation whose
files match the captured source state would pass every one of Stage 2's re-verification checks,
as would a Git commit created post-change while the tree still held the pre-change contents. The
distinction between "evidence created before implementation" and "evidence created after" is
therefore a matter of **process discipline, not of what Stage 2 can verify**: the mandatory
process gate (B1, §7.8) requires the qualifying Git commit to be created, or the snapshot
preserved, **before implementation begins**; without trusted external timestamp evidence,
pre-change timing rests on that gate alone (v44 F3). The `genome.py` hash in the capture is a
regression/scope guard, **not** independent proof that Stage 1 ran pre-change (v44 F3), and B1
remains the sole hard pre-implementation blocker (§12, §13).

**v58 (F8) verification.** This is the **normative chronology wording**, confirmed by a
full-document pass: hashes prove **identity** (the recorded digests equal the digests of the
preserved evidence); re-verification proves the **match** between the capture and the evidence
that still exists; **hashes alone do not establish chronology** — chronology (that the evidence
predates the implementation) is established **only by the B1 process gate** (§7.8), a process
requirement, not a verifiable content property. No normative wording in v58 implies the
contrary; every chronology statement in this document is in this form.

### 7.8 Manifest feasibility

The harness is a **new file** (`tests/baseline_harness.py`) in the manifest. It does not add any
files outside the manifest. The `stage1`/`stage2`/`stage3` functions are plain Python (not pytest
tests), invoked via `if __name__ == "__main__":` with `argparse`. This is within the 4-file
manifest.

**Process gate (v39; the B1 blocker; v44 F1/F2/F3).** The harness cannot *enforce* ordering, but
it makes the wrong ordering **loudly failable**:

1. **Stage 1 records provenance explicitly.** The `provenance_method` field in the capture records
   **how** the pre-change source state was independently established, and
   `_establish_provenance()` only returns a method whose evidence verifies **at capture time**
   (v42 F3; v44 F1 point 7 / F2):
   - `"git_commit"` — a Git commit exists, the working tree is clean, AND the commit's blobs
     for the 3 `SNAPSHOT_FILES` hash to the in-tree digests (v44 F2: the capture's recorded
     digests match the committed file identities); or
   - `"verified_snapshot"` — an independently preserved snapshot **outside** the working tree
     (root named by `PROVENANCE_SNAPSHOT`, holding the 3 snapshot files and
     `snapshot_manifest.json`) whose manifest contains EXACTLY the 3 files with valid SHA-256
     digests, whose preserved files match those digests, AND whose digests match the in-tree
     files (v44 F1 point 7).

   If **neither** was established, `provenance_method` is `""` and **Stage 2 will reject the
   capture** (see Step 2 below). Recording hashes alone does **not** prevent a post-change Stage 1:
   the hashes are a *detection* mechanism, not a *prevention* mechanism. The prevention is the
   process gate: a pre-change Git commit + clean tree, or a verified snapshot, is the precondition
   for a valid Stage 1. **Both routes prove content identity and integrity, not chronology** — the
   snapshot must be preserved, or the qualifying Git commit created, **before implementation
   begins**; without trusted external timestamp evidence, pre-change timing rests on process
   discipline, and if neither pre-change preservation route is established, implementation must not
   begin.

2. **Stage 2 verifies the provenance method, re-verifies the evidence, and checks the scope guard.**
   Before running, Stage 2 (in this order — matching the §7.5 pseudocode):
   - checks the recorded `pythonhashseed` equals the harness `HASHSEED` (§5.3 point 4; v43 F2);
   - checks the shared configuration identity (§7.3, v39 correction 4);
   - checks `provenance_method` is `"git_commit"` or `"verified_snapshot"` (not `""`) —
     **active rejection** via `AssertionError`, not a silent comparison;
   - **v42 (F3): checks the method's backing fields** — `"git_commit"` requires a recorded
     non-empty `git_commit` and `working_tree_clean=true`; `"verified_snapshot"` requires a
     recorded non-empty `snapshot_hash`. A method claim without its evidence is rejected.
     **v48 (F2):** the `working_tree_clean` check is strict-Boolean — accepted only via
     `prov1.get("working_tree_clean") is True`; it rejects missing, `None`, `False`, `1`,
     `"true"`, `"false"`, and any other non-Boolean value (a truthiness check would wrongly
     accept `1` and non-empty strings such as `"false"`);
   - **v43 (F1) + v44 (F1/F2): independently re-verifies the preserved evidence** —
     for `"verified_snapshot"`, `_reverify_snapshot` requires: the manifest exists at
     `<root>/snapshot_manifest.json` with the root **outside** the working tree; the manifest
     contains EXACTLY the 3 snapshot files; every digest is a valid SHA-256; each preserved
     file's recomputed SHA-256 equals its manifest digest; the manifest's recomputed file hash
     equals the recorded `snapshot_hash`; and the capture's 3 recorded source digests equal
     the manifest's digests (v44 F1, points 1–6). For `"git_commit"`, `_reverify_git_commit`
     requires: the recorded commit still exists, and `git show <sha>:<path>` for each of the
     3 `SNAPSHOT_FILES` yields a blob whose SHA-256 equals the capture's recorded digest
     (v44 F2). A recorded field that is no longer backed by real, unchanged evidence is
     rejected — non-emptiness alone is not re-verification;
   - **checks `genome.py` (out-of-scope) is byte-identical to Stage 1** — a regression/scope
     guard (v44 F3), not the mechanism that proves Stage 1 ran pre-change;
   - records post-change hashes of all three source files separately — **post-change provenance
     only; they are never claimed as establishing pre-change identity (v43 F1; v44 F3)**.

   If any check fails, Stage 2 raises with diagnostics. This is what catches the "Stage 1 was
   really run post-change" case where the in-scope files had already changed: the capture's
   digests would then differ from the preserved pre-change evidence (snapshot digests or
   committed blobs) that Stage 2 re-verifies — independent of `genome.py`, which may well be
   identical (v44 F3). The behavioural parity checks (best-deck hash, normalised report,
   holdout) are the *actual* proof the unrestricted path is unchanged.

3. **The hashes are a detection mechanism, not a prevention mechanism** (stated honestly). The
   *prevention* is the process gate: commit first, implement second — a pre-change Git commit +
   clean tree, or a verified snapshot, is the precondition for a valid Stage 1. This is the B1
   blocker in §12 — a process discipline requirement, not a code defect, and the harness makes
   violating it visible (missing `provenance_method`, mismatched digests) rather than silent.
   **v43 (F1); v44 (F3):** a hash recorded at Stage 1 serves as evidence of pre-change identity
   only when it is backed by the recorded method — verified at capture and independently
   re-verified by Stage 2; a post-change hash is never claimed as establishing pre-change
   identity, and the `genome.py` identity alone does not prove the pre-change state of the
   in-scope files.
   **v44 (F2) — commit timing is a process gate, not harness proof:** that the baseline commit
   predates the implementation is established by process discipline (commit first, implement
   second; the implementation, if any, lands in a distinct later commit). A post-implementation
   commit with a clean tree passes the existence and blob checks and does **not** thereby become
   a valid baseline; no repository state alone proves historical commit timing without trusted
   external evidence (e.g., an independently signed timestamp), and this plan does not claim the
   harness can.

> **v39 note (v44):** the current workspace is **not** a Git repository — the
> `verified_snapshot` route is the applicable method in practice. Before any implementation,
> the B1 precondition must be established: either `git init` + commit + clean tree, or a
> preserved snapshot outside the working tree (root named by `PROVENANCE_SNAPSHOT`, containing
> the 3 snapshot files and `snapshot_manifest.json`). This is a **pre-implementation** step,
> not a code change. **Both routes prove content identity and integrity, not chronology:** the
> snapshot must be preserved, or the qualifying Git commit created, **before implementation
> begins**; without trusted external timestamp evidence, pre-change timing relies on process
> discipline, and if neither pre-change preservation route is established, implementation must not
> begin.

---

## 8. Checkpoint verification (corrected §9 of v36) — population, HOF, initial

### 8.1 The defect in v36

v36's checkpoint verification was described as "verify the checkpoint" but did not specify:
1. **Which populations** to verify (population, HOF, initial).
2. **What checks** to apply to each (exact mandatory `full_name` membership, three distinct
   `Card.name`, `validate_deck()`).
3. **The actual code** for the verification (not pseudocode).

### 8.2 Corrected `_load` (optimiser.py:253–261)

```python
    def _load(self) -> None:
        ck = json.loads((self.out / "checkpoint.json").read_text(encoding="utf-8"))
        self.generation = ck["generation"]
        self.population = [deck_from_dict(d) for d in ck["population"]]
        self.fitness = ck["fitness"]
        self.hof = [deck_from_dict(d) for d in ck["hof"]]
        self.table = MatchupTable.from_dict(ck["table"])
        self.history = ck["history"]
        self.initial = [deck_from_dict(d) for d in ck.get("initial", [])]

        # v39: constrained checkpoint verification (population, HOF, initial).
        if self.mandatory is not None:
            # v58 (F5): the 'initial' key is REQUIRED on constrained checkpoints.
            # _save_generation() ALWAYS writes it (optimiser.py:247–251), so a missing key
            # means a hand-built or foreign checkpoint: reject loudly with the typed
            # CheckpointIdentityError — never default to [] (which would silently verify an
            # empty initial collection). The unconstrained path keeps its tolerant
            # ck.get("initial", []) read (legacy checkpoints).
            if "initial" not in ck:
                raise CheckpointIdentityError(
                    "constrained checkpoint must carry the 'initial' key "
                    "(the initial population snapshot)",
                    reason="missing_initial_key",
                    requested=sorted(self.mandatory))
            saved_legends = ck.get("legends")
            if saved_legends is None:
                raise CheckpointIdentityError(
                    "constrained checkpoint must carry the 'legends' key (mandatory set)",
                    reason="missing_legends_key",
                    requested=sorted(self.mandatory))
            saved_fullnames = set(saved_legends)
            if saved_fullnames != set(self.mandatory):
                raise CheckpointIdentityError(
                    f"checkpoint identity mismatch: requested={sorted(self.mandatory)}, saved={sorted(saved_legends)}",
                    reason="legends_mismatch",
                    requested=sorted(self.mandatory), saved=sorted(saved_legends))
            # Verify every deck in population, HOF, and initial.
            for label, decks in (("population", self.population),
                                  ("hall-of-fame", self.hof),
                                  ("initial", self.initial)):
                for i, deck in enumerate(decks):
                    self._verify_checkpoint_deck(deck, label, i)
        else:
            # Unconstrained: reject a checkpoint that carries the 'legends' key.
            if "legends" in ck:
                raise CheckpointIdentityError(
                    "unconstrained optimiser received a constrained checkpoint (has 'legends' key)",
                    reason="stray_legends_key",
                    saved=ck["legends"])
```

### 8.3 `_verify_checkpoint_deck` — per-deck verification

```python
    def _verify_checkpoint_deck(self, deck: Deck, label: str, index: int) -> None:
        """Verify a single checkpoint deck against the mandatory set and structural legality."""
        mand_fullnames = set(self.mandatory)
        got_fullnames: set[str] = set()
        got_names: set[str] = set()
        for entry in deck.legends:
            card = self.db.get(entry)
            if card is None:
                raise CheckpointIdentityError(
                    f"{label}[{index}]: Legend {entry!r} not found in DB",
                    reason="legend_not_in_db",
                    label=label, index=index, entry=entry)
            if card.card_type != CardType.LEGEND:
                raise CheckpointIdentityError(
                    f"{label}[{index}]: {entry!r} is not a Legend (card_type={card.card_type.value})",
                    reason="legend_not_a_legend",
                    label=label, index=index, entry=entry, card_type=card.card_type.value)
            got_fullnames.add(card.full_name)
            got_names.add(card.name)
        # Exact mandatory membership (full_name identity).
        missing = mand_fullnames - got_fullnames
        if missing:
            raise CheckpointIdentityError(
                f"{label}[{index}]: missing mandatory Legends {sorted(missing)}",
                reason="missing_mandatory",
                label=label, index=index, missing=sorted(missing))
        # Three distinct Card.name.
        if len(got_names) != 3:
            raise CheckpointIdentityError(
                f"{label}[{index}]: expected 3 distinct Card.name, got {len(got_names)}: {sorted(got_names)}",
                reason="not_three_distinct_names",
                label=label, index=index, got_names=sorted(got_names))
        # Structural legality.
        problems = validate_deck(deck, self.db)
        if problems:
            raise CheckpointIdentityError(
                f"{label}[{index}]: structurally illegal: {problems}",
                reason="structurally_illegal",
                label=label, index=index, problems=[str(p) for p in problems])
```

### 8.4 `_save_generation` — add `legends` key to constrained checkpoint

```python
    def _save_generation(self, gen: int, row: dict, best: Deck, prev_best: Deck | None) -> None:
        rec = {**row, "best_deck": deck_to_dict(best),
               "change_vs_previous_best": diff(prev_best, best) if prev_best else None,
               "population": [{"fitness": round(f, 4), **deck_to_dict(d)}
                              for d, f in zip(self.population, self.fitness)]}
        (self.out / f"gen_{gen:03d}.json").write_text(json.dumps(rec, indent=1, ensure_ascii=False), encoding="utf-8")
        with open(self.out / "history.csv", "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=["generation", "best", "mean", "holdout", "children",
                                                "children_beating_parent", "gauntlet", "matchup_games", "seconds"])
            w.writeheader()
            for r in self.history:
                w.writerow({k: r.get(k, "") for k in w.fieldnames})
        ck = {"generation": gen,
              "population": [deck_to_dict(d) for d in self.population],
              "fitness": self.fitness,
              "hof": [deck_to_dict(d) for d in self.hof],
              "table": self.table.to_dict(),
              "history": self.history,
              "initial": [deck_to_dict(d) for d in self.initial]}
        # v37: constrained checkpoint carries the mandatory Legends (sorted full_name).
        if self.mandatory is not None:
            ck["legends"] = sorted(self.mandatory)
        (self.out / "checkpoint.json").write_text(json.dumps(ck, ensure_ascii=False), encoding="utf-8")
```

### 8.5 Bidirectional rejection

| Scenario | Behaviour |
|----------|-----------|
| Constrained `_load`, checkpoint has `legends` key matching mandatory | ✅ Accept, verify all decks |
| Constrained `_load`, checkpoint has `legends` key NOT matching mandatory | ❌ `CheckpointIdentityError` |
| Constrained `_load`, checkpoint has NO `legends` key | ❌ `CheckpointIdentityError` |
| Constrained `_load`, checkpoint has NO `initial` key (**v58 (F5)**) | ❌ `CheckpointIdentityError` (`reason="missing_initial_key"`) |
| Unconstrained `_load`, checkpoint has NO `initial` key (**v58 (F5)**) | ✅ Tolerated (legacy; `initial` loads as `[]` — the key is REQUIRED only on constrained checkpoints) |
| Unconstrained `_load`, checkpoint has `legends` key | ❌ `CheckpointIdentityError` |
| Unconstrained `_load`, checkpoint has NO `legends` key | ✅ Accept (original behaviour) |

### 8.6 Original unrestricted format preserved

The unconstrained checkpoint (7 keys: `generation`, `population`, `fitness`, `hof`, `table`,
`history`, `initial`) is **unchanged**. The 8th key (`legends`) is only added in constrained mode.
`deck_to_dict` / `deck_from_dict` (deckio.py:9–14) are **not modified** — the 7-key deck format
(`legends`, `main`, `sideboard`) is unchanged.

### 8.7 Checkpoint test specification (v38: 8 functions / 10 cases, canonicalisation = reject; v39: reconciled with §8.8; **v58 (F5)** adds function 9 → **9 functions / 11 cases**)

v37 listed checkpoint verification as a single test (#9) but did not specify **how many cases** it
breaks down into or **what happens on an identity mismatch**. v38 pins both. v39 reconciles the
`CheckpointIdentityError` assertion targets with the explicit constructor in §8.8:

**Canonicalisation choice (stated explicitly).** On a constrained/unconstrained identity mismatch,
the code **rejects** the checkpoint with `CheckpointIdentityError`. It does **not** "silently
canonicalise" (e.g., drop a stray `legends` key from an unconstrained run, or fill in a missing
`legends` key for a constrained run). Rejection is the only safe behaviour: a checkpoint that does
not match the requested constraint identity is *wrong input*, and silently rewriting it would mask a
genuine configuration error. This is the bidirectional rejection table in §8.5.

**Test breakdown (9 functions, 11 cases; v58 (F5) adds function 9).** One function is **parametrised ×3** (the three distinct
mismatch directions); the other seven are single-case. All use a temporary `out` directory, write a
checkpoint via `_save_generation` (or a hand-built dict), then call `_load` and assert the expected
accept/reject outcome.

| # | Test function | Cases | What it verifies |
|---|--------------|-------|-----------------|
| 1 | `test_checkpoint_constrained_accept_when_legends_match` | 1 | Constrained `_load`, `legends` key == mandatory → accepted; population+HOF+initial verified |
| 2 | `test_checkpoint_constrained_reject_missing_legends_key` | 1 | Constrained `_load`, no `legends` key → `CheckpointIdentityError` |
| 3 | `test_checkpoint_constrained_reject_wrong_legends` | 1 | Constrained `_load`, `legends` present but != mandatory → `CheckpointIdentityError` |
| 4 | `test_checkpoint_unconstrained_reject_stray_legends_key` | 1 | Unconstrained `_load`, stray `legends` key → `CheckpointIdentityError` |
| 5 | `test_checkpoint_unconstrained_accept_7_key_format` | 1 | Unconstrained `_load`, original 7-key format → accepted (regression guard) |
| 6 | `test_checkpoint_verify_all_collections` | 1 | A *valid* constrained checkpoint's population, HOF, and initial are each verified per-deck (full_name + 3-name + validate_deck) |
| 7 | `test_checkpoint_save_generation_adds_legends_key_constrained` | 1 | `_save_generation` in constrained mode writes the 8th `legends` key = `sorted(mandatory)` |
| 8 | `test_checkpoint_rejection_is_not_silent_canonicalisation` | **3** (parametrised over the three mismatch directions in #2/#3/#4) | Each mismatch direction raises `CheckpointIdentityError` with the correct `e.reason` (per §8.8) and structured `e.details`; the checkpoint is **not** rewritten to the canonical form (the on-disk file is byte-identical after the failed `_load`) |
| 9 | `test_checkpoint_constrained_reject_missing_initial_key` (**v58 (F5)**) | 1 | Constrained `_load`, checkpoint has NO `initial` key (hand-built dict; `_save_generation` always writes the key, so a missing key marks a foreign/hand-built checkpoint) → `CheckpointIdentityError` with `e.reason == "missing_initial_key"` and structured `e.details` (assert `requested`); **non-destructive**: the on-disk checkpoint file is **byte-identical** after the failed `_load` (re-hash the file before and after and assert equality) |

That is **9 test functions** and **1 + 1 + 1 + 1 + 1 + 1 + 1 + 3 + 1 = 11 cases** for the checkpoint suite (v58 (F5) adds function 9; the v38/v39 "8 functions / 10 cases" figure is retained only as history).

> **Note on counting.** v37 folded all checkpoint behaviour into one test (#9). v38 splits it into 8
> functions / 10 cases. To keep the §10 totals consistent, §10.2 now lists these 8 checkpoint functions
> (10 cases) **in place of** the old single test #9, not in addition to it.

### 8.8 `CheckpointIdentityError` call-site reconciliation (v39)

All **9** rejection cases (v58 (F5) adds the `missing_initial_key` case) use the **single** explicit constructor
`CheckpointIdentityError(message: str, *, reason: str = "identity_mismatch", **details)`.
Each call site passes a distinct `reason` and structured `details`. No call site uses the
old `requested=`/`saved=`/`msg=` keyword arguments.

| # | Location | `reason` | `details` keys |
|---|----------|----------|----------------|
| 1 | `_load()` — constrained, no `legends` key | `"missing_legends_key"` | `requested` |
| 2 | `_load()` — constrained, `legends` ≠ mandatory | `"legends_mismatch"` | `requested`, `saved` |
| 3 | `_load()` — unconstrained, stray `legends` key | `"stray_legends_key"` | `saved` |
| 4 | `_verify_checkpoint_deck()` — Legend not in DB | `"legend_not_in_db"` | `label`, `index`, `entry` |
| 5 | `_verify_checkpoint_deck()` — not a Legend | `"legend_not_a_legend"` | `label`, `index`, `entry`, `card_type` |
| 6 | `_verify_checkpoint_deck()` — missing mandatory | `"missing_mandatory"` | `label`, `index`, `missing` |
| 7 | `_verify_checkpoint_deck()` — not 3 distinct names | `"not_three_distinct_names"` | `label`, `index`, `got_names` |
| 8 | `_verify_checkpoint_deck()` — structurally illegal | `"structurally_illegal"` | `label`, `index`, `problems` |
| 9 | `_load()` — constrained, NO `initial` key (**v58 (F5)**) | `"missing_initial_key"` | `requested` |

> **Note:** there are **9** rejection cases (v58 (F5) adds the 4th `_load` case): the 4 `_load`
> cases and 5 per-deck cases. Each call site has a distinct `reason` string (9 distinct reasons
> for 9 call sites).

> **Test assertion.** Tests that verify a rejection must assert on `e.reason` (the fixed string),
> `e.message` (via `str(e)` or `e.args[0]`), and the relevant `e.details` keys. They must NOT
> depend on the old `e.requested` / `e.saved` attributes (those no longer exist as instance
> attributes; the data is in `e.details`).

---

## 9. `ScriptedRng` contract (v38: precise, executable, fail-loud)

v37 described `ScriptedRng`'s semantics as "Nth call returns Nth scripted value" with a
**deterministic fallback on exhaustion** (e.g., `a` for `randint(a, b)`, first element for `choice`).
v38 corrects this: a silent fallback **masks bugs** (a code path that consumes more RNG than the test
author anticipated would quietly get a default instead of failing). v38 requires **independent
per-method queues**, **strict value validation**, and **fail-loud exhaustion**.

**v58 (F10) scope statement.** `ScriptedRng` is a **required method subset** test double: it
implements the required method subset actually called by the constrained paths and, where
explicitly stated, the existing unconstrained paths: `randint(a, b)`, `choice(seq)`,
`sample(seq, k)`, and `random()` are required by the constrained path; unweighted
`choices(pop, k)` and `randrange(n)` are supported for the existing unconstrained path only.
The explicitly **unsupported** methods/forms are `shuffle(x)` and
`choices(pop, weights=..., k)`: both raise `ScriptedRngUnsupportedMethodError` (fail-loud,
never a fallback, never a silent implementation). **v59 (F10)** makes `random()` explicit in
the required constrained-path subset; it was already implemented in §9.1/§9.2, but omitted
from the v58 summary list. No implementation method is newly added by this plan correction.

### 9.1 Design: independent per-method queues

Each RNG method has its **own** queue of scripted values. This matters because the production code
interleaves `randint` (op count) and `choice`/`sample` (which card/legend); a single shared queue
would make the script position depend on call *order*, which is fragile and hard to write. With
per-method queues, the test author scripts `randint` values and `choice` values independently and the
test remains readable and order-independent.

```python
class ScriptedRngExhaustedError(RuntimeError):
    """Raised when a scripted queue is exhausted. A silent default would mask a bug where the code
    under test consumes more RNG than the test anticipated; failing loudly is the safe behaviour."""
    def __init__(self, method: str, calls: int):
        super().__init__(
            f"ScriptedRng.{method} exhausted after {calls} scripted value(s); "
            f"add more scripted values or the code under test is consuming unexpected RNG.")


class ScriptedRngUnsupportedMethodError(RuntimeError):
    """Raised when a constrained code path calls an RNG method that ScriptedRng does not support
    (shuffle, or weighted choices). Distinct from ScriptedRngExhaustedError: the method exists in
    the random.Random API but is intentionally unsupported in the constrained test path."""
    def __init__(self, method: str, detail: str = ""):
        super().__init__(
            f"ScriptedRng.{method} is not supported in the constrained test path. {detail}".strip())

class ScriptedRng:
    """Deterministic RNG test double with per-method scripted queues, strict validation, and
    fail-loud exhaustion. Injected into the constrained code paths under test."""

    def __init__(self,
                 randint=None, choice=None, sample=None,
                 random=None, choices=None, randrange=None):
        # Each queue is a list; pop(0) returns the next scripted value.
        self._q = {
            "randint":   list(randint   or []),
            "choice":    list(choice    or []),
            "sample":    list(sample    or []),
            "random":    list(random    or []),
            "choices":   list(choices   or []),
            "randrange": list(randrange or []),
        }
        # v40: separate attempted-call and consumed-value counters for unambiguous
        # exhaustion accounting. _calls[method] = number of times _next was invoked for
        # this method (attempted). _consumed[method] = number of values successfully
        # popped from the queue (consumed).
        self._calls = {k: 0 for k in self._q}
        self._consumed = {k: 0 for k in self._q}

    def _next(self, method: str, expected):
        q = self._q[method]
        self._calls[method] += 1          # attempted
        if not q:
            raise ScriptedRngExhaustedError(method, self._calls[method])
        value = q.pop(0)
        self._consumed[method] += 1       # consumed
        if not expected(value):
            raise ValueError(f"ScriptedRng.{method}: scripted value {value!r} failed validation")
        return value

    def randint(self, a, b):
        # v40: reject booleans (bool is a subclass of int; True/False would otherwise pass
        # isinstance(v, int) and corrupt the randint contract).
        if isinstance(a, bool) or isinstance(b, bool):
            raise TypeError(f"ScriptedRng.randint: bounds a={a!r} b={b!r} must be int, not bool")
        # v47: validate bounds before consuming a scripted value.
        if not isinstance(a, int) or not isinstance(b, int):
            raise TypeError(f"ScriptedRng.randint: bounds a={a!r} b={b!r} must be int")
        if a > b:
            raise ValueError(f"ScriptedRng.randint: a={a} must be <= b={b} (empty range)")
        return self._next("randint", lambda v: isinstance(v, int) and not isinstance(v, bool) and a <= v <= b)

    def choice(self, seq):
        seq = list(seq)
        # v47: validate seq before consuming a scripted value.
        if not seq:
            raise ValueError("ScriptedRng.choice: seq must be non-empty")
        return self._next("choice", lambda v: v in seq)

    def sample(self, seq, k):
        seq = list(seq)
        # v47: validate k before consuming a scripted value. k must be int (not bool),
        # non-negative, and <= len(seq); otherwise the scripted value would be impossible
        # to validate and the error message would be confusing.
        if isinstance(k, bool) or not isinstance(k, int):
            raise TypeError(f"ScriptedRng.sample: k={k!r} must be int, not bool or another type")
        if k < 0:
            raise ValueError(f"ScriptedRng.sample: k={k} must be non-negative")
        if k > len(seq):
            raise ValueError(f"ScriptedRng.sample: k={k} exceeds len(seq)={len(seq)}")
        def ok(v):
            if not (isinstance(v, (list, tuple)) and len(v) == k and all(x in seq for x in v)):
                return False
            # v39: deduplicate by value equality, not id() (id() is unreliable for small ints,
            # strings, and other interned/immutable objects; value equality is the correct check).
            try:
                return len(set(v)) == len(v)
            except TypeError:
                # Unhashable elements: fall back to O(k^2) pairwise comparison.
                for i in range(len(v)):
                    for j in range(i + 1, len(v)):
                        if v[i] == v[j]:
                            return False
                return True
        return list(self._next("sample", ok))

    def random(self):
        return self._next("random", lambda v: isinstance(v, float) and 0.0 <= v < 1.0)

    def choices(self, pop, weights=None, k=1):
        pop = list(pop)
        # v40: reject boolean k (bool is a subclass of int; True/False would otherwise pass
        # isinstance(k, int) and corrupt the choices contract).
        if isinstance(k, bool):
            raise TypeError(f"ScriptedRng.choices: k={k!r} must be int, not bool")
        # v48 (F4): validate k type and non-negativity before consuming a scripted value.
        # choices() samples WITH replacement, so k may EXCEED len(pop); the only lower bound
        # is k >= 0. (v47 incorrectly added a k <= len(pop) check — removed in v48.)
        if not isinstance(k, int):
            raise TypeError(f"ScriptedRng.choices: k={k!r} must be int")
        if k < 0:
            raise ValueError(f"ScriptedRng.choices: k={k} must be non-negative")
        # v39: distinguish weighted-unsupported from exhausted.
        if weights is not None:
            raise ScriptedRngUnsupportedMethodError(
                "choices", "weighted choices are not supported in the constrained test path; "
                          "the constrained path must not use weighted sampling")
        def ok(v):
            return isinstance(v, (list, tuple)) and len(v) == k and all(x in pop for x in v)
        return list(self._next("choices", ok))

    def randrange(self, n):
        # v40: reject booleans (bool is a subclass of int; True/False would otherwise pass
        # isinstance(v, int) and corrupt the randrange contract).
        if isinstance(n, bool):
            raise TypeError(f"ScriptedRng.randrange: bound n={n!r} must be int, not bool")
        # v47: validate bound before consuming a scripted value.
        if not isinstance(n, int):
            raise TypeError(f"ScriptedRng.randrange: bound n={n!r} must be int")
        if n <= 0:
            raise ValueError(f"ScriptedRng.randrange: n={n} must be positive (empty range)")
        return self._next("randrange", lambda v: isinstance(v, int) and not isinstance(v, bool) and 0 <= v < n)

    # API completeness (not used by constrained paths); fail-loud if a constrained path reaches it.
    def shuffle(self, x):
        # v39: raise ScriptedRngUnsupportedMethodError (not ScriptedRngExhaustedError).
        # shuffle() is a valid random.Random method; it is not "exhausted" — it is unsupported.
        raise ScriptedRngUnsupportedMethodError(
            "shuffle", "constrained paths must not call rng.shuffle()")

    def seed(self, value=None):
        pass  # no-op: determinism comes from the scripted queues, not a seed
```

### 9.2 Method-by-method semantics (v38 precise)

| Method | Used by (constrained) | Scripted semantics (v39) |
|--------|----------------------|-------------------------|
| `randint(a, b)` | `mutate_constrained` (op count 1–2, plan §3.2 L607 `rng.randint(1, 2)`) | Returns the next scripted **int** in `[a, b]`; **v40: rejects boolean bounds** (`isinstance(a, bool)` or `isinstance(b, bool)` → `TypeError`); **v48 (F4): validates both bounds are int (not bool) and `a <= b`** (empty range → `ValueError`); no queue/counter advance on argument failure; fails loud if out of range or exhausted |
| `choice(seq)` | `mutate_constrained` (plan §3.2 L615/L626/L628/L633/L638/L643/L658) | Returns the next scripted value; **must be in `seq`** (validated); **v48 (F4): rejects empty `seq`** (→ `ValueError` before consumption; no queue/counter advance on failure); fails loud otherwise |
| `sample(seq, k)` | `_random_free_legends` (plan L492 `self.rng.sample(pool, k)`), `_breed`/`pick` (plan L862 `self.rng.sample(range(len(self.population)), min(3, len(self.population)))`), `crossover_constrained` (plan L1072 `rng.sample(pool_sorted, k)`; deterministic no-RNG branch at plan L1070) | Returns the next scripted list of **exactly k distinct** values (distinct by **value equality**, not `id()`), all in `seq`; **v48 (F4): validates `k` is int (not bool), `0 <= k <= len(seq)`** (→ `TypeError`/`ValueError` before consumption; no queue/counter advance on failure); fails loud otherwise |
| `random()` | `_breed` (constrained branch, plan L888 crossover probability; the unconstrained L902 branch uses the real RNG, not the double), `crossover_constrained` (plan L1082 coin flip) | Returns the next scripted **float** in `[0, 1)`; validated; fails loud otherwise |
| `choices(pop, weights, k)` | **existing unconstrained `mutate()` only** (genome.py:80) | Returns next scripted list of k items in `pop`; **v40: rejects boolean `k`** (`isinstance(k, bool)` → `TypeError`); **v48 (F4): validates `k` is int (not bool) and `k >= 0`** — `choices()` samples **with replacement**, so `k` may exceed `len(pop)`; the only bound is `k >= 0` (→ `TypeError`/`ValueError` before consumption; no queue/counter advance on failure); **raises `ScriptedRngUnsupportedMethodError` if `weights is not None`** (checked *before* queue exhaustion — weighted-`choices()` is an explicit, documented unsupported-method error); fails loud if exhausted |
| `randrange(n)` | **existing unconstrained `mutate()` only** (genome.py:106) | Returns next scripted int in `[0, n)`; **v40: rejects boolean `n`** (`isinstance(n, bool)` → `TypeError`); **v48 (F4): validates `n` is int (not bool) and `n > 0`** (empty range → `ValueError` before consumption; no queue/counter advance on failure); fails loud if exhausted |
| `shuffle(x)` | (not used by constrained paths) | **Raises `ScriptedRngUnsupportedMethodError`** (v39: not `ScriptedRngExhaustedError`) if a constrained path reaches it |
| `seed(value)` | (not used) | No-op |

**`randint` is required** (v37 uses `rng.randint(1, 2)` for the op count). The existing `FixedRng`
(`tests/helpers.py:133–145`) already implements `randint`, confirming this is the established pattern.

### 9.3 Exhaustion, validation, and unsupported-method errors (v39 correction + v40 boolean rejection)

- **Fail-loud exhaustion.** When a queue is empty, the method raises
  `ScriptedRngExhaustedError` naming the method and the number of scripted values. **No silent
  default.** v37's "fall back to a deterministic default" is **removed** because it would let a
  code path that consumes more RNG than the test anticipated pass silently with a wrong value.
  **v40:** the error message reports the **attempted** call count (`self._calls[method]`), which
  is the number of times `_next` was invoked for that method (including the failed call). The
  **consumed** count (`self._consumed[method]`) is available for diagnostics but is not used in
  the error message. This makes the exhaustion accounting unambiguous: `calls = consumed + 1`
  at the moment of exhaustion.
- **Strict value validation.** Every scripted value is validated against the method's contract
  (range for `randint`/`randrange`, membership for `choice`/`sample`, `[0,1)` for `random`). An
  invalid scripted value is a **test-author error** and fails loudly, rather than being clamped or
  silently accepted.
  **v40: boolean rejection.** `randint(a, b)`, `randrange(n)`, and `choices(pop, k)` **reject
  boolean arguments** (`isinstance(a, bool)`, `isinstance(n, bool)`, `isinstance(k, bool)`)
  because `bool` is a subclass of `int` and `True`/`False` would otherwise pass
  `isinstance(v, int)` validation and corrupt the RNG contract. The rejection is a `TypeError`
  raised **before** the queue-exhaustion check, so a boolean argument always fails regardless of
  queue state.
  **v48 (F4): argument validation.** In addition to value validation, the method **arguments** are
  validated **before** any scripted value is consumed and **before** `_next()` is called, so an
  invalid argument consumes **neither** a scripted value **nor** a queue/counter advance:
  `sample(seq, k)` validates `k` is `int` (not `bool`) and `0 <= k <= len(seq)`;
  `choices(pop, k)` validates `k` is `int` (not `bool`) and `k >= 0` — because `choices()` samples
  **with replacement**, `k` **may exceed** `len(pop)`; the only bound is `k >= 0`
  (v47's erroneous `k <= len(pop)` check is **removed**);
  `randint(a, b)` validates both bounds are `int` (not `bool`) and `a <= b` (non-empty range);
  `randrange(n)` validates `n` is `int` (not `bool`) and `n > 0` (non-empty range);
  `choice(seq)` validates `seq` is non-empty. Invalid arguments raise `TypeError` (wrong type) or
  `ValueError` (out of range / empty) **before** the queue-exhaustion check, so a test-author
  error in the argument is always detected immediately, not masked by a confusing scripted-value
  validation failure.
- **Unsupported-method errors are distinct from exhaustion.** `shuffle()` raises
  `ScriptedRngUnsupportedMethodError` (v39). `choices()` with `weights is not None` raises
  `ScriptedRngUnsupportedMethodError` (checked *before* the queue-exhaustion check). These are
  **different failure modes** from `ScriptedRngExhaustedError`: the method exists in the
  `random.Random` API but is intentionally unsupported in the constrained test path. Tests that
  verify unsupported-method behaviour must assert on `ScriptedRngUnsupportedMethodError`, not
  `ScriptedRngExhaustedError`.
- **`sample()` deduplication by value equality.** The distinctness check in `sample()` uses
  `set(v)` (value equality), **not** `set(id(x) for x in v)`. `id()`-based dedup is unreliable for
  small ints, short strings, and other interned/immutable objects in CPython; value equality is the
  correct semantic check for "distinct values." (v39 correction.)
- **Per-method queues** keep the script order-independent and readable; the test author scripts
  exactly the values each method needs, in the order that method is called.
- **Scoped `randrange`/`choices`.** These are required only because the **existing unconstrained**
  `mutate()`/`crossover()` (genome.py) use them. The constrained paths (`mutate_constrained`,
  `crossover_constrained`) do **not** call `randrange` or `choices`; if they did, that would be a
  defect (weighted sampling is forbidden in the constrained path).
- **`choices()`/`randrange()` testing scope (v47 clarification).** `ScriptedRng` provides
  `choices()` and `randrange()` for API completeness and to support testing the **unconstrained**
  path with the same double. The new constrained-path test suite (v41, §10.2) does **not**
  independently exercise `choices()` or `randrange()` — the constrained operators never call them.
  The existing tests in `tests/test_optim.py` use `random.Random(seed)` (the real RNG), not a test
  double, so `choices()`/`randrange()` on `ScriptedRng` are not covered by the existing suite
  either. If a future test exercises the unconstrained path with `ScriptedRng`, the v48 (F4)
  argument validation (`choices` `k` is int (not bool) and `k >= 0`; `randrange` `n` is int
  (not bool) and `n > 0`) will apply. The `ScriptedRng` double is a **single shared test
  double** used by both constrained and (potentially) unconstrained path tests; there is no
  separate independent double for the unconstrained path.
- **`choices` rejects `weights`.** A scripted `choices` call with `weights` is an explicit error —
  the constrained path must use unweighted `sample`/`choice` only.

---

## 10. Tests (corrected §10 of v36, then §10 of v37) — accurate counts

### 10.1 Existing tests (unchanged)

`tests/test_optim.py` has **28 test functions** / **35 test cases**. The parametrize at line 40
expands to 8 cases for `side` 0–7, but that is **one function with 8 cases**, so the function count
is 28 and the case count is **28 − 1 (the parametrised function) + 8 (its cases) = 35**, not 37.
v37's "37 cases" figure was an arithmetic error (it double-counted the parametrised function).
All existing tests are **retained** and must pass.

> **Confirmation required (B4).** The 35 case count must be confirmed with
> `pytest tests/test_optim.py --collect-only -q` before implementation; the count above is derived
> from the source (one `@pytest.mark.parametrize` ×8 at line 40, all other functions single-case).

### 10.2 New v41 tests (to add to `tests/test_optim.py`) — **32 functions / 56 cases** (v46 adds #26; v49 F5 parametrises #26 into 4 cases; v51 F7 adds #27; v52 F8 adds #28; v54 F10 adds #29; v55 F11 completes #29's `_establish_provenance()` case spec — no count change; **v58 (F1) adds #31, v58 (F5) adds checkpoint function 9 (within rows 15–23), v58 (F2) extends the snapshot-root test (row 29) from 5 to 7 cases, and v59 (F6) adds #32 while v59 (F2) extends row 29 from 7 to 10 cases — v58 renumbers former rows 23–29 as 24–30**)

| # | Test function | Cases | What it verifies | Section |
|---|--------------|-------|-----------------|---------|
| 1 | `test_random_free_legends_deduplicates_by_name` | 1 | `_random_free_legends()` returns ≤ k distinct `Card.name` even with collision groups (Goro Takemura, Jackie Welles, V) | §1, §3.2 |
| 2 | `test_mandatory_identity_rejects_same_name_different_row` | 1 | A deck with `V - Streetkid` does NOT satisfy a mandatory pin on `V - Corporate Exile` (full_name identity) | §2.3 |
| 3 | `test_mutation_constrained_uses_randint_1_2` | 1 | `ScriptedRng.randint` is called once; op count is 1 or 2 (not 3) | §3.2 |
| 4 | `test_mutation_constrained_legend_rotation_in_budget` | 1 | Free-Legend rotation is one of the ≤ 2 ops, not a 3rd op | §3.2 |
| 5 | `test_mutate_constrained_deterministic_across_processes` | 1 | Two separate `mutate_constrained` calls in genuinely separate Python subprocesses with the same seed produce an identical `key()` (byte-for-byte stdout comparison); **PYTHONHASHSEED=0 applied to both subprocesses** | §5.3, §6.2 |
| 6 | `test_crossover_constrained_deterministic_across_processes` | 1 | Two separate `crossover_constrained` calls in genuinely separate Python subprocesses with the same seed produce an identical `key()` (byte-for-byte stdout comparison); **PYTHONHASHSEED=0 applied to both subprocesses** | §5.3, §6.2 |
| 7 | `test_seed_dedup_and_capping` | 1 | Constrained init dedups by `key()` and caps at `cfg.population` | §2.4 |
| 8 | `test_init_infeasible_vs_budget_exhausted` | **2** (parametrised: all-combos-infeasible → `infeasible`; some-legal-but-budget-runs-out → `budget_exhausted`) | `_init_population_constrained` distinguishes `infeasible` from `budget_exhausted` via `exc.reason` and `exc.details` | §2.4 |
| 9 | `test_harness_stage3_full_collection_verify` | 1 | Stage 3 verifies population+HOF+best+initial with `_verify_constrained_collection` (not just best deck) | §7.6 |
| 10 | `test_verify_rejects_invalid_deck_in_population` | 1 | A deck with an unknown card in `main` → `failures` non-empty; names the deck index | §7.6 (v39 negative tests) |
| 11 | `test_verify_rejects_invalid_deck_in_hof` | 1 | A deck with 2 Legends in HOF → `failures` non-empty; names "expected 3 distinct Card.name" | §7.6 (v39 negative tests) |
| 12 | `test_verify_rejects_invalid_deck_in_initial` | 1 | A deck with a Legend in `main` in initial → `failures` non-empty; names "validate_deck" | §7.6 (v39 negative tests) |
| 13 | `test_verify_rejects_structurally_legal_deck_missing_mandatory_legend` | 1 | A structurally-legal deck with a different Legend than the mandatory set → `failures` non-empty; names "missing mandatory Legends" | §7.6 (v39 negative tests) |
| 14 | `test_verify_catches_unexpected_error_propagation` | 1 | A deck causing `TypeError` in `deck_from_dict` (**v58 (F9):** `main` is the scalar `42`, so `dict(d["main"])` raises `TypeError` — the v57 `AttributeError`/list example was wrong, because `dict([1,2,3])` raises `ValueError`, which the handler catches) → the error **propagates** (not caught by the narrowed `(ValueError, KeyError)` handler) | §7.6 (v39 correction 5; v58 (F9)) |
| 15–23 | 9 checkpoint tests (see §8.7 table; **v58 (F5)** adds function 9 — the missing-`initial`-key rejection, non-destructive) | 11 | Constrained/unconstrained identity accept/reject, full-collection verification, `legends` key save, no-silent-canonicalisation; `CheckpointIdentityError` `reason`/`details` attributes asserted | §8.7, §8.8 |
| 24 | `test_scripted_rng_fail_loud_exhaustion` | 1 | `ScriptedRng` raises `ScriptedRngExhaustedError` on queue exhaustion (no silent default) and `ValueError` on an invalid scripted value; **v40: exhaustion message reports attempted call count (consumed + 1)** | §9 (v40) |
| 25 | `test_scripted_rng_shuffle_raises_unsupported` | 1 | `ScriptedRng.shuffle()` raises `ScriptedRngUnsupportedMethodError` (not `ScriptedRngExhaustedError`) | §9 (v39 correction 6) |
| 26 | `test_scripted_rng_weighted_choices_raises_unsupported` | 1 | `ScriptedRng.choices(pop, weights=[1,1])` raises `ScriptedRngUnsupportedMethodError` (distinct from exhaustion) | §9 (v39 correction 6) |
| 27 | `test_pre_repair_capacity_check_uses_post_removal_state` | 4 | **(v50 F5, supersedes the v49/v48 rows.)** **One function, four parametrised cases** — `mutate_constrained` × {reject, accept} and `crossover_constrained` × {reject, accept} (§3.2, §4.2) — using deterministic, scripted inputs (the existing `ScriptedRng`/fixed-pool fixtures are reused; no new test functions are added). **Reject cases (genuine shortfall):** construct a post-removal state (out-of-pool deletion + over-3 trim modelled, genome.py:41–56) in which `addable + freed_by_trim < required` **truly holds** (separate named states, v49 F1); assert `InfeasibleDeckError` is raised with `exc.reason == "pool_insufficient"` **and all 8 `exc.details` fields asserted with values and types** — `required_copies`, `addable_copies`, `freed_by_trim`, `pool_size`, `main_after`, `side_after`, `main_target`, `side_target` — and assert that `repair()` is **NOT** called. **Accept cases (worked example):** use the worked example `addable=0`, `freed_by_trim=3`, `required=3` and prove `freed_by_trim` is **necessary** — accept via `addable + freed_by_trim >= required` (`0 + 3 >= 3`); `addable` alone is insufficient (`0 < 3`); ignoring `freed_by_trim` would reject the same fixture. Assert `repair()` **is** called, that no `InfeasibleDeckError` is raised, and that the child passes structural/legal validation. An over-`MAX_COPIES` total does **not** raise (trimmed deterministically, genome.py:45–49). v47 §11i finding #1 (pseudocode identity ⇒ one test adequate) is **superseded** — pseudocode match alone is **not** proof. The counts with rows 28 (v51 F7), 29 (v52 F8), and 30 (v54 F10) are: **31 new fns / 52 new cases** and **59 fns / 87 cases total** (v58). | §3.2, §4.2, §3.4 (v50 F5) |
| 28 | `test_validate_out_dir_location` | 7 | **(v51 F7; case enumeration and assertions completed by v52 F9; the single-`scenario`-dimension contract finalised in v53 — same one function, same 7 collected cases.)** **One function, seven parametrised cases** against `_validate_out_dir_location()` in `tests/baseline_harness.py` (imported as `import baseline_harness`, the same pattern the existing suite uses for `tests/`-local modules — `from helpers import get_db`). **Parametrization (v53 F9, fully enumerated):** exactly **one** parameterised dimension — **`scenario`** — with **7 values** (the location/Git situation under test); **each `scenario` value self-configures its own mocked `subprocess.run` response (the return code, the stderr text, or the exception to raise), and there is no second, four-value, Git-state parametrised fixture**: **(a)** in-repo path, git **ignored** (Situation 1, `check-ignore` success) → **accepted** (no exception); **(b)** in-repo path, **not** git-ignored (Situation 1, `check-ignore` failure) → **`FileExistsError` raised**; **(c)** in-repo path, "not a repository" **positively established** (probe non-zero **with** Git's "not a git repository" diagnostic on stderr, matched case-insensitively) → in-root **`FileExistsError`**, Situation 2 message; **(d)** in-repo path, Git executable **unavailable** (`subprocess` raises `OSError`) → in-root **`FileExistsError`**, Situation 3 message; **(e)** in-repo path, **unexpected non-zero** probe WITHOUT the no-repo diagnostic (ambiguous Git failure) → in-root **`FileExistsError`**, and the exception message is **asserted to differ from case (c)'s** — Situation 3 is distinguished from Situation 2, never conflated; **(f)** the provenance snapshot path (inside the snapshot root named by `PROVENANCE_SNAPSHOT`) → **`FileExistsError` regardless of Git state** (the unconditional snapshot exclusion runs first); **(g)** a safe outside-project path → **accepted**. **Collected case IDs (7 = 1 function × 7 values, not 7 functions):** `test_validate_out_dir_location[ignored_in_repo]`, `test_validate_out_dir_location[non_ignored_in_repo]`, `test_validate_out_dir_location[no_repo_in_repo]`, `test_validate_out_dir_location[git_unavailable_in_repo]`, `test_validate_out_dir_location[unexpected_failure_in_repo]`, `test_validate_out_dir_location[in_snapshot]`, `test_validate_out_dir_location[outside_accepted]`. **Strengthened assertions (v52 F9):** for (a)/(b) assert that the expected `git rev-parse --show-toplevel` and `git check-ignore -q` calls are present in the recorded call list **in that order, with the exact argument lists**, and **`cwd` equal to the project root** (`Path(baseline_harness.__file__).resolve().parents[1]`) on every Git call; for (c)/(d)/(e) assert the **probe occurred** (the `git rev-parse --show-toplevel` call is present in the recorded call list) **and** the **distinct** Situation 2 vs Situation 3 diagnostic message for that case; for (f)/(g) assert **zero** `subprocess.run` calls (early return — no Git is invoked at all, and in (f) the mock Git state proves the exclusion, not the Git path, produced the rejection); no assertion uses a vacuous `all(...)` over an empty recorded-call list — every situation that expects a call asserts against a **non-empty, ordered** call sequence. All cases mock `subprocess.run` (no real Git required), and `PROVENANCE_SNAPSHOT` is set/unset per case via the `monkeypatch` fixture. | §7.2, §7.4 (v51 F6/F7; v52 F9; v53 finalises the single-`scenario` contract) |
| 29 | `test_snapshot_root_independent_of_cwd` | **10** | **(v52 F8, new; v58 (F2) extended 5 → 7; v59 (F2) extends 7 → 10 cases — no new function.)** **One function, ten parametrised cases** against `_snapshot_root()` in `tests/baseline_harness.py`, exercising CWD-independence of the project-root anchor (`Path(__file__).resolve().parents[1]`, identical to §7.2) **and the v58 (F2) absolute-only rule** — all location cases use absolute paths except the explicit relative-value rejection cases (relative values are configuration errors, not CWD-relative locations): **(c1)** CWD **at the project root**, absolute `PROVENANCE_SNAPSHOT` inside the repo → **`None`** (rejected); **(c2)** CWD in a repository **subdirectory**, absolute snapshot inside the repo → **`None`** (rejected — the verdict is unchanged by CWD); **(c3)** CWD in a subdirectory, absolute snapshot inside the repo but **outside** that subdirectory → **`None`** (rejected — the v51 CWD-anchored logic would have accepted this); **(c4)** a genuine **external** absolute directory (outside the project root) → the resolved `Path` is returned (accepted); **(c5)** a **symlink** whose target resolves inside the repo → **`None`** (rejected — `resolve()` runs before the in-tree check); **(c6, v58 (F2), new)** `PROVENANCE_SNAPSHOT` set to an ordinary **relative path** → **`ValueError`**; **(c7, v58 (F2), new)** `PROVENANCE_SNAPSHOT` **unset or empty** → **`None`**; **(c8, v59 (F2), new)** value `.` → **`ValueError`**; **(c9, v59 (F2), new)** value `./` → **`ValueError`**; **(c10, v59 (F2), new)** absolute filesystem root (`/` on POSIX, the equivalent root on Windows) is treated as an absolute candidate, not as unset, and returns its resolved path when it exists outside the project root. Every case sets/unsets `PROVENANCE_SNAPSHOT` and the CWD via `monkeypatch` (no real Git, no persistent `os.chdir`), and asserts the exact `_snapshot_root()` return value or exception type. | §7.2, §7.4 (v44 F1; v52 F8; v58/v59 (F2)) |
| 30 | `test_git_provenance_subprocesses_anchored_to_project_root` | 4 | **(v58 (F3)):** the `_establish_provenance()` case additionally asserts the **complete 5-field result** (method, sha, clean, snapshot_hash, digests) and that Stage 1's consumption of that single result issues **NO further provenance Git subprocess** (no redundant provenance query) — counts unchanged (1 function / 4 cases). See §11t F3. **(v54 F10, new; v55 F11 completes the `_establish_provenance()` case.)** **One function, four parametrised cases** — one per §7.4 provenance helper: `_git_commit()`, `_git_clean()`, `_establish_provenance()`, `_reverify_git_commit()` — and **every case runs with the process CWD set (via `monkeypatch`) to a directory outside the project root** (no real Git, no persistent `os.chdir`). The mocked `subprocess.run` records **every** call, and the test asserts that **every** provenance Git subprocess — the **complete ordered sequence of calls, not one representative call per helper** (no vacuous `all(...)` over an empty call list) — received **`cwd=_PROJECT_ROOT`** (the §7.2 identity `Path(__file__).resolve().parents[1]`) **and** the exact command list for its case: the `_git_commit()` case asserts exactly `["git", "rev-parse", "HEAD"]`; the `_git_clean()` case asserts exactly `["git", "status", "--porcelain"]`; the `_reverify_git_commit()` case asserts `["git", "cat-file", "-e", sha + "^{commit}"]` **followed by all three** `["git", "show", f"{sha}:{rel}"]` calls (one per `SNAPSHOT_FILES`, in `SNAPSHOT_FILES` order); and the `_establish_provenance()` case **exercises the real helper path, including its calls to `_git_commit()` and `_git_clean()`** (only `subprocess.run` is mocked — those helpers are **not** mocked or bypassed in a way that avoids their actual Git subprocess calls), asserting the complete ordered list `["git", "rev-parse", "HEAD"]`, `["git", "status", "--porcelain"]`, then `["git", "show", f"{sha}:{rel}"]` for each of the three `SNAPSHOT_FILES` (in `SNAPSHOT_FILES` order) — the successful Git path is **exactly five subprocess calls** (one `git rev-parse HEAD`, one `git status --porcelain`, and the three `git show {sha}:{rel}` calls in `SNAPSHOT_FILES` order), and the §7.4 helper captures the SHA exactly once (`sha = _git_commit()`; `if sha and _git_clean():`) and reuses it for all three `git show` calls, so the helper pseudocode and this test specify the identical sequence (**v56 F13**). **Separate from #27** (which pins the *location-check* calls of `_validate_out_dir_location()`) **and #28** (CWD-independence of `_snapshot_root()`): it pins the five provenance call sites that would otherwise make HEAD, clean-tree, and blob identity depend on the process CWD — unlike the CWD-independent SHA-256 digests. | §7.4 (v44 F1; v54 F10; v55 F11) |

| 31 | `test_sha256_of_cwd_independent` | 1 | **(v58 (F1), new; v59 (F1) strengthens the same case.)** One function, one case, against `_sha256_of()` in `tests/baseline_harness.py`: the same in-tree file yields the **identical** digest with the process CWD at the project root, in a repository subdirectory, and outside the project root; a missing file raises `FileNotFoundError`; absolute-outside, relative `../` traversal, and a relative in-tree symlink resolving outside the project root each raise `ValueError`. The digest is independent of invocation CWD and no path can escape the resolved project root. | §7.4 (v58/v59 F1) |
| 32 | `test_stage2_failed_run_does_not_write_post_hashes` | 1 | **(v59 (F6), new.)** Exercise the Stage 2 orchestration with `_run_optimiser_subprocess()` raising (for example `subprocess.CalledProcessError`); assert `stage2_post_hashes.json` does **not** exist afterward. In the success case, assert the optimiser subprocess returns successfully before the file is written. The test must isolate the output directory and must not run the real optimiser. | §7.5 (v58 F6; v59 F6) |

**New test functions: 32 (v46 adds #26; v49 F5 parametrises #26 into 4 cases; v51 F7 adds #27;
v52 F8 adds #28; v54 F10 adds #29; **v58 (F1) adds #31, v58 (F5) adds checkpoint function 9,
and v58 (F2) extends the snapshot-root test from 5 to 7 cases — v58 renumbers former rows
23–29 as 24–30 and the 9-function checkpoint suite as rows 15–23**).
New test cases: 56**
(six functions are parametrised: #8 ×2, one of the 9 checkpoint functions ×3 per §8.7 — the
checkpoint suite contributes **11** cases across **9** functions (v58 (F5) adds function 9,
1 case) — row 27 (former #26) ×4 per v49 F5 (2 operators × A/B), row 28 (former #27) ×7 per
v51 F7 (7 parametrized Git-state/location cases), row 29 (former #28) ×**7** per v58 (F2) (was
5 per v52 (F8)), and row 30 (former #29) ×4 per v54 F10 (4 per-helper provenance cwd cases); row 29 (former #28) ×10 after v59 (F2); row 32 (v59 F6) ×1;
#24 (former #23) is a single function with multiple assertions but counts as 1 case; row 31
(v58 (F1)) and row 32 (v59 (F6)) are single-case. No extended test is double-counted: v58 (F2)'s +2 and v59 (F2)'s +3 are deltas on one existing function; v58 (F5) and v59 (F6) each add one new function with one case.)

### 10.3 Accurate totals (v41; case totals corrected in v45; test totals updated in v46; #26 parametrised into 4 cases in v49 F5; #27 added in v51 F7; #28 added in v52 F8; #29 added in v54 F10; v55 F11/F12 change no collected count; v58 adds #31, extends row 29 5→7, and adds checkpoint function 9; **v59 adds #32 and extends row 29 7→10**)

| Category | Functions | Cases |
|----------|-----------|-------|
| Existing (test_optim.py) | 28 | 35 |
| New tests (v41 suite + historical additions; v58: #31 ×1, row 29 +2, checkpoint function 9 ×1; **v59: #32 ×1, row 29 +3**) | 32 | 56 |
| **Total** | **60** | **91** |

v36 claimed "34 new cases / 67 total" (arithmetic error). v37 corrected the *existing* count to
"37 cases" (still an error — it double-counted the parametrised function) and the *new* count to
"9 functions / 9 cases" (undercount — it folded the 8 checkpoint tests into one). v38 corrected to
"18 functions / 20 cases". v39 claimed "27 functions / 29 cases" new and "55 / 64" total —
**v40 corrects the function count**: the §10.2 table has **25** function entries (not 27). The
v39 figure of 27 was an arithmetic error (it double-counted or mis-enumerated the table). v40
carried the case total as **64** (29 new + 35 existing) and v41 re-confirmed it — but that
case total is arithmetically wrong: the §10.2 table has exactly 25 function entries / **28
cases** (the §8.7 checkpoint suite sums to **10** cases — 7 single + 1 ×3 — not 11), and
existing 28/35 is confirmed by B4; v46 adds test #26 and v49 F5 parametrises it into 4 cases
(26 functions / 32 cases new, 54 / 67 total); **v51 F7 then adds test #27 (1 function / 7
parametrized cases): 27 functions / 39 cases new, 55 functions / 74 cases total; v52 F8 then adds
test #28 (1 function / 5 parametrized cases): 28 functions / 44 cases new, 56 functions / 79 cases
total; v54 F10 then adds test #29 (1 function / 4 cases): 29 functions / 48 cases new, 57 functions
/ 83 cases total** (the existing 28 functions / 35 cases are unchanged; v55 (F11) completes the test #29 contract and v55 (F12) corrects the stale temporal wording — neither changes any collected count). **v58 then changes the totals (the only count change of the v58 pass):** v58 (F1) adds test #31 (1 function / 1 case), v58 (F2) extends the snapshot-root test (row 29) from 5 to 7 parametrised cases (+2 cases, no new function), and v58 (F5) adds checkpoint function 9 (1 function / 1 case) — **31 functions / 52 cases new, 59 functions / 87 cases total** (no double-counting: the +2 is a delta on one existing function, and checkpoint function 9 is one new function with one case). The B4 blocker (confirm with `pytest --collect-only`)
applies to the existing 35 figure.

---

## 11. v43 → v44 correction table (3 findings)

v44 is a **correct-the-verification pass over the v43 plan**. The v43 policy (§7.3, §7.4, §7.5,
§7.8, §12 B1) was internally correct — identity-based provenance, independently re-verified after
the change; genuinely subprocess Stage 1/2 — but the **verification mechanism as written was
weaker than the policy claimed**: v43's `_reverify_snapshot` re-proved only that the preserved
manifest *file* was unchanged (existence + its hash), and `_reverify_git_commit` only that the
commit *exists* — a commit created after the implementation, with a clean tree, would pass. And
the §12 B1 prose overclaimed the `genome.py` hash as a detection mechanism. Three genuine findings
result, which v44 now fixes:

| # | v43 finding | v44 correction | Section |
|---|------------|----------------|---------|
| F1 | **Snapshot re-verification was formal, not substantive.** v43's `_reverify_snapshot` checked only that the preserved manifest file (outside the tree) still exists and its hash equals the recorded `snapshot_hash`. It never checked that the manifest contains exactly the 3 snapshot files, that the digests are valid SHA-256, that the preserved files still match their digests, or that the capture's recorded source digests agree with the manifest — a mutated manifest with a re-recorded file hash, or one with entries dropped/added, would pass. | **Substantive snapshot re-verification.** `PROVENANCE_SNAPSHOT` now names a **directory** outside the working tree holding the 3 `SNAPSHOT_FILES` + `snapshot_manifest.json`. `_reverify_snapshot(recorded_hash, recorded_digests)` requires (points 1–6): the manifest exists at `<root>/snapshot_manifest.json` with the root **outside** the working tree; the manifest contains **exactly** the 3 `SNAPSHOT_FILES` (missing or extra entries rejected); every digest is a valid SHA-256 (`_SHA256_RE`); each preserved file's recomputed SHA-256 equals its manifest digest; the manifest's recomputed file hash equals the recorded `snapshot_hash`; and the capture's 3 recorded source digests (`genome_sha256`/`optimiser_sha256`/`init_sha256`) equal the manifest's digests. Stage 1's capture performs the same verification against in-tree files at capture time (`_establish_provenance()`, v44 F1 point 7), and Stage 2 **independently repeats** every check (point 8) — it does not trust Stage 1's claim. | §7.4, §7.5, §7.8, §12 (B1) |
| F2 | **Git re-verification was existence-only.** v43's `_reverify_git_commit` required only that the recorded commit still exists. A commit created *after* the implementation, with a clean tree, satisfies existence + clean tree and would pass Stage 2 — existence alone does not tie the commit to the recorded pre-change file state. | **Blob-level Git re-verification + commit-timing process gate.** `_reverify_git_commit(recorded_sha, recorded_digests)` checks: the recorded SHA-1 is full 40-hex; the commit still exists (`git cat-file -e`); and `git show <sha>:<path>` for each of the 3 `SNAPSHOT_FILES` yields a blob whose SHA-256 equals the capture's recorded digest — the capture's recorded digests must match the **committed file identities** (enforced at capture by `_establish_provenance()`, re-verified at Stage 2). **Commit timing is a process gate, not harness proof:** that the baseline commit predates the implementation rests on process discipline (commit first, implement second); a post-implementation commit with a clean tree satisfies checks 1–3 but does **not** thereby become a valid baseline, and no repository state alone proves historical commit timing without trusted external evidence — this plan does not claim the harness can. | §7.4, §7.5, §7.8 (process gate), §12 (B1) |
| F3 | **The `genome.py` hash was overclaimed as a detection mechanism.** v43's §12 B1 claimed Stage 2 "detects a post-change Stage 1 (mismatched `genome.py` hash)". But `genome.py` is **out of** the 4-file manifest: its byte-identity check is a **regression/scope guard** (an out-of-scope file must not be touched) and does **not** independently prove that Stage 1 ran pre-change — the in-scope files could have already changed while `genome.py` stayed identical. | **Detection claim corrected throughout.** §7.4, §7.5, §7.7, §7.8, and §12 B1 now state: pre-change identity comes **only** from the re-verified provenance evidence (the verified 3-file snapshot or the qualifying Git baseline); the detection of a post-change Stage 1 is that the capture's digests no longer equal the preserved pre-change evidence, **independent of `genome.py`**; and a **post-change** hash (`stage2_post_hashes.json`) is **never** claimed as establishing pre-change identity. | §7.4, §7.5, §7.7, §7.8, §12 (B1) |

> **Verification note.** F1 and F2 are **verification-strength** corrections: v43's policy
> (identity-based, independently re-verified provenance) is retained, and the mechanism now
> actually re-proves identity — against the preserved snapshot's structure and per-file digests
> (F1) and against the committed blobs (F2). F3 is a **claim** correction: no mechanism changes;
> the plan now states exactly what the `genome.py` check does (a regression/scope guard) and does
> not do (independent proof that Stage 1 ran pre-change). None of these change the four-file
> manifest, the three-file provenance snapshot, the architecture, the v43 F2 subprocess
> mechanism, the test totals (**28 fns / 35 cases** existing + **26 fns / 29 cases** new =
> **54 fns / 64 cases** — v46 adds test #26), B3's **UNRESOLVED** status, or B1 as the **sole pre-implementation
> blocker**. Stage 3's in-process population construction (§7.6) remains an explicit design
> decision, unchanged. The verdict remains **NOT READY FOR IMPLEMENTATION** until B1 is satisfied.

---

## 11b. v42 → v43 correction table (2 findings, retained for reference)

v43 is a **correct-the-architecture pass over the v42 plan**. The v42 policy sections (§5.3,
§7.3, §7.8, §12 B1) were internally correct, but the §7.4/§7.5 pseudocode still **contradicted
them**: Stage 1 and Stage 2 constructed `Config` and ran `Optimiser(cfg).run()` **in-process**,
while §5.3 required a fixed `PYTHONHASHSEED` set in a subprocess environment; and Stage 2's
provenance check stopped at *non-emptiness* of the recorded method fields, so a claimed
pre-change identity was never *re-proven* after the change. Two genuine findings result, which
v43 now fixes:

| # | v42 finding | v43 correction | Section |
|---|------------|----------------|---------|
| F1 | **Provenance was recorded and verified at capture, but never re-verified.** v42's Stage 2 checked that `provenance_method` was non-empty and that its backing fields (`git_commit`/`working_tree_clean`, `snapshot_hash`) were recorded non-empty — but a non-empty recorded field is a *record*, not a re-establishment of identity. If the preserved snapshot file was deleted, renamed, or mutated after capture (or the commit was pruned/rewritten), Stage 2 would still accept the claim. There was also no explicit statement that post-change hashes may *not* be claimed as establishing pre-change identity. | **Identity-based, independently re-verified provenance.** Stage 2 now *re-proves* the claim against what still exists: `"verified_snapshot"` requires the preserved manifest file (outside the tree) to still exist **and** its recomputed file hash to still equal the recorded `snapshot_hash` (`_reverify_snapshot`); `"git_commit"` requires the recorded commit to still exist in the repository (`_reverify_git_commit`). Non-emptiness alone is **not** re-verification. Stated explicitly in §7.5, §7.8, and §12 B1: a **post-change** hash (recorded in `stage2_post_hashes.json`) is provenance of the *new* state and is **never claimed as establishing pre-change identity**. | §7.4, §7.5, §7.8 (process gate), §12 (B1) |
| F2 | **Stage 1/2 pseudocode ran the optimiser in-process, contradicting §5.3/§7.3.** v42's §5.3 and §7.8 prose required a separate Python subprocess with `PYTHONHASHSEED="0"` fixed in the child's environment before process start, child self-report as the first action, and active rejection — but the §7.4 `stage1()` and §7.5 `stage2()` pseudocode imported `Config`/`Optimiser` and called `opt.run(progress=False)` **in the harness process**, where `PYTHONHASHSEED` has no effect (fixed at interpreter init) and an in-process run is indistinguishable from one whose hash seed was never fixed. | **Genuinely subprocess-based Stage 1/2 launches.** `main()` (optimiser.py:314–344) is CLI-complete and `if __name__ == "__main__":`-guarded, so `_optimiser_cli()` translates the shared §7.3 config into its **real** flags, and `_run_optimiser_subprocess()` launches `subprocess.run([sys.executable, "-c", boot, *flags], env={**os.environ, "PYTHONHASHSEED": "0"}, capture_output=True, text=True, check=True)` where the boot's **first action** is `print('PYTHONHASHSEED=' + os.environ.get(...), flush=True)`. The parent asserts the child-reported line equals `PYTHONHASHSEED=0` before the output may be captured (Stage 1) or compared (Stage 2). Stage 2 additionally **actively rejects** a Stage 1 capture whose `pythonhashseed` field is missing, malformed, or mismatched. In-process execution of Stage 1 or Stage 2 is a policy violation and the v43 harness never does it. `pythonhashseed` is now an explicit capture field. | §5.3, §7.4, §7.5, §7.8 (process gate), §13 (gate 11) |

> **Verification note.** F2 is a **code-level** correction — v42's §7.4/§7.5 pseudocode
> contradicted v42's own §5.3/§7.8 policy; v43 makes the pseudocode the mechanism. F1 is a
> **verification-strength** correction (two new helpers plus re-verification assertions) that
> closes the gap between "recorded" and "re-proven" and pins the post-change-hash prohibition.
> Neither changes the four-file manifest, the architecture, the `PYTHONHASHSEED` value, the
> `baseline_config()` shared config, the test totals (**28 fns / 35 cases** existing +
> **26 fns / 29 cases** new = **54 fns / 64 cases** — v46 adds test #26), B3's **UNRESOLVED** status, or B1 as the
> **sole pre-implementation blocker**. Stage 3's in-process population construction (§7.6)
> remains an explicit design decision, unchanged. The verdict remains **NOT READY FOR
> IMPLEMENTATION** until B1 is satisfied.

---

## 11c. v41 → v42 correction table (7 findings, retained for reference)

v42 is an **audit-and-correction pass over the v41 plan**. Re-verifying v41 against the actual
source contracts (`optimiser.py`, `genome.py`, `deck.py`, `deckgen.py`, `deckio.py`,
`test_optim.py`) confirmed that v41's **functional contracts** were correct — the
`InfeasibleDeckError` keyword-only `reason` constructor, the `PYTHONHASHSEED` policy, the
`ScriptedRng` contract, the 4-file manifest, and the `Card.full_name` identity. The audit then
found **seven genuine findings** in the v41 plan, which v42 now fixes:

| # | v41 finding | v42 correction | Section |
|---|------------|----------------|---------|
| F1 | **`reason` positional-prose residue + over-stated audit claim.** v41's §2.4 still described `reason` as passable positionally in two spots, and v41's verification note (now §11d) claimed all 13 raise sites were "already correct" without a per-site re-audit. | **All code examples use the `reason=` keyword**, and the raise-site count is reconciled to the **actual 13 sites** (all verified keyword-only against the pinned `__init__(self, message, *, reason="infeasible", **details)` constructor). | §2.4, §11 (verification note) |
| F2 | **`PYTHONHASHSEED` specified but neither enforced nor verified.** v41's §5.3 named a fixed seed but the harness neither set it in the subprocess environment, nor self-checked it at runtime, nor actively rejected a mismatch — the policy was documentation-only. | **Six-point enforce-and-verify structure:** the harness sets `env = {**os.environ, "PYTHONHASHSEED": HASHSEED}` on **both** Stage 1 and Stage 2 subprocess launches (the enforcement mechanism); the Stage 1 capture records a `"pythonhashseed"` field; the Stage 1 child prints `PYTHONHASHSEED=…` as its **first action** and the parent asserts stdout starts with `PYTHONHASHSEED=0` before recording; Stage 2 **actively rejects** (three sub-checks: field present, value matches, env dict carries the key). | §5.3, §6.2, §7.3, §7.4, §7.5, §13 (gate 11) |
| F3 | **Stage 1 provenance was a *recording*, not a *verification*.** v41's Stage 1 recorded `provenance_method` (and hashes) but never *established/verified* the pre-change identity, and Stage 2's rejection was a comparison, not an active method-specific check. | **Independently verifiable pre-change identity.** `_establish_provenance()` (defined in §7.4) *establishes* the method at capture time and *verifies* a `"verified_snapshot"` manifest's per-file hashes against the in-tree files; an empty result records `""`. Stage 2 **actively raises** on a missing/empty `provenance_method` **and** on a method whose backing fields are absent (`git_commit` without commit/clean-tree, `verified_snapshot` without `snapshot_hash`). | §7.4, §7.5, §7.8 (process gate) |
| F4 | **Stage 3 verified `Deck` objects directly.** v41's Stage 3 passed `opt.population` / `opt.hof` / `opt.initial` (in-memory `Deck` instances) straight into `_verify_constrained_collection()`, but the verifier operates on dict decks — `opt.population[i].main` (a dict) would work, yet `best_deck.json` is a dict and the helper's contract is dict-based, creating a type mismatch on the population/HOF/initial paths. | **`deck_to_dict()` conversion before verification.** Stage 3 now imports `deck_to_dict` from `ctcg.cards.deckio` and applies it to `opt.population`, `opt.hof`, and `opt.initial` before calling `_verify_constrained_collection()`; `best["best_deck"]` is already a dict (JSON on disk) and needs no conversion. | §7.6 |
| F5 | **Pre-repair repairability condition was wrong (pool size, not addable copies).** v41's `mutate_constrained`/`crossover_constrained` checked `len(pool)` before calling `repair()`, but `repair()` only adds a card while `_total(d, c) < 3` (genome.py:61) — so a deck already holding 3 copies of much of the pool *under-counts* as repairable. v41 also claimed B3 "resolved." | **Addable-copy pre-check + honest B3 status.** Both operators now count **addable copies** (pool cards with `_total(d, c) < 3`) as the operative repairability condition, superseding the `len(pool)` check. But **no in-scope absolute guarantee exists**: `repair()`'s refill is a bounded (5000-iteration) random draw (genome.py:57–62) and `genome.py` is out of the 4-file manifest, so **B3 is re-classified UNRESOLVED** (v41's "resolved" claim retracted). | §3.2, §3.4, §12 (B3), §13 (gate 8) |
| F6 | **Attempt-budget check consumed RNG state on exhaustion.** v41 placed the `attempts >= max_attempts` check *after* parent selection (`a = pick()`), so the final iteration consumed RNG state (`self.rng.sample`) for an attempt that is never performed. | **Budget check before parent selection.** The check now runs *before* `a = pick()`, so an exhausted budget consumes **no** RNG state — the stated maximum is never exceeded and the RNG stream is unaffected by the abort. | §3.3 |
| F7 | **Provenance snapshot conflated with the 4-file manifest.** v41's §12 B1 described the provenance snapshot as "a tarball of the **four manifest files** … `optimiser.py`, `__init__.py`, `test_optim.py`, `genome.py`" — conflating the pre-change snapshot with the scope manifest, and wrong on both (the manifest does not contain `genome.py`; it does contain `test_optim.py`/`baseline_harness.py`). | **Two concepts disambiguated.** (a) **Provenance snapshot (B1):** an independently preserved copy of the source files whose pre-change state matters for the Stage 1/2 comparison — `genome.py` (out-of-scope, hash must survive), plus `optimiser.py`/`__init__.py` — with a SHA-256 manifest stored outside the working tree, verified against in-tree files at capture. (b) **4-file implementation manifest (scope):** the files the implementation may modify — `optimiser.py`, `__init__.py`, `test_optim.py`, `baseline_harness.py`. Unrelated, except `optimiser.py`/`__init__.py` appear in both. | §7.8 (process gate), §12 (B1) |

> **Verification note.** Findings F1, F4, F5, F6 are **code-level** corrections to v41's
> pseudocode (F1 prose, F4 type-conversion, F5 repairability condition, F6 RNG-state
> accounting). F2, F3, F7 are **policy/structure** corrections (F2 enforcement+verification,
> F3 provenance verification, F7 manifest-vs-snapshot disambiguation). None of these change the
> four-file manifest, the architecture, or any sound v41 decision (bounded init/breeding,
> `Card.full_name` identity, `PYTHONHASHSEED` value, `ScriptedRng` contract, the 8
> `CheckpointIdentityError` call sites, the three-level determinism model, and B1 as the sole
> pre-implementation blocker). F5 re-classifies B3 as **UNRESOLVED** (honest retraction of
> v41's "resolved" claim) — this is the sole unresolved *design* item and does not block the
> B1 process gate. All 13 `InfeasibleDeckError` raise sites were re-audited (F1) and every
> `reason` reference is now keyword-only.

---

## 11d. v40 → v41 correction table (4 corrections, retained for reference)

v41 is an **audit-and-correction pass over the v40 plan**. Re-verifying v40 against the actual
source contracts (`optimiser.py`, `genome.py`, `deck.py`, `deckgen.py`, `test_optim.py`) confirmed
that v40 had already implemented the `InfeasibleDeckError` keyword-only `reason` contract, the
`PYTHONHASHSEED` policy, and most of the `ScriptedRng` boolean/counter corrections **correctly**.
The audit then found **four genuine defects** in the v40 plan, which v41 now fixes:

| # | v40 defect | v41 correction | Section |
|---|-----------|---------------|---------|
| 1 | **Constrained-branch child acceptance was inverted.** v40's `_breed()` appended a child when `validate_deck(kid, self.db)` was **non-empty** — i.e. when the child was *invalid* — and skipped legal children. This contradicted v40's own §3.3 Notes ("if the child is invalid, the loop retries"), §3.4 Layer 2 ("if invalid, the child is not added"), and the original unconstrained acceptance `key(kid) != key(a)` (optimiser.py:146). | **Accept only a legal, distinct child.** The constrained branch now appends only when `not validate_deck(kid, self.db)` (legal) **and** `key(kid) != key(a)` (distinct from parent A), matching the original acceptance. Invalid children are retried within the budget, exactly as the Notes describe. | §3.3 |
| 2 | **Attempt-budget off-by-one in the report.** v40 incremented `attempts` to `max_attempts + 1` before aborting and reported `attempts_used = max_attempts + 1` while the message said "failed after {max_attempts} attempts" — the message and `details` disagreed. | **Check the budget before incrementing.** The stated maximum is never exceeded, and `attempts_used` reports the **exact** number of attempts actually performed (`max_attempts`), consistently in both the message and `details`. | §3.3 |
| 3 | **`reason` described as a positional argument (3 prose spots).** The §2.4 intro, the §2.4 code comment, and the §2.4 note all claimed `reason` could be passed positionally ("the 2nd positional argument", "Passing `reason` positionally is therefore legal"). That contradicts the keyword-only constructor `__init__(self, message, *, reason="infeasible", **details)` pinned in §2.1. | **All three spots now state `reason` is keyword-only** (the `*` barrier forbids positional passing → `TypeError`). All call sites already pass `reason=` as a keyword (verified); only the explanatory prose was wrong. | §1, §2.4 |
| 4 | **Stale counts and version structure.** v40's §12 B4 still carried v39's stale "55 functions / 64 cases" total, §13's header was "(v39)", and the opening "confirmed data condition" referenced the old "37 test cases". | **Reconciled to the verified 53/64.** §12 B4 → **53 functions / 64 cases**; §13 header → "(v41)"; opening → **35 cases** (28 fns / 35 cases, one `@pytest.mark.parametrize` ×8). v42/v43/v44 restructured §11 so the current table moves to §11 and older ones shift (v39→v40 → §11e, v38→v39 → §11f). | §10.1, §10.3, §11–§11f, §12, §13 |

> **Verification note.** Defects 1–2 were genuine code-level defects in v40's §3.3 pseudocode
> (the code contradicted v40's own Notes and the original `_breed` acceptance). Defects 3–4 are
> prose/count/structure defects. None of these change the four-file manifest, the architecture, or
> any sound v40 decision (bounded init/breeding, `Card.full_name` identity, `PYTHONHASHSEED`
> policy, `ScriptedRng` counter split, the 8 reconciled `CheckpointIdentityError` call sites, the
> three-level determinism model (Levels A/B claimed, C not), and B1 as the sole blocker). All 13
> `InfeasibleDeckError` raise sites in the plan's code examples were re-audited against the pinned
> keyword-only constructor and are already correct (each passes `reason=` as a keyword; none relies
> on positional passing).

---

## 11e. v39 → v40 correction table (5 corrections, retained for reference)

| # | v39 defect | v40 correction | Section |
|---|-----------|---------------|---------|
| 1 | Test count arithmetic: v39 claimed "27 functions / 29 cases" new and "55 functions / 64 cases" total. The §10.2 table actually has **25** function entries (not 27). The v39 figure was an arithmetic error (double-count or mis-enumeration). | **Corrected test counts.** New: **25 functions / 29 cases** (22 single-case + 1 parametrised ×2 + 8 checkpoint functions with 11 cases − 6 duplicate entries = 25 functions). Total: **53 functions / 64 cases** (existing 28/35 + new 25/29). The §10.2 table is the authoritative source. | §10.2, §10.3 |
| 2 | Constrained `repair()` assertion contract: v39's `_breed()` dispatch had no bounded retry loop and no typed rejection for infeasible children. `AssertionError` from `repair()` was treated as a "residual risk" (B3) but was also listed as a gate requirement (gate 8: "No `AssertionError` from `repair()` in any test") — an inconsistent gate. | **Constrained `repair()` assertion contract (3 layers).** (1) Pre-`repair()` legality check in `mutate_constrained`/`crossover_constrained`: legend count, main-deck size vs. pool, max copies — if not repairable, raise `InfeasibleDeckError(reason="pool_insufficient")` **before** calling `repair()`. (2) Post-`repair()` validation in `_breed()`: `validate_deck(kid, self.db)` — if invalid, retry within a finite attempt budget (`offspring * 3`). (3) Typed exhaustion: budget exhausted → `InfeasibleDeckError(reason="breeding_exhausted")`. `AssertionError` from constrained operators is **re-raised as-is** (unhandled defect, not silent infeasibility). No invalid child is ever added to population/HOF/champion/checkpoint. **Honesty note:** if `genome.py` cannot be modified (out of scope), `repair()` remains assert-based; the `_breed()` wrapper provides the bounded fallback at the caller level. | §2.1, §3.2, §3.3, §3.4 (new), §12 (B3 updated), §13 (gate 8 updated) |
| 3 | `PYTHONHASHSEED` policy: v39 did not specify a fixed hash seed for Stage 1/2 subprocess launches. Python's default hash randomization (`PYTHONHASHSEED="random"`) is a cross-process variation source that can affect any code path iterating an unordered collection. | **Explicit `PYTHONHASHSEED` policy.** Fixed value (`"0"`) defined in the harness. Set in the subprocess `env` dict **before** process start (setting inside the running process is ineffective). Recorded in the Stage 1 capture as `"pythonhashseed"`. Part of the Stage 1/2 configuration identity: Stage 2 verifies the recorded value matches the current `HASHSEED` constant; mismatch → clear failure. Applied by the harness to **both** launched processes. Controls one cross-process variation source; does not guarantee full optimiser determinism (Level C still not claimed). | §5.3 (new), §6.2, §7.3, §7.4, §7.5, §7.6, §10.2#5/#6, §13 (new gate 11) |
| 4 | `ScriptedRng` validation defects: (a) `randint()`, `randrange()`, and `choices()` did not reject boolean arguments (`bool` is a subclass of `int`; `True`/`False` would pass `isinstance(v, int)` validation and corrupt the RNG contract). (b) `_next()` used a single `_calls` counter for both attempted and consumed values, making the exhaustion message ambiguous (was it the number of successful pops or the number of invocations?). | **Boolean rejection + unambiguous exhaustion accounting.** (a) `randint(a, b)`: `isinstance(a, bool) or isinstance(b, bool)` → `TypeError` (before queue check). `randrange(n)`: `isinstance(n, bool)` → `TypeError`. `choices(pop, k)`: `isinstance(k, bool)` → `TypeError`. Weighted `choices()` still raises `ScriptedRngUnsupportedMethodError` **before** the exhaustion check. (b) `_next()` now maintains **separate counters**: `_calls[method]` (attempted invocations) and `_consumed[method]` (successful pops). The exhaustion error message reports `_calls[method]` (attempted), which equals `_consumed[method] + 1` at the moment of failure. This makes the accounting unambiguous. | §1.11, §9.1, §9.2, §9.3, §10.2#23 |
| 5 | B1 gate language: v39's §12/§13 described B1 as a "process discipline requirement" and "cannot be resolved by code within the 4-file manifest." This was correct but understated: B1 is the **sole actual pre-implementation blocker** — no implementation work should begin until the user independently establishes a verified pre-change identity. | **Strengthened B1 language.** B1 is the **sole actual pre-implementation blocker**. Implementation must **not begin** until the user independently preserves a verified snapshot (SHA-256 manifest of the 4 manifest files, stored outside the working tree) **or** establishes an independently verifiable Git commit + clean tree. This is **not** resolved by harness code, post-implementation hashes, or a post-change Stage 1 capture. Stage 1 must identify the exact pre-change snapshot; Stage 2 verifies identity + config/source parity. The verdict is **NOT READY FOR IMPLEMENTATION** until B1 is satisfied. | §12 (B1 updated), §13 (B1 gate strengthened) |

---

## 11f. v38 → v39 correction table (7 corrections, retained for reference)

| # | v38 defect | v39 correction | Section |
|---|-----------|---------------|---------|
| 1 | Stage 1 provenance relied on recording hashes + Git commit, but the workspace is **not a Git repo** — no independent, externally verifiable pre-change identity is established. Recording hashes is a *detection* mechanism, not a *prevention* mechanism. | **Independently verifiable Stage 1 provenance without assuming a Git repo.** The `provenance_method` field explicitly records one of: `"git_commit"` (Git commit + clean tree), `"verified_snapshot"` (independently preserved verified source snapshot, e.g. a tarball with SHA-256 manifest stored outside the working tree), or `""` (neither — Stage 2 rejects). Stage 2 verifies `provenance_method` is non-empty. The prevention is the process gate (B1), not the hash recording. | §7.3, §7.4, §7.5, §7.8 |
| 2 | Test count: v38 listed "18 functions / 20 cases" new, "46 / 55" total. This was an undercount — it missed the cross-process determinism tests, Stage 3 negative tests, and ScriptedRng unsupported-method tests. | **Corrected test counts.** New: **27 functions / 29 cases** (17 single-case + 2 parametrised ×2 + 8 checkpoint functions with 11 cases). Total: **55 functions / 64 cases** (existing 28/35 + new 27/29). Existing 28/35 confirmed by `pytest --collect-only -q` (B4 resolved). | §10.1, §10.2, §10.3 |
| 3 | Cross-process determinism test (`test_crossover_constrained_deterministic_across_processes`) was described as running "in a subprocess with a tempfile script" — ambiguous about whether it is a *genuinely separate* Python process. Only crossover was tested, not mutation. | **Real cross-process determinism tests using genuinely separate Python processes.** Both `mutate_constrained` and `crossover_constrained` are tested. Each test uses `subprocess.run([sys.executable, "-c", script])` to run the operator in a separate Python process. The child receives a JSON-serialisable payload (DB path, input decks, seed, RNG setup), invokes the operator, and prints the stable deck key to stdout. The parent compares stdout byte-for-byte. Non-zero exit, malformed output, or timeout fail the test. | §6.2, §10.2#5, #6 |
| 4 | Stage 1/2 configuration identity was not explicitly checked — the two stages could run with different Config parameters, invalidating the comparison. | **Stage 1/2 configuration identity check with a shared config definition.** `baseline_config()` returns a single dict of 13 fields (`seed`, `population`, `offspring`, `generations`, `format`, `agent`, `gauntlet`, `matches`, `holdout`, `holdout_matches`, `holdout_interval`, `HOF_size`, `workers`). Stage 1 records it in the capture. Stage 2 calls `assert_config_identity()` before running; a mismatch is a configuration-identity failure and the Stage 2 run does not proceed. | §7.3 (new), §7.4, §7.5, §7.6 |
| 5 | Stage 3 verifier used `except Exception` (broad catch) — swallowing unexpected errors (e.g., `AttributeError`) as "deck failures" instead of propagating them as harness bugs. No explicit negative tests. | **Strengthened Stage 3 verifier with explicit negative tests and narrowed exception handling.** The `except` clause catches only `(ValueError, KeyError)` (the expected validation/conversion exceptions). Unexpected errors propagate. Six explicit negative tests (N1–N6) cover: invalid deck in population/HOF/initial, structurally-legal deck missing mandatory Legend, fully compliant collection (positive), and unexpected-error propagation. | §7.6, §10.2#10–#14 |
| 6 | `ScriptedRng` defects: `sample()` used `id()`-based dedup (unreliable for interned objects); `shuffle()` raised `ScriptedRngExhaustedError` (semantically wrong); `choices()` raised `ValueError` for weights (should be a distinct unsupported-method error). | **Corrected `ScriptedRng`.** `sample()` validates by **value equality** (`set(v)`, with O(k²) fallback for unhashable elements), not `id()`. `shuffle()` raises **`ScriptedRngUnsupportedMethodError`** (new exception class). `choices()` raises **`ScriptedRngUnsupportedMethodError`** when `weights is not None` (checked before queue exhaustion), distinct from `ScriptedRngExhaustedError`. Two new tests (#24, #25) verify the unsupported-method errors. | §9, §10.2#24, #25 |
| 7 | `CheckpointIdentityError` had an implicit constructor (keyword args `requested`, `saved`, `msg`); call sites in `_load()` and `_verify_checkpoint_deck()` used this signature inconsistently. | **Explicit `CheckpointIdentityError` constructor + call-site reconciliation.** Constructor: `__init__(self, message: str, *, reason: str = "identity_mismatch", **details)`. Stores `message` (as `args[0]`), `reason`, and `details` as instance attributes. All 8 rejection call sites (3 in `_load()`, 5 in `_verify_checkpoint_deck()`) reconciled to this single signature, each with a distinct `reason` and structured `details`. §8.8 call-site table added. Tests assert on `e.reason` and `e.details`, not the old `e.requested`/`e.saved`. | §2.1, §8.2, §8.3, §8.8 (new) |

---

## 11g. v44 → v45 correction table (1 finding)

v45 is a **count-reconciliation pass over the v44 plan**. It resolves the last open test-count
discrepancy — the checkpoint case count (10 vs 11) and the stale 29/64 case totals that followed
from it — by case-level reconciliation of the §8.7 checkpoint spec against the §10.2 itemization
and the §11e historical derivation.

| # | v44 defect | v45 correction | Section |
|---|-----------|---------------|---------|
| 1 | **Checkpoint case count: 11 vs 10.** The v39/v40 derivation (retained verbatim in §11e, row 1) carried the checkpoint suite as **11 cases** ("8 checkpoint functions with 11 cases"), and v40/v41 re-confirmed the case total as **64** (29 new + 35 existing). But the normative spec, §8.7, states "**Test breakdown (8 functions, 10 cases)** — one function parametrised ×3 (the three distinct mismatch directions); the other seven single-case", and the §10.2 table (rows 15–22) itemizes exactly **10** checkpoint cases. No other section of the plan specifies an 11th checkpoint case. The "11" is a historical count error (the parametrised ×3 function was counted as 4), not a missing requirement. | **Corrected case totals.** New: **25 functions / 28 cases** (16 single-case + 1 parametrised ×2 + 8 checkpoint functions / 10 cases = 16 + 2 + 10 = 28). Total: **53 functions / 63 cases** (existing 28/35 + new 25/28). The §8.7 spec is the authoritative per-case breakdown; the §11e "11 cases" figure is retained verbatim as the frozen historical record of the v39/v40 derivation error. | §10.2, §10.3, §11g, §12, §13 |

v45 appends this table as **§11g** (rather than renumbering the existing §11–§11f sequence) so that
the frozen historical cross-references (the "now §11d" pointer, the §11d row-4 reference to "§11e /
§11f") remain verbatim and correct. All canonical count sites (title block, §10.2, §10.3, the §11
and §11b invariance notes, §12 B4, §13 gates) now state **28 new cases / 63 total**.

---

## 11h. v45 → v46 correction table (2 findings)

v46 is an **audit-and-correction pass over the v45 plan**. It resolves one genuine defect — the
pre-`repair()` refill-capacity check in both constrained operators (v42 F5, retained in v45),
which measured required refill capacity and addable copies on the child's **pre-removal** deck
state even though `repair()` removes cards before it refills — and, in correcting it, removes one
related false positive (the over-`MAX_COPIES` pre-check raise). Everything else in the v45 plan is
retained, including the frozen §11d–§11g tables and the v45 count reconciliation.

| # | v45 defect | v46 correction | Section |
|---|-----------|---------------|---------|
| 1 | **Pre-removal capacity measurement (both operators).** v42 F5's addable-copy pre-check (retained in v45) computed the required refill and the addable copies on the child's **pre-removal** deck state. `repair()` removes before it refills: it deletes out-of-pool cards (genome.py:41–44), trims over-3 totals main-zone-first (genome.py:45–49), and then refills to `min(size, MAIN_MAX, target)` per zone (genome.py:50–56, 57–62). Measured on the pre-removal state, `addable` can count copies that `repair()` is about to delete, and `required` omits the deletions that create (or grow) the deficit — the check can be wrong in both directions. | **Post-removal capacity model.** The pre-check now models `repair()`'s removals into `main_after`/`side_after`, computes `required = max(0, target − min(S0, MAIN_MAX, target))` per zone (MAIN_MAX/target trims folded into the bound, genome.py:50–56) and `addable = Σ (MAX_COPIES − post_total)` over legal-pool cards whose post-removal `_total < MAX_COPIES` (the exact refill gate, genome.py:61), and raises `InfeasibleDeckError(reason="pool_insufficient")` with details `required_copies, addable_copies, pool_size, main_after, side_after, main_target, side_target` **before** calling `repair()` when `addable < required`. Crossover targets = parent-a zone sizes; mutation targets = the parent's zone sizes. One new test (§10.2 #26) pins the corrected check; totals become **26 functions / 29 cases** new and **54 functions / 64 cases** total. | §3.2, §3.4, §4.2, §10.2, §10.3, §12 B3, §13 |
| 2 | **Over-`MAX_COPIES` pre-check false positive.** v45's pre-check raised `InfeasibleDeckError` when any card's main+sideboard total exceeded `MAX_COPIES` (3) **before** `repair()` was called — but `repair()` trims over-3 totals **deterministically** (genome.py:45–49), so such a state is repairable and the raise rejected a legitimate child as infeasible. | **Over-3 raise removed.** An over-`MAX_COPIES` total is **not** a pre-check failure in v46: the deterministic trim makes it repairable, and the post-removal model (row 1) measures capacity *after* that trim. The only pre-`repair()` raise is the corrected capacity shortfall (`reason="pool_insufficient"`). Three failure modes are now distinguished: (1) predictable capacity shortfall — typed pre-check; (2) bounded 5000-iteration random refill exhaustion (genome.py:57–62) — documented B3 residual; (3) unexpected `AssertionError` (genome.py:63) — re-raised as-is, never blanket-converted. | §3.2, §3.4, §4.2, §12 B3, §13 (gate 8) |

> **Invariance note.** The §11d/§11e/§11f/§11g rows are retained **byte-identical**; the §11g
> totals (25/28 new, 53/63 total) are the frozen v45 historical counts and remain so. The 4-file
> manifest, `genome.py` (unmodified), the B1 process gate, the `ScriptedRng` contract, the Stage
> 1/2/3 harness, the `CheckpointIdentityError` constructor, and the Level A/B (not C) determinism
> scope are all unchanged. **B1 remains the sole pre-implementation blocker; B3 remains
> UNRESOLVED, with its residual narrowed** — the predictable capacity-shortfall subset is now
> typed; the bounded random refill and the operator-defect `AssertionError` remain documented
> residuals. The verdict remains **NOT READY FOR IMPLEMENTATION** (§13).

---

## 11i. v46 → v47 correction table (3 findings)

v47 is an **audit-and-correction pass over the v46 plan**. It makes three targeted corrections:
it verifies that the existing test #26 genuinely covers both constrained operators (no count
change); it closes the `ScriptedRng` argument-validation gaps and clarifies the testing scope
of `choices()`/`randrange()`; and it adds the missing `out_dir` location requirement for
Stages 1/2/3 so that generated capture files cannot fail the clean-tree check. Everything
else in the v46 plan is retained, including the frozen §11d–§11h tables and the v46 count
reconciliation.

| # | v46 gap | v47 correction | Section |
|---|---------|---------------|---------|
| 1 | **Test #26 dual-operator coverage not explicitly verified.** The §10.2 row for test #26 (`test_pre_repair_capacity_check_uses_post_removal_state`) names both `mutate_constrained` and `crossover_constrained`, and the §3.2/§4.2 pseudocode is structurally identical, but the plan never *verified* that the single test genuinely pins both operators' capacity checks against the post-removal model. | **Verified; no change needed.** The §10.2 row explicitly names both operators. The §3.2 pseudocode (L658–733) and the §4.2 pseudocode (L1027–1102) contain structurally identical capacity-check blocks (same `required`/`addable` computation, same `InfeasibleDeckError(reason="pool_insufficient")` raise, same detail fields). A single test that exercises the shared capacity-check logic through both operators is adequate. The test count is unchanged at **26 new functions / 29 new cases** and **54 functions / 64 cases total**. | §10.2 (row 26), §3.2, §4.2 |
| 2 | **`ScriptedRng` argument-validation gaps.** `sample(seq, k)` did not validate `k` before consuming a scripted value (no type check, no range check); `choices(pop, k)` validated `k` type (bool rejection) but not range (`k < 0` or `k > len(pop)`); `randint(a, b)` did not check `a <= b`; `randrange(n)` did not check `n > 0`; `choice(seq)` did not reject an empty `seq`. Additionally, the plan did not clarify whether `choices()`/`randrange()` are tested independently or via the same double as the constrained-path tests. | **Argument validation added.** `sample()` now validates `k` is `int` (not `bool`), non-negative, and `<= len(seq)`; `choices()` gains the same `k` range checks (non-negative, `<= len(pop)`); `randint()` validates `a <= b`; `randrange()` validates `n > 0`; `choice()` rejects empty `seq`. All checks raise `TypeError` or `ValueError` **before** any scripted value is consumed. **Testing-scope clarification added** (§9.2): `choices()`/`randrange()` are required only because the existing *unconstrained* `mutate()`/`crossover()` (genome.py) use them; the constrained paths never call them; the `ScriptedRng` double is a single shared test double used by both constrained and (potentially) unconstrained path tests; the new constrained-path test suite does **not** independently exercise `choices()`/`randrange()`. | §9.1 (pseudocode), §9.2 (table + scope clarification), §9.3 |
| 3 | **Stage 1/2/3 `out_dir` location unconstrained.** The `stage1()`, `stage2()`, and `stage3()` functions accepted any `out_dir` path. If `out_dir` is inside the repository and not git-ignored, the generated output files (best_deck.json, report.md, etc.) appear as untracked entries in `git status --porcelain`, causing the clean-tree check (`_git_clean()`) to fail. No explicit requirement existed to keep `out_dir` outside the repo or in a git-ignored directory. | **`out_dir` location requirement added.** §7.2 now states the requirement explicitly: `out_dir` must be **outside the repository** or in a **git-ignored directory**. A new `_validate_out_dir_location()` helper (§7.4) checks (a) whether `out_dir` resolves outside the repo root, or (b) whether it is covered by `.gitignore`/`.git/info/exclude` (via `git check-ignore -q`). The helper is called at entry to `stage1()`, `stage2()`, and `stage3()`. This does **not** weaken the clean-tree gate — it ensures the gate's precondition (no untracked files) is achievable. | §7.2, §7.4 (helper), `stage1()`/`stage2()`/`stage3()` |

> **Invariance note.** The §11d/§11e/§11f/§11g/§11h rows are retained **byte-identical**; the
> §11h totals (26/29 new, 54/64 total) remain the current v46/v47 counts. The 4-file manifest,
> `genome.py` (unmodified), the B1 process gate, the Stage 1/2/3 harness design, the
> `CheckpointIdentityError` constructor, and the Level A/B (not C) determinism scope are all
> unchanged. **B1 remains the sole pre-implementation blocker; B3 remains UNRESOLVED** with its
> bounded 5,000-iteration refill residual. The test totals are unchanged at **26 new functions
> / 29 new cases** and **54 functions / 64 cases total**. The verdict remains **NOT READY FOR
> IMPLEMENTATION** (§13).

---

## 11j. v47 → v48 correction table (6 findings)

v48 is an **audit-and-correction pass over the v47 plan**. It makes six targeted corrections
(F1–F6): it corrects the pre-`repair()` capacity check to model every `repair()` removal in
exact order (F1); it makes the Stage 2 `working_tree_clean` gate strict-Boolean (F2); it
corrects the content-identity/creation-time claim so that B1 stands as the mandatory process
gate and sole hard pre-implementation blocker (F3); it supplies the full `ScriptedRng`
argument-validation table with the corrected `choices()` bounds (F4); it rewrites the test #26
row to pin both operators' rejection paths (F5); and it completes the `out_dir` location
contract with the provenance-snapshot exclusion (F6). Everything else in the v47 plan is
retained, including the frozen §11d–§11i tables and the count reconciliation.

| # | v47 gap | v48 correction | Section |
|---|---------|---------------|---------|
| 1 | **Pre-`repair()` capacity check under-modeled `repair()`'s removals (v47 defect, carried from v46).** v47's post-removal model accounted for out-of-pool deletion and over-3 trim but folded the `MAIN_MAX`/target trims into the `required` bound without counting the copies those trims free for the refill. A child whose main/sideboard trims free exactly enough copies to satisfy the refill target was **rejected when `addable = 0`** — a repairable child was called infeasible (worked example: 19 cards × 3 = 57 copies, `s0 = 53/4`, targets `50/7`; the trims free 3 = required 3). | **Full removal-order model (v48 (F1)).** The pre-check now models **every** `repair()` removal in exact order (genome.py:41–56): (a) out-of-pool deletion from both zones (L41–44); (b) over-3 trim, main zone first then sideboard (L45–49); (c) main trimmed to `MAIN_MAX` (50) then to `main_target`, sideboard trimmed to `side_target` (L52–56). With `s_main_final = min(s0_main, MAIN_MAX, main_target)`, `s_side_final = min(s0_side, side_target)`, and `freed_by_trim = (s0_main − s_main_final) + (s0_side − s_side_final)` **added to `addable`** before the shortfall test, the worked example now **ACCEPTs** (freed 3 = required 3) and the check must not reject a repairable child; the counterexample (3 cards × 3 = 9 copies, `s0 = 9/0`, required 48, addable 0, freed 0) still **REJECTs** with `InfeasibleDeckError(reason="pool_insufficient")` and the detail fields including `freed_by_trim` — no over-rejection, no under-rejection. | §3.2 (v48 (F1) pre-check + worked example/counterexample), §4.2 (v48 (F1) pre-check), §3.4 (`repair()` assertion contract) |
| 2 | **Stage 2 `working_tree_clean` accepted by truthiness (v47 defect).** The backing-field check used a truthiness test, which accepts `1` (a non-Boolean truthy value) and **any non-empty string** — including `"false"`, the string that means "NOT clean". A Stage 1 capture recording `"working_tree_clean": "false"` or `1` would pass the check. | **Strict-Boolean gate (v48 (F2)).** Stage 2 now accepts `working_tree_clean` **only** via `prov1.get("working_tree_clean") is True`; missing, `None`, `False`, `1`, `"true"`, `"false"`, and any other non-Boolean value are **actively rejected** with a clear message identifying the offending value. `git_commit` and `snapshot_hash` keep their non-empty checks (they are strings). | §7.5 Stage 2 (v48 (F2) code comment), §7.8 (v48 (F2) bullet) |
| 3 | **Categorical "cannot pass" claim overstated (v47 defect).** v47 stated that a Stage 1 capture made with post-change code cannot pass Stage 2. That is not what the checks prove: `_reverify_git_commit`/`_reverify_snapshot` and the `genome.py` scope guard all establish **content identity and integrity** (recorded digests still equal the evidence's digests), which says nothing about **when** the evidence was created — a snapshot taken *after* implementation whose files match the captured state would pass every re-verification check. | **Claim corrected; B1 is the process gate (v48 (F3)).** §7.7 now states that content-identity verification does **not** prove evidence creation time, that the pre-implementation preservation gate **B1** is the mandatory process control, and no categorical "cannot pass" claim is made. **B1 is the sole hard pre-implementation blocker** (§12, §13); B2/B4 remain resolved; the §12 B3 audit text is unchanged (B3 UNRESOLVED). | §7.7 (v48 (F3) correction), §7 intro point 4 (v48 F3), §7.5 code comment (v48 (F3)) |
| 4 | **`choices()` argument bound wrong; validation table incomplete (v47 defect).** v47 added a `k <= len(pop)` bound to `choices()` — incorrect, because `random.choices()` samples **with replacement**, so any `k >= 0` is legal. v47 also did not supply one complete validation table for all five methods, did not state the no-consumption / no-queue-advance failure semantics, did not document the weighted-`choices()` unsupported-method contract, and cited no call sites for the coverage claims. | **Full five-method table, bounds corrected (v48 (F4)).** §9.2 now gives the complete table: `sample(seq, k)` — `k` int-not-bool, `0 <= k <= len(seq)`; `choices(pop, k)` — `k` int-not-bool, **`k >= 0` only** (the erroneous v47 `k <= len(pop)` bound is removed); `randint(a, b)` — both bounds int-not-bool, `a <= b`; `randrange(n)` — `n` int-not-bool, `n > 0`; `choice(seq)` — non-empty. All arguments are validated **before** any scripted value is consumed; failures raise `TypeError` (wrong type) or `ValueError` (out of range / empty) and consume **neither** a scripted value **nor** a queue/counter advance; queues are per-method; exhaustion remains fail-loud (`ScriptedRngExhaustedError`) with **no fallback**; weighted `choices()` remains rejected with `ScriptedRngUnsupportedMethodError`; coverage claims now cite the exact call sites (genome.py:80 `rng.choices(weights=...)`, genome.py:106 `rng.randrange(3)`, and the §3.2/§4.2 constrained pseudocode). | §9.1 (v48 (F4) pseudocode), §9.2 (v48 (F4) table), §9.3 (v48 (F4) bullet) |
| 5 | **Test #26 dual-operator rejection path not pinned (v47 gap).** v47 §11i finding #1 concluded "pseudocode identity ⇒ one test adequate". Pseudocode identity is **not** proof that the single test exercises both operators' **pre-check rejection path**, and the §10.2 row did not state that it does. | **Row rewritten to pin both operators (v48 (F5)).** The §10.2 row now requires test #26 to construct a post-removal **shortfall** state and assert, **for both** `mutate_constrained` (§3.2) and `crossover_constrained` (§4.2): `InfeasibleDeckError` with `reason="pool_insufficient"`, the detail fields **including `freed_by_trim`**, and that `repair()` is **not** called. The frozen v47 §11i finding #1 "pseudocode identity ⇒ one test adequate" claim is **superseded** by this explicit dual-operator rejection-path assertion — pseudocode match alone is **not** proof. Counts unchanged: **26 new functions / 29 new cases**, **54/64 total**. | §10.2 (row 26, v48 F5), §3.2, §4.2, §3.4 |
| 6 | **`out_dir` contract incomplete (v47 gap).** The v47 (F3) helper passed a non-repo workspace unconditionally (no Git → early `return`) and never excluded the **provenance snapshot directory** — so in this Git-less workspace, `out_dir` could be pointed at the preserved pre-change evidence and stage outputs written **into** it. The documented behavior was also incomplete: absolute/relative, symlinked, non-existent, and Git-failure semantics were not specified, and "Git failure" was not distinguished from "not ignored". | **Contract completed (v48 (F6)).** §7.2/§7.4 now document the full behavior: absolute/relative via `resolve()`, symlink resolution (judged by resolved target), non-existent accepted / existing non-empty handled by the stage's refuse-to-overwrite guard, outside-repo accepted, inside-repo requires **proven** ignore, **Git failure ≠ proof of ignore** (fail-closed), Git-unavailable is an inference from the gate's absence. The helper now **rejects** an `out_dir` inside the `_snapshot_root()` snapshot directory (unconditionally, even without Git — the new genuine defect). Both guards run at stage entry, **before any output write** (the existing non-empty guards are retained, not replaced). **Tests:** only for genuine uncovered defects demonstrable under the 4-file manifest — none added; counts unchanged at **26/29 new**, **54/64 total**. | §7.2 (v48 (F6) prose), §7.4 (v48 (F6) helper), `stage1()`/`stage2()`/`stage3()` call sites (v48 (F6) comments) |

> **Invariance note.** The §11d–§11i rows are retained **byte-identical** — including the §11i
> "would pass" wording and the §11i finding #1 "pseudocode identity" claim, which v48 (F5)
> **supersedes without altering the frozen text** — and the §12 B3 audit text is unchanged. The
> 4-file manifest, `genome.py` (unmodified), the B1 process gate, the Stage 1/2/3 harness
> design, the `CheckpointIdentityError` constructor, and the Level A/B (not C) determinism scope
> are all unchanged. **B1 remains the sole hard pre-implementation blocker; B3 remains
> UNRESOLVED.** The test totals are unchanged at **26 new functions / 29 new cases** and
> **54 functions / 64 cases total**. The verdict remains **NOT READY FOR IMPLEMENTATION** (§13).

---

## 11k. v48 → v49 correction table (5 findings)

v49 is a **targeted correction pass over the v48 plan**. It makes five corrections (F1, F5, F6,
B3/gate-8 reconciliation, and the historical-precedence statement): it corrects the v48 (F1)
`addable += freed_by_trim` merge so that `addable` and `freed_by_trim` remain **two separate
named states** checked as `addable + freed_by_trim >= required` (F1); it rewrites test #26 as
**one function with 4 parametrized cases** (2 operators × A/B) and reconciles the totals to
**26 new functions / 32 new cases**, **54 / 67 total** (F5); it refines the `out_dir` Git
availability split to **3 cases** (no repo/Git-unavailable → accept; in-repo `check-ignore` rc 0
→ accept; in-repo Git failure or `check-ignore` failure → **reject, fail-closed**) and removes
all fail-open passages (F6); it reconciles §12 B3, the verdict B3 tail, and gate 8 to the v49
separate-states model (B3/gate-8); and it adds the historical-precedence statement (precedence).
Everything else in the v48 plan is retained, including the frozen §11–§11j tables.

| # | v48 gap | v49 correction | Section |
|---|---------|---------------|---------|
| 1 | **v48 (F1) merged `addable` and `freed_by_trim` (v48 defect).** v48 (F1) computed `freed_by_trim` and then did `addable += freed_by_trim` before the shortfall test, collapsing the two states into one. The check and the error detail lost the distinction between *pool copies the refill gate can still add* (genome.py:61) and *copies freed by the MAIN_MAX/target trims* (genome.py:52–56). | **Separate named states (v49 (F1)).** The `addable += freed_by_trim` line is **removed**; `addable` and `freed_by_trim` remain **two separate named states**, and the check is `addable + freed_by_trim >= required` (rejection when `addable + freed_by_trim < required`). The §3.2 message keeps the "plus {freed_by_trim} freed by the MAIN_MAX/target trims" wording and the §4.2 message keeps the "after crossover" suffix. The error detail dict keeps `addable_copies` and `freed_by_trim` as **separate fields**. Worked example (v49): `addable = 0`, `freed_by_trim = 3`, `required = 3` → `0 + 3 >= 3` → **ACCEPTED**; counterexample: `addable = 0`, `freed_by_trim = 0`, `required = 48` → `0 + 0 < 48` → **REJECTED** with `InfeasibleDeckError(reason="pool_insufficient")`. | §3.2 (v49 (F1) check + msg + worked example), §4.2 (v49 (F1) check + msg), §3.4 |
| 2 | **Test #26 counted as 1 case (v48 defect).** v48 (F5) rewrote the row to pin both operators' rejection paths but still counted test #26 as **1 case** (26 fns / 29 cases new; 54/64 total). With the explicit A/B parametrization, the count understates the cases. | **4 parametrized cases (v49 (F5)).** Test #26 is **one function with 4 parametrized cases** (2 operators × Case A rejection / Case B acceptance), adding **3 cases** (1 → 4). Totals reconciled: **26 new functions / 32 new cases**, **54 functions / 67 cases** total. The §10.2 row, the §10.3 table, the case-count paragraph, the header counts, the §12 B4 text, and the verdict B4 item all updated. | §10.2 (row 26, v49 F5), §10.3, header (L110-111), §12 B4, verdict |
| 3 | **Git availability split was 2 cases; fail-open passages remained (v48 defect).** v48 (F6) split the `out_dir` Git gate into two cases (in-repo vs. not-in-repo) and carried a "Git-unavailable → accept" inference, leaving fail-open passages in the spec. | **3-case split, all fail-closed (v49 (F6)).** The split is now **3 cases**: (1) no repository / Git unavailable → **accept** (the provenance-snapshot exclusion still applies unconditionally); (2) in repository + `git check-ignore` rc 0 → **accept**; (3) in repository + Git failure **or** `check-ignore` failure → **reject, fail-closed**. All fail-open passages are removed. The snapshot-exclusion bullet and the before-any-output-write placement are retained from v48. Pseudocode tags: "case 1 of 3" (accept), "case 2 of 3" (accept), "case 3, fail-closed" (reject). | §7.2 (v49 (F6) prose), §7.4 (v49 (F6) helper + pseudocode), spec count line |
| 4 | **§12 B3, verdict B3 tail, and gate 8 still described the v48 merged-addable model (v48 defect).** The §12 B3 Layer-1 prose, the B3 lead paragraph, the verdict B3 tail, and gate 8 all referenced the v48 (F1) `addable += freed_by_trim` merge and the `addable < required` check. | **Reconciled to the v49 separate-states model (B3/gate-8).** §12 B3 Layer 1, the B3 lead paragraph, the verdict B3 tail, and gate 8 now describe the v49 (F1) model: `addable` and `freed_by_trim` kept as **two separate named states** (v48's merge removed), check `addable + freed_by_trim >= required` (rejection when `addable + freed_by_trim < required`), error detail with `addable_copies` and `freed_by_trim` as **separate fields**. B3 remains **UNRESOLVED** (residual design item, not a pre-implementation blocker); B1 remains the **sole hard pre-implementation blocker**; the verdict remains **NOT READY FOR IMPLEMENTATION**. | §12 B3 (Layer 1 + Why B3 is UNRESOLVED), B3 lead, verdict B3 tail, gate 8 |
| 5 | **No historical-precedence statement (v48 gap).** The plan carried superseded claims from earlier versions (v39–v48) without a single statement that the latest contracts prevail and superseded claims are not implementation instructions. | **Precedence statement added (precedence).** A statement is added to this section: **superseded claims from earlier versions are not implementation instructions; the latest contracts in this plan (v49) prevail.** The frozen §11–§11j tables (including the L3055 historical claim, L3172, L3190, L3070, L3073, and the §11j blockquote L3106-3107) remain **byte-identical**. | This section (§11k), §11–§11j (frozen, unchanged) |

> **Precedence statement.** Superseded claims from earlier versions (v39–v48) are **not
> implementation instructions**; the latest contracts in this plan (v49) **prevail**. The frozen
> §11–§11j correction tables — including the L3055 historical claim, L3172, L3190, L3070, L3073,
> and the §11j blockquote — remain **byte-identical** and are retained for historical reference
> only.

> **Invariance note (v49).** The §11–§11j rows are retained **byte-identical**. The 4-file
> manifest, `genome.py` (unmodified, out of scope), the B1 process gate, the Stage 1/2/3 harness
> design, the `CheckpointIdentityError` constructor, the strict `PYTHONHASHSEED`, the
> `ScriptedRng` fail-loud contract, the checkpoint contracts, and the Level A/B (not C)
> determinism scope are all unchanged. **B1 remains the sole hard pre-implementation blocker;
> B3 remains UNRESOLVED** (an honest residual-design item, separate from B1). The test totals
> are updated to **26 new functions / 32 new cases** and **54 functions / 67 cases total**.
> The verdict remains **NOT READY FOR IMPLEMENTATION** (§13).

---

## 11l. v49 → v50 correction table (3 corrections)

v50 is a **targeted correction pass over the v49 plan**. It makes three corrections (F5, F6, and
scope wording): it strengthens the §10.2 test #26 row so that the acceptance cases use the worked
example (`addable=0`, `freed_by_trim=3`, `required=3`) and prove `freed_by_trim` is **necessary**
(F5); it reworks the §7.2/§7.4 `out_dir` location check so that the location is validated against
a **project root established independently of Git**, with **three situations that are all
fail-closed** and **no fail-open fallback** on Git state (F6); and it corrects the preservation
statement so that `repair()` is correctly located in `src/ctcg/optim/genome.py` (not
`optimiser.py`) while `genome.py` remains **out of scope and byte-identical**, and states that the
Stage 1/2 `genome.py` hash is a **regression/scope guard only, not independent proof of
chronology** (scope wording). Everything else in the v49 plan is retained, including the frozen
§11–§11k tables.

| # | v49 gap | v50 correction | Section |
|---|---------|---------------|---------|
| 1 | **Test #26 accept cases did not prove `freed_by_trim` is necessary (v49 gap).** v49 (F5) specified Case B (accept path) as "the same post-removal model with `addable + freed_by_trim >= required`" but did not require the worked example `addable=0`, `freed_by_trim=3`, `required=3` that demonstrates `addable` alone is insufficient (`0 < 3`) and that ignoring `freed_by_trim` would reject the same fixture. The reject cases asserted "detail fields" but did not enumerate all 8 fields with values/types. | **Worked-example accept + 8-field reject (v50 (F5)).** Accept cases **must** use the worked example `addable=0`, `freed_by_trim=3`, `required=3`: accept via `addable + freed_by_trim >= required` (`0 + 3 >= 3`); `addable` alone is insufficient (`0 < 3`); ignoring `freed_by_trim` would reject the same fixture. Assert `repair()` **is** called, no `InfeasibleDeckError` raised, child passes structural/legal validation. Reject cases assert `exc.reason == "pool_insufficient"` **and all 8 `exc.details` fields with values and types** — `required_copies`, `addable_copies`, `freed_by_trim`, `pool_size`, `main_after`, `side_after`, `main_target`, `side_target` — and assert `repair()` is **NOT** called. Test #26 stays **one function / 4 parametrized cases**; totals unchanged at **26 new fns / 32 new cases**, **54 / 67 total**. | §10.2 (row 26, v50 F5), §3.2, §3.4, §4.2 |
| 2 | **Git unavailability / no-repo conflated; fail-open "accept" remained (v49 defect).** v49 (F6) split the `out_dir` check into 3 cases where "no repository / Git unavailable → accept" conflated a positive "not a repository" determination with an execution failure. The project root was derived from `git rev-parse --show-toplevel`, so a missing or failing Git bypassed the location check entirely. | **Independent project root + 3 fail-closed situations (v50 (F6)).** The project root is established **independently of Git** (`Path(__file__).resolve().parents[1]` — this file is `tests/baseline_harness.py`, so the root is its grandparent). Three situations, **all fail-closed**: (1) repository detected → in-root accept **only on `git check-ignore -q` success**; failed check-ignore **rejects**. (2) "not a repository" **positively established** (Git ran and reported it) → in-root **reject** (limitation stated), outside accept. (3) Git **unavailable / command execution failed** → **not** proof of no-repo (a state **distinct** from (2)); the independent project-root check still applies: in-root **reject**, outside accept. The provenance snapshot exclusion is **unconditional-first**. There is **no fail-open fallback**. | §7.2 (v50 (F6) prose), §7.4 (v50 (F6) helper), call sites |
| 3 | **`repair()` location misstated; hash-overclaim (v49 gap).** The preservation statement listed `repair` among functions that "live in `optimiser.py` per the manifest." In fact `repair()` lives in `src/ctcg/optim/genome.py` (confirmed: genome.py L36–64). The Stage 1/2 `genome.py` hash was not clearly distinguished from independent chronology proof. | **Corrected location + hash-role clarification (v50 scope wording).** The preservation statement now states: `repair()` lives in `genome.py` (`src/ctcg/optim/genome.py`), **not** in `optimiser.py`; the new constrained functions (`mutate_constrained`, `crossover_constrained`, `_breed`, `_random_free_legends`) live in `optimiser.py` and call `repair()` from `genome.py` (unchanged). The Stage 1/2 `genome.py` hash is a **regression/scope guard** (guards against accidental modification of the out-of-scope file), **not** independent proof of chronology. `genome.py` remains **out of scope and byte-identical**; the 4-file manifest is unchanged. | §12 (preservation item 2), header scope note |

> **v50 precedence statement.** The v50 (F5) test #26 contract **supersedes** the v49 (F5) row
> and all earlier test #26 specifications. The v50 (F6) `out_dir` location contract **supersedes**
> every earlier Git-availability / no-repo interpretation (v48 two-case split, v49 three-case
> split including the "Git unavailable → accept" passage). The v50 scope-wording correction
> **governs** the current plan's preservation statement. All other v49 contracts (F1
> separate-states, B3 UNRESOLVED, B1 sole hard blocker, `ScriptedRng`, checkpoint identity,
> determinism A/B, exception contracts, strict `PYTHONHASHSEED`, `working_tree_clean is True`,
> Stage 1/2/3 design, no silent fallback/repair, no blanket `AssertionError` conversion) remain
> **in force**. The frozen §11–§11k tables remain **byte-identical** and are retained for
> historical reference only.

> **Invariance note (v50).** The §11–§11k rows are retained **byte-identical**. The 4-file
> manifest (`optimiser.py`, `__init__.py`, `test_optim.py`, `baseline_harness.py`), `genome.py`
> (unmodified, out of scope, byte-identical), the B1 process gate, the Stage 1/2/3 harness
> design, the `CheckpointIdentityError` constructor, the strict `PYTHONHASHSEED`, the
> `ScriptedRng` fail-loud contract, the checkpoint contracts, and the Level A/B (not C)
> determinism scope are all unchanged. **B1 remains the sole hard pre-implementation blocker;
> B3 remains UNRESOLVED** (an honest residual-design item, separate from B1). The test totals
> are **26 new functions / 32 new cases** and **54 functions / 67 cases total** (unchanged from
> v49; v50 (F5) strengthens the case specifications, not the counts). The verdict remains
> **NOT READY FOR IMPLEMENTATION** (§13).

## 11m. v50 → v51 correction table (2 corrections)

v51 is a **targeted correction pass over the v50 plan**. It makes two corrections (F6 re-stated,
F7 new): it corrects the **mechanism** of the §7.2/§7.4 `out_dir` Git-state classification so
that every Git subprocess call is pinned to the independently established project root via an
explicit `cwd=project_root`, and "not a repository" is **positively established** only by Git's
own stderr diagnostic (an ambiguous Git state is never classified as a positive no-repo) (F6,
re-statement); and it adds a **dedicated parametrized test** for
`_validate_out_dir_location()` (F7, new). Everything else in the v50 plan is retained, including
the frozen §11–§11l tables. Note that v51's **F6 re-states** the v50 (F6) contract — it is not a
new finding distinct from v50's own F6.

| # | v50 gap | v51 correction | Section |
|---|---------|---------------|---------|
| F6 | **Git-state classification mechanism imprecise (v50 gap).** v50 (F6) established the project root independently of Git and split the check into three fail-closed situations, but the helper (a) did **not** pin the Git subprocess calls to the project root — the `git rev-parse` / `git check-ignore` calls ran at the **process CWD**, so the Git-state determination could differ from what it is at the project root; and (b) did not specify **how** Situation 2 ("not a repository positively established") is positively established — the helper's `else` branch conflated *any* non-zero probe with a positive no-repo determination, so an execution failure or an ambiguous Git failure could be reported as Situation 2. | **`cwd=project_root` pin + positive no-repo via stderr diagnostic (v51 (F6), re-statement).** (a) **Every** Git subprocess call in `_validate_out_dir_location()` passes an explicit **`cwd=project_root`** (`git rev-parse --show-toplevel` and `git check-ignore -q`) — the Git-state determination is made *at the project root*, never at the process CWD, so the outcome is independent of where the harness is invoked from. (b) Situation 2 is entered **only** when the probe returns non-zero **AND** its stderr carries Git's own **"not a git repository"** diagnostic (matched case-insensitively); a bare non-zero return code is **not** a positive establishment. (c) Git unavailable (OSError), an unexpected non-zero, or any failure **without** that diagnostic is **Situation 3** (ambiguous/execution failure) — an **ambiguous outcome is classified in Situation 3, never Situation 2**. (d) Situations 2 and 3 are **distinct states, reported with distinct messages** (each names its own situation). Fail-closed behavior is **unchanged** from v50: repository detected → in-root accept only on `check-ignore` success, any failed `check-ignore` rejects; positive no-repo → in-root reject; ambiguous/unavailable → in-root reject. The **unconditional-first provenance-snapshot exclusion**, absolute/relative `resolve()`, symlink resolution, safe non-existent paths, existing non-empty refusal, and validation before any write are all **unchanged**. | §7.2 (v51 (F6) prose), §7.4 (v51 (F6) helper), call sites, §10.2 (row 27) |
| F7 | **No dedicated test for `_validate_out_dir_location()` (v50 gap).** The three-situation contract, the `cwd` pin, and the provenance-snapshot exclusion are genuinely uncovered by the existing suite (test #26 covers the pre-`repair()` capacity check, not `out_dir` location). | **Dedicated parametrized test (v51 (F7), new).** `test_validate_out_dir_location` in `tests/test_optim.py` — **one function, 7 parametrized cases**: (1) in-root git-ignored → accept; (2) in-root non-ignored → reject (`FileExistsError`); (3) positive no-repo → in-root reject (Situation 2 message); (4) Git executable unavailable → in-root reject (Situation 3 message); (5) unexpected execution failure → in-root reject, **distinguished** from case (3) (Situation 3 message asserted to differ); (6) provenance snapshot path → reject **regardless of Git state** (unconditional snapshot exclusion); (7) safe outside-project path → accept. Every case verifies **every** Git command was run with **`cwd=project_root`** (the mocked `subprocess.run` records its `cwd` kwarg). Totals: **27 new functions / 39 new cases**, **55 functions / 74 cases total** (existing 28 / 35 unchanged). | §10.2 (row 27), §10.3, §7.2, §7.4 |

> **v51 precedence statement.** The v51 (F6) `out_dir` Git-state classification **supersedes**
> the v50 (F6) helper mechanism and every earlier Git-state interpretation; the v50 (F6)
> **policy** (independent project root, three fail-closed situations, no fail-open fallback,
> unconditional-first snapshot exclusion) is **retained** and is now made precise. The v51 (F7)
> test row 27 **governs** the `out_dir` location test contract. The v50 (F5) test #26 contract
> remains **in force**. All other v50 contracts (F1–F4, B3 UNRESOLVED, B1 sole hard blocker,
> `ScriptedRng`, checkpoint identity, provenance verification, strict `PYTHONHASHSEED`,
> Level A/B determinism, no silent fallback / blanket `AssertionError` conversion) remain
> **in force**. The frozen §11–§11l tables remain **byte-identical** and are retained for
> historical reference only.

> **Invariance note (v51).** The §11–§11l rows are retained **byte-identical**. The 4-file
> manifest (`optimiser.py`, `__init__.py`, `test_optim.py`, `baseline_harness.py`), `genome.py`
> (unmodified, out of scope, byte-identical), the B1 process gate, the Stage 1/2/3 harness
> design, the `CheckpointIdentityError` constructor, the strict `PYTHONHASHSEED`, the
> `ScriptedRng` fail-loud contract, the checkpoint contracts, and the Level A/B (not C)
> determinism scope are all unchanged. **B1 remains the sole hard pre-implementation blocker;
> B3 remains UNRESOLVED** (an honest residual-design item, separate from B1). The test totals
> are now **27 new functions / 39 new cases** and **55 functions / 74 cases total** (v51 (F7)
> adds test #27; the existing 28 functions / 35 cases are unchanged). The verdict remains
> **NOT READY FOR IMPLEMENTATION** (§13).

---

## 11n. v51 → v52 correction table (2 corrections)

The v52 plan corrects exactly two defects in the v51 plan; every other v51
decision is preserved unchanged: F1–F7, the v50 F5 test-#26 worked example
(8 diagnostic fields) and three fail-closed Git states, the explicit
`cwd=project_root` pin, the distinct diagnostic messages, the
unconditional-first provenance-snapshot exclusion, the manifest verification,
the four-file manifest, the Level A/B (not C) determinism scope, and the
B1/B3 posture.

| # | v51 defect (what v52 corrects) | v52 correction |
|---|---|---|
| **F8** | `_snapshot_root()` (v51 §7.4) anchored its in-tree test to `Path.cwd().resolve()`, so the accept/reject verdict for `PROVENANCE_SNAPSHOT` depended on the *process CWD* — e.g. a snapshot inside the repo but outside a subdirectory CWD was accepted by the CWD-anchored logic. `_validate_out_dir_location()` already anchored to the project root, so the two checks used *different* root identities. | The in-tree test now anchors to `_PROJECT_ROOT = Path(__file__).resolve().parents[1]` — the **same project-root identity as §7.2** — so **any snapshot inside the project root is rejected regardless of CWD**; symlink resolution, safe path handling, and the unconditional output-directory exclusion are all preserved. New test #28: `test_snapshot_root_independent_of_cwd` (1 function / 5 parametrised cases: CWD at root → reject; CWD in subdirectory → reject; in-repo snapshot outside the CWD subdirectory → reject; genuine external → accept; symlink resolving inside the repo → reject). |
| **F9** | v51 stated test #27 as "7 parametrized cases" but never enumerated the dimension, its values, or the collected case IDs; the strengthened-assertion contract (ordered subprocess-call assertions with args, probe-occurred assertions, zero-subprocess early-return assertions) was not stated per case; and the totals were not reconciled against an explicit case enumeration. | The parametrization is now fully enumerated in §10.2 row 27 (dimension: the situation under test; 7 values → 7 collected case IDs, derived), every live total in the document is reconciled to **28 new functions / 44 new cases, 56 functions / 79 cases total** (opening, §7.2, §10.2, §10.3, §12 B4, §13, Preservation statement item 7), and the strengthened assertions are stated per case (ordered `git rev-parse --show-toplevel` / `git check-ignore -q` calls with exact args and `cwd=project_root`; probe-occurred **and** distinct-diagnostic assertions for the three fail-closed states; **zero** subprocess calls asserted for the snapshot/outside early returns; no vacuous `all(...)` over an empty call list). Test #27's collected count is unchanged (7). |

**Invariance (v51 → v52).** The F1–F7 corrections, the v50 F5 test-#26
worked example (8 diagnostic fields), the three fail-closed Git states, the
distinct diagnostic messages, the snapshot exclusion, and the manifest
verification are unchanged. The four-file manifest is unchanged
(`optimiser.py`, `__init__.py`, `test_optim.py`, `baseline_harness.py`);
`genome.py` remains out of scope and byte-identical. **B1 remains the sole
hard pre-implementation blocker; B3 remains UNRESOLVED.** The test totals are
now **28 new functions / 44 new cases** and **56 functions / 79 cases total**
(v51 (F7) adds test #27 ×7; v52 (F8) adds test #28 ×5; the existing
28 functions / 35 cases are unchanged). The verdict remains **NOT READY FOR
IMPLEMENTATION** (§13).

---

## 11o. v52 → v53 correction table (1 correction)

The v53 plan corrects exactly one defect in the v52 plan; every other v52
decision is preserved unchanged: F8 (the project-root anchor for the in-tree
snapshot test and test #28 ×5), F1–F7, the v50 F5 test-#26 worked example
(8 diagnostic fields) and the three fail-closed Git states, the explicit
`cwd=project_root` pin, the distinct diagnostic messages, the
unconditional-first provenance-snapshot exclusion, the manifest verification,
the four-file manifest, the Level A/B (not C) determinism scope, and the
B1/B3 posture.

| # | v52 defect (what v53 corrects) | v53 correction |
|---|---|---|
| **F9** | §10.2 row 27 (test #27 `test_validate_out_dir_location`) carried two contradictory parameterisation statements for the same test: it enumerated a single dimension (the location/Git situation under test) with **7 values**, and then also described cases (a)–(e) and (g) as parameterised over a separate **four-value** fixture distinguishing Situation 1 / positive no-repo / Git-unavailable / ambiguous-failure — i.e. a **second, four-value, parametrised pytest fixture** alongside the 7-value enumeration. Seven values cannot be drawn from a four-value fixture, so the two statements cannot both be true and the row was internally contradictory. | §10.2 row 27 now states **exactly one** parameterised dimension — **`scenario`** — with **7 values**: `ignored_in_repo`, `non_ignored_in_repo`, `no_repo_in_repo`, `git_unavailable_in_repo`, `unexpected_failure_in_repo`, `in_snapshot`, `outside_accepted`. **Each `scenario` value self-configures its own mocked `subprocess.run` response** (the return code, the stderr text, or the exception to raise), and **no second, four-value, parametrised pytest fixture exists or is required**. The contradictory sentence is deleted. The 7 collected case IDs (`test_validate_out_dir_location[ignored_in_repo]` … `test_validate_out_dir_location[outside_accepted]`), the per-case assertions (ordered `git rev-parse --show-toplevel` + `git check-ignore -q` with exact args and `cwd=project_root`; probe-occurred **and** distinct-diagnostic assertions for the three fail-closed states; **zero** subprocess calls for `in_snapshot` and `outside_accepted`; no vacuous `all(...)` over an empty call list), and the collected count (**7**) are unchanged. |

**Invariance (v52 → v53).** The F8 correction (project-root anchor, test #28 ×5) and the F1–F7 decisions are unchanged; the v50 F5 test-#26 worked example (8 diagnostic fields), the three fail-closed Git states, the distinct diagnostic messages, the snapshot exclusion, and the manifest verification are unchanged. The four-file manifest is unchanged (`optimiser.py`, `__init__.py`, `test_optim.py`, `baseline_harness.py`); `genome.py` remains out of scope and byte-identical. **B1 remains the sole hard pre-implementation blocker; B3 remains UNRESOLVED.** The test totals are unchanged: **28 new functions / 44 new cases** and **56 functions / 79 cases total** (v53 changes no collected count). The verdict remains **NOT READY FOR IMPLEMENTATION** (§13).

## 11p. v53 → v54 correction table (1 correction)

The v54 plan corrects exactly one defect in the v53 plan; every other v53
decision is preserved unchanged: the v53 finalisation of the F9 test #27
contract (the single `scenario` dimension), F8 (the project-root anchor for the
in-tree snapshot test and test #28 ×5), F1–F7, the v50 F5 test-#26 worked
example (8 diagnostic fields) and the three fail-closed Git states, the explicit
`cwd=project_root` pin on the location-check calls, the distinct diagnostic
messages, the unconditional-first provenance-snapshot exclusion, the manifest
verification, the four-file manifest, the Level A/B (not C) determinism scope, and
the B1/B3 posture.

| # | v53 defect (what v54 corrects) | v54 correction |
|---|---|---|
| **F10** | The five §7.4 provenance Git subprocess call sites (`_git_commit()`: `git rev-parse HEAD`; `_git_clean()`: `git status --porcelain`; `_reverify_git_commit()`: `git cat-file -e {sha}^{commit}` and `git show {recorded_sha}:{rel}`; `_establish_provenance()`: `git show {sha}:{rel}`) passed **no `cwd`** — the calls inherited the **process CWD**, so the recorded HEAD SHA, the clean-tree verdict, and the committed-blob identities were CWD-dependent (invoking the harness from a different working directory could resolve a different repository, or none at all) — unlike the CWD-independent SHA-256 digests, §7.2's already cwd-pinned location check (F6), or §7.4's already project-root-anchored `_snapshot_root()` (F8). None of these five call sites was covered by a dedicated test: test #27 pins the *location-check* calls of `_validate_out_dir_location()` only, and test #28 covers `_snapshot_root()` only. | All five call sites now pass an explicit **`cwd=_PROJECT_ROOT`** — the existing §7.4/§7.2 identity `_PROJECT_ROOT = Path(__file__).resolve().parents[1]` (no new definition) — so the provenance Git state is determined *at the project root*, independent of where the harness is invoked from. New test #29: `test_git_provenance_subprocesses_anchored_to_project_root` (§10.2 row 29 — one function / 4 parametrised cases, one per helper), run with the process CWD **outside** the project root, asserting that **every** provenance Git subprocess receives `cwd=_PROJECT_ROOT` **and** the exact command list. Test #29 is separate from tests #27 and #28. Every live total in the document is updated accordingly: **29 new functions / 48 new cases**, **57 functions / 83 cases total** (the existing 28 functions / 35 cases are unchanged). |

**Invariance (v53 → v54).** The F1–F9 decisions are unchanged (including the v53 finalisation of the F9 test #27 contract and the v52 F8 project-root anchor); the SHA-256 digests, the manifest verification, the four-file manifest (`optimiser.py`, `__init__.py`, `test_optim.py`, `baseline_harness.py`), and `genome.py` (out of scope, byte-identical) are unchanged. F10 adds one function / 4 cases, so the test totals update to **29 new functions / 48 new cases** and **57 functions / 83 cases total** (the existing 28 functions / 35 cases are unchanged). **B1 remains the sole hard pre-implementation blocker; B3 remains UNRESOLVED.** The verdict remains **NOT READY FOR IMPLEMENTATION** (§13).

## 11q. v54 → v55 correction table (2 corrections)

The v55 plan corrects exactly two defects in the v54 plan; every other v54
decision is preserved unchanged: the v54 F10 project-root pin of the five
§7.4 provenance Git subprocess call sites and its test #29 (one function / four
per-helper cases), the v53 finalisation of the F9 test #27 contract (the single
`scenario` dimension), the v52 F8 project-root anchor and test #28 ×5, F1–F7, the
v50 F5 test-#26 worked example (8 diagnostic fields) and the three fail-closed Git
states, the explicit `cwd=project_root` pin on the location-check calls, the
distinct diagnostic messages, the unconditional-first provenance-snapshot exclusion,
the manifest verification, the four-file manifest, the Level A/B (not C)
determinism scope, and the B1/B3 posture.

| # | v54 defect (what v55 corrects) | v55 correction |
|---|---|---|
| **F11** | §10.2 row 29 (test #29 `test_git_provenance_subprocesses_anchored_to_project_root`) left the `_establish_provenance()` case underspecified: it did not state that the case **exercises the real helper path, including its own calls to `_git_commit()` and `_git_clean()`** (a mock of either helper would bypass the very Git subprocess calls F10 pins, vacating the coverage), did not require the **complete ordered** command list (`git rev-parse HEAD` → `git status --porcelain` → `git show {sha}:{rel}` for each of the three `SNAPSHOT_FILES`), did not require the `_reverify_git_commit()` case to assert `git cat-file -e` **and all three** `git show` calls, and its "asserts every Git subprocess call was passed `cwd=_PROJECT_ROOT` and the exact command list" was not pinned as an assertion over the **complete ordered sequence** of calls (checking one representative call per helper would have satisfied it). | §10.2 row 29 now states: **every case runs with the process CWD outside the project root** (set via `monkeypatch`; no real Git, no persistent `os.chdir`); the test asserts **every** provenance Git subprocess — the **complete ordered sequence of calls, not one representative call per helper** (no vacuous `all(...)` over an empty call list) — received `cwd=_PROJECT_ROOT` **and** the exact command list for its case: the `_git_commit()` case asserts exactly `["git", "rev-parse", "HEAD"]`; the `_git_clean()` case asserts exactly `["git", "status", "--porcelain"]`; the `_reverify_git_commit()` case asserts `["git", "cat-file", "-e", sha + "^{commit}"]` **followed by all three** `["git", "show", f"{sha}:{rel}"]` calls (one per `SNAPSHOT_FILES`, in `SNAPSHOT_FILES` order); and the `_establish_provenance()` case **exercises the real helper path, including its calls to `_git_commit()` and `_git_clean()`** (only `subprocess.run` is mocked — those helpers are **not** mocked or bypassed in a way that avoids their actual Git subprocess calls), asserting the complete ordered list `["git", "rev-parse", "HEAD"]`, `["git", "status", "--porcelain"]`, then `["git", "show", f"{sha}:{rel}"]` for each of the three `SNAPSHOT_FILES` (in `SNAPSHOT_FILES` order). The four-case, one-function parametrization is **retained unchanged**; tests #27 and #28 are unchanged; **no test function or case is added or removed**; the successful `_establish_provenance()` Git path is **exactly five subprocess calls** (one `git rev-parse HEAD`, one `git status --porcelain`, and the three `git show {sha}:{rel}` calls in `SNAPSHOT_FILES` order), and **v56 (F13)** aligns the §7.4 helper pseudocode with this sequence (single `_git_commit()` call; the SHA is reused for all three `git show` calls — see **§11r (v55→v56)**). |
| **F12** | The closing narrative still described v45, v46, v47, and v48 as "**the four most recent passes**" — stale temporal wording: v49–v55 are later passes, so v45–v48 are no longer the most recent. | The phrase is now "**four earlier correction passes**"; the historical correction details are **preserved unchanged** (v45's count reconciliation §11g, v46's post-removal capacity correction §11h, v47's three targeted corrections §11i, v48's six targeted corrections §11j, each retained as a correction — not a rewrite — of the plan). |

**Invariance (v54 → v55).** The F1–F10 decisions are unchanged (including the v54 F10 project-root pin and test #29, and the v53 finalisation of the F9 test #27 contract); the SHA-256 digests, the manifest verification, the four-file manifest (`optimiser.py`, `__init__.py`, `test_optim.py`, `baseline_harness.py`), and `genome.py` (out of scope, byte-identical) are unchanged; tests #27 and #28 are unchanged, and test #29 remains **one function / four cases**. F11 refines the test #29 contract (no collected count changes) and F12 is editorial, so the test totals are **unchanged**: **29 new functions / 48 new cases** and **57 functions / 83 cases total** (the existing 28 functions / 35 cases are unchanged). **B1 remains the sole hard pre-implementation blocker; B3 remains UNRESOLVED.** The verdict remains **NOT READY FOR IMPLEMENTATION** (§13).

## 11r. v55 → v56 correction table (1 correction)

v56 is a minimal, plan-only correction of v55: it corrects exactly one defect (F13); every other decision, count, and statement is preserved unchanged.

| # | v55 defect (what v56 corrects) | v56 correction |
|---|---|---|
| **F13** | §7.4 `_establish_provenance()` invoked `_git_commit()` **twice** on the successful Git path — `if _git_commit() and _git_clean():` immediately followed by `sha = _git_commit()` — i.e. two `git rev-parse HEAD` invocations, contradicting the F11 / test #29 contract of exactly five subprocess calls (one `git rev-parse HEAD`, one `git status --porcelain`, three `git show {sha}:{rel}` in `SNAPSHOT_FILES` order). | The HEAD SHA is now captured exactly once: `sha = _git_commit()` followed by `if sha and _git_clean():`, and that SHA is reused for all three `git show {sha}:{rel}` calls (in `SNAPSHOT_FILES` order). The snapshot-root fallback, the error handling (`except (OSError, subprocess.CalledProcessError): return ""`), and `cwd=_PROJECT_ROOT` are unchanged. The §7.4 helper pseudocode and test #29 now specify the identical successful sequence — **exactly five subprocess calls**. Test #29 remains one function / four cases; no test function or case is added or removed. |

**Invariance (v55 → v56).** F1–F12 are unchanged (including the F11 five-call contract and F12); the four-file manifest (`optimiser.py`, `__init__.py`, `test_optim.py`, `baseline_harness.py`) and the `genome.py` exclusion are unchanged; tests #27 and #28 are unchanged, and test #29 remains **one function / four cases**. F13 reconciles the §7.4 helper pseudocode with the test #29 contract (no collected count changes), so the test totals are **unchanged**: **29 new functions / 48 new cases** and **57 functions / 83 cases total** (the existing 28 functions / 35 cases are unchanged). **B1 remains the sole hard pre-implementation blocker; B3 remains UNRESOLVED.** The Level A / Level B determinism scope is unchanged. The verdict remains **NOT READY FOR IMPLEMENTATION** (§13).

---

## 11s. v56 → v57 correction table (4 findings)

v57 is a minimal, plan-only correction of v56: it clarifies or reconciles exactly four items
(F14–F17); every other decision, count, and statement is preserved unchanged. F14 changes
**no formula**; F15 is self-reference hygiene; F16 is cross-reference alignment; F17
reconciles prose to the executable pseudocode. No source, test, data, or configuration change
is made or required by any of the four.

| # | v56 defect (what v57 corrects) | v57 correction |
|---|---|---|
| **F14** | The §3.2 capacity model's two named states could be misread as overlapping or as under-counting: `addable` is measured on the post-(a)+(b) state while `freed_by_trim` counts copies step (c) will remove, and the prose never stated **why** `addable + freed_by_trim` is the exact post-(c) addable count. | The model is **confirmed correct — no formula change**: after step (b) (genome.py:45–49) **every** card is at most 3 copies across both zones, so each copy step (c) removes (genome.py:52–56) takes a card from `k` to `k-1` copies (`k ≤ 3`, `k ≥ 1`) and changes its addable contribution from `max(0, 3-k)` to `max(0, 3-(k-1))` — exactly **+1**. `addable` (pre-existing headroom, measured post-(a)+(b)) and `freed_by_trim` (headroom created by the step-(c) removals) are therefore **disjoint** — no copy is counted twice and none omitted — and `addable + freed_by_trim` is **exactly** the post-(c) addable count against the refill gate (genome.py:61). A clarifying note with this argument, the two-term definitions, and the verification of both worked examples (ACCEPT `0 + 3 ≥ 3`; REJECT `0 + 0 < 48`) against `repair()` (genome.py:36–64) is added in §3.2. |
| **F15** | The current-document self-references still read "v55" — title, opening, §13 verdict heading, and the preservation statement heading/opening — a stale self-identification after the v56 pass. | The title now reads "v57 Targeted Corrections (of the v56 plan)"; the opening identifies v57 as the targeted correction of the v56 plan (v56 preserved unchanged as the recovery point; v55 and v54 preserved unchanged as the prior recovery points) and records F13 (v56) and F14–F17 (v57) alongside F1–F12; the §13 heading is "Verdict (v57)"; the preservation statement is "Preservation statement (v57)" with its opening updated to the v55 → v56 → v57 chain (F13 → §11r, F14–F17 → §11s). The §11q/§11r historical references (and all earlier correction tables, the §10.2/§10.3 test-count attributions, and the §13 gate 3/4 and preservation test-totals attributions) are **unchanged**. |
| **F16** | §12 B3 (layer 1) and §13 gate 8 each cite the `repair()` removal sequence and the `addable`/`freed_by_trim` quantities, but neither cross-asserted that they cite the **identical** three-phase sequence, nor tied both sites to the F14 definitions. | §12 B3 (layer 1) and §13 gate 8 now both state the identical complete removal sequence — out-of-pool deletion (genome.py:41–44) → over-3 trim, main-first (genome.py:45–49) → MAIN_MAX/target trims (genome.py:52–56) — and reference the F14 (v57) clarification that `addable` and `freed_by_trim` are **disjoint** and their sum is **exactly** the post-(c) addable count. No quantity changes; the check remains `addable + freed_by_trim >= required` and the rejection path remains `InfeasibleDeckError(reason="pool_insufficient")` with the v49 detail keys. |
| **F17** | Three §5.3/§13 wording defects: (i) §5.3's implementation requirement said a Stage 2 seed mismatch fails with `SystemExit`, while the executable pseudocode raises `AssertionError` (§7.4 `_run_optimiser_subprocess`; §7.5 Stage 2 seed check); (ii) §5.3 point 6 and gate 11 described the parent verification as happening "before the output is captured", whereas the actual mechanism is that the parent inspects the first line of the captured `stdout` **after** `subprocess.run(..., capture_output=True)` returns; (iii) §5.3 point 5 and the implementation requirement said "**every** `subprocess.run` call in the harness" sets `PYTHONHASHSEED`, which would sweep in the §7.4 Git provenance subprocesses (`_git_commit`, `_git_clean`, `_reverify_git_commit`) — which are **not** optimizer launches and to which the §7.4 pseudocode passes **no** `env` override. | (i) The mismatch now fails with `AssertionError` everywhere — the §7.4/§7.5 pseudocode is the executable spec. (ii) §5.3 point 6 and gate 11 now state the mechanism precisely: the child is a genuinely separate subprocess; the child **self-reports** the seed it actually received as its **first action**; the parent verifies the child-reported line from the captured `stdout` **after `subprocess.run` returns**, before the rest of the output is accepted (Stage 1) or compared (Stage 2). (iii) The policy's scope is now explicitly the **optimizer launches only** (the `_run_optimiser_subprocess` launch and the §10.2#5/#6 cross-process test launches); the Git provenance subprocesses inherit the ambient environment and require **no** `PYTHONHASHSEED` pinning. No pseudocode change is required — the pseudocode was already consistent; only the prose was brought into line with it. |

**Invariance (v56 → v57).** F1–F13 are unchanged (including the F13 five-call contract and the v49 (F1) separate-states capacity model — F14 clarifies it, changes nothing); the four-file manifest (`optimiser.py`, `__init__.py`, `test_optim.py`, `baseline_harness.py`) and the `genome.py` exclusion (byte-identical) are unchanged; **no test function or case is added, removed, or re-collected**, so the test totals are **unchanged**: **29 new functions / 48 new cases** and **57 functions / 83 cases total** (the existing 28 functions / 35 cases are unchanged). **B1 remains the sole hard pre-implementation blocker; B3 remains UNRESOLVED.** The Level A / Level B determinism scope is unchanged. The verdict remains **NOT READY FOR IMPLEMENTATION** (§13).

---

## 11t. v57 → v58 correction table (10 findings, F1–F10)

v58 is a minimal, plan-only correction of v57: it corrects exactly ten items (the v58 findings
**F1–F10 — a new numbering series, deliberately distinct from the v44–v57 F1–F17 lineage cited
throughout this document**; v58 findings are always written "v58 (Fn)"), and preserves every
other v57 decision. No source, test, data, or configuration change is made. The four-file
manifest and the `genome.py` exclusion are unchanged. **Test totals change** (the only count
change in v58): v58 (F1) adds one function / one case, v58 (F2) adds two cases to the existing
snapshot-root test (no new function), and v58 (F5) adds one function / one case — new
**31 functions / 52 cases**, total **59 functions / 87 cases** (existing 28 / 35 unchanged).

| # | v57 defect (what v58 corrects) | v58 correction |
|---|---|---|
| **F1** | `_sha256_of()` (§7.4) computed `Path(rel_path).read_bytes()` — relative paths resolve against the **process CWD**, so the same in-tree file yields different digests from different CWDs, and a CWD outside the project can read a different (or no) file. | `_sha256_of()` now resolves every source-relative path against `_PROJECT_ROOT` (the §7.2 identity `Path(__file__).resolve().parents[1]`); an absolute path is accepted only if inside the project root; a missing file raises `FileNotFoundError`, an unreadable file `PermissionError`, and an absolute path outside the project raises `ValueError` — fail-loud, never a silent digest of the wrong file. **New test #31** `test_sha256_of_cwd_independent` (1 case): identical digest with the CWD at the project root, in a subdirectory, and **outside** the project (monkeypatched CWD); missing file raises; absolute path outside the project rejected. |
| **F2** | `_snapshot_root()` (§7.4) silently resolved a **relative** `PROVENANCE_SNAPSHOT` against the process CWD (`p.resolve()`), making the evidence location CWD-dependent. | A relative `PROVENANCE_SNAPSHOT` now **raises `ValueError`** with a clear absolute-path message (fail-loud; never resolved against the CWD). Unset/empty → `None` (unchanged); absolute outside the tree + existing directory → returned; inside the project root → `None`; absolute outside but not a directory → `None` (all unchanged). The snapshot exclusion in `_validate_out_dir_location()` is **retained** (a relative root now fails loudly there too). **Row 29 (former #28) extended 5 → 7 cases**: the five v52 (F8) cases are re-anchored to absolute paths, plus two new cases — relative path → `ValueError`; unset/empty env var → `None`. No new function. |
| **F3** | `_establish_provenance()` (§7.4) returned **only the method string**; Stage 1 then re-queried `_git_commit()`, `_git_clean()`, `_snapshot_hash()`, and `_sha256_of()` (×3) individually, repeating Git subprocess calls and file hashes. | `_establish_provenance()` now returns **one complete result** — `ProvenanceResult(method, sha, clean, snapshot_hash, digests)` (namedtuple; `digests` maps each `SNAPSHOT_FILES` entry to its in-tree SHA-256) — and **Stage 1 calls it exactly once and reuses every field** (`prov.method`, `prov.sha`, `prov.clean`, `prov.snapshot_hash`, `prov.digests`); no helper is re-queried. The successful Git path remains **exactly five subprocess calls** (`git rev-parse HEAD`, `git status --porcelain`, three `git show {sha}:{rel}`) — **this five-call scope is at the helper level, not across all of Stage 1** (Stage 1's optimiser launch is a separate subprocess, outside this scope). **Row 30 (former #29) updated**: its `_establish_provenance()` case additionally asserts the complete 5-field result and that Stage 1's consumption of it issues **no further provenance Git subprocess** (no redundant provenance query). Function/case counts unchanged (1 function / 4 cases). |
| **F4** | The 6-step capacity definition (remove out-of-pool → over-3 trim main-first → MAIN_MAX/target trims → compute `addable` → compute `freed_by_trim` → compare the sum) was stated in the opening summary, §3.2 (F14), §4.2, §12 B3, and §13 gate 8 in slightly different phrasings; the disjointness argument lived only in §3.2. | The §3.2 F14 block is now declared the **single canonical statement** of the 6-step definition (explicitly enumerated there), and §4.2, §12 B3, and §13 gate 8 **cite it by reference** with the identical terms (disjoint `addable` and `freed_by_trim`; sum = exact post-(c) addable count; check `addable + freed_by_trim >= required`). **No formula change** — the v57 (F14) arithmetic (after step (b) every card is ≤ 3 copies; each step-(c) removal frees exactly +1 addable copy; the terms are disjoint) is preserved verbatim. |
| **F5** | `_load()` read `ck.get("initial", [])` — a constrained checkpoint **missing the `initial` key was silently accepted** with an empty initial collection, even though `_save_generation()` (optimiser.py:247–251) **always** writes the key — the source proves the key is mandatory for checkpoints this code produces. | The key is now **required on constrained checkpoints**: `_load()` raises `CheckpointIdentityError(reason="missing_initial_key")` with structured `details` (`requested`) before any deck verification; the unconstrained path keeps its tolerant read (legacy checkpoints). The §8.5 bidirectional table, §8.7 (function 9), and §8.8 (call site 9 — now 9 distinct reasons for 9 call sites) are updated. **New test** `test_checkpoint_constrained_reject_missing_initial_key` (1 case): hand-built constrained checkpoint without the `initial` key → typed rejection; **non-destructive** — the on-disk file is byte-identical after the failed `_load` (re-hashed before/after and asserted equal). |
| **F6** | Stage 2 (§7.5) **wrote `stage2_post_hashes.json` before** launching the optimiser — a failed/interrupted run left the file behind, so the file's existence could not mean "the run completed". | The `post` hash dict is computed **in memory before the run** (describing the pre-run tree), but the **file is written only after `_run_optimiser_subprocess()` returns successfully**. A failed run leaves no post-hashes file. Output-dir handling is otherwise unchanged (created before the first write, as in v57). No test count change. |
| **F7** | §7.2 said the harness uses "Only real CLI flags: `--population`, `--generations`, `--seed`, `--out`" — **4 flags** — while §7.4's `_optimiser_cli()` actually passes **15** and `optimiser.py`'s argparse (optimiser.py:314–344) defines **19**. | §7.2 now states exactly: argparse defines **19** flags; `_optimiser_cli()` passes **15** (`--data`, `--fmt`, `--agent`, `--population`, `--offspring`, `--generations`, `--gauntlet`, `--matches`, `--holdout`, `--holdout-matches`, `--holdout-every`, `--hof`, `--seed`, `--workers`, `--out`); the remaining 4 (`--resume`, `--seed-decks`, `--benchmark-decks`, `--no-paired-report`) are optional-with-defaults and **correctly omitted**. No flag is invented; §7.4 is unchanged. No test count change. |
| **F8** | Verification pass: confirm no normative wording implies content hashes prove chronology. | **Verified — already correct in v57.** All chronology statements in the document say hashes prove **identity and integrity, not chronology**. v58 adds one explicit restatement in §7.7: hashes prove identity; re-verification proves the match between the capture and the evidence that still exists; **hashes alone do not establish chronology — the B1 process gate does** (§7.8). No other wording was changed. No test count change. |
| **F9** | Test #14 / negative test N6 (§7.6, §10.2) expected an **`AttributeError`** from a malformed `main` list. Inspecting `deck_from_dict()` (deckio.py:14, `dict(d["main"])`): a list of scalars (`[1,2,3]`) raises **`ValueError`** — which the verifier's `(ValueError, KeyError)` handler **catches** (silent deck-failure report, defeating the test); a **scalar** `main` (e.g. `42`) raises **`TypeError`**, which **propagates**. | N6 and row 14 now specify `main` as the **scalar `42`** → `TypeError` propagates; the test asserts `pytest.raises(TypeError)`. The "no silent swallow" purpose is **strengthened**, not weakened: only the expected validation/conversion errors (`ValueError`, `KeyError`) reach the handler. No test count change (same function, same 1 case, corrected exception type and trigger). |
| **F10** | §1.11 and §9 said `ScriptedRng` "Implements **every** RNG method used by the production code paths it is injected into" — an over-broad claim relative to the documented unsupported methods. | The contract is now stated as a **required method subset** — `randint(a, b)`, `choice(seq)`, `sample(seq, k)`, `choices(pop, k)` (unweighted), `randrange(n)` — with the **explicitly unsupported** methods/forms enumerated: `shuffle(x)` and `choices(pop, weights=..., k)`, both raising `ScriptedRngUnsupportedMethodError`. The subset is **not extended**; no new methods are added. Fail-loud exhaustion, strict validation, and per-method queue accounting are **unchanged**. No test count change. |

**Invariance (v57 → v58).** The v44–v57 findings F1–F17 (as cited in their original sections) are unchanged in substance; the four-file manifest (`optimiser.py`, `__init__.py`, `test_optim.py`, `baseline_harness.py`) and the `genome.py` exclusion (byte-identical) are unchanged; B1 remains the **sole hard pre-implementation blocker**; B3 remains **UNRESOLVED** (bounded random refill residual); the Level A/B (not C) determinism scope, the `PYTHONHASHSEED` policy, the 3-file snapshot + 4-file manifest provenance design, the `InfeasibleDeckError`/`CheckpointIdentityError` constructors, the mandatory-Legends `Card.full_name` identity discipline, the bounded budgets, and the 28/35 existing test baseline are all unchanged. **Test totals change** (the only count change in v58): **31 new functions / 52 new cases; 59 functions / 87 cases total** (v58 (F1) +1 function/+1 case; v58 (F2) +2 cases on one existing function; v58 (F5) +1 function/+1 case; no extended test is double-counted). The verdict remains **NOT READY FOR IMPLEMENTATION** (§13).

## 11u. v58 → v59 correction table (4 findings)

v59 is a targeted audit correction of v58. It preserves v58 unchanged as the recovery point and
retains the existing implementation scope and architectural decisions. The four findings below
are the complete v59 amendment set.

| # | v58 defect / omission | v59 correction |
|---|---|---|
| **F1** | `_sha256_of()` anchored relative paths to `_PROJECT_ROOT`, but applied the containment check only to absolute paths. A relative `../` path, or a relative in-tree symlink resolving outside the project, could therefore be read and hashed outside the root. | Resolve the candidate for **both** relative and absolute inputs, then require the resolved target to be relative to `_PROJECT_ROOT.resolve()` before reading. This rejects traversal and symlink escapes while retaining CWD-independent relative-path behavior. Add explicit tests for `../` traversal and a symlink whose target is outside the project root, alongside the existing absolute-outside rejection. The existing row #31 is expanded with these assertions; no extra test function or case is needed. |
| **F2** | `_snapshot_root()` used `if not p.name` to detect an unset value. `Path(".")` and `Path("./")` have an empty `.name`, so these non-empty relative values returned `None` instead of raising `ValueError`; an absolute filesystem root such as `/` also has an empty `.name` and was incorrectly treated as unset. | Read the raw environment value first. Return `None` only when the variable is absent or exactly empty; then construct `Path` and apply the absolute-path check. Every non-empty relative value, including `.` and `./`, raises `ValueError`. An absolute root path proceeds through the normal resolve/in-tree/existence checks. Row #29 grows from 7 to 10 cases: add `.`, `./`, and an existing absolute filesystem root outside the project root. |
| **F6** | v58 correctly moved the `stage2_post_hashes.json` write until after `_run_optimiser_subprocess()` returns, but specified no negative regression test for the failed-run path. | Add `test_stage2_failed_run_does_not_write_post_hashes` (one function / one case). Mock the optimiser subprocess to raise and assert the post-hashes file is absent; also verify the successful path writes it only after the subprocess returns. No real optimiser run. This adds one function and one case. |
| **F10** | The v58 `ScriptedRng` required-method summary omitted `random()`, even though §9.2 identifies it as used by constrained `_breed` and `crossover_constrained`, and §9.1 already implements it. | Include `random()` in the required constrained-path method subset. Distinguish it from unweighted `choices()` and `randrange()`, which are supported only for existing unconstrained paths. No method is added to the pseudocode; this is a contract/documentation correction. |

**Test totals (v58 → v59).** v58: 31 new functions / 52 new cases; 59 functions / 87 cases total. v59 adds one new function / one case for F6 and three parametrized cases to the existing snapshot-root test for F2; F1 expands the existing SHA-256 test's assertions without changing its collected case count; F10 changes no counts. The resulting totals are **32 new functions / 56 new cases; 60 functions / 91 cases total** (existing baseline remains 28 functions / 35 cases). The four-file implementation manifest, `genome.py` exclusion, B1 blocker, B3 unresolved status, and all prior v44–v58 decisions remain unchanged. The verdict remains **NOT READY FOR IMPLEMENTATION** (§13).


---

## 12. Remaining genuine blockers

1. **B1 — Stage 1 provenance gate (sole actual pre-implementation blocker, v40 strengthened; v42
   F7 disambiguates the snapshot; v43 F1 makes the verification identity-based; v44 F1/F2 make it
   substantive and blob-level; v44 F3 states what the `genome.py` hash does and does not prove).**
   The harness records provenance (`provenance_method`, source SHA-256s) and Stage 2
   **actively rejects** an unverifiable capture (empty `provenance_method`, or a method whose
   backing fields are missing, or whose preserved evidence fails substantive re-verification —
   §7.5) and **detects** a post-change Stage 1 whose in-scope files changed (the capture's
   digests no longer equal the preserved pre-change evidence). It does **not** prove anything
   about when Stage 1 ran via the `genome.py` hash: `genome.py` is out-of-scope, and its
   byte-identity check is a regression/scope guard only (v44 F3). But it does not **prevent** a
   developer from running Stage 1 after the change, and (v44 F2) no repository state alone proves
   historical commit timing. **No code fix within the manifest** can fully prevent this; it
   requires a **pre-change independently verifiable identity** as a precondition. The workspace is
   currently **not a Git repo** (so the `verified_snapshot` route is the applicable one in
   practice); the B1 precondition must be established **before** any implementation begins.

   **v42 (F7): two distinct concepts, disambiguated.** v41's B1 text called the provenance
   snapshot "a tarball of the **four manifest files** … `optimiser.py`, `__init__.py`,
   `test_optim.py`, `genome.py`" — that conflates two different things and is wrong on both
   (the manifest does not contain `genome.py`, and it does contain `test_optim.py`/`baseline_harness.py`):
   - **Provenance snapshot (B1):** an independently preserved **directory** **outside** the
     working tree (named by `PROVENANCE_SNAPSHOT` in the harness, §7.4) holding exactly the
     **three source files whose pre-change state matters for the Stage 1/2 comparison** —
     `src/ctcg/optim/genome.py` (the out-of-scope file whose SHA-256 *must* survive to Stage
     2), `src/ctcg/optim/optimiser.py`, `src/ctcg/optim/__init__.py` — plus
     `snapshot_manifest.json` (one entry per file, each with a valid SHA-256 digest). The
     manifest file's own SHA-256 is recorded in the Stage 1 capture as `snapshot_hash` and is
     **substantively re-verified by Stage 2** (v43 F1; v44 F1). At capture, the manifest's
     per-file digests must be **verified against** the in-tree files (that is what "verified"
     means; see `_establish_provenance()` in §7.4).
   - **Four-file implementation manifest (scope):** the files the implementation **may modify** —
     `src/ctcg/optim/optimiser.py`, `src/ctcg/optim/__init__.py`, `tests/test_optim.py`,
     `tests/baseline_harness.py`. Unrelated to the snapshot, except that `optimiser.py`/`__init__.py`
     appear in both (snapshot records their pre-change state; the manifest permits their
     modification).

    **v43 (F1): identity-based verification — Stage 2 independently re-verifies the preserved
    evidence.** A provenance claim must be *re-provable* after the change, not merely recorded
    before it. **v44 (F1) strengthens the snapshot route to be substantive, and v44 (F2)
    strengthens the Git route to be blob-level:**
    - `"verified_snapshot"`: `_reverify_snapshot(recorded_hash, recorded_digests)` (defined §7.4
      / enforced §7.5) requires: the manifest exists at `<root>/snapshot_manifest.json` with the
      root **outside** the working tree; the manifest contains **exactly** the 3 snapshot files
      (missing or extra entries rejected); every digest is a valid SHA-256; each preserved
      file's recomputed SHA-256 equals its manifest digest; the manifest's recomputed file hash
      equals the recorded `snapshot_hash`; and the capture's 3 recorded source digests equal the
      manifest's digests (v44 F1, points 1–6) — a non-empty recorded field alone is **not**
      re-verification;
    - `"git_commit"`: `_reverify_git_commit(recorded_sha, recorded_digests)` (same) requires the
      recorded commit to still exist **and** `git show <sha>:<path>` for each of the 3
      `SNAPSHOT_FILES` to yield a blob whose SHA-256 equals the capture's recorded digest (v44
      F2) — commit existence alone is **not** re-verification.

    **v44 (F2) — commit timing is a process gate, not harness proof.** That the baseline commit
    predates the implementation is a process discipline (commit first, implement second; the
    implementation lands in a distinct later commit). A post-implementation commit with a clean
    tree satisfies the existence and blob checks and does **not** thereby become a valid
    baseline; no repository state alone proves historical commit timing without trusted external
    evidence, and this plan does not claim the harness can.

    **v44 (F3) — what the `genome.py` hash does and does not do.** `genome.py` is out of the
    4-file manifest; its byte-identity check at Stage 2 is a **regression/scope guard** (an
    out-of-scope file must not have been touched). It does **not** independently prove that
    Stage 1 ran pre-change — that proof comes only from the re-verified provenance evidence
    (the preserved snapshot or the qualifying Git baseline). A hash recorded at Stage 1 is
    evidence of pre-change identity only while it is backed by such a re-verifiable method. A
    **post-change** hash (recorded separately in `stage2_post_hashes.json`) is provenance of the
    *new* state and is **never claimed as establishing pre-change identity**.

   **Chronology (both routes).** Both provenance routes — the verified snapshot and the qualifying
   Git baseline — establish independently verifiable **content identity and integrity, not
   chronology**: neither hash re-verification nor the harness independently proves *when* the
   content was preserved. Without trusted external timestamp evidence, pre-change timing rests on
   process discipline: the snapshot must be preserved, or the qualifying Git commit created,
   **before implementation begins**. If neither pre-change preservation route is established,
   implementation must not begin.

   **v40: B1 is the sole actual pre-implementation blocker.** Implementation must **not begin**
   until the user independently preserves a verified provenance snapshot (per the disambiguation
   above) **or** establishes an independently verifiable Git commit + clean tree. This is **not**
   resolved by harness code, post-implementation hashes, or a post-change Stage 1 capture. Stage 1
   must identify the **exact pre-change state**; Stage 2 verifies identity + config/source parity.
   The verdict is **NOT READY FOR IMPLEMENTATION** until B1 is satisfied. This is a process
   discipline requirement, not a code defect, and cannot be resolved by code within the 4-file
   manifest. **Blocking**: a valid Stage 1 cannot be claimed without this gate.

2. **B2 — Cross-process determinism test placement (v39: resolved).** The cross-process determinism
   tests (§6.2, §10.2#5, #6) are **inline** in `tests/test_optim.py` using
   `subprocess.run([sys.executable, "-c", script])`. No separate script file is needed. The 4-file
   manifest is preserved. **Resolved in v39** — no longer a blocker.

3. **B3 — `repair()` assert contract (v42 F5: UNRESOLVED; refined by v46, v48 (F1), and v49 (F1)
   — no in-scope guarantee exists).** v39
   treated this as a "residual risk." v40 claimed it resolved via the **3-layer contract** (§3.4);
   **v42's F5 reassessment retracts that claim** and restores B3 as a genuine unresolved item:
   - **Layer 1 (pre-`repair()` check, v42-strengthened; v46 post-removal correction; v48 (F1) /
     v49 (F1) full removal-order model with separate named states):**
     `mutate_constrained`/`crossover_constrained` check legend count and **post-removal
     addable-copy capacity** **before** calling `repair()`: v49 (F1) models **every** `repair()`
     removal in exact order — out-of-pool deletion (genome.py:41–44), over-3 trim
     (genome.py:45–49), and the MAIN_MAX/target trims — into the post-removal deck state before
     measuring `required`, `addable`, and `freed_by_trim`, and no longer raises on an
     over-`MAX_COPIES` total (v46 — the trim is deterministic). `addable` (pool copies the refill
     gate can still add, genome.py:61) and `freed_by_trim` (copies released by the
     MAIN_MAX/target trims) are kept as **two separate named states** (v48's
     `addable += freed_by_trim` merge is removed), and the check is
     `addable + freed_by_trim >= required` (**v57 (F14/F16), canonicalised in v58 (F4):** the
     two terms are **disjoint** — `addable` is pre-existing headroom measured post-(a)+(b),
     `freed_by_trim` is headroom created by the step-(c) removals — and their sum is
     **exactly** the post-(c) addable count; the **single canonical 6-step definition** is the
     §3.2 F14 block (v58 (F4)); and this is the **identical** three-phase removal sequence
     that §13 gate 8 cites —
     out-of-pool deletion (genome.py:41–44) → over-3 trim, main-first (genome.py:45–49) →
     MAIN_MAX/target trims (genome.py:52–56)). If the deck is not repairable, they
     raise `InfeasibleDeckError(reason="pool_insufficient")` with the v49 detail keys
     (`required_copies, addable_copies, pool_size, main_after, side_after, main_target,
     side_target, freed_by_trim`) — with `addable_copies` and `freed_by_trim` as **separate
     fields** — a typed, predictable error, not an `AssertionError`. The operative condition
     is still `repair()`'s refill gate — it adds only while `_total(d, c) < 3` (genome.py:61) — so
     the operative capacity is `addable + freed_by_trim` measured on the **post-removal**
     state (v49 (F1) supersedes v48 (F1)'s merged-addable model, which superseded v46's
     post-removal model, which superseded v42 F5's pre-removal measurement, which in turn
     superseded v41's `len(pool)` check).
   - **Layer 2 (post-`repair()` validation in `_breed()`):** `_breed()` validates the child with
     `validate_deck(kid, self.db)`. If invalid, the child is not added and the loop retries (within
     the finite attempt budget).
   - **Layer 3 (typed exhaustion):** Budget exhausted → `InfeasibleDeckError(reason="breeding_exhausted")`.

   `AssertionError` from the constrained operators is **re-raised as-is** (unhandled defect, not
   silent infeasibility). The plan does **not** blanket-convert `AssertionError` to
   `InfeasibleDeckError`.

   **Why B3 is UNRESOLVED (honest, v42; v46 narrows the residual; v48 (F1) and v49 (F1) refine
   it further).** The three layers make the
   common infeasibility cases fail *typed and predictable* — and v49 (F1) corrects the layer-1
   capacity computation to the **full removal-order** state, so the predictable
   capacity-shortfall subset is measured on the same removals `repair()` itself performs, with
   `addable` and `freed_by_trim` kept as separate named states (check:
   `addable + freed_by_trim >= required`) — but they do **not** guarantee that
   every legitimate infeasibility is caught before `repair()`'s `assert`:
   - `repair()`'s refill is a **bounded (5000-iteration) random draw** (genome.py:57–62): in the
     (rare) case where addable capacity is *sufficient in count* but the random draws keep
     selecting already-maxed cards past the budget, `repair()` can still reach its `assert` for a
     legitimately-infeasible state.
   - `genome.py` is **out of the four-file manifest**, so the plan cannot change `repair()` to a
     typed contract without extending the manifest — which is not permitted in this milestone.
   - v41's RAM-limit claim was **inaccurate and is retracted**: `legal_pool()` (deckgen.py:10–14)
     *does* exclude RAM-over-limit cards, so that particular path is covered; the residual risk
     above (bounded random refill) remains.

   **Consequence:** the implementation-time verification requirement stands — the implementation
   must confirm (by test) that `mutate_constrained` and `crossover_constrained` never produce a
   child that reaches `repair()`'s `assert` for a *legitimate* infeasibility in the in-scope
   card-set, and any state found that does so requires a decision (extend the manifest to
   `genome.py`, or document the typed-failure path as accepted risk). Gate 8 (§13) is worded
   accordingly (assertion re-raised, not blanket-converted; no test asserts `AssertionError`
   never occurs). **Status: UNRESOLVED — the sole unresolved design item; B1 remains the sole
   pre-implementation blocker.**

4. **B4 — Test-count confirmation (v41: confirmed).** `pytest tests/test_optim.py --collect-only -q`
   reports **35 tests collected** across **28 test functions** (one `@pytest.mark.parametrize` ×8
   for sideboard sizes 0–7). This confirms the existing count in §10.1. The §10.3 totals (**57
   functions / 83 cases** = existing 28/35 + new 29/48 — v46 adds test #26; v49 F5 parametrises
   #26 into 4 cases; v51 F7 adds test #27 ×7; v52 F8 adds test #28 ×5; v54 F10 adds test #29 ×4) are therefore
   accurate. **Resolved in v39;
   re-confirmed in v41** (the stale "55 functions" carried from v39's own §10.3 figure was
   corrected to **53** in v41; v46 updates the totals to **54/64** as test #26 was added;
   v49 F5 updates them to **54/67** as test #26 is parametrised into 4 cases; v51 F7 updates
   them to **55/74** as test #27 (1 function / 7 cases) is added; v52 F8 updates them to **56/79** as test #28 (1 function / 5 cases) is added; v53 reconfirms **56/79** — F9 finalises the test #27 contract as the single `scenario` dimension without changing any collected count; v55 reconfirms **57/83** — F11 completes the test #29 contract and F12 corrects the stale "four most recent passes" wording, neither changing any collected count) —
   no longer a blocker.

5. **B5 — Cross-process determinism of unconstrained paths (baseline guard).** The existing
   `mutate()` and `crossover()` in genome.py use `rng.choice(list(d.main))` (list, not sorted) and
   `for name in set(pa) | set(pb)` (unordered set). These are the **baseline** behaviour. The
   Stage 1/2 comparison captures this baseline, so it is consistent. If a developer modifies the
   unconstrained paths, the baseline comparison will fail. This is **correct** behaviour (the
   comparison is a regression guard), but it means the unconstrained paths are **frozen** by the
   baseline harness.

6. **B6 — Level C full-run determinism NOT claimed.** The plan does **not** claim that a full
   optimiser run is deterministic. Level A (ordering within a path) and Level B (operator
   cross-process) are claimed for the constrained paths; Level C (full run) is **not** claimed
   because it depends on `time.time()`, ProcessPool scheduling, and the OS scheduler. `workers=1`
   is required for the comparisons that *are* claimed. This is stated honestly in §6.2.

---

## 13. Verdict (v59)

**NOT READY FOR IMPLEMENTATION.**

**PLAN ONLY.** This document is a plan, not an implementation. No source, test, data, historical
result, or checkpoint file has been modified. The optimiser has not been run. No readiness is
claimed from pseudocode alone.

**B2 is resolved** (cross-process determinism tests are inline; 4-file manifest preserved).
**B4 is confirmed** (`pytest --collect-only -q` reports 35 tests across 28 functions — matching
§10.1 exactly). **B1 is the sole remaining pre-implementation blocker**: the workspace is not a
Git repository and no verified source snapshot exists. Before any implementation begins, a
pre-change independently verifiable identity must be established — either a qualifying Git commit
+ clean tree (whose committed `SNAPSHOT_FILES` blobs match the recorded digests, v44 F2), or the
verified snapshot directory named by `PROVENANCE_SNAPSHOT` (the 3 `SNAPSHOT_FILES` +
`snapshot_manifest.json`, outside the working tree, v44 F1) — and Stage 2 **substantively
re-verifies** that evidence against the preserved snapshot/committed blobs (v43 F1; v44 F1/F2).
Both routes establish independently verifiable content identity and integrity, **not chronology** —
verification proves the preserved content, not *when* it was preserved; the pre-change character of
the evidence is a process requirement (the route must be established **before implementation begins**).
This is a process discipline requirement, not a code defect, and cannot be resolved by code
within the 4-file manifest.

**B3 is UNRESOLVED (v42 F5; v46 narrows the residual; refined further by v48 (F1) and v49 (F1))
— an honest residual-design item, not a pre-implementation blocker.** v49 (F1) corrects the
pre-`repair()` capacity check to the **full removal-order** model (§3.2, §4.2, §3.4): the
*predictable* capacity-shortfall subset is now measured against the exact removals `repair()`
itself performs, in order (out-of-pool deletion, genome.py:41–44; over-3 trim, genome.py:45–49;
MAIN_MAX/target trim), with `addable` (pool copies the refill gate can still add,
genome.py:61) and `freed_by_trim` (copies released by the MAIN_MAX/target trims) kept as
**two separate named states** (v48's `addable += freed_by_trim` merge is removed) and the check
being `addable + freed_by_trim >= required`; a shortfall is raised as a typed
`InfeasibleDeckError(reason="pool_insufficient")` **before** `repair()` is called, with
`addable_copies` and `freed_by_trim` reported as **separate detail fields**. Three failure modes
are now distinguished: (1) **predictable capacity shortfall** — the typed pre-check, never reaches
`repair()`; (2) **bounded 5000-iteration random refill** (genome.py:57–62) — a capacity-sufficient
state can still exhaust the refill guard; (3) an **unexpected `AssertionError`** (genome.py:63) —
re-raised as-is, never blanket-converted. But no in-scope absolute guarantee exists — `genome.py`
is out of the 4-file manifest, so `repair()` cannot be given a typed contract within this
milestone's scope — and the verdict acknowledges, rather than claims away, that a legitimate
infeasibility can still surface as an unhandled `AssertionError` (§12 B3).
B3 is tracked as the sole unresolved *design* item; it does **not** block the B1 gate.

**NOT READY FOR IMPLEMENTATION** until the following gates pass during the implementation pass:

1. **B1 process gate:** a pre-change independently verifiable identity is established **before
   implementation begins**: either (a) a qualifying Git commit + clean working tree (the commit's
   three `SNAPSHOT_FILES` blobs matching the recorded digests — v44 F2), or (b) the verified
   snapshot directory named by `PROVENANCE_SNAPSHOT` — the 3 `SNAPSHOT_FILES` +
   `snapshot_manifest.json`, outside the working tree (v44 F1). This is recorded in the Stage 1
   capture as `provenance_method` (verified at capture — v42 F3 — and **substantively re-verified
   by Stage 2 against the preserved evidence** — v43 F1; v44 F1/F2). **Both routes prove content
   identity and integrity, not chronology:** verification establishes that the *preserved* content
   is the pre-change content, not *when* it was preserved; without trusted external timestamp
   evidence, pre-change timing rests on the requirement above that the route be established
   **before implementation begins**, and if neither pre-change preservation route is established,
   implementation must not begin.
2. **B2 resolved:** the cross-process determinism tests are inlined into `tests/test_optim.py`
   (no 5th file); the 4-file manifest is preserved. *(Resolved in v39 — no longer a blocker.)*
3. **B4 confirmed:** `pytest tests/test_optim.py --collect-only -q` reports **28 existing
   functions / 35 existing cases** (35 tests collected). The new tests add **29 functions / 48
   cases** (total **57/83** — v46 adds test #26; v49 F5 parametrises #26 into 4 cases; v51 F7
   adds test #27 ×7; v52 F8 adds test #28 ×5; v54 F10 adds test #29 ×4; v55 (F11) completes the test #29 contract and v55 (F12) is editorial — no collected count changes).
   *(Confirmed in v39; test-section counts
   corrected in v40; the stale §12 B4 figure reconciled to 53 in v41; case totals corrected in
   v45; test totals updated in v46, again in v49 F5, again in v51 F7, and again in v52 F8 — no longer a blocker.)*
4. All 57 test functions / 83 test cases pass (28 existing + 29 new — v46 adds test #26; v49 F5 parametrises #26 into 4 cases; v51 F7 adds test #27 ×7; v52 F8 adds test #28 ×5; v54 F10 adds test #29 ×4; v55 (F11) completes the test #29 contract and v55 (F12) is editorial — no collected count changes).
5. Stage 1 is captured **before** the constrained code change is applied; Stage 2 comparisons all
   pass (unrestricted path unchanged; `genome.py` byte-identical — a regression/scope guard, not
   pre-change proof — v44 F3; `provenance_method` verified at capture **and substantively
   re-verified** against the preserved evidence — v43 F1; v44 F1/F2; configuration identity
   verified; `pythonhashseed` verified — v43 F2).
6. Stage 3 produces a genuinely constrained collection (population + HOF + best + initial) verified
   by `_verify_constrained_collection` (not just the best deck), with narrowed exception handling
   (`(ValueError, KeyError)` only) and explicit negative tests.
7. The `ScriptedRng` test double implements all methods in §9 with fail-loud exhaustion, strict
   validation (no silent defaults), `sample()` dedup by value equality,
   `ScriptedRngUnsupportedMethodError` for `shuffle()` / weighted `choices()`, and
   **v48 (F4) argument validation**: `sample()` validates `k` (int, not bool,
   `0 <= k <= len(seq)`); `choices()` validates `k` (int, not bool, `k >= 0` only —
   with-replacement, **no** `k <= len(pop)` bound; the erroneous v47 bound is removed);
   `randint()` validates both bounds (int, not bool) and `a <= b`; `randrange()` validates
   `n` (int, not bool, `n > 0`); `choice()` rejects empty `seq`. All checks raise
   `TypeError`/`ValueError` **before** consuming a scripted value and consume no
   queue/counter state on failure (per-method queues; no fallback).
8. `repair()` assertion contract (v40; v42 F5 addable-copy pre-check; v46 post-removal capacity correction;
   **v49 (F1) full `repair()` removal-order model with `addable` and `freed_by_trim` kept as
   separate named states, checked as `addable + freed_by_trim >= required`**): `AssertionError` from the constrained operators is **re-raised as-is** (unhandled
   defect, not silent infeasibility). Three failure modes are distinguished: (1) **predictable
   capacity shortfall** — the typed pre-check; (2) **bounded 5000-iteration random refill**
   (genome.py:57–62) — a documented B3 residual; (3) an **unexpected `AssertionError`**
   (genome.py:63) — re-raised as-is, never blanket-converted. Pre-`repair()` legality checks in
   `mutate_constrained`/`crossover_constrained` measure **post-removal addable copies** (pool cards
   whose post-removal `_total(d, c) < 3`, the exact refill gate at genome.py:61, computed on the
   deck state after `repair()`'s out-of-pool deletion and over-3 trim, genome.py:41–49) as the
   operative repairability condition and raise `InfeasibleDeckError(reason="pool_insufficient")`
   when post-removal `addable + freed_by_trim < required` (both states kept separate, v49 F1;
   **v57 (F14/F16), canonicalised in v58 (F4):** the two terms are **disjoint** and their
   sum is **exactly** the post-(c) addable count (the single canonical 6-step definition is
   the §3.2 F14 block — v58 (F4)), measured on the deck state after the **identical complete
   removal sequence** as §12 B3 — out-of-pool deletion (genome.py:41–44) → over-3 trim,
   main-first (genome.py:45–49) → MAIN_MAX/target trims (genome.py:52–56));
   an over-`MAX_COPIES` total is **not** a pre-check
   failure in v46 (the trim at genome.py:45–49 is deterministic).
   Post-`repair()` validation in `_breed()` rejects invalid children within a finite attempt budget
   (budget checked **before** parent selection — v42 F6). Budget exhaustion raises
   `InfeasibleDeckError(reason="breeding_exhausted")`. No test asserts that `AssertionError`
   never occurs; the contract is that it is **not converted** to a typed error. **B3 (UNRESOLVED,
   §12):** no in-scope absolute guarantee exists — this gate is worded accordingly (assertion
   re-raised, not blanket-converted; no test asserts `AssertionError` never occurs).
9. Cross-process determinism: same seed → same `key()` for constrained mutation and crossover
   across genuinely separate Python processes (Level A/B only; Level C not claimed), verified by
   `test_mutate_constrained_deterministic_across_processes` (§10.2#5) and
   `test_crossover_constrained_deterministic_across_processes` (§10.2#6).
10. `CheckpointIdentityError` uses the explicit constructor
   `__init__(self, message, *, reason="identity_mismatch", **details)`; all 8 rejection call sites
   are reconciled (§8.8); tests assert on `e.reason` and `e.details`.
 11. `PYTHONHASHSEED` policy (v40; v42 F2 policy; **v43 F2, retained in v44 — the pseudocode
     implements it**):
     Stage 1 and Stage 2 **genuinely launch the optimiser as a separate Python subprocess**
     (`_run_optimiser_subprocess`, §7.4) with `PYTHONHASHSEED="0"` in the child's `env` dict (set
     before process start, not inside the running process — the enforcement mechanism). The child's
     **first action** prints the seed it actually received; the parent, **after
     `subprocess.run(..., capture_output=True)` returns** (§7.4), checks the first line of the
     captured `stdout` and asserts it equals `PYTHONHASHSEED=0` **before** the rest of the
     run's output is accepted (Stage 1) or compared (Stage 2) (**v57 (F17)**); a mismatch
     fails with `AssertionError`, matching the §7.4/§7.5 pseudocode (the executable spec); and
     the §7.4 Git provenance subprocesses (`_git_commit`, `_git_clean`, `_reverify_git_commit`)
     are **not** optimizer launches — they inherit the ambient environment and require **no**
     `PYTHONHASHSEED` pinning.
     The value is recorded in the Stage 1 capture as `"pythonhashseed"`; Stage 2 **actively
     rejects** a missing, malformed, or mismatched recorded value. In-process execution of Stage 1
     or Stage 2 is a policy violation and the v43 harness never does it. This controls one
     cross-process variation source (hash randomization); full optimiser determinism (Level C) is
     still not claimed.

v44 corrects the **three genuine v43 findings** (§11 correction table): F1 substantive snapshot
re-verification (`_reverify_snapshot` now re-proves the manifest's structure, per-file digests,
and the capture's recorded digests against the preserved directory — not merely the manifest
file's hash), F2 blob-level Git re-verification with the commit-timing process gate (`git show
<sha>:<path>` blobs must match the recorded digests; a post-implementation commit with a clean
tree does not thereby become a valid baseline), and F3 the `genome.py` detection-claim correction
(its byte-identity check is a regression/scope guard, not independent proof that Stage 1 ran
pre-change). v43's two corrections (of v42) — identity-based provenance re-verification and
genuinely subprocess-based Stage 1/2 launches (`PYTHONHASHSEED="0"` in the child's `env` dict,
child self-reports the seed as its first action, parent asserts before accepting/comparing,
Stage 2 actively rejects a missing/malformed/mismatched `pythonhashseed`) — are retained in §11b
and made **substantive** by v44 F1/F2. The seven v42 corrections (of v41) are retained in §11c,
the v40→v41 corrections in §11d, the v39→v40 corrections in §11e, and the v38→v39 corrections in
§11f, the v44→v45 corrections in §11g, the v45→v46 corrections in §11h, the v46→v47
corrections in §11i, and the v47→v48 corrections in §11j, for reference; no
previously-rejected defect has been reintroduced.
The 4-file manifest is unchanged, `genome.py` remains untouched, and every sound v43 (and earlier
v42/v41/v40/v39/v38/v37/…) decision is retained. v45's count reconciliation (§11g), v46's
post-removal capacity correction (§11h), v47's three targeted corrections (§11i), and v48's
six targeted corrections (§11j) are four earlier correction passes, each retained as a correction
— not a rewrite — of the plan.
The verdict is **NOT READY FOR IMPLEMENTATION**
until **B1 is satisfied** (the user independently preserves the verified pre-change snapshot
directory, or establishes a qualifying Git commit + clean tree) and the remaining implementation
gates pass. B2 and B4 are resolved; **B3 is UNRESOLVED** (the sole unresolved design item, §12);
**B1 is the sole pre-implementation blocker**.

---

## Preservation statement (v59)

This plan (v59) is the **authoritative correction** of the v58 plan (which itself corrected the v57 plan, which itself corrected the v56 plan, which itself corrected the v55 plan, which itself corrected the v54 plan, which itself corrected the v53 plan); the v58 plan file is preserved unchanged as the recovery point, and the v57, v56, v55, and v54 plan files remain preserved unchanged as prior recovery points. The v58→v59 corrections (F1 — `_sha256_of()` now resolves both relative and absolute candidates before enforcing project-root containment, closing `..` and symlink escapes; F2 — `_snapshot_root()` distinguishes truly unset/empty environment values from `.`/`./` and absolute filesystem roots, with three new cases; F6 — adds a failed-Stage-2-run regression test proving no post-hashes file is left behind; F10 — adds the already-implemented `random()` method to the required constrained-path `ScriptedRng` subset) are recorded in §11u alongside the frozen §11t. The v56→v57 corrections (F14 — the §3.2 `addable`/`freed_by_trim` definitions clarified as disjoint, with the exactness argument and both worked examples verified against `repair()`; F15 — the current-document self-references updated from v55 to v57; F16 — §12 B3 and §13 gate 8 aligned on the identical complete removal sequence with the F14-established quantities; F17 — §5.3's `SystemExit` reconciled to the pseudocode's `AssertionError`, the seed-verification timing clarified, and the Git provenance subprocesses disambiguated from the optimizer launches) are recorded in §11s alongside the frozen §11–§11r. The v57→v58 corrections (F1–F10 — **a new numbering series, distinct from the v44–v57 F1–F17 lineage cited throughout this document**; F1 CWD-independent `_sha256_of()`; F2 absolute-only `PROVENANCE_SNAPSHOT`; F3 single-result `_establish_provenance()` reused by Stage 1; F4 canonical 6-step capacity definition (no formula change); F5 required `initial` key on constrained checkpoints; F6 `stage2_post_hashes.json` written only after the run; F7 CLI flag-count reconciliation; F8 chronology wording verification; F9 `TypeError` (not `AttributeError`) in test #14/N6; F10 `ScriptedRng` required-method-subset scope) are recorded in §11t alongside the frozen §11–§11s. The v55→v56 correction (F13 — the §7.4 `_establish_provenance()` helper now calls `_git_commit()` exactly once on the successful Git path, reusing that SHA for all three `git show` calls) is recorded in §11r alongside the frozen §11–§11q. The v54→v55 corrections (F11 — the test #29 `_establish_provenance()` parametrised case now exercises the real helper path, including its calls to `_git_commit()` and `_git_clean()`, with the complete ordered per-case command lists and `cwd=_PROJECT_ROOT` asserted for every provenance Git subprocess; F12 — the stale "four most recent passes" temporal wording corrected to "four earlier correction passes") are recorded in §11q alongside the frozen §11–§11p. The v53→v54 correction (F10 — the five §7.4 provenance Git subprocess call sites are now pinned to the project root with an explicit `cwd=_PROJECT_ROOT`, and test #29 `test_git_provenance_subprocesses_anchored_to_project_root` (one function, four per-helper cases, run with the CWD outside the project root) asserts `cwd=_PROJECT_ROOT` and the exact command list for every provenance Git subprocess) is recorded in §11p alongside the frozen §11–§11o. The v52→v53 correction (F9 — the row-27 single-`scenario`-dimension contract: exactly one parameterised dimension named `scenario` with 7 values, each value self-configuring its own mocked `subprocess.run` response, and no second, four-value, parametrised fixture) is recorded in §11o alongside the frozen §11–§11n. The v51→v52 corrections (F8, F9) are recorded in §11n alongside the frozen §11–§11m. The v50→v51 corrections (F6 re-stated, F7 new) are recorded in §11m alongside the frozen §11–§11l. The v49→v50 corrections (F5, F6, and scope wording) are recorded
in §11l alongside the frozen §11k. The v48→v49 corrections (F1, F5, F6, B3/gate-8, and the
precedence statement) are recorded in §11k alongside the frozen §11j. The following
preservation constraints are binding on the implementation:

1. **Four-file implementation manifest.** The implementation may modify **only** these files:
   - `src/ctcg/optim/optimiser.py`
   - `src/ctcg/optim/__init__.py`
   - `tests/test_optim.py`
   - `tests/baseline_harness.py`
   
   No other file in the repository may be created, modified, or deleted by the implementation.

2. **`genome.py` unmodified.** `src/ctcg/optim/genome.py` is **out of scope** and must remain
   **byte-identical** after the implementation. `repair()` lives in `genome.py`
   (`src/ctcg/optim/genome.py`), **not** in `optimiser.py` (v50 scope clarification). The new
   constrained functions (`mutate_constrained`, `crossover_constrained`, `_breed`,
   `_random_free_legends`) live in `optimiser.py` per the manifest and call `repair()` from
   `genome.py` (unchanged). The Stage 1/2 harness records and checks `genome.py`'s SHA-256 as a
   **regression/scope guard** (v44 F3) — it guards against accidental modification of the
   out-of-scope file and confirms the scope boundary holds; it is **not** independent proof of
   chronology (v50 scope wording).

3. **`ScriptedRng` contract.** The test double in `tests/test_optim.py` (or `tests/baseline_harness.py`)
   implements the §9 contract: fail-loud exhaustion (`ScriptedRngExhaustedError`), strict value
   validation, `sample()` dedup by value equality, `ScriptedRngUnsupportedMethodError` for
   `shuffle()` / weighted `choices()`, and the v48 (F4) argument-validation checks (gate 7, §13).

4. **Level A/B determinism only.** No Level C (full-run) determinism is claimed. The
   cross-process determinism tests (gate 9, §13) verify that `mutate_constrained` and
   `crossover_constrained` produce the same `key()` for the same seed and scripted RNG queue
   across genuinely separate Python processes.

5. **B1 process gate.** Implementation must **not begin** until the user independently establishes
   a verified pre-change identity (Git commit + clean tree, or verified snapshot directory named
   by `PROVENANCE_SNAPSHOT`). This is a process requirement, not a code defect, and cannot be
   resolved by code within the 4-file manifest.

6. **B3 UNRESOLVED.** The v49 (F1) separate-states model (`addable` and `freed_by_trim` kept
   distinct, checked as `addable + freed_by_trim >= required`) narrows the predictable
   capacity-shortfall subset; the bounded 5,000-iteration random refill residual (genome.py:57–62)
   and the unexpected `AssertionError` (genome.py:63) remain documented. No in-scope absolute
   guarantee exists; the plan does not claim away this residual. B3 is UNRESOLVED and separate
   from B1 (the sole hard pre-implementation blocker).

7. **Test totals (v59).** 32 new test functions / 56 new test cases; 60 functions / 91 cases
   total (28 existing + 32 new — v46 adds test #26; v49 F5 parametrises #26 into 4 cases; v51 F7
   adds test #27 ×7; v52 F8 adds test #28 ×5; v54 F10 adds test #29 ×4; v55 (F11) completes the
   test #29 contract and v55 (F12) is editorial — no collected count changes; v58 (F1) adds
   test #31 ×1 (CWD-independent `_sha256_of`), v58 (F2) extends the snapshot-root test (row 29)
   from 5 to 7 cases, v58 (F5) adds checkpoint function 9 ×1; **v59 (F2) extends row 29
   from 7 to 10 cases, and v59 (F6) adds test #32 ×1** (missing-`initial`-key
   rejection, non-destructive)** — §10.2 renumbering: the 9-function checkpoint suite is rows
   15–23, former rows 23–29 are 24–30, and the new F1 CWD test is row 31; no extended test is
   double-counted). The existing 28 functions / 35 cases in `tests/test_optim.py` are unchanged.