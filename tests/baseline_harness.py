"""Milestone 1C staged baseline harness — Stage 1 (v59 §7, the executable spec).

Stage 1 captures the current UNRESTRICTED optimiser output, run as a SEPARATE
subprocess with PYTHONHASHSEED fixed in the child's environment; the child
self-reports the seed it received as its FIRST action and the parent asserts
the value before the capture is written (v43 F2 / §5.3). Provenance is
established and verified AT CAPTURE (v42 F3; v44 F1/F2; v58 F3): a method is
recorded only when its evidence verifies now. The output directory is
immutable once created (overwrite refused).

Stage 1 is independently invocable and must be run before the constrained code
change (v59 §7.7). Stage 2 re-runs the unrestricted optimiser with post-change
code and compares its deterministic outputs against the Stage 1 capture
(v59 §7.5): it actively rejects an empty provenance_method or a
missing/mismatched pythonhashseed, and performs the provenance method check,
backing check, independent re-verification, and the genome.py scope guard
itself — it does not trust Stage 1's claims. Stage 3 (the genuinely
constrained run) is a later stage, deliberately in-process (v43 F2 applies to
Stages 1/2 only), and independently invocable (v59 §7.6, §7.7).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from collections import namedtuple
from pathlib import Path

HASHSEED = "0"   # v43 F2 / §5.3: fixed PYTHONHASHSEED for all Stage 1/2 subprocess launches

_PROJECT_ROOT = Path(__file__).resolve().parents[1]  # this file is tests/baseline_harness.py; the project root is its grandparent (v52 F8; CWD-independent)

SNAPSHOT_FILES = (                          # the exact 3-file provenance snapshot (v42 F7)
    "src/ctcg/optim/genome.py",
    "src/ctcg/optim/optimiser.py",
    "src/ctcg/optim/__init__.py",
)
_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")   # v44 F1: digest format check

ProvenanceResult = namedtuple("ProvenanceResult",
                              ["method", "sha", "clean", "snapshot_hash", "digests"])


def baseline_config(seed: int, population: int, generations: int, out_dir: Path) -> dict:
    """The single shared configuration for Stages 1 and 2 (v59 §7.3). Stage 2 will verify
    the Stage 1 capture's config against this definition (configuration identity)."""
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
    """Verify that the Stage 1 capture config matches the current config (v59 §7.3).
    Raises AssertionError on any mismatch (configuration-identity failure)."""
    for key in ("seed", "population", "offspring", "generations", "format", "agent",
                "gauntlet", "matches", "holdout", "holdout_matches", "holdout_interval",
                "HOF_size", "workers"):
        if capture_config.get(key) != current_config.get(key):
            raise AssertionError(
                f"Configuration identity FAILED: {key} "
                f"stage1={capture_config.get(key)!r} current={current_config.get(key)!r}")


def _optimiser_cli(cfg_dict: dict, out_dir: Path) -> list[str]:
    """Translate the shared configuration (§7.3) into the real CLI flags of optimiser main()
    (optimiser.py:314-344, which defines 19 flags). The harness passes the 15 flags that
    carry the shared configuration values; the 4 optional flags with defaults (--resume,
    --seed-decks, --benchmark-decks, --no-paired-report) are correctly omitted (v58 F7).
    No new CLI flag is invented."""
    return ["--data", str(_PROJECT_ROOT / "data"),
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
    """v43 F2 (§5.3, points 5-6): run the optimiser as a SEPARATE Python subprocess with
    PYTHONHASHSEED fixed in the child's environment (set via the env dict before process
    start, so the interpreter actually reads it). The child's FIRST action reports the seed
    it actually received; the parent asserts the value (after subprocess.run returns) before
    the run's output may be accepted. In-process execution of Stage 1 is a policy violation:
    it is indistinguishable from a run whose hash seed was never fixed."""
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
    """SHA of the current HEAD, or "" if not inside a Git repository.
    v54 (F10): pinned to the project root with an explicit cwd=_PROJECT_ROOT."""
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"],
                              capture_output=True, text=True, check=True,
                              cwd=_PROJECT_ROOT).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return ""


def _git_clean() -> bool:
    """True only when the working tree has no uncommitted changes (tracked or untracked).
    v54 (F10): pinned to the project root with an explicit cwd=_PROJECT_ROOT."""
    try:
        r = subprocess.run(["git", "status", "--porcelain"],
                           capture_output=True, text=True, check=True,
                           cwd=_PROJECT_ROOT)
        return r.stdout.strip() == ""
    except (OSError, subprocess.CalledProcessError):
        return False


