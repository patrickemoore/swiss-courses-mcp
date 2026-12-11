import httpx
import respx

from swiss_courses_mcp.adapters.eth import API, ETHAdapter
from swiss_courses_mcp.adapters.eth.mapping import level
from tests.adapters.helpers import fetcher, fixture, query


@respx.mock
async def test_search_keeps_requested_semester() -> None:
    route = respx.get(f"{API}/v0/search").mock(
        return_value=httpx.Response(200, json=fixture("eth/search.json"))
    )
    courses = await ETHAdapter(fetcher()).search(query())
    assert route.calls.last.request.url.params["q"] == "machine learning y:2026 s:hs"
    (course,) = courses
    assert (course.id, course.semester, course.level, course.ects) == (
        "eth:205718",
        "2026-fall",
        "mixed",
        3,
    )
    assert course.languages == ["en"]
    assert course.source_freshness == "daily"


@respx.mock
async def test_spring_query_operator() -> None:
    route = respx.get(f"{API}/v0/search").mock(return_value=httpx.Response(200, json={}))
    assert await ETHAdapter(fetcher()).search(query(semester="2027-spring")) == []
    assert route.calls.last.request.url.params["q"].endswith("y:2027 s:fs")


def mock_unit() -> None:
    respx.get(f"{API}/v1/unit/202512/get").mock(
        return_value=httpx.Response(200, json=fixture("eth/unit.json"))
    )
    respx.get(f"{API}/v1/unit/202512/lecturers").mock(return_value=httpx.Response(200, json=[7]))
    respx.get(f"{API}/v1/course/get/202512").mock(
        return_value=httpx.Response(200, json=[{"type": "lecture", "hours": 26}])
    )
    respx.get(f"{API}/v1/lecturer/get/7").mock(
        return_value=httpx.Response(
            200, json={"title": "Dr.", "name": "Ada", "surname": "Example", "id": 7}
        )
    )


@respx.mock
async def test_get_course_adds_lecturers_and_type() -> None:
    mock_unit()
    course = await ETHAdapter(fetcher()).get_course("202512")
    assert (course.lecturers, course.type, course.level) == (
        ["Dr. Ada Example"],
        "lecture",
        "master",
    )
    assert (course.description, course.objectives) == ("Content.", "Objective.")
    assert course.assessment == "session examination, written 120 minutes"
    assert course.url == "https://www.vvz.ethz.ch"


@respx.mock
async def test_semesters() -> None:
    respx.get(f"{API}/v1/misc/semesters").mock(
        return_value=httpx.Response(200, json=["2025W", "2026S", "2026W", "2027S"])
    )
    found = await ETHAdapter(fetcher()).list_semesters()
    assert [(s.id, s.start_year) for s in found][:2] == [("2027-spring", 2026), ("2026-fall", 2026)]


def test_level_unknown() -> None:
    assert level(["NDS"]) is None
