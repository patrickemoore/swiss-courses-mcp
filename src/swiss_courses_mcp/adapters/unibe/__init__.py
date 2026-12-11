"""University of Bern: the public KSL catalogue (Apache Wicket, session-bound Ajax search)."""

import re

from swiss_courses_mcp.adapters.base import Adapter
from swiss_courses_mcp.adapters.unibe import detail, pages
from swiss_courses_mcp.core.html import parse
from swiss_courses_mcp.core.http import HOUR
from swiss_courses_mcp.core.models import Course, Semester
from swiss_courses_mcp.core.query import SearchQuery
from swiss_courses_mcp.core.semesters import parse_semester

BASE = "https://www.ksl.unibe.ch/KSL"
SEARCH_PAGE = f"{BASE}/veranstaltungen"
HEADERS = {"Accept-Language": "en"}
BUTTON = "googleSucheContainer:searchVeranstaltungButton"
# Session pages must never come from the cache; a negative TTL stays expired even where the
# monotonic clock is coarse (Windows), unlike 0.
NO_CACHE = -1.0
MODES = {"from_current": "1", "all": "2"}


class UnibeAdapter(Adapter):
    """Adapter for www.ksl.unibe.ch (public area, no login)."""

    id = "unibe"
    name = "University of Bern"
    languages = ("de", "en")

    async def _page(self, url: str, marker: str, params: dict[str, str] | None = None) -> str:
        """GET a session-bound page uncached; retry once when an expired session redirects."""
        for _ in range(2):
            html = await self.fetcher.text(url, ttl=NO_CACHE, params=params, headers=HEADERS)
            if marker in html:
                return html
        msg = f"KSL did not return the expected page for {url}"
        raise RuntimeError(msg)

    async def search(self, query: SearchQuery) -> list[Course]:
        """Open the search form in a session, then fire its Ajax 'Search course' button."""
        tree = parse(await self._page(SEARCH_PAGE, "veranstaltungenForm"))
        version, starts = pages.form_version(tree), pages.search_from(tree)
        wanted = pages.order(parse_semester(query.semester))
        recent = bool(starts) and wanted >= pages.order(starts[-1])
        form = {
            "sucheRadioChoice": "0",
            "googleSucheContainer:suchText": query.text,
            "googleSucheContainer:freitextSucheRadioChoice": MODES[
                "from_current" if recent else "all"
            ],
            BUTTON: "1",
        }
        ajax = {"Wicket-Ajax": "true", "Wicket-Ajax-BaseURL": f"veranstaltungen?{version}"}
        url = f"{SEARCH_PAGE}?{version}.0-veranstaltungenForm-{BUTTON.replace(':', '-')}"
        xml = await self.fetcher.text(url, ttl=HOUR, data=form, headers=HEADERS | ajax)
        found = [c for c in pages.results(xml) if c.semester == query.semester]
        return found[: query.limit]

    async def get_course(self, course_id: str) -> Course:
        """Short form ``kurzansicht?stammNr=..&semester=..&lfdNr=..`` for '442173-HS2026-0'."""
        if not re.fullmatch(r"\d+-(HS|FS)\d{4}-\d+", course_id):
            msg = f"Bern course ids look like '442173-HS2026-0', not {course_id!r}"
            raise ValueError(msg)
        stamm, semester, lfd = course_id.split("-")
        params = {"stammNr": stamm, "semester": semester, "lfdNr": lfd}
        html = await self._page(f"{BASE}/kurzansicht", "printViewKurz", params)
        return detail.details(parse(html), course_id)

    async def list_semesters(self) -> list[Semester]:
        """Semesters the simple search covers, derived from its 'Search from …' options."""
        return pages.semesters(parse(await self._page(SEARCH_PAGE, "veranstaltungenForm")))
