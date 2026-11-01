"""Fair-comparison harness.

The honest currency across Random / RL / GA / MCTS is the number of FILTER
QUERIES (each request to the WAF is the expensive thing). Every method gets the
same budget of queries per trial, from the same base payload, over the same
action space. Two experiment modes:

MODE "first" (STATIC filter) — "can you find a bypass, and how fast?"
    Stop at the first bypass. Metrics: bypass_rate, mean_queries_to_bypass.

MODE "campaign" (ADAPTIVE filter) — "can you SUSTAIN evasion as holes close?"
    Do NOT stop at first bypass. The filter learns a signature from each bypass
    and blocks it, so the method must keep finding NEW ones. Metric:
    mean_distinct_bypasses per campaign. This is where a learned policy (RL) can
    show value over search that re-solves from scratch.

Method protocol (generator): method(ctx) yields a candidate payload; the harness
evaluates it (one query), then .send()s the FilterResult back for the next.
"""
from __future__ import annotations

from dataclasses import dataclass
from statistics import mean

from apifuzzer.filters import AdaptiveFilter, MockFilter
from apifuzzer.interfaces import FilterResult


@dataclass
class Context:
    base_payload: str
    n_actions: int
    budget: int
    mutate: callable
    seed: int = 0


def make_filter(kind: str, paranoia: int = 2):
    if kind == "static":
        return MockFilter(paranoia=paranoia)
    if kind == "adaptive":
        return AdaptiveFilter(paranoia=paranoia)
    raise ValueError(kind)


def _drive(gen, filt, budget, mode):
    """Run one campaign/trial. Returns (found, queries_to_first, distinct)."""
    used = 0
    first_q = None
    distinct: set[str] = set()
    try:
        candidate = next(gen)
        while used < budget:
            res: FilterResult = filt.evaluate(candidate)
            used += 1
            if res.bypassed:
                if first_q is None:
                    first_q = used
                distinct.add(candidate)
                if mode == "first":
                    break
            candidate = gen.send(res)
    except StopIteration:
        pass
    return (first_q is not None), first_q, len(distinct)


def run_trials(method_factory, filter_kind, base_payload, n_actions, mutate,
               budget=60, trials=300, paranoia=2, mode="first") -> dict:
    results = []
    unique_global: set[str] = set()
    for t in range(trials):
        filt = make_filter(filter_kind, paranoia)   # fresh target per trial
        ctx = Context(base_payload, n_actions, budget, mutate, seed=t)
        found, first_q, distinct = _drive(
            method_factory(ctx), filt, budget, mode)
        results.append((found, first_q, distinct))

    hits = [r for r in results if r[0]]
    out = {
        "filter": filter_kind,
        "mode": mode,
        "trials": trials,
        "budget_per_trial": budget,
        "bypass_rate": round(len(hits) / trials, 4),
        "mean_queries_to_bypass": round(mean([r[1] for r in hits]), 2)
        if hits else None,
    }
    if mode == "campaign":
        out["mean_distinct_bypasses"] = round(
            mean([r[2] for r in results]), 2)
        out["max_distinct_bypasses"] = max(r[2] for r in results)
    return out
