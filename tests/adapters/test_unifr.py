import httpx
import respx

from swiss_courses_mcp.adapters.unifr import BASE, CONNECTOR, UnifrAdapter
from tests.adapters.helpers import fetcher, query, text_fixture


def mock_index() -> None:
    respx.get(f"{BASE}/en/").mock(
        return_value=httpx.Response(200, text=text_fixture("unifr/index.html"))
    )


@respx.mock
async def test_search_posts_form_with_semester() -> None:
    mock_index()
    route = respx.post(CONNECTOR).mock(
        return_value=httpx.Response(200, text=text_fixture("unifr/getlist.html"))
    )
    (course,) = await UnifrAdapter(fetcher()).search(query())
    assert b"semestres=254" in route.calls.last.request.content
    assert (course.id, course.code, course.level) == ("unifr:132257", "UE-EEP.00517", "master")
    assert course.title == "Advanced Topics in Data Analytics and Machine Learning"
    assert (course.type, course.lecturers, course.languages) == (
        "Cours bloc",
        ["Example Ada"],
        ["en"],
    )


@respx.mock
async def test_search_unknown_semester_sends_no_filter() -> None:
    mock_index()
    route = respx.post(CONNECTOR).mock(return_value=httpx.Response(200, text=""))
    assert await UnifrAdapter(fetcher()).search(query(semester="2030-fall")) == []
    assert b"semestres" not in route.calls.last.request.content


@respx.mock
async def test_details() -> None:
    respx.get(f"{BASE}/en/course.html").mock(
        return_value=httpx.Response(200, text=text_fixture("unifr/course.html"))
    )
    course = await UnifrAdapter(fetcher()).get_course("132257")
    assert (course.code, course.semester, course.level) == ("UE-EEP.00517", "2026-fall", "master")
    assert course.lecturers == ["Example Ada", "Sample Bo"]
    assert (course.objectives, course.assessment) == ("Build models.", "Project")
