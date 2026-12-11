"""Parse the KSL search page and its Wicket Ajax result table."""

import re

from selectolax.lexbor import LexborHTMLParser

from swiss_courses_mcp.adapters.base import now
from swiss_courses_mcp.core.html import Node, number, parse, text
from swiss_courses_mcp.core.models import Course, Semester
from swiss_courses_mcp.core.semesters import SemesterRef, parse_semester
from swiss_courses_mcp.core.text import language_codes

PAGE = "https://www.ksl.unibe.ch/KSL/kurzansicht"


def order(ref: SemesterRef) -> int:
    """Sort key: spring 2026 < fall 2026 < spring 2027."""
    return ref.calendar_year * 2 + (ref.term == "fall")


def course(native: str, **fields: object) -> Course:
    """Build a Bern course record from its '442173-HS2026-0' id."""
    stamm, semester, lfd = native.split("-")
    url = f"{PAGE}?stammNr={stamm}&semester={semester}&lfdNr={lfd}"
    return Course.model_validate(
        {
            "uni": "unibe",
            "id": f"unibe:{native}",
            "native_id": native,
            "code": stamm,
            "semester": parse_semester(semester).id,
            "url": url,
            "fetched_at": now(),
            "source_freshness": "live",
            **fields,
        }
    )


def form_version(tree: LexborHTMLParser) -> str | None:
    """Page version of the search form: './veranstaltungen?5-1.-veranstaltungenForm' -> '5-1'."""
    form = tree.css_first("form[action*='veranstaltungenForm']")
    match = re.search(r"\?([\d-]+)\.", form.attributes.get("action") or "") if form else None
    return match.group(1) if match else None


def search_from(tree: LexborHTMLParser) -> list[SemesterRef]:
    """Semesters named by the 'Search from HS2024' / 'Search from HS2026' options, oldest first."""
    found = re.findall(r"Search from\s+((?:HS|FS)\d{4})", text(tree.body))
    return sorted({parse_semester(code) for code in found}, key=order)


def _semester(ref: SemesterRef) -> Semester:
    code = ("HS" if ref.term == "fall" else "FS") + str(ref.calendar_year)
    return Semester(
        id=ref.id,
        uni="unibe",
        label=ref.label,
        term=ref.term,
        start_year=ref.start_year,
        native_code=code,
    )


def semesters(tree: LexborHTMLParser) -> list[Semester]:
    """Every semester from the oldest searchable one to the spring after the current one."""
    starts = search_from(tree)
    if not starts:
        return []
    span = range(order(starts[0]), order(starts[-1]) + 2)
    return [_semester(SemesterRef(n // 2, "fall" if n % 2 else "spring")) for n in span]


def _row(cells: list[Node]) -> Course:
    values = [text(c) for c in cells]
    return course(
        "-".join(values[1:4]),
        type=values[4] or None,
        programme=[values[5]] if values[5] else None,
        title=values[6] or values[1],
        ects=number(values[7]),
        lecturers=[n.strip() for n in values[8].split(",") if n.strip()],
        languages=language_codes(values[10]),
    )


def results(xml: str) -> list[Course]:
    """Rows of the result table inside the Ajax response's CDATA sections."""
    tree = parse("".join(re.findall(r"<!\[CDATA\[(.*?)\]\]>", xml, flags=re.DOTALL)))
    found = []
    for row in tree.css("#EventsManagementTable tbody tr"):
        cells = row.css("td")
        if len(cells) >= 11 and re.fullmatch(r"(HS|FS)\d{4}", text(cells[2])):  # noqa: PLR2004
            found.append(_row(cells))
    return found
