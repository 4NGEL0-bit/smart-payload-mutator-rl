"""Arm 1 — Random search (the control). Blind random mutation chains."""
import numpy as np

NAME = "random"


def factory(ctx):
    rng = np.random.default_rng(ctx.seed)
    while True:
        p = ctx.base_payload
        for _ in range(int(rng.integers(1, 6))):
            p = ctx.mutate(p, int(rng.integers(0, ctx.n_actions)))
        _ = yield p
