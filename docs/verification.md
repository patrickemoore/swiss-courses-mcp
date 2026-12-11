# Verification

What has run against the real catalogues, and how to repeat it.

## 11 December 2026, from a desktop browser (cookies omitted)
- **UZH:** `SMSearch` for "machine learning", fall 2026: 48 hits. `SmDetailsSet` for module
  50464762 returned language, ECTS, responsible lecturer, events and programmes. `SemesterSet`
  lists spring 2027 as current.
- **UNIGE:** `teachings/find?searchTerm=machine learning&academicalYear=2026`: 34 hits.
  `teachings/2026-223O341` returned the full teaching.
- **ETH:** vvzapi `v0/search?q=machine learning y:2026 s:hs`: 21 course numbers;
  `v1/unit/{id}/get`, `/lecturers`, `v1/lecturer/get/{id}`, `v1/course/get/{id}` all answered.
- **Basel:** keyword search in `2026004` returned a 25-row table; course page `?id=303176`
  parsed (title, CP, dates, modules, assessment).
- **USI:** `?q=machine+learning`: 14 course links; `/en/courses/35278363` works without the slug.
- **Fribourg:** `connector.php?action=getlist` with `texte=machine learning` returned 12 teasers;
  adding `semestres=255` restricted them to spring 2027. `course.html?show=132257` parsed.
- **Lucerne:** `portal.unilu.ch/search?Titel=machine learning&Semester=HS26` returned 3 rows;
  `details?code=HS261041` parsed. Without cookies the portal redirects once to set one.
- **Bern:** KSL `veranstaltungen` redirected to page version `?1` and set a session; the search
  button's Wicket Ajax POST for "machine learning" (from HS2026) returned 77 rows, 50 per page.
  `kurzansicht?stammNr=442173&semester=HS2026&lfdNr=0` parsed.

The fixtures in `tests/fixtures/` are trimmed copies of these responses with placeholder names.

## 11 December 2026, from GitHub Actions (server-side, Azure IP range)
The `live` job (`pytest -m live`) ran every adapter against the real sites:
- **Working from a server:** UZH, ETH (vvzapi.ch), UNIGE, Basel and Fribourg: semester list,
  "machine learning" search and course details all passed.
- **USI:** `search.usi.ch` sits behind Cloudflare, which answers 403 to the runner's data-centre
  IP. It works from a home connection (local stdio use) but not from a hosted instance. The
  live check marks it as an expected failure. We do not try to get around the block.
- **Neuchâtel:** `www10.unine.ch` answered the WordPress pages API (139 pages embedding 73 current
  study plans, plus a few dead links to past years) and the plan HTML (`plan_344_2026-2027.html`, ISO-8859-1) with status 200.
- **UNIL:** `applicationspub.unil.ch` reset the connection for every request with the project's
  User-Agent; with a browser User-Agent it served only the F5 `TSPD` JavaScript challenge. No
  adapter until UNIL offers a reachable feed.

The job runs on every push and daily, and writes one annotation per check, so the latest run on
`main` is the current record.

Lucerne (`unilu`) passed the same live checks from GitHub Actions on 11 December 2026.

Bern (`unibe`) passed the same live checks from GitHub Actions on 11 December 2026: semester
list, Ajax search and short-form details.
