"""A small in-memory sliding-window rate limiter (no extra packages needed).

Limit: it lives in one process's memory. With several server processes each has its own
counters, and a restart resets them. A shared store (for example Redis) would be needed
for a larger deployment.
"""

import math
import threading
import time
from collections import deque


class SlidingWindowLimiter:
    def __init__(self, limit: int, window_seconds: int, clock=time.monotonic):
        self.limit = limit
        self.window = window_seconds
        self._clock = clock
        self._hits: dict[str, deque] = {}
        self._lock = threading.Lock()
        self._calls = 0

    def check(self, key: str) -> tuple[bool, int]:
        """Return (allowed, retry_after_seconds)."""
        now = self._clock()
        cutoff = now - self.window
        with self._lock:
            self._calls += 1
            if self._calls % 500 == 0:
                self._cleanup(cutoff)
            hits = self._hits.setdefault(key, deque())
            while hits and hits[0] <= cutoff:
                hits.popleft()
            if len(hits) >= self.limit:
                retry = max(1, math.ceil(hits[0] + self.window - now))
                return False, retry
            hits.append(now)
            return True, 0

    def _cleanup(self, cutoff: float) -> None:
        for key in [k for k, h in self._hits.items() if not h or h[-1] <= cutoff]:
            del self._hits[key]
