import asyncio

import httpx
import pytest
import respx

from swiss_courses_mcp.adapters.unine import UnineAdapter
from swiss_courses_mcp.adapters.unine.index import PAGES, CourseIndex
from swiss_courses_mcp.adapters.unine.plans import DATA
from tests.adapters.helpers import FIXTURES, fetcher, fixture, query

LATIN1 = {"content-type": "text/html; charset=iso-8859-1"}


def mock_site() -> respx.Route:
    for plan in ("344", "5117"):
        respx.get(f"{DATA}/plans2026-2027/plan_{plan}_2026-2027.html").mock(
            return_value=httpx.Response(
                200, content=(FIXTURES / f"unine/plan_{plan}.html").read_bytes(), headers=LATIN1
            )
        )
    respx.get(f"{DATA}/plans2026-2027/plan_9_2026-2027.html").respond(404)
    return respx.get(PAGES).mock(return_value=httpx.Response(200, json=fixture("unine/pages.json")))


@respx.mock
async def test_search_matches_words_without_accents() -> None:
    mock_site()
    adapter = UnineAdapter(fetcher())
    (course,) = await adapter.search(query("mathematiques appliquees", semester="2027-spring"))
    assert (course.id, course.title, course.ects) == (
        "unine:5ST1004",
        "Mathématiques appliquées 2",
        6,
    )
    assert (course.level, course.faculty) == ("bachelor", "Faculty of Science")
    assert course.lecturers == ["A. Example", "B. SAMPLE"]
    assert course.url == f"{DATA}/plans2026-2027/plan_2026-2027_5ST1004.pdf"


@respx.mock
async def test_course_in_two_plans_lists_both_programmes() -> None:
    mock_site()
    course = await UnineAdapter(fetcher()).get_course("5en1014")
    assert course.semester == "2026-fall"
    assert course.programme == ["Bachelor en Science des données", "Master en finance"]
    assert course.assessment == "écrit"


@respx.mock
async def test_unknown_course() -> None:
    mock_site()
    with pytest.raises(KeyError, match="NOPE"):
        await UnineAdapter(fetcher()).get_course("NOPE")


@respx.mock
async def test_semesters_from_plan_folders() -> None:
    route = mock_site()
    semesters = await UnineAdapter(fetcher()).list_semesters()
    assert [s.id for s in semesters] == ["2026-fall", "2027-spring"]
    assert semesters[1].native_code == "2026-2027"
    assert route.calls.last.request.url.params["per_page"] == "100"


@respx.mock
async def test_slow_build_times_out_but_keeps_running() -> None:
    gate = asyncio.Event()

    async def slow(_: httpx.Request) -> httpx.Response:
        await gate.wait()
        return httpx.Response(200, json=[])

    respx.get(PAGES).mock(side_effect=slow)
    index = CourseIndex(fetcher())
    with pytest.raises(TimeoutError, match="still being built"):
        await index.courses(wait=0.01)
    gate.set()
    assert await index.courses() == {}


@respx.mock
async def test_failed_or_stale_build_is_retried() -> None:
    now = [0.0]
    respx.get(PAGES).mock(side_effect=[httpx.Response(500), httpx.Response(200, json=[])])
    index = CourseIndex(fetcher(), clock=lambda: now[0])
    with pytest.raises(httpx.HTTPStatusError):
        await index.courses()
    assert await index.courses() == {}
    first = index._task
    now[0] = 2 * 86400.0
    assert await index.courses() == {}
    assert index._task is not first
