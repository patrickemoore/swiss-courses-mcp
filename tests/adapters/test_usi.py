from datetime import UTC, datetime

import httpx
import respx

from swiss_courses_mcp.adapters.usi import BASE, USIAdapter
from swiss_courses_mcp.core.semesters import current_semester
from tests.adapters.helpers import fetcher, query, text_fixture


@respx.mock
async def test_search_filters_by_semester() -> None:
    respx.get(BASE).mock(return_value=httpx.Response(200, text=text_fixture("usi/search.html")))
    (course,) = await USIAdapter(fetcher()).search(query())
    assert (course.id, course.semester) == ("usi:35278363", "2026-fall")
    assert course.lecturers == ["Example A.", "Sample B."]
    spring = await USIAdapter(fetcher()).search(query(semester="2027-spring"))
    assert [c.native_id for c in spring] == ["35278146"]


@respx.mock
async def test_details() -> None:
    respx.get(f"{BASE}/35278363").mock(
        return_value=httpx.Response(200, text=text_fixture("usi/detail.html"))
    )
    course = await USIAdapter(fetcher()).get_course("35278363")
    assert (course.title, course.ects, course.semester) == (
        "Machine Learning (MSc)",
        6.0,
        "2026-fall",
    )
    assert (course.languages, course.lecturers) == (["en"], ["Example A.", "Sample B."])
    assert course.description == "Introductory course to machine learning."
    assert course.assessment == "Written exam."


@respx.mock
async def test_semesters_and_health() -> None:
    route = respx.get(BASE).mock(return_value=httpx.Response(200, text=""))
    adapter = USIAdapter(fetcher())
    found = await adapter.list_semesters()
    assert found[0].start_year == current_semester(datetime.now(UTC).date()).start_year
    assert len(found) == 4
    assert await adapter.health() == "ok"
    route.mock(return_value=httpx.Response(503))
    adapter = USIAdapter(fetcher())
    assert (await adapter.health()).startswith("error: HTTPStatusError")
