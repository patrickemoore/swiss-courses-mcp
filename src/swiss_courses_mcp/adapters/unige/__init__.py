"""University of Geneva: the pgc.unige.ch REST API (anonymous JSON)."""

from swiss_courses_mcp.adapters.base import Adapter, now
from swiss_courses_mcp.adapters.unige import mapping
from swiss_courses_mcp.core.http import HOUR
from swiss_courses_mcp.core.models import Course, Semester
from swiss_courses_mcp.core.query import SearchQuery
from swiss_courses_mcp.core.semesters import parse_semester

API = "https://pgc.unige.ch/main/api"


class UNIGEAdapter(Adapter):
    """Adapter for the UNIGE 'Programme des cours'."""

    id = "unige"
    name = "University of Geneva"
    languages = ("fr", "en")

    async def search(self, query: SearchQuery) -> list[Course]:
        """``teachings/find?searchTerm=``, then keep teachings given in the semester."""
        ref = parse_semester(query.semester)
        params = {
            "searchTerm": query.text,
            "academicalYear": str(ref.start_year),
            "page": "0",
            "size": str(query.limit),
        }
        body = await self.fetcher.json(f"{API}/teachings/find", ttl=HOUR, params=params)
        rows = [r for r in body.get("_data", []) if mapping.given_in(r, ref.term)]
        return [mapping.teaching(r, query.semester, now()) for r in rows]

    async def get_course(self, course_id: str) -> Course:
        """``teachings/{resId}``, e.g. '2026-223O341'; the semester is inferred."""
        row = await self.fetcher.json(f"{API}/teachings/{course_id}", ttl=6 * HOUR)
        return mapping.teaching(row, mapping.semester_of(row), now(), detailed=True)

    async def list_semesters(self) -> list[Semester]:
        """Two semesters per academic year listed by ``academical-years``."""
        body = await self.fetcher.json(
            f"{API}/academical-years", ttl=24 * HOUR, params={"size": "1000"}
        )
        years = sorted({int(r["resId"]) for r in body.get("_data", [])}, reverse=True)
        return [s for year in years[:3] for s in mapping.semesters(year)]
