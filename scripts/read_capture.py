"""Download captures for a commit: python scripts/read_capture.py SHA OUTDIR (needs gh)."""

import base64
import gzip
import json
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

REPO = "repos/patrickemoore/swiss-courses-mcp"
NAME = re.compile(r"^capture (?P<name>\S+) (?P<index>\d+)/(?P<total>\d+)$")


def runs(sha: str) -> list[dict[str, object]]:
    """Every check run on ``sha`` (paged by hand; --paginate can stop early)."""
    found: list[dict[str, object]] = []
    for page in range(1, 20):
        url = f"{REPO}/commits/{sha}/check-runs?per_page=100&page={page}"
        command = ["gh", "api", url]
        batch = json.loads(subprocess.check_output(command))["check_runs"]  # noqa: S603
        found += batch
        if len(batch) < 100:  # noqa: PLR2004
            return found
    return found


def main(sha: str, out: Path) -> None:
    """Reassemble each capture into OUTDIR/<name> and print its status line."""
    parts: dict[str, dict[int, str]] = defaultdict(dict)
    titles: dict[str, str] = {}
    for run in runs(sha):
        match = NAME.match(str(run["name"]))
        if match:
            output = run["output"]
            assert isinstance(output, dict)  # noqa: S101
            parts[match["name"]][int(match["index"])] = output.get("text") or ""
            titles[match["name"]] = f"{output.get('title')} ({output.get('summary')})"
    out.mkdir(parents=True, exist_ok=True)
    for name, chunks in sorted(parts.items()):
        encoded = "".join(chunks[i] for i in sorted(chunks))
        (out / name).write_bytes(gzip.decompress(base64.b64decode(encoded)) if encoded else b"")
        print(f"{name}: {titles[name]}")


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]))
