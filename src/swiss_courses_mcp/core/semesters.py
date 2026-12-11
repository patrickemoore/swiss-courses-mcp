"""Parse and format the normalised semester ids ('2026-fall', '2027-spring')."""

import re
from dataclasses import dataclass
from datetime import date

from swiss_courses_mcp.core.models import Term

_PATTERNS: tuple[tuple[str, Term], ...] = (
    (r"^(\d{4})-?(fall|autumn|hs|as|herbst)$", "fall"),
    (r"^(fall|autumn|hs|as|herbst)-?(\d{4})$", "fall"),
    (r"^(\d{4})-?(spring|fs|ss|fruehling)$", "spring"),
    (r"^(spring|fs|ss|fruehling)-?(\d{4})$", "spring"),
)
SPRING_START_MONTH = 2
FALL_START_MONTH = 8


@dataclass(frozen=True)
class SemesterRef:
    """A semester independent of any university's own coding."""

    calendar_year: int
    term: Term

    @property
    def start_year(self) -> int:
        """Year the academic year starts (spring 2027 belongs to 2026/27)."""
        return self.calendar_year if self.term == "fall" else self.calendar_year - 1

    @property
    def id(self) -> str:
        """Normalised id such as '2026-fall'."""
        return f"{self.calendar_year}-{self.term}"

    @property
    def label(self) -> str:
        """Human label such as 'Fall 2026'."""
        return f"{self.term.capitalize()} {self.calendar_year}"


def parse_semester(raw: str) -> SemesterRef:
    """Parse '2026-fall', 'HS2026', 'FS27', 'spring 2027' and similar."""
    text = re.sub(r"[\s_/]+", "-", raw.strip().lower())
    text = re.sub(r"^(hs|fs|as|ss)-?(\d{2})$", r"\g<1>20\2", text)
    for pattern, term in _PATTERNS:
        match = re.match(pattern, text)
        if match:
            year = next(g for g in match.groups() if g.isdigit())
            return SemesterRef(int(year), term)
    msg = f"Unrecognised semester {raw!r}; use e.g. '2026-fall' or '2027-spring'."
    raise ValueError(msg)


def current_semester(today: date) -> SemesterRef:
    """Return the semester running on ``today`` (January counts as the previous fall)."""
    if today.month < SPRING_START_MONTH:
        return SemesterRef(today.year - 1, "fall")
    if today.month < FALL_START_MONTH:
        return SemesterRef(today.year, "spring")
    return SemesterRef(today.year, "fall")
