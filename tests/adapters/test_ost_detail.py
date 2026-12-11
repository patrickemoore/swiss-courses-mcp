import httpx
import pytest
import respx

from swiss_courses_mcp.adapters.ost import OSTAdapter
from swiss_courses_mcp.adapters.ost.mapping import BASE
from tests.adapters.helpers import fetcher, fixture


def mock_module(native_id: str, name: str) -> respx.Route:
    return respx.get(f"{BASE}/allModules/{native_id}.json").mock(
        return_value=httpx.Response(200, json=fixture(f"ost/{name}.json"))
    )


@respx.mock
async def test_get_course_maps_module_json() -> None:
    mock_module("37247_M_MsTe", "37247")
    course = await OSTAdapter(fetcher()).get_course("37247_M_MsTe")
    assert (course.id, course.code, course.ects) == ("ost:37247_M_MsTe", "M_MsTe", 4)
    assert (course.title, course.title_en) == (".Net Technologien", ".Net Technologies")
    assert (course.semester, course.languages, course.lecturers) == (
        "2026-fall",
        ["de"],
        ["Ada Example"],
    )
    assert course.type == "Vorlesung, Uebung"
    assert course.programme
    assert course.programme[0] == "Informatik"
    assert course.assessment == "Note von 1 - 6; keine Note oder Wertung; schriftlich 120 min"
    assert course.description
    assert course.objectives
    assert course.prerequisites is None


@respx.mock
async def test_get_course_placeholder_lecturer_and_prerequisites() -> None:
    mock_module("43849_M_TSM_BayMachLe", "43849")
    mock_module("41612_M_MALEA", "41612")
    adapter = OSTAdapter(fetcher())
    bayes = await adapter.get_course("43849_M_TSM_BayMachLe")
    assert (bayes.lecturers, bayes.semester) == ([], "2026-fall")
    wing = await adapter.get_course("41612_M_MALEA")
    assert (wing.semester, wing.prerequisites) == ("2027-spring", "Angewandte Programmierung")


@respx.mock
async def test_get_course_sparse_json() -> None:
    respx.get(f"{BASE}/allModules/1_X.json").mock(
        return_value=httpx.Response(
            200, json={"id": 1, "kuerzel": "X", "pruefung": [{"pruefungMue": True}]}
        )
    )
    course = await OSTAdapter(fetcher()).get_course("1_X")
    assert (course.title, course.semester, course.assessment) == ("X", None, "mündlich")
    assert (course.title_en, course.type, course.languages) == (None, None, [])


async def test_get_course_rejects_odd_ids() -> None:
    with pytest.raises(ValueError, match="37247_M_MsTe"):
        await OSTAdapter(fetcher()).get_course("../secret")
