"""Parse the module accordions of a UniDistance syllabus page."""

from selectolax.lexbor import LexborHTMLParser

from swiss_courses_mcp.adapters.base import now
from swiss_courses_mcp.adapters.unidistance.programmes import Programme
from swiss_courses_mcp.core.html import Node, number, text
from swiss_courses_mcp.core.models import Course, Session

TYPES = {"mandatoryModulesAccordion": "Pflichtmodul", "choiceModulesAccordion": "Wahlmodul"}
NOT_TEACHING = "Assistierende"


def _info(item: Node) -> dict[str, str]:
    rows = (row.css("span") for row in item.css("div.module-information"))
    return {text(r[0]): text(r[1]) for r in rows if len(r) == 2}  # noqa: PLR2004


def _lecturers(item: Node) -> list[str]:
    names, role = [], ""
    for node in item.css("h4.vertical-list-title, span.card-title"):
        if node.tag == "h4":
            role = text(node)
        elif role != NOT_TEACHING:
            names.append(text(node))
    return list(dict.fromkeys(names))


def _type(item: Node) -> str | None:
    accordion = item.parent
    return TYPES.get(accordion.attributes.get("id") or "") if accordion else None


def _fields(item: Node, native: str) -> dict[str, object]:
    info = _info(item)
    offered = info.get("Durchführung")
    return {
        "code": text(item.css_first("span.module-number")) or None,
        "title": text(item.css_first("span.module-name")) or native,
        "type": _type(item),
        "ects": number(info.get("ECTS-Punkte")),
        "lecturers": _lecturers(item),
        "schedule": [Session(rhythm=offered)] if offered else None,
        "description": text(item.css_first("div.module-description"), "\n") or None,
        "prerequisites": info.get("Zielgruppe"),
    }


def module(item: Node, programme: Programme) -> Course:
    """One ``div.accordion-item`` -> Course (the semester is set by the caller)."""
    native = (item.attributes.get("id") or "").removeprefix("module-")
    return Course.model_validate(
        {
            "uni": "unidistance",
            "id": f"unidistance:{native}",
            "native_id": native,
            "level": programme.level,
            "languages": list(programme.languages),
            "programme": [programme.title],
            "url": f"{programme.url}#module-{native}",
            "fetched_at": now(),
            "source_freshness": "daily",
            **_fields(item, native),
        }
    )


def modules(tree: LexborHTMLParser, programme: Programme) -> list[Course]:
    """Every module on one syllabus page."""
    return [module(item, programme) for item in tree.css("div.accordion-item[id^=module-]")]
