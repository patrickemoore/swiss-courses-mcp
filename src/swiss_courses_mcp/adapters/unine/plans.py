"""Parse Neuchâtel study plans: one HTML table per programme, one row per course."""

import re

from swiss_courses_mcp.adapters.base import now
from swiss_courses_mcp.core.html import Node, number, parse, text
from swiss_courses_mcp.core.models import Course, Level

DATA = "https://www10.unine.ch/desc_data"
FACULTIES = {
    "FD": "Faculty of Law",
    "FLSH": "Faculty of Arts and Humanities",
    "FS": "Faculty of Science",
    "FSE": "Faculty of Economics and Business",
}
LEVELS: tuple[tuple[str, Level], ...] = (
    ("bachelor", "bachelor"),
    ("master", "master"),
    ("doctorat", "phd"),
)


def plan_files(pages: list[dict[str, object]]) -> list[tuple[str, str]]:
    """WordPress pages -> the latest year's plans: ('plans2026-2027', 'plan_344_2026-2027.html').

    A few pages still embed plans of past years, some of which are gone (404).
    """
    found = set()
    for page in pages:
        body = str(page.get("content", ""))
        found.update(re.findall(r"desc_data/(plans\d{4}-\d{4})/(plan_\d+_\d{4}-\d{4}\.html)", body))
    latest = max((folder for folder, _ in found), default="")
    return sorted(f for f in found if f[0] == latest)


def _level(heading: str) -> Level | None:
    lowered = heading.lower()
    return next((level for word, level in LEVELS if word in lowered), None)


def _terms(header: list[Node]) -> list[str | None]:
    """Per column: 'fall', 'spring' or None, from the semester icons in the header row."""
    terms: list[str | None] = []
    for cell in header:
        icon = cell.css_first("img")
        alt = (icon.attributes.get("alt") or "") if icon is not None else ""
        terms.append("fall" if "automne" in alt else "spring" if "printemps" in alt else None)
    return terms


def _row(cells: list[Node], terms: list[str | None], year: int) -> dict[str, object] | None:
    link = cells[0].css_first("a")
    href = (link.attributes.get("href") or "") if link is not None else ""
    match = re.search(r"plan_\d{4}-\d{4}_(\w+)\.pdf$", href)
    if link is None or not match:
        return None
    taught = [t for t, c in zip(terms, cells, strict=False) if t and text(c)]
    semester = (f"{year}-fall" if taught[0] == "fall" else f"{year + 1}-spring") if taught else None
    return {
        "code": match.group(1),
        "title": text(link),
        "lecturers": [line for line in text(cells[1], "\n").split("\n") if line],
        "semester": semester,
        "assessment": text(cells[len(terms) - 2]) or None,
        "ects": number(text(cells[len(terms) - 1])),
        "url": f"{DATA}/plans{year}-{year + 1}/{href}",
    }


def courses(html: str, year: int) -> list[Course]:
    """One study plan page -> its courses, tagged with the programme and faculty."""
    tree = parse(html)
    heading = text(tree.css_first("h2"))
    prefix, _, title = heading.partition(" - ")
    programme = re.sub(r"\s+\d{4}-\d{4}$", "", title)
    rows = tree.css("table.table-cours tr")
    if not rows:
        return []
    terms = _terms(rows[0].css("th"))
    extra = {"level": _level(programme), "faculty": FACULTIES.get(prefix.strip())}
    found = (_row(r.css("td"), terms, year) for r in rows[1:] if len(r.css("td")) >= len(terms))
    return [course(row, programme=[programme], **extra) for row in found if row]


def course(row: dict[str, object], **fields: object) -> Course:
    """Build a Neuchâtel course record."""
    return Course.model_validate(
        {
            "uni": "unine",
            "id": f"unine:{row['code']}",
            "native_id": row["code"],
            "fetched_at": now(),
            "source_freshness": "daily",
            **row,
            **fields,
        }
    )
