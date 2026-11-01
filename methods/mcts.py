"""Arm 4 — MCTS (UCT over the mutation tree). No training.

The tree's root is the base payload; each edge applies one mutation. We descend
by UCB1, expanding unexplored actions first, express the chain into a payload,
query the filter, and backpropagate the fitness up the chain. Pure search — the
'do you even need ML?' challenger.
"""
import math

import numpy as np

from ._fitness import fitness

NAME = "mcts"
MAX_DEPTH = 6
C_UCB = 1.4


def factory(ctx):
    rng = np.random.default_rng(ctx.seed)
    N: dict = {}   # visits per action-prefix (tuple)
    W: dict = {}   # total value per prefix

    def ucb_select(prefix):
        parent_n = N.get(prefix, 1)
        best, best_val = 0, -1.0
        for a in range(ctx.n_actions):
            key = prefix + (a,)
            n = N.get(key, 0)
            if n == 0:
                val = 1e6 + rng.random()          # explore unseen first
            else:
                val = (W[key] / n) + C_UCB * math.sqrt(
                    math.log(parent_n + 1) / n)
            if val > best_val:
                best_val, best = val, a
        return best

    while True:
        prefix, p = (), ctx.base_payload
        depth = int(rng.integers(1, MAX_DEPTH + 1))
        for _ in range(depth):
            a = ucb_select(prefix)
            prefix += (a,)
            p = ctx.mutate(p, a)
        res = yield p
        score = fitness(res)
        for i in range(1, len(prefix) + 1):          # backprop along chain
            key = prefix[:i]
            N[key] = N.get(key, 0) + 1
            W[key] = W.get(key, 0.0) + score
