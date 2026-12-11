"""Map vvzapi.ch records onto the common schema."""

from typing import Any

from swiss_courses_mcp.adapters.base import now
from swiss_courses_mcp.core.models import Course, Level, Semester
from swiss_courses_mcp.core.semesters import SemesterRef
from swiss_courses_mcp.core.text import first, language_codes

Row = dict[str, Any]
VVZ = "https://www.vvz.ethz.ch"
LEVELS: dict[str, Level] = {"BSC": "bachelor", "MSC": "master", "DR": "phd"}


def semkez(ref: SemesterRef) -> str:
    """ETH semester key: fall 2026 -> '2026W', spring 2027 -> '2027S'."""
    return f"{ref.calendar_year}{'W' if ref.term == 'fall' else 'S'}"


def from_semkez(code: str) -> SemesterRef:
    """'2026W' -> fall 2026."""
    return SemesterRef(int(code[:4]), "fall" if code.endswith("W") else "spring")


def level(codes: list[str]) -> Level | None:
    """Single known level, 'mixed' for several, None when unknown."""
    found = {LEVELS[c] for c in codes if c in LEVELS}
    return found.pop() if len(found) == 1 else ("mixed" if found else None)


def _person(row: Row) -> str:
    return " ".join(p for p in (row.get("title"), row.get("name"), row.get("surname")) if p)


def _texts(row: Row) -> dict[str, Any]:
    assessment = ", ".join(p for p in (row.get("exam_type"), row.get("exam_mode")) if p)
    return {
        "languages": language_codes(row.get("language")),
        "description": first(row.get("content_english"), row.get("content")),
        "objectives": first(row.get("objective_english"), row.get("objective")),
        "assessment": assessment or None,
    }


def unit(row: Row, lecturers: list[Row] | None = None, parts: list[Row] | None = None) -> Course:
    """One learning unit, optionally with lecturers and course parts."""
    return Course(
        uni="eth",
        id=f"eth:{row['id']}",
        native_id=str(row["id"]),
        code=row.get("number"),
        title=row.get("title") or row["number"],
        title_en=row.get("title_english"),
        semester=from_semkez(row["semkez"]).id if row.get("semkez") else None,
        type=first(*(p.get("type") for p in parts or [])),
        level=level(row.get("levels") or []),
        ects=row.get("credits"),
        lecturers=[_person(p) for p in lecturers or []],
        url=row.get("vvz_url") or VVZ,
        fetched_at=now(),
        source_freshness="daily",
        **_texts(row),
    )


def semester(code: str) -> Semester:
    """One semester key from ``misc/semesters``."""
    ref = from_semkez(code)
    return Semester(
        id=ref.id,
        uni="eth",
        label=ref.label,
        start_year=ref.start_year,
        term=ref.term,
        native_code=code,
    )
