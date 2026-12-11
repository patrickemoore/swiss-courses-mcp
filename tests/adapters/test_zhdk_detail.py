import httpx
import respx

from swiss_courses_mcp.adapters.zhdk import ZHdKAdapter
from swiss_courses_mcp.adapters.zhdk.pages import BASE, url
from swiss_courses_mcp.core.models import Course
from tests.adapters.helpers import fetcher, fixture, text_fixture


def _detail(lessons: object, page: str) -> respx.Route:
    route = respx.get(BASE)
    route.side_effect = lambda request: (
        httpx.Response(200, json=lessons)
        if "ajax_tab[coursetabs]" in request.url.params
        else httpx.Response(200, text=page)
    )
    return route


async def _audio_lab() -> tuple[Course, respx.Route]:
    route = _detail(fixture("zhdk/lessons.json"), text_fixture("zhdk/detail.html"))
    return await ZHdKAdapter(fetcher()).get_course("319942"), route


@respx.mock
async def test_details_request_page_then_lessons() -> None:
    course, route = await _audio_lab()
    assert str(route.calls[0].request.url) == url(course_id="319942")
    lessons = route.calls[1].request.url
    assert (lessons.params["semester_id"], lessons.params["course_id"]) == ("266846", "319942")
    assert course.schedule
    first = course.schedule[0]
    assert (first.weekday, first.dates, first.start, first.end) == (
        "Mo",
        ["19.10.2026"],
        "08:00",
        "18:00",
    )
    assert first.room == "ICST Kompositionsstudio ZT 3.D02"


@respx.mock
async def test_details_fields() -> None:
    course, _ = await _audio_lab()
    assert (course.title, course.code, course.type) == (
        "Audio Lab",
        "MKT-2KTM-3SDE-23.26H.001",
        "Moduldurchführung",
    )
    assert (course.semester, course.ects, course.languages) == ("2026-fall", 3.0, ["en", "de"])
    assert (course.lecturers, course.faculty) == (["Ada Example"], "Master Composition and Theory")
    assert course.programme
    assert course.programme[0].startswith("Major-Minor-Studienmodell > Musik > ")
    assert (course.description or "").startswith("Im Workshop")
    assert (course.assessment or "").startswith("Aktive Teilnahme")


@respx.mock
async def test_bare_page_without_semester_or_table() -> None:
    route = _detail({"content": "<td width='150'>tba</td>"}, "<p>empty</p>")
    course = await ZHdKAdapter(fetcher()).get_course("1")
    assert (course.title, course.semester, course.code, course.schedule) == ("1", None, None, None)
    assert "semester_id" not in route.calls[1].request.url.params
