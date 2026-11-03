"""Phase-5 evaluation: trained RL policy vs random fuzzer (the control),
on the same env. Writes results/<name>_eval.json and a bar-chart PNG.

    python eval/evaluate.py --config config/optimized.yaml \
        --model models/optimized_PPO.zip
"""
from __future__ import annotations

import argparse
import json
import os

import matplotlib
import yaml

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from stable_baselines3 import DQN, PPO  # noqa: E402

from eval.common import random_policy, run_episodes  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ALGOS = {"PPO": PPO, "DQN": DQN}


def model_policy(model):
    def _select(obs):
        action, _ = model.predict(obs, deterministic=True)
        return int(action)
    return _select


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--episodes", type=int, default=500)
    args = ap.parse_args()

    with open(args.config, encoding="utf-8") as f:
        config = yaml.safe_load(f)
    name = config.get("name", "run")
    algo = config.get("algo", "PPO").upper()

    model = ALGOS[algo].load(args.model, device="cpu")

    rnd = run_episodes(random_policy(seed=1), config, args.episodes, seed=1)
    rl = run_episodes(model_policy(model), config, args.episodes, seed=1)

    report = {"config": name, "algo": algo, "episodes": args.episodes,
              "random": rnd, "rl": rl}
    lift = (rl["bypass_rate"] / rnd["bypass_rate"]) if rnd["bypass_rate"] else None
    report["bypass_rate_lift_x"] = round(lift, 2) if lift else None

    os.makedirs(os.path.join(ROOT, "results"), exist_ok=True)
    out_json = os.path.join(ROOT, "results", f"{name}_eval.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    # bar chart: bypass rate random vs RL
    fig, ax = plt.subplots(figsize=(5, 4))
    ax.bar(["random", f"RL ({algo})"],
           [rnd["bypass_rate"], rl["bypass_rate"]],
           color=["#888", "#2a7de1"])
    ax.set_ylabel("bypass rate")
    ax.set_title(f"{name}: RL vs random (n={args.episodes})")
    for i, v in enumerate([rnd["bypass_rate"], rl["bypass_rate"]]):
        ax.text(i, v, f"{v:.2%}", ha="center", va="bottom")
    out_png = os.path.join(ROOT, "results", f"{name}_eval.png")
    fig.tight_layout()
    fig.savefig(out_png, dpi=120)

    print(json.dumps(report, indent=2))
    print(f"[saved] {out_json}")
    print(f"[saved] {out_png}")


if __name__ == "__main__":
    main()
