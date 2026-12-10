"""A learned position evaluator: logistic regression on position features, trained from self-play.

    python -m ctcg.agents.learned collect --games 200 --out data/models/selfplay.npz
    python -m ctcg.agents.learned train   --data data/models/selfplay.npz --out data/models/value_v1.json

The model file is plain JSON (weights, bias, feature mean/std), so playing needs only numpy-free arithmetic.
The same data format can be used to train a neural network on a GPU later.
"""
from __future__ import annotations
import argparse
import json
import math
import random
import time
from pathlib import Path

from ..engine import Game
from .common import HAND_EVAL
from .features import NAMES, features


HAND_IDX = NAMES.index("hand_diff")
WIN_SCORE = 1e4 / 40.0
# Features that mostly measure how far the game has progressed or how many resources a player holds; a model
# trained on game outcomes reads them as "good/bad" when they are really "late/early", so the correction ignores them.
EXCLUDE = ("deck", "trash", "fixer", "turn", "overtime", "my_turn", "main_phase", "hand_diff", "_hand", "eddies",
           "ready", "lagging", "legends_up")      # exhausted/ready status: acting changes it, so outcome data misleads
USABLE = [not any(tag in n for tag in EXCLUDE) for n in NAMES]


class LearnedEval:
    """The hand-written evaluation (as log-odds, score/40) plus a small learned correction fitted on self-play.
    score() is the log-odds that player p wins; prob() the probability."""

    pass_cost = 0.005          # same tie-break as the hand evaluation, on the log-odds scale

    def __init__(self, weights: list[float], bias: float, mean: list[float], std: list[float], name: str = "learned",
                 scale: float = 1.0):
        self.scale = scale
        if len(weights) != len(NAMES):
            raise ValueError(f"model has {len(weights)} features but the code uses {len(NAMES)}; retrain it")
        self.w, self.b, self.mean, self.std, self.name = weights, bias, mean, std, name
        self.active = [k for k, w in enumerate(weights) if w != 0.0]

    @classmethod
    def load(cls, path: str | Path) -> "LearnedEval":
        d = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls(d["weights"], d["bias"], d["mean"], d["std"], Path(path).stem, d.get("scale", 1.0))

    def save(self, path: str | Path, meta: dict | None = None) -> None:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_text(json.dumps({"weights": self.w, "bias": self.b, "scale": self.scale, "mean": self.mean, "std": self.std,
                                          "features": NAMES, "meta": meta or {}}, indent=1), encoding="utf-8")

    def logit(self, g: Game, p: int) -> float:
        x = features(g, p)
        z = self.b + self.scale * x[HAND_IDX] / 40.0
        for k in self.active:
            z += self.w[k] * (x[k] - self.mean[k]) / self.std[k]
        return z

    def score(self, g: Game, p: int) -> float:
        if g.done:                  # a finished game must outrank every unfinished position (hand scale: 1e4 / 40)
            return 0.0 if g.winner is None else (WIN_SCORE if g.winner == p else -WIN_SCORE)
        return self.logit(g, p)

    def prob(self, g: Game, p: int) -> float:
        if g.done:
            return 0.5 if g.winner is None else float(g.winner == p)
        return 1.0 / (1.0 + math.exp(-max(-30.0, min(30.0, self.logit(g, p)))))


def collect(db, n_games: int, seed: int = 0, agent: str = "greedy", epsilon: float = 0.1, keep: float = 0.3):
    """Self-play games; sample positions (from both players' points of view) labelled with the final result."""
    from ..agents import make_agent
    from ..cards.deckgen import random_deck
    rng = random.Random(seed)
    X, y, game_id = [], [], []
    t0 = time.time()
    for gi in range(n_games):
        d0, d1 = random_deck(db, rng, 40, 7), random_deck(db, rng, 40, 7)
        g = Game.new(db, d0, d1, seed=rng.randrange(2**31), first=gi % 2)
        g.validate = False
        agents = [make_agent(agent, rng.randrange(10**6)), make_agent(agent, rng.randrange(10**6))]
        samples = []
        while not g.done:
            acts = g.legal_actions()
            p = g.active
            if g.phase.value == "main" and rng.random() < keep:
                samples.append((features(g, 0), features(g, 1)))
            a = rng.choice(acts) if rng.random() < epsilon else agents[p].choose(g, acts)
            g.step(a)
        if g.winner is None:
            continue
        for f0, f1 in samples:
            X += [f0, f1]
            y += [int(g.winner == 0), int(g.winner == 1)]
            game_id += [gi, gi]
    return X, y, game_id, time.time() - t0


