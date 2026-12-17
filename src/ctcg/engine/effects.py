"""Hook points for card effects. The core engine implements only rules-level behaviour;
card text is attached later by replacing `Game.effects` with an object implementing these."""
from __future__ import annotations


class NullEffects:
    """Default: card text does nothing."""
    unimplemented_plays = 0

    def on_play(self, game, player: int, inst) -> None:
        if inst.card.rules_text:
            self.unimplemented_plays += 1

    def on_call(self, game, player: int, slot) -> None: ...
    def on_attack(self, game, player: int, unit) -> None: ...
    def on_defeated(self, game, player: int, unit) -> None: ...
