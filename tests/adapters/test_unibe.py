import httpx
import pytest
import respx

from swiss_courses_mcp.adapters.unibe import BASE, SEARCH_PAGE, UnibeAdapter
from tests.adapters.helpers import fetcher, query, text_fixture

AJAX = f"{SEARCH_PAGE}?5-1.0-veranstaltungenForm-googleSucheContainer-searchVeranstaltungButton"


def mock_form() -> respx.Route:
    page = text_fixture("unibe/veranstaltungen.html")
    return respx.get(SEARCH_PAGE).mock(return_value=httpx.Response(200, text=page))


def mock_search() -> respx.Route:
    xml = text_fixture("unibe/search.xml")
    return respx.post(AJAX).mock(return_value=httpx.Response(200, text=xml))


@respx.mock
async def test_search_replays_the_ajax_form_and_filters_semester() -> None:
    mock_form()
    route = mock_search()
    found = await UnibeAdapter(fetcher()).search(query())
    request = route.calls.last.request
    assert request.headers["Wicket-Ajax-BaseURL"] == "veranstaltungen?5-1"
    assert b"freitextSucheRadioChoice=1" in request.content
    assert [c.id for c in found] == ["unibe:26420-HS2026-0", "unibe:442173-HS2026-0"]
    first = found[0]
    assert (first.code, first.semester, first.ects, first.languages) == (
        "26420",
        "2026-fall",
        6.0,
        ["en"],
    )
    assert first.lecturers == ["Prof. Dr. Sample Bo", "Dr. Test Cy"]
    assert first.programme == ["Sociology"]
    assert first.url.endswith("kurzansicht?stammNr=26420&semester=HS2026&lfdNr=0")


@respx.mock
async def test_older_semesters_search_everything() -> None:
    mock_form()
    route = mock_search()
    assert await UnibeAdapter(fetcher()).search(query(semester="2025-fall")) == []
    assert b"freitextSucheRadioChoice=2" in route.calls.last.request.content


@respx.mock
async def test_expired_session_is_retried_once_then_fails() -> None:
    route = respx.get(SEARCH_PAGE).mock(
        side_effect=[httpx.Response(200, text="logged out"), httpx.Response(200, text="still")]
    )
    with pytest.raises(RuntimeError, match="expected page"):
        await UnibeAdapter(fetcher()).list_semesters()
    assert route.call_count == 2


@respx.mock
async def test_semesters_span_the_searchable_range() -> None:
    mock_form()
    semesters = await UnibeAdapter(fetcher()).list_semesters()
    assert [s.id for s in semesters] == [
        "2024-fall",
        "2025-spring",
        "2025-fall",
        "2026-spring",
        "2026-fall",
        "2027-spring",
    ]
    assert semesters[-1].native_code == "FS2027"


@respx.mock
async def test_details_from_short_form() -> None:
    page = text_fixture("unibe/kurzansicht.html")
    route = respx.get(f"{BASE}/kurzansicht").mock(return_value=httpx.Response(200, text=page))
    course = await UnibeAdapter(fetcher()).get_course("442173-HS2026-0")
    assert route.calls.last.request.url.params["stammNr"] == "442173"
    assert (course.title, course.type, course.ects) == ("Machine Learning", "Lecture", 5.0)
    assert course.lecturers == ["Prof. Dr. Example Ada"]
    assert (course.assessment, course.programme) == ("Written exam", ["Computer Science"])
    assert course.description is not None
    assert course.description.startswith("This course covers")


async def test_details_reject_malformed_ids() -> None:
    with pytest.raises(ValueError, match="442173-HS2026-0"):
        await UnibeAdapter(fetcher()).get_course("442173")
