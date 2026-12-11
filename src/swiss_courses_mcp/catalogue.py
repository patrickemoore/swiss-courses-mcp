"""Fans a request out to the adapters and merges the answers."""

import asyncio
from collections.abc import Sequence

from swiss_courses_mcp.adapters.base import Adapter
from swiss_courses_mcp.core.filters import matches, relevance
from swiss_courses_mcp.core.models import Course
from swiss_courses_mcp.core.query import AdapterError, SearchQuery, SearchResult

ADAPTER_TIMEOUT = 25.0


class UnknownUniversityError(ValueError):
    """Raised for a university id no adapter serves."""


class Catalogue:
    """The registry of adapters plus cross-university search."""

    def __init__(self, adapters: Sequence[Adapter]) -> None:
        """Register adapters by id."""
        self.adapters = {a.id: a for a in adapters}

    def get(self, uni: str) -> Adapter:
        """Look up one adapter by id (case-insensitive)."""
        adapter = self.adapters.get(uni.strip().lower())
        if adapter is None:
            known = ", ".join(sorted(self.adapters))
            msg = f"Unknown university {uni!r}; known: {known}"
            raise UnknownUniversityError(msg)
        return adapter

    async def search(self, query: SearchQuery, unis: Sequence[str] | None) -> SearchResult:
        """Query the selected adapters in parallel and merge their results."""
        selected = [self.get(u) for u in unis] if unis else list(self.adapters.values())
        selected = [a for a in selected if a.capabilities.search]
        outcomes = await asyncio.gather(*(self._one(a, query) for a in selected))
        courses = [c for found, _ in outcomes for c in found if matches(c, query)]
        errors = [err for _, err in outcomes if err is not None]
        courses.sort(key=lambda c: relevance(c, query.text), reverse=True)
        return SearchResult(
            query=query, total=len(courses), courses=courses[: query.limit], errors=errors
        )

    @staticmethod
    async def _one(
        adapter: Adapter, query: SearchQuery
    ) -> tuple[list[Course], AdapterError | None]:
        try:
            async with asyncio.timeout(ADAPTER_TIMEOUT):
                return await adapter.search(query), None
        except Exception as exc:  # noqa: BLE001 - one broken site must not fail the call
            return [], AdapterError(uni=adapter.id, error=f"{type(exc).__name__}: {exc}"[:300])
