"""FHNW semester codes ('26HS', '27FS') and the search request body."""

import re
from typing import Any

from swiss_courses_mcp.core.models import Semester
from swiss_courses_mcp.core.semesters import SemesterRef, parse_semester

FACET = "translated_SemesterId"


def facet_value(semester: str) -> dict[str, str]:
    """'2026-fall' -> the semester facet value the API matches on (both labels needed)."""
    ref = parse_semester(semester)
    if ref.term == "fall":
        years = f"{ref.calendar_year}/{ref.calendar_year + 1}"
        en, de, code = f"Autumn Semester {years}", f"Herbstsemester {years}", "HS"
    else:
        en, code = f"Spring Semester {ref.calendar_year}", "FS"
        de = f"Frühlingssemester {ref.calendar_year}"
    value = f"{ref.calendar_year % 100:02d}{code}"
    return {"displayValueEnglish": en, "displayValueGerman": de, "value": value}


def search_body(text: str, semester: str, limit: int) -> dict[str, Any]:
    """Request body for ``POST /api/search``."""
    facet = {"name": FACET, "values": [facet_value(semester)]}
    return {
        "searchQuery": {"searchText": text, "facetQuery": [facet]},
        "pagingQuery": {"skip": 0, "take": limit},
    }


def from_code(code: str) -> SemesterRef:
    """'26HS' -> fall 2026, '27FS' -> spring 2027."""
    return SemesterRef(2000 + int(code[:2]), "fall" if code.endswith("HS") else "spring")


def semesters(facets: dict[str, Any]) -> list[Semester]:
    """Semester facet values, newest first."""
    groups = [f for f in facets.get("facetResults") or [] if f.get("name") == FACET]
    codes = [v["value"] for g in groups for v in g["values"]]
    refs = [(c, from_code(c)) for c in codes if re.fullmatch(r"\d{2}[HF]S", c)]
    refs.sort(key=lambda pair: (pair[1].calendar_year, pair[1].term == "fall"), reverse=True)
    return [
        Semester(
            id=r.id, uni="fhnw", label=r.label, start_year=r.start_year, term=r.term, native_code=c
        )
        for c, r in refs
    ]
