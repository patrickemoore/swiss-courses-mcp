"""Parse the OST 'Alle Module' overview table and its 'Durchführung' periods."""

import re
from dataclasses import dataclass

from swiss_courses_mcp.core.html import parse, text
from swiss_courses_mcp.core.models import Level, Term
from swiss_courses_mcp.core.semesters import SemesterRef

TERMS: dict[str, Term] = {"HS": "fall", "WS": "fall", "FS": "spring", "SS": "spring"}
_SEMESTER = re.compile(r"\b(HS|FS|WS|SS)/(\d{2})\b")
_HREF = re.compile(r"allModules/(\d+_[^/]+)\.html$")
_LEVELS: dict[str, Level] = {"BSc": "bachelor", "MSc": "master", "MSE": "master"}
_CELLS = 4  # title, code, period, organisation


@dataclass(frozen=True)
class Row:
    """One module version listed on the overview page."""

    native_id: str
    title: str
    code: str
    period: str
    organisation: str


def rows(html: str) -> list[Row]:
    """Every linked row of the overview table."""
    found: list[Row] = []
    for tr in parse(html).css("tr"):
        cells, link = tr.css("td"), tr.css_first("a")
        match = _HREF.search(link.attributes.get("href") or "") if link else None
        if match and len(cells) == _CELLS:
            title, code, period, organisation = (text(c) for c in cells)
            found.append(Row(match.group(1), title, code, period, organisation))
    return found


def _key(ref: SemesterRef) -> tuple[int, bool]:
    return ref.calendar_year, ref.term == "fall"


def semesters(period: str) -> list[SemesterRef]:
    """Semesters a period such as 'HS/20 - FS/27' covers ('nicht durchgeführt': none)."""
    found = [SemesterRef(2000 + int(y), TERMS[t]) for t, y in _SEMESTER.findall(period)]
    if not found:
        return []
    start, end = found[0], found[-1]
    years = range(start.calendar_year, end.calendar_year + 1)
    refs = [SemesterRef(y, t) for y in years for t in ("spring", "fall")]
    terms = {start.term, end.term}
    return [r for r in refs if r.term in terms and _key(start) <= _key(r) <= _key(end)]


def native_code(ref: SemesterRef) -> str:
    """OST spelling of a semester, e.g. 'HS/26'."""
    return f"{'HS' if ref.term == 'fall' else 'FS'}/{ref.calendar_year % 100:02d}"


def level(organisation: str) -> Level | None:
    """Degree level from the organisation label ('BSc Informatik', 'MSE-Zentral')."""
    prefix = re.split(r"[\s-]", organisation, maxsplit=1)[0]
    return _LEVELS.get(prefix)


def matches(row: Row, words: list[str]) -> bool:
    """Check that every word occurs in the title or code."""
    haystack = f"{row.title} {row.code}".lower()
    return all(w in haystack for w in words)
