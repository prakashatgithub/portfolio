"""In-memory failed-attempt tracking and temporary blocking.

After ``max_failures`` bad codes inside the window, the key (an IP or a browser
session) is blocked for ``lockout_seconds``. State is per-process and resets on
restart, which was the agreed trade-off.
"""
from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field


@dataclass
class _Entry:
    failures: list[float] = field(default_factory=list)
    blocked_until: float = 0.0


class LockoutManager:
    def __init__(self, max_failures: int = 3, lockout_seconds: int = 300, window_seconds: int | None = None,
                 clock=time.time):
        self.max_failures = max_failures
        self.lockout_seconds = lockout_seconds
        self.window_seconds = window_seconds or lockout_seconds
        self._clock = clock
        self._entries: dict[str, _Entry] = {}
        self._lock = threading.Lock()

    def seconds_remaining(self, *keys: str) -> int:
        """Largest remaining block time across the keys (0 when none is blocked)."""
        now = self._clock()
        with self._lock:
            remaining = [e.blocked_until - now for k in keys if (e := self._entries.get(k))]
        return max([0, *[int(r) + 1 for r in remaining if r > 0]])

    def is_blocked(self, *keys: str) -> bool:
        return self.seconds_remaining(*keys) > 0

    def register_failure(self, *keys: str) -> int:
        """Record a failure for every key. Returns attempts left before lockout (0 = now blocked)."""
        now = self._clock()
        left = self.max_failures
        with self._lock:
            for key in keys:
                entry = self._entries.setdefault(key, _Entry())
                entry.failures = [t for t in entry.failures if now - t < self.window_seconds]
                entry.failures.append(now)
                if len(entry.failures) >= self.max_failures:
                    entry.blocked_until = now + self.lockout_seconds
                    entry.failures.clear()
                    left = 0
                else:
                    left = min(left, self.max_failures - len(entry.failures))
        return left

    def register_success(self, *keys: str) -> None:
        with self._lock:
            for key in keys:
                entry = self._entries.get(key)
                if entry:
                    entry.failures.clear()

    def unblock(self, key: str) -> None:
        with self._lock:
            self._entries.pop(key, None)

    def blocked(self) -> dict[str, int]:
        """Currently blocked keys and seconds left, for the admin console."""
        now = self._clock()
        with self._lock:
            return {k: int(e.blocked_until - now) + 1 for k, e in self._entries.items() if e.blocked_until > now}
