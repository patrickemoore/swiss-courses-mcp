"""ETH Zurich through vvzapi.ch, a community API over the VVZ refreshed daily."""

import asyncio

from swiss_courses_mcp.adapters.base import Adapter
from swiss_courses_mcp.adapters.eth import mapping
from swiss_courses_mcp.core.http import HOUR
from swiss_courses_mcp.core.models import Course, Semester
from swiss_courses_mcp.core.query import SearchQuery
from swiss_courses_mcp.core.semesters import parse_semester

API = "https://vvzapi.ch/api"
MAX_LECTURERS = 6


class ETHAdapter(Adapter):
    """Adapter for ETH's course catalogue (VVZ) via vvzapi.ch."""

    id = "eth"
    name = "ETH Zurich"
    languages = ("de", "en")
    freshness = "daily"

    async def search(self, query: SearchQuery) -> list[Course]:
        """``v0/search`` with year and semester operators, keeping this semester's units."""
        ref = parse_semester(query.semester)
        text = f"{query.text} y:{ref.calendar_year} s:{'hs' if ref.term == 'fall' else 'fs'}"
        params = {"q": text, "limit": str(query.limit)}
        body = await self.fetcher.json(f"{API}/v0/search", ttl=HOUR, params=params)
        units = [u for g in body.get("results", {}).values() for u in g.get("units", [])]
        wanted = mapping.semkez(ref)
        return [mapping.unit(u) for u in units if u.get("semkez") == wanted]

    async def get_course(self, course_id: str) -> Course:
        """Fetch the unit record plus lecturer names and course parts."""
        unit = await self.fetcher.json(f"{API}/v1/unit/{course_id}/get", ttl=6 * HOUR)
        ids = await self.fetcher.json(f"{API}/v1/unit/{course_id}/lecturers", ttl=6 * HOUR)
        parts = await self.fetcher.json(f"{API}/v1/course/get/{course_id}", ttl=6 * HOUR)
        people = await asyncio.gather(
            *(
                self.fetcher.json(f"{API}/v1/lecturer/get/{i}", ttl=24 * HOUR)
                for i in ids[:MAX_LECTURERS]
            )
        )
        return mapping.unit(unit, lecturers=people, parts=parts)

    async def list_semesters(self) -> list[Semester]:
        """List the most recent semesters vvzapi knows."""
        codes = await self.fetcher.json(f"{API}/v1/misc/semesters", ttl=24 * HOUR)
        return [mapping.semester(code) for code in sorted(codes, reverse=True)[:6]]
