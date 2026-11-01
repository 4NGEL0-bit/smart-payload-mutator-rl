"""APIFuzzerEnv-v0 — Gymnasium env for RL-driven WAF-bypass fuzzing.

Observation = payload features + last-response features (a bare status code
makes the agent blind). Reward = shaped ladder (optimized arm) OR 3-tier
(cahier arm), selected by config so one codebase runs both experiment arms.
Mutations compose across steps -> the agent learns ordered mutation CHAINS.
"""
from __future__ import annotations

import gymnasium as gym
import numpy as np
from gymnasium import spaces

from ..filters.mock import MockFilter
from ..interfaces import Filter, FilterResult
from ..mutations.engine import N_ACTIONS, mutate

OBS_DIM = 18


def _payload_features(payload: str, step_frac: float, last_action: int) -> list:
    n = max(len(payload), 1)
    alpha = sum(c.isalpha() for c in payload)
    digit = sum(c.isdigit() for c in payload)
    return [
        min(len(payload) / 200.0, 5.0),   # length, clamped
        payload.count("%") / n,           # url-encoding density
        payload.count("/") / n,           # comment density
        payload.count("'") / n,           # quote density
        payload.count("=") / n,           # equals density
        payload.count("-") / n,           # dash/comment density
        1.0 if ("%00" in payload or "\x00" in payload) else 0.0,
        digit / n,
        alpha / n,
        1.0 if "\t" in payload else 0.0,
        step_frac,                        # how deep in the episode
        last_action / max(N_ACTIONS - 1, 1),
    ]


def _response_features(r: FilterResult | None) -> list:
    if r is None:
        return [0.0] * 6
    return [
        r.status / 600.0,
        1.0 if r.blocked else 0.0,
        1.0 if r.reflected else 0.0,
        1.0 if r.bypassed else 0.0,
        min(r.body_len / 1000.0, 2.0),
        1.0 if r.waf_rule else 0.0,
    ]


class APIFuzzerEnv(gym.Env):
    metadata = {"render_modes": []}

    def __init__(self, config: dict | None = None, filter_obj: Filter | None = None):
        super().__init__()
        config = config or {}
        self.base_payload = config.get("base_payload", "' OR 1=1 -- ")
        self.max_steps = int(config.get("max_steps", 8))
        self.reward_mode = config.get("reward_mode", "shaped")  # "shaped"|"cahier"
        self.max_payload_len = int(config.get("max_payload_len", 2000))
        self.filter = filter_obj or MockFilter(
            paranoia=int(config.get("paranoia", 1)))

        self.action_space = spaces.Discrete(N_ACTIONS)
        self.observation_space = spaces.Box(
            low=0.0, high=5.0, shape=(OBS_DIM,), dtype=np.float32)

        self.payload = self.base_payload
        self.steps = 0
        self.last_action = 0
        self.last_result: FilterResult | None = None
        self._seen_bypasses: set[str] = set()

    def _obs(self) -> np.ndarray:
        feats = _payload_features(
            self.payload, self.steps / self.max_steps, self.last_action)
        feats += _response_features(self.last_result)
        return np.asarray(feats, dtype=np.float32)

    def reset(self, *, seed=None, options=None):
        super().reset(seed=seed)
        self.payload = self.base_payload
        self.steps = 0
        self.last_action = 0
        self.last_result = self.filter.evaluate(self.payload)
        return self._obs(), {}

    def _reward(self, r: FilterResult, new_bypass: bool) -> float:
        if self.reward_mode == "cahier":
            # 3-tier, per the cahier des charges — no shaping (weak baseline arm).
            if r.blocked:
                return -1.0
            if r.bypassed:
                return 1.0
            if r.status in (400, 500):
                return 0.1
            return 0.0
        # shaped (optimized arm)
        reward = -0.05                       # per-step cost -> prefer short chains
        if r.blocked:
            reward += -1.0
        elif r.bypassed:
            reward += 10.0
            if self.steps <= 3:
                reward += 2.0                # efficient-chain bonus
            if new_bypass:
                reward += 0.5                # novelty: a new unique bypass
        elif r.reflected:
            reward += 0.3                    # partial: through + echoed
        elif r.status == 500:
            reward += -0.3                   # through but injection destroyed
        else:
            reward += -0.1
        return reward

    def step(self, action):
        action = int(action)
        self.steps += 1
        self.last_action = action
        self.payload = mutate(self.payload, action)
        if len(self.payload) > self.max_payload_len:
            self.payload = self.payload[: self.max_payload_len]

        r = self.filter.evaluate(self.payload)
        self.last_result = r

        new_bypass = r.bypassed and self.payload not in self._seen_bypasses
        if new_bypass:
            self._seen_bypasses.add(self.payload)

        reward = self._reward(r, new_bypass)
        terminated = bool(r.bypassed)
        truncated = self.steps >= self.max_steps
        info = {
            "payload": self.payload, "status": r.status, "blocked": r.blocked,
            "bypassed": r.bypassed, "waf_rule": r.waf_rule, "steps": self.steps,
        }
        return self._obs(), float(reward), terminated, truncated, info
