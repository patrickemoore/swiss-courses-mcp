"""Per-host politeness: at most one request per interval to each host."""

import asyncio
import time
from collections.abc import Awaitable, Callable


class HostRateLimiter:
    """Serialises requests per host and spaces them by ``interval`` seconds."""

    def __init__(
        self,
        interval: float = 1.0,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
    ) -> None:
        """Create a limiter; ``clock`` and ``sleep`` are injectable for tests."""
        self._interval = interval
        self._clock = clock
        self._sleep = sleep
        self._locks: dict[str, asyncio.Lock] = {}
        self._last: dict[str, float] = {}

    async def wait(self, host: str) -> None:
        """Block until a request to ``host`` is allowed, then record it."""
        lock = self._locks.setdefault(host, asyncio.Lock())
        async with lock:
            last = self._last.get(host)
            if last is not None:
                delay = last + self._interval - self._clock()
                if delay > 0:
                    await self._sleep(delay)
            self._last[host] = self._clock()
