"""Live HTTP filter adapter — same interface as MockFilter, for the VALIDATION
burst against a real target behind ModSecurity/DVWA. NOT used in the training
loop (network latency x thousands of episodes = throughput death).
"""
from __future__ import annotations

import time

import requests

from ..interfaces import FilterResult

_ERR_MARKERS = ("sql syntax", "sqlite", "mysql", "psql", "odbc", "ora-",
                "you have an error in your sql")


class LiveFilter:
    def __init__(self, base_url: str, param: str = "q", timeout: float = 5.0,
                 endpoint: str = "/"):
        self.base_url = base_url.rstrip("/")
        self.param = param
        self.timeout = timeout
        self.endpoint = endpoint
        self._s = requests.Session()

    def reset(self) -> None:
        pass

    def evaluate(self, payload: str, endpoint: str = "") -> FilterResult:
        url = self.base_url + (endpoint or self.endpoint or "/")
        t0 = time.perf_counter()
        try:
            r = self._s.get(url, params={self.param: payload}, timeout=self.timeout)
            latency = (time.perf_counter() - t0) * 1000.0
            body = r.text or ""
            low = body.lower()
            blocked = r.status_code in (403, 406) or "mod_security" in low \
                or "not acceptable" in low
            reflected = payload in body
            bypassed = (not blocked) and (
                any(m in low for m in _ERR_MARKERS) or reflected)
            return FilterResult(
                status=r.status_code, blocked=blocked, reflected=reflected,
                bypassed=bypassed, body_len=len(body), latency_ms=latency,
                waf_rule="modsec" if blocked else None)
        except requests.RequestException:
            latency = (time.perf_counter() - t0) * 1000.0
            return FilterResult(0, False, False, False, 0, latency, "error")
