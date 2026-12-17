# Milestone 1A — Variable Sideboard Legality

## Summary
Replaced the binary 0-or-7-only sideboard rule with full 0–7 variable size support across the codebase. All 280 tests pass (1 pre-existing environment failure in `test_ui.py`, unrelated to this change).

## Changes

### `src/ctcg/cards/deck.py`
- Added `SIDEBOARD_MAX = 7` constant.
- Added `SIDEBOARD_SIZES = tuple(range(0, 8))` for enumeration.
- `validate_deck()`: sideboard size check now rejects only `sideboard_total > SIDEBOARD_MAX` (was: not in {0, 7}). Issue code `SIDEBOARD_SIZE` still emitted for >7 to preserve downstream handling.
- `sideboarding_problems()`: same relaxation applied.

### `src/ctcg/optim/genome.py`
- Imports updated to use `MAIN_MIN`, `MAIN_MAX`, `SIDEBOARD_MAX` from `ctcg.cards.deck`.
- Local constant `SIDE = SIDEBOARD_MAX` kept for backward-compatible function signatures.
- `repair()`: `side_target` parameter now defaults to `None`, which resolves to `max(0, min(SIDE, sum(deck.sideboard.values())))` — preserves the deck's current sideboard size rather than forcing 7. Explicit `side_target` values still clamp to `[0, SIDE]`.
- `mutate()` and `crossover()` inherit the fix via their calls to `repair()`.
- Docstring updated: "0 or 7 card sideboard" → "0-7 card sideboard".

### `src/ctcg/cards/deckgen.py`
- Docstring updated: "0 or 7 card sideboard" → "0-7 card sideboard".

### `src/ctcg/optim/optimiser.py`
- No changes needed — verified no hardcoded "7-card sideboard" text.

### `src/ctcg/cards/deckio.py`
- No changes needed — sideboard serialized as opaque dict; variable sizes round-trip without format migration.

## Tests Added

### `tests/test_cards.py` (7 new tests)
| Test | Verifies |
|------|----------|
| `test_sideboard_size_zero_is_legal` | Empty sideboard passes validation |
| `test_sideboard_sizes_1_to_6_are_legal` | Parametrized: each size 1–6 is legal |
| `test_sideboard_size_seven_is_legal` | Size 7 (max) is legal |
| `test_sideboard_size_eight_is_rejected` | Size 8 rejected with `SIDEBOARD_SIZE` issue code |
| `test_sideboard_size_ten_is_rejected` | Size 10 rejected with `SIDEBOARD_SIZE` issue code |
| `test_legend_in_sideboard_still_rejected` | `LEGEND_IN_SIDEBOARD` rule preserved with variable sizes |
| `test_copy_limit_preserved_with_variable_sideboard` | `COPY_LIMIT` rule preserved with variable sizes |

### `tests/test_optim.py` (4 new tests)
| Test | Verifies |
|------|----------|
| `test_variable_sideboard_sizes_produce_legal_decks` | Parametrized 0–7: `random_deck` produces legal decks at each size |
| `test_repair_preserves_variable_sideboard_size` | `repair()` preserves sideboard size (no forced 7) |
| `test_crossover_with_variable_sideboard_sizes_is_legal` | Crossover children are legal with variable-size parents |
| `test_mutation_with_variable_sideboard_sizes_is_legal` | Mutation results are legal with variable-size decks |

## Test Results
```
280 passed, 1 skipped in 19.01s
1 failed (test_ui.py::test_http_routes_and_errors — PermissionError on Windows volume log, pre-existing, unrelated)
```

## Not Modified (out of scope)
- `NoSideboard` / `TableSideboard` decision policies
- `play_match()` behaviour
- Game rules / card database
- Original deck submissions
- Phase 6.2.5 deliverables
- Phase 6.3 results / checksums
- Phase 7
- Strategy / LearnedEval / UI / Legend-centred development

## Pre-existing Failure
`test_ui.py::test_http_routes_and_errors` fails with:
```
PermissionError: [Errno 13] Permission denied: '\\?\Volume{ba5fbc33-...}\virtual_file.log'
```
This is a Windows environment permission issue unrelated to the sideboard change. The test attempts HTTP route checks that trigger filesystem access to a volume log file.
