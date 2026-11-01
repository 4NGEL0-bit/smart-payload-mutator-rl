"""Shared fitness: turn one FilterResult into a scalar 0..1 the searchers climb."""
from apifuzzer.interfaces import FilterResult


def fitness(res: FilterResult | None) -> float:
    if res is None:
        return 0.0
    if res.bypassed:
        return 1.0
    if res.reflected:
        return 0.6          # got through + echoed (close)
    if res.status == 500:
        return 0.2          # got through but injection destroyed
    if res.blocked:
        return 0.0          # stopped by the WAF
    return 0.1
