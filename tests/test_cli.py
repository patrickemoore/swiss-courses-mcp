from typing import Any

import pytest
from mcp.server.mcpserver import MCPServer

from swiss_courses_mcp import cli


def test_version(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit):
        cli.main(["--version"])
    assert "swiss-courses-mcp" in capsys.readouterr().out


def test_port_from_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PORT", "9999")
    assert cli.parse_args([]).port == 9999


@pytest.mark.parametrize(
    ("argv", "transport"), [([], "stdio"), (["--transport", "http"], "streamable-http")]
)
def test_main_runs_chosen_transport(
    monkeypatch: pytest.MonkeyPatch, argv: list[str], transport: str
) -> None:
    calls: list[tuple[str, dict[str, Any]]] = []
    monkeypatch.setattr(MCPServer, "run", lambda _, t, **kw: calls.append((t, kw)))
    cli.main(argv)
    assert calls[0][0] == transport
    assert ("stateless_http" in calls[0][1]) is (transport != "stdio")
