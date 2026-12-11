"""Parse the BFH search cell: semester and department options, result rows."""

import html
import re
from dataclasses import dataclass

from swiss_courses_mcp.core.models import Semester
from swiss_courses_mcp.core.semesters import SemesterRef, parse_semester

OPTION = re.compile(r'<option value="([^"]*)"[^>]*>([^<]*)</option>')
ROW = re.compile(
    r"ww_n_keyFiche=(\d+).*?\[/ONCLICK\]\[DIV::matiere\](.*?)\[/DIV:\]"
    r"\[DIV::ligne2\](.*?)\[/DIV:\]"
)


@dataclass(frozen=True)
class Row:
    """One search hit: a module as taught in one study plan."""

    key: str
    title: str
    code: str
    programme: str


def _options(xml: str, name: str) -> list[tuple[str, str]]:
    match = re.search(rf'<select[^>]*name="{name}_\d+"[^>]*>(.*?)</select>', xml, re.DOTALL)
    found = OPTION.findall(match.group(1)) if match else []
    return [(value, html.unescape(label)) for value, label in found]


def _ref(code: str, label: str) -> SemesterRef | None:
    year = re.match(r"(\d{4})", label)
    if not year or code[:2] not in {"HS", "FS"}:
        return None
    start = int(year.group(1))
    return SemesterRef(start, "fall") if code.startswith("HS") else SemesterRef(start + 1, "spring")


def semesters(xml: str) -> list[Semester]:
    """Academic-year options, newest first."""
    pairs = [(c, _ref(c, label)) for c, label in _options(xml, "ww_x_periode")]
    found = [
        Semester(
            id=r.id, uni="bfh", label=r.label, start_year=r.start_year, term=r.term, native_code=c
        )
        for c, r in pairs
        if r is not None
    ]
    return sorted(found, key=lambda s: (s.start_year, s.term == "spring"), reverse=True)


def periode(xml: str, semester: str) -> str | None:
    """Native option value for '2026-fall', or None when the portal does not offer it."""
    wanted = parse_semester(semester).id
    return next((s.native_code for s in semesters(xml) if s.id == wanted), None)


def departments(xml: str) -> list[str]:
    """Department option values."""
    return [value for value, _ in _options(xml, "ww_i_departement") if value]


def rows(xml: str) -> list[Row]:
    """Return the result rows (each appears twice in the cell; duplicates are dropped)."""
    seen: dict[str, Row] = {}
    for key, title, line in ROW.findall(xml):
        parts = [p.strip() for p in html.unescape(line).split("|")]
        programme = parts[1] if len(parts) > 1 else ""
        seen.setdefault(key, Row(key, html.unescape(title).strip(), parts[0], programme))
    return list(seen.values())
