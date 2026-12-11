"""Requests against the UZH OData services."""

from typing import Any

from swiss_courses_mcp.adapters.uzh import codes, mapping
from swiss_courses_mcp.core.http import HOUR, Fetcher
from swiss_courses_mcp.core.models import Course, Semester
from swiss_courses_mcp.core.query import SearchQuery

HOST = "https://studentservices.uzh.ch/sap/opu"
V4 = f"{HOST}/zodatav4/sap/zcm_vvz_v4_ui/srvd/sap/zsb_vvz/0001"
V2 = f"{HOST}/odata/uzh/vvz_data_srv"
V2_PARAMS = {"$format": "json", "sap-client": "001", "sap-language": "EN"}
# The service answers 500 unless the expansion matches what its own UI sends.
EXPAND = "Partof,Organizations,Responsible,Events,Events/Persons,OfferPeriods"


def quote(value: str) -> str:
    """Escape a string literal for an OData URL."""
    return value.replace("'", "''")


async def search(fetcher: Fetcher, query: SearchQuery) -> list[Course]:
    """Run ``SMSearch`` for one semester."""
    year, period = codes.native(query.semester)
    phrase = query.text.replace('"', " ")
    params = {
        "$count": "true",
        "$search": f'"{phrase}"',
        "$filter": f"AcademicYear eq '{year}' and AcademicPeriod eq '{period}'",
        "$top": str(query.limit),
    }
    body = await fetcher.json(f"{V4}/SMSearch", ttl=HOUR, params=params)
    return [mapping.search_hit(row, query.semester) for row in body.get("value", [])]


async def details(fetcher: Fetcher, semester: str, module: str) -> Course:
    """Read ``SmDetailsSet`` with lecturers, events and programmes expanded."""
    year, period = codes.native(semester)
    key = f"SmObjId='{quote(module)}',PiqYear='{year}',PiqSession='{period}'"
    params = {**V2_PARAMS, "$expand": EXPAND}
    body: dict[str, Any] = await fetcher.json(
        f"{V2}/SmDetailsSet({key})", ttl=6 * HOUR, params=params
    )
    return mapping.details(body["d"], semester)


async def semesters(fetcher: Fetcher) -> list[Semester]:
    """Read ``SemesterSet``."""
    body = await fetcher.json(f"{V2}/SemesterSet", ttl=24 * HOUR, params=V2_PARAMS)
    return [mapping.semester(row) for row in body["d"]["results"]]
