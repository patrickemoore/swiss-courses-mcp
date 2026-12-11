"""Map FHNW ``PlanSemesterModul`` documents onto Course."""

import json
import re
from typing import Any

from swiss_courses_mcp.adapters.base import now
from swiss_courses_mcp.adapters.fhnw.semesters import from_code
from swiss_courses_mcp.core.models import Course, Session
from swiss_courses_mcp.core.text import first, html_to_text, language_codes

WEB = "https://modulbeschreibungen.webapps.fhnw.ch"
LEVELS = {"bachelor": "bachelor", "master": "master"}
CODE = re.compile(r"^\d-\d{2}(?:HS|FS)\.([^.]+)")


def _sessions(instances: list[dict[str, Any]]) -> list[Session] | None:
    slots = [
        Session(
            weekday=i.get("day") or None,
            start=i.get("startTime"),
            end=i.get("endTime"),
            room=i.get("location") or None,
        )
        for i in instances
    ]
    return [s for s in slots if s.weekday or s.start or s.room] or None


def _assessment(module: dict[str, Any]) -> str | None:
    try:
        records = json.loads(module.get("performanceRecords") or "[]")
    except ValueError:
        records = []
    kinds = [r.get("LeistungsnachweisArt") for r in records if isinstance(r, dict)]
    return first("; ".join(k for k in kinds if k), module.get("assessment"))


def _languages(module: dict[str, Any], instances: list[dict[str, Any]]) -> list[str]:
    raw = " ".join(
        str(v) for v in [module.get("language"), *(i.get("language") for i in instances)]
    )
    found = language_codes(raw)
    titles = " ".join(i.get("title") or "" for i in instances)
    return found or (["en"] if "(EN)" in titles else [])


def _code(instances: list[dict[str, Any]]) -> str | None:
    matches = (CODE.match(i.get("number") or "") for i in instances)
    return next((m.group(1) for m in matches if m), None)


def _texts(module: dict[str, Any]) -> dict[str, object]:
    instances = module.get("moduleInstances") or []
    return {
        "code": _code(instances),
        "languages": _languages(module, instances),
        "schedule": _sessions(instances),
        "type": ", ".join(module.get("moduleTypes") or []) or None,
        "level": LEVELS.get((module.get("studyLevel") or "").lower()),
        "ects": module.get("ects") or None,
        "lecturers": module.get("teachers") or [],
        "faculty": module.get("university"),
        "programme": module.get("studyPrograms") or None,
        "description": first(html_to_text(module.get("courseContent")), module.get("keyIdea")),
        "objectives": html_to_text(module.get("competences")),
        "prerequisites": html_to_text(module.get("requirements")),
        "assessment": _assessment(module),
    }


def course(module: dict[str, Any]) -> Course:
    """One ``PlanSemesterModul`` document -> Course."""
    native = module["planSemesterModulId"]
    semester = module.get("semesterId") or native.partition("_")[0]
    title_en = module.get("titleEN")
    title = module.get("title") or title_en or native
    return Course.model_validate(
        {
            "uni": "fhnw",
            "id": f"fhnw:{native}",
            "native_id": native,
            "title": title,
            "title_en": title_en if title_en != title else None,
            "semester": from_code(semester).id,
            "url": f"{WEB}/detail/{native}?semester={semester}",
            "fetched_at": now(),
            "source_freshness": "live",
            **_texts(module),
        }
    )
