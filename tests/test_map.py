"""The README map (docs/map/places.json) lists exactly the universities the server ships."""

import json
from pathlib import Path

from swiss_courses_mcp.adapters.registry import ADAPTER_TYPES

PLACES = json.loads(
    (Path(__file__).parent.parent / "docs" / "map" / "places.json").read_text(encoding="utf-8")
)


def test_map_shows_every_adapter_and_nothing_else() -> None:
    """Add a dot (with its adapter id) to places.json, then run docs/map/draw.py."""
    on_map = {i["id"] for place in PLACES for i in place["institutions"] if "id" in i}
    assert on_map == {adapter.id for adapter in ADAPTER_TYPES}


def test_only_covered_institutions_carry_an_id() -> None:
    """A blocked institution has no adapter, so it has no id."""
    for place in PLACES:
        for institution in place["institutions"]:
            assert ("id" in institution) == (institution["status"] != "blocked")
