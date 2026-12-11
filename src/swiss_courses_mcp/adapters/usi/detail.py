"""Parse a USI course page."""

from selectolax.lexbor import LexborHTMLParser

from swiss_courses_mcp.adapters.usi.pages import course, usi_semester
from swiss_courses_mcp.core.html import number, text
from swiss_courses_mcp.core.models import Course
from swiss_courses_mcp.core.text import language_codes


def _facts(tree: LexborHTMLParser) -> dict[str, str]:
    facts = {}
    for label in tree.css(".rowinfo"):
        row = label.parent.parent if label.parent else None
        value = row.css_first("strong") if row is not None else None
        facts[text(label)] = text(value)
    return facts


def _sections(tree: LexborHTMLParser) -> dict[str, str]:
    found = {}
    for heading in tree.css("section > h2"):
        body = heading.next
        while body is not None and body.tag != "div":
            body = body.next
        found[text(heading)] = text(body, "\n")
    return found


def details(tree: LexborHTMLParser, native: str) -> Course:
    """Course page -> Course."""
    facts, sections = _facts(tree), _sections(tree)
    people = [text(a) for a in tree.css(".person_in_charge strong a, .person_in_charge strong")]
    sem = usi_semester(f"{facts.get('Semester', '')} {facts.get('Academic year', '')}")
    return course(
        native,
        text(tree.css_first("h1")) or native,
        sem,
        ects=number(facts.get("ECTS")),
        languages=language_codes(facts.get("Language")),
        lecturers=list(dict.fromkeys(people)),
        description=sections.get("Description") or None,
        objectives=sections.get("Objectives") or None,
        assessment=sections.get("Examination information") or None,
    )
