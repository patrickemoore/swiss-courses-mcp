import json
from pathlib import Path

import httpx
import pytest
import respx

from swiss_courses_mcp.adapters.epfl import index, studyplan
from swiss_courses_mcp.core.html import parse
from tests.adapters.helpers import fetcher, text_fixture

SITE = studyplan.SITE


def mock_site() -> None:
    respx.get(url__regex=rf"{SITE}/studyplan/en/[a-z_]+/$").mock(
        return_value=httpx.Response(200, text=text_fixture("epfl/cycle.html"))
    )
    respx.get(url__regex=rf"{SITE}/studyplan/en/[a-z_]+/[a-z-]+/$").mock(
        return_value=httpx.Response(200, text=text_fixture("epfl/programme.html"))
    )


def test_rows_read_semester_columns() -> None:
    rows = studyplan.rows(parse(text_fixture("epfl/programme.html")))
    assert [(r["code"], r["terms"]) for r in rows] == [
        ("CS-433", ["fall"]),
        ("EE-559", ["spring"]),
        ("CS-599", ["fall", "spring"]),
    ]
    assert (rows[0]["lecturers"], rows[0]["ects"], rows[0]["section"]) == (
        ["Example", "Sample"],
        8.0,
        "IN",
    )


def test_programme_links_and_heading() -> None:
    links = studyplan.programme_links(parse(text_fixture("epfl/cycle.html")), "master")
    assert links == [
        f"{SITE}/studyplan/en/master/computer-science/",
        f"{SITE}/studyplan/en/master/data-science/",
    ]
    tree = parse(text_fixture("epfl/programme.html"))
    assert (studyplan.academic_year(tree), studyplan.programme_name(tree)) == (
        2026,
        "Computer Science",
    )
    assert studyplan.column_term("Specialisations") is None


@respx.mock
async def test_build_merges_plans() -> None:
    mock_site()
    data = await index.build(fetcher())
    by_code = {c["code"]: c for c in data["courses"]}  # type: ignore[attr-defined]
    assert by_code["CS-599"]["semesters"] == ["2026-fall", "2027-spring"]
    assert by_code["CS-433"]["levels"] == ["bachelor", "master"]
    assert by_code["CS-433"]["programmes"] == ["Computer Science"]


@respx.mock
async def test_add_programme_skips_pages_without_a_year() -> None:
    respx.get(f"{SITE}/x/").mock(return_value=httpx.Response(200, text="<main><h2>Old</h2></main>"))
    found: dict[str, index.Entry] = {}
    await index.add_programme(fetcher(), f"{SITE}/x/", "master", found)
    assert found == {}


@respx.mock
async def test_main_writes_json_and_refuses_empty(tmp_path: Path) -> None:
    mock_site()
    out = tmp_path / "epfl-index.json"
    await index.main(out, fetcher())
    assert len(json.loads(out.read_text(encoding="utf-8"))["courses"]) == 3
    respx.get(url__regex=rf"{SITE}/studyplan/en/[a-z_]+/[a-z-]+/$").mock(
        return_value=httpx.Response(200, text="<main><h2>X 2026-27</h2></main>")
    )
    with pytest.raises(SystemExit, match="empty"):
        await index.main(out, fetcher())
