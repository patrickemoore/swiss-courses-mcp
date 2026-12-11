"""Parse the Basel search page, semester selector and programme tree."""

import re
from typing import Any

from selectolax.lexbor import LexborHTMLParser

from swiss_courses_mcp.adapters.base import now
from swiss_courses_mcp.adapters.basel.detail import details
from swiss_courses_mcp.core.html import Node, lines, number, text
from swiss_courses_mcp.core.models import Course, Programme, Semester
from swiss_courses_mcp.core.semesters import SemesterRef, parse_semester

__all__ = ["details", "periode", "programme", "results", "semesters"]
PAGE = "https://vorlesungsverzeichnis.unibas.ch/en/course-directory?id="
MIN_CELLS = 7


def periode(semester: str) -> str:
    """'2026-fall' -> '2026004', '2027-spring' -> '2026005'."""
    ref = parse_semester(semester)
    return f"{ref.start_year}{'004' if ref.term == 'fall' else '005'}"


def from_periode(code: str) -> SemesterRef:
    """'2026005' -> spring 2027."""
    year, fall = int(code[:4]), code.endswith("004")
    return SemesterRef(year, "fall") if fall else SemesterRef(year + 1, "spring")


def _row(cells: list[Node], semester: str) -> Course | None:
    link = cells[3].css_first("a")
    match = re.search(r"id=(\d+)", (link.attributes.get("href") or "") if link else "")
    if not match:
        return None
    native = match.group(1)
    return Course(
        uni="unibas",
        id=f"unibas:{native}",
        native_id=native,
        code=text(cells[1]),
        title=text(link),
        semester=semester,
        type=text(cells[2]) or None,
        lecturers=lines(cells[4]),
        ects=number(text(cells[5])),
        url=PAGE + native,
        fetched_at=now(),
        source_freshness="live",
    )


def results(tree: LexborHTMLParser, semester: str) -> list[Course]:
    """Rows of the result table."""
    rows = [[c for c in tr.iter() if c.tag == "td"] for tr in tree.css("table tbody tr")]
    found = [_row(cells, semester) for cells in rows if len(cells) >= MIN_CELLS]
    return [c for c in found if c is not None]


def semesters(tree: LexborHTMLParser) -> list[Semester]:
    """Concrete semesters from the ``periode`` selector (skips 'all')."""
    codes = [o.attributes.get("value") or "" for o in tree.css("select[name=periode] option")]
    refs = [(c, from_periode(c)) for c in codes if re.fullmatch(r"\d{4}00[45]", c)]
    return [
        Semester(
            id=r.id,
            uni="unibas",
            label=r.label,
            start_year=r.start_year,
            term=r.term,
            native_code=c,
        )
        for c, r in refs
    ]


def programme(node: dict[str, Any], depth: int) -> Programme:
    """One tree node, children cut off below ``depth``."""
    kids = node.get("children") or [] if depth > 1 else []
    return Programme(
        uni="unibas",
        id=str(node.get("objid", "")),
        title=node.get("title", ""),
        children=[programme(k, depth - 1) for k in kids],
    )
