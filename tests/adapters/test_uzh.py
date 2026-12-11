import httpx
import respx

from swiss_courses_mcp.adapters.uzh import UZHAdapter, api
from tests.adapters.helpers import fetcher, fixture, query


@respx.mock
async def test_search_maps_hits_and_sends_semester_filter() -> None:
    route = respx.get(f"{api.V4}/SMSearch").mock(
        return_value=httpx.Response(200, json=fixture("uzh/smsearch.json"))
    )
    courses = await UZHAdapter(fetcher()).search(query(semester="2027-spring", limit=5))
    sent = route.calls.last.request.url.params
    assert sent["$filter"] == "AcademicYear eq '2026' and AcademicPeriod eq '004'"
    assert sent["$search"] == '"machine learning"'
    first, second = courses
    assert (first.id, first.code, first.ects, first.faculty) == (
        "uzh:2027-spring:50464762",
        "02SMPRM1_30",
        6.0,
        "RWF",
    )
    assert first.url.endswith("#/details/2026/004/SM/50464762")
    assert (second.ects, second.type) == (None, None)


@respx.mock
async def test_get_course_reads_details() -> None:
    route = respx.get(url__startswith=f"{api.V2}/SmDetailsSet(").mock(
        return_value=httpx.Response(200, json=fixture("uzh/details.json"))
    )
    course = await UZHAdapter(fetcher()).get_course("2026-fall:50464762")
    assert "PiqSession='003'" in str(route.calls.last.request.url)
    assert course.languages == ["de"]
    assert course.lecturers == ["Prof. Dr. Ada Example"]
    assert course.programme == ["Biomedical Ethics and Law"]
    assert course.description == "Es werden folgende Themen behandelt:\n\n* Rechtsquellen & Normen"
    assert course.schedule
    assert course.schedule[0].rhythm == "irregular"
    assert course.ects == 6.0


@respx.mock
async def test_semesters() -> None:
    respx.get(f"{api.V2}/SemesterSet").mock(
        return_value=httpx.Response(200, json=fixture("uzh/semesters.json"))
    )
    found = await UZHAdapter(fetcher()).list_semesters()
    assert [(s.id, s.native_code, s.start_year) for s in found] == [
        ("2027-spring", "2026/004", 2026),
        ("2026-fall", "2026/003", 2026),
    ]
