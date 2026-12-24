"""Import verified competitive text-deck lists into the Optimiser's ``Deck`` format (Milestone 3, Package 1).

Two export formats appear in the field (both observed in the EOR 2026 Chicago pool):

* **Format A** — typed sections ``// Legends (3)``, ``// Units (n)``, ``// Gears (n)``,
  ``// Programs (n)``, ``// Sideboard (n)``; card names use a colon separator
  (``Pepe Najarro: Working Doubles``).
* **Format B** — sections ``// Legends``, ``// Main Deck``, ``// Sideboard``; card names
  use an em-dash separator plus a trailing set code (``V — Corporate Exile (THS)``).

Resolution is a strict, **three-rung ladder** — no fuzzy matching, no silent repair:

1. ``exact``  — strip a trailing set code; the remainder must equal a database full name.
2. ``exact2`` — additionally map en-dash / em-dash / colon separators to the database's
   `` - `` separator; the result must equal a database full name.
3. ``canon``  — case-, whitespace-, curly-quote- and separator-insensitive canonical form;
   the canonical key must map to **exactly one** database card.  A key mapping to several
   cards is a typed error (fail-loud), never a silent first-wins.

Every card line is preserved with its raw name, 1-based line number, copy count and
resolution rung, so a manifest can show exactly how each card was identified.  The header
line's colour letters and player name are *informational only* (they may disagree with the
deck's actual Legends — a known anomaly in the Chicago pool); the deck is always judged by
its resolved cards.

Typed errors:

* :class:`DeckFormatError`    — the file is not a recognizable decklist (bad header,
  unknown section, card line outside a section, zero copies);
* :class:`UnresolvedCardError` — a card line cannot be resolved through the three rungs,
  or resolves ambiguously.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from dataclasses import dataclass, field
from pathlib import Path

from .deck import Deck, DeckIssue, validate_deck
from .loader import CardDB, FILES
from .models import CardType, Colour

#: The three resolution rungs, in the order they are attempted.
RESOLUTION_EXACT = "exact"
RESOLUTION_EXACT2 = "exact2"
RESOLUTION_CANON = "canon"
RESOLUTION_RUNGS = (RESOLUTION_EXACT, RESOLUTION_EXACT2, RESOLUTION_CANON)

_SET_CODE = re.compile(r"\s*\([A-Z0-9]{1,6}\)\s*$")
_CARD_LINE = re.compile(r"^(\d+)\s+(.+)$")
#: ``# B B G - HomieChan`` / ``# G G Y`` — three colour letters, optional player name.
_HEADER = re.compile(r"^\s*(#)?\s*([RGBY](?:\s+[RGBY]){2})\s*(?:-\s*(.*?))?\s*$")
_SECTIONS = {
    "legends": "legends", "legend": "legends",
    "sideboard": "sideboard",
    "units": "main", "unit": "main",
    "gears": "main", "gear": "main",
    "programs": "main", "program": "main",
    "main deck": "main",
}
_LEGEND_LETTER = {Colour.RED: "R", Colour.GREEN: "G", Colour.BLUE: "B", Colour.YELLOW: "Y"}


def _canon_key(name: str) -> str:
    """Separator-neutral canonical form: straight quotes, single spaces, lowercase,
    and every dash/en-dash/em-dash/colon separator collapsed to ``|``."""
    n = name.replace("\u2019", "'").replace("\u2018", "'").replace("\u201c", '"').replace("\u201d", '"')
    n = re.sub(r"\s+", " ", n).strip().lower()
    n = re.sub(r"\s*[-\u2013\u2014]\s*", "|", n)
    n = re.sub(r"\s*:\s*", "|", n)
    return n


class DeckFormatError(ValueError):
    """The file is not a recognizable decklist."""

    def __init__(self, message: str, filename: str | None = None, line_no: int | None = None) -> None:
        super().__init__(message)
        self.filename = filename
        self.line_no = line_no


class UnresolvedCardError(LookupError):
    """A card line could not be resolved through the three-rung ladder (or resolved ambiguously)."""

    def __init__(self, raw_name: str, filename: str | None = None, line_no: int | None = None,
                 candidates: tuple[str, ...] = ()) -> None:
        where = f" in {filename!r}" if filename else ""
        at = f" (line {line_no})" if line_no is not None else ""
        if candidates:
            detail = f"ambiguous — matches {', '.join(candidates)}"
        else:
            detail = "no card in the database matches"
        super().__init__(f"cannot resolve card {raw_name!r}{where}{at}: {detail}")
        self.raw_name = raw_name
        self.filename = filename
        self.line_no = line_no
        self.candidates = tuple(candidates)


class CardResolver:
    """The three-rung resolution ladder over one CardDB (exact → exact2 → canon)."""

    def __init__(self, db: CardDB) -> None:
        self._db = db
        self._exact: dict[str, str] = {}          # full name (as stored) -> card_id
        self._canon: dict[str, list[str]] = {}    # canonical key -> card_ids
        for card in db.cards.values():
            self._exact[card.full_name] = card.card_id
            self._canon.setdefault(_canon_key(card.full_name), []).append(card.card_id)

    def resolve(self, raw_name: str) -> tuple[str, str]:
        """Return ``(card_id, rung)``; raise :class:`UnresolvedCardError` otherwise."""
        base = _SET_CODE.sub("", raw_name).strip()
        card_id = self._exact.get(base)
        if card_id is not None:
            return card_id, RESOLUTION_EXACT
        mapped = re.sub(r"[\u2013\u2014:]", "-", base).strip()
        card_id = self._exact.get(mapped)
        if card_id is not None:
            return card_id, RESOLUTION_EXACT2
        ids = self._canon.get(_canon_key(base), [])
        if len(ids) == 1:
            return ids[0], RESOLUTION_CANON
        candidates = tuple(sorted(self._db.cards[i].full_name for i in set(ids)))
        raise UnresolvedCardError(raw_name, candidates=candidates)


@dataclass(frozen=True)
class ResolvedLine:
    """One card line, exactly as printed, plus what the ladder did with it."""
    section: str          # "legends" | "main" | "sideboard"
    count: int
    raw_name: str
    line_no: int          # 1-based line number in the source file
    card_id: str
    full_name: str        # the database's canonical name
    resolution: str       # one of RESOLUTION_RUNGS

    def to_dict(self) -> dict:
        return {"section": self.section, "count": self.count, "raw_name": self.raw_name,
                "line_no": self.line_no, "card_id": self.card_id, "full_name": self.full_name,
                "resolution": self.resolution}

    @classmethod
    def from_dict(cls, d: dict) -> "ResolvedLine":
        return cls(section=d["section"], count=d["count"], raw_name=d["raw_name"],
                   line_no=d["line_no"], card_id=d["card_id"], full_name=d["full_name"],
                   resolution=d["resolution"])


@dataclass
class ParsedDeck:
    """One imported decklist, with full per-line provenance."""
    filename: str
    sha256: str
    first_line: str
    format: str                       # "A" (typed sections) or "B" (main-deck sections)
    header_colours: list[str]         # as printed, e.g. ["B", "B", "G"] — informational only
    header_name: str | None           # player name from the header; None when absent (anomaly A3)
    header_line_no: int
    lines: list[ResolvedLine] = field(default_factory=list)

    # -- sections ---------------------------------------------------------
    @property
    def legend_lines(self) -> list[ResolvedLine]:
        return [l for l in self.lines if l.section == "legends"]

    @property
    def main_lines(self) -> list[ResolvedLine]:
        return [l for l in self.lines if l.section == "main"]

    @property
    def sideboard_lines(self) -> list[ResolvedLine]:
        return [l for l in self.lines if l.section == "sideboard"]

    @property
    def main_size(self) -> int:
        return sum(l.count for l in self.main_lines)

    @property
    def sideboard_size(self) -> int:
        return sum(l.count for l in self.sideboard_lines)

    # -- conversion -------------------------------------------------------
    def to_deck(self) -> Deck:
        deck = Deck(legends=[l.card_id for l in self.legend_lines],
                    main={}, sideboard={})
        for l in self.main_lines:
            deck.main[l.card_id] = deck.main.get(l.card_id, 0) + l.count
        for l in self.sideboard_lines:
            deck.sideboard[l.card_id] = deck.sideboard.get(l.card_id, 0) + l.count
        return deck

    def issues(self, db: CardDB) -> list[DeckIssue]:
        return validate_deck(self.to_deck(), db)

    def resolution_counts(self) -> dict:
        counts = {r: 0 for r in RESOLUTION_RUNGS}
        for l in self.lines:
            counts[l.resolution] += l.count
        return counts

    # -- JSON round-trip ----------------------------------------------------
    def to_dict(self) -> dict:
        return {
            "filename": self.filename,
            "sha256": self.sha256,
            "first_line": self.first_line,
            "format": self.format,
            "header": {"line_no": self.header_line_no, "colours": list(self.header_colours),
                        "name": self.header_name},
            "lines": [l.to_dict() for l in self.lines],
        }

    @classmethod
    def from_dict(cls, d: dict) -> "ParsedDeck":
        return cls(filename=d["filename"], sha256=d["sha256"], first_line=d["first_line"],
                   format=d["format"], header_colours=list(d["header"]["colours"]),
                   header_name=d["header"]["name"], header_line_no=d["header"]["line_no"],
                   lines=[ResolvedLine.from_dict(l) for l in d["lines"]])


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _classify_section(label: str) -> str | None:
    return _SECTIONS.get(re.sub(r"\s*\(\d+\)\s*$", "", label.strip().lower()))


def parse_deck_file(path: str | Path, db: CardDB) -> ParsedDeck:
    """Parse one decklist file *in place* (read-only) into a :class:`ParsedDeck`.

    Raises :class:`DeckFormatError` / :class:`UnresolvedCardError` — typed, with the file
    and line — on anything the ladder does not resolve exactly.  No fuzzy matching.
    """
    path = Path(path)
    filename = path.name
    data = path.read_bytes()
    sha256 = hashlib.sha256(data).hexdigest()
    lines = data.decode("utf-8").splitlines()

    resolver = CardResolver(db)
    def _fail(msg: str, line_no: int | None = None) -> DeckFormatError:
        return DeckFormatError(f"{filename}: {msg}", filename=filename, line_no=line_no)

    def _resolve(raw: str, line_no: int, section: str, copies: int) -> ResolvedLine:
        try:
            card_id, rung = resolver.resolve(raw)
        except UnresolvedCardError as e:
            raise UnresolvedCardError(raw, filename=filename, line_no=line_no,
                                      candidates=e.candidates) from None
        return ResolvedLine(section=section, count=copies, raw_name=raw, line_no=line_no,
                            card_id=card_id, full_name=db.cards[card_id].full_name,
                            resolution=rung)

    header: dict | None = None
    cur_section: str | None = None
    parsed_lines: list[ResolvedLine] = []
    raw_labels: list[str] = []
    seen: dict[str, int] = {}

    for line_no, rawline in enumerate(lines, 1):
        s = rawline.strip()
        if not s:
            continue
        if header is None:
            m = _HEADER.match(s)
            if not m:
                raise _fail(f"line 1 is not a decklist header: {s!r}", line_no)
            colours = [c for c in re.findall(r"[RGBY]", m.group(2))]
            header = {"line_no": line_no, "colours": colours, "name": m.group(3) or None}
            continue
        if s.startswith("//"):
            label = s[2:].strip()
            kind = _classify_section(label)
            if kind is None:
                raise _fail(f"unrecognized section {label!r}", line_no)
            raw_labels.append(label)
            if kind == "legends" and seen.get("legends", 0) >= 1:
                raise _fail(f"duplicate legends section {label!r}", line_no)
            if kind == "sideboard" and seen.get("sideboard", 0) >= 1:
                raise _fail(f"duplicate sideboard section {label!r}", line_no)
            seen[kind] = seen.get(kind, 0) + 1
            cur_section = kind
            continue
        if s.startswith("#"):
            raise _fail(f"unexpected comment line {s!r}", line_no)
        m = _CARD_LINE.match(s)
        if not m:
            raise _fail(f"not a card line: {s!r}", line_no)
        if cur_section is None:
            raise _fail(f"card line before any section: {s!r}", line_no)
        count = int(m.group(1))
        if count < 1:
            raise _fail(f"zero-copy card line: {s!r}", line_no)
        parsed_lines.append(_resolve(m.group(2).strip(), line_no, cur_section, count))

    if header is None:
        raise _fail("empty file — no header")
    if "main" not in seen:
        raise _fail("no main-deck section (neither typed type sections nor '// Main Deck')")

    typed = [l for l in raw_labels if _classify_section(l) == "main" and l.lower() not in ("main deck",)]
    if "main deck" in [l.lower() for l in raw_labels] and typed:
        raise _fail("both typed type sections and '// Main Deck' — ambiguous format")
    fmt = "B" if "main deck" in [l.lower() for l in raw_labels] else "A"

    first_nonblank = next((s for s in (l.strip() for l in lines) if s), "")
    return ParsedDeck(filename=filename, sha256=sha256, first_line=first_nonblank,
                      format=fmt, header_colours=header["colours"],
                      header_name=header["name"], header_line_no=header["line_no"],
                      lines=parsed_lines)


def load_pool(pool_dir: str | Path, db: CardDB) -> list[ParsedDeck]:
    """Parse every file in *pool_dir* (sorted by filename) into :class:`ParsedDeck` objects."""
    pool_dir = Path(pool_dir)
    if not pool_dir.is_dir():
        raise DeckFormatError(f"pool directory not found: {pool_dir}", filename=str(pool_dir))
    return [parse_deck_file(p, db) for p in sorted(pool_dir.iterdir(), key=lambda p: p.name) if p.is_file()]


# ---------------------------------------------------------------------------
# Pool manifest (Milestone 3, Package 1 — data/pools/<event>/manifest.json)
# ---------------------------------------------------------------------------

MANIFEST_VERSION = 1

DEFAULT_PROVENANCE = (
    "User-confirmed: all files in this pool are genuine top-performing deck submissions "
    "from the event named above.  The originals are immutable, are read in place, and are "
    "never renamed, copied or rewritten by the importer."
)

#: Two-value pool-status vocabulary (Milestone 3, Package 2, Step 1).
#:
#: ``development_benchmark`` — the pool is a development asset: it may be used for
#: optimiser seeds, benchmarks, training, tuning and benchmark-driven selection.
#: ``competitive_holdout`` — the pool is reserved for competitive evaluation only and
#: must never inform development through any other pathway.
DEVELOPMENT_BENCHMARK = "development_benchmark"
COMPETITIVE_HOLDOUT = "competitive_holdout"
POOL_STATUSES = (DEVELOPMENT_BENCHMARK, COMPETITIVE_HOLDOUT)

#: The two usage modes a run may declare against a pool (the vocabulary gate).
POOL_USAGE_MODES = ("development", "competitive")

DEVELOPMENT_BENCHMARK_NOTE = (
    "Development benchmark pool.  The optimiser may use these decks as seeds, "
    "benchmarks and tuning input during Milestone 3; they are NOT reserved for "
    "competitive evaluation.  Final competitive claims must be made against a "
    "competitive_holdout pool."
)


def _deck_anomalies(parsed: ParsedDeck, db: CardDB) -> list[str]:
    """Structural anomaly flags computed from the file itself (all four Chicago anomalies
    are detectable here; they are preserved, never repaired)."""
    out: list[str] = []
    if parsed.header_name is None:
        out.append("header_missing_player_name")
    actual = []
    for lg in parsed.legend_lines:
        card = db.cards.get(lg.card_id)
        if card is not None and card.ram_colour is not None:
            actual.append(_LEGEND_LETTER.get(card.ram_colour, card.ram_colour.value))
    if actual and sorted(parsed.header_colours) != sorted(actual):
        out.append("header_colours_mismatch_actual")
    if parsed.main_size != 40:
        out.append(f"main_size_{parsed.main_size}_not_40")
    return out


def _pool_entry(parsed: ParsedDeck, db: CardDB) -> dict:
    legends = []
    for lg in parsed.legend_lines:
        card = db.cards.get(lg.card_id)
        legends.append({**lg.to_dict(),
                        "colour": card.ram_colour.value if card is not None and card.ram_colour else None})
    main = {cid: 0 for cid in sorted({l.card_id for l in parsed.main_lines})}
    for l in parsed.main_lines:
        main[l.card_id] += l.count
    side = {cid: 0 for cid in sorted({l.card_id for l in parsed.sideboard_lines})}
    for l in parsed.sideboard_lines:
        side[l.card_id] += l.count
    issues = parsed.issues(db)
    return {
        "filename": parsed.filename,
        "sha256": parsed.sha256,
        "first_line": parsed.first_line,
        "format": parsed.format,
        "header": {"line_no": parsed.header_line_no, "colours": parsed.header_colours,
                    "name": parsed.header_name},
        "legends": legends,
        "main": main,
        "sideboard": side,
        "main_size": parsed.main_size,
        "sideboard_size": parsed.sideboard_size,
        "resolution": parsed.resolution_counts(),
        "legal": not issues,
        "issues": [str(i) for i in issues],
        "anomalies": _deck_anomalies(parsed, db),
    }


def _ruleset_block(data_dir: Path) -> dict:
    """The ruleset identity in force, read from the ruleset-version records (R28 style:
    the record's own fields — never an invented identity)."""
    path = data_dir / "rulesets" / "ruleset_versions.json"
    registry = json.loads(path.read_text(encoding="utf-8"))
    versions = registry.get("versions", [])
    current = next((v for v in versions if v.get("expiry_date") is None), None)
    if current is None:
        raise DeckFormatError(f"no current ruleset-version record in {path}")
    return {
        "file": "rulesets/ruleset_versions.json",
        "sha256": _sha256_file(path),
        "ruleset_id": current["ruleset_id"],
        "version": current["version"],
        "effective_date": current["effective_date"],
        "source_document": (current.get("source") or {}).get("source_document"),
        "verification_status": (current.get("source") or {}).get("verification_status"),
        "note": ("The record is fixture-labelled ('unverified') by the versioning subsystem; "
                 "it identifies the ruleset text the engine and the structural deck rules "
                 "below were implemented from.  This manifest does not assert any official "
                 "ruleset version publication."),
    }


def build_pool_manifest(pool_dir: str | Path, data_dir: str | Path, *,
                        event_name: str = "EOR 2026 — Chicago",
                        provenance: str = DEFAULT_PROVENANCE) -> dict:
    """Build the pool manifest as a plain dict (deterministic — same inputs, same JSON)."""
    pool_dir = Path(pool_dir)
    data_dir = Path(data_dir)
    from .loader import load_cards
    db = load_cards(data_dir)
    decks = load_pool(pool_dir, db)
    if not decks:
        raise DeckFormatError(f"no deck files in {pool_dir}", filename=str(pool_dir))
    if any(d.format not in ("A", "B") for d in decks):
        raise DeckFormatError("unrecognized deck format in pool")

    type_counts = {t.value: 0 for t in CardType}
    for card in db.cards.values():
        type_counts[card.card_type.value] += 1
    card_db = [{"file": filename, "sha256": _sha256_file(data_dir / filename),
                "cards": type_counts[card_type.value]}
               for card_type, filename in sorted(FILES.items(), key=lambda kv: kv[1])]
    distinct = {l.card_id for d in decks for l in d.lines if l.section != "legends"}
    legends = {l.card_id for d in decks for l in d.legend_lines}
    resolution = {r: sum(d.resolution_counts()[r] for d in decks) for r in RESOLUTION_RUNGS}
    main_sizes = {s: sum(1 for d in decks if d.main_size == s) for s in sorted({d.main_size for d in decks})}
    side_sizes = {s: sum(1 for d in decks if d.sideboard_size == s) for s in sorted({d.sideboard_size for d in decks})}

    from .deck import MAIN_MIN, MAIN_MAX, MAX_COPIES, SIDEBOARD_MAX, LEGEND_COUNT
    try:
        pool_rel = Path(os.path.relpath(pool_dir, data_dir)).as_posix()
    except ValueError:
        pool_rel = Path(pool_dir).as_posix()
    return {
        "manifest_version": MANIFEST_VERSION,
        "event": {
            "name": event_name,
            "year": 2026,
            "city": "Chicago",
            "provenance": provenance,
        },
        "pool": {"directory": pool_rel, "relative_to": "the card-database directory (the four CSVs)"},
        "holdout_status": DEVELOPMENT_BENCHMARK,
        "holdout_note": DEVELOPMENT_BENCHMARK_NOTE,
        "ruleset": _ruleset_block(data_dir),
        "card_database": card_db,
        "structural_rules": {
            "legends": LEGEND_COUNT, "main_min": MAIN_MIN, "main_max": MAIN_MAX,
            "sideboard_max": SIDEBOARD_MAX, "max_copies": MAX_COPIES,
            "source": "Tournament Rules App. D.1 / 2.1.3 / 3.4.4 and Comprehensive Rules 3.20 "
                      "(enforced by ctcg.cards.validate_deck)",
        },
        "decks": [_pool_entry(d, db) for d in decks],
        "pool_stats": {
            "decks": len(decks),
            "format_a": sum(1 for d in decks if d.format == "A"),
            "format_b": sum(1 for d in decks if d.format == "B"),
            "distinct_cards_non_legend": len(distinct),
            "distinct_legends": len(legends),
            "main_sizes": main_sizes,
            "sideboard_sizes": side_sizes,
            "resolution_totals": resolution,
        },
        "known_anomalies": [
            {"id": "A1", "file": "# R R G - phirip.deck",
             "description": "Header colours 'R R G' do not match the deck's actual legend colours (R/G/G). "
                            "The header is informational only; the deck is judged by its actual legends."},
            {"id": "A2", "file": "B B G - Ryan Miles.deck",
             "description": "Filename lacks the '# ' prefix that the other 26 filenames carry. "
                            "The file contents (header included) are well-formed."},
            {"id": "A3", "file": "# G G Y - PlusTwo_Keagan.deck",
             "description": "Header line carries no player name; the name appears only in the filename."},
            {"id": "A4", "file": "# Y Y B - SumoTurnip.deck",
             "description": "Main deck has 41 cards (legal: 40-50); recorded, not corrected."},
        ],
        "importer": {
            "module": "ctcg.cards.textdeck",
            "resolution_ladder": list(RESOLUTION_RUNGS),
            "policy": "typed errors (DeckFormatError / UnresolvedCardError); no fuzzy matching, "
                      "no silent repair; originals read in place and never rewritten",
        },
    }


def write_pool_manifest(manifest: dict, out_path: str | Path) -> Path:
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(manifest, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return out


def _manifest_pool_dir(manifest: dict, data_dir: Path,
                       pool_dir: str | Path | None) -> Path:
    """The pool directory for a verification pass: the explicit override, else the
    location recorded in the manifest itself (relative to the data directory)."""
    if pool_dir:
        return Path(pool_dir)
    return data_dir / manifest.get("pool", {}).get("directory", "")


def verify_pool_metadata(manifest_path: str | Path, data_dir: str | Path,
                         pool_dir: str | Path | None = None) -> list[str]:
    """Verify the manifest's metadata WITHOUT reading any deck bytes.

    Checks the manifest JSON structure: the pool status vocabulary, the
    card-database file hashes, the ruleset-version file hash, and the deck
    *filename set* (a directory listing only).  This path never calls
    ``load_cards`` or ``parse_deck_file`` — it must stay fast, safe on large
    pools, and usable before any deck could be parsed.

    Returns a list of human-readable mismatches; an empty list means the
    metadata is verified.  The pool directory defaults to the location recorded
    in the manifest itself (relative to the data directory).
    """
    manifest_path = Path(manifest_path)
    data_dir = Path(data_dir)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    pool_dir = _manifest_pool_dir(manifest, data_dir, pool_dir)
    if not pool_dir.is_dir():
        return [f"pool directory not found: {pool_dir}"]

    problems: list[str] = []
    status = manifest.get("holdout_status")
    if status not in POOL_STATUSES:
        problems.append(
            f"holdout_status is {status!r}; expected one of {list(POOL_STATUSES)!r}")

    for entry in manifest.get("card_database", []):
        path = data_dir / entry["file"]
        if not path.is_file() or _sha256_file(path) != entry["sha256"]:
            problems.append(f"card database file {entry['file']!r}: hash mismatch or missing")

    rp = data_dir / "rulesets" / "ruleset_versions.json"
    if not rp.is_file() or _sha256_file(rp) != manifest.get("ruleset", {}).get("sha256"):
        problems.append("ruleset-version file hash mismatch or missing")

    files = {p.name for p in pool_dir.iterdir() if p.is_file()}
    entries = manifest.get("decks", [])
    if set(files) != {e["filename"] for e in entries}:
        problems.append(f"deck file set mismatch: pool has {sorted(files)}, manifest has "
                        f"{sorted(e['filename'] for e in entries)}")
    return problems


def verify_pool_manifest_content(manifest_path: str | Path, data_dir: str | Path,
                                 pool_dir: str | Path | None = None) -> list[str]:
    """Verify the manifest's per-deck claims by reading and parsing every deck.

    Recomputes each deck's SHA-256, parses it through the strict ladder, and
    checks format, main/sideboard composition, sizes, resolution statistics and
    legality against the manifest entry.  Use :func:`verify_pool_metadata` for
    the cheap structural checks; this is the byte-reading half.

    Returns a list of human-readable mismatches; an empty list means every
    deck's content claims reproduce.
    """
    manifest_path = Path(manifest_path)
    data_dir = Path(data_dir)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    pool_dir = _manifest_pool_dir(manifest, data_dir, pool_dir)
    if not pool_dir.is_dir():
        return [f"pool directory not found: {pool_dir}"]

    from .loader import load_cards
    db = load_cards(data_dir)
    files = {p.name: p for p in pool_dir.iterdir() if p.is_file()}
    problems: list[str] = []
    for e in manifest.get("decks", []):
        name = e["filename"]
        if name not in files:
            continue
        path = files[name]
        if _sha256_file(path) != e["sha256"]:
            problems.append(f"{name}: source sha256 changed since the manifest was built")
            continue
        try:
            parsed = parse_deck_file(path, db)
        except (DeckFormatError, UnresolvedCardError) as err:
            problems.append(f"{name}: no longer parses cleanly: {err}")
            continue
        if parsed.format != e["format"]:
            problems.append(f"{name}: format {parsed.format} != manifest {e['format']}")
        deck = parsed.to_deck()
        comp_main = dict(sorted(deck.main.items()))
        if comp_main != e["main"]:
            problems.append(f"{name}: main composition differs from manifest")
        comp_side = dict(sorted(deck.sideboard.items()))
        if comp_side != e["sideboard"]:
            problems.append(f"{name}: sideboard composition differs from manifest")
        if parsed.main_size != e["main_size"] or parsed.sideboard_size != e["sideboard_size"]:
            problems.append(f"{name}: sizes differ from manifest")
        if parsed.resolution_counts() != e["resolution"]:
            problems.append(f"{name}: resolution statistics differ from manifest")
        issues = parsed.issues(db)
        if (not issues) != e["legal"]:
            problems.append(f"{name}: legality differs from manifest")

    return problems


def verify_pool_manifest(manifest_path: str | Path, data_dir: str | Path,
                         pool_dir: str | Path | None = None) -> list[str]:
    """Full manifest verification: metadata (no deck reads) plus per-deck content.

    Composition wrapper for existing callers (CLI ``verify``, pool evaluation);
    the two halves are exposed separately as :func:`verify_pool_metadata` and
    :func:`verify_pool_manifest_content`.  Returns a list of human-readable
    mismatches; an empty list means the manifest is fully reproducible.
    """
    problems = verify_pool_metadata(manifest_path, data_dir, pool_dir=pool_dir)
    if problems and problems[0].startswith("pool directory not found"):
        return problems  # the content half could not even find the pool
    return problems + verify_pool_manifest_content(manifest_path, data_dir, pool_dir=pool_dir)


def check_pool_usage(manifest: dict, mode: str) -> list[str]:
    """Two-direction pool-status vocabulary gate (Milestone 3, Package 2, Step 1).

    ``mode`` is the run's intended use of the pool:

    * ``"development"`` — tuning, benchmarking or training: the pool must be
      a ``development_benchmark`` pool.
    * ``"competitive"`` — competitive evaluation: the pool must be a
      ``competitive_holdout`` pool.

    Any mismatch — including the retired ``"independent"`` label — is a hard
    error, never silently repaired or reclassified.
    """
    if mode not in POOL_USAGE_MODES:
        return [f"unknown pool usage mode {mode!r}; expected one of {list(POOL_USAGE_MODES)!r}"]
    expected = DEVELOPMENT_BENCHMARK if mode == "development" else COMPETITIVE_HOLDOUT
    status = manifest.get("holdout_status") if isinstance(manifest, dict) else None
    if status != expected:
        return [f"pool status {status!r} cannot be used for {mode!r} runs; "
                f"a {mode!r} run requires holdout_status {expected!r}"]
    return []


# ---------------------------------------------------------------------------
# CLI — build / verify the manifest reproducibly
# ---------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> None:
    import argparse
    ap = argparse.ArgumentParser(description="Import competitive text-deck pools and build/verify their manifest")
    default_data = str(Path(__file__).resolve().parents[3] / "data")
    sub = ap.add_subparsers(dest="cmd", required=True)

    b = sub.add_parser("manifest", help="build the pool manifest JSON")
    b.add_argument("--pool", required=True, help="directory of original decklist files")
    b.add_argument("--data", default=default_data, help="card-database directory (the four CSVs)")
    b.add_argument("--event", default="EOR 2026 — Chicago")
    b.add_argument("--out", required=True, help="path for the manifest JSON")

    v = sub.add_parser("verify", help="re-derive the manifest's claims from the files on disk")
    v.add_argument("--manifest", required=True)
    v.add_argument("--data", default=default_data)
    v.add_argument("--pool", default=None, help="override the pool directory recorded in the manifest")

    a = ap.parse_args(argv)
    if a.cmd == "manifest":
        manifest = build_pool_manifest(a.pool, a.data, event_name=a.event)
        out = write_pool_manifest(manifest, a.out)
        stats = manifest["pool_stats"]
        print(f"wrote {out}")
        print(f"  decks={stats['decks']} (format A={stats['format_a']}, B={stats['format_b']}), "
              f"distinct non-legend cards={stats['distinct_cards_non_legend']}, legends={stats['distinct_legends']}")
        print(f"  legal: {sum(1 for d in manifest['decks'] if d['legal'])}/{stats['decks']}")
        print(f"  resolution totals (by copies): {stats['resolution_totals']}")
    else:
        problems = verify_pool_manifest(a.manifest, a.data, pool_dir=a.pool)
        if problems:
            print("MANIFEST MISMATCHES:")
            for p in problems:
                print(f"  - {p}")
            raise SystemExit(1)
        print("manifest verified: all hashes, compositions, sizes, legality and statistics reproduce")


if __name__ == "__main__":
    main()
