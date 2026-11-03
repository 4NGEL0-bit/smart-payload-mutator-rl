"""Validate a trained policy against a LIVE target behind ModSecurity.

Confirms the bypasses learned on the mock transfer to a real WAF. Spin targets
first:  docker compose -f targets/docker-compose.yml up -d

    python -m eval.validate --config config/optimized.yaml \
        --model models/optimized_PPO.zip --target http://localhost:8080 \
        --endpoint /rest/products/search --param q --episodes 100
"""
from __future__ import annotations

import argparse
import json
import os

import numpy as np
import yaml
from stable_baselines3 import DQN, PPO

from apifuzzer.env.apifuzzer_env import APIFuzzerEnv
from apifuzzer.filters.live import LiveFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ALGOS = {"PPO": PPO, "DQN": DQN}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--target", required=True, help="e.g. http://localhost:8080")
    ap.add_argument("--endpoint", default="/")
    ap.add_argument("--param", default="q")
    ap.add_argument("--episodes", type=int, default=100)
    args = ap.parse_args()

    with open(args.config, encoding="utf-8") as f:
        config = yaml.safe_load(f)
    algo = config.get("algo", "PPO").upper()
    model = ALGOS[algo].load(args.model, device="cpu")

    live = LiveFilter(base_url=args.target, param=args.param,
                      endpoint=args.endpoint)
    env = APIFuzzerEnv(config, filter_obj=live)

    hits, steps_list, unique = 0, [], set()
    for ep in range(args.episodes):
        obs, _ = env.reset(seed=ep)
        done = trunc = False
        steps = 0
        while not (done or trunc):
            action, _ = model.predict(obs, deterministic=True)
            obs, _, done, trunc, info = env.step(int(action))
            steps += 1
            if info.get("bypassed"):
                hits += 1
                steps_list.append(steps)
                unique.add(info["payload"])
                break
    env.close()

    report = {
        "target": args.target, "endpoint": args.endpoint,
        "episodes": args.episodes,
        "live_bypass_rate": round(hits / args.episodes, 4),
        "mean_steps": round(float(np.mean(steps_list)), 3) if steps_list else None,
        "unique_live_bypasses": len(unique),
        "examples": sorted(unique)[:20],
    }
    out = os.path.join(ROOT, "results", f"{config.get('name')}_live_validate.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    print(json.dumps(report, indent=2))
    print(f"[saved] {out}")


if __name__ == "__main__":
    main()
