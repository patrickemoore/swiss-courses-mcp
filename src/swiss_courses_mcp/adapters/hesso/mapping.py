"""Map HES-SO Master module cards onto the common schema."""

import re
from datetime import datetime

from swiss_courses_mcp.adapters.hesso.pages import Module
from swiss_courses_mcp.core.html import number
from swiss_courses_mcp.core.models import Course, Term

TERMS: dict[str, Term] = {"autumn": "fall", "fall": "fall", "spring": "spring"}
CREDITS = re.compile(r"^\d+(?:[.,]\d+)?\s+(?:credits?|ECTS)$", re.IGNORECASE)
TYPES = {
    "CM": "Contextual module",
    "FTP": "Fundamental theoretical principles",
    "TSM": "Technical-scientific module",
    "MA": "In-depth module",
}


def native_id(module: Module) -> str:
    """'mse-FTP_Alg', 'mls-S01': programme key, a dash, the module code."""
    return f"{module.programme}-{module.code}"


def terms(module: Module) -> set[Term]:
    """Terms named on the card ('Autumn', 'Spring', 'Autumn/Spring'); empty when unknown."""
    words = re.findall(r"[a-z]+", " ".join(module.details).lower())
    return {TERMS[w] for w in words if w in TERMS}


def matches(module: Module, words: list[str]) -> bool:
    """Every query word occurs in the code, title or card text."""
    haystack = " ".join((module.code, module.title, *module.details)).lower()
    return all(w in haystack for w in words)


def course(module: Module, semester: str | None, fetched: datetime) -> Course:
    """One card as a Course; the URL is the published module description."""
    points = next((d for d in module.details if CREDITS.match(d)), None)
    rest = [d for d in module.details if d != points]
    return Course(
        uni="hesso",
        id=f"hesso:{native_id(module)}",
        native_id=native_id(module),
        code=module.code,
        title=module.title,
        semester=semester,
        type=TYPES.get(module.code.split("_")[0]),
        level="master",
        ects=number(points),
        programme=[NAMES[module.programme]],
        description="\n".join(rest) or None,
        url=module.link or programme_url(module.programme),
        fetched_at=fetched,
        source_freshness="daily",
    )


def programme_url(key: str) -> str:
    """Public listing page of one programme's modules."""
    return f"https://www.hes-so.ch/en/master/hes-so-master/programmes/{PATHS[key]}"


PATHS = {"mse": "engineering-mse/modules-mse", "mls": "life-sciences/mls-modules"}
NAMES = {
    "mse": "Master of Science in Engineering (MSE)",
    "mls": "Master of Science in Life Sciences (MLS)",
}
