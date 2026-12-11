"""Small text helpers shared by adapters."""

import html
import re

_LANGUAGES = {
    "en": ("english", "englisch", "anglais", "inglese", "en"),
    "de": ("german", "deutsch", "allemand", "tedesco", "de"),
    "fr": ("french", "französisch", "franzoesisch", "français", "francais", "francese", "fr"),
    "it": ("italian", "italienisch", "italien", "italiano", "it"),
}


def html_to_text(raw: str | None) -> str | None:
    """Strip tags and entities; None for empty input."""
    if not raw:
        return None
    text = re.sub(r"<br\s*/?>|</p>|</li>", "\n", raw, flags=re.IGNORECASE)
    text = html.unescape(re.sub(r"<[^>]+>", "", text))
    text = re.sub(r"[ \t]+", " ", re.sub(r"\n\s*\n+", "\n\n", text)).strip()
    return text or None


def language_codes(raw: str | None) -> list[str]:
    """Map free-text language names ('Deutsch/Englisch', 'anglais') to ISO codes."""
    words = re.findall(r"[a-zäöüçé]+", (raw or "").lower())
    return [code for code, names in _LANGUAGES.items() if any(w in names for w in words)]


def first(*values: str | None) -> str | None:
    """Return the first non-empty value."""
    return next((v for v in values if v), None)
