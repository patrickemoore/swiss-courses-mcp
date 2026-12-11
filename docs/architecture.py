"""Draw docs/architecture.svg by hand on a fixed grid: python docs/architecture.py."""

import base64
from pathlib import Path

HERE = Path(__file__).parent
ICON = 64
FONT = "font-family='-apple-system,Segoe UI,Helvetica,Arial,sans-serif' fill='#1f2328'"

# name: (icon file, centre x, centre y, label lines)
NODES = {
    "client": ("client.png", 110, 110, ["MCP client", "Claude, ChatGPT, …"]),
    "run": ("cloud-run.png", 350, 110, ["swiss-courses-mcp", "Cloud Run, 0 to 1 instance"]),
    "adapters": ("python.png", 590, 110, ["Adapters", "one per university"]),
    "sites": ("catalogue.png", 830, 110, ["University", "catalogues (public)"]),
    "registry": ("registry.png", 200, 330, ["Artifact Registry", "container images"]),
    "budget": ("budget.png", 350, 330, ["Budget", "hard cap, 1 CHF"]),
    "killswitch": ("functions.png", 500, 330, ["Kill switch", "detaches billing"]),
}
# (from, to, caption)
ARROWS = [
    ("client", "run", "MCP over HTTP"),
    ("run", "adapters", "in parallel"),
    ("adapters", "sites", "1 req/s per host"),
]


def icon(name: str) -> str:
    """Return one node: the inlined icon and its label lines."""
    file, x, y, lines = NODES[name]
    data = base64.b64encode((HERE / "icons" / file).read_bytes()).decode()
    half = ICON // 2
    out = [
        (
            f"<image x='{x - half}' y='{y - half}' width='{ICON}' height='{ICON}' "
            f"href='data:image/png;base64,{data}'/>"
        ),
    ]
    for i, line in enumerate(lines):
        weight = "600" if i == 0 else "400"
        size = 15 if i == 0 else 13
        out.append(
            f"<text x='{x}' y='{y + half + 24 + 18 * i}' text-anchor='middle' "
            f"font-size='{size}' font-weight='{weight}' {FONT}>{line}</text>",
        )
    return "\n".join(out)


def arrow(start: str, end: str, caption: str) -> str:
    """Return a horizontal arrow between two nodes on the same row, captioned above."""
    _, x1, y, _ = NODES[start]
    _, x2, _, _ = NODES[end]
    gap = ICON // 2 + 14
    mid = (x1 + x2) // 2
    return (
        f"<line x1='{x1 + gap}' y1='{y}' x2='{x2 - gap}' y2='{y}' stroke='#57606a' "
        f"stroke-width='2' marker-end='url(#head)'/>\n"
        f"<text x='{mid}' y='{y - 12}' text-anchor='middle' font-size='12' {FONT}>{caption}</text>"
    )


def tree() -> str:
    """Join the supporting services to the server with a plain tree connector."""
    _, x, top, _ = NODES["run"]
    xs = [NODES[name][1] for name in ("registry", "budget", "killswitch")]
    start, bar, end = top + ICON // 2 + 50, 236, NODES["budget"][2] - ICON // 2 - 8
    style = "stroke='#8c959f' stroke-width='2' fill='none'"
    parts = [f"<line x1='{x}' y1='{start}' x2='{x}' y2='{bar}' {style}/>"]
    parts.append(f"<line x1='{min(xs)}' y1='{bar}' x2='{max(xs)}' y2='{bar}' {style}/>")
    parts += [f"<line x1='{cx}' y1='{bar}' x2='{cx}' y2='{end}' {style}/>" for cx in xs]
    return "\n".join(parts)


def svg() -> str:
    """Assemble the whole drawing on a white rounded card."""
    width, height = 940, 440
    head = (
        "<defs><marker id='head' viewBox='0 0 10 10' refX='9' refY='5' markerWidth='8' "
        "markerHeight='8' orient='auto'>"
        "<path d='M0,0 L10,5 L0,10 z' fill='#57606a'/></marker></defs>"
    )
    body = [icon(name) for name in NODES] + [arrow(*a) for a in ARROWS] + [tree()]
    return (
        f"<svg xmlns='http://www.w3.org/2000/svg' width='{width}' height='{height}' "
        f"viewBox='0 0 {width} {height}'>\n{head}\n"
        f"<rect x='1' y='1' width='{width - 2}' height='{height - 2}' rx='18' fill='#ffffff' "
        f"stroke='#d0d7de'/>\n" + "\n".join(body) + "\n</svg>\n"
    )


if __name__ == "__main__":
    (HERE / "architecture.svg").write_text(svg(), encoding="utf-8")
