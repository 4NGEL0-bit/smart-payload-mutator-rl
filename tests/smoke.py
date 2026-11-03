"""Smoke test: env validity + a manual mutation chain + a 2k-step PPO train.
Run from project root:  python tests/smoke.py
"""
import gymnasium as gym
from stable_baselines3 import PPO
from stable_baselines3.common.env_checker import check_env

import apifuzzer.env  # noqa: F401
from apifuzzer.env.apifuzzer_env import APIFuzzerEnv
from apifuzzer.mutations.engine import ACTION_SPACE

cfg = {"reward_mode": "shaped", "paranoia": 1, "max_steps": 8}

# 1) Gymnasium API compliance
check_env(APIFuzzerEnv(cfg), warn=True)
print("[ok] check_env passed")

# 2) manual rollout — show a mutation chain and the reward signal
env = APIFuzzerEnv(cfg)
env.reset()
print("base:", repr(env.base_payload))
for a in (5, 3, 7, 8):  # case_alternate -> inline_comment -> tab -> null_byte
    _, r, term, trunc, info = env.step(a)
    print(f"  {ACTION_SPACE[a]:24s} status={info['status']} "
          f"blocked={info['blocked']} bypass={info['bypassed']} r={r:+.2f}")
    if term or trunc:
        break

# 3) short PPO train to prove the whole pipe runs
model = PPO("MlpPolicy", gym.make("APIFuzzerEnv-v0", config=cfg),
            verbose=0, device="cpu")
model.learn(total_timesteps=2000)
print("[ok] PPO trained 2000 steps")
print("[ok] SMOKE PASSED")
