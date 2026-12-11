"""Parse a ZHdK course page and its 'Termine' tab."""

import re

from selectolax.lexbor import LexborHTMLParser

from swiss_courses_mcp.adapters.base import now
from swiss_courses_mcp.adapters.zhdk.pages import lecturers, page
from swiss_courses_mcp.core.html import Node, label_rows, number, text
from swiss_courses_mcp.core.models import Course, Session
from swiss_courses_mcp.core.text import language_codes

SLOT = re.compile(r"(?P<day>\w+)\s+(?P<date>[\d.]+)\s+(?P<start>[\d:]+)\D+(?P<end>[\d:]+)")


def _value(rows: dict[str, Node], label: str) -> str | None:
    return text(rows.get(label), "\n") or None


def _title(tree: LexborHTMLParser, native: str) -> str:
    heading = tree.css_first("h2 .hmtfw_cc_course_name")
    if heading is None:
        return native
    for trailer in heading.css(".hmtfw_cc_name_trailer"):
        trailer.decompose()
    return text(heading) or native


def _programmes(tree: LexborHTMLParser) -> list[str] | None:
    paths = [" > ".join(text(a) for a in line.css("a")) for line in tree.css(".hmtfw_cc_root_line")]
    unique = list(dict.fromkeys(p for p in paths if p))
    return unique or None


def _fields(rows: dict[str, Node]) -> dict[str, object]:
    code, _, kind = text(rows.get("Nummer und Typ")).partition(" / ")
    return {
        "code": code or None,
        "type": kind or None,
        "faculty": _value(rows, "Veranstalter"),
        "lecturers": lecturers(rows.get("Leitung")),
        "ects": number(_value(rows, "ECTS")),
        "languages": language_codes(_value(rows, "Sprache")),
        "description": _value(rows, "Inhalt"),
        "objectives": _value(rows, "Lernziele / Kompetenzen"),
        "prerequisites": _value(rows, "Voraussetzungen / Zielgruppen"),
        "assessment": _value(rows, "Leistungsnachweis"),
    }


def details(tree: LexborHTMLParser, native: str, semester: str | None) -> Course:
    """Course page -> Course (without the schedule, which is loaded separately)."""
    table = tree.css_first("table.hmtfw_cc_course_detail_table")
    return Course.model_validate(
        {
            "uni": "zhdk",
            "id": f"zhdk:{native}",
            "native_id": native,
            "title": _title(tree, native),
            "semester": semester,
            "programme": _programmes(tree),
            "url": page(native),
            "fetched_at": now(),
            "source_freshness": "live",
            **_fields(label_rows(table) if table else {}),
        }
    )


def sessions(tree: LexborHTMLParser) -> list[Session]:
    """Rows of the 'Termine' tab: 'Mo 19.10.2026 08:00-18:00' plus the room."""
    found = []
    for cell in tree.css("td[width='150']"):
        match = SLOT.search(text(cell))
        row = cell.parent
        if match is None or row is None:
            continue
        room = label_rows(row).get("Raum")
        found.append(
            Session(
                weekday=match["day"],
                dates=[match["date"]],
                start=match["start"],
                end=match["end"],
                room=text(room) or None,
            )
        )
    return found
