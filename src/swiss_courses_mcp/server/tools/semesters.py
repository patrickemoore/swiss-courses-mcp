"""Tool: list_semesters."""

from typing import Any

from mcp.server.mcpserver import MCPServer

from swiss_courses_mcp.catalogue import Catalogue
from swiss_courses_mcp.server.tools import tool
from swiss_courses_mcp.server.tools.dump import dump


def register(server: MCPServer, catalogue: Catalogue) -> None:
    """Register the tool on ``server``."""

    @tool(server, "List semesters")
    async def list_semesters(university: str) -> dict[str, Any]:
        """List the semesters a university's catalogue offers, with native codes."""
        semesters = await catalogue.get(university).list_semesters()
        return {"semesters": [dump(s) for s in semesters]}
