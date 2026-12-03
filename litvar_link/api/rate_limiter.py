"""Token-bucket rate limiter for LitVar2 API requests."""

from __future__ import annotations

import asyncio
import time


class TokenBucketRateLimiter:
    """Token bucket rate limiter for API requests."""

    # Constants for rate calculation
    _RATE_WINDOW_SECONDS = 10.0
    _MIN_REQUESTS_FOR_RATE = 2

    def __init__(self, rate: float, burst: int = 1) -> None:
        """Initialize rate limiter.

        Args:
            rate: Requests per second
            burst: Maximum burst size
        """
        self.rate = rate
        self.burst = float(burst)
        self.tokens = float(burst)
        self.last_update = time.monotonic()
        self._lock = asyncio.Lock()
        self.request_times: list[float] = []

    async def acquire(self) -> float:
        """Acquire a token using O(1) FIFO slot reservation.

        The token slot is reserved atomically inside the lock and any required
        sleep happens once outside the lock. The return value is the wait time
        spent inside this call (0.0 if no wait was required). Callers MUST NOT
        sleep again on the returned value.
        """
        async with self._lock:
            now = time.monotonic()
            elapsed = max(0.0, now - self.last_update)
            self.tokens = min(float(self.burst), self.tokens + elapsed * self.rate)
            self.last_update = now
            self.tokens -= 1.0
            wait_time = max(0.0, -self.tokens / self.rate) if self.tokens < 0 else 0.0

            scheduled_at = now + wait_time
            self.request_times.append(scheduled_at)
            self.request_times = [
                t for t in self.request_times if scheduled_at - t <= self._RATE_WINDOW_SECONDS
            ]

        if wait_time > 0:
            await asyncio.sleep(wait_time)
        return wait_time

    @property
    def current_tokens(self) -> float:
        """Get current number of available tokens without updating state."""
        now = time.monotonic()
        elapsed = max(0.0, now - self.last_update)
        return max(0.0, min(self.burst, self.tokens + elapsed * self.rate))

    def current_rate(self) -> float:
        """Get current rate based on recent request times.

        Returns:
            Current estimated rate in requests per second
        """
        now = time.monotonic()
        # Clean up old request times
        recent_requests = [t for t in self.request_times if now - t <= self._RATE_WINDOW_SECONDS]

        if len(recent_requests) < self._MIN_REQUESTS_FOR_RATE:
            return 0.0

        # Calculate rate based on requests over time window
        time_window = now - recent_requests[0]
        if time_window <= 0:
            return 0.0

        return len(recent_requests) / time_window
