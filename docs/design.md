# Design notes

Decisions made while building, with the reasoning.

## Scope
- **Public, read-only data.** No adapter logs in or uses a student session. That keeps the
  server safe to host publicly and is why there is no OAuth: there is no user data to protect.
  Claude and ChatGPT both accept connectors without authentication.
- **Live by default.** Every request goes to the source at request time (through a short cache).
  ETH is the exception: vvzapi.ch scrapes the VVZ nightly, which meets the "refreshed at least
  daily" bar. Results say which applies in `sourceFreshness`.
- **Universities of applied sciences** are out of scope for v1.

## Architecture
- One adapter per university (`src/swiss_courses_mcp/adapters/<id>/`), all implementing
  `Adapter`: `search`, `get_course`, `list_semesters`, optional `list_programmes`, `health`.
- Adapters return the common schema (`core/models.py`). Native ids and codes are kept; only
  what search needs is normalised (semester, ECTS, language as ISO codes, level).
- Language, level and ECTS filters are applied centrally (`core/filters.py`) after each
  adapter returns, so every university filters the same way. A course whose source doesn't
  state a field is not filtered out on that field.
- `Catalogue.search` runs adapters with `asyncio.gather` and a 25 s timeout each. Failures turn
  into `errors[]` entries; the call itself succeeds.
- Merged results are ordered by a simple title match score. There is no cross-university
  relevance model; the source order is kept within ties.
- Expected failures (unknown university, bad semester, unsupported operation, the source
  returning an HTTP error) become MCP tool errors whose message reaches the model. Anything
  else is logged as a crash and the model sees a generic error.

## Course ids
`<uni>:<native>`, where native is whatever the source needs to fetch details again:
UZH `2026-fall:50464762` (module id plus semester, since details are per semester), ETH the
learning-unit id, UNIGE the teaching `resId` (`2026-223O341`), Basel the internal `id`
parameter, USI the course number, Fribourg the `show` parameter, Neuchâtel the course code
(`5EN1014`).

## Politeness
- Cache in memory: searches 1 h, details 6 h, semester lists 24 h.
- One request per second per host (`core/ratelimit.py`), across all users of an instance.
- User-Agent `swiss-courses-mcp/<version> (+<contact>)`, contact defaulting to this repo's
  issue tracker and overridable with `SWISS_COURSES_CONTACT`.

## Language
English is requested where the source offers it (UZH `sap-language=EN`, Basel `/en/`, USI
`/en/`, Fribourg `/en/`). Original titles are returned; `titleEn` is filled where the source
has a separate English title (ETH, UNIGE).
