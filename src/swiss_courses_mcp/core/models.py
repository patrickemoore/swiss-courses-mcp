"""The common schema every adapter maps its native data onto."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel

Term = Literal["fall", "spring"]
Level = Literal["bachelor", "master", "phd", "mixed"]
Freshness = Literal["live", "daily"]


class Model(BaseModel):
    """Base model: camelCase on the wire, snake_case in Python."""

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)


class Semester(Model):
    """One teaching period at one university."""

    id: str = Field(description="Normalised id, e.g. '2026-fall' or '2027-spring'.")
    uni: str
    label: str
    start_year: int = Field(description="Year the academic year starts.")
    term: Term
    native_code: str


class Session(Model):
    """One recurring or dated teaching slot."""

    weekday: str | None = None
    start: str | None = None
    end: str | None = None
    room: str | None = None
    rhythm: str | None = None
    dates: list[str] | None = None


class Course(Model):
    """A course or module, with native ids and codes kept."""

    uni: str
    id: str
    native_id: str
    code: str | None = None
    title: str
    title_en: str | None = None
    semester: str | None = None
    type: str | None = None
    level: Level | None = None
    ects: float | None = None
    languages: list[str] = Field(default_factory=list)
    lecturers: list[str] = Field(default_factory=list)
    faculty: str | None = None
    programme: list[str] | None = None
    schedule: list[Session] | None = None
    description: str | None = None
    objectives: str | None = None
    prerequisites: str | None = None
    assessment: str | None = None
    url: str
    fetched_at: datetime
    source_freshness: Freshness


class Programme(Model):
    """A study programme or node of a programme tree."""

    uni: str
    id: str
    title: str
    children: list["Programme"] = Field(default_factory=list)
