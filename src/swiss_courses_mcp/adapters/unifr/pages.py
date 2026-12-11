"""Parse Fribourg timetable fragments and course pages."""

import re

from selectolax.lexbor import LexborHTMLParser

from swiss_courses_mcp.adapters.base import now
from swiss_courses_mcp.core.html import Node, text
from swiss_courses_mcp.core.models import Course, Level, Semester
from swiss_courses_mcp.core.semesters import SemesterRef
from swiss_courses_mcp.core.text import language_codes

PAGE = "https://www.unifr.ch/timetable/en/course.html?show="
LEVELS: dict[str, Level] = {"bachelor": "bachelor", "master": "master", "doctorat": "phd"}


def unifr_semester(label: str) -> SemesterRef | None:
    """'SA-2026' or 'AS-2026' -> fall 2026; 'SP-2027' or 'SS-2027' -> spring 2027."""
    match = re.search(r"\b(SA|AS|SP|SS)-(\d{4})\b", label)
    if not match:
        return None
    return SemesterRef(int(match.group(2)), "fall" if match.group(1) in {"SA", "AS"} else "spring")


def course(native: str, **fields: object) -> Course:
    """Build a Fribourg course record."""
    return Course.model_validate(
        {
            "uni": "unifr",
            "id": f"unifr:{native}",
            "native_id": native,
            "url": PAGE + native,
            "fetched_at": now(),
            "source_freshness": "live",
            **fields,
        }
    )


def _item(article: Node, native: str) -> Course:
    level, _, rest = text(article.css_first("h4 small")).partition("|")
    ref = unifr_semester(rest)
    small = text(article.css_first("h4 small"))
    spans = [text(s) for s in article.css("p span")]
    return course(
        native,
        title=text(article.css_first("h4"))[len(small) :].strip() or native,
        code=rest.split("|")[-1].strip() or None,
        semester=ref.id if ref else None,
        level=LEVELS.get(level.strip().lower()),
        type=spans[0] if spans else None,
        lecturers=spans[1:2],
        faculty=spans[2] if len(spans) > 2 else None,  # noqa: PLR2004
        languages=language_codes(spans[-1] if spans else None),
    )


def results(tree: LexborHTMLParser) -> list[Course]:
    """Teasers of a result fragment."""
    found = []
    for box in tree.css("[onclick]"):
        match = re.search(r"show=(\d+)", box.attributes.get("onclick") or "")
        article = box.css_first("article")
        if match and article is not None:
            found.append(_item(article, match.group(1)))
    return found


def semesters(tree: LexborHTMLParser) -> list[Semester]:
    """Options of ``select#semestres`` such as '254' -> 'AS-2026'."""
    found = []
    for option in tree.css("select#semestres option"):
        ref = unifr_semester(text(option))
        if ref is not None:
            found.append(
                Semester(
                    id=ref.id,
                    uni="unifr",
                    label=ref.label,
                    term=ref.term,
                    start_year=ref.start_year,
                    native_code=option.attributes.get("value") or "",
                )
            )
    return found