def _sha256_of(rel_path: str) -> str:
    """SHA-256 of an in-tree file (v58 F1; v59 F1). Relative paths are anchored to
    _PROJECT_ROOT, never the process CWD; the candidate is resolved for BOTH relative and
    absolute inputs and the resolved target must be inside the project root, so `..`
    traversal and symlink escapes cannot read an out-of-tree file. A missing file raises
    FileNotFoundError; an unreadable file raises PermissionError; an outside target raises
    ValueError — fail-loud, never a silent digest of the wrong file."""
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


def _snapshot_root() -> Path | None:
    """Root directory of the independently preserved snapshot, named via PROVENANCE_SNAPSHOT.
    None when the variable is absent or EXACTLY empty (do not use Path.name as an emptiness
    test: Path('.') and Path('/') both have an empty name — v59 F2). A RELATIVE value,
    including '.'/'./', raises ValueError (v58 F2: fail-loud, never resolved against the
    process CWD — the evidence must be independent of where the harness is invoked). The
    root must be an existing directory OUTSIDE the project root (v44 F1 point 1; v52 F8:
    the in-tree test is anchored to _PROJECT_ROOT, so the verdict is CWD-independent)."""
    raw = os.environ.get("PROVENANCE_SNAPSHOT")
    if raw is None or raw == "":
        return None
    p = Path(raw)
    if not p.is_absolute():
        raise ValueError(
            "PROVENANCE_SNAPSHOT must be an ABSOLUTE path (got relative "
            f"{p!s}); a relative snapshot root is CWD-dependent and is not independent "
            "evidence")
    root = p.resolve()
    try:
        root.relative_to(_PROJECT_ROOT)   # inside (or equal to) the project root (v52 F8)
    except ValueError:
        return root if root.is_dir() else None
    return None


def _snapshot_hash() -> str:
    """SHA-256 of the preserved snapshot manifest file (<PROVENANCE_SNAPSHOT>/snapshot_manifest.json),
    or "" when absent. Stage 2 (v44 F1 point 5) requires this to equal the manifest's
    recomputed hash and to be non-empty when provenance_method is 'verified_snapshot'."""
    root = _snapshot_root()
    if root is None:
        return ""
    m = root / "snapshot_manifest.json"
    if not m.is_file():
        return ""
    return hashlib.sha256(m.read_bytes()).hexdigest()


def _manifest_ok(manifest) -> str:
    """v44 F1 (points 2-3): the manifest is a JSON object containing EXACTLY the 3 snapshot
    files (no missing, no extra entries), each with a valid lowercase 64-hex SHA-256 digest.
    Returns "" when the structure is sound, otherwise an error string."""
    if not isinstance(manifest, dict):
        return "the snapshot manifest is not a JSON object mapping path -> digest"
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


def _crlf_digest_variants(data: bytes) -> list[str]:
    """v51 (M1C Defect B), now genuinely symmetric: the SHA-256 hexdigests of `data`
    under BOTH canonical line-ending encodings, regardless of which one `data` is in.
    The LF-normalised bytes are derived by replacing CRLF with LF (no other content
    altered); the CRLF representation is the same LF-normalised text with every LF
    upgraded to CRLF. Hashes of BOTH representations are returned (a single digest
    when `data` has no line endings, so both representations coincide). With
    `core.autocrlf=true` and no `.gitattributes`, committed blobs are LF while the
    working tree is CRLF, so an LF-recorded digest and a CRLF-recorded digest of the
    SAME content must both verify. A genuine content difference matches NEITHER
    variant, so the check stays fail-closed. Applied ONLY at the two blob-digest
    comparison sites (_reverify_git_commit and _establish_provenance); all other
    hash sites are untouched."""
    lf = data.replace(b"\r\n", b"\n")
    variants = [hashlib.sha256(lf).hexdigest()]
    crlf = lf.replace(b"\n", b"\r\n")
    if crlf != lf:
        variants.append(hashlib.sha256(crlf).hexdigest())
    return variants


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
         blob whose SHA-256 equals the capture's recorded pre-change digest
         for that file (v51 M1C Defect B: the recorded digest may be under
         EITHER canonical line ending — LF or CRLF — of the same content; a
         genuine content difference matches neither). The committed blob —
         not the current working-tree file — is what establishes pre-change
         identity, and the Stage 1 hashes must match the committed file identities.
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
        blob = _crlf_digest_variants(r.stdout)   # v51 (M1C Defect B): LF/CRLF-tolerant, fail-closed
        rec = recorded_digests.get(rel)
        if not (isinstance(rec, str) and _SHA256_RE.match(rec)):
            return f"the capture's recorded digest for {rel} is malformed: {rec!r}"
        if rec not in blob:
            return (f"committed {rel} at {recorded_sha[:12]}… does not match the "
                    f"capture's recorded pre-change digest (recorded={rec[:16]}… "
                    f"committed={blob[0][:16]}…)")
    return ""


