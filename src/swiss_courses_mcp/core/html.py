"""HTML parsing helpers on top of selectolax (lexbor)."""

import re

from selectolax.lexbor import LexborHTMLParser, LexborNode

Node = LexborNode


def parse(html: str) -> LexborHTMLParser:
    """Parse a document or fragment."""
    return LexborHTMLParser(html)


def text(node: Node | None, separator: str = " ") -> str:
    """Visible text with whitespace collapsed (newlines kept when ``separator`` is one)."""
    if node is None:
        return ""
    raw = node.text(separator=separator, strip=True)
    lines = (re.sub(r"[ \t\xa0]+", " ", line).strip() for line in raw.split("\n"))
    return "\n".join(line for line in lines if line)


def lines(node: Node | None) -> list[str]:
    """Text split on line breaks and block boundaries."""
    return [line for line in text(node, "\n").split("\n") if line]


def label_rows(tree: LexborHTMLParser | Node) -> dict[str, Node]:
    """Map 'label' -> value cell for every two-cell table row."""
    rows: dict[str, Node] = {}
    for row in tree.css("tr"):
        cells = [c for c in row.iter() if c.tag in {"td", "th"}]
        if len(cells) == 2:  # noqa: PLR2004 - label and value
            rows.setdefault(text(cells[0]), cells[1])
    return rows


def number(raw: str | None) -> float | None:
    """First decimal number in ``raw`` ('6.0', '2 CP', '3,5')."""
    match = re.search(r"\d+(?:[.,]\d+)?", raw or "")
    return float(match.group().replace(",", ".")) if match else None
