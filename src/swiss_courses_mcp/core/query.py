"""Search parameters and results shared by every adapter."""

from pydantic import Field

from swiss_courses_mcp.core.models import Course, Level, Model


class SearchQuery(Model):
    """What the user asked for, already normalised."""

    text: str
    semester: str
    language: str | None = None
    level: Level | None = None
    ects_min: float | None = None
    ects_max: float | None = None
    limit: int = Field(default=20, ge=1, le=100)


class AdapterError(Model):
    """A failure reported for one university without failing the whole call."""

    uni: str
    error: str


class SearchResult(Model):
    """Merged results across universities plus per-university errors."""

    query: SearchQuery
    total: int
    courses: list[Course]
    errors: list[AdapterError] = Field(default_factory=list)
