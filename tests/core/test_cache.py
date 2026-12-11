import pytest

from swiss_courses_mcp.core import cache as cache_module
from swiss_courses_mcp.core.cache import TTLCache


def test_values_expire() -> None:
    now = [0.0]
    cache = TTLCache(clock=lambda: now[0])
    cache.set("k", "v", ttl=10)
    assert cache.get("k") == "v"
    now[0] = 11
    assert cache.get("k") is None
    assert cache.get("missing") is None


def test_oldest_entry_is_evicted_when_full(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(cache_module, "MAX_ENTRIES", 2)
    cache = TTLCache()
    for key in ("a", "b", "c"):
        cache.set(key, key, ttl=60)
    assert cache.get("a") is None
    assert cache.get("c") == "c"
