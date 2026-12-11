"""One module per MCP tool. Each exposes ``register(server, catalogue)``."""

import functools
from collections.abc import Awaitable, Callable
from typing import Any

import httpx
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations

from swiss_courses_mcp.adapters.base import UnsupportedError

READ_ONLY = ToolAnnotations(read_only_hint=True, open_world_hint=True, idempotent_hint=True)
ToolFn = Callable[..., Awaitable[dict[str, Any]]]


def guard(fn: ToolFn) -> ToolFn:
    """Turn expected failures into tool errors whose message reaches the model."""

    @functools.wraps(fn)
    async def wrapper(*args: Any, **kwargs: Any) -> dict[str, Any]:  # noqa: ANN401
        try:
            return await fn(*args, **kwargs)
        except (ValueError, LookupError, UnsupportedError) as exc:
            raise ToolError(str(exc)) from exc
        except httpx.HTTPError as exc:
            msg = f"The university's catalogue failed: {type(exc).__name__}: {exc}"
            raise ToolError(msg) from exc

    return wrapper


def tool(server: MCPServer) -> Callable[[ToolFn], ToolFn]:
    """Register a read-only, guarded tool: ``@tool(server)``."""
    return lambda fn: server.tool(annotations=READ_ONLY)(guard(fn))
