"""The README's tool table must list exactly the tools the server registers."""

import re
from pathlib import Path

from swiss_courses_mcp.catalogue import Catalogue
from swiss_courses_mcp.server.app import build_server

README = Path(__file__).parent.parent / "README.md"


def readme_tools() -> dict[str, str]:
    section = README.read_text(encoding="utf-8").split("## What it does", 1)[1].split("\n## ", 1)[0]
    rows = re.findall(r"^\| `(\w+)` \|.*\| (yes|no) \|$", section, flags=re.MULTILINE)
    return dict(rows)


async def test_tool_table_matches_server() -> None:
    tools = await build_server(Catalogue([])).list_tools()
    registered = {
        t.name: "yes" if t.annotations and t.annotations.read_only_hint else "no" for t in tools
    }
    assert readme_tools() == registered
