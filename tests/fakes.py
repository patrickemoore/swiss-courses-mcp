"""Test doubles shared across the suite."""

from datetime import UTC, datetime

import httpx

from swiss_courses_mcp.adapters.base import Adapter
from swiss_courses_mcp.core.http import Fetcher
from swiss_courses_mcp.core.models import Course, Semester
from swiss_courses_mcp.core.query import SearchQuery

FIXED_TIME = datetime(2026, 12, 11, tzinfo=UTC)


def course(uni: str, native: str, title: str, **extra: object) -> Course:
    """Build a minimal course."""
    data = {
        "uni": uni,
        "id": f"{uni}:{native}",
        "native_id": native,
        "title": title,
        "url": f"https://example.org/{uni}/{native}",
        "fetched_at": FIXED_TIME,
        "source_freshness": "live",
        **extra,
    }
    return Course.model_validate(data)


class FakeAdapter(Adapter):
    """Returns canned courses; raises when ``broken`` is set."""

    languages = ("en",)

    def __init__(self, uni: str, courses: list[Course], *, broken: bool = False) -> None:
        super().__init__(Fetcher())
        self.id, self.name = uni, uni.upper()
        self.courses, self.broken = courses, broken

    async def search(self, query: SearchQuery) -> list[Course]:
        if self.broken:
            msg = "site down"
            raise RuntimeError(msg)
        return [c for c in self.courses if query.text.lower() in c.title.lower()]

    async def get_course(self, course_id: str) -> Course:
        for found in self.courses:
            if found.native_id == course_id:
                return found
        request = httpx.Request("GET", f"https://example.org/{course_id}")
        msg = "404 Not Found"
        raise httpx.HTTPStatusError(msg, request=request, response=httpx.Response(404))

    async def list_semesters(self) -> list[Semester]:
        if self.broken:
            msg = "site down"
            raise RuntimeError(msg)
        sem = Semester(
            id="2026-fall",
            uni=self.id,
            label="Fall 2026",
            start_year=2026,
            term="fall",
            native_code="X",
        )
        return [sem]
