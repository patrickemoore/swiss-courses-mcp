import pytest

from swiss_courses_mcp.adapters.base import UnsupportedError
from tests.fakes import FakeAdapter


async def test_health_ok_and_error() -> None:
    assert await FakeAdapter("a", []).health() == "ok"
    assert (await FakeAdapter("b", [], broken=True).health()).startswith("error: RuntimeError")


async def test_programmes_unsupported_by_default() -> None:
    with pytest.raises(UnsupportedError):
        await FakeAdapter("a", []).list_programmes("2026-fall")
