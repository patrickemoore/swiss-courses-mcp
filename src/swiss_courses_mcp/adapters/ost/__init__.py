"""OST Eastern Switzerland UAS: the static studien.ost.ch module pages and their JSON."""

import re

from swiss_courses_mcp.adapters.base import Adapter, now
from swiss_courses_mcp.adapters.ost import index, mapping
from swiss_courses_mcp.adapters.ost.mapping import BASE
from swiss_courses_mcp.core.http import HOUR
from swiss_courses_mcp.core.models import Course, Semester
from swiss_courses_mcp.core.query import SearchQuery
from swiss_courses_mcp.core.semesters import parse_semester

_NATIVE_ID = re.compile(r"^\d+_[A-Za-z0-9_.-]+$")


class OSTAdapter(Adapter):
    """Adapter for studien.ost.ch (successor of studien.hsr.ch)."""

    id = "ost"
    name = "OST Eastern Switzerland University of Applied Sciences"
    languages = ("de", "en")
    freshness = "daily"

    async def _rows(self) -> list[index.Row]:
        html = await self.fetcher.text(f"{BASE}/", ttl=24 * HOUR)
        return index.rows(html)

    async def search(self, query: SearchQuery) -> list[Course]:
        """Match title and code in the cached overview, keeping modules run in the semester."""
        ref, words = parse_semester(query.semester), query.text.lower().split()
        rows = [r for r in await self._rows() if index.matches(r, words)]
        hits = [r for r in rows if ref in index.semesters(r.period)]
        return [mapping.stub(r, ref.id, now()) for r in hits[: query.limit]]

    async def get_course(self, course_id: str) -> Course:
        """``allModules/<id>_<code>.json``, e.g. '37247_M_MsTe'."""
        if not _NATIVE_ID.match(course_id):
            msg = f"OST module ids look like '37247_M_MsTe', not {course_id!r}"
            raise ValueError(msg)
        body = await self.fetcher.json(f"{BASE}/allModules/{course_id}.json", ttl=6 * HOUR)
        return mapping.module(body, now())

    async def list_semesters(self) -> list[Semester]:
        """Return the four newest semesters any listed module runs in."""
        refs = {s for r in await self._rows() for s in index.semesters(r.period)}
        newest = sorted(refs, key=lambda r: (r.calendar_year, r.term == "fall"), reverse=True)
        return [
            Semester(
                id=r.id,
                uni="ost",
                label=r.label,
                start_year=r.start_year,
                term=r.term,
                native_code=index.native_code(r),
            )
            for r in newest[:4]
        ]
