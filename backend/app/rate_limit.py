# RUN_ID=cd8a80a2-59d0-4158-ac4c-415a12a4849b
"""M8b-3 AppSec F4: rate limit per-user untuk rute ber-egress (ask/ask-relevance).

Modul terpisah dari main supaya projects.py bisa import tanpa circular
(main meng-include router projects). Pola SA-03 (deque in-memory).
ponytail: ceiling = per-process memory, reset saat restart, tidak shared
antar instance. Upgrade Redis (INCR+EXPIRE) saat multi-instance.
"""
from __future__ import annotations

import threading
import time
from collections import defaultdict, deque

from fastapi import HTTPException

import math

ASK_RATE_MAX = 20
ASK_RATE_WINDOW = 60.0
_ask_hits: dict[str, deque] = defaultdict(deque)
_ask_lock = threading.Lock()


def ask_rate_check(user_id: str) -> None:
    """Raise 429 + Retry-After bila user > ASK_RATE_MAX dalam window."""
    now = time.monotonic()
    with _ask_lock:
        if len(_ask_hits) > 10_000:  # bound memory under user churn
            for k in [k for k, q in _ask_hits.items()
                      if not q or now - q[-1] >= ASK_RATE_WINDOW]:
                del _ask_hits[k]
        q = _ask_hits[user_id]
        while q and now - q[0] >= ASK_RATE_WINDOW:
            q.popleft()
        if len(q) >= ASK_RATE_MAX:
            wait = max(1, math.ceil(ASK_RATE_WINDOW - (now - q[0])))
            raise HTTPException(status_code=429, detail="Too many requests",
                                headers={"Retry-After": str(wait)})
        q.append(now)
