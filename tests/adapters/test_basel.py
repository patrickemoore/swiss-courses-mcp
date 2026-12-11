import httpx
import respx

from swiss_courses_mcp.adapters.basel import BASE, DIRECTORY, BaselAdapter
from tests.adapters.helpers import fetcher, query, text_fixture


@respx.mock
async def test_search_parses_result_table() -> None:
    route = respx.get(DIRECTORY).mock(
        return_value=httpx.Response(200, text=text_fixture("unibas/search.html"))
    )
    (course,) = await BaselAdapter(fetcher()).search(query(semester="2027-spring"))
    assert route.calls.last.request.url.params["periode"] == "2026005"
    assert (course.id, course.code, course.ects) == ("unibas:303176", "55664-01", 2.0)
    assert course.lecturers == ["Ada Example", "Bo Sample"]


@respx.mock
async def test_details_drop_emails_and_read_dates() -> None:
    respx.get(DIRECTORY).mock(
        return_value=httpx.Response(200, text=text_fixture("unibas/detail.html"))
    )
    course = await BaselAdapter(fetcher()).get_course("303176")
    assert (course.code, course.type, course.ects) == ("55664-01", "Block course", 2.0)
    assert course.title == "Hands-on Introduction to Medical Robotics Hardware"
    assert (course.semester, course.languages) == ("2026-fall", ["en"])
    assert course.lecturers == ["Ada Example", "Bo Sample"]
    assert course.programme == ["Doctorate Biomedical Engineering", "Master Robotics"]
    assert course.schedule
    assert course.schedule[0].start == "09.00"
    assert course.assessment == "continuous assessment"


@respx.mock
async def test_details_without_heading() -> None:
    respx.get(DIRECTORY).mock(return_value=httpx.Response(200, text="<h2>Odd</h2>"))
    course = await BaselAdapter(fetcher()).get_course("1")
    assert (course.title, course.code, course.semester) == ("Odd", None, None)


@respx.mock
async def test_semesters_and_programmes() -> None:
    respx.get(DIRECTORY).mock(
        return_value=httpx.Response(200, text=text_fixture("unibas/search.html"))
    )
    tree = {
        "title": "Root",
        "objid": 1,
        "children": [{"title": "Faculty", "objid": 2, "children": [{"title": "Deep", "objid": 3}]}],
    }
    respx.get(f"{BASE}/tree/tree_2026004_en.json").mock(return_value=httpx.Response(200, json=tree))
    adapter = BaselAdapter(fetcher())
    assert [s.id for s in await adapter.list_semesters()] == ["2027-spring", "2026-fall"]
    (root,) = await adapter.list_programmes("2026-fall")
    assert (root.title, root.children[0].title, root.children[0].children) == (
        "Root",
        "Faculty",
        [],
    )
