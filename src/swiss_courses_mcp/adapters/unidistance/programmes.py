"""The study programmes whose syllabus pages make up the UniDistance catalogue."""

from dataclasses import dataclass

from swiss_courses_mcp.core.models import Level

BASE = "https://fernuni.ch/studium"


@dataclass(frozen=True)
class Programme:
    """One syllabus page ('Studieninhalte') on fernuni.ch."""

    path: str
    title: str
    languages: tuple[str, ...] = ()

    @property
    def url(self) -> str:
        """Public page listing every module of the programme."""
        return f"{BASE}/{self.path}"

    @property
    def level(self) -> Level:
        """'bachelor' or 'master', from the URL."""
        return "master" if self.path.startswith("master/") else "bachelor"


PROGRAMMES = (
    Programme("bachelor/bachelor-in-recht/studieninhalte", "Bachelor in Recht"),
    Programme("bachelor/bachelor-in-psychologie/studieninhalte-mono", "Bachelor in Psychologie"),
    Programme(
        "bachelor/bachelor-in-business-and-economics/modulbeschreibungen",
        "Bachelor in Business and Economics",
    ),
    Programme("bachelor/bachelor-in-geschichte/studieninhalte-mono", "Bachelor in Geschichte"),
    Programme("bachelor/bachelor-in-mathematik/studieninhalte", "Bachelor in Mathematik", ("en",)),
    Programme("master/master-in-psychologie/studieninhalte", "Master in Psychologie"),
    Programme("master/master-in-recht/studieninhalte", "Master in Recht"),
    Programme(
        "master/master-in-economics-business-and-data-analytics/studieninhalte",
        "Master in Economics, Business and Data Analytics",
        ("en",),
    ),
    Programme("master/master-in-geschichte/studieninhalte", "Master in Geschichte"),
    Programme(
        "master/master-in-artificial-intelligence/studieninhalte",
        "Master in Artificial Intelligence",
        ("en",),
    ),
)
