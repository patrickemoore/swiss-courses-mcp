"""FHNW: the anonymous JSON API behind modulbeschreibungen.webapps.fhnw.ch."""

from swiss_courses_mcp.adapters.base import Adapter
from swiss_courses_mcp.adapters.fhnw import mapping, semesters
from swiss_courses_mcp.core.http import HOUR
from swiss_courses_mcp.core.models import Course, Semester
from swiss_courses_mcp.core.query import SearchQuery

API = "https://bariapi.fhnw.ch/cit_modulbeschreibungen/prod/api"


class FHNWAdapter(Adapter):
    """Adapter for the FHNW 'Modulbeschreibungen' (all nine schools)."""

    id = "fhnw"
    name = "University of Applied Sciences and Arts Northwestern Switzerland (FHNW)"
    languages = ("de", "en")

    async def search(self, query: SearchQuery) -> list[Course]:
        """Full-text search in one semester, then one batch call for the module details."""
        body = semesters.search_body(query.text, query.semester, query.limit)
        found = await self.fetcher.post_json(f"{API}/search", body, ttl=HOUR)
        ids = [hit["planSemesterModulId"] for hit in found.get("currentPageSearchResults") or []]
        if not ids:
            return []
        modules = await self.fetcher.post_json(f"{API}/PlanSemesterModul/multiple", ids, ttl=HOUR)
        return [mapping.course(module) for module in modules]

    async def get_course(self, course_id: str) -> Course:
        """One module run by its plan-semester id, e.g. '26HS_9226191'."""
        module = await self.fetcher.json(f"{API}/PlanSemesterModul/{course_id}", ttl=6 * HOUR)
        return mapping.course(module)

    async def list_semesters(self) -> list[Semester]:
        """Values of the semester facet."""
        body = {"searchText": "", "facetQuery": []}
        facets = await self.fetcher.post_json(f"{API}/search/facets", body, ttl=24 * HOUR)
        return semesters.semesters(facets)
