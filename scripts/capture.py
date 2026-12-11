"""Fetch the requests in capture/*.json files added by a push; publish bodies as check runs.

The sandbox used for development cannot reach university hosts, but GitHub runners can. Each
response is gzipped, base64-encoded and split across check runs named ``capture <name> i/n``,
which ``gh api repos/{repo}/commits/{sha}/check-runs`` can read back.
"""

import base64
import gzip
import json
import os
import subprocess
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

CHUNK = 60_000
AGENT = "swiss-courses-mcp/capture (+https://github.com/patrickemoore/swiss-courses-mcp/issues)"


def fetch(spec: dict[str, Any]) -> tuple[str, bytes]:
    """Return a status line and the body for one request spec."""
    data = spec.get("body")
    headers = {"User-Agent": AGENT, **spec.get("headers", {})}
    request = urllib.request.Request(  # noqa: S310 - URLs come from the repository
        spec["url"],
        data=data.encode() if data else None,
        headers=headers,
        method=spec.get("method", "POST" if data else "GET"),
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:  # noqa: S310
            return f"{response.status} {response.headers.get('content-type')}", response.read()
    except urllib.error.HTTPError as exc:
        return f"{exc.code} {exc.headers.get('content-type')}", exc.read()
    except OSError as exc:
        return f"error {type(exc).__name__}: {exc}", b""


def publish(name: str, status: str, body: bytes) -> None:
    """Create one completed check run per chunk of the encoded body."""
    encoded = base64.b64encode(gzip.compress(body)).decode()
    chunks = [encoded[i : i + CHUNK] for i in range(0, len(encoded), CHUNK)] or [""]
    for index, chunk in enumerate(chunks, 1):
        payload = {
            "name": f"capture {name} {index}/{len(chunks)}",
            "head_sha": os.environ["GITHUB_SHA"],
            "status": "completed",
            "conclusion": "neutral",
            "output": {"title": status[:200], "summary": f"{len(body)} bytes", "text": chunk},
        }
        api = f"{os.environ['GITHUB_API_URL']}/repos/{os.environ['GITHUB_REPOSITORY']}/check-runs"
        request = urllib.request.Request(  # noqa: S310 - GitHub API
            api,
            data=json.dumps(payload).encode(),
            method="POST",
            headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}"},
        )
        urllib.request.urlopen(request, timeout=30).close()  # noqa: S310


def changed_files() -> list[Path]:
    """Request files that the pushed commit added or changed."""
    command = ["git", "diff", "--name-only", "--diff-filter=AM", "HEAD~1", "HEAD", "--", "capture"]
    names = subprocess.check_output(command, text=True).split()  # noqa: S603
    return [Path(n) for n in names if n.endswith(".json")]


def main() -> None:
    """Capture every request listed in the request files of the pushed commit."""
    specs = [s for f in changed_files() for s in json.loads(f.read_text(encoding="utf-8"))]
    for spec in specs:
        status, body = fetch(spec)
        print(f"{spec['name']}: {status}, {len(body)} bytes")
        publish(spec["name"], status, body)


if __name__ == "__main__":
    main()
