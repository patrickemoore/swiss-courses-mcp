"""UniDistance Suisse (FernUni Schweiz): module lists on the public syllabus pages."""

import asyncio
from datetime import UTC, datetime

from swiss_courses_mcp.adapters.base import Adapter, Capabilities
from swiss_courses_mcp.adapters.unidistance import index, pages
from swiss_courses_mcp.adapters.unidistance.programmes import PROGRAMMES, Programme
from swiss_courses_mcp.core.html import parse
from swiss_courses_mcp.core.http import HOUR
from swiss_courses_mcp.core.models import Course, Semester
from swiss_courses_mcp.core.models import Programme as ProgrammeNode
from swiss_courses_mcp.core.query import SearchQuery
from swiss_courses_mcp.core.semesters import SemesterRef, current_semester, parse_semester

__all__ = ["PROGRAMMES", "UniDistanceAdapter", "index"]


class UniDistanceAdapter(Adapter):
    """Adapter for the 'Studieninhalte' pages of fernuni.ch (German edition of unidistance.ch)."""

    id = "unidistance"
    name = "UniDistance Suisse"
    languages = ("de", "fr", "en")
    freshness = "daily"
    capabilities = Capabilities(list_programmes=True)

    async def _page(self, programme: Programme) -> list[Course]:
        html = await self.fetcher.text(programme.url, ttl=24 * HOUR)
        return pages.modules(parse(html), programme)

    async def _modules(self) -> list[Course]:
        found = await asyncio.gather(*(self._page(p) for p in PROGRAMMES))
        unique = {c.native_id: c for page in found for c in page}
        return list(unique.values())

    async def search(self, query: SearchQuery) -> list[Course]:
        """Modules matching every query word and offered in the semester's term."""
        term = parse_semester(query.semester).term
        hits = [
            c.model_copy(update={"semester": query.semester})
            for c in await self._modules()
            if index.offered_in(c, term) and index.matches(c, query.text)
        ]
        hits.sort(key=lambda c: index.rank(c, query.text))
        return hits[: query.limit]

    async def get_course(self, course_id: str) -> Course:
        """Return a module by its numeric id (the ``module-<id>`` anchor on the syllabus page)."""
        for course in await self._modules():
            if course.native_id == course_id:
                return course
        msg = f"UniDistance module {course_id!r} not found"
        raise LookupError(msg)

    async def list_semesters(self) -> list[Semester]:
        """Modules are not tied to a semester: this and next academic year, from the calendar."""
        year = current_semester(datetime.now(UTC).date()).start_year
        refs = [
            r
            for y in (year, year + 1)
            for r in (SemesterRef(y, "fall"), SemesterRef(y + 1, "spring"))
        ]
        return [index.semester(r) for r in refs]

    async def list_programmes(self, semester: str) -> list[ProgrammeNode]:  # noqa: ARG002
        """List the bachelor and master programmes whose modules are covered."""
        return [ProgrammeNode(uni=self.id, id=p.path, title=p.title) for p in PROGRAMMES]

    async def health(self) -> str:
        """Probe one syllabus page, since semesters are computed locally."""
        try:
            await self._page(PROGRAMMES[0])
        except Exception as exc:  # noqa: BLE001 - health must never raise
            return f"error: {type(exc).__name__}: {exc}"[:200]
        return "ok"
