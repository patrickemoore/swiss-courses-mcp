"""Parse SUPSI programme overviews and the module cards of each programme page."""

import re
import unicodedata
from typing import NamedTuple
from urllib.parse import parse_qs, quote, unquote, urlsplit

from selectolax.lexbor import LexborHTMLParser

from swiss_courses_mcp.adapters.base import now
from swiss_courses_mcp.core.html import Node, number, text
from swiss_courses_mcp.core.models import Course, Term
from swiss_courses_mcp.core.text import language_codes

BASE = "https://www.supsi.ch"
PROGRAMME = re.compile(r"^(?:https://www\.supsi\.ch)?/((?:bachelor|master)-[\w-]+)$")
SKIP = {"bachelor-master", "bachelor-master-panoramica"}


class Entry(NamedTuple):
    """One module card plus the terms (fall/spring) it is taught in."""

    course: Course
    terms: frozenset[Term]


def programme_urls(trees: list[LexborHTMLParser]) -> list[str]:
    """Programme pages linked from the bachelor and master overviews."""
    found = (PROGRAMME.match(a.attributes.get("href") or "") for t in trees for a in t.css("a"))
    slugs = dict.fromkeys(m.group(1) for m in found if m and m.group(1) not in SKIP)
    return [f"{BASE}/{slug}" for slug in slugs]


def module_url(native: str) -> str:
    """Public page of a module, from its slug."""
    return f"{BASE}/w/{quote(native)}"


def course(native: str, title: str, **fields: object) -> Course:
    """Build a SUPSI course record."""
    data: dict[str, object] = {
        "uni": "supsi",
        "id": f"supsi:{native}",
        "native_id": native,
        "title": title,
    }
    data |= {"url": module_url(native), "fetched_at": now(), "source_freshness": "daily"}
    return Course.model_validate(data | fields)


def _terms(study_semester: float | None, duration: float | None) -> frozenset[Term]:
    if study_semester is None or (duration or 1) > 1:
        return frozenset({"fall", "spring"})
    return frozenset({"fall" if int(study_semester) % 2 else "spring"})


def _card(card: Node, level: str) -> Entry:
    href = urlsplit(card.attributes.get("href") or "")
    params = {k: v[0] for k, v in parse_qs(href.query).items()}
    info = [text(d) for d in card.css(".fb-modules-list-card-content-desktop .clr-grey-60")]
    facts = {k.strip(): v.strip() for k, _, v in (i.partition(":") for i in info) if v}
    semester = next((number(i) for i in info if "semestre" in i and ":" not in i), None)
    entry = course(
        unquote(href.path.removeprefix("/w/")),
        text(card.css_first("h6")),
        level=level,
        ects=number(next((i for i in info if i.startswith("ECTS")), None)),
        languages=language_codes(facts.get("Lingua")),
        programme=[params["courseName"]] if params.get("courseName") else None,
        type=params.get("attendanceTypeName"),
    )
    return Entry(entry, _terms(semester, number(facts.get("Durata"))))


def cards(tree: LexborHTMLParser, url: str) -> list[Entry]:
    """Read the module cards of one programme page."""
    level = "master" if url.rsplit("/", 1)[-1].startswith("master-") else "bachelor"
    return [_card(c, level) for c in tree.css("a.fb-modules-list-card")]


def merge(entries: list[Entry]) -> list[Entry]:
    """One entry per module; programmes and terms of shared modules are combined."""
    merged: dict[str, Entry] = {}
    for entry in entries:
        old = merged.get(entry.course.native_id)
        if old is None:
            merged[entry.course.native_id] = entry
            continue
        names = list(dict.fromkeys((old.course.programme or []) + (entry.course.programme or [])))
        update = {"programme": names or None}
        merged[old.course.native_id] = Entry(
            old.course.model_copy(update=update), old.terms | entry.terms
        )
    return list(merged.values())


def fold(raw: str) -> str:
    """Lower case without accents, for matching."""
    decomposed = unicodedata.normalize("NFKD", raw.casefold())
    return "".join(c for c in decomposed if not unicodedata.combining(c))
