import httpx
import pytest
import respx

from swiss_courses_mcp.adapters.hesso import HESSOAdapter
from swiss_courses_mcp.adapters.hesso.mapping import programme_url
from tests.adapters.helpers import fetcher, query, text_fixture

PAGE = "tx_wnghesformation_listprogram[paginatedprograms][currentPage]"


def _mock() -> respx.Route:
    page2 = respx.get(programme_url("mse"), params={PAGE: "2"}).mock(
        return_value=httpx.Response(200, text=text_fixture("hesso/mse-2.html"))
    )
    respx.get(programme_url("mse")).mock(
        return_value=httpx.Response(200, text=text_fixture("hesso/mse-1.html"))
    )
    respx.get(programme_url("mls")).mock(
        return_value=httpx.Response(200, text=text_fixture("hesso/mls-1.html"))
    )
    return page2


@respx.mock
async def test_search_walks_pages_and_filters_terms() -> None:
    page2 = _mock()
    adapter = HESSOAdapter(fetcher())
    (mse,) = await adapter.search(query("entrepreneurship", "2027-spring"))
    assert page2.call_count == 1
    assert (mse.id, mse.code, mse.type) == (
        "hesso:mse-CM_Entrepr",
        "CM_Entrepr",
        "Contextual module",
    )
    assert mse.title == "Corporate management and entrepreneurship"
    assert mse.url == "https://moodle.msengineering.ch/report/dbextend/?key=CM_Entrepr"
    spring = await adapter.search(query("process", "2027-spring"))
    assert [c.native_id for c in spring] == ["mse-CM_ComplPro", "mls-S03"]
    fall = await adapter.search(query("proj", "2026-fall"))
    assert [c.native_id for c in fall] == ["mse-PA", "mse-PI", "mls-X02"]


@respx.mock
async def test_get_course_reads_credits_and_location() -> None:
    _mock()
    course = await HESSOAdapter(fetcher()).get_course("mls-S01")
    assert (course.title, course.ects, course.level) == (
        "Process Chemistry and Development",
        4.0,
        "master",
    )
    assert course.description == "HEIA-FR (Fribourg)\nAutumn"
    assert course.programme == ["Master of Science in Life Sciences (MLS)"]
    assert course.source_freshness == "daily"


@respx.mock
async def test_get_course_unknown() -> None:
    _mock()
    adapter = HESSOAdapter(fetcher())
    with pytest.raises(LookupError):
        await adapter.get_course("mse-NOPE")
    with pytest.raises(LookupError):
        await adapter.get_course("xyz-TM")


@respx.mock
async def test_cards_without_link_or_heading() -> None:
    html = (
        '<div class="card"><div class="header"><h4>X1</h4></div></div>'
        '<div class="card"><div class="header"></div></div>'
    )
    respx.get(programme_url("mse")).mock(return_value=httpx.Response(200, text=html))
    course = await HESSOAdapter(fetcher()).get_course("mse-X1")
    assert (course.title, course.url) == ("X1", programme_url("mse"))


@respx.mock
async def test_semesters_and_health() -> None:
    route = respx.get(programme_url("mse")).mock(return_value=httpx.Response(200, text=""))
    adapter = HESSOAdapter(fetcher())
    semesters = await adapter.list_semesters()
    assert len(semesters) == 4
    assert semesters[0].term == "fall"
    assert await adapter.health() == "ok"
    route.mock(return_value=httpx.Response(503))
    assert (await HESSOAdapter(fetcher()).health()).startswith("error: HTTPStatusError")
