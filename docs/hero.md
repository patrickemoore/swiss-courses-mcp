# Hero image

`hero.png` (1280 x 640, exported at 2x) is `hero.html`: the coverage map from `map/coverage.svg`
beside the project name and tagline. It is also the repo's social preview.

To redo it after the map changes (needs Node and Playwright):

```bash
python docs/map/draw.py
node -e "
const { chromium } = require('playwright');
(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1280, height: 640 }, deviceScaleFactor: 2 });
  await page.goto('file://' + process.cwd() + '/docs/hero.html');
  await page.screenshot({ path: 'docs/hero.png' });
  await browser.close();
})();"
```

It stays under 1 MB without further compression. Then check it at full size and as a 320 px thumbnail, and upload it under Settings, Social preview.
