"""Tools: search and fetch, in the shape ChatGPT connectors and deep research expect."""

import json
from typing import Any

from mcp.server.mcpserver import MCPServer

from swiss_courses_mcp.catalogue import Catalogue
from swiss_courses_mcp.server.tools import tool
from swiss_courses_mcp.server.tools.course import split_key
from swiss_courses_mcp.server.tools.dump import dump
from swiss_courses_mcp.server.tools.search import run_search


async def search_results(catalogue: Catalogue, query: str) -> dict[str, Any]:
    """Current-semester search reduced to id, title and url."""
    found = await run_search(catalogue, query)
    results = [
        {"id": c.id, "title": f"{c.title} ({c.uni.upper()})", "url": c.url} for c in found.courses
    ]
    return {"results": results}


async def fetch_document(catalogue: Catalogue, key: str) -> dict[str, Any]:
    """One course as a ChatGPT document."""
    uni, native = split_key("", key)
    course = dump(await catalogue.get(uni).get_course(native))
    return {
        "id": key,
        "title": course["title"],
        "text": json.dumps(course, ensure_ascii=False, indent=1),
        "url": course["url"],
        "metadata": {"university": uni, "semester": course.get("semester")},
    }


def register(server: MCPServer, catalogue: Catalogue) -> None:
    """Register both tools on ``server``."""

    @tool(server, "Search courses (ChatGPT)")
    async def search(query: str) -> dict[str, Any]:
        """Search every Swiss catalogue for the current semester; ids go to fetch."""
        return await search_results(catalogue, query)

    @tool(server, "Fetch a course (ChatGPT)")
    async def fetch(id: str) -> dict[str, Any]:  # noqa: A002 - name fixed by ChatGPT's spec
        """Full details of one course by the id search returned, e.g. 'uzh:50934197'."""
        return await fetch_document(catalogue, id)
