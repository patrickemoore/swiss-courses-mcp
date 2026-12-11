"""End to end: JSON-RPC over streamable HTTP against the real server app."""

import json
from collections.abc import Mapping
from typing import Any, cast

import httpx
import pytest

from swiss_courses_mcp.catalogue import Catalogue
from swiss_courses_mcp.server.app import PUBLIC, build_server

pytestmark = pytest.mark.e2e
Params = Mapping[str, object]
HEADERS = {"Accept": "application/json, text/event-stream", "Content-Type": "application/json"}
INIT = {
    "protocolVersion": "2025-06-18",
    "capabilities": {},
    "clientInfo": {"name": "e2e", "version": "1"},
}
SEARCH = {
    "name": "search_courses",
    "arguments": {"query": "machine learning", "semester": "2026-fall"},
}


async def rpc(client: httpx.AsyncClient, method: str, params: Params) -> dict[str, Any]:
    """Send one JSON-RPC request and return its result from the event stream."""
    body = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}
    response = await client.post("/mcp", json=body, headers=HEADERS)
    response.raise_for_status()
    data = next(line for line in response.text.splitlines() if line.startswith("data:"))
    return cast("dict[str, Any]", json.loads(data.removeprefix("data:"))["result"])


async def exchange(catalogue: Catalogue) -> list[dict[str, Any]]:
    """Initialize, list tools and search, through the server's real ASGI app."""
    server = build_server(catalogue)
    app = server.streamable_http_app(stateless_http=True, transport_security=PUBLIC)
    transport = httpx.ASGITransport(app=app)
    async with (
        server.session_manager.run(),
        httpx.AsyncClient(transport=transport, base_url="http://localhost") as client,
    ):
        return [
            await rpc(client, "initialize", INIT),
            await rpc(client, "tools/list", {}),
            await rpc(client, "tools/call", SEARCH),
        ]


async def test_initialize_list_and_call_over_http(catalogue: Catalogue) -> None:
    info, tools, found = await exchange(catalogue)
    assert info["serverInfo"]["name"] == "swiss-courses"
    assert "search_courses" in {t["name"] for t in tools["tools"]}
    result = json.loads(found["content"][0]["text"])
    assert result["total"] == 2
    assert [e["uni"] for e in result["errors"]] == ["gamma"]
