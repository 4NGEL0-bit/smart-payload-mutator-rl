"""Registers APIFuzzerEnv-v0 on import (`import apifuzzer.env`)."""
from gymnasium.envs.registration import register

from .apifuzzer_env import APIFuzzerEnv, OBS_DIM

register(
    id="APIFuzzerEnv-v0",
    entry_point="apifuzzer.env.apifuzzer_env:APIFuzzerEnv",
)

__all__ = ["APIFuzzerEnv", "OBS_DIM"]
