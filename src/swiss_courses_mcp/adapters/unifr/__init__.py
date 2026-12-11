"""University of Fribourg: the unifr.ch timetable (HTML fragments from connector.php)."""

from swiss_courses_mcp.adapters.base import Adapter
from swiss_courses_mcp.adapters.unifr import detail, pages
from swiss_courses_mcp.core.html import parse
from swiss_courses_mcp.core.http import HOUR
from swiss_courses_mcp.core.models import Course, Semester
from swiss_courses_mcp.core.query import SearchQuery

BASE = "https://www.unifr.ch/timetable"
CONNECTOR = f"{BASE}/assets/components/timetable/connector.php?action=getlist"


class UnifrAdapter(Adapter):
    """Adapter for www.unifr.ch/timetable."""

    id = "unifr"
    name = "University of Fribourg"
    languages = ("fr", "de", "en")

    async def search(self, query: SearchQuery) -> list[Course]:
        """POST the timetable search form for one semester (first page, 12 hits)."""
        form = {"texte": query.text, "page": "1"}
        codes = {s.id: s.native_code for s in await self.list_semesters()}
        if query.semester in codes:
            form["semestres"] = codes[query.semester]
        html = await self.fetcher.text(CONNECTOR, ttl=HOUR, data=form)
        found = pages.results(parse(html))
        return [c for c in found if c.semester in {None, query.semester}][: query.limit]

    async def get_course(self, course_id: str) -> Course:
        """Course page ``course.html?show={id}``."""
        html = await self.fetcher.text(
            f"{BASE}/en/course.html", ttl=6 * HOUR, params={"show": course_id}
        )
        return detail.details(parse(html), course_id)

    async def list_semesters(self) -> list[Semester]:
        """Options of the timetable's semester selector."""
        html = await self.fetcher.text(f"{BASE}/en/", ttl=24 * HOUR)
        return pages.semesters(parse(html))
