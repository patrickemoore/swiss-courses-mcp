import httpx
import pytest
import respx

from swiss_courses_mcp.core.http import Fetcher, user_agent
from swiss_courses_mcp.core.ratelimit import HostRateLimiter


async def no_sleep(_: float) -> None:
    return None


def fetcher() -> Fetcher:
    return Fetcher(limiter=HostRateLimiter(sleep=no_sleep))


def test_user_agent_names_project_and_contact(monkeypatch: pytest.MonkeyPatch) -> None:
    assert "swiss-courses-mcp/" in user_agent()
    monkeypatch.setenv("SWISS_COURSES_CONTACT", "mailto:ops@example.org")
    assert user_agent().endswith("(+mailto:ops@example.org)")


@respx.mock
async def test_json_is_cached() -> None:
    route = respx.get("https://a.ch/x").mock(return_value=httpx.Response(200, json={"a": 1}))
    client = fetcher()
    assert await client.json("https://a.ch/x", ttl=60) == {"a": 1}
    assert await client.json("https://a.ch/x", ttl=60) == {"a": 1}
    assert route.call_count == 1
    await client.aclose()


@respx.mock
async def test_post_and_http_errors() -> None:
    respx.post("https://a.ch/form").mock(return_value=httpx.Response(200, text="ok"))
    respx.get("https://a.ch/down").mock(return_value=httpx.Response(503))
    client = fetcher()
    assert await client.text("https://a.ch/form", ttl=1, data={"q": "x"}) == "ok"
    with pytest.raises(httpx.HTTPStatusError):
        await client.text("https://a.ch/down", ttl=1)


@respx.mock
async def test_post_json_sends_json_and_caches() -> None:
    route = respx.post("https://a.ch/api").mock(return_value=httpx.Response(200, json=[1]))
    client = fetcher()
    assert await client.post_json("https://a.ch/api", {"q": "x"}, ttl=60) == [1]
    assert await client.post_json("https://a.ch/api", {"q": "x"}, ttl=60) == [1]
    assert route.call_count == 1
    assert route.calls.last.request.content == b'{"q":"x"}'
    await client.aclose()
