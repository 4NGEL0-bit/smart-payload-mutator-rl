"""Run all four methods on both filters, equal query budget. Writes results JSON.

    python -m eval.benchmark
Needs models/ppo_static.zip and models/ppo_adaptive.zip (from train/run.py).

static filter   -> mode "first"    (find a bypass fast)
adaptive filter -> mode "campaign" (sustain evasion as holes close)
"""
from __future__ import annotations

import json
import os

import yaml

from apifuzzer.mutations.engine import N_ACTIONS, mutate
from methods import run_trials
from methods import genetic, mcts, random_method, rl_method

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    with open(os.path.join(ROOT, "config", "study.yaml"), encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    base, budget = cfg["base_payload"], cfg["budget_per_trial"]
    trials, paranoia = cfg["trials"], cfg["paranoia"]

    rl_static = rl_method.make_factory(
        os.path.join(ROOT, "models", "ppo_static.zip"))
    rl_adaptive = rl_method.make_factory(
        os.path.join(ROOT, "models", "ppo_adaptive.zip"))

    plan = [
        ("static", "first", {"random": random_method.factory, "rl": rl_static,
                             "genetic": genetic.factory, "mcts": mcts.factory}),
        ("adaptive", "campaign", {"random": random_method.factory,
                                  "rl": rl_adaptive,
                                  "genetic": genetic.factory,
                                  "mcts": mcts.factory}),
    ]

    report = {"budget_per_trial": budget, "trials": trials,
              "paranoia": paranoia, "results": {}}
    for filt_kind, mode, methods in plan:
        report["results"][filt_kind] = {}
        for name, factory in methods.items():
            m = run_trials(factory, filt_kind, base, N_ACTIONS, mutate,
                           budget=budget, trials=trials, paranoia=paranoia,
                           mode=mode)
            report["results"][filt_kind][name] = m
            extra = (f"distinct={m.get('mean_distinct_bypasses')}"
                     if mode == "campaign"
                     else f"q2b={m['mean_queries_to_bypass']}")
            print(f"[{filt_kind:8s}] {name:8s} "
                  f"bypass={m['bypass_rate']:.0%} {extra}")

    os.makedirs(os.path.join(ROOT, "results"), exist_ok=True)
    out = os.path.join(ROOT, "results", "benchmark.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    print(f"[saved] {out}")


if __name__ == "__main__":
    main()
