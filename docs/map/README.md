# Coverage map

`coverage.svg` is drawn by `draw.py` from two files:

- `places.json`: one dot per city, with each institution's status (`covered`, `local`, `blocked`),
  its adapter id when it has one, and the label offset. `tests/test_map.py` fails when an adapter
  is added or removed without updating it.
- `switzerland.json`: simplified outlines of the country, cantons and lakes, extracted by
  `extract.py` from the [swiss-maps](https://www.npmjs.com/package/swiss-maps) package. Source of
  the boundaries: Federal Statistical Office (FSO), GEOSTAT.

After editing either file, run `python docs/map/draw.py` and commit the new SVG.
