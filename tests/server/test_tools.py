from typing import Any

import httpx
import pytest
from mcp.server.mcpserver.exceptions import ToolError

from swiss_courses_mcp.catalogue import Catalogue
from swiss_courses_mcp.server.app import build_server


async def call(catalogue: Catalogue, name: str, **arguments: Any) -> dict[str, Any]:
    result = await build_server(catalogue).call_tool(name, arguments)
    assert not getattr(result, "is_error", False), result
    structured = getattr(result, "structured_content", None)
    assert isinstance(structured, dict)
    return structured


async def test_every_tool_is_read_only_and_titled(catalogue: Catalogue) -> None:
    tools = await build_server(catalogue).list_tools()
    for t in tools:
        assert t.annotations is not None, t.name
        assert t.annotations.read_only_hint, t.name
        assert t.title, t.name
        assert t.annotations.title == t.title, t.name
        assert len(t.name) <= 64, t.name


async def test_list_universities(catalogue: Catalogue) -> None:
    plain = await call(catalogue, "list_universities")
    assert plain["universities"][0]["adapterStatus"] == "not checked"
    checked = await call(catalogue, "list_universities", check_health=True)
    assert [u["adapterStatus"][:5] for u in checked["universities"]] == ["ok", "ok", "error"]


async def test_list_semesters(catalogue: Catalogue) -> None:
    found = await call(catalogue, "list_semesters", university="alpha")
    assert found["semesters"][0]["startYear"] == 2026


async def test_search_courses(catalogue: Catalogue) -> None:
    found = await call(
        catalogue, "search_courses", query="Machine", semester="HS26", language="EN", ects_min=5
    )
    assert found["query"]["language"] == "en"
    assert [c["id"] for c in found["courses"]] == ["alpha:1"]
    assert found["errors"][0]["uni"] == "gamma"


@pytest.mark.parametrize(("uni", "course_id"), [("beta", "9"), ("", "beta:9")])
async def test_get_course(catalogue: Catalogue, uni: str, course_id: str) -> None:
    found = await call(catalogue, "get_course", university=uni, course_id=course_id)
    assert found["title"] == "Intro to Machine Learning"


@pytest.mark.parametrize(
    ("name", "arguments", "message"),
    [
        ("list_programmes", {"university": "alpha"}, "does not publish"),
        ("list_semesters", {"university": "hsg"}, "Unknown university"),
        ("search_courses", {"query": "x", "semester": "soon"}, "Unrecognised semester"),
        ("get_course", {"university": "alpha", "course_id": "404"}, "catalogue failed"),
    ],
)
async def test_expected_failures_reach_the_model(
    catalogue: Catalogue, name: str, arguments: dict[str, Any], message: str
) -> None:
    with pytest.raises(ToolError, match=message):
        await build_server(catalogue).call_tool(name, arguments)


async def test_chatgpt_search_and_fetch(catalogue: Catalogue) -> None:
    found = await call(catalogue, "search", query="machine")
    assert found["results"][0]["title"] == "Machine Learning (ALPHA)"
    doc = await call(catalogue, "fetch", id="alpha:1")
    assert doc["metadata"]["university"] == "alpha"
    assert '"ects": 6.0' in doc["text"]


async def test_favicon_route_serves_the_icon(catalogue: Catalogue) -> None:
    app = build_server(catalogue).streamable_http_app(stateless_http=True)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t") as c:
        response = await c.get("/favicon.ico")
    assert (response.status_code, response.headers["content-type"]) == (200, "image/png")
    assert response.content.startswith(b"\x89PNG")
