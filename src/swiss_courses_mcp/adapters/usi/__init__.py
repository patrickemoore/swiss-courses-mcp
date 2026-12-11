"""Università della Svizzera italiana: search.usi.ch, GET search returning HTML."""

from datetime import UTC, datetime

from swiss_courses_mcp.adapters.base import Adapter
from swiss_courses_mcp.adapters.usi import detail, pages
from swiss_courses_mcp.core.html import parse
from swiss_courses_mcp.core.http import HOUR
from swiss_courses_mcp.core.models import Course, Semester
from swiss_courses_mcp.core.query import SearchQuery
from swiss_courses_mcp.core.semesters import SemesterRef, current_semester

BASE = "https://search.usi.ch/en/courses"


class USIAdapter(Adapter):
    """Adapter for search.usi.ch course pages (English interface)."""

    id = "usi"
    name = "Università della Svizzera italiana"
    languages = ("it", "en")

    async def search(self, query: SearchQuery) -> list[Course]:
        """Full-text search, then keep courses of the requested semester."""
        html = await self.fetcher.text(BASE, ttl=HOUR, params={"q": query.text})
        found = pages.results(parse(html))
        kept = [c for c in found if c.semester in {None, query.semester}]
        return kept[: query.limit]

    async def get_course(self, course_id: str) -> Course:
        """Course page ``/en/courses/{id}``."""
        html = await self.fetcher.text(f"{BASE}/{course_id}", ttl=6 * HOUR)
        return detail.details(parse(html), course_id)

    async def list_semesters(self) -> list[Semester]:
        """USI publishes no semester list: this and next academic year, from the calendar."""
        year = current_semester(datetime.now(UTC).date()).start_year
        refs = [
            r
            for y in (year, year + 1)
            for r in (SemesterRef(y, "fall"), SemesterRef(y + 1, "spring"))
        ]
        return [pages.semester(r) for r in refs]

    async def health(self) -> str:
        """Probe the search page, since semesters are computed locally."""
        try:
            await self.fetcher.text(BASE, ttl=HOUR, params={"q": "a"})
        except Exception as exc:  # noqa: BLE001 - health must never raise
            return f"error: {type(exc).__name__}: {exc}"[:200]
        return "ok"
