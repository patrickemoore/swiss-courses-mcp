# Swiss Course Catalogues

![Swiss Course Catalogues: a map of Switzerland with the 17 universities whose course catalogues it searches](docs/hero.png)

[![CI](https://github.com/patrickemoore/swiss-courses-mcp/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/patrickemoore/swiss-courses-mcp/actions/workflows/ci.yml)
[![Coverage](https://codecov.io/gh/patrickemoore/swiss-courses-mcp/branch/main/graph/badge.svg)](https://codecov.io/gh/patrickemoore/swiss-courses-mcp)
[![Licence](https://img.shields.io/github/license/patrickemoore/swiss-courses-mcp)](LICENSE)

An MCP server that searches the public course catalogues of Swiss universities live, so Claude,
ChatGPT or any MCP client can answer "which universities teach machine learning in English this
fall?" from each university's own catalogue.

![Architecture](docs/architecture.svg)

## What it does

| Tool | Returns | Read-only |
| --- | --- | --- |
| `list_universities` | Covered universities, capabilities, freshness, optional live health check | yes |
| `list_semesters` | Semesters one catalogue offers, with native codes | yes |
| `search_courses` | Matching courses across universities, plus per-university errors | yes |
| `get_course` | Full details of one course, fetched live | yes |
| `list_programmes` | Programme tree where the catalogue publishes one (Basel) | yes |
| `search` | ChatGPT-style search: ids, titles and links for the current semester | yes |
| `fetch` | ChatGPT-style fetch: one course as a document | yes |


Semesters are written `2026-fall` or `2027-spring` (`HS26` and `FS27` work too). Every course
keeps its native code and links to its page in the source catalogue. Each adapter maps one
catalogue onto a shared schema; `search_courses` asks them in parallel, and a broken site only
shows up under `errors`.

## Coverage

| University | Source | Freshness |
| --- | --- | --- |
| ETH Zurich (`eth`) | [vvzapi.ch](https://vvzapi.ch), a community API over the VVZ | daily |
| EPFL (`epfl`) | Daily index of edu.epfl.ch study plans; coursebook pages for details | daily |
| University of Zurich (`uzh`) | Anonymous OData API behind courses.uzh.ch | live |
| University of Basel (`unibas`) | Vorlesungsverzeichnis search (HTML) and programme tree (JSON) | live |
| University of Geneva (`unige`) | REST API behind pgc.unige.ch | live |
| University of Bern (`unibe`) | KSL public course search (Wicket HTML) | live |
| USI (`usi`) | search.usi.ch (HTML); blocked from cloud hosts by Cloudflare, works locally | live |
| University of Fribourg (`unifr`) | unifr.ch timetable (HTML) | live |
| University of Neuchâtel (`unine`) | Published study plans (HTML), indexed daily | daily |
| University of Lucerne (`unilu`) | portal.unilu.ch Vorlesungsverzeichnis (HTML) | live |
| UniDistance Suisse (`unidistance`) | Module lists on the fernuni.ch programme pages (HTML), cached daily | daily |
| Zurich University of the Arts (`zhdk`) | Vorlesungsverzeichnis search and course pages (HTML), sessions (JSON) | live |
| FHNW (`fhnw`) | Anonymous JSON API behind modulbeschreibungen.webapps.fhnw.ch | live |
| Bern University of Applied Sciences (`bfh`) | Public IS-Academia portal (is-a.bfh.ch), XML cells | live |
| HES-SO (`hesso`) | Module lists of the joint HES-SO Masters (MSE, MLS) on hes-so.ch (HTML) | daily |
| OST Eastern Switzerland UAS (`ost`) | studien.ost.ch module overview (HTML, cached daily) and per-module JSON | daily |
| SUPSI (`supsi`) | Module cards on supsi.ch programme pages (HTML), indexed daily; module pages live | daily |


UNIL, ZHAW, HSG, HSLU, FHGR, PH Zürich and the Graduate Institute are blocked for now; see
[docs/universities.md](docs/universities.md).

## Demo

The hosted instance needs no account or install:
[add it to Claude](https://claude.ai/customize/connectors?modal=add-custom-connector&connectorName=Swiss%20Course%20Catalogues&connectorUrl=https%3A%2F%2Fswiss-courses-mcp-53157431770.europe-west1.run.app%2Fmcp),
or add `https://swiss-courses-mcp-53157431770.europe-west1.run.app/mcp` as a remote MCP server in any client. Then ask, for example:

- "Which Swiss universities teach machine learning in English in fall 2026?"
- "Compare the introductory statistics courses at UZH, Basel and Bern this spring."
- "Show me the full description and ECTS of EPFL's course on computer vision."

It scales to zero behind a hard spending cap, so the first call after a quiet spell takes a few seconds.
It is listed in the [MCP Registry](https://registry.modelcontextprotocol.io/v0/servers?search=io.github.patrickemoore/swiss-courses-mcp)
as `io.github.patrickemoore/swiss-courses-mcp`.

## Setup

To run it locally you need [uv](https://docs.astral.sh/uv/). Add this to your MCP client's
configuration (Claude Desktop: Settings, Developer, Edit Config):

```json
{
  "mcpServers": {
    "swiss-courses": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/patrickemoore/swiss-courses-mcp", "swiss-courses-mcp"]
    }
  }
}
```

To host it over streamable HTTP: `docker build -t swiss-courses-mcp .` then
`docker run -p 8080:8080 swiss-courses-mcp` serves `http://localhost:8080/mcp`. The public
instance runs on Cloud Run: [docs/deploy.md](docs/deploy.md).

## Checking that it works

```bash
uv sync --frozen
uv run pytest                # unit and end-to-end tests on recorded responses
uv run pytest -m live        # hits the real catalogues (needs open internet)
```

CI runs the tests on Linux, macOS and Windows on every push, and the live check daily.
What has been verified against the real sites: [docs/verification.md](docs/verification.md).

## Rules it follows

- Public, read-only data only. No login anywhere, and every tool is marked read-only.
- Responses are cached (searches 1 h, course details 6 h, semester lists 24 h).
- At most one request per second per host, with a User-Agent that names the project.
- Sites that block automated clients stay blocked; it never works around them.

## Docs

[Design](docs/design.md), [universities](docs/universities.md), [deployment](docs/deploy.md),
[cost](docs/cost.md), [development](docs/development.md) and [contributing](CONTRIBUTING.md).

## Disclaimer

This is an unofficial, independent project, not affiliated with or endorsed by any of the
universities. Catalogue data belongs to them and may be incomplete or out of date, so check
the official page before you rely on it. You are responsible for using it within each
catalogue's terms. More in [docs/disclaimer.md](docs/disclaimer.md).

## Licence

[Apache-2.0](LICENSE).
