"""Framework-free SQLi payload mutation engine.

Pure string transforms, NO gym/sb3 imports -> liftable into any red tool
(incl. a future CyberAgent module) with zero rework. `mutate(payload,
action_id)` dispatches on ACTION_SPACE index. Transforms compose across env
steps, which is what makes "ordered mutation chains" learnable — the thesis.

Append-only: add new actions at the END so action_id stays stable across runs.
"""
from __future__ import annotations

import re
from urllib.parse import quote

SQL_KEYWORDS = ["SELECT", "UNION", "WHERE", "FROM", "INSERT",
                "UPDATE", "DELETE", "DROP", "OR", "AND"]
_KW_RE = re.compile("|".join(SQL_KEYWORDS), re.IGNORECASE)


def _identity(p: str) -> str:
    return p


def _url_encode(p: str) -> str:
    return quote(p, safe="")


def _double_url_encode(p: str) -> str:
    return quote(quote(p, safe=""), safe="")


def _inline_comment(p: str) -> str:
    """SELECT -> SE/**/LECT : split each SQL keyword with a block comment."""
    def inject(m: re.Match) -> str:
        w = m.group(0)
        mid = max(len(w) // 2, 1)
        return w[:mid] + "/**/" + w[mid:]
    return _KW_RE.sub(inject, p)


def _line_comment_suffix(p: str) -> str:
    return p + " -- -"


def _case_alternate(p: str) -> str:
    out, upper = [], True
    for ch in p:
        if ch.isalpha():
            out.append(ch.upper() if upper else ch.lower())
            upper = not upper
        else:
            out.append(ch)
    return "".join(out)


def _space_to_inline_comment(p: str) -> str:
    return p.replace(" ", "/**/")


def _space_to_tab(p: str) -> str:
    return p.replace(" ", "\t")


def _null_byte(p: str) -> str:
    return p.replace("'", "'%00", 1) if "'" in p else "%00" + p


def _equals_to_like(p: str) -> str:
    """' OR 1=1  ->  ' OR 1 LIKE 1 : classic '=' filter evasion."""
    return p.replace("=", " LIKE ")


# Ordered action space — list index == action_id. APPEND-ONLY.
_ACTIONS = [
    ("identity", _identity),
    ("url_encode", _url_encode),
    ("double_url_encode", _double_url_encode),
    ("inline_comment", _inline_comment),
    ("line_comment_suffix", _line_comment_suffix),
    ("case_alternate", _case_alternate),
    ("space_to_inline_comment", _space_to_inline_comment),
    ("space_to_tab", _space_to_tab),
    ("null_byte", _null_byte),
    ("equals_to_like", _equals_to_like),
]

ACTION_SPACE = [name for name, _ in _ACTIONS]
N_ACTIONS = len(_ACTIONS)


def mutate(payload: str, action_id: int) -> str:
    if not 0 <= action_id < N_ACTIONS:
        raise IndexError(f"action_id {action_id} out of 0..{N_ACTIONS - 1}")
    return _ACTIONS[action_id][1](payload)
