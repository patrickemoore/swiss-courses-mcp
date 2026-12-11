# Universities

Status as of 11 December 2026. "Endpoint" is what the adapter calls.

| Id | University | Endpoint | Search | Details | Notes |
| --- | --- | --- | --- | --- | --- |
| `uzh` | Zurich | OData V4 `SMSearch`; V2 `SmDetailsSet(SmObjId,PiqYear,PiqSession)` | yes | yes | Semester codes: academic year start + `003` fall / `004` spring. Details answer 500 unless `$expand` matches the UI's list |
| `eth` | ETH Zurich | vvzapi.ch `v0/search` with `y:` and `s:` operators; `v1/unit`, `v1/lecturer`, `v1/course` | yes | yes | Community API, daily refresh; lecturer names cost one call each (capped at 6) |
| `unige` | Geneva | `teachings/find?searchTerm=`, `teachings/{resId}` | yes | yes | One academic year per query; semester taken from activity periodicity |
| `unibas` | Basel | `course-directory?search=1&periode=&keyword=`, `?id=`, `tree/tree_{periode}_en.json` | yes | yes | Periode: `2026004` fall 2026, `2026005` spring 2027. Lecturer e-mails are dropped |
| `usi` | USI | `search.usi.ch/en/courses?q=`, `/en/courses/{id}` | yes | yes | No semester list; semesters computed from the calendar. Cloudflare answers 403 to cloud/data-centre IPs, so it works locally but not from a hosted instance |
| `epfl` | EPFL | Search: the `epfl-index` release asset, rebuilt daily by CI from every bachelor, propedeutics and master study plan on `edu.epfl.ch/studyplan/en/`. Details: `edu.epfl.ch/coursebook/en/{slug}` | yes | yes | Semester from the plan columns (odd = autumn, even = spring; `MP Autumn/Spring`). Minors, CMS and doctoral plans have no semester columns and are left out of the index; their courses still open with `get_course` |
| `unifr` | Fribourg | POST `connector.php?action=getlist` (`texte`, `page`, `semestres`); `course.html?show=` | yes | yes | First result page only (12 hits); type and language come back in French |
| `unilu` | Lucerne | `search?Titel=&Semester=HS26`, `details?code=HS261041` | yes | yes | The WebForms portal also answers these bookmarkable GETs (cookie set on first redirect). Title search only, all hits on one page; semesters it doesn't list are not queried, since it would ignore them |
| `unine` | Neuchâtel | WordPress `wp-json/wp/v2/pages` (embedded plan iframes), then `desc_data/plans{year}/plan_{id}_{year}.html` | yes | yes | No search upstream: a daily in-memory index of the current year's 73 study plans (one request each at 1/s, so the first search after a restart answers "still being built" for about a minute). Details come from the index; the full description is the linked PDF |
| `unibe` | Bern | KSL `veranstaltungen` (opens a session and a page version), then the form's Ajax button `veranstaltungenForm-googleSucheContainer-searchVeranstaltungButton`; `kurzansicht?stammNr=&semester=&lfdNr=` | yes | yes | Ids are `442173-HS2026-0`. First result page only (50 hits). Semesters derived from the 'Search from HS…' options. Short form has no language or faculty |

## Not yet covered
- **UNIL.** SylviaAcad (`applicationspub.unil.ch/.../Ud/recherche.php`, `ficheCours.php`) sits
  behind F5 BIG-IP bot defence. Tested from a GitHub runner on 11 Dec 2026: requests with our
  honest User-Agent get the connection reset, and a browser User-Agent only gets the `TSPD`
  JavaScript challenge. We won't solve or evade the challenge, so UNIL waits for an official
  feed or an allow-listing of the project's User-Agent.
- Neuchâtel's Pidho timetable (`planif.unine.ch`) is a JSF app with view state; the adapter
  uses the static study plans instead, so rooms and times aren't included.
- **HSG.** Its catalogue API answers anonymous calls with 403. We won't reuse the web app's
  token; the adapter waits for official API access.
