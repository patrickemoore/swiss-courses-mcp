"""University of Zurich: SAP SLcM catalogue, anonymous OData V4 (search) and V2 (details)."""

from swiss_courses_mcp.adapters.base import Adapter
from swiss_courses_mcp.adapters.uzh import api
from swiss_courses_mcp.core.models import Course, Semester
from swiss_courses_mcp.core.query import SearchQuery


class UZHAdapter(Adapter):
    """Adapter for courses.uzh.ch (studentservices.uzh.ch)."""

    id = "uzh"
    name = "University of Zurich"
    languages = ("de", "en")

    async def search(self, query: SearchQuery) -> list[Course]:
        """Search study modules through the OData V4 ``SMSearch`` entity."""
        return await api.search(self.fetcher, query)

    async def get_course(self, course_id: str) -> Course:
        """Fetch a module's details; ``course_id`` is '<semester>:<module id>'."""
        semester, _, module = course_id.rpartition(":")
        return await api.details(self.fetcher, semester, module)

    async def list_semesters(self) -> list[Semester]:
        """Read ``SemesterSet``."""
        return await api.semesters(self.fetcher)
