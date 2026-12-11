"""Search the cached module list: free text and the semester a module is offered in."""

import re

from swiss_courses_mcp.core.models import Course, Semester, Term
from swiss_courses_mcp.core.semesters import SemesterRef

TERM_WORDS: dict[Term, str] = {"fall": "herbst", "spring": "frühjahr"}
NATIVE_TERMS: dict[Term, str] = {"fall": "HS", "spring": "FS"}


def offered_in(course: Course, term: Term) -> bool:
    """'Frühjahrssemester' -> spring; 'Alle 4 Semester' or no information -> either term."""
    rhythm = (course.schedule[0].rhythm or "") if course.schedule else ""
    named = [t for t, word in TERM_WORDS.items() if word in rhythm.lower()]
    return not named or term in named


def _haystack(course: Course) -> str:
    parts = [course.code, course.title, course.description, *course.lecturers]
    return " ".join(p for p in parts if p).lower()


def matches(course: Course, text: str) -> bool:
    """Every word of ``text`` occurs in the module's code, title, description or lecturers."""
    haystack = _haystack(course)
    return all(word in haystack for word in re.findall(r"\w+", text.lower()))


def rank(course: Course, text: str) -> int:
    """0 when the title contains the whole query, 1 otherwise."""
    return 0 if text.lower().strip() in course.title.lower() else 1


def semester(ref: SemesterRef) -> Semester:
    """Build a computed semester; native codes follow the Swiss 'HS26' / 'FS27' convention."""
    return Semester(
        id=ref.id,
        uni="unidistance",
        label=ref.label,
        start_year=ref.start_year,
        term=ref.term,
        native_code=f"{NATIVE_TERMS[ref.term]}{ref.calendar_year % 100:02d}",
    )
