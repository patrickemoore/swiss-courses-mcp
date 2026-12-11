"""BFH: the public IS-Academia portal (is-a.bfh.ch), one XML cell per request."""

import asyncio

from swiss_courses_mcp.adapters.base import Adapter
from swiss_courses_mcp.adapters.bfh import detail, pages, results
from swiss_courses_mcp.core.http import HOUR
from swiss_courses_mcp.core.models import Course, Semester
from swiss_courses_mcp.core.query import SearchQuery

PORTAL = "https://is-a.bfh.ch/imoniteur_OPROAD/!PORTAL6S"
CELL = f"{PORTAL}.portalCell"
SEARCH = "5018132302"


class BFHAdapter(Adapter):
    """Adapter for the BFH 'Kursbeschreibungen nach Modul' search."""

    id = "bfh"
    name = "Bern University of Applied Sciences (BFH)"
    languages = ("de", "fr", "en")

    async def _cell(self, cell: str, ttl: float, **params: str) -> str:
        query = {"ww_k_cell": cell, "zz_c_langue": "de", **params}
        return await self.fetcher.text(CELL, ttl=ttl, params=query)

    async def search(self, query: SearchQuery) -> list[Course]:
        """Title/code search in every department (the portal requires one per request)."""
        filters = await self._cell(SEARCH, 24 * HOUR)
        periode = pages.periode(filters, query.semester)
        if periode is None:
            return []
        params = {f"ww_x_periode_{SEARCH}": periode, f"ww_x_search_{SEARCH}": query.text}
        answers = await asyncio.gather(
            *(
                self._cell(SEARCH, HOUR, **params, **{f"ww_i_departement_{SEARCH}": dept})
                for dept in pages.departments(filters)
            )
        )
        rows = [row for answer in answers for row in pages.rows(answer)]
        return results.courses(rows, query.semester)[: query.limit]

    async def get_course(self, course_id: str) -> Course:
        """Fetch a module sheet by its ``ww_n_keyFiche`` key: infos plus description sections."""
        portal = await self.fetcher.text(f"{PORTAL}.htm", ttl=HOUR)
        info = await self._cell(detail.INFO, 6 * HOUR, ww_n_keyFiche=course_id)
        refkey = detail.refkey(portal)
        sections = await self._cell(
            detail.SECTIONS, 6 * HOUR, ww_n_keyFiche=course_id, zz_n_refkey=refkey
        )
        return detail.course(course_id, info, sections)

    async def list_semesters(self) -> list[Semester]:
        """Options of the academic-year selector."""
        return pages.semesters(await self._cell(SEARCH, 24 * HOUR))
