"""Fail when a Python file exceeds 100 lines or a function exceeds 20 lines.

Usage: python scripts/check_limits.py [paths...]   (default: src tests scripts)
"""

import ast
import sys
from collections.abc import Iterator
from pathlib import Path

MAX_FILE_LINES = 100
MAX_FUNCTION_LINES = 20
DEFAULT_ROOTS = ("src", "tests", "scripts")


def python_files(roots: list[str]) -> Iterator[Path]:
    """Yield every .py file under the given roots."""
    for root in roots:
        path = Path(root)
        yield from [path] if path.is_file() else sorted(path.rglob("*.py"))


def function_length(node: ast.FunctionDef | ast.AsyncFunctionDef) -> int:
    """Count lines from the def (after decorators) to the end of the body."""
    return (node.end_lineno or node.lineno) - node.lineno + 1


def problems(path: Path) -> Iterator[str]:
    """Yield a message for every limit ``path`` breaks."""
    source = path.read_text(encoding="utf-8")
    lines = source.count("\n") + (0 if source.endswith("\n") else 1)
    if lines > MAX_FILE_LINES:
        yield f"{path}: {lines} lines (max {MAX_FILE_LINES})"
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
            length = function_length(node)
            if length > MAX_FUNCTION_LINES:
                yield f"{path}:{node.lineno} {node.name}: {length} lines (max {MAX_FUNCTION_LINES})"


def main(argv: list[str]) -> int:
    """Check every file and return a process exit code."""
    found = [p for f in python_files(argv or list(DEFAULT_ROOTS)) for p in problems(f)]
    for message in found:
        print(message)
    print("limits: ok" if not found else f"limits: {len(found)} problem(s)")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
