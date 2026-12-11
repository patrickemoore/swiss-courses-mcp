# Development

```bash
uv sync
uv run pytest                      # tests with branch coverage gate (90%)
uv run ruff format . && uv run ruff check .
uv run mypy src tests scripts --exclude scripts/vulture_whitelist.py
uv run python scripts/check_limits.py   # max 100 lines per file, 20 per function
uv run vulture && uv run deptry src
```

## Layout
```
src/swiss_courses_mcp/
  core/        schema, HTTP fetcher, cache, rate limiter, semesters, filters, text and HTML helpers
  adapters/    one package per university, plus base.py (interface) and registry.py
  server/      MCP server; tools/ has one module per tool
  catalogue.py fan-out search across adapters
  cli.py       stdio or streamable HTTP
tests/         mirrors src; fixtures/ holds recorded responses; live/ hits the real sites
```

## Adding a university
1. Create `adapters/<id>/` with an `Adapter` subclass; keep parsing in separate modules.
2. Record trimmed responses under `tests/fixtures/<id>/` (replace personal names).
3. Write tests with `respx` against those fixtures.
4. Add the class to `adapters/registry.py`; the live test picks it up automatically.
5. Update the coverage table in the README and `docs/universities.md`.

## CI
Every push runs lint, types, limits, dead-code and dependency checks, tests on Linux, macOS
and Windows, a commit-authorship check and a container build with a smoke test. The `All
checks` job gates them. A `live` job runs against the real catalogues on every push and daily; it reports each adapter as an annotation and does not gate.
Work is pushed to a branch and `main` is fast-forwarded once `All checks` is green.
