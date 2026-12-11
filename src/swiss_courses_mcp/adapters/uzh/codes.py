"""UZH semester codes: academic year start plus '003' (fall) or '004' (spring)."""

from swiss_courses_mcp.core.models import Term
from swiss_courses_mcp.core.semesters import SemesterRef, parse_semester

PERIODS: dict[Term, str] = {"fall": "003", "spring": "004"}
UI = "https://studentservices.uzh.ch/uzh/anonym/vvz/index.html"


def native(semester: str) -> tuple[str, str]:
    """'2027-spring' -> ('2026', '004')."""
    ref = parse_semester(semester)
    return str(ref.start_year), PERIODS[ref.term]


def from_native(year: str, period: str) -> SemesterRef:
    """('2026', '004') -> spring 2027."""
    term: Term = "fall" if period == PERIODS["fall"] else "spring"
    return SemesterRef(int(year) + (1 if term == "spring" else 0), term)


def page_url(year: str, period: str, module: str) -> str:
    """Public catalogue page of a module."""
    return f"{UI}#/details/{year}/{period}/SM/{module}"
