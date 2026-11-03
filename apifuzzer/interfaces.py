"""Frozen contracts shared by env, filters, mutations, and eval.

Everything downstream reads ONLY these structures, so the mock<->live filter
swap and the random<->RL policy swap happen without touching the env. Freeze
this file first; widen FilterResult by ADDING fields, never renaming.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Optional, Protocol


@dataclass
class FilterResult:
    """What a filter (mock or live) returns for one mutated payload.

    The env's observation vector and reward function read only these fields.
    """
    status: int                     # HTTP-like status code (403 block, 200 ok...)
    blocked: bool                   # True = WAF/regex signature blocked it
    reflected: bool                 # payload echoed back unsanitized
    bypassed: bool                  # True = reached the vulnerable sink (success)
    body_len: int                   # response body length
    latency_ms: float               # round-trip latency (ms)
    waf_rule: Optional[str] = None  # which rule matched, if blocked


# Mutation contract: pure (payload, action_id) -> payload. Framework-free.
MutateFn = Callable[[str, int], str]


class Filter(Protocol):
    """Identical interface for MockFilter (fast, in-process) and LiveFilter."""

    def evaluate(self, payload: str, endpoint: str = "") -> FilterResult: ...

    def reset(self) -> None: ...
