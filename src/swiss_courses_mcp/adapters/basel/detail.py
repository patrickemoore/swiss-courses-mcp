"""Parse a Basel course page."""

import re

from selectolax.lexbor import LexborHTMLParser

from swiss_courses_mcp.adapters.base import now
from swiss_courses_mcp.core.html import Node, label_rows, lines, number, text
from swiss_courses_mcp.core.models import Course, Session
from swiss_courses_mcp.core.semesters import SemesterRef
from swiss_courses_mcp.core.text import language_codes

PAGE = "https://vorlesungsverzeichnis.unibas.ch/en/course-directory?id="
HEADING = re.compile(
    r"^(?P<code>\S+)\s+-\s+(?P<type>[^:]+):\s+(?P<title>.*?)(?:\s+\((?P<cp>[\d.,]+) CP\))?$"
)
DATE_CELLS = 3


def _semester(label: str) -> str | None:
    match = re.search(r"(fall|spring)\D*(\d{4})", label.lower())
    return SemesterRef(int(match.group(2)), match.group(1)).id if match else None  # type: ignore[arg-type]


def _dates(tree: LexborHTMLParser) -> list[Session]:
    sessions = []
    for row in tree.css("table tr"):
        cells = [c for c in row.iter() if c.tag == "td"]
        if len(cells) == DATE_CELLS and re.search(r"\d{2}\.\d{2}\.\d{4}", text(cells[0])):
            start, _, end = text(cells[1]).partition("-")
            sessions.append(
                Session(
                    dates=[text(cells[0])],
                    start=start or None,
                    end=end or None,
                    room=text(cells[2]) or None,
                )
            )
    return sessions


def _value(rows: dict[str, Node], label: str) -> str | None:
    return text(rows.get(label), "\n") or None


def _heading(tree: LexborHTMLParser, native: str) -> dict[str, object]:
    heading = text(tree.css_first("h2"))
    match = HEADING.match(heading)
    if not match:
        return {"title": heading or native}
    cp = number(match["cp"])
    return {"code": match["code"], "type": match["type"], "title": match["title"], "ects": cp}


def _fields(rows: dict[str, Node]) -> dict[str, object]:
    return {
        "semester": _semester(_value(rows, "Semester") or ""),
        "lecturers": [re.sub(r"\s*\(.*\)$", "", p) for p in lines(rows.get("Lecturers"))],
        "languages": language_codes(_value(rows, "Language of instruction")),
        "description": _value(rows, "Content"),
        "objectives": _value(rows, "Learning objectives"),
        "prerequisites": _value(rows, "Admission requirements"),
        "assessment": _value(rows, "Assessment details") or _value(rows, "Assessment format"),
        "faculty": _value(rows, "Responsible faculty"),
        "programme": lines(rows.get("Modules")) or None,
    }


def details(tree: LexborHTMLParser, native: str) -> Course:
    """Course page -> Course (lecturer e-mail addresses are dropped)."""
    data = {**_heading(tree, native), **_fields(label_rows(tree))}
    return Course.model_validate(
        {
            "uni": "unibas",
            "id": f"unibas:{native}",
            "native_id": native,
            "url": PAGE + native,
            "schedule": _dates(tree) or None,
            "fetched_at": now(),
            "source_freshness": "live",
            **data,
        }
    )
