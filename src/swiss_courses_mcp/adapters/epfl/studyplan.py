"""Parse EPFL study plans (edu.epfl.ch/studyplan): the programme lists and one programme's table."""

import re

from selectolax.lexbor import LexborHTMLParser

from swiss_courses_mcp.core.html import Node, number, text
from swiss_courses_mcp.core.models import Level, Term
from swiss_courses_mcp.core.text import language_codes

SITE = "https://edu.epfl.ch"
# Study-plan cycles with per-semester columns, and the level each maps to.
CYCLES: dict[str, Level] = {"propedeutics": "bachelor", "bachelor": "bachelor", "master": "master"}
_COLUMN = re.compile(r"^(?:Bachelor|Master) (\d)$|^MP (Autumn|Spring)$")


def programme_links(tree: LexborHTMLParser, cycle: str) -> list[str]:
    """Absolute URLs of every programme listed on a cycle page such as /studyplan/en/master/."""
    prefix = f"/studyplan/en/{cycle}/"
    hrefs = (a.attributes.get("href") or "" for a in tree.css("a"))
    found = {h for h in hrefs if h.startswith(prefix) and len(h.strip("/").split("/")) == 4}  # noqa: PLR2004
    return [SITE + h for h in sorted(found)]


def academic_year(tree: LexborHTMLParser) -> int | None:
    """Start year from the plan heading, e.g. 'Computer Science 2026-27' -> 2026."""
    match = re.search(r"\b(20\d\d)-\d\d\b", text(tree.css_first("main h2")))
    return int(match.group(1)) if match else None


def programme_name(tree: LexborHTMLParser) -> str:
    """Plan heading without its year."""
    return re.sub(r"\s*\b20\d\d-\d\d\b", "", text(tree.css_first("main h2"))).strip()


def column_term(title: str) -> Term | None:
    """'Master 1' and 'MP Autumn' are fall; 'Bachelor 2' and 'MP Spring' are spring."""
    match = _COLUMN.match(title)
    if not match:
        return None
    if match.group(1):
        return "fall" if int(match.group(1)) % 2 else "spring"
    return "fall" if match.group(2) == "Autumn" else "spring"


def _terms(line: Node) -> list[Term]:
    terms: list[Term] = []
    for cell in line.css("div.bachlor"):
        term = column_term(cell.attributes.get("data-title") or "")
        if term and term not in terms and not cell.css_first(".no-course"):
            terms.append(term)
    return terms


def row(line: Node) -> dict[str, object] | None:
    """One course row of a plan table, or None when the row isn't a course."""
    link = line.css_first(".cours-name a")
    href = (link.attributes.get("href") or "") if link else ""
    if "/coursebook/" not in href:
        return None
    code, _, section = text(line.css_first(".cours-info")).partition(" / ")
    return {
        "slug": href.rstrip("/").rsplit("/", 1)[-1],
        "code": code.strip() or None,
        "title": text(link),
        "section": section.removeprefix("Section ").strip() or None,
        "lecturers": [n.strip() for n in text(line.css_first(".enseignement-name")).split(",")],
        "languages": language_codes(text(line.css_first("div.langue abbr"))),
        "terms": _terms(line),
        "exam": text(line.css_first(".examen")) or None,
        "ects": number(text(line.css_first(".credit"))),
    }


def rows(tree: LexborHTMLParser) -> list[dict[str, object]]:
    """Every course row of one programme page."""
    return [r for r in (row(line) for line in tree.css("div.line")) if r]
