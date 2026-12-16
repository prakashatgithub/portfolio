"""Per-IP rate limiting, a global daily token/cost budget and the demo kill switch."""
from __future__ import annotations

import datetime as dt
import threading
import time
from collections import defaultdict, deque
from dataclasses import dataclass, field

# USD per million tokens (input, output). Used for budget tracking only; check
# https://www.anthropic.com/pricing when changing models.
PRICES_PER_MTOK: dict[str, tuple[float, float]] = {
    "claude-opus-5-5": (4.00, 20.00),
    "claude-sonnet-5-5": (2.00, 10.00),
    "claude-haiku-5-5": (0.10, 0.50),
}
DEFAULT_PRICE = (4.00, 20.00)


def estimate_cost(model: str, input_tokens: int, output_tokens: int) -> float:
    pin, pout = PRICES_PER_MTOK.get(model, DEFAULT_PRICE)
    return (input_tokens * pin + output_tokens * pout) / 1_000_000


@dataclass
class DailyUsage:
    day: str
    calls: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    cost_usd: float = 0.0
    by_project: dict[str, int] = field(default_factory=lambda: defaultdict(int))

    @property
    def tokens(self) -> int:
        return self.input_tokens + self.output_tokens


class UsageGuard:
    def __init__(self, calls_per_ip_per_hour: int, daily_token_budget: int, daily_cost_budget: float,
                 clock=time.time):
        self.calls_per_ip_per_hour = calls_per_ip_per_hour
        self.daily_token_budget = daily_token_budget
        self.daily_cost_budget = daily_cost_budget
        self._clock = clock
        self._lock = threading.Lock()
        self._ip_calls: dict[str, deque[float]] = defaultdict(deque)
        self._today = DailyUsage(day=self._day())
        self.demos_enabled = True  # global kill switch
        self.disabled_projects: set[str] = set()

    def _day(self) -> str:
        return dt.datetime.fromtimestamp(self._clock(), dt.timezone.utc).strftime("%Y-%m-%d")

    def _roll(self) -> None:
        day = self._day()
        if self._today.day != day:
            self._today = DailyUsage(day=day)

    def today(self) -> DailyUsage:
        with self._lock:
            self._roll()
            return self._today

    def check(self, ip: str, project: str) -> str | None:
        """Return a human-readable reason if a call should be refused, else None."""
        with self._lock:
            self._roll()
            if not self.demos_enabled:
                return "Live demos are paused right now."
            if project in self.disabled_projects:
                return "This demo is paused right now."
            if self.daily_token_budget and self._today.tokens >= self.daily_token_budget:
                return "Today's demo budget is used up. Please come back tomorrow."
            if self.daily_cost_budget and self._today.cost_usd >= self.daily_cost_budget:
                return "Today's demo budget is used up. Please come back tomorrow."
            q = self._ip_calls[ip]
            now = self._clock()
            while q and now - q[0] > 3600:
                q.popleft()
            if self.calls_per_ip_per_hour and len(q) >= self.calls_per_ip_per_hour:
                return "You've hit the hourly limit for live demos. Please try again later."
        return None

    def record(self, ip: str, project: str, model: str, input_tokens: int, output_tokens: int) -> float:
        cost = estimate_cost(model, input_tokens, output_tokens)
        with self._lock:
            self._roll()
            self._ip_calls[ip].append(self._clock())
            t = self._today
            t.calls += 1
            t.input_tokens += input_tokens
            t.output_tokens += output_tokens
            t.cost_usd += cost
            t.by_project[project] += input_tokens + output_tokens
        return cost
