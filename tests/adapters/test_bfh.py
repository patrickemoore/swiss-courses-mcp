import httpx
import pytest
import respx

from swiss_courses_mcp.adapters.bfh import CELL, PORTAL, SEARCH, BFHAdapter
from swiss_courses_mcp.adapters.bfh.detail import course, refkey
from swiss_courses_mcp.adapters.bfh.results import level
from tests.adapters.helpers import fetcher, query, text_fixture

DEPT = f"ww_i_departement_{SEARCH}"


def answer(request: httpx.Request) -> httpx.Response:
    params = request.url.params
    if params["ww_k_cell"] == "2864938558":
        return httpx.Response(200, text=text_fixture("bfh/info.xml"))
    if params["ww_k_cell"] != SEARCH:
        assert params["zz_n_refkey"] == "13918025"
        return httpx.Response(200, text=text_fixture("bfh/sections.xml"))
    if DEPT not in params:
        return httpx.Response(200, text=text_fixture("bfh/filter.xml"))
    hits = text_fixture("bfh/search.xml") if params[DEPT] == "30355" else "<cell/>"
    return httpx.Response(200, text=hits)


@respx.mock
async def test_search_asks_every_department_and_merges_plans() -> None:
    route = respx.get(CELL).mock(side_effect=answer)
    first, second = await BFHAdapter(fetcher()).search(query(text="machine"))
    searches = [c.request.url.params for c in route.calls if DEPT in c.request.url.params]
    assert len(searches) == 9
    assert searches[0][f"ww_x_periode_{SEARCH}"] == "HS4341459913"
    assert (first.id, first.code, first.level) == ("bfh:249011223553656", "BTI2012", "bachelor")
    assert first.programme == ["BSc Informatik"]
    assert (second.code, second.level, second.semester) == ("MTE7120", "master", "2026-fall")


@respx.mock
async def test_search_in_unknown_semester_is_empty() -> None:
    respx.get(CELL).mock(side_effect=answer)
    assert await BFHAdapter(fetcher()).search(query(semester="2031-fall")) == []


@respx.mock
async def test_get_course_reads_infos_and_sections() -> None:
    respx.get(CELL).mock(side_effect=answer)
    respx.get(f"{PORTAL}.htm").mock(
        return_value=httpx.Response(200, text=text_fixture("bfh/portal.html"))
    )
    found = await BFHAdapter(fetcher()).get_course("249011223553656")
    assert (found.code, found.title, found.ects) == ("BTI2012", "Principles of Machine Learning", 2)
    assert (found.type, found.lecturers, found.semester) == (
        "Wahlpflichtmodul",
        ["Bo Sample"],
        "2026-fall",
    )
    assert (found.level, found.prerequisites) == ("bachelor", "Grundlagen der Programmierung")
    assert found.description
    assert found.description.startswith("Das Modul")
    assert found.assessment
    assert found.assessment.startswith("Erfahrungsnachweis (E)")


@respx.mock
async def test_semesters_newest_first() -> None:
    respx.get(CELL).mock(side_effect=answer)
    found = await BFHAdapter(fetcher()).list_semesters()
    assert [s.id for s in found[:2]] == ["2028-spring", "2027-fall"]
    assert found[-1].native_code == "HS4064409529"


def test_refkey_missing() -> None:
    with pytest.raises(ValueError, match="no longer lists"):
        refkey("<html></html>")


def test_sparse_sheet() -> None:
    found = course("7", "<title>Gültig ab 01.02.2027</title>", "<rubriques></rubriques>")
    assert (found.title, found.semester, found.ects, found.description) == (
        "Gültig ab 01.02.2027",
        "2027-spring",
        None,
        None,
    )
    assert course("8", "", "").semester is None


@pytest.mark.parametrize(
    ("programmes", "expected"),
    [([], None), (["BSc A", "MSc B"], "mixed"), (["MAS C"], "master")],
)
def test_level(programmes: list[str], expected: str | None) -> None:
    assert level(programmes) == expected
