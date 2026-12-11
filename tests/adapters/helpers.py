"""Fixture loading and a fetcher that never sleeps."""

import json
from pathlib import Path
from typing import Any

from swiss_courses_mcp.core.http import Fetcher
from swiss_courses_mcp.core.query import SearchQuery
from swiss_courses_mcp.core.ratelimit import HostRateLimiter

FIXTURES = Path(__file__).parent.parent / "fixtures"


def fixture(name: str) -> Any:
    """Parsed JSON fixture, e.g. ``fixture('uzh/smsearch.json')``."""
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def text_fixture(name: str) -> str:
    """Raw text fixture (HTML)."""
    return (FIXTURES / name).read_text(encoding="utf-8")


async def _no_sleep(_: float) -> None:
    return None


def fetcher() -> Fetcher:
    """Fetcher with rate limiting disabled."""
    return Fetcher(limiter=HostRateLimiter(sleep=_no_sleep))


def query(text: str = "machine learning", semester: str = "2026-fall", **kw: object) -> SearchQuery:
    """A search query with defaults."""
    return SearchQuery.model_validate({"text": text, "semester": semester, **kw})
