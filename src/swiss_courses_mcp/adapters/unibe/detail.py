"""Parse a KSL course short form (kurzansicht)."""

from selectolax.lexbor import LexborHTMLParser

from swiss_courses_mcp.adapters.unibe.pages import course
from swiss_courses_mcp.core.html import Node, label_rows, number, text
from swiss_courses_mcp.core.models import Course


def lecturers(cell: Node | None) -> list[str]:
    """'Prof. Dr.' 'Ada Example' ', ' 'Institute' ✉ -> ['Prof. Dr. Ada Example'] per lecturer."""
    names: list[str] = []
    parts: list[str] = []
    skipping = False
    for node in cell.iter() if cell is not None else []:
        value = text(node)
        if node.tag == "a":
            names += [" ".join(parts)] if parts else []
            parts, skipping = [], False
        elif value.startswith(","):
            skipping = True
        elif value and not skipping:
            parts.append(value)
    return names + ([" ".join(parts)] if parts else [])


def details(tree: LexborHTMLParser, native: str) -> Course:
    """Short form -> Course."""
    cells = label_rows(tree)
    rows = {k: text(v, "\n") for k, v in cells.items()}
    subject = rows.get("Allocation to subject")
    return course(
        native,
        title=rows.get("Title") or native,
        type=rows.get("Type of course") or None,
        programme=[subject] if subject else None,
        ects=number(rows.get("ECTS")),
        lecturers=lecturers(cells.get("Lecturers")),
        description=rows.get("Description") or None,
        assessment=rows.get("Type of exam") or None,
    )
