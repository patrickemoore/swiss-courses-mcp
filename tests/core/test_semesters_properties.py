"""Property tests: every semester id round-trips, and any spelling of it parses the same."""

from datetime import date

from hypothesis import given
from hypothesis import strategies as st

from swiss_courses_mcp.core.semesters import SemesterRef, current_semester, parse_semester

years = st.integers(min_value=2000, max_value=2099)
terms = st.sampled_from(["fall", "spring"])
CODES = {"fall": ["HS", "hs", "Autumn", "fall"], "spring": ["FS", "fs", "Spring", "SS"]}


@given(years, terms)
def test_id_round_trips(year: int, term: str) -> None:
    ref = parse_semester(f"{year}-{term}")
    assert parse_semester(ref.id) == ref
    assert ref.start_year in {year, year - 1}


@given(years, terms, st.data())
def test_university_codes_parse_to_the_same_semester(
    year: int, term: str, data: st.DataObject
) -> None:
    code = data.draw(st.sampled_from(CODES[term]))
    spelled = data.draw(st.sampled_from([f"{code}{year}", f"{code} {year}", f"{year}_{code}"]))
    assert parse_semester(spelled) == parse_semester(f"{year}-{term}")


@given(st.dates(min_value=date(2000, 1, 1), max_value=date(2099, 12, 31)))
def test_current_semester_is_this_or_last_year(today: date) -> None:
    ref = current_semester(today)
    assert isinstance(ref, SemesterRef)
    assert ref.start_year in {today.year, today.year - 1}
