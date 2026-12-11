"""Tool: list_programmes."""

from datetime import UTC, datetime
from typing import Any

from mcp.server.mcpserver import MCPServer

from swiss_courses_mcp.catalogue import Catalogue
from swiss_courses_mcp.core.semesters import current_semester, parse_semester
from swiss_courses_mcp.server.tools import tool
from swiss_courses_mcp.server.tools.dump import dump


def register(server: MCPServer, catalogue: Catalogue) -> None:
    """Register the tool on ``server``."""

    @tool(server, "List programmes")
    async def list_programmes(university: str, semester: str | None = None) -> dict[str, Any]:
        """Study programmes (as a tree) where the catalogue publishes them.

        semester like '2026-fall'; defaults to the current semester.
        """
        ref = parse_semester(semester) if semester else current_semester(datetime.now(UTC).date())
        programmes = await catalogue.get(university).list_programmes(ref.id)
        return {"semester": ref.id, "programmes": [dump(p) for p in programmes]}
