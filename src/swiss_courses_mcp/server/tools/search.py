"""Tool: search_courses."""

from datetime import UTC, datetime
from typing import Any

from mcp.server.mcpserver import MCPServer

from swiss_courses_mcp.catalogue import Catalogue
from swiss_courses_mcp.core.models import Level
from swiss_courses_mcp.core.query import SearchQuery, SearchResult
from swiss_courses_mcp.core.semesters import SemesterRef, current_semester, parse_semester
from swiss_courses_mcp.server.tools import tool
from swiss_courses_mcp.server.tools.dump import dump


def semester_or_current(semester: str | None) -> SemesterRef:
    """Parse ``semester``, defaulting to the one running today."""
    return parse_semester(semester) if semester else current_semester(datetime.now(UTC).date())


async def run_search(
    catalogue: Catalogue, query: str, universities: list[str] | None = None, **filters: object
) -> SearchResult:
    """Normalise the arguments and fan the search out."""
    raw_semester = filters.pop("semester", None)
    semester = semester_or_current(raw_semester if isinstance(raw_semester, str) else None).id
    language = filters.pop("language", None)
    clean = {k: v for k, v in filters.items() if v is not None}
    if isinstance(language, str):
        clean["language"] = language.lower()
    request = SearchQuery.model_validate({"text": query.strip(), "semester": semester, **clean})
    return await catalogue.search(request, universities)


def register(server: MCPServer, catalogue: Catalogue) -> None:
    """Register the tool on ``server``."""

    @tool(server, "Search courses")
    async def search_courses(  # noqa: PLR0913, PLR0917 - MCP tools take named arguments
        query: str,
        universities: list[str] | None = None,
        semester: str | None = None,
        language: str | None = None,
        level: Level | None = None,
        ects_min: float | None = None,
        ects_max: float | None = None,
        limit: int = 20,
    ) -> dict[str, Any]:
        """Search Swiss university course catalogues live, in parallel.

        Semester like '2026-fall' (default: current). Per-university failures go in errors.
        """
        args = {k: v for k, v in locals().items() if k != "catalogue"}  # the tool's own args
        return dump(await run_search(catalogue, **args))
