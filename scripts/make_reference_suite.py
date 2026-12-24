"""Generate data/pools/eor2026_chicago/reference_suite_v1.json from the pool manifest.

Idempotent: re-running on the same repo state produces byte-identical output. The suite is
the frozen Step-5 reference set of the 18 distinct Legend-keys in the Chicago pool:

  - one canonical deck per key (lexicographically first matching filename), recorded by
    filename + SHA256, plus every other deck sharing the key (provenance);
  - a pinned 12-file SHA256 identity (the source, card-database and ruleset files the
    suite was generated against) so the loader can fail closed when any of them change.

The manifest (`data/pools/eor2026_chicago/manifest.json`) is the single source of truth;
nothing here is derived by hand.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
MANIFEST = REPO / "data" / "pools" / "eor2026_chicago" / "manifest.json"
OUT = REPO / "data" / "pools" / "eor2026_chicago" / "reference_suite_v1.json"
SUITE_ID = "eor2026_chicago"
SUITE_VERSION = 1

# The 12-file pinned identity (paths relative to the repo root), in canonical order.
PINNED = [
    "src/ctcg/cards/textdeck.py",
    "src/ctcg/cards/deck.py",
    "src/ctcg/cards/loader.py",
    "src/ctcg/cards/models.py",
    "src/ctcg/versioning/source.py",
    "src/ctcg/versioning/errors.py",
    "src/ctcg/versioning/validate.py",
    "data/Gear.csv",
    "data/Legend.csv",
    "data/Program.csv",
    "data/Unit.csv",
    "data/rulesets/ruleset_versions.json",
]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def key_of(deck: dict) -> str:
    """The suite key: sorted Legend full names, joined by '|' (order-insensitive identity)."""
    return "|".join(sorted(l["full_name"] for l in deck["legends"]))


def build() -> dict:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    by_key: dict[str, list[dict]] = {}
    for d in manifest["decks"]:
        by_key.setdefault(key_of(d), []).append(d)
    for entries in by_key.values():
        entries.sort(key=lambda d: d["filename"])
    suite: dict = {
        "suite": SUITE_ID,
        "version": SUITE_VERSION,
        "generated_from": str(MANIFEST.relative_to(REPO)).replace("\\", "/"),
        "manifest_sha256": sha256(MANIFEST),
        "key_format": "sorted Legend full names joined by '|'",
        "canonical_rule": "lexicographically first matching filename",
        "key_count": len(by_key),
        "deck_count": len(manifest["decks"]),
        "keys": {},
        "pinned_files": {p: sha256(REPO / p) for p in PINNED},
    }
    for key in sorted(by_key):
        entries = by_key[key]
        suite["keys"][key] = {
            "canonical": {"filename": entries[0]["filename"], "sha256": entries[0]["sha256"]},
            "decks": [{"filename": d["filename"], "sha256": d["sha256"]} for d in entries],
        }
    return suite


def main() -> None:
    suite = build()
    OUT.write_text(json.dumps(suite, indent=2) + "\n", encoding="utf-8")
    tied = {k: v for k, v in suite["keys"].items() if len(v["decks"]) > 1}
    print(f"wrote {OUT.relative_to(REPO)}: {suite['key_count']} keys from {suite['deck_count']} decks "
          f"({len(tied)} keys shared by >1 deck)")


if __name__ == "__main__":
    main()
