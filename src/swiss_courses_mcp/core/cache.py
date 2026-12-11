"""A small in-memory TTL cache."""

import time
from collections.abc import Callable
from typing import Any

MAX_ENTRIES = 2048


class TTLCache:
    """Maps keys to values that expire after a per-entry time to live."""

    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        """Create an empty cache; ``clock`` is injectable for tests."""
        self._clock = clock
        self._data: dict[str, tuple[float, Any]] = {}

    def get(self, key: str) -> Any | None:  # noqa: ANN401 - values are opaque
        """Return the cached value, or None when missing or expired."""
        entry = self._data.get(key)
        if entry is None:
            return None
        expires, value = entry
        if expires < self._clock():
            del self._data[key]
            return None
        return value

    def set(self, key: str, value: Any, ttl: float) -> None:  # noqa: ANN401
        """Store ``value`` for ``ttl`` seconds, evicting the oldest entry when full."""
        if len(self._data) >= MAX_ENTRIES:
            del self._data[next(iter(self._data))]
        self._data[key] = (self._clock() + ttl, value)
