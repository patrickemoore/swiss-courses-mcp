"""Daily check against the real catalogues: fails when an adapter breaks or returns nothing.

Run with ``pytest -m live``; excluded from the default run.
"""

import pytest

from swiss_courses_mcp.adapters.registry import ADAPTER_TYPES
from swiss_courses_mcp.core.http import Fetcher
from swiss_courses_mcp.core.query import SearchQuery

pytestmark = pytest.mark.live
SEMESTER = "2026-fall"
# Sites known to refuse requests from cloud CI runners; they still work from home connections.
BLOCKED_FROM_CI = {"usi": "Cloudflare answers 403 to data-centre IP addresses"}


@pytest.fixture(params=ADAPTER_TYPES, ids=lambda t: t.id)
def adapter_type(request: pytest.FixtureRequest) -> type:
    return request.param  # type: ignore[no-any-return]


async def test_semesters(adapter_type: type) -> None:
    adapter = adapter_type(Fetcher())
    assert await adapter.list_semesters()


async def test_search_then_details(adapter_type: type) -> None:
    adapter = adapter_type(Fetcher())
    if adapter.id in BLOCKED_FROM_CI:
        pytest.xfail(BLOCKED_FROM_CI[adapter.id])
    if hasattr(adapter, "index"):  # adapters with a daily index answer only once it is built
        await adapter.index.courses()
    query = SearchQuery(text="machine learning", semester=SEMESTER, limit=5)
    found = await adapter.search(query)
    assert found, f"{adapter.id}: no results"
    course = await adapter.get_course(found[0].id.partition(":")[2])
    assert course.title
    assert course.url.startswith("https://")
