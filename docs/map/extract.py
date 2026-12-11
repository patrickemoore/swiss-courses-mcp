"""Extract simplified outlines for docs/map.py from swiss-maps' ch-combined.json (TopoJSON).

Usage: python docs/map/extract.py path/to/ch-combined.json
Writes docs/map/switzerland.json: lon/lat rings of the country, the cantons and the lakes.
Source: Federal Statistical Office (FSO), GEOSTAT, via the swiss-maps npm package.
"""

import json
import sys
from pathlib import Path

Point = tuple[float, float]
MIN_STEP = 0.007  # degrees; drops points closer than ~500 m to the last kept one
MIN_LAKE_POINTS = 12


def decode(topo: dict[str, object]) -> list[list[Point]]:
    """Absolute lon/lat coordinates of every arc."""
    transform = topo["transform"]
    assert isinstance(transform, dict)  # noqa: S101 - narrows the type for mypy
    (sx, sy), (tx, ty) = transform["scale"], transform["translate"]
    arcs = []
    for raw in topo["arcs"]:  # type: ignore[attr-defined]
        x = y = 0
        points = []
        for dx, dy in raw:
            x, y = x + dx, y + dy
            points.append((x * sx + tx, y * sy + ty))
        arcs.append(points)
    return arcs


def ring(arcs: list[list[Point]], indices: list[int]) -> list[Point]:
    """Join arcs into one ring; a negative index ~i means arc i reversed."""
    points: list[Point] = []
    for index in indices:
        arc = arcs[index] if index >= 0 else arcs[~index][::-1]
        points.extend(arc if not points else arc[1:])
    return simplify(points)


def simplify(points: list[Point]) -> list[Point]:
    """Keep a point only once it is MIN_STEP away from the last kept one, rounded."""
    kept = [points[0]]
    for lon, lat in points[1:]:
        if abs(lon - kept[-1][0]) + abs(lat - kept[-1][1]) >= MIN_STEP:
            kept.append((lon, lat))
    return [(round(lon, 3), round(lat, 3)) for lon, lat in kept]


def rings(topo: dict[str, object], name: str) -> list[list[Point]]:
    """Outer and inner rings of every polygon in one TopoJSON object."""
    arcs = decode(topo)
    found = []
    for geometry in topo["objects"][name]["geometries"]:  # type: ignore[index]
        polygons = geometry["arcs"] if geometry["type"] == "MultiPolygon" else [geometry["arcs"]]
        found += [ring(arcs, part) for polygon in polygons for part in polygon]
    return found


if __name__ == "__main__":
    topo = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    shapes = {name: rings(topo, name) for name in ("country", "cantons", "lakes")}
    shapes["lakes"] = [r for r in shapes["lakes"] if len(r) >= MIN_LAKE_POINTS]
    out = Path(__file__).with_name("switzerland.json")
    out.write_text(json.dumps(shapes, separators=(",", ":")), encoding="utf-8")
