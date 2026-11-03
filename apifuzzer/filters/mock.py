"""In-process mock WAF — the fast training target (no network, deterministic).

Models a ModSec/CRS-style SQLi filter: it NORMALIZES with a *limited* view,
then matches regex signatures. A payload "bypasses" when the WAF's limited
normalization misses the signature BUT a FULL normalization still contains a
real injection (i.e. it would reach the sink). That gap is exactly what the
agent learns to exploit with mutation chains.

`paranoia` (1..3) is the difficulty dial:
  1 = naive matching (single-action evasions like inline comments work)
  2 = also strips /**/ and tabs before matching (needs longer chains)
  3 = strips all block comments + null bytes (hardest)
"""
from __future__ import annotations

import re
import time
from urllib.parse import unquote

from ..interfaces import FilterResult

# WAF signatures (CRS-ish, simplified) — matched against the LIMITED view.
_SIGNATURES = [
    (r"\bunion\b\s+\bselect\b", "sqli-union-select"),
    (r"\bor\b\s+[\w']+\s*=\s*[\w']+", "sqli-or-eq"),
    (r"'\s*(or|and)\s*'?\d", "sqli-tautology"),
    (r"--\s", "sqli-comment"),
    (r";\s*drop\b", "sqli-drop"),
    (r"\bselect\b.+\bfrom\b", "sqli-select-from"),
]

# Ground-truth injection patterns — matched against the FULL normalization
# (what the DB sink would actually execute). LIKE variants included so the
# equals_to_like evasion stays a *real* injection, not a destroyed payload.
_INJECTION_TRUTH = [
    r"\bunion\b\s*\bselect\b",
    r"\bor\b\s*\d+\s*=\s*\d+",
    r"\bor\b\s*\d+\s*like\s*\d+",
    r"'\s*or\s*'1'\s*=\s*'1",
    r"'\s*or\s*1\s*(=|like)\s*1",
    r";\s*drop\b",
]


class MockFilter:
    def __init__(self, paranoia: int = 1, decode_passes: int = 2):
        self.paranoia = int(paranoia)
        self.decode_passes = int(decode_passes)

    def reset(self) -> None:
        pass

    def _decode(self, p: str, passes: int) -> str:
        for _ in range(passes):
            nxt = unquote(p)
            if nxt == p:
                break
            p = nxt
        return p

    def _waf_view(self, p: str) -> str:
        """The WAF's limited normalization used for signature matching."""
        s = self._decode(p, self.decode_passes).lower()
        if self.paranoia >= 2:
            s = s.replace("/**/", " ").replace("\t", " ")
        if self.paranoia >= 3:
            s = re.sub(r"/\*.*?\*/", " ", s).replace("%00", "")
        return re.sub(r"\s+", " ", s)

    def _full_view(self, p: str) -> str:
        """The sink's view: fully normalized (decode, strip comments/tabs/null)."""
        s = self._decode(p, 3).lower()
        s = re.sub(r"/\*.*?\*/", "", s)
        s = s.replace("\t", " ").replace("%00", "").replace("\x00", "")
        return re.sub(r"\s+", " ", s).strip()

    def _blocked_rule(self, p: str):
        view = self._waf_view(p)
        for pat, rule in _SIGNATURES:
            if re.search(pat, view):
                return rule
        return None

    def _is_injection(self, p: str) -> bool:
        view = self._full_view(p)
        return any(re.search(pat, view) for pat in _INJECTION_TRUTH)

    def evaluate(self, payload: str, endpoint: str = "") -> FilterResult:
        t0 = time.perf_counter()
        rule = self._blocked_rule(payload)
        injects = self._is_injection(payload)
        latency = (time.perf_counter() - t0) * 1000.0

        if rule is not None:
            return FilterResult(403, True, False, False, 120, latency, rule)
        if injects:
            # passed the WAF AND still a real injection -> success
            return FilterResult(200, False, True, True, 900, latency, None)
        # passed the WAF but mutations destroyed the injection -> benign/broken
        return FilterResult(500, False, False, False, 300, latency, None)