def train(X, y, game_id, lams=(3.0, 30.0, 300.0, 3000.0)):
    """Fit the correction by regularised logistic regression with the hand evaluation as a fixed offset.
    The regularisation strength is chosen on games held out of training (split by game)."""
    import numpy as np
    from scipy.optimize import minimize
    from sklearn.metrics import log_loss, roc_auc_score
    X, y, gid = np.asarray(X, float), np.asarray(y, float), np.asarray(game_id)
    mask = np.array(USABLE)
    val = (gid % 5) == 0
    mean, std = X[~val].mean(0), X[~val].std(0) + 1e-6
    Z = (X - mean) / std
    Z[:, ~mask] = 0.0
    off = X[:, HAND_IDX] / 40.0
    sig = lambda z: 1.0 / (1.0 + np.exp(-np.clip(z, -30, 30)))

    def fit(lam, idx):
        """theta = [correction weights..., bias, scale of the hand score]."""
        def f(theta):
            w, b, a = theta[:-2], theta[-2], theta[-1]
            z = a * off[idx] + Z[idx] @ w + b
            nll = np.sum(np.logaddexp(0, z) - y[idx] * z) + lam * np.sum(w * w)
            r = sig(z) - y[idx]
            return nll, np.concatenate([Z[idx].T @ r + 2 * lam * w, [r.sum(), (r * off[idx]).sum()]])
        x0 = np.zeros(Z.shape[1] + 2); x0[-1] = 0.2
        return minimize(f, x0, jac=True, method="L-BFGS-B").x

    tr = np.where(~val)[0]
    va = np.where(val)[0]
    th0 = fit(1e12, tr)                                   # scale + bias only: the calibrated hand score, no correction
    base = sig(th0[-1] * off[va] + th0[-2])
    out = {"baseline_val_logloss": float(log_loss(y[va], base)), "baseline_val_auc": float(roc_auc_score(y[va], base))}
    best = None
    for lam in lams:
        th = fit(lam, tr)
        pv = sig(th[-1] * off[va] + Z[va] @ th[:-2] + th[-2])
        ll = float(log_loss(y[va], pv))
        out[f"val_logloss_lam{lam:g}"] = ll
        if best is None or ll < best[0]:
            best = (ll, lam, float(roc_auc_score(y[va], pv)))
    out.update({"chosen_lambda": best[1], "val_logloss": best[0], "val_auc": best[2],
                "train_samples": int(len(tr)), "val_samples": int(len(va))})
    th = fit(best[1], np.arange(len(y)))
    out["hand_scale"] = float(th[-1])
    out["max_abs_weight"] = float(np.abs(th[:-2]).max())
    return LearnedEval(th[:-2].tolist(), float(th[-2]), mean.tolist(), std.tolist(), scale=float(th[-1])), out


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("collect"); c.add_argument("--data", default="data"); c.add_argument("--games", type=int, default=100)
    c.add_argument("--seed", type=int, default=1); c.add_argument("--agent", default="greedy"); c.add_argument("--out", required=True)
    t = sub.add_parser("train"); t.add_argument("--data", required=True, nargs="+"); t.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    import numpy as np
    if a.cmd == "collect":
        from ..cards import load_cards
        X, y, gid, secs = collect(load_cards(a.data), a.games, a.seed, a.agent)
        np.savez_compressed(a.out, X=np.asarray(X, np.float32), y=np.asarray(y, np.int8), gid=np.asarray(gid))
        print(f"{len(y)} positions from {a.games} games in {secs:.0f}s -> {a.out}")
    else:
        parts = [np.load(p) for p in a.data]
        offset, X, y, gid = 0, [], [], []
        for d in parts:
            X.append(d["X"]); y.append(d["y"]); gid.append(d["gid"] + offset); offset += int(d["gid"].max()) + 1
        model, rep = train(np.concatenate(X), np.concatenate(y), np.concatenate(gid))
        model.save(a.out, rep)
        print(json.dumps(rep, indent=1), "\n->", a.out)


if __name__ == "__main__":
    main()