def _validate_out_dir_location(out_dir: Path) -> None:
    """v48 F6 / v50 F6 / v51 F6: out_dir is validated against a project root established
    INDEPENDENTLY of Git (a missing or failing repository can never bypass the check), and
    must not fall inside the provenance snapshot directory — that exclusion runs FIRST,
    unconditionally, independent of Git state (writing stage outputs into the preserved
    pre-change evidence would corrupt exactly the evidence Stage 2 re-verifies).

    The location check is on the *location*, not on existence: the path is resolved with
    resolve() (symlinks judged by their resolved target); a non-existent path is allowed
    only when its resolved location is safe; an existing NON-EMPTY directory is rejected by
    the stage's non-empty guard, not by this check. Runs at stage entry, BEFORE any output
    write. Three situations, distinguished from one another, all fail-closed for in-root
    locations (there is NO fail-open fallback); every Git subprocess call passes an explicit
    cwd=project_root (v51 F6), so the Git-state determination is made AT the project root,
    never at the process CWD:
      SITUATION 1 — repository positively detected (git rev-parse --show-toplevel rc 0):
          in-root accepted ONLY on `git check-ignore -q` success (rc 0); ANY failed
          check-ignore (rc != 0, or an execution failure) REJECTS; outside is accepted
          (subject to the snapshot exclusion).
      SITUATION 2 — 'not a repository' POSITIVELY established: the probe returns non-zero
          AND its stderr carries Git's own 'not a git repository' diagnostic (matched
          case-insensitively). A bare non-zero return code is NOT a positive establishment.
          In-root REJECTS (limitation stated); outside is accepted.
      SITUATION 3 — Git UNAVAILABLE (execution failure) / unexpected non-zero WITHOUT the
          positive no-repo diagnostic: this is NOT proof of 'no repository'; an ambiguous
          outcome is classified HERE, never in Situation 2. The independent project-root
          check still applies: in-root REJECTS. Situations 2 and 3 are DISTINCT states,
          reported with DISTINCT messages.
    Raises FileExistsError if the location is invalid."""
    resolved = out_dir.resolve()
    # (0) Snapshot exclusion — unconditional, runs FIRST, independent of Git state.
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
    # Project root established INDEPENDENTLY of Git (v50 F6).
    project_root = _PROJECT_ROOT
    inside_root = False
    try:
        resolved.relative_to(project_root)
        inside_root = True
    except ValueError:
        inside_root = False
    if not inside_root:
        # Outside the project root (situation 1/2/3 'outside'): accepted — subject only to
        # the snapshot exclusion above, which has already run unconditionally.
        return
    # Inside the project root: the location must be PROVEN git-ignored, and the Git state
    # must be classified so that a fail-open pass can never occur.
    try:
        probe = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            capture_output=True, text=True,
            cwd=project_root)
    except OSError:
        # SITUATION 3: the Git executable itself was unavailable (execution failure).
        raise FileExistsError(
            f"Stage output directory {out_dir} is inside the project root {project_root} "
            f"and ignore could not be proven because the Git executable was unavailable "
            f"(an execution failure, NOT a 'not a repository' determination). Place the "
            f"output directory outside the project root, or make Git available and "
            f"git-ignore the directory.")
    if probe.returncode == 0:
        # SITUATION 1: a repository IS positively detected — prove ignore via check-ignore.
        try:
            r = subprocess.run(
                ["git", "check-ignore", "-q", str(resolved)],
                capture_output=True, text=True,
                cwd=project_root)
        except OSError:
            # ANY failed check-ignore (here: an execution failure) REJECTS — fail-closed.
            raise FileExistsError(
                f"Stage output directory {out_dir} is inside the project root "
                f"{project_root} and not proven git-ignored (git check-ignore could not be "
                f"executed). Place the output directory outside the project root or add it "
                f"to .gitignore.")
        if r.returncode != 0:
            # A failed check-ignore is NOT proof of ignore — REJECTED (fail-closed).
            raise FileExistsError(
                f"Stage output directory {out_dir} is inside the project root "
                f"{project_root} and not proven git-ignored (git check-ignore failed). "
                f"Its generated files would appear as untracked entries and fail the "
                f"clean-tree check. Place the output directory outside the project root "
                f"or add it to .gitignore.")
        return  # proven ignored — OK
    # Classify the non-zero probe.
    stderr_lower = (probe.stderr or "").lower()
    if "not a git repository" in stderr_lower:
        # SITUATION 2: Git ran and positively reported 'not a git repository'.
        raise FileExistsError(
            f"Stage output directory {out_dir} is inside the project root {project_root} "
            f"and there is no Git repository here to prove ignore; an in-root output "
            f"location cannot be proven safe (limitation stated). Place the output "
            f"directory outside the project root, or run inside a git-ignored location "
            f"under a repository.")
    # SITUATION 3: unexpected non-zero WITHOUT the positive no-repo diagnostic —
    # an AMBIGUOUS failure, NOT proof of no-repo, NEVER classified as Situation 2.
    raise FileExistsError(
        f"Stage output directory {out_dir} is inside the project root {project_root} and "
        f"the Git state is ambiguous (git rev-parse failed unexpectedly and did NOT report "
        f"'not a git repository'); ignore could not be proven (an ambiguous Git failure, "
        f"NOT a 'not a repository' determination). Place the output directory outside the "
        f"project root.")


