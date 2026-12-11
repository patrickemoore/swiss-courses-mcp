"""Turn BFH search rows into courses, one per module code."""

from swiss_courses_mcp.adapters.base import now
from swiss_courses_mcp.adapters.bfh.pages import Row
from swiss_courses_mcp.core.models import Course, Level
from swiss_courses_mcp.core.semesters import parse_semester

PAGE = "https://is-a.bfh.ch/imoniteur_OPROAD/!PORTAL6S.htm"


def level(programmes: list[str]) -> Level | None:
    """'BSc …' -> bachelor, 'MSc …' -> master, mixed when both."""
    kinds = {p.split(" ")[0][:1].upper() for p in programmes if p[:2] in {"BS", "BA", "MS", "MA"}}
    if not kinds:
        return None
    return "mixed" if len(kinds) > 1 else ("bachelor" if kinds == {"B"} else "master")


def courses(found: list[Row], semester: str) -> list[Course]:
    """One Course per module code; programmes of the same module are merged."""
    groups: dict[str, list[Row]] = {}
    for row in found:
        groups.setdefault(row.code or row.key, []).append(row)
    return [_course(group, parse_semester(semester).id) for group in groups.values()]


def _course(group: list[Row], semester: str) -> Course:
    programmes = sorted({r.programme for r in group if r.programme})
    return Course(
        uni="bfh",
        id=f"bfh:{group[0].key}",
        native_id=group[0].key,
        code=group[0].code or None,
        title=group[0].title,
        semester=semester,
        level=level(programmes),
        programme=programmes or None,
        url=PAGE,
        fetched_at=now(),
        source_freshness="live",
    )
