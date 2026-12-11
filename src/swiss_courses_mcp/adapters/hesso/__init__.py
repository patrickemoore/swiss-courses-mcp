"""HES-SO: the module lists of the joint HES-SO Master programmes on hes-so.ch (HTML).

HES-SO has no shared, searchable course catalogue: each school publishes its own PDFs. The
HES-SO-wide module lists of the MSE and MLS masters are small and paginated, so the adapter
walks their pages once a day and searches the cards locally.
"""

from datetime import UTC, datetime

from swiss_courses_mcp.adapters.base import Adapter, now
from swiss_courses_mcp.adapters.hesso import mapping, pages
from swiss_courses_mcp.core.html import parse
from swiss_courses_mcp.core.http import HOUR
from swiss_courses_mcp.core.models import Course, Semester
from swiss_courses_mcp.core.query import SearchQuery
from swiss_courses_mcp.core.semesters import SemesterRef, current_semester, parse_semester

MAX_PAGES = 30


class HESSOAdapter(Adapter):
    """Adapter for the HES-SO Master module lists (MSE, MLS)."""

    id = "hesso"
    name = "HES-SO University of Applied Sciences and Arts Western Switzerland"
    languages = ("fr", "en", "de")
    freshness = "daily"

    async def _modules(self, key: str) -> list[pages.Module]:
        """Every card of one programme, following the pagination links (cached 24 h)."""
        pending, seen, found = [mapping.programme_url(key)], set[str](), {}
        while pending and len(seen) < MAX_PAGES:
            url = pending.pop(0)
            seen.add(url)
            tree = parse(await self.fetcher.text(url, ttl=24 * HOUR))
            found.update({m.code: m for m in pages.modules(tree, key)})
            pending += [u for u in pages.page_links(tree) if u not in seen and u not in pending]
        return list(found.values())

    async def search(self, query: SearchQuery) -> list[Course]:
        """Cards whose text contains every query word, given in the semester's term."""
        term, words = parse_semester(query.semester).term, query.text.lower().split()
        hits = [
            mapping.course(m, query.semester, now())
            for key in mapping.PATHS
            for m in await self._modules(key)
            if mapping.matches(m, words) and term in (mapping.terms(m) or {term})
        ]
        return hits[: query.limit]

    async def get_course(self, course_id: str) -> Course:
        """Card by '<programme>-<code>', e.g. 'mse-FTP_Alg' or 'mls-S01'."""
        key, _, code = course_id.partition("-")
        if key in mapping.PATHS:
            for module in await self._modules(key):
                if module.code == code:
                    return mapping.course(module, None, now())
        msg = f"No HES-SO Master module {course_id!r}"
        raise LookupError(msg)

    async def list_semesters(self) -> list[Semester]:
        """No semester list is published: this and next academic year, from the calendar."""
        year = current_semester(datetime.now(UTC).date()).start_year
        refs = [
            r
            for y in (year, year + 1)
            for r in (SemesterRef(y, "fall"), SemesterRef(y + 1, "spring"))
        ]
        return [
            Semester(
                id=r.id,
                uni="hesso",
                label=r.label,
                start_year=r.start_year,
                term=r.term,
                native_code=r.id,
            )
            for r in refs
        ]

    async def health(self) -> str:
        """Probe the MSE module list, since semesters are computed locally."""
        try:
            await self.fetcher.text(mapping.programme_url("mse"), ttl=HOUR)
        except Exception as exc:  # noqa: BLE001 - health must never raise
            return f"error: {type(exc).__name__}: {exc}"[:200]
        return "ok"