def _establish_provenance() -> ProvenanceResult:
    """v42 F3 + v44 F1 (point 7) + v58 (F3): actively establish the pre-change identity at
    Stage 1 and return ONE complete ProvenanceResult (method, sha, clean, snapshot_hash,
    digests); Stage 1 reuses it verbatim — it must not re-query _git_commit(),
    _git_clean(), _snapshot_hash(), or _sha256_of() (no redundant provenance query).
    Methods:
      "git_commit"        — a Git commit exists AND the working tree is clean, AND the
                            commit's blobs for the 3 SNAPSHOT_FILES hash to the in-tree
                            digests (v44 F2). The successful Git path is exactly five
                            subprocess calls (v56 F13: one rev-parse, one status, three
                            git show).
      "verified_snapshot" — a preserved snapshot OUTSIDE the tree passes the structure
                            check (EXACTLY the 3 files, valid digests), its preserved files
                            match the manifest digests, AND the manifest digests match the
                            IN-TREE file digests right now (v44 F1 point 7: 'verified' is
                            enforced at capture against the tree Stage 1 is about to run).
      ""                  — neither established. Stage 2 would ACTIVELY REJECT a capture
                            whose provenance_method is "".
    A method is returned only when its evidence verifies NOW — never on the strength of a
    field's non-emptiness. Stage 2 independently REPEATS the equivalent verification against
    the preserved evidence (v43 F1; v44 F1 point 8 / v44 F2); it does not trust this
    function's result."""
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
            if digests[rel] not in _crlf_digest_variants(r.stdout):   # v51 (M1C Defect B): LF/CRLF-tolerant, fail-closed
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
            # NOTE: v59 §7.4 line 2312 reads `if not _manifest_ok(manifest):`, but
            # _manifest_ok's own contract (v59 §7.4, its docstring and body: "Returns
            # '' when the structure is sound, otherwise an error string") plus the
            # Stage 2 call site `err = _manifest_ok(manifest); if err: return err`
            # both define '' = SUCCESS. The `not` in the v59 line-2312 snippet is
            # inverted (it would reject a sound manifest and accept a broken one).
            # The correct check — return the empty method only when an error
            # (non-empty string) is present:
            if _manifest_ok(manifest):
                return ProvenanceResult("", sha, clean, snap_hash, digests)
            ok = True
            for rel in SNAPSHOT_FILES:
                fpath = root / rel
                if not fpath.is_file():
                    ok = False
                elif hashlib.sha256(fpath.read_bytes()).hexdigest() != manifest[rel]:
                    ok = False
                # v44 F1 point 7: the SAME digests must also match the in-tree files right
                # now — the capture records exactly these in-tree digests, so Stage 2's
                # later 'capture digest == manifest digest' check is a check against the
                # pre-change tree, not against itself.
                elif digests[rel] != manifest[rel]:
                    ok = False
            if ok:
                # v58 (F3): the manifest hash is part of the complete result (a file read,
                # not a provenance Git subprocess).
                return ProvenanceResult("verified_snapshot", sha, clean, snap_hash, digests)
    return ProvenanceResult("", sha, clean, snap_hash, digests)


