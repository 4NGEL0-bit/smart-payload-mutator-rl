"""Train the RL fuzzer on the in-process mock filter (fast, CPU).

    python train/run.py --config config/optimized.yaml
    python train/run.py --config config/cahier.yaml

Saves the model to models/<name>_<algo>.zip and TensorBoard logs to results/tb.
"""
from __future__ import annotations

import argparse
import os

import gymnasium as gym
import yaml
from stable_baselines3 import DQN, PPO
from stable_baselines3.common.env_util import make_vec_env

import apifuzzer.env  # noqa: F401  (registers APIFuzzerEnv-v0)

ALGOS = {"PPO": PPO, "DQN": DQN}
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def make_factory(config: dict):
    def _f():
        return gym.make("APIFuzzerEnv-v0", config=config)
    return _f


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--timesteps", type=int, default=None)
    ap.add_argument("--n-envs", type=int, default=4)
    args = ap.parse_args()

    with open(args.config, encoding="utf-8") as f:
        config = yaml.safe_load(f)

    name = config.get("name", "run")
    algo_name = config.get("algo", "PPO").upper()
    timesteps = args.timesteps or int(config.get("total_timesteps", 200000))
    n_envs = 1 if algo_name == "DQN" else args.n_envs  # DQN = single env

    model_dir = os.path.join(ROOT, "models")
    log_dir = os.path.join(ROOT, "results", "tb")
    os.makedirs(model_dir, exist_ok=True)
    os.makedirs(log_dir, exist_ok=True)

    venv = make_vec_env(make_factory(config), n_envs=n_envs)
    Algo = ALGOS[algo_name]
    model = Algo("MlpPolicy", venv, verbose=1, tensorboard_log=log_dir,
                 device="cpu")

    print(f"[train] {name} | {algo_name} | {timesteps} steps | "
          f"{n_envs} env(s) | reward={config.get('reward_mode')} "
          f"| paranoia={config.get('paranoia')}")
    model.learn(total_timesteps=timesteps, progress_bar=False)

    out = os.path.join(model_dir, f"{name}_{algo_name}")
    model.save(out)
    print(f"[saved] {out}.zip")


if __name__ == "__main__":
    main()
