"""Draw docs/map/coverage.svg: which Swiss universities the server covers.

Usage: python docs/map/draw.py
Outlines come from switzerland.json (see extract.py); places and label offsets from places.json.
"""

import json
import math
from pathlib import Path

HERE = Path(__file__).parent
WIDTH, HEIGHT, SCALE = 940, 640, 255
LON0, LAT0, PAD = 5.95, 47.82, 40
COLOURS = {"covered": "#2563EB", "local": "#EA580C", "blocked": "#64748B"}
LEGEND = {
    "covered": "Covered",
    "local": "Covered, but its site blocks cloud hosts (works locally)",
    "blocked": "Not covered yet: blocked or no public catalogue",
}
SOURCE = "Boundaries: Federal Statistical Office (FSO), GEOSTAT"
HALO = "stroke='#ffffff' stroke-width='3' paint-order='stroke' stroke-linejoin='round'"
FONT = "font-family='Inter, &quot;Segoe UI&quot;, Helvetica, Arial, sans-serif' font-size='13'"
SMALL = FONT.replace("font-size='13'", "font-size='11'")
Place = dict[str, object]


def xy(lon: float, lat: float) -> tuple[float, float]:
    """Project lon/lat equirectangularly, scaled for Switzerland's latitude."""
    return PAD + (lon - LON0) * math.cos(math.radians(46.8)) * SCALE, PAD + (LAT0 - lat) * SCALE


def path(rings: list[list[list[float]]]) -> str:
    """Return SVG path data for a list of lon/lat rings."""
    parts = []
    for ring in rings:
        points = " ".join(f"{x:.1f},{y:.1f}" for x, y in (xy(lon, lat) for lon, lat in ring))
        parts.append(f"M{points}Z")
    return "".join(parts)


def label(x: float, y: float, anchor: str, name: str, status: str) -> str:
    """Return one institution name, coloured by status, with a white halo."""
    weight = "600" if status == "covered" else "400"
    return (
        f"<text x='{x:.1f}' y='{y:.1f}' text-anchor='{anchor}' font-weight='{weight}' "
        f"fill='{COLOURS[status]}' {HALO} {FONT}>{name}</text>"
    )


def place(spec: Place) -> str:
    """Return a dot for the city and one label line per institution."""
    x, y = xy(float(spec["lon"]), float(spec["lat"]))  # type: ignore[arg-type]
    names: list[dict[str, str]] = spec["institutions"]  # type: ignore[assignment]
    statuses = [n["status"] for n in names]
    dot = "covered" if "covered" in statuses else statuses[0]
    out = [f"<circle cx='{x:.1f}' cy='{y:.1f}' r='5' fill='{COLOURS[dot]}' stroke='#fff'/>"]
    dx, dy = float(spec["dx"]), float(spec["dy"])  # type: ignore[arg-type]
    for i, n in enumerate(names):
        out.append(label(x + dx, y + dy + 16 * i, str(spec["anchor"]), n["name"], n["status"]))
    return "\n".join(out)


def legend() -> str:
    """Return the key (bottom left) and the data source (bottom right)."""
    out = []
    for i, (status, text) in enumerate(LEGEND.items()):
        y = HEIGHT - 82 + 22 * i
        out.append(f"<circle cx='{PAD + 6}' cy='{y - 4}' r='5' fill='{COLOURS[status]}'/>")
        out.append(f"<text x='{PAD + 18}' y='{y}' fill='#1B1F2A' {FONT}>{text}</text>")
    out.append(
        f"<text x='{WIDTH - 20}' y='{HEIGHT - 16}' text-anchor='end' fill='#64748B' "
        f"{SMALL}>{SOURCE}</text>"
    )
    return "\n".join(out)


def svg() -> str:
    """Return the whole map on a white rounded card."""
    shapes = json.loads((HERE / "switzerland.json").read_text(encoding="utf-8"))
    places = json.loads((HERE / "places.json").read_text(encoding="utf-8"))
    body = [
        f"<path d='{path(shapes['cantons'])}' fill='#f6f8fa' stroke='#E2E8F0' stroke-width='0.8'/>",
        f"<path d='{path(shapes['lakes'])}' fill='#cfe3f5'/>",
        f"<path d='{path(shapes['country'])}' fill='none' stroke='#64748B' stroke-width='1.5'/>",
        *(place(p) for p in places),
        legend(),
    ]
    size = f"width='{WIDTH}' height='{HEIGHT}' viewBox='0 0 {WIDTH} {HEIGHT}'"
    card = f"<rect x='1' y='1' width='{WIDTH - 2}' height='{HEIGHT - 2}' rx='18' fill='#fff' "
    return (
        f"<svg xmlns='http://www.w3.org/2000/svg' {size}>\n{card}stroke='#E2E8F0'/>\n"
        + "\n".join(body)
        + "\n</svg>\n"
    )


if __name__ == "__main__":
    (HERE / "coverage.svg").write_text(svg(), encoding="utf-8")
