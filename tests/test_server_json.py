"""server.json (the MCP Registry entry) stays in step with the package and the deployment."""

import json
import tomllib
from pathlib import Path

ROOT = Path(__file__).parent.parent
ENTRY = json.loads((ROOT / "server.json").read_text(encoding="utf-8"))
DESCRIPTION_LIMIT = 100


def test_version_matches_package() -> None:
    """A release bumps both, so the registry never lists a version that doesn't exist."""
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert ENTRY["version"] == project["project"]["version"]


def test_name_is_in_the_github_namespace() -> None:
    """GitHub OIDC sign-in only grants io.github.<owner>/*."""
    assert ENTRY["name"] == "io.github.patrickemoore/swiss-courses-mcp"


def test_description_fits_registry_limit() -> None:
    """The registry rejects descriptions over 100 characters."""
    assert len(ENTRY["description"]) <= DESCRIPTION_LIMIT


def test_remote_is_the_documented_endpoint() -> None:
    """The listed endpoint is the one the README tells people to add."""
    (remote,) = ENTRY["remotes"]
    assert remote["type"] == "streamable-http"
    assert remote["url"] in (ROOT / "README.md").read_text(encoding="utf-8")
