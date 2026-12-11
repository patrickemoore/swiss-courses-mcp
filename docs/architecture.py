"""Draw docs/architecture.svg (and the 2x PNG) on the house grid: python docs/architecture.py."""

import base64
import re
import subprocess
from pathlib import Path

HERE = Path(__file__).parent
INK, ACCENT, MUTED, GROUP, BORDER = "#1B1F2A", "#2563EB", "#64748B", "#CBD5E1", "#E2E8F0"
TEXT = "text-anchor='middle'"
FONT = "font-family='Inter, &quot;Segoe UI&quot;, Helvetica, Arial, sans-serif'"
WIDTH, HEIGHT, HALF = 1200, 470, 32
COL = {i: 160 + 220 * i for i in range(5)}
ROW = {0: 150, 1: 320}

# name: (icon file, column, row, label, tech)
NODES = {
    "client": ("client.svg", 0, 0, "MCP client", "Claude, ChatGPT, …"),
    "run": ("cloud-run.png", 1, 0, "MCP server", "Cloud Run, 0 to 1"),
    "adapters": ("python.png", 2, 0, "Adapters", "one per university"),
    "sites": ("catalogue.svg", 4, 0, "Public catalogues", "HTML, JSON, OData"),
    "registry": ("registry.png", 1, 1, "Images", "Artifact Registry"),
    "budget": ("budget.png", 2, 1, "Budget", "hard cap, 1 CHF"),
    "killswitch": ("functions.png", 3, 1, "Kill switch", "Cloud Functions"),
}
ARROWS = [
    ("client", "run", "MCP over HTTP"),
    ("run", "adapters", ""),
    ("adapters", "sites", "1 req/s per host"),
]
# (label, left column, right column, rows)
GROUPS = [("Google Cloud project", 1, 3, (0, 1)), ("Universities", 4, 4, (0, 0))]


def xy(name: str) -> tuple[int, int]:
    """Centre of a node in pixels."""
    _, col, row, *_ = NODES[name]
    return COL[col], ROW[row]


def image(file: str, x: int, y: int) -> str:
    """Inline one icon: Lucide SVGs in ink, product PNGs as data URIs."""
    box = f"x='{x - HALF}' y='{y - HALF}' width='{2 * HALF}' height='{2 * HALF}'"
    if file.endswith(".svg"):
        body = re.search(r"<svg[^>]*>(.*)</svg>", (HERE / "icons" / file).read_text(), re.DOTALL)
        return (
            f"<svg {box} viewBox='0 0 24 24' fill='none' stroke='{INK}' stroke-width='1.5' "
            f"stroke-linecap='round' stroke-linejoin='round'>{body.group(1) if body else ''}</svg>"
        )
    data = base64.b64encode((HERE / "icons" / file).read_bytes()).decode()
    return f"<image {box} href='data:image/png;base64,{data}'/>"


def node(name: str) -> str:
    """One node: icon, a 14 px label 12 px below it and a muted tech line."""
    file, _, _, label, tech = NODES[name]
    x, y = xy(name)
    top = y + HALF + 12 + 14
    return (
        f"{image(file, x, y)}\n<text x='{x}' y='{top}' {TEXT} font-size='14' "
        f"font-weight='600' fill='{INK}' {FONT}>{label}</text>\n<text x='{x}' y='{top + 18}' "
        f"{TEXT} font-size='12' fill='{MUTED}' {FONT}>{tech}</text>"
    )


def arrow(start: str, end: str, caption: str) -> str:
    """Draw a main-path arrow ending 10 px short of the icon, captioned above on white."""
    (x1, y), (x2, _) = xy(start), xy(end)
    a, b, mid, width = x1 + HALF + 10, x2 - HALF - 10, (x1 + x2) // 2, 7 * len(caption) + 12
    line = (
        f"<line x1='{a}' y1='{y}' x2='{b}' y2='{y}' stroke='{ACCENT}' stroke-width='2' "
        "marker-end='url(#head)'/>"
    )
    if not caption:
        return line
    return (
        f"{line}\n<rect x='{mid - width // 2}' y='{y - 30}' width='{width}' height='18' "
        f"fill='#FFFFFF'/>\n<text x='{mid}' y='{y - 17}' {TEXT} font-size='12' fill='{MUTED}' "
        f"{FONT}>{caption}</text>"
    )


def tree() -> str:
    """Join the supporting services to the server with a plain muted tree connector."""
    x, y = xy("run")
    kids = [xy(name)[0] for name in ("registry", "budget", "killswitch")]
    top, bar, low = y + HALF + 56, ROW[1] - HALF - 22, ROW[1] - HALF - 10
    style = f"stroke='{MUTED}' stroke-width='2' fill='none'"
    parts = [f"<path d='M{x},{top} V{bar} M{min(kids)},{bar} H{max(kids)}' {style}/>"]
    parts += [f"<line x1='{k}' y1='{bar}' x2='{k}' y2='{low}' {style}/>" for k in kids]
    return "\n".join(parts)


def group(label: str, left: int, right: int, rows: tuple[int, int]) -> str:
    """Draw a dashed boundary box with its uppercase name top-left inside."""
    x, y = COL[left] - 100, ROW[rows[0]] - HALF - 44
    w, h = COL[right] - COL[left] + 200, ROW[rows[1]] - ROW[rows[0]] + 2 * HALF + 44 + 58
    return (
        f"<rect x='{x}' y='{y}' width='{w}' height='{h}' rx='12' fill='none' stroke='{GROUP}' "
        f"stroke-width='1.5' stroke-dasharray='6 4'/>\n<text x='{x + 14}' y='{y + 22}' "
        f"font-size='12' fill='{MUTED}' letter-spacing='0.5' {FONT}>{label.upper()}</text>"
    )


def svg() -> str:
    """Assemble the drawing on the white rounded card."""
    head = (
        "<defs><marker id='head' viewBox='0 0 10 10' refX='9' refY='5' markerWidth='6' "
        "markerHeight='6' orient='auto'>"
        f"<path d='M0,0 L10,5 L0,10 z' fill='{ACCENT}'/></marker></defs>"
    )
    body = [group(*g) for g in GROUPS] + [node(n) for n in NODES] + [arrow(*a) for a in ARROWS]
    return (
        f"<svg xmlns='http://www.w3.org/2000/svg' width='{WIDTH}' height='{HEIGHT}' "
        f"viewBox='0 0 {WIDTH} {HEIGHT}'>\n{head}\n<rect x='0.5' y='0.5' width='{WIDTH - 1}' "
        f"height='{HEIGHT - 1}' rx='16' fill='#FFFFFF' stroke='{BORDER}'/>\n"
        + "\n".join([*body, tree()])
        + "\n</svg>\n"
    )


if __name__ == "__main__":
    (HERE / "architecture.svg").write_text(svg(), encoding="utf-8")
    png = [
        "uvx",
        "cairosvg",
        str(HERE / "architecture.svg"),
        "-s",
        "2",
        "-o",
        str(HERE / "architecture.png"),
    ]
    subprocess.run(png, check=True)  # noqa: S603 - fixed command, documented tool
