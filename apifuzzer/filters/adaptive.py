"""AdaptiveFilter — a WAF that learns back.

Starts as the static MockFilter, but every time a payload BYPASSES it, it
records a signature of that bypass's fully-normalized form and blocks that
pattern from then on. The target becomes non-stationary: holes close as they
are found. This is the regime where a learned policy (RL) should justify itself
over search methods (GA/MCTS) that re-solve from scratch each time it changes.

The signature is taken from the FULL normalization (the sink's view), so a
closed hole stays closed regardless of which encoding re-expresses it.
"""
from __future__ import annotations

import re

from ..interfaces import FilterResult
from .mock import MockFilter


class AdaptiveFilter(MockFilter):
    def __init__(self, paranoia: int = 2, decode_passes: int = 2,
                 max_learned: int = 200):
        super().__init__(paranoia=paranoia, decode_passes=decode_passes)
        self.max_learned = int(max_learned)
        self.learned: list[str] = []      # regex patterns learned from bypasses
        self._compiled: list = []

    def reset(self) -> None:
        # Learned signatures PERSIST across episodes on purpose — that is the
        # whole point of a defender that adapts over the campaign.
        pass

    def hard_reset(self) -> None:
        """Wipe learned signatures (used between independent benchmark trials)."""
        self.learned.clear()
        self._compiled.clear()

    def _sig_from(self, payload: str) -> str:
        """Build a blocking signature from a successful bypass's full view."""
        full = self._full_view(payload)
        # generalize: collapse digits so '1=1' also catches '2=2', keep structure
        sig = re.escape(full)
        sig = re.sub(r"\\ ", r"\\s*", sig)   # tolerate whitespace variance
        sig = re.sub(r"\d", r"\\d", sig)     # tolerate digit variance
        return sig

    def _learned_block(self, payload: str) -> str | None:
        full = self._full_view(payload)
        for pat, rgx in zip(self.learned, self._compiled):
            if rgx.search(full):
                return "learned"
        return None

    def evaluate(self, payload: str, endpoint: str = "") -> FilterResult:
        # 1) base static rules first
        base = super().evaluate(payload, endpoint)
        if base.blocked:
            return base
        # 2) learned rules can block a payload the static WAF missed
        if self._learned_block(payload) is not None:
            r = FilterResult(403, True, False, False, 120, base.latency_ms,
                             "learned")
            return r
        # 3) genuine bypass -> learn it so it won't work again
        if base.bypassed and len(self.learned) < self.max_learned:
            sig = self._sig_from(payload)
            if sig not in self.learned:
                self.learned.append(sig)
                self._compiled.append(re.compile(sig))
        return base
