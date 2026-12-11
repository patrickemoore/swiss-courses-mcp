"""University of Neuchâtel: the study plans behind www10.unine.ch/descriptifs."""

from swiss_courses_mcp.adapters.base import Adapter
from swiss_courses_mcp.adapters.unine.index import CourseIndex, plan_list
from swiss_courses_mcp.core.http import Fetcher
from swiss_courses_mcp.core.models import Course, Semester
from swiss_courses_mcp.core.query import SearchQuery
from swiss_courses_mcp.core.semesters import SemesterRef

SEARCH_WAIT = 20.0


class UnineAdapter(Adapter):
    """Adapter for Neuchâtel's published study plans (searched through a daily index)."""

    id = "unine"
    name = "University of Neuchâtel"
    languages = ("fr", "en")
    freshness = "daily"

    def __init__(self, fetcher: Fetcher) -> None:
        """Bind the fetcher and an empty index."""
        super().__init__(fetcher)
        self.index = CourseIndex(fetcher)

    async def search(self, query: SearchQuery) -> list[Course]:
        """Match title and code words in the index, for the requested semester."""
        found = await self.index.search(query.text, wait=SEARCH_WAIT)
        return [c for c in found if c.semester in {None, query.semester}][: query.limit]

    async def get_course(self, course_id: str) -> Course:
        """One course from the index; its description is the linked PDF."""
        course = (await self.index.courses()).get(course_id.upper())
        if course is None:
            msg = f"No Neuchâtel course with code {course_id!r} in this year's study plans"
            raise KeyError(msg)
        return course

    async def list_semesters(self) -> list[Semester]:
        """Return both semesters of each academic year the plans describe."""
        starts = sorted({int(folder[5:9]) for folder, _ in await plan_list(self.fetcher)})
        refs = [r for y in starts for r in (SemesterRef(y, "fall"), SemesterRef(y + 1, "spring"))]
        return [
            Semester(
                id=r.id,
                uni=self.id,
                label=r.label,
                term=r.term,
                start_year=r.start_year,
                native_code=f"{r.start_year}-{r.start_year + 1}",
            )
            for r in refs
        ]
