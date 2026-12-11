"""Parse a SUPSI module page (``/w/<slug>``)."""

import re

from selectolax.lexbor import LexborHTMLParser

from swiss_courses_mcp.adapters.supsi.listing import course
from swiss_courses_mcp.core.html import Node, number, text
from swiss_courses_mcp.core.models import Course
from swiss_courses_mcp.core.text import language_codes

CODE = re.compile(r"\(([^()]+)\)\s*$")
SECTION = re.compile(r"^course-text-info-([a-z]+)-\d+$")


def _overview(tree: LexborHTMLParser) -> dict[str, Node]:
    labels = tree.css("article.fb-course-overview strong")
    return {text(label): label.parent for label in labels if label.parent is not None}


def _sections(tree: LexborHTMLParser) -> dict[str, str]:
    found = {}
    for anchor in tree.css("span.scroll-anchor"):
        match = SECTION.match(anchor.attributes.get("id") or "")
        row = anchor.next
        while row is not None and row.tag != "div":
            row = row.next
        if match and row is not None:
            blocks = [c for c in row.iter() if c.tag == "div"]
            found[match.group(1)] = text(blocks[-1], "\n")
    return found


def _lecturers(tree: LexborHTMLParser, speakers: str | None) -> list[str]:
    heads = [text(a) for a in tree.css(".course-responsible h5")]
    names = heads + [n.strip() for n in (speakers or "").split(",") if n.strip()]
    return list(dict.fromkeys(names))


def _value(facts: dict[str, Node], label: str) -> str:
    node = facts.get(label)
    return text(node).removeprefix(label).strip() if node is not None else ""


def details(tree: LexborHTMLParser, native: str) -> Course:
    """Map a module page to a Course (taught yearly, so no semester of its own)."""
    facts, sections = _overview(tree), _sections(tree)
    code = CODE.search(text(tree.css_first("h2.sr-only")))
    related = facts.get("Presente in")
    intro = [sections.get(k) for k in ("presentation", "description") if sections.get(k)]
    return course(
        native,
        text(tree.css_first("article h1")) or native,
        code=code.group(1) if code else None,
        ects=number(_value(facts, "Crediti")),
        languages=language_codes(_value(facts, "Lingue")),
        lecturers=_lecturers(tree, sections.get("speakers")),
        programme=[text(a) for a in related.css("a")] if related is not None else None,
        description="\n\n".join(i for i in intro if i) or None,
        objectives=sections.get("objectives") or None,
        source_freshness="live",
    )
