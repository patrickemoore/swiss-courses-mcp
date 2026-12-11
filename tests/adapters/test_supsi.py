import httpx
import respx

from swiss_courses_mcp.adapters.supsi import BASE, SUPSIAdapter
from tests.adapters.helpers import fetcher, query, text_fixture


def _mock_site() -> respx.Route:
    respx.get(f"{BASE}/bachelor").mock(
        return_value=httpx.Response(200, text=text_fixture("supsi/bachelor.html"))
    )
    respx.get(f"{BASE}/master").mock(
        return_value=httpx.Response(200, text=text_fixture("supsi/master.html"))
    )
    respx.get(f"{BASE}/bachelor-ingegneria-informatica").mock(
        return_value=httpx.Response(200, text=text_fixture("supsi/programme-bachelor.html"))
    )
    respx.get(f"{BASE}/bachelor-economia-aziendale").mock(return_value=httpx.Response(404))
    respx.get(f"{BASE}/bachelor-sostenibilita-e-transizione-sistemica").mock(
        return_value=httpx.Response(200, text=text_fixture("supsi/programme-bachelor.html"))
    )
    return respx.get(f"{BASE}/master-insegnamento-tedesco-secondario-1").mock(
        return_value=httpx.Response(200, text=text_fixture("supsi/programme-master.html"))
    )


@respx.mock
async def test_search_filters_by_title_and_term() -> None:
    master = _mock_site()
    adapter = SUPSIAdapter(fetcher())
    fall = await adapter.search(query("data science", semester="2026-fall"))
    assert [c.id for c in fall] == ["supsi:data-science-m-d4209p-"]
    spring = await adapter.search(query("DATA science", semester="2027-spring"))
    assert [c.native_id for c in spring] == ["data-science-m-d4209-"]
    (course,) = spring
    assert (course.ects, course.level, course.languages) == (3.0, "bachelor", ["it"])
    assert course.programme == ["Bachelor of Science in Ingegneria informatica"]
    assert (course.semester, course.type) == ("2027-spring", "Tempo Pieno (TP)")
    assert master.call_count == 1


@respx.mock
async def test_search_merges_shared_modules_and_reads_masters() -> None:
    _mock_site()
    adapter = SUPSIAdapter(fetcher())
    (algebra,) = await adapter.search(query("algebra", semester="2027-spring"))
    assert algebra.url == f"{BASE}/w/algebra-lineare-1-m-b1202-"
    (german,) = await adapter.search(query("einführung sprachwissenschaft"))
    assert (german.native_id, german.level) == (
        "einführung-in-die-sprachwissenschaft-ma_sm_tede_20-",
        "master",
    )
    assert await adapter.search(query("einfuhrung", limit=1))


@respx.mock
async def test_module_details() -> None:
    route = respx.get(f"{BASE}/w/algebra-lineare-1-m-b1202-").mock(
        return_value=httpx.Response(200, text=text_fixture("supsi/module.html"))
    )
    course = await SUPSIAdapter(fetcher()).get_course("algebra-lineare-1-m-b1202-")
    assert route.called
    assert (course.title, course.code, course.ects) == ("Algebra lineare 1", "M-B1202", 6.0)
    assert (course.languages, course.lecturers) == (["it"], ["Ada Example"])
    assert len(course.programme or []) == 4
    assert (course.objectives or "").startswith("Conoscenza")
    assert (course.description, course.source_freshness) == (None, "live")


@respx.mock
async def test_module_details_with_presentation_and_speakers() -> None:
    respx.get(f"{BASE}/w/economia-e-istituzioni-em_004-").mock(
        return_value=httpx.Response(200, text=text_fixture("supsi/module-rich.html"))
    )
    course = await SUPSIAdapter(fetcher()).get_course("economia-e-istituzioni-em_004-")
    assert (course.code, course.ects) == ("EM_004", 4.0)
    assert course.lecturers[:2] == ["Ada Example", "Bo Sample"]
    assert len(course.lecturers) == 5
    assert course.description
    assert course.description.startswith("Lo scopo del modulo")


@respx.mock
async def test_bare_module_page() -> None:
    respx.get(f"{BASE}/w/x-").mock(return_value=httpx.Response(200, text="<p>empty</p>"))
    course = await SUPSIAdapter(fetcher()).get_course("x-")
    assert (course.title, course.code, course.programme, course.lecturers) == ("x-", None, None, [])


@respx.mock
async def test_semesters_and_health() -> None:
    route = respx.get(f"{BASE}/bachelor")
    route.mock(return_value=httpx.Response(200, text="<p></p>"))
    adapter = SUPSIAdapter(fetcher())
    semesters = await adapter.list_semesters()
    assert len(semesters) == 4
    assert {s.term for s in semesters} == {"fall", "spring"}
    assert await adapter.health() == "ok"
    route.mock(return_value=httpx.Response(503))
    assert (await SUPSIAdapter(fetcher()).health()).startswith("error: HTTPStatusError")
