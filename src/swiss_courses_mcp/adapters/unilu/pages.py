"""Parse Lucerne search results and the semester selector."""

import re

from selectolax.lexbor import LexborHTMLParser

from swiss_courses_mcp.adapters.base import now
from swiss_courses_mcp.core.html import Node, text
from swiss_courses_mcp.core.models import Course, Semester
from swiss_courses_mcp.core.semesters import SemesterRef

PAGE = "https://portal.unilu.ch/details?code="
GRID = "table[id$='grdSearchResults']"


def unilu_semester(label: str) -> SemesterRef | None:
    """'Herbstsemester 2026' or code 'HS26...' -> fall 2026; 'Frühjahrssemester 2027' -> spring."""
    match = re.search(r"\b(Herbst|Frühjahrs)semester (\d{4})\b", label)
    if match:
        return SemesterRef(int(match.group(2)), "fall" if match.group(1) == "Herbst" else "spring")
    match = re.match(r"(HS|FS)(\d{2})", label)
    if match:
        return SemesterRef(
            2000 + int(match.group(2)), "fall" if match.group(1) == "HS" else "spring"
        )
    return None


def native_code(ref: SemesterRef) -> str:
    """Fall 2026 -> 'HS26', spring 2027 -> 'FS27' (the search URL's ``Semester``)."""
    return f"{'HS' if ref.term == 'fall' else 'FS'}{ref.calendar_year % 100:02d}"


def course(native: str, **fields: object) -> Course:
    """Build a Lucerne course record; the code's prefix names its semester."""
    ref = unilu_semester(native)
    return Course.model_validate(
        {
            "uni": "unilu",
            "id": f"unilu:{native}",
            "native_id": native,
            "code": native,
            "semester": ref.id if ref else None,
            "url": PAGE + native,
            "fetched_at": now(),
            "source_freshness": "live",
            **fields,
        }
    )


def _row(cells: list[Node], link: Node) -> Course:
    native = (link.attributes.get("href") or "").partition("code=")[2]
    return course(
        native,
        title=text(link) or native,
        type=text(cells[0]) or None,
        lecturers=[name for name in [text(cells[1])] if name],
    )


def results(tree: LexborHTMLParser) -> list[Course]:
    """Rows of the result grid: type, lecturer, title link, time, room."""
    found = []
    for row in tree.css(f"{GRID} tr"):
        cells = [c for c in row.iter() if c.tag == "td"]
        link = row.css_first("a[href*='details?code=']")
        if len(cells) >= 3 and link is not None:  # noqa: PLR2004 - type, lecturer, title
            found.append(_row(cells, link))
    return found


def semesters(tree: LexborHTMLParser) -> list[Semester]:
    """Options of ``select[name$=semesterAuswahl]`` ('Herbstsemester 2026')."""
    found = []
    for option in tree.css("select[name$='semesterAuswahl'] option"):
        ref = unilu_semester(text(option))
        if ref is not None:
            found.append(
                Semester(
                    id=ref.id,
                    uni="unilu",
                    label=text(option),
                    term=ref.term,
                    start_year=ref.start_year,
                    native_code=native_code(ref),
                )
            )
    return found
