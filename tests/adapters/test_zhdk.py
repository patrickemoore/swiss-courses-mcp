import httpx
import pytest
import respx

from swiss_courses_mcp.adapters.zhdk import ZHdKAdapter
from swiss_courses_mcp.adapters.zhdk.pages import BASE, url
from tests.adapters.helpers import fetcher, query, text_fixture

SEARCH = text_fixture("zhdk/search.html")


def _catalogue(*, search: httpx.Response | None = None) -> respx.Route:
    route = respx.get(BASE)
    route.side_effect = lambda request: (
        search
        if search is not None and "search" in request.url.params
        else httpx.Response(200, text=SEARCH)
    )
    return route


@respx.mock
async def test_search_parses_result_list() -> None:
    route = _catalogue()
    courses = await ZHdKAdapter(fetcher()).search(query("Klang Licht", semester="HS2026"))
    sent = str(route.calls.last.request.url)
    assert sent == url(semester_id="266846", search="Klang Licht")
    assert sent.startswith(f"{BASE}?vorlesungsverzeichnis&semester_id=266846&search=Klang+Licht")
    assert [c.native_id for c in courses] == ["317188", "319942", "319282"]
    loc, audio, sing = courses
    assert loc.title == "Atelier Neue Musik: Interaktion und Live-Elektronik"
    assert (audio.id, audio.code, audio.ects) == ("zhdk:319942", "MKT-2KTM-3SDE-23.26H.001", 3.0)
    assert (audio.semester, audio.lecturers) == ("2026-fall", ["Ada Example"])
    assert sing.lecturers == ["Cy Placeholder", "Dee Dummy"]
    assert audio.url == f"{BASE}?vorlesungsverzeichnis&course_id=319942"


@respx.mock
async def test_semesters_from_selector() -> None:
    _catalogue()
    semesters = await ZHdKAdapter(fetcher()).list_semesters()
    assert [(s.id, s.native_code) for s in semesters[:3]] == [
        ("2027-spring", "266847"),
        ("2026-fall", "266846"),
        ("2026-spring", "266845"),
    ]
    assert semesters[1].start_year == 2026


@respx.mock
async def test_unknown_and_unpublished_semesters() -> None:
    _catalogue(search=httpx.Response(403, text="Login"))
    adapter = ZHdKAdapter(fetcher())
    with pytest.raises(ValueError, match="no semester"):
        await adapter.search(query(semester="2001-fall"))
    with pytest.raises(ValueError, match="not published"):
        await adapter.search(query(semester="2027-spring"))


@respx.mock
async def test_other_http_errors_propagate() -> None:
    _catalogue(search=httpx.Response(500))
    with pytest.raises(httpx.HTTPStatusError):
        await ZHdKAdapter(fetcher()).search(query())