def stage1(out_dir: Path, seed: int, population: int, generations: int) -> None:
    """Capture the current unrestricted optimiser output (v59 §7.4). MUST be run BEFORE the
    constrained code change is applied. The output directory is immutable once created
    (overwrite refused). Stage 1 runs the optimiser as a separate Python subprocess with
    PYTHONHASHSEED fixed in the child's environment (v43 F2); the child-reported seed is
    verified before the capture below is written. Provenance is established ONCE and the
    complete result is reused (v58 F3)."""
    out_dir = Path(out_dir)
    if out_dir.exists() and any(out_dir.iterdir()):
        raise FileExistsError(f"Stage 1 output directory {out_dir} is not empty; refusing to overwrite.")

    # v47 (F3) / v50 (F6) / v51 (F6): out_dir location check — outside the project root
    # (independent of Git) or proven git-ignored, and outside the provenance snapshot
    # directory; fail-closed; runs before any output write (the non-empty guard above is
    # the other pre-write guard).
    _validate_out_dir_location(out_dir)

    # v39: use the shared configuration (see §7.3).
    cfg_dict = baseline_config(seed, population, generations, out_dir)

    _run_optimiser_subprocess(cfg_dict, out_dir)

    # Capture: best_deck hash, normalised report.md, holdout + baseline fields.
    best = json.loads((out_dir / "best_deck.json").read_text(encoding="utf-8"))
    report = (out_dir / "report.md").read_text(encoding="utf-8")
    # Normalise: strip generation-specific timing (seconds) for comparison stability.
    report_norm = re.sub(r'\((\d+\.\d+)s\)', '({seconds}s)', report)
    best_deck_hash = hashlib.sha256(json.dumps(best["best_deck"], sort_keys=True).encode()).hexdigest()

    # Source PROVENANCE (not a parity requirement): record all three files at capture time.
    # genome.py is the out-of-scope file whose hash Stage 2 must match (regression/scope
    # guard, v44 F3); the other two are pre-change provenance records (never compared to
    # post-change files to 'prove' anything — v44 F3).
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
            # v39/v42 F3: provenance method is EXPLICIT — one of "git_commit",
            # "verified_snapshot", or "" (Stage 2 actively rejects "").
            "provenance_method": prov.method,
            "git_commit": prov.sha,               # "" if no git repo (full 40-hex SHA-1); v58 (F3): reused, not re-queried
            "working_tree_clean": prov.clean,     # False if the tree has uncommitted changes; v58 (F3): reused
            "snapshot_hash": prov.snapshot_hash,  # SHA-256 of the manifest file ("" when absent); v58 (F3): reused
            # v44 F3: the 3 recorded pre-change source digests, all from prov.digests
            # (computed once inside _establish_provenance — v58 F3), not fresh calls here.
            "genome_sha256": prov.digests["src/ctcg/optim/genome.py"],        # out-of-scope: regression/scope guard
            "optimiser_sha256": prov.digests["src/ctcg/optim/optimiser.py"],  # in-scope: pre-change provenance record
            "init_sha256": prov.digests["src/ctcg/optim/__init__.py"],        # in-scope: pre-change provenance record
        },
    }
    (out_dir / "stage1_capture.json").write_text(json.dumps(capture, indent=2), encoding="utf-8")
    print(f"Stage 1 capture written: {out_dir / 'stage1_capture.json'}")
    print(f"  provenance_method  = {prov.method!r}")
    print(f"  git_commit         = {prov.sha!r}")
    print(f"  working_tree_clean = {prov.clean!r}")
    print(f"  snapshot_hash      = {prov.snapshot_hash!r}")
    print(f"  genome_sha256      = {prov.digests['src/ctcg/optim/genome.py']}")
    print(f"  optimiser_sha256   = {prov.digests['src/ctcg/optim/optimiser.py']}")
    print(f"  init_sha256        = {prov.digests['src/ctcg/optim/__init__.py']}")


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
    # compared. In-process execution is not permitted for Stage 2 either. (The Git
    # provenance subprocesses above are excluded from the env pinning — v57 F17.)
    _run_optimiser_subprocess(cfg_dict, out_dir)
    # v58 (F6): write the post-hashes file ONLY after the run completed (the `post` dict
    # holds the pre-run values computed in step (b)); a failed run leaves no file.
    (out_dir / "stage2_post_hashes.json").write_text(json.dumps(post, indent=2), encoding="utf-8")

    best = json.loads((out_dir / "best_deck.json").read_text(encoding="utf-8"))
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


