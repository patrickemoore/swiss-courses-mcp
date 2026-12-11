"""Tool: get_course."""

from typing import Any

from mcp.server.mcpserver import MCPServer

from swiss_courses_mcp.catalogue import Catalogue
from swiss_courses_mcp.server.tools import tool
from swiss_courses_mcp.server.tools.dump import dump


def split_key(university: str, course_id: str) -> tuple[str, str]:
    """Accept 'uzh' + '123' or a combined 'uzh:123' id."""
    if ":" in course_id:
        prefix, _, rest = course_id.partition(":")
        return prefix, rest
    return university, course_id


def register(server: MCPServer, catalogue: Catalogue) -> None:
    """Register the tool on ``server``."""

    @tool(server, "Get course details")
    async def get_course(university: str, course_id: str) -> dict[str, Any]:
        """Full details for one course, always fetched live from the source.

        course_id is the id returned by search_courses (e.g. 'uzh:50934197').
        """
        uni, native = split_key(university, course_id)
        return dump(await catalogue.get(uni).get_course(native))
