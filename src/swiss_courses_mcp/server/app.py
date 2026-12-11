"""Build the MCP server from a catalogue."""

from mcp.server.mcpserver import MCPServer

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

TOOL_MODULES = (universities, semesters, search, course, programmes, chatgpt)


def build_server(catalogue: Catalogue) -> MCPServer:
    """Create the server with every tool registered."""
    server = MCPServer(
        name="swiss-courses",
        title="Swiss course catalogues",
        instructions=INSTRUCTIONS,
        version=__version__,
        website_url="https://github.com/patrickemoore/swiss-courses-mcp",
    )
    for module in TOOL_MODULES:
        module.register(server, catalogue)
    return server
