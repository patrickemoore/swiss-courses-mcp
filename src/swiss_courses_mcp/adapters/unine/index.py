"""A daily in-memory index of every course in Neuchâtel's study plans.

The catalogue has no search; it publishes one static HTML table per programme, listed by
WordPress pages. Building the index takes one request per plan (about 75 at 1 request/s),
so it runs as a background task that outlives a timed-out tool call.
"""

import asyncio
import time
import unicodedata
from collections.abc import Callable

import httpx

from swiss_courses_mcp.adapters.unine import plans
from swiss_courses_mcp.core.http import HOUR, Fetcher
from swiss_courses_mcp.core.models import Course

PAGES = "https://www10.unine.ch/descriptifs/wp-json/wp/v2/pages"
PER_PAGE = 100
MAX_PAGES = 5


def fold(raw: str) -> str:
    """Lowercase without accents, so 'donnees' finds 'données'."""
    decomposed = unicodedata.normalize("NFKD", raw.lower())
    return "".join(c for c in decomposed if not unicodedata.combining(c))


def merge(found: list[Course]) -> dict[str, Course]:
    """Key by course code; a course listed in several plans collects every programme."""
    merged: dict[str, Course] = {}
    for course in found:
        known = merged.get(course.native_id)
        if known is None:
            merged[course.native_id] = course
        elif course.programme and course.programme[0] not in (known.programme or []):
            known.programme = [*(known.programme or []), *course.programme]
    return merged


async def plan_list(fetcher: Fetcher) -> list[tuple[str, str]]:
    """Every study plan the WordPress pages embed, as (folder, file name)."""
    pages: list[dict[str, object]] = []
    for number in range(1, MAX_PAGES + 1):
        params = {"per_page": str(PER_PAGE), "page": str(number), "_fields": "content"}
        batch = await fetcher.json(PAGES, ttl=24 * HOUR, params=params)
        pages.extend({"content": p.get("content", {}).get("rendered", "")} for p in batch)
        if len(batch) < PER_PAGE:
            break
    return plans.plan_files(pages)


async def build(fetcher: Fetcher) -> dict[str, Course]:
    """Fetch the plan list, then every plan."""
    found: list[Course] = []
    for folder, name in await plan_list(fetcher):
        try:
            html = await fetcher.text(f"{plans.DATA}/{folder}/{name}", ttl=24 * HOUR)
        except httpx.HTTPStatusError:
            continue  # a page links a plan that was removed; the rest still count
        found.extend(plans.courses(html, int(folder[5:9])))
    return merge(found)


class CourseIndex:
    """Builds once, serves from memory, rebuilds after a day."""

    def __init__(self, fetcher: Fetcher, clock: Callable[[], float] = time.monotonic) -> None:
        """Bind the fetcher; nothing is fetched until first use."""
        self._fetcher = fetcher
        self._clock = clock
        self._task: asyncio.Task[dict[str, Course]] | None = None
        self._started = 0.0

    async def courses(self, wait: float | None = None) -> dict[str, Course]:
        """Return the index, waiting at most ``wait`` seconds for a build in progress."""
        stale = self._clock() - self._started > 24 * HOUR
        failed = self._task is not None and self._task.done() and self._task.exception()
        if self._task is None or stale or failed:
            self._started = self._clock()
            self._task = asyncio.create_task(build(self._fetcher))
        try:
            return await asyncio.wait_for(asyncio.shield(self._task), wait)
        except TimeoutError:
            msg = "Neuchâtel's course index is still being built (about a minute); retry soon"
            raise TimeoutError(msg) from None

    async def search(self, text: str, wait: float | None = None) -> list[Course]:
        """Courses whose title or code contains every word of ``text``."""
        words = fold(text).split()
        found = (await self.courses(wait)).values()
        return [c for c in found if all(w in fold(f"{c.title} {c.native_id}") for w in words)]
