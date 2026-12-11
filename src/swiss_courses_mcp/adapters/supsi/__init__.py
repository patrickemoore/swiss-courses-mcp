"""SUPSI: module cards of every bachelor and master programme page, indexed daily."""

import asyncio
import time
from datetime import UTC, datetime

from swiss_courses_mcp.adapters.base import Adapter
from swiss_courses_mcp.adapters.supsi import detail, listing
from swiss_courses_mcp.adapters.supsi.listing import BASE, Entry, fold
from swiss_courses_mcp.core.html import parse
from swiss_courses_mcp.core.http import HOUR, MINUTE, Fetcher
from swiss_courses_mcp.core.models import Course, Semester
from swiss_courses_mcp.core.query import SearchQuery
from swiss_courses_mcp.core.semesters import SemesterRef, current_semester, parse_semester

__all__ = ["BASE", "SUPSIAdapter"]
DAY = 24 * HOUR


class SUPSIAdapter(Adapter):
    """Adapter for the module pages on www.supsi.ch (no catalogue search exists)."""

    id = "supsi"
    name = "SUPSI"
    languages = ("it", "en", "de")
    freshness = "daily"

    def __init__(self, fetcher: Fetcher) -> None:
        """Bind the fetcher; the module index is built on first search."""
        super().__init__(fetcher)
        self._lock = asyncio.Lock()
        self._index: tuple[float, list[Entry]] = (0.0, [])

    async def _entries(self) -> list[Entry]:
        async with self._lock:
            if self._index[0] < time.monotonic():
                self._index = (time.monotonic() + DAY, await self._build())
            return self._index[1]

    async def _build(self) -> list[Entry]:
        lists = [await self.fetcher.text(f"{BASE}/{k}", ttl=DAY) for k in ("bachelor", "master")]
        urls = listing.programme_urls([parse(html) for html in lists])
        pages = await asyncio.gather(
            *(self.fetcher.text(u, ttl=MINUTE) for u in urls), return_exceptions=True
        )
        found = [
            listing.cards(parse(p), u)
            for u, p in zip(urls, pages, strict=True)
            if isinstance(p, str)
        ]
        return listing.merge([e for group in found for e in group])

    async def search(self, query: SearchQuery) -> list[Course]:
        """Modules whose title holds every word, taught in the requested term."""
        words, term = fold(query.text).split(), parse_semester(query.semester).term
        hits = [
            e.course.model_copy(update={"semester": query.semester})
            for e in await self._entries()
            if term in e.terms and all(w in fold(e.course.title) for w in words)
        ]
        return hits[: query.limit]

    async def get_course(self, course_id: str) -> Course:
        """Fetch the module page ``/w/{slug}``."""
        html = await self.fetcher.text(listing.module_url(course_id), ttl=6 * HOUR)
        return detail.details(parse(html), course_id)

    async def list_semesters(self) -> list[Semester]:
        """Modules repeat yearly: this and next academic year, from the calendar."""
        year = current_semester(datetime.now(UTC).date()).start_year
        refs = [
            r
            for y in (year, year + 1)
            for r in (SemesterRef(y, "fall"), SemesterRef(y + 1, "spring"))
        ]
        return [
            Semester(
                id=r.id,
                uni="supsi",
                label=r.label,
                start_year=r.start_year,
                term=r.term,
                native_code=r.id,
            )
            for r in refs
        ]

    async def health(self) -> str:
        """Probe the bachelor overview, since semesters are computed locally."""
        try:
            await self.fetcher.text(f"{BASE}/bachelor", ttl=DAY)
        except Exception as exc:  # noqa: BLE001 - health must never raise
            return f"error: {type(exc).__name__}: {exc}"[:200]
        return "ok"