def _verify_constrained_collection(decks: list[dict], mandatory_fullnames: list[str], db) -> list[str]:
    """Verify EVERY deck in a constrained collection (v59 §7.6 shared helper — single source of
    truth for Stage 3 and the §10 row-9 tests). Returns a list of human-readable failure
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
    from ctcg.cards import validate_deck
    from ctcg.cards.deckio import deck_from_dict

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


def stage3(out_dir: Path, seed: int, population: int, generations: int, legends: list[str]) -> None:
    """Run the constrained optimiser in-process and verify the ENTIRE constrained collection
    (population, HOF, best, initial) with the shared helper. This is NOT a relabelled
    unrestricted run: Config(mandatory_legends=...) dispatches to the constrained paths
    (v59 §7.6). Deliberately in-process (v43 F2 scope note): only an in-process run
    exposes opt.population / opt.hof / opt.initial directly for verification."""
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
    mand_fullnames = list(opt.mandatory)             # exact Card.full_name list (resolved by the Optimiser)

    # Gather the FULL constrained collection from the in-process Optimiser.
    from ctcg.cards.deckio import deck_to_dict       # deckio.py:9-10 (unmodified)
    best = json.loads((out_dir / "best_deck.json").read_text(encoding="utf-8"))
    # v42 (F4): opt.population / opt.hof / opt.initial hold Deck objects, NOT dicts —
    # the helper consumes dicts only. Convert each entry with deck_to_dict (the same
    # conversion _save_generation uses) so all four collections have the uniform
    # {legends, main, sideboard} shape.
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


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(
        description="Milestone 1C staged baseline harness (v59 §7) — Stage 1 capture, Stage 2 "
                    "re-run/comparison, and Stage 3 genuinely constrained in-process run")
    sub = ap.add_subparsers(dest="stage", required=True)
    s1 = sub.add_parser("stage1",
                        help="pre-implementation capture (MUST be run before the constrained code change)")
    s1.add_argument("--out", required=True,
                    help="output directory (outside the project root or proven git-ignored; empty or absent)")
    s1.add_argument("--seed", type=int, required=True)
    s1.add_argument("--population", type=int, required=True)
    s1.add_argument("--generations", type=int, required=True)
    s2 = sub.add_parser("stage2",
                        help="post-implementation re-run + comparison vs Stage 1 (reads stage1_capture.json; "
                             "MUST NOT proceed unless provenance re-verifies and genome.py is unchanged)")
    s2.add_argument("--stage1", required=True,
                    help="Stage 1 output directory (must contain stage1_capture.json)")
    s2.add_argument("--out", required=True,
                    help="output directory (outside the project root or proven git-ignored; empty or absent)")
    s2.add_argument("--seed", type=int, required=True)
    s2.add_argument("--population", type=int, required=True)
    s2.add_argument("--generations", type=int, required=True)
    s3 = sub.add_parser("stage3",
                        help="genuinely constrained in-process run + full-collection verification "
                             "(population, HOF, best deck, initial population; independent of Stages 1/2)")
    s3.add_argument("--out", required=True,
                    help="output directory (outside the project root or proven git-ignored; empty or absent)")
    s3.add_argument("--seed", type=int, required=True)
    s3.add_argument("--population", type=int, required=True)
    s3.add_argument("--generations", type=int, required=True)
    s3.add_argument("--legends", required=True, nargs="+", metavar="LEGEND",
                    help="1-3 mandatory Legends (card ids or full names)")
    a = ap.parse_args(argv)
    if a.stage == "stage1":
        stage1(Path(a.out), a.seed, a.population, a.generations)
    elif a.stage == "stage2":
        stage2(Path(a.stage1), Path(a.out), a.seed, a.population, a.generations)
    elif a.stage == "stage3":
        stage3(Path(a.out), a.seed, a.population, a.generations, a.legends)


if __name__ == "__main__":
    main()
