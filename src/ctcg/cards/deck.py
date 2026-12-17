"""Constructed deck legality, per the Tournament Rules (App. D.1, 2.1.3, 3.4.4) and
Comprehensive Rules 3.20 (RAM limits)."""
from __future__ import annotations
from collections import Counter
from dataclasses import dataclass, field

from .loader import CardDB
from .models import Card, CardType, Colour

MAIN_MIN, MAIN_MAX = 40, 50
SIDEBOARD_SIZES = tuple(range(0, 8))  # decklist: any size 0-7
SIDEBOARD_MAX = 7
MAX_COPIES = 3
LEGEND_COUNT = 3


@dataclass
class Deck:
    legends: list[str]                                   # card ids / full names
    main: dict[str, int] = field(default_factory=dict)   # card -> copies
    sideboard: dict[str, int] = field(default_factory=dict)


@dataclass(frozen=True)
class DeckIssue:
    code: str
    message: str

    def __str__(self) -> str:
        return f"{self.code}: {self.message}"


def ram_limits(legends: list[Card]) -> dict[Colour, int]:
    limits = {c: 0 for c in Colour}
    for lg in legends:
        if lg.ram_colour is not None and lg.ram_value is not None:
            limits[lg.ram_colour] += lg.ram_value
    return limits


def validate_deck(deck: Deck, db: CardDB) -> list[DeckIssue]:
    issues: list[DeckIssue] = []

    def resolve(key: str) -> Card | None:
        card = db.get(key)
        if card is None:
            issues.append(DeckIssue("UNKNOWN_CARD", f"{key!r} is not in the card database"))
        return card

    legends = [c for c in (resolve(k) for k in deck.legends) if c]
    if len(deck.legends) != LEGEND_COUNT:
        issues.append(DeckIssue("LEGEND_COUNT", f"need exactly {LEGEND_COUNT} Legends, got {len(deck.legends)}"))
    for lg in legends:
        if lg.card_type != CardType.LEGEND:
            issues.append(DeckIssue("NOT_A_LEGEND", f"{lg.full_name} is a {lg.card_type.value}"))
    names = Counter(lg.name for lg in legends)       # Legends may not share a *name*
    for nm, cnt in names.items():
        if cnt > 1:
            issues.append(DeckIssue("LEGEND_DUPLICATE_NAME", f"{nm!r} used {cnt} times"))

    limits = ram_limits([lg for lg in legends if lg.card_type == CardType.LEGEND])

    main_total = sum(deck.main.values())
    if not MAIN_MIN <= main_total <= MAIN_MAX:
        issues.append(DeckIssue("MAIN_SIZE", f"main deck has {main_total} cards (must be {MAIN_MIN}-{MAIN_MAX})"))
    side_total = sum(deck.sideboard.values())
    if not (0 <= side_total <= SIDEBOARD_MAX):
        issues.append(DeckIssue("SIDEBOARD_SIZE", f"sideboard has {side_total} cards (must be 0-{SIDEBOARD_MAX})"))

    copies: Counter[str] = Counter()
    for zone, label in ((deck.main, "main"), (deck.sideboard, "sideboard")):
        for key, n in zone.items():
            card = resolve(key)
            if card is None:
                continue
            if card.card_type == CardType.LEGEND:
                issues.append(DeckIssue("LEGEND_IN_" + label.upper(), f"{card.full_name} cannot be in the {label}"))
                continue
            copies[card.card_id] += n
            if card.ram_colour is not None and card.ram_value is not None \
                    and card.ram_value > limits[card.ram_colour]:
                issues.append(DeckIssue(
                    "RAM_LIMIT",
                    f"{card.full_name} needs {card.ram_value} {card.ram_colour.value} RAM; "
                    f"Legends provide {limits[card.ram_colour]}"))
    for cid, n in copies.items():
        if n > MAX_COPIES:   # counted across main + sideboard (assumption; see README)
            issues.append(DeckIssue("COPY_LIMIT", f"{db.cards[cid].full_name}: {n} copies (max {MAX_COPIES})"))
    # de-duplicate RAM issues for cards listed in both zones
    seen, out = set(), []
    for i in issues:
        if str(i) not in seen:
            seen.add(str(i)); out.append(i)
    return out


def sideboarding_problems(original: Deck, configured: Deck) -> list[str]:
    """Check a deck configuration against Tournament Rule 3.4.4. `original` is the registered decklist.
    Sideboarding only moves cards between the main deck and the sideboard: no new cards, no Legend changes,
    at least 40 and at most 50 main-deck cards, at most 7 sideboard cards."""
    problems: list[str] = []
    if sorted(configured.legends) != sorted(original.legends):
        problems.append("Legends cannot be sideboarded")
    before = Counter(original.main); before.update(original.sideboard)
    after = Counter(configured.main); after.update(configured.sideboard)
    if before != after:
        problems.append("sideboards may only include cards from the registered deck")
    main, side = sum(configured.main.values()), sum(configured.sideboard.values())
    if main < MAIN_MIN:
        problems.append(f"main deck has {main} cards (at least {MAIN_MIN})")
    if main > MAIN_MAX:
        problems.append(f"main deck has {main} cards (at most {MAIN_MAX})")
    if side > SIDEBOARD_MAX:
        problems.append(f"sideboard has {side} cards (at most {SIDEBOARD_MAX})")
    return problems
