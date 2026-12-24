from pathlib import Path

from .abdw import ABDWAgent
from .basic import RandomAgent
from .common import HAND_EVAL
from .greedy import GreedyAgent
from .mcts import MonteCarloAgent

_EVALS: dict[str, object] = {}


def load_eval(path: str):
    """A model file is either a learned correction ('weights') or tuned evaluation weights ('eval_weights')."""
    if path not in _EVALS:
        import json
        d = json.loads(Path(path).read_text(encoding="utf-8"))
        if "eval_weights" in d:
            from .common import WeightedEval
            _EVALS[path] = WeightedEval(d["eval_weights"])
        else:
            from .learned import LearnedEval
            _EVALS[path] = LearnedEval.load(path)
    return _EVALS[path]


def make_agent(spec: str, seed: int = 0):
    """'random' | 'greedy[:n_det[:max_cands]]' | 'mc[:n_det[:horizon_turns[:top_k]]]' |
    'abdw[:depth[:n_det[:max_cands]]]', optionally followed by '@path/to/model.json' to use a learned
    evaluator instead of the hand-written one. `abdw` defaults: depth=2, n_det=2, max_cands=60;
    depth 1 is a compatibility mode that is exactly the greedy agent."""
    model = None
    if "@" in spec:
        spec, model = spec.split("@", 1)
    ev = load_eval(model) if model else HAND_EVAL
    name, *args = spec.split(":")
    nums = [int(a) for a in args]
    if name == "random":
        return RandomAgent(seed)
    if name == "greedy":
        return GreedyAgent(seed, *nums, ev=ev)
    if name == "mc":
        return MonteCarloAgent(seed, *nums, ev=ev)
    if name == "abdw":
        return ABDWAgent(seed, *nums, ev=ev)
    raise ValueError(f"unknown agent {spec!r}")
