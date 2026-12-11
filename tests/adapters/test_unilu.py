import httpx
import respx

from swiss_courses_mcp.adapters.unilu import BASE, UniluAdapter
from swiss_courses_mcp.adapters.unilu.detail import level
from swiss_courses_mcp.adapters.unilu.pages import unilu_semester
from tests.adapters.helpers import fetcher, query, text_fixture


def mock_semesters() -> respx.Route:
    return respx.get(f"{BASE}/details", params={}).mock(
        return_value=httpx.Response(200, text=text_fixture("unilu/details_empty.html"))
    )


@respx.mock
async def test_semesters_skip_unknown_options() -> None:
    mock_semesters()
    found = await UniluAdapter(fetcher()).list_semesters()
    assert [(s.id, s.native_code) for s in found] == [
        ("2026-fall", "HS26"),
        ("2026-spring", "FS26"),
        ("2025-fall", "HS25"),
    ]


@respx.mock
async def test_search_sends_title_and_semester_code() -> None:
    mock_semesters()
    route = respx.get(f"{BASE}/search").mock(
        return_value=httpx.Response(200, text=text_fixture("unilu/search.html"))
    )
    first, second = await UniluAdapter(fetcher()).search(query())
    assert route.calls.last.request.url.params["Semester"] == "HS26"
    assert route.calls.last.request.url.params["Titel"] == "machine learning"
    assert (first.id, first.semester, first.type, first.lecturers) == (
        "unilu:HS261722",
        "2026-fall",
        "WOS",
        ["Example"],
    )
    assert second.title.endswith("Key Models, & Coding")
    assert second.lecturers == []


@respx.mock
async def test_search_unoffered_semester_sends_nothing() -> None:
    mock_semesters()
    route = respx.get(f"{BASE}/search")
    assert await UniluAdapter(fetcher()).search(query(semester="2027-spring")) == []
    assert not route.called


@respx.mock
async def test_details() -> None:
    respx.get(f"{BASE}/details", params={"code": "HS261041"}).mock(
        return_value=httpx.Response(200, text=text_fixture("unilu/details.html"))
    )
    course = await UniluAdapter(fetcher()).get_course("HS261041")
    assert (course.title, course.code, course.semester) == (
        "Supervised Machine Learning",
        "HS261041",
        "2026-fall",
    )
    assert (course.level, course.ects, course.languages) == ("master", 3.0, ["en"])
    assert course.lecturers == ["Dr. Example Ada", "Prof. Sample Bo"]
    assert course.url == "https://portal.unilu.ch/details?code=HS261041"
    assert course.schedule is not None
    (slot,) = course.schedule
    assert (slot.weekday, slot.start, slot.end, slot.room) == ("Fr", "08:15", "14:00", "3.B52")
    assert course.objectives == "1) Prepare data with R.\n2) Apply methods."


def test_levels_and_semester_labels() -> None:
    assert level("Bachelor, Master") == "mixed"
    assert level(None) is None
    assert unilu_semester("Frühjahrssemester 2027") is not None
    assert unilu_semester("FS27") == unilu_semester("Frühjahrssemester 2027")
    assert unilu_semester("Archiv") is None
