"""Play one game with full recording, for the game viewer."""
from __future__ import annotations

from ..agents import make_agent
from ..cards import CardDB, Deck
from ..engine import Game
from .describe import describe_action, snapshot

MAX_FRAMES = 2500


def play_traced(db: CardDB, deck0: Deck, deck1: Deck, spec0: str = "greedy", spec1: str = "greedy", seed: int = 1,
                first: int | None = None, explain: bool = False) -> dict:
    g = Game.new(db, deck0, deck1, seed=seed, first=first)
    g.validate = False
    agents = [make_agent(spec0, seed * 31 + 1), make_agent(spec1, seed * 31 + 2)]
    frames = []
    while not g.done and len(frames) < MAX_FRAMES:
        acts = g.legal_actions()
        p = g.active
        agent = agents[p]
        choice = agent.choose(g, acts)
        fr = {"i": len(frames), "turn": g.turn_number, "phase": g.phase.value, "player": p,
              "action": describe_action(g, choice), "options": len(acts), "state": snapshot(g)}
        if explain and hasattr(agent, "score_actions") and len(acts) > 1:
            try:
                scored = sorted(agent.score_actions(g, acts[:20]), key=lambda t: -t[0])[:8]
                fr["scores"] = [{"action": describe_action(g, a), "score": round(float(s), 2),
                                 "chosen": a == choice} for s, a in scored]
            except Exception:                         # the explanation is optional; never break the game
                pass
        frames.append(fr)
        g.step(choice)
    frames.append({"i": len(frames), "turn": g.turn_number, "phase": "ended", "player": g.active,
                   "action": f"Game over: {'draw' if g.winner is None else 'player %d wins' % g.winner} ({g.result})",
                   "options": 0, "state": snapshot(g)})
    return {"winner": g.winner, "result": g.result, "turns": g.turn_number, "first": g.first,
            "agents": [spec0, spec1], "frames": frames}
