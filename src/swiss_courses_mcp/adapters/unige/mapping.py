"""Map UNIGE teachings onto the common schema."""

from datetime import datetime
from typing import Any

from swiss_courses_mcp.core.models import Course, Level, Semester, Session, Term
from swiss_courses_mcp.core.semesters import SemesterRef
from swiss_courses_mcp.core.text import first, html_to_text

Row = dict[str, Any]
PAGE = "https://pgc.unige.ch/main/teachings/details"
LEVELS: dict[str, Level] = {"bachelor": "bachelor", "master": "master", "doctorat": "phd"}
TERMS: dict[str, Term] = {"automne": "fall", "printemps": "spring"}


def terms(row: Row) -> set[Term]:
    """Terms in which any activity is given; empty when unknown or annual."""
    found = {(a.get("periodicity") or "").lower() for a in row.get("activities") or []}
    return {TERMS[p] for p in found if p in TERMS}


def given_in(row: Row, term: Term) -> bool:
    """Check that not every activity is is explicitly in the other term."""
    known = terms(row)
    return not known or term in known


def semester_of(row: Row) -> str:
    """Pick the teaching's semester (fall when annual or unknown)."""
    year = int(row["academicalYear"])
    term: Term = "spring" if terms(row) == {"spring"} else "fall"
    return SemesterRef(year + (1 if term == "spring" else 0), term).id


def _session(slot: Row) -> Session:
    def hhmm(h: int | None, m: int | None) -> str | None:
        return None if h is None else f"{h:02d}:{m or 0:02d}"

    room = " ".join(p.strip() for p in (slot.get("building"), slot.get("room")) if p and p.strip())
    return Session(
        weekday=slot.get("day"),
        start=hhmm(slot.get("startHour"), slot.get("startMinutes")),
        end=hhmm(slot.get("endHour"), slot.get("endMinutes")),
        room=room or None,
        rhythm=slot.get("frequency"),
    )


def _activity_fields(acts: list[Row], *, detailed: bool) -> dict[str, Any]:
    people = [
        t.get("displayFirstAndLastNameNoNull")
        for a in acts
        for t in a.get("activityTeachers") or []
    ]
    slots = [s for a in acts for s in a.get("courses") or [] if s.get("day")]
    return {
        "title_en": first(*(a.get("englishTitle") for a in acts)),
        "type": first(*(a.get("type") for a in acts)),
        "languages": sorted({a["codeLanguage"].lower() for a in acts if a.get("codeLanguage")}),
        "lecturers": list(dict.fromkeys(p for p in people if p)),
        "schedule": [_session(s) for s in slots] or None,
        "description": html_to_text(first(*(a.get("comment") for a in acts))) if detailed else None,
        "assessment": first(*(a.get("evaluation") for a in acts)),
    }


def teaching(row: Row, semester: str, fetched: datetime, *, detailed: bool = False) -> Course:
    """One teaching with its activities."""
    return Course(
        uni="unige",
        id=f"unige:{row['resId']}",
        native_id=row["resId"],
        code=row.get("code"),
        title=row.get("title") or row["code"],
        semester=semester,
        level=LEVELS.get((row.get("studyLevel") or "").lower()),
        ects=row.get("credits"),
        faculty=row.get("facultyLabel"),
        url=f"{PAGE}/{row['resId']}",
        fetched_at=fetched,
        source_freshness="live",
        **_activity_fields(row.get("activities") or [], detailed=detailed),
    )


def semesters(year: int) -> list[Semester]:
    """Fall and spring of the academic year starting in ``year``."""
    refs = (SemesterRef(year, "fall"), SemesterRef(year + 1, "spring"))
    return [
        Semester(
            id=r.id, uni="unige", label=r.label, start_year=year, term=r.term, native_code=str(year)
        )
        for r in refs
    ]
