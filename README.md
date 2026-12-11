# swiss-courses-mcp

An MCP server that searches the course catalogues of Swiss universities, live. Ask Claude
(or ChatGPT, or any MCP client) "which universities teach machine learning in English this
fall?" and it queries each university's own public catalogue at that moment.

It uses public, read-only data only. No student login anywhere.

## Coverage

![Map of Switzerland showing the 17 covered universities and the 7 that are blocked for now](docs/map/coverage.svg)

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

## Tools

| Tool | Returns | Read-only |
| --- | --- | --- |
| `list_universities` | Covered universities, capabilities, freshness, optional live health check | yes |
| `list_semesters` | Semesters one catalogue offers, with native codes | yes |
| `search_courses` | Matching courses across universities, plus per-university errors | yes |
| `get_course` | Full details of one course, fetched live | yes |
| `list_programmes` | Programme tree where the catalogue publishes one (Basel) | yes |
| `search` | ChatGPT-style search: ids, titles and links for the current semester | yes |
| `fetch` | ChatGPT-style fetch: one course as a document | yes |

Semesters are written `2026-fall` or `2027-spring` (`HS26` and `FS27` work too). Every
course keeps its native code and links to its page in the source catalogue.

## How it works

![Architecture: an MCP client calls the server on Cloud Run, which queries one adapter per university in parallel against the public catalogues. Artifact Registry, a 1 CHF budget and a billing kill switch sit under the server.](docs/architecture.svg)

Each adapter maps its catalogue onto one schema (`Course`, `Semester`, `Programme`).
`search_courses` asks the selected adapters in parallel and merges the answers; a broken
site only shows up as an entry under `errors`. Design notes: [docs/design.md](docs/design.md).

## Quick start

The hosted instance needs no install: add `https://swiss-courses-mcp-53157431770.europe-west1.run.app/mcp`
as a remote MCP connector (Claude: Settings → Connectors → Add custom connector). It is listed in the
[official MCP Registry](https://registry.modelcontextprotocol.io/v0/servers?search=io.github.patrickemoore/swiss-courses-mcp)
as `io.github.patrickemoore/swiss-courses-mcp`. It scales to zero and
sits behind a hard spending cap, so the first call after a quiet spell takes a few seconds.

To run it locally instead, you need [uv](https://docs.astral.sh/uv/). Add this to your MCP client's configuration
(Claude Desktop: Settings → Developer → Edit Config):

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

To host it over streamable HTTP (for remote connectors; the public instance runs on Cloud Run, see [docs/deploy.md](docs/deploy.md)):

```bash
docker build -t swiss-courses-mcp .
docker run -p 8080:8080 swiss-courses-mcp      # serves http://localhost:8080/mcp
```

## Checking that it works

```bash
uv sync
uv run pytest                # unit and end-to-end tests on recorded responses
uv run pytest -m live        # hits the real catalogues (needs open internet)
```

CI runs the first on Linux, macOS and Windows on every push, and the live check on every push and daily (it reports but does not gate).
What has been verified against the real sites, and when: [docs/verification.md](docs/verification.md).

## Being a good citizen

- Responses are cached (searches 1 h, course details 6 h, semester lists 24 h).
- At most one request per second per host.
- The User-Agent names this project and links its issue tracker; set
  `SWISS_COURSES_CONTACT` to your own address when you run a public instance.

## Development

See [docs/development.md](docs/development.md) for the layout, the CI gates and how to add
a university.

## Disclaimer

This is an unofficial, independent project, not affiliated with or endorsed by any of the
universities or by vvzapi.ch. Catalogue data belongs to the universities and may be
incomplete or out of date; check the official page before you rely on it. Provided as is,
under the Apache-2.0 licence. More in [docs/disclaimer.md](docs/disclaimer.md).
