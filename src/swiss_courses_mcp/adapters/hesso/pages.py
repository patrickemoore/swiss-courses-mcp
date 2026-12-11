"""Parse the module cards and pagination of the HES-SO Master module pages."""

import re
from dataclasses import dataclass
from urllib.parse import urljoin

from selectolax.lexbor import LexborHTMLParser

from swiss_courses_mcp.core.html import Node, text

SITE = "https://www.hes-so.ch"
PAGE_NUMBER = re.compile(r"currentPage%5D=(\d+)")
LINK_LINE = re.compile(r"^(Lien vers|Link to)", re.IGNORECASE)


@dataclass(frozen=True)
class Module:
    """One card: code, title, the free-text lines under it and the description link."""

    programme: str
    code: str
    title: str
    details: tuple[str, ...]
    link: str | None


def page_links(tree: LexborHTMLParser) -> list[str]:
    """Absolute URLs of the other result pages (page 1 is the plain URL)."""
    hrefs = [a.attributes.get("href") or "" for a in tree.css("a.page-link")]
    pages = [h for h in hrefs if (m := PAGE_NUMBER.search(h)) and m.group(1) != "1"]
    return [urljoin(SITE, h) for h in dict.fromkeys(pages)]


def _link(body: Node | None) -> str | None:
    anchor = body.css_first("a[href]") if body else None
    return urljoin(SITE, anchor.attributes.get("href") or "") if anchor else None


def _card(card: Node, programme: str) -> Module | None:
    heading = text(card.css_first(".header h4"))
    if not heading:
        return None
    body = card.css_first("[itemprop=description]")
    paras = [text(p) for p in body.css("p")] if body else []
    details = [p for p in paras if p and not LINK_LINE.match(p)]
    code, _, title = (part.strip() for part in heading.partition(" - "))
    if not title:
        title = details.pop(0) if details else code
    return Module(programme, code, title, tuple(details), _link(body))


def modules(tree: LexborHTMLParser, programme: str) -> list[Module]:
    """Every module card on one result page."""
    found = [_card(card, programme) for card in tree.css(".card")]
    return [m for m in found if m is not None]
