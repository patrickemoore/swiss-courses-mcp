import httpx
import respx

from swiss_courses_mcp.adapters.ost import OSTAdapter
from swiss_courses_mcp.adapters.ost.index import level, semesters
from swiss_courses_mcp.adapters.ost.mapping import BASE
from tests.adapters.helpers import fetcher, query, text_fixture


def mock_index() -> respx.Route:
    return respx.get(f"{BASE}/").mock(
        return_value=httpx.Response(200, text=text_fixture("ost/index.html"))
    )


@respx.mock
async def test_search_fall_keeps_modules_run_in_the_semester() -> None:
    mock_index()
    courses = await OSTAdapter(fetcher()).search(query())
    assert [c.code for c in courses] == [
        "M_TSM_BayMachLe",
        "M_FTP_MachLe",
        "M_MLDS",
        "M_TSM_CompVis",
        "M_TuIT_EVA_PBML",
        "M_ML",
    ]
    first = courses[0]
    assert (first.id, first.semester, first.level) == (
        "ost:43849_M_TSM_BayMachLe",
        "2026-fall",
        "master",
    )
    assert first.url == f"{BASE}/allModules/43849_M_TSM_BayMachLe.html"
    assert (courses[2].level, courses[2].source_freshness) == ("bachelor", "daily")


@respx.mock
async def test_search_spring_and_limit() -> None:
    mock_index()
    adapter = OSTAdapter(fetcher())
    courses = await adapter.search(query(semester="2027-spring"))
    assert [c.code for c in courses] == [
        "M_FTP_MachLe",
        "M_MALEA",
        "M_TSM_MachLeData",
        "M_TuIT_MLOp2",
        "M_MathFML",
    ]
    assert courses[-1].level is None
    assert len(await adapter.search(query(semester="2027-spring", limit=2))) == 2


@respx.mock
async def test_list_semesters() -> None:
    mock_index()
    found = await OSTAdapter(fetcher()).list_semesters()
    assert [(s.id, s.native_code) for s in found] == [
        ("2027-spring", "FS/27"),
        ("2026-fall", "HS/26"),
        ("2026-spring", "FS/26"),
        ("2025-fall", "HS/25"),
    ]
    assert found[0].start_year == 2026


def test_periods_and_levels() -> None:
    assert [r.id for r in semesters("WS/05  - HS/06")] == ["2005-fall", "2006-fall"]
    assert [r.id for r in semesters("FS/19 - HS/20")] == [
        "2019-spring",
        "2019-fall",
        "2020-spring",
        "2020-fall",
    ]
    assert semesters("nicht durchgeführt") == []
    assert (level("MSE-Zentral"), level("MG WM Wahlmodule"), level("")) == ("master", None, None)
