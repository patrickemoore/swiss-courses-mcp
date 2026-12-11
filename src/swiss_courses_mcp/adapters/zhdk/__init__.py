"""Zurich University of the Arts: the public Vorlesungsverzeichnis on intern.zhdk.ch (HTML)."""

import httpx

from swiss_courses_mcp.adapters.base import Adapter
from swiss_courses_mcp.adapters.zhdk import detail, pages
from swiss_courses_mcp.core.html import parse
from swiss_courses_mcp.core.http import HOUR
from swiss_courses_mcp.core.models import Course, Semester
from swiss_courses_mcp.core.query import SearchQuery

FORBIDDEN = 403


class ZHdKAdapter(Adapter):
    """Adapter for intern.zhdk.ch/?vorlesungsverzeichnis."""

    id = "zhdk"
    name = "Zurich University of the Arts"
    languages = ("de", "en")

    async def search(self, query: SearchQuery) -> list[Course]:
        """Full-text search within one semester (results come alphabetically)."""
        semester = pages.normalise(query.semester)
        code = await self._semester_code(semester)
        url = pages.url(semester_id=code, search=query.text)
        try:
            html = await self.fetcher.text(url, ttl=HOUR)
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code != FORBIDDEN:
                raise
            msg = f"ZHdK has not published {query.semester} publicly yet (login required)"
            raise ValueError(msg) from exc
        return pages.results(parse(html), semester)[: query.limit]

    async def get_course(self, course_id: str) -> Course:
        """Course page by ``course_id``, plus its dated sessions."""
        html = await self.fetcher.text(pages.url(course_id=course_id), ttl=6 * HOUR)
        tree = parse(html)
        semester = pages.selected(tree)
        params = {"semester_id": semester.native_code} if semester else {}
        params |= {"course_id": course_id, "ajax_tab[coursetabs]": "lessons"}
        lessons = await self.fetcher.json(pages.url(**params), ttl=6 * HOUR)
        course = detail.details(tree, course_id, semester.id if semester else None)
        course.schedule = detail.sessions(parse(str(lessons.get("content", "")))) or None
        return course

    async def list_semesters(self) -> list[Semester]:
        """Options of the semester selector (the newest may still need a login)."""
        html = await self.fetcher.text(pages.url(), ttl=24 * HOUR)
        return pages.semesters(parse(html))

    async def _semester_code(self, semester: str) -> str:
        for option in await self.list_semesters():
            if option.id == semester:
                return option.native_code
        msg = f"ZHdK lists no semester {semester!r}"
        raise ValueError(msg)
