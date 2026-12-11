from datetime import date

import pytest

from swiss_courses_mcp.core.semesters import SemesterRef, current_semester, parse_semester


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("2026-fall", "2026-fall"),
        ("HS26", "2026-fall"),
        ("fall 2026", "2026-fall"),
        ("FS2027", "2027-spring"),
        ("2027 spring", "2027-spring"),
        ("as_2026", "2026-fall"),
    ],
)
def test_parse_accepts_common_spellings(raw: str, expected: str) -> None:
    assert parse_semester(raw).id == expected


def test_parse_rejects_garbage() -> None:
    with pytest.raises(ValueError, match="Unrecognised semester"):
        parse_semester("next term")


def test_start_year_and_label() -> None:
    spring = SemesterRef(2027, "spring")
    assert (spring.start_year, spring.label) == (2026, "Spring 2027")
    assert SemesterRef(2026, "fall").start_year == 2026


@pytest.mark.parametrize(
    ("day", "expected"),
    [
        (date(2027, 1, 15), "2026-fall"),
        (date(2027, 3, 1), "2027-spring"),
        (date(2026, 12, 11), "2026-fall"),
    ],
)
def test_current_semester(day: date, expected: str) -> None:
    assert current_semester(day).id == expected
