"""One module per MCP tool. Each exposes ``register(server, catalogue)``."""

import functools
from collections.abc import Awaitable, Callable
from typing import Any

import httpx
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations

from swiss_courses_mcp.adapters.base import UnsupportedError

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


def read_only(title: str) -> ToolAnnotations:
    """Annotations for a tool that only reads public catalogues."""
    return ToolAnnotations(
        title=title, read_only_hint=True, open_world_hint=True, idempotent_hint=True
    )


def tool(server: MCPServer, title: str) -> Callable[[ToolFn], ToolFn]:
    """Register a read-only, guarded tool: ``@tool(server, "Search courses")``."""
    return lambda fn: server.tool(title=title, annotations=read_only(title))(guard(fn))
