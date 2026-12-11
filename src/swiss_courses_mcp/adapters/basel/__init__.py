"""University of Basel: stateless GET search returning an HTML table, JSON programme tree."""

from swiss_courses_mcp.adapters.base import Adapter, Capabilities
from swiss_courses_mcp.adapters.basel import pages
from swiss_courses_mcp.core.html import parse
from swiss_courses_mcp.core.http import HOUR
from swiss_courses_mcp.core.models import Course, Programme, Semester
from swiss_courses_mcp.core.query import SearchQuery

BASE = "https://vorlesungsverzeichnis.unibas.ch"
DIRECTORY = f"{BASE}/en/course-directory"


class BaselAdapter(Adapter):
    """Adapter for vorlesungsverzeichnis.unibas.ch."""

    id = "unibas"
    name = "University of Basel"
    languages = ("de", "en")
    capabilities = Capabilities(list_programmes=True)

    async def search(self, query: SearchQuery) -> list[Course]:
        """Keyword search within one semester."""
        params = {"search": "1", "periode": pages.periode(query.semester), "keyword": query.text}
        html = await self.fetcher.text(DIRECTORY, ttl=HOUR, params=params)
        return pages.results(parse(html), query.semester)[: query.limit]

    async def get_course(self, course_id: str) -> Course:
        """Course page by its internal id (the ``id`` URL parameter)."""
        html = await self.fetcher.text(DIRECTORY, ttl=6 * HOUR, params={"id": course_id})
        return pages.details(parse(html), course_id)

    async def list_semesters(self) -> list[Semester]:
        """Options of the semester selector."""
        html = await self.fetcher.text(DIRECTORY, ttl=24 * HOUR)
        return pages.semesters(parse(html))

    async def list_programmes(self, semester: str) -> list[Programme]:
        """Top two levels of the published programme tree."""
        url = f"{BASE}/tree/tree_{pages.periode(semester)}_en.json"
        tree = await self.fetcher.json(url, ttl=24 * HOUR)
        nodes = tree if isinstance(tree, list) else [tree]
        return [pages.programme(node, depth=2) for node in nodes]
