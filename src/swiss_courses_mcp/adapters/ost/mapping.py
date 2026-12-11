"""Map OST overview rows and module JSON onto the common schema."""

from datetime import datetime
from typing import Any

from swiss_courses_mcp.adapters.ost.index import TERMS, Row, level
from swiss_courses_mcp.core.models import Course
from swiss_courses_mcp.core.semesters import SemesterRef
from swiss_courses_mcp.core.text import html_to_text

Body = dict[str, Any]
BASE = "https://studien.ost.ch"


def page(native_id: str) -> str:
    """Human-readable module description."""
    return f"{BASE}/allModules/{native_id}.html"


def stub(row: Row, semester: str, fetched: datetime) -> Course:
    """Build a search hit from the overview table alone."""
    return Course(
        uni="ost",
        id=f"ost:{row.native_id}",
        native_id=row.native_id,
        code=row.code or None,
        title=row.title,
        semester=semester,
        level=level(row.organisation),
        faculty=row.organisation or None,
        url=page(row.native_id),
        fetched_at=fetched,
        source_freshness="daily",
    )


def _latest(body: Body) -> str | None:
    runs = body.get("durchfuehrungen") or {}
    term = TERMS.get(runs.get("endSemester") or "")
    return SemesterRef(int(runs["endJahr"]), term).id if term and runs.get("endJahr") else None


def _names(items: list[Body] | None, key: str = "bezeichnung") -> list[str]:
    return list(dict.fromkeys(str(i[key]) for i in items or [] if i.get(key)))


def _assessment(body: Body) -> str | None:
    exams = body.get("pruefung") or [{}]
    parts = [exams[0].get("art"), body.get("semesterBewertung")]
    if exams[0].get("pruefungSchr"):
        parts.append(f"schriftlich {exams[0].get('dauerPrfSchr') or '?'} min")
    if exams[0].get("pruefungMue"):
        parts.append("mündlich")
    return "; ".join(p for p in parts if p) or None


def _details(body: Body) -> dict[str, Any]:
    courses = body.get("kurse") or []
    english = [t for t in body.get("uebersetzungen") or [] if t.get("sprache", "").startswith("en")]
    staff = [p for p in body.get("dozenten") or [] if not str(p.get("name")).startswith("ZZZ")]
    people = [f"{p.get('vorname') or ''} {p.get('name') or ''}".strip() for p in staff]
    return {
        "title_en": english[0].get("bezeichnung") if english else None,
        "type": ", ".join(_names([e for c in courses for e in c.get("kurselemente") or []], "art"))
        or None,
        "languages": [body["sprache"][:2].lower()] if body.get("sprache") else [],
        "lecturers": [p for p in people if p],
        "programme": _names(body.get("zuordnungen")) or None,
        "description": html_to_text("\n".join(c.get("planinhalt") or "" for c in courses)),
        "objectives": html_to_text(body.get("lernziele")),
        "prerequisites": ", ".join(_names(body.get("voraussetzungen"))) or None,
        "assessment": _assessment(body),
    }


def module(body: Body, fetched: datetime) -> Course:
    """Full details from ``allModules/<id>_<code>.json``."""
    native_id = f"{body['id']}_{body['kuerzel']}"
    return Course(
        uni="ost",
        id=f"ost:{native_id}",
        native_id=native_id,
        code=body["kuerzel"],
        title=body.get("bezeichnung") or body["kuerzel"],
        semester=_latest(body),
        ects=body.get("kreditpunkte"),
        url=page(native_id),
        fetched_at=fetched,
        source_freshness="live",
        **_details(body),
    )
