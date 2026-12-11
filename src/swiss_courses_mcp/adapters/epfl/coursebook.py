"""Parse an EPFL coursebook page (edu.epfl.ch/coursebook/en/<slug>)."""

import re

from selectolax.lexbor import LexborHTMLParser

from swiss_courses_mcp.adapters.epfl.records import course
from swiss_courses_mcp.core.html import Node, number, text
from swiss_courses_mcp.core.models import Course
from swiss_courses_mcp.core.text import language_codes


def sections(tree: LexborHTMLParser) -> dict[str, str]:
    """Map each section heading ('Summary', 'Content', ...) to its text."""
    found: dict[str, str] = {}
    for block in tree.css(".course-details > div.mt-5"):
        heading = block.css_first("h2")
        title = text(heading)
        if heading is not None:
            heading.decompose()
        found[title] = text(block, "\n")
    return found


def _summary(tree: LexborHTMLParser) -> dict[str, str]:
    rows: dict[str, str] = {}
    for para in tree.css(".course-summary p"):
        label, sep, value = text(para).partition(":")
        rows[label.strip() if sep else "head"] = value.strip() if sep else label
    return rows


def _plans(tree: LexborHTMLParser) -> list[tuple[str, str, dict[str, str]]]:
    """(programme, '2026-2027 Master semester 1', {'Semester': 'Fall', ...}) per plan."""
    plans = []
    for button in tree.css(".study-plans button"):
        when = text(button.css_first("span"))
        name = text(button).removesuffix(when).strip()
        items: Node | None = button.next
        while items is not None and items.tag != "div":
            items = items.next
        bullets = items.css("li") if items is not None else []
        facts = dict(text(li).partition(": ")[::2] for li in bullets)
        plans.append((name, when, facts))
    return plans


def _semester(plans: list[tuple[str, str, dict[str, str]]]) -> str | None:
    for _, when, facts in plans:
        year = re.match(r"(20\d\d)-20\d\d", when)
        term = facts.get("Semester", "").lower()
        if year and term in {"fall", "spring"}:
            start = int(year.group(1))
            return f"{start}-fall" if term == "fall" else f"{start + 1}-spring"
    return None


def details(tree: LexborHTMLParser, slug: str) -> Course:
    """Coursebook page -> Course."""
    head, info, plans = sections(tree), _summary(tree), _plans(tree)
    code, _, ects = info.get("head", "").partition(" / ")
    return course(
        slug,
        title=text(tree.css_first("h1")) or slug,
        code=code.strip() or None,
        ects=number(ects),
        semester=_semester(plans),
        type=next((f["Type"] for _, _, f in plans if f.get("Type")), None),
        languages=language_codes(info.get("Language")),
        lecturers=[n.strip() for n in info.get("Teacher(s)", "").split(",") if n.strip()],
        programme=list(dict.fromkeys(name for name, _, _ in plans)) or None,
        description="\n\n".join(v for k, v in head.items() if k in {"Summary", "Content"}) or None,
        objectives=head.get("Learning Outcomes"),
        prerequisites=head.get("Learning Prerequisites"),
        assessment=head.get("Assessment methods"),
        source_freshness="live",
    )
