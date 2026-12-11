"""University of Lucerne: the portal.unilu.ch Vorlesungsverzeichnis (plain GET pages)."""

from swiss_courses_mcp.adapters.base import Adapter
from swiss_courses_mcp.adapters.unilu import detail, pages
from swiss_courses_mcp.core.html import parse
from swiss_courses_mcp.core.http import HOUR
from swiss_courses_mcp.core.models import Course, Semester
from swiss_courses_mcp.core.query import SearchQuery

BASE = "https://portal.unilu.ch"


class UniluAdapter(Adapter):
    """Adapter for portal.unilu.ch (the WebForms portal also answers bookmarkable GETs)."""

    id = "unilu"
    name = "University of Lucerne"
    languages = ("de", "en")

    async def search(self, query: SearchQuery) -> list[Course]:
        """Title search within one semester; the portal ignores semesters it doesn't offer."""
        codes = {s.id: s.native_code for s in await self.list_semesters()}
        if query.semester not in codes:
            return []
        params = {"Titel": query.text, "Semester": codes[query.semester]}
        html = await self.fetcher.text(f"{BASE}/search", ttl=HOUR, params=params)
        return pages.results(parse(html))[: query.limit]

    async def get_course(self, course_id: str) -> Course:
        """Detail page ``details?code={id}``, e.g. HS261041."""
        html = await self.fetcher.text(f"{BASE}/details", ttl=6 * HOUR, params={"code": course_id})
        return detail.details(parse(html), course_id)

    async def list_semesters(self) -> list[Semester]:
        """Options of the portal's semester selector (the bare detail page is the lightest)."""
        html = await self.fetcher.text(f"{BASE}/details", ttl=24 * HOUR)
        return pages.semesters(parse(html))
