"""Turn EPFL index entries into Course records and match them against a query."""

import unicodedata

from swiss_courses_mcp.adapters.base import now
from swiss_courses_mcp.core.models import Course

COURSEBOOK = "https://edu.epfl.ch/coursebook/en/"


def course(slug: str, **fields: object) -> Course:
    """Build an EPFL course record; the coursebook slug is the native id."""
    return Course.model_validate(
        {
            "uni": "epfl",
            "id": f"epfl:{slug}",
            "native_id": slug,
            "url": COURSEBOOK + slug,
            "fetched_at": now(),
            "source_freshness": "daily",
            **fields,
        }
    )


def fold(raw: str) -> str:
    """Lower-case and strip accents, so 'Énergie' matches 'energie'."""
    decomposed = unicodedata.normalize("NFKD", raw.casefold())
    return "".join(c for c in decomposed if not unicodedata.combining(c))


def _strings(entry: dict[str, object], *keys: str) -> list[str]:
    values: list[str] = []
    for key in keys:
        value = entry.get(key)
        values.extend(value if isinstance(value, list) else [str(value or "")])
    return values


def matches(entry: dict[str, object], text: str, semester: str) -> bool:
    """Offered in ``semester`` and every query word appears in title, code, section or people."""
    if semester not in _strings(entry, "semesters"):
        return False
    fields = _strings(entry, "title", "code", "section", "lecturers", "programmes")
    haystack = fold(" ".join(fields))
    return all(word in haystack for word in fold(text).split())


def from_entry(entry: dict[str, object], semester: str) -> Course:
    """Index entry -> Course in the searched semester."""
    levels = _strings(entry, "levels")
    return course(
        str(entry["slug"]),
        title=entry.get("title"),
        code=entry.get("code"),
        semester=semester,
        level=levels[0] if len(levels) == 1 else "mixed",
        ects=entry.get("ects"),
        languages=entry.get("languages") or [],
        lecturers=entry.get("lecturers") or [],
        faculty=entry.get("section"),
        programme=entry.get("programmes") or None,
        assessment=entry.get("exam"),
    )
