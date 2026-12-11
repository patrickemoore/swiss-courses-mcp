# Contributing

Issues and small fixes are welcome. For anything bigger, such as a new university, open an issue
first so we can agree on the source and approach.

## Development setup

You need [uv](https://docs.astral.sh/uv/). Then:

```bash
uv sync --frozen
uv run pytest                 # unit and end-to-end tests, no network
uv run pytest -m live         # optional: hits the real catalogues
```

## Checks a change must pass

CI runs these on every push, on Linux, macOS and Windows:

```bash
uv run ruff format --check .
uv run ruff check .
uv run mypy src tests scripts --exclude scripts/vulture_whitelist.py
uv run python scripts/check_limits.py   # at most 100 lines per file, 20 per function
uv run vulture
uv run deptry src
uv run pytest --cov                     # at least 90% branch coverage
```

Shell scripts must pass `shellcheck` and `shfmt -i 2 -ci -d`.

## Adding a university

Each university is one package in `src/swiss_courses_mcp/adapters/`, registered in
`adapters/registry.py`, with sanitised fixtures in `tests/fixtures/<id>/`. Add it to the README
table, `docs/universities.md` and `docs/map/places.json`, then redraw the map with
`python docs/map/draw.py`. Tests fail if the map or README drift from the code.

More detail: [docs/development.md](docs/development.md).
