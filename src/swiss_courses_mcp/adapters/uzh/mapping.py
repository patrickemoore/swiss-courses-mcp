"""Map UZH OData records onto the common schema."""

from typing import Any

from swiss_courses_mcp.adapters.base import now
from swiss_courses_mcp.adapters.uzh import codes
from swiss_courses_mcp.core.models import Course, Semester, Session
from swiss_courses_mcp.core.text import html_to_text, language_codes

Row = dict[str, Any]


def _course(module: str, semester: str, **fields: Any) -> Course:  # noqa: ANN401
    year, period = codes.native(semester)
    return Course(
        uni="uzh",
        id=f"uzh:{semester}:{module}",
        native_id=module,
        semester=semester,
        url=codes.page_url(year, period, module),
        fetched_at=now(),
        source_freshness="live",
        **fields,
    )


def search_hit(row: Row, semester: str) -> Course:
    """One ``SMSearch`` row."""
    return _course(
        row["ObjectId"],
        semester,
        code=row.get("ObjectAbbreviation"),
        title=row.get("ObjectNameText") or row["ObjectId"],
        ects=float(row["Points"]) if row.get("Points") else None,
        type=row.get("CategoryText") or None,
        faculty=row.get("OShortText") or None,
    )


def _results(row: Row, key: str) -> list[Row]:
    value = row.get(key) or {}
    return list(value.get("results", [])) if isinstance(value, dict) else []


def _person(row: Row) -> str:
    return " ".join(p for p in (row.get("Title"), row.get("FirstName"), row.get("LastName")) if p)


def _session(event: Row) -> Session:
    return Session(rhythm=event.get("ScheduleText") or None, room=event.get("RoomText") or None)


def details(row: Row, semester: str) -> Course:
    """One ``SmDetailsSet`` record with its expansions."""
    programmes = {p["CgHighText"] for p in _results(row, "Partof") if p.get("CgHighText")}
    return _course(
        row["SmObjId"],
        semester,
        code=row.get("SmShort"),
        title=row.get("SmText") or row["SmObjId"],
        ects=float(row["Points"]) if row.get("Points") else None,
        type=row.get("CategoryText") or None,
        faculty=row.get("OrgText") or None,
        languages=language_codes(html_to_text(row.get("LanguageDescription"))),
        lecturers=[_person(p) for p in _results(row, "Responsible")],
        programme=sorted(programmes) or None,
        schedule=[_session(e) for e in _results(row, "Events")] or None,
        description=html_to_text(row.get("CommonDescription")),
        prerequisites=html_to_text(row.get("PrerequisitesDescription")),
        assessment=html_to_text(row.get("TestsDescription")),
    )


def semester(row: Row) -> Semester:
    """One ``SemesterSet`` row."""
    ref = codes.from_native(row["PiqYear"], row["PiqSession"])
    native = f"{row['PiqYear']}/{row['PiqSession']}"
    return Semester(
        id=ref.id,
        uni="uzh",
        label=row.get("Text") or ref.label,
        start_year=ref.start_year,
        term=ref.term,
        native_code=native,
    )
