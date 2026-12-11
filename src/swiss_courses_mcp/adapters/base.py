"""The interface every university adapter implements."""

from abc import ABC, abstractmethod
from datetime import UTC, datetime

from swiss_courses_mcp.core.http import Fetcher
from swiss_courses_mcp.core.models import Course, Freshness, Model, Programme, Semester
from swiss_courses_mcp.core.query import SearchQuery


class Capabilities(Model):
    """Which operations an adapter supports."""

    search: bool = True
    get_course: bool = True
    list_semesters: bool = True
    list_programmes: bool = False


class UnsupportedError(Exception):
    """Raised when an adapter lacks a capability."""


class Adapter(ABC):
    """A university catalogue. Subclasses set the class attributes below."""

    id: str
    name: str
    languages: tuple[str, ...]
    freshness: Freshness = "live"
    capabilities = Capabilities()

    def __init__(self, fetcher: Fetcher) -> None:
        """Bind the shared HTTP fetcher."""
        self.fetcher = fetcher

    @abstractmethod
    async def search(self, query: SearchQuery) -> list[Course]:
        """Return courses matching ``query`` (filters may be applied afterwards)."""

    @abstractmethod
    async def get_course(self, course_id: str) -> Course:
        """Return full details for one course, fetched live."""

    @abstractmethod
    async def list_semesters(self) -> list[Semester]:
        """Return the semesters the catalogue currently offers."""

    async def list_programmes(self, semester: str) -> list[Programme]:  # noqa: ARG002
        """Return the programme tree, where the source has one."""
        msg = f"{self.id} does not publish a programme list"
        raise UnsupportedError(msg)

    async def health(self) -> str:
        """'ok' when the catalogue answers, otherwise a short error."""
        try:
            semesters = await self.list_semesters()
        except Exception as exc:  # noqa: BLE001 - health must never raise
            return f"error: {type(exc).__name__}: {exc}"[:200]
        return "ok" if semesters else "error: no semesters returned"


def now() -> datetime:
    """Timestamp for ``Course.fetched_at``."""
    return datetime.now(UTC)
