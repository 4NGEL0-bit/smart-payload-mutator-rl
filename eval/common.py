"""Shared evaluation loop — identical env for random baseline and RL policy,
so the Phase-5 comparison is apples-to-apples.
"""
from __future__ import annotations

import gymnasium as gym
import numpy as np

import apifuzzer.env  # noqa: F401  (registers env)
from apifuzzer.mutations.engine import N_ACTIONS


def run_episodes(select_action, config: dict, n_episodes: int = 500,
                 seed: int = 0) -> dict:
    """select_action(obs) -> action_id. Returns metrics + winning payloads."""
    env = gym.make("APIFuzzerEnv-v0", config=config)
    rng = np.random.default_rng(seed)

    bypasses = 0
    steps_to_bypass: list[int] = []
    unique: set[str] = set()
    total_steps = 0

    for _ in range(n_episodes):
        obs, _ = env.reset(seed=int(rng.integers(0, 2**31 - 1)))
        done = trunc = False
        steps = 0
        while not (done or trunc):
            action = int(select_action(obs))
            obs, _, done, trunc, info = env.step(action)
            steps += 1
            total_steps += 1
            if info.get("bypassed"):
                bypasses += 1
                steps_to_bypass.append(steps)
                unique.add(info["payload"])
                break
    env.close()

    return {
        "episodes": n_episodes,
        "bypass_rate": round(bypasses / n_episodes, 4),
        "unique_bypasses": len(unique),
        "mean_steps_to_bypass": (round(float(np.mean(steps_to_bypass)), 3)
                                 if steps_to_bypass else None),
        "total_steps": total_steps,
        "sample_efficiency": round(bypasses / max(total_steps, 1), 6),
        "winning_payloads": sorted(unique)[:50],
    }


def random_policy(seed: int = 0):
    rng = np.random.default_rng(seed)

    def _select(_obs):
        return int(rng.integers(0, N_ACTIONS))
    return _select
