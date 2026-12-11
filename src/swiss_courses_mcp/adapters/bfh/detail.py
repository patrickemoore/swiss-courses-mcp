"""Parse a BFH module sheet: the infos cell and the description sections cell."""

import html
import re

from swiss_courses_mcp.adapters.base import now
from swiss_courses_mcp.adapters.bfh.results import level
from swiss_courses_mcp.core.html import Node, number, parse, text
from swiss_courses_mcp.core.models import Course
from swiss_courses_mcp.core.semesters import SemesterRef

PAGE = "https://is-a.bfh.ch/imoniteur_OPROAD/!PORTAL6S.htm"
INFO = "2864938558"
SECTIONS = "2864938603"
FALL_MONTHS = range(7, 13)
CELLS = 3


def refkey(portal: str) -> str:
    """Read the key the portal page hands out for the sections cell (required by it)."""
    match = re.search(rf"cellid:{SECTIONS};[^\"]*?refkey:(\d+)", portal)
    if not match:
        msg = "BFH portal page no longer lists the module sheet cell"
        raise ValueError(msg)
    return match.group(1)


def _semester(info: str) -> str | None:
    match = re.search(r"(\d{2})\.(\d{2})\.(\d{4})", info)
    if not match:
        return None
    month, year = int(match.group(2)), int(match.group(3))
    return SemesterRef(year, "fall" if month in FALL_MONTHS else "spring").id


def _infos(info: str, native: str) -> dict[str, object]:
    titles = re.findall(r"<title>(.*?)</title>", info)
    code, _, title = html.unescape(titles[0] if titles else "").partition(" - ")
    cells = [
        html.unescape(c).strip() for c in re.findall(r'<td dataReferenceData="\d">(.*?)</td>', info)
    ]
    ects, kind, people = [*cells, "", "", ""][:CELLS]
    programmes = sorted(set(re.findall(r'<td tri="([^",]+),', info)))
    return {
        "code": code or None,
        "title": title or code or native,
        "ects": number(ects),
        "type": kind or None,
        "lecturers": [p.strip() for p in re.split(r"[,;]", people) if p.strip()],
        "programme": programmes or None,
        "level": level(programmes),
        "semester": _semester(info),
    }


def _sections(xml: str) -> dict[str, object]:
    found: dict[str, str] = {}
    for node in parse(xml).css("rubrique"):
        content: Node | None = node.css_first("contenu")
        found[node.attributes.get("class") or ""] = text(content, "\n")
    summary = (found.get("kurzbezeichnung"), found.get("inhalt"))
    return {
        "description": "\n\n".join(s for s in summary if s) or None,
        "objectives": found.get("kompetenz") or None,
        "prerequisites": found.get("eingangskompetenz") or None,
        "assessment": found.get("textefiche_kompetenznachweis") or None,
    }


def course(native: str, info: str, sections_xml: str) -> Course:
    """Infos + sections -> Course."""
    return Course.model_validate(
        {
            "uni": "bfh",
            "id": f"bfh:{native}",
            "native_id": native,
            "url": PAGE,
            "fetched_at": now(),
            "source_freshness": "live",
            **_sections(sections_xml),
            **_infos(info, native),
        }
    )
