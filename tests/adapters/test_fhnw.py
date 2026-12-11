import json

import httpx
import pytest
import respx

from swiss_courses_mcp.adapters.fhnw import API, FHNWAdapter
from swiss_courses_mcp.adapters.fhnw.mapping import course
from swiss_courses_mcp.adapters.fhnw.semesters import facet_value
from tests.adapters.helpers import fetcher, fixture, query


@respx.mock
async def test_search_filters_semester_and_loads_details() -> None:
    search = respx.post(f"{API}/search").mock(
        return_value=httpx.Response(200, json=fixture("fhnw/search.json"))
    )
    respx.post(f"{API}/PlanSemesterModul/multiple").mock(
        return_value=httpx.Response(200, json=fixture("fhnw/multiple.json"))
    )
    first, second = await FHNWAdapter(fetcher()).search(query(limit=5))
    body = json.loads(search.calls.last.request.content)
    assert body["pagingQuery"] == {"skip": 0, "take": 5}
    assert body["searchQuery"]["facetQuery"][0]["values"][0]["value"] == "26HS"
    assert (first.id, first.code, first.ects) == ("fhnw:26HS_9226191", "I-B-X-0ml", 3.0)
    assert (first.semester, first.languages, first.lecturers) == (
        "2026-fall",
        ["en"],
        ["Ada Example"],
    )
    assert (first.level, first.assessment) == ("bachelor", "Leistungsnachweise gemäss Drehbuch")
    assert first.url.endswith("/detail/26HS_9226191?semester=26HS")
    assert (second.semester, second.assessment) == ("2027-spring", "Prüfung; Assignment / Arbeit")


@respx.mock
async def test_search_without_hits_skips_details() -> None:
    respx.post(f"{API}/search").mock(
        return_value=httpx.Response(200, json={"currentPageSearchResults": []})
    )
    assert await FHNWAdapter(fetcher()).search(query()) == []


@respx.mock
async def test_get_course_maps_detail() -> None:
    respx.get(f"{API}/PlanSemesterModul/26HS_9226191").mock(
        return_value=httpx.Response(200, json=fixture("fhnw/detail.json"))
    )
    found = await FHNWAdapter(fetcher()).get_course("26HS_9226191")
    assert (found.title, found.title_en, found.programme) == (
        "Machine Learning",
        None,
        ["Informatik Bachelor"],
    )
    assert found.faculty == "Hochschule für Informatik FHNW"
    assert found.description
    assert found.schedule
    assert found.schedule[0].room == "Windisch"


@respx.mock
async def test_semesters_from_facets() -> None:
    respx.post(f"{API}/search/facets").mock(
        return_value=httpx.Response(200, json=fixture("fhnw/facets.json"))
    )
    found = await FHNWAdapter(fetcher()).list_semesters()
    assert [s.id for s in found[:2]] == ["2027-spring", "2026-fall"]
    assert found[0].native_code == "27FS"


@pytest.mark.parametrize(
    ("semester", "value", "english"),
    [
        ("2026-fall", "26HS", "Autumn Semester 2026/2027"),
        ("2027-spring", "27FS", "Spring Semester 2027"),
    ],
)
def test_facet_value(semester: str, value: str, english: str) -> None:
    facet = facet_value(semester)
    assert (facet["value"], facet["displayValueEnglish"]) == (value, english)


def test_sparse_module() -> None:
    module = {
        "planSemesterModulId": "27FS_1",
        "titleEN": "Only English",
        "language": "Deutsch",
        "performanceRecords": "not json",
        "assessment": "Note 1-6",
        "moduleInstances": [{"day": "Montag", "number": "x"}],
    }
    found = course(module)
    assert (found.title, found.title_en, found.code) == ("Only English", None, None)
    assert (found.languages, found.assessment, found.ects) == (["de"], "Note 1-6", None)
    assert found.schedule
    assert found.schedule[0].weekday == "Montag"
