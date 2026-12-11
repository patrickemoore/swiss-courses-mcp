"""Normalised filters applied after an adapter returns, so all universities behave alike."""

from swiss_courses_mcp.core.models import Course
from swiss_courses_mcp.core.query import SearchQuery


def matches(course: Course, query: SearchQuery) -> bool:
    """Check that ``course`` passes the language, level and ECTS filters."""
    if query.language and course.languages and query.language not in course.languages:
        return False
    if query.level and course.level and course.level not in (query.level, "mixed"):
        return False
    if query.ects_min is not None and (course.ects or 0) < query.ects_min:
        return False
    return not (query.ects_max is not None and (course.ects or 0) > query.ects_max)


def relevance(course: Course, text: str) -> int:
    """Crude score: query words found in the title count most, then in the code."""
    words = [w for w in text.lower().split() if w]
    title = f"{course.title} {course.title_en or ''}".lower()
    code = (course.code or "").lower()
    score = sum(3 for w in words if w in title) + sum(1 for w in words if w in code)
    return score + (5 if text.lower() in title else 0)
