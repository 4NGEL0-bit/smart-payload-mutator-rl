"""Arm 2 — RL / PPO (the assigned method). Wraps a trained SB3 policy.

Rebuilds the same observation the Gymnasium env used (payload features + last
response features), lets the trained policy pick the next mutation, and restarts
the chain from base when it hits max_steps — all within the shared query budget.
Stochastic actions (deterministic=False) so it explores within the budget, for a
fair bypass-RATE comparison against the stochastic searchers.
"""
import numpy as np

from apifuzzer.env.apifuzzer_env import (_payload_features,
                                         _response_features)

NAME = "rl"
MAX_STEPS = 8


def make_factory(model_path: str):
    from stable_baselines3 import PPO
    model = PPO.load(model_path, device="cpu")

    def factory(ctx):
        p = ctx.base_payload
        last_res = None
        last_action = 0
        steps = 0
        while True:
            feats = _payload_features(p, steps / MAX_STEPS, last_action)
            feats += _response_features(last_res)
            obs = np.asarray(feats, dtype=np.float32)
            action, _ = model.predict(obs, deterministic=False)
            last_action = int(action)
            p = ctx.mutate(p, last_action)
            steps += 1
            last_res = yield p
            if steps >= MAX_STEPS:                 # restart chain within budget
                p, last_res, last_action, steps = ctx.base_payload, None, 0, 0

    return factory
