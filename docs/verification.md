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

The fixtures in `tests/fixtures/` are trimmed copies of these responses with placeholder names.

## Still to confirm
Requests from a server rather than a browser. The `live` job in CI (`pytest -m live`) runs every
adapter against the real site daily and on every push to `main`; its result is the record.
