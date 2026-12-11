import httpx
import pytest
import respx

from swiss_courses_mcp.adapters.epfl import INDEX_URL, EPFLAdapter
from swiss_courses_mcp.adapters.epfl.records import COURSEBOOK
from tests.adapters.helpers import fetcher, query, text_fixture


def mock_index() -> None:
    respx.get(INDEX_URL).mock(
        return_value=httpx.Response(200, text=text_fixture("epfl/index.json"))
    )


@respx.mock
async def test_search_matches_words_in_semester() -> None:
    mock_index()
    (course,) = await EPFLAdapter(fetcher()).search(query("Machine LEARNING"))
    assert (course.id, course.code, course.semester) == (
        "epfl:machine-learning-CS-433",
        "CS-433",
        "2026-fall",
    )
    assert (course.level, course.ects, course.faculty) == ("master", 8.0, "IN")
    assert course.programme == ["Computer Science", "Data Science"]
    assert course.url == COURSEBOOK + "machine-learning-CS-433"


@respx.mock
async def test_search_folds_accents_and_marks_mixed_levels() -> None:
    mock_index()
    (course,) = await EPFLAdapter(fetcher()).search(query("ANALYSE i", semester="2026-fall"))
    assert (course.code, course.level, course.languages) == ("MATH-101(e)", "mixed", ["fr"])
    assert await EPFLAdapter(fetcher()).search(query("deep learning")) == []


@respx.mock
async def test_semesters_come_from_the_index() -> None:
    mock_index()
    semesters = await EPFLAdapter(fetcher()).list_semesters()
    assert [(s.id, s.native_code) for s in semesters] == [
        ("2026-fall", "2026-2027 autumn"),
        ("2027-spring", "2026-2027 spring"),
    ]


@respx.mock
async def test_details_from_coursebook() -> None:
    respx.get(COURSEBOOK + "machine-learning-CS-433").mock(
        return_value=httpx.Response(200, text=text_fixture("epfl/coursebook.html"))
    )
    course = await EPFLAdapter(fetcher()).get_course("machine-learning-CS-433")
    assert (course.title, course.code, course.ects) == ("Machine learning", "CS-433", 8.0)
    assert (course.semester, course.type, course.languages) == ("2026-fall", "mandatory", ["en"])
    assert course.lecturers == ["Example Ada", "Sample Bo"]
    assert course.programme == ["Computer Science", "Data Science"]
    assert course.description == (
        "Machine learning methods are central in many sciences.\n\n"
        "Regression and classification.\nNeural networks."
    )
    assert (course.prerequisites, course.objectives) == (
        "REQUIRED COURSES\nLinear Algebra",
        "Define the main concepts.",
    )
    assert (course.assessment, course.source_freshness) == ("Written final exam", "live")


async def test_details_rejects_paths() -> None:
    with pytest.raises(ValueError, match="Not an EPFL coursebook id"):
        await EPFLAdapter(fetcher()).get_course("../admin")
