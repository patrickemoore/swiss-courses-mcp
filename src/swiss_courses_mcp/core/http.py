"""Polite HTTP: honest User-Agent, per-host rate limit, response cache."""

import json
import os
from typing import Any
from urllib.parse import urlsplit

import httpx

from swiss_courses_mcp import __version__
from swiss_courses_mcp.core.cache import TTLCache
from swiss_courses_mcp.core.ratelimit import HostRateLimiter

DEFAULT_CONTACT = "https://github.com/patrickemoore/swiss-courses-mcp/issues"
MINUTE = 60.0
HOUR = 60 * MINUTE


def user_agent() -> str:
    """User-Agent naming the project and a contact (override: SWISS_COURSES_CONTACT)."""
    contact = os.environ.get("SWISS_COURSES_CONTACT", DEFAULT_CONTACT)
    return f"swiss-courses-mcp/{__version__} (+{contact})"


class Fetcher:
    """Shared HTTP client used by every adapter."""

    def __init__(
        self,
        client: httpx.AsyncClient | None = None,
        limiter: HostRateLimiter | None = None,
        cache: TTLCache | None = None,
    ) -> None:
        """Wrap ``client``; defaults suit production."""
        self._client = client or httpx.AsyncClient(
            timeout=20.0, follow_redirects=True, headers={"User-Agent": user_agent()}
        )
        self._limiter = limiter or HostRateLimiter()
        self._cache = cache or TTLCache()

    async def text(
        self,
        url: str,
        *,
        ttl: float,
        params: dict[str, str] | None = None,
        data: dict[str, str] | None = None,
        headers: dict[str, str] | None = None,
    ) -> str:
        """GET (or POST when ``data`` is given) and return the body, cached for ``ttl``."""
        key = json.dumps([url, params, data], sort_keys=True)
        cached = self._cache.get(key)
        if isinstance(cached, str):
            return cached
        response = await self._send(url, params, data, headers)
        self._cache.set(key, response.text, ttl)
        return response.text

    async def _send(
        self,
        url: str,
        params: dict[str, str] | None,
        data: dict[str, str] | None,
        headers: dict[str, str] | None,
    ) -> httpx.Response:
        await self._limiter.wait(urlsplit(url).netloc)
        method = "POST" if data is not None else "GET"
        response = await self._client.request(
            method, url, params=params, data=data, headers=headers
        )
        return response.raise_for_status()

    async def json(self, url: str, *, ttl: float, params: dict[str, str] | None = None) -> Any:  # noqa: ANN401 - JSON is untyped until an adapter maps it
        """GET a JSON document, cached for ``ttl``."""
        body = await self.text(url, ttl=ttl, params=params, headers={"Accept": "application/json"})
        return json.loads(body)

    async def post_json(self, url: str, body: Any, *, ttl: float) -> Any:  # noqa: ANN401 - JSON is untyped
        """POST ``body`` as JSON and parse the JSON answer, cached for ``ttl``."""
        key = json.dumps([url, body], sort_keys=True)
        cached = self._cache.get(key)
        if cached is not None:
            return cached
        await self._limiter.wait(urlsplit(url).netloc)
        response = await self._client.post(url, json=body, headers={"Accept": "application/json"})
        parsed = response.raise_for_status().json()
        self._cache.set(key, parsed, ttl)
        return parsed

    async def aclose(self) -> None:
        """Close the underlying connection pool."""
        await self._client.aclose()
