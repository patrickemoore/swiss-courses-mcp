# Universities

Status as of 11 December 2026. "Endpoint" is what the adapter calls.

| Id | University | Endpoint | Search | Details | Notes |
| --- | --- | --- | --- | --- | --- |
| `uzh` | Zurich | OData V4 `SMSearch`; V2 `SmDetailsSet(SmObjId,PiqYear,PiqSession)` | yes | yes | Semester codes: academic year start + `003` fall / `004` spring. Details answer 500 unless `$expand` matches the UI's list |
| `eth` | ETH Zurich | vvzapi.ch `v0/search` with `y:` and `s:` operators; `v1/unit`, `v1/lecturer`, `v1/course` | yes | yes | Community API, daily refresh; lecturer names cost one call each (capped at 6) |
| `unige` | Geneva | `teachings/find?searchTerm=`, `teachings/{resId}` | yes | yes | One academic year per query; semester taken from activity periodicity |
| `unibas` | Basel | `course-directory?search=1&periode=&keyword=`, `?id=`, `tree/tree_{periode}_en.json` | yes | yes | Periode: `2026004` fall 2026, `2026005` spring 2027. Lecturer e-mails are dropped |
| `usi` | USI | `search.usi.ch/en/courses?q=`, `/en/courses/{id}` | yes | yes | No semester list; semesters computed from the calendar. Cloudflare answers 403 to cloud/data-centre IPs, so it works locally but not from a hosted instance |
| `unifr` | Fribourg | POST `connector.php?action=getlist` (`texte`, `page`, `semestres`); `course.html?show=` | yes | yes | First result page only (12 hits); type and language come back in French |
| `unilu` | Lucerne | `search?Titel=&Semester=HS26`, `details?code=HS261041` | yes | yes | The WebForms portal also answers these bookmarkable GETs (cookie set on first redirect). Title search only, all hits on one page; semesters it doesn't list are not queried, since it would ignore them |

## Not yet covered
- **EPFL.** The official `people.epfl.ch/cgi-bin/getCours` feed is keyed by unit, teacher or
  section, so search needs a daily index built by walking sections. Planned next.
- **Bern** (KSL, Apache Wicket), **Neuchâtel** (Pidho, no
  free-text search) and **UNIL** (SylviaAcad behind an F5 bot-defence script): stateful or
  protected. Each is built only after a server-side test shows it is reachable.
- **HSG.** Its catalogue API answers anonymous calls with 403. We won't reuse the web app's
  token; the adapter waits for official API access.
