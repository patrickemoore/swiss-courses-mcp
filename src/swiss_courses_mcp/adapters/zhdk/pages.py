"""URLs, the semester selector and the search result list of the ZHdK catalogue."""

import re
from urllib.parse import urlencode

from selectolax.lexbor import LexborHTMLParser

from swiss_courses_mcp.adapters.base import now
from swiss_courses_mcp.core.html import Node, number, text
from swiss_courses_mcp.core.models import Course, Semester
from swiss_courses_mcp.core.semesters import SemesterRef, parse_semester

BASE = "https://intern.zhdk.ch/"
LABEL = re.compile(r"(Herbst|Frühlings)semester (\d{4})")


def url(**params: str) -> str:
    """Catalogue URL; the bare ``vorlesungsverzeichnis`` key must stay without '='."""
    query = urlencode(params)
    return f"{BASE}?vorlesungsverzeichnis" + (f"&{query}" if query else "")


def page(course_id: str) -> str:
    """Public page of one course."""
    return url(course_id=course_id)


def normalise(semester: str) -> str:
    """Any accepted spelling -> '2026-fall'."""
    return parse_semester(semester).id


def _semester(option: Node) -> Semester | None:
    match = LABEL.fullmatch(text(option))
    if not match:
        return None
    ref = SemesterRef(int(match.group(2)), "fall" if match.group(1) == "Herbst" else "spring")
    return Semester(
        id=ref.id,
        uni="zhdk",
        label=ref.label,
        start_year=ref.start_year,
        term=ref.term,
        native_code=option.attributes.get("value") or "",
    )


def semesters(tree: LexborHTMLParser) -> list[Semester]:
    """Every option of the ``semester_id`` selector, newest first."""
    found = [_semester(o) for o in tree.css("select[name=semester_id] option")]
    return [s for s in found if s is not None]


def selected(tree: LexborHTMLParser) -> Semester | None:
    """Return the semester a page is shown for."""
    option = tree.css_first("select[name=semester_id] option[selected]")
    return _semester(option) if option else None


def lecturers(node: Node | None) -> list[str]:
    """Names separated by line breaks, commas or slashes."""
    return [n.strip() for n in re.split(r"[\n,/]", text(node, "\n")) if n.strip()]


def _title(link: Node) -> str:
    for badge in link.css("div"):
        badge.decompose()
    return text(link)


def _entry(entry: Node, semester: str) -> Course | None:
    name = entry.css_first("[data-hmtfw-course-id]")
    link = name.css_first("a[href*=course_id]") if name else None
    if name is None or link is None:
        return None
    native = name.attributes.get("data-hmtfw-course-id") or ""
    return Course(
        uni="zhdk",
        id=f"zhdk:{native}",
        native_id=native,
        code=text(entry.css_first(".hmtfw-course-number")) or None,
        title=_title(link),
        semester=semester,
        lecturers=lecturers(entry.css_first(".hmtfw_cc_lecturer")),
        ects=number(text(entry.css_first(".hmtfw_cc_credits"))),
        url=page(native),
        fetched_at=now(),
        source_freshness="live",
    )


def results(tree: LexborHTMLParser, semester: str) -> list[Course]:
    """Entries of the result list."""
    found = [_entry(e, semester) for e in tree.css(".hmtfw_cc_course_list_entry")]
    return [c for c in found if c is not None]
