"""Train PPO on the shaped env, against a chosen filter (static or adaptive).

    python train/run.py --filter static
    python train/run.py --filter adaptive
Saves models/ppo_<filter>.zip
"""
from __future__ import annotations

import argparse
import os

import gymnasium as gym
import yaml
from stable_baselines3 import PPO
from stable_baselines3.common.env_util import make_vec_env

import apifuzzer.env  # noqa: F401 registers APIFuzzerEnv-v0
from apifuzzer.filters import AdaptiveFilter, MockFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def make_factory(config, filter_kind):
    def _f():
        if filter_kind == "adaptive":
            filt = AdaptiveFilter(paranoia=config["paranoia"])
        else:
            filt = MockFilter(paranoia=config["paranoia"])
        return gym.make("APIFuzzerEnv-v0", config=config, filter_obj=filt)
    return _f


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--filter", choices=["static", "adaptive"], default="static")
    ap.add_argument("--timesteps", type=int, default=None)
    args = ap.parse_args()

    with open(os.path.join(ROOT, "config", "study.yaml"), encoding="utf-8") as f:
        config = yaml.safe_load(f)
    steps = args.timesteps or config["total_timesteps"]

    os.makedirs(os.path.join(ROOT, "models"), exist_ok=True)
    os.makedirs(os.path.join(ROOT, "results", "tb"), exist_ok=True)
    venv = make_vec_env(make_factory(config, args.filter),
                        n_envs=config["n_envs"])
    model = PPO("MlpPolicy", venv, verbose=1, device="cpu",
                tensorboard_log=os.path.join(ROOT, "results", "tb"))
    print(f"[train] filter={args.filter} steps={steps}")
    model.learn(total_timesteps=steps, progress_bar=False)
    out = os.path.join(ROOT, "models", f"ppo_{args.filter}")
    model.save(out)
    print(f"[saved] {out}.zip")


if __name__ == "__main__":
    main()
