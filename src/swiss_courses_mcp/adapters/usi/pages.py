"""Parse USI search results and course pages."""

import re

from selectolax.lexbor import LexborHTMLParser

from swiss_courses_mcp.adapters.base import now
from swiss_courses_mcp.core.html import Node, text
from swiss_courses_mcp.core.models import Course, Semester
from swiss_courses_mcp.core.semesters import SemesterRef

PAGE = "https://search.usi.ch/en/courses/"
LINK = re.compile(r"/courses/(\d+)")


def usi_semester(label: str) -> str | None:
    """'SA 2026-2027' -> '2026-fall'; 'SP 2026-2027' or 'Spring' + year -> '2027-spring'."""
    match = re.search(r"\b(SA|SP|Fall|Spring)\b\D*(\d{4})", label, flags=re.IGNORECASE)
    if not match:
        return None
    year, fall = int(match.group(2)), match.group(1).lower() in {"sa", "fall"}
    return (SemesterRef(year, "fall") if fall else SemesterRef(year + 1, "spring")).id


def _info(section: Node) -> dict[str, str]:
    rows = (r for r in section.css(".row") if len([c for c in r.iter() if c.tag == "div"]) == 2)  # noqa: PLR2004
    pairs = ([text(c) for c in r.iter() if c.tag == "div"] for r in rows)
    return dict(pairs)


def results(tree: LexborHTMLParser) -> list[Course]:
    """Items of the result list."""
    found = []
    for link in tree.css("li section h1 a"):
        match = LINK.search(link.attributes.get("href") or "")
        section = link.parent.parent if link.parent else None
        if match and section is not None:
            info = _info(section)
            found.append(
                course(
                    match.group(1),
                    text(link),
                    usi_semester(info.get("Semester", "")),
                    lecturers=[p.strip() for p in info.get("People", "").split(",") if p.strip()],
                )
            )
    return found


def course(native: str, title: str, semester: str | None, **fields: object) -> Course:
    """Build a USI course record."""
    return Course.model_validate(
        {
            "uni": "usi",
            "id": f"usi:{native}",
            "native_id": native,
            "title": title,
            "semester": semester,
            "url": PAGE + native,
            "fetched_at": now(),
            "source_freshness": "live",
            **fields,
        }
    )


def semester(ref: SemesterRef) -> Semester:
    """Build a computed semester; USI labels academic years like '2026-2027'."""
    return Semester(
        id=ref.id,
        uni="usi",
        label=ref.label,
        start_year=ref.start_year,
        term=ref.term,
        native_code=f"{ref.start_year}-{ref.start_year + 1}",
    )
