"""Build the MCP server from a catalogue."""

from pathlib import Path

from mcp.server.mcpserver import MCPServer
from mcp.server.transport_security import TransportSecuritySettings
from mcp.types import Icon
from starlette.requests import Request
from starlette.responses import Response

from swiss_courses_mcp import __version__
from swiss_courses_mcp.catalogue import Catalogue
from swiss_courses_mcp.server.tools import (
    chatgpt,
    course,
    programmes,
    search,
    semesters,
    universities,
)

INSTRUCTIONS = """Searches the public course catalogues of Swiss universities live.
Start with search_courses; ids it returns go to get_course. Semesters are written
'2026-fall' or '2027-spring'. Results carry native codes and a link to the source page.
Data comes from each university's own public catalogue (ETH via the community vvzapi.ch)."""

REPO = "https://github.com/patrickemoore/swiss-courses-mcp"
ICON_URL = "https://raw.githubusercontent.com/patrickemoore/swiss-courses-mcp/main/docs/icon.png"
FAVICON = Path(__file__).with_name("favicon.png")
# Public, read-only data and no auth: DNS-rebinding checks would only block proxies.
PUBLIC = TransportSecuritySettings(enable_dns_rebinding_protection=False)
TOOL_MODULES = (universities, semesters, search, course, programmes, chatgpt)


def build_server(catalogue: Catalogue) -> MCPServer:
    """Create the server with every tool registered."""
    server = MCPServer(
        name="swiss-courses",
        title="Swiss Course Catalogues",
        instructions=INSTRUCTIONS,
        version=__version__,
        website_url=REPO,
        icons=[Icon(src=ICON_URL, mime_type="image/png", sizes=["512x512"])],
    )
    for module in TOOL_MODULES:
        module.register(server, catalogue)
    server.custom_route("/favicon.ico", methods=["GET"])(favicon)
    return server


async def favicon(_: Request) -> Response:
    """Serve the project icon, so clients and directories can show it."""
    return Response(FAVICON.read_bytes(), media_type="image/png")
