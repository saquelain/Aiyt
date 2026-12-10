// Screenshot a local HTML page at phone width and report element boxes.
// usage: node render.js page.html out.png '["#a", "#b"]'
// stdout: {"height": px, "boxes": {"#a": [x, y, w, h], ...}} in screenshot pixels (2x).
const { chromium } = require('playwright');
const path = require('path');

(async () => {
  const [html, png, sels] = process.argv.slice(2);
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 416, height: 800 }, deviceScaleFactor: 2 });
  // offline only: block every request that isn't the local file
  await page.route('**/*', r => r.request().url().startsWith('file:') ? r.continue() : r.abort());
  await page.goto('file://' + path.resolve(html));
  await page.evaluate(() => document.fonts.ready);
  await page.screenshot({ path: png, fullPage: true });
  const out = await page.evaluate((sels) => {
    const boxes = {};
    for (const s of sels) {
      const el = document.querySelector(s);
      if (!el) { boxes[s] = null; continue; }
      const r = el.getBoundingClientRect();
      boxes[s] = [r.x * 2, (r.y + window.scrollY) * 2, r.width * 2, r.height * 2];
    }
    return { height: document.documentElement.scrollHeight * 2, boxes };
  }, JSON.parse(sels || '[]'));
  console.log(JSON.stringify(out));
  await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
