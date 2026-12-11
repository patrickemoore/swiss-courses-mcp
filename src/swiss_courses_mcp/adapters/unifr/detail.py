"""Parse a Fribourg course page."""

from selectolax.lexbor import LexborHTMLParser

from swiss_courses_mcp.adapters.unifr.pages import LEVELS, course, unifr_semester
from swiss_courses_mcp.core.html import label_rows, lines, text
from swiss_courses_mcp.core.models import Course
from swiss_courses_mcp.core.text import language_codes


def details(tree: LexborHTMLParser, native: str) -> Course:
    """Course page -> Course."""
    rows = {k: text(v, "\n") for k, v in label_rows(tree).items()}
    ref = unifr_semester(rows.get("Semester", ""))
    return course(
        native,
        title=text(tree.css_first("h2")) or native,
        code=rows.get("Code"),
        semester=ref.id if ref else None,
        type=rows.get("Type of lesson"),
        level=LEVELS.get(rows.get("Level", "").split()[0].lower()) if rows.get("Level") else None,
        languages=language_codes(rows.get("Languages")),
        faculty=rows.get("Faculty"),
        lecturers=lines(label_rows(tree).get("Teachers")),
        description=rows.get("Description"),
        objectives=rows.get("Training objectives"),
        prerequisites=rows.get("Condition of access"),
        assessment=rows.get("Assessments methods"),
    )
