"""Command line entry point: ``swiss-courses-mcp [--transport stdio|http]``."""

import argparse
import os
from collections.abc import Sequence

from mcp.server.transport_security import TransportSecuritySettings

from swiss_courses_mcp import __version__
from swiss_courses_mcp.adapters.registry import build_adapters
from swiss_courses_mcp.catalogue import Catalogue
from swiss_courses_mcp.core.http import Fetcher
from swiss_courses_mcp.server.app import build_server


def parse_args(argv: Sequence[str] | None) -> argparse.Namespace:
    """Parse command line options; PORT from the environment wins for hosting."""
    parser = argparse.ArgumentParser(prog="swiss-courses-mcp", description=__doc__)
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("--transport", choices=("stdio", "http"), default="stdio")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8000")))
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> None:
    """Run the server over the chosen transport."""
    args = parse_args(argv)
    server = build_server(Catalogue(build_adapters(Fetcher())))
    if args.transport == "stdio":
        server.run("stdio")
        return
    # Public, read-only data and no auth: DNS-rebinding checks would only block proxies.
    security = TransportSecuritySettings(enable_dns_rebinding_protection=False)
    server.run(
        "streamable-http",
        host=args.host,
        port=args.port,
        stateless_http=True,
        transport_security=security,
    )
