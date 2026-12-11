from datetime import UTC, datetime

import httpx
import pytest
import respx

from swiss_courses_mcp.adapters.unidistance import PROGRAMMES, UniDistanceAdapter, index
from swiss_courses_mcp.core.models import Course, Session
from swiss_courses_mcp.core.semesters import current_semester
from tests.adapters.helpers import fetcher, query, text_fixture

FIXTURES = {"bachelor-in-mathematik": "mathematik.html", "master-in-geschichte": "geschichte.html"}


def mock_pages() -> None:
    for programme in PROGRAMMES:
        name = FIXTURES.get(programme.path.split("/")[1])
        body = text_fixture(f"unidistance/{name}") if name else "<html></html>"
        respx.get(programme.url).mock(return_value=httpx.Response(200, text=body))


@respx.mock
async def test_search_matches_text_and_term() -> None:
    mock_pages()
    adapter = UniDistanceAdapter(fetcher())
    fall = await adapter.search(query("geschichte", semester="2026-fall"))
    assert [c.native_id for c in fall] == ["854"]
    spring = await adapter.search(query("Geometry", semester="2027-spring"))
    (course,) = spring
    assert (course.id, course.code, course.type, course.semester) == (
        "unidistance:707",
        "M13",
        "Wahlmodul",
        "2027-spring",
    )
    assert not await adapter.search(query("Geometry", semester="2026-fall"))


@respx.mock
async def test_search_ranks_title_hits_first() -> None:
    mock_pages()
    found = await UniDistanceAdapter(fetcher()).search(query("example", limit=2))
    assert len(found) == 2
    titled = await UniDistanceAdapter(fetcher()).search(query("algorithmics"))
    assert titled[0].native_id == "588"


@respx.mock
async def test_get_course_reads_module() -> None:
    mock_pages()
    course = await UniDistanceAdapter(fetcher()).get_course("588")
    assert (course.title, course.ects, course.level, course.type) == (
        "Algorithmics",
        10.0,
        "bachelor",
        "Pflichtmodul",
    )
    assert (course.lecturers, course.languages) == (["Ada Example"], ["en"])
    assert course.programme == ["Bachelor in Mathematik"]
    assert course.schedule == [Session(rhythm="Frühjahrs- und Herbstsemester")]
    assert course.prerequisites == "Studierende im 1. Semester"
    assert course.description
    assert course.url.endswith("/bachelor-in-mathematik/studieninhalte#module-588")
    history = await UniDistanceAdapter(fetcher()).get_course("848")
    assert (history.type, history.level, history.lecturers) == (None, "master", ["Bo Example"])
    with pytest.raises(LookupError):
        await UniDistanceAdapter(fetcher()).get_course("1")


def test_offered_in_without_term_information() -> None:
    course = Course(
        uni="unidistance",
        id="unidistance:1",
        native_id="1",
        title="T",
        schedule=[Session(rhythm="Alle 4 Semester")],
        url="https://fernuni.ch",
        fetched_at=datetime.now(UTC),
        source_freshness="daily",
    )
    assert index.offered_in(course, "fall")
    assert index.offered_in(course.model_copy(update={"schedule": None}), "spring")


@respx.mock
async def test_semesters_programmes_and_health() -> None:
    adapter = UniDistanceAdapter(fetcher())
    semesters = await adapter.list_semesters()
    year = current_semester(datetime.now(UTC).date()).start_year
    assert semesters[0].id == f"{year}-fall"
    assert semesters[1].native_code == f"FS{(year + 1) % 100:02d}"
    programmes = await adapter.list_programmes("2026-fall")
    assert len(programmes) == len(PROGRAMMES)
    route = respx.get(PROGRAMMES[0].url).mock(return_value=httpx.Response(200, text=""))
    assert await adapter.health() == "ok"
    route.mock(return_value=httpx.Response(503))
    assert (await UniDistanceAdapter(fetcher()).health()).startswith("error")
