import httpx
import respx

from swiss_courses_mcp.adapters.unige import API, UNIGEAdapter
from tests.adapters.helpers import fetcher, fixture, query


def mock_find() -> respx.Route:
    return respx.get(f"{API}/teachings/find").mock(
        return_value=httpx.Response(200, json=fixture("unige/find.json"))
    )


@respx.mock
async def test_search_keeps_fall_and_unknown_terms() -> None:
    route = mock_find()
    courses = await UNIGEAdapter(fetcher()).search(query())
    assert route.calls.last.request.url.params["searchTerm"] == "machine learning"
    assert [c.native_id for c in courses] == ["2026-14M080", "2026-X1"]
    ml = courses[0]
    assert (ml.title_en, ml.level, ml.languages) == ("Machine Learning", "master", ["en", "fr"])
    assert ml.lecturers == ["Bo Sample"]
    assert ml.schedule
    assert ml.schedule[0].model_dump(exclude_none=True) == {
        "weekday": "Lundi",
        "start": "10:15",
        "end": "12:00",
        "room": "Uni Dufour U600",
        "rhythm": "hebdo",
    }
    assert courses[1].level == "phd"


@respx.mock
async def test_search_spring() -> None:
    mock_find()
    courses = await UNIGEAdapter(fetcher()).search(query(semester="2027-spring"))
    assert [c.native_id for c in courses] == ["2026-223O341", "2026-X1"]


@respx.mock
async def test_get_course_infers_semester() -> None:
    row = fixture("unige/find.json")["_data"][0]
    respx.get(f"{API}/teachings/2026-223O341").mock(return_value=httpx.Response(200, json=row))
    course = await UNIGEAdapter(fetcher()).get_course("2026-223O341")
    assert (course.semester, course.description) == ("2027-spring", "plus d'info")
    assert course.url == "https://pgc.unige.ch/main/teachings/details/2026-223O341"
    assert course.schedule is None


@respx.mock
async def test_semesters_cover_recent_years() -> None:
    respx.get(f"{API}/academical-years").mock(
        return_value=httpx.Response(200, json=fixture("unige/years.json"))
    )
    found = await UNIGEAdapter(fetcher()).list_semesters()
    assert [s.id for s in found[:2]] == ["2026-fall", "2027-spring"]
    assert len(found) == 6
