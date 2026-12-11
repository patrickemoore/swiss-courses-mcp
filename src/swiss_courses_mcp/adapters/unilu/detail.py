"""Parse a Lucerne course detail page (table ``tblDetail``)."""

import re

from selectolax.lexbor import LexborHTMLParser

from swiss_courses_mcp.adapters.unilu.pages import course
from swiss_courses_mcp.core.html import label_rows, lines, text
from swiss_courses_mcp.core.models import Course, Level, Session
from swiss_courses_mcp.core.text import language_codes

LEVELS: dict[str, Level] = {"bachelor": "bachelor", "master": "master", "doktorat": "phd"}
SLOT = re.compile(
    r"^(?P<day>\w{2}), (?P<date>\d{2}\.\d{2}\.\d{4}), (?P<start>\d{1,2}[:.]\d{2})"
    r" - (?P<end>\d{1,2}[:.]\d{2}) Uhr(?:, (?P<room>.+))?$"
)


def level(raw: str | None) -> Level | None:
    """'Master' -> master; several levels ('Bachelor, Master') -> mixed."""
    found = {LEVELS[w] for w in re.findall(r"[a-z]+", (raw or "").lower()) if w in LEVELS}
    return found.pop() if len(found) == 1 else ("mixed" if found else None)


def ects(raw: str | None) -> float | None:
    """Largest of '3 Credits' lines in 'Abschlussform / Credits' (0 for audit-only forms)."""
    found = [float(n) for n in re.findall(r"(\d+(?:[.,]\d+)?) Credits", raw or "")]
    return max(found) if found else None


def schedule(raw: list[str]) -> list[Session] | None:
    """One session per dated line: 'Do, 17.09.2026, 12:15 - 14:00 Uhr, 3.B57'."""
    found = []
    for line in raw:
        match = SLOT.match(line)
        if match and "ABGESAGT" not in line:
            slot = match.groupdict()
            found.append(
                Session(
                    weekday=slot["day"],
                    start=slot["start"],
                    end=slot["end"],
                    room=slot["room"],
                    dates=[slot["date"]],
                )
            )
    return found or None


def details(tree: LexborHTMLParser, native: str) -> Course:
    """Detail page -> Course."""
    cells = label_rows(tree)
    rows = {k: text(v, "\n") for k, v in cells.items()}
    return course(
        native,
        title=text(tree.css_first("h2")) or native,
        type=rows.get("Veranstaltungsart"),
        level=level(rows.get("Studienstufe")),
        ects=ects(rows.get("Abschlussform / Credits")),
        languages=language_codes(rows.get("Sprache")),
        lecturers=lines(cells.get("Dozent/in")),
        faculty=rows.get("Durchführender Fachbereich"),
        schedule=schedule(lines(cells.get("Termin/e"))),
        description=rows.get("Inhalt"),
        objectives=rows.get("Lernziele"),
        prerequisites=rows.get("Voraussetzungen"),
        assessment=rows.get("Leistungsnachweis"),
    )
