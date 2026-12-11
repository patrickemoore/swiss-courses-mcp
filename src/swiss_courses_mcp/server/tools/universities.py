"""Tool: list_universities."""

import asyncio
from typing import Any

from mcp.server.mcpserver import MCPServer

from swiss_courses_mcp.adapters.base import Adapter
from swiss_courses_mcp.catalogue import Catalogue
from swiss_courses_mcp.server.tools import tool
from swiss_courses_mcp.server.tools.dump import dump


async def describe(adapter: Adapter, *, check: bool) -> dict[str, Any]:
    """Coverage and (optionally) live health of one adapter."""
    status = await adapter.health() if check else "not checked"
    return {
        "id": adapter.id,
        "name": adapter.name,
        "languages": list(adapter.languages),
        "freshness": adapter.freshness,
        "capabilities": dump(adapter.capabilities),
        "adapterStatus": status,
    }


def register(server: MCPServer, catalogue: Catalogue) -> None:
    """Register the tool on ``server``."""

    @tool(server, "List universities")
    async def list_universities(check_health: bool = False) -> dict[str, Any]:  # noqa: FBT001, FBT002
        """List covered universities with capabilities and data freshness.

        Set check_health to true to probe every catalogue live (slower).
        """
        adapters = catalogue.adapters.values()
        found = await asyncio.gather(*(describe(a, check=check_health) for a in adapters))
        return {"universities": list(found)}
