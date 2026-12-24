"""Play one game with full recording, for the game viewer."""
from __future__ import annotations

from ..agents import make_agent
from ..cards import CardDB, Deck
from ..engine import Game
from .describe import describe_action, snapshot

MAX_FRAMES = 2500


class ExplanationError(RuntimeError):
    """Generating a frame's explanation failed.

    Carries the index of the frame it was being built for, so the failure is reported against that
    decision. It is never swallowed: a broken or missing explanation is a server error, not an empty
    frame, a zero score, or a fallback to some other evaluator."""

    def __init__(self, frame_index: int, cause: BaseException) -> None:
        self.frame_index = frame_index
        self.cause = cause
        super().__init__(f"explanation failed on frame {frame_index}: {type(cause).__name__}: {cause}")


def explain_scores(agent, g: Game, acts, choice, frame_index: int) -> list[dict]:
    """The candidate-action scores shown on frame `frame_index`.

    Runs entirely on a deep copy of the game with the agent's own evaluator, and restores the agent's
    random streams in `finally` — on success and on failure — so the live game, its RNG and the
    agent's luck are exactly as they were before the call. (The determinized worlds get fresh RNGs
    seeded from the agent's stream, so restoring the agent's stream leaves nothing behind.) Any
    failure raises ExplanationError instead of returning a partial or substituted explanation."""
    rng_state = agent.rng.getstate()
    policy_state = agent.policy.rng.getstate()
    try:
        gc = g.clone()                                          # deep copy: the explanation never sees the live game
        scored = sorted(agent.score_actions(gc, acts), key=lambda t: -t[0])[:8]
        return [{"action": describe_action(g, a), "score": round(float(s), 2),
                 "chosen": a == choice} for s, a in scored]
    except Exception as e:
        if isinstance(e, ExplanationError):
            raise
        raise ExplanationError(frame_index, e) from e
    finally:
        agent.rng.setstate(rng_state)
        agent.policy.rng.setstate(policy_state)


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
            fr["scores"] = explain_scores(agent, g, acts[:20], choice, len(frames))
        frames.append(fr)
        g.step(choice)
    frames.append({"i": len(frames), "turn": g.turn_number, "phase": "ended", "player": g.active,
                   "action": f"Game over: {'draw' if g.winner is None else 'player %d wins' % g.winner} ({g.result})",
                   "options": 0, "state": snapshot(g)})
    return {"winner": g.winner, "result": g.result, "turns": g.turn_number, "first": g.first,
            "agents": [spec0, spec1], "frames": frames}
