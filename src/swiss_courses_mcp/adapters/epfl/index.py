"""Build the EPFL course index by walking every study plan; run daily in CI.

Usage: python -m swiss_courses_mcp.adapters.epfl.index epfl-index.json
"""

import asyncio
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

from swiss_courses_mcp.adapters.epfl import studyplan
from swiss_courses_mcp.core.html import parse
from swiss_courses_mcp.core.http import HOUR, Fetcher

Entry = dict[str, object]


def merge(index: dict[str, Entry], found: Entry, programme: str, year: int, level: str) -> None:
    """Add one plan row to ``index``, merging rows of the same course from other plans."""
    terms = found.pop("terms")
    assert isinstance(terms, list)  # noqa: S101 - narrows the type for mypy
    semesters = [f"{year}-fall" if t == "fall" else f"{year + 1}-spring" for t in terms]
    blank: Entry = {**found, "semesters": [], "levels": [], "programmes": []}
    entry = index.setdefault(str(found["slug"]), blank)
    for key, value in (("semesters", semesters), ("levels", [level]), ("programmes", [programme])):
        bucket = entry[key]
        assert isinstance(bucket, list)  # noqa: S101
        bucket.extend(v for v in value if v not in bucket)


async def add_programme(fetcher: Fetcher, url: str, level: str, index: dict[str, Entry]) -> None:
    """Fetch one programme page and merge its rows."""
    tree = parse(await fetcher.text(url, ttl=HOUR))
    year = studyplan.academic_year(tree)
    if year is None:
        return
    for found in studyplan.rows(tree):
        merge(index, found, studyplan.programme_name(tree), year, level)


async def build(fetcher: Fetcher) -> dict[str, object]:
    """Walk every cycle and programme (about 65 pages at one request a second)."""
    index: dict[str, Entry] = {}
    for cycle, level in studyplan.CYCLES.items():
        listing = await fetcher.text(f"{studyplan.SITE}/studyplan/en/{cycle}/", ttl=HOUR)
        for url in studyplan.programme_links(parse(listing), cycle):
            await add_programme(fetcher, url, level, index)
    courses = sorted(index.values(), key=lambda e: str(e["slug"]))
    return {"built": datetime.now(UTC).isoformat(timespec="seconds"), "courses": courses}


async def main(out: Path, fetcher: Fetcher | None = None) -> None:
    """Build the index and write it to ``out``; fail when it comes out empty."""
    fetcher = fetcher or Fetcher()
    try:
        data = await build(fetcher)
    finally:
        await fetcher.aclose()
    if not data["courses"]:
        msg = "EPFL index is empty; the study-plan layout probably changed"
        raise SystemExit(msg)
    body = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    await asyncio.to_thread(out.write_text, body, encoding="utf-8")


if __name__ == "__main__":
    asyncio.run(main(Path(sys.argv[1])))
