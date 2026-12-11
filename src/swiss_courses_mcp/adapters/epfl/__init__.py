"""EPFL: a daily index of the study plans for search, the coursebook for details."""

import re

from swiss_courses_mcp.adapters.base import Adapter
from swiss_courses_mcp.adapters.epfl import coursebook, records
from swiss_courses_mcp.core.html import parse
from swiss_courses_mcp.core.http import HOUR
from swiss_courses_mcp.core.models import Course, Semester
from swiss_courses_mcp.core.query import SearchQuery
from swiss_courses_mcp.core.semesters import parse_semester

# Rebuilt daily by the `EPFL index` CI job (see docs/universities.md).
INDEX_URL = "https://github.com/patrickemoore/swiss-courses-mcp/releases/download/epfl-index/epfl-index.json"
TERMS = {"fall": "autumn", "spring": "spring"}
_SLUG = re.compile(r"^[A-Za-z0-9()._-]+$")


class EPFLAdapter(Adapter):
    """Adapter for EPFL's study plans and coursebook (edu.epfl.ch)."""

    id = "epfl"
    name = "EPFL"
    languages = ("en", "fr")
    freshness = "daily"

    async def _entries(self) -> list[dict[str, object]]:
        index = await self.fetcher.json(INDEX_URL, ttl=6 * HOUR)
        return list(index.get("courses", []))

    async def search(self, query: SearchQuery) -> list[Course]:
        """Match the query words against the index, keeping courses taught in that semester."""
        hits = [e for e in await self._entries() if records.matches(e, query.text, query.semester)]
        return [records.from_entry(e, query.semester) for e in hits[: query.limit]]

    async def get_course(self, course_id: str) -> Course:
        """Coursebook page, fetched live."""
        if not _SLUG.match(course_id):
            msg = f"Not an EPFL coursebook id: {course_id!r}"
            raise ValueError(msg)
        html = await self.fetcher.text(records.COURSEBOOK + course_id, ttl=6 * HOUR)
        return coursebook.details(parse(html), course_id)

    async def list_semesters(self) -> list[Semester]:
        """Semesters that appear in the current study plans."""
        ids = {s for e in await self._entries() for s in e.get("semesters", [])}  # type: ignore[attr-defined]
        refs = sorted((parse_semester(i) for i in ids), key=lambda r: (r.start_year, r.term))
        return [
            Semester(
                id=r.id,
                uni=self.id,
                label=r.label,
                start_year=r.start_year,
                term=r.term,
                native_code=f"{r.start_year}-{r.start_year + 1} {TERMS[r.term]}",
            )
            for r in refs
        ]
