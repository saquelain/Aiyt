// Renders the subscriber race frame by frame in the owner's Fall in Tune stage (headless Chromium, software WebGL).
// usage: node capture.js <game dir> <race.json> <frames dir> [from] [to]
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const [game, json, outDir, from = 0, to = -1] = process.argv.slice(2);
const HERE = __dirname;
const TYPES = { '.js': 'text/javascript', '.json': 'application/json', '.glb': 'model/gltf-binary', '.webp': 'image/webp', '.html': 'text/html', '.jpg': 'image/jpeg', '.png': 'image/png' };
(async () => {
  const P = JSON.parse(fs.readFileSync(json, 'utf8'));
  fs.mkdirSync(outDir, { recursive: true });
  const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const page = await b.newPage({ viewport: { width: P.w, height: P.h }, deviceScaleFactor: 1 });
  page.on('pageerror', e => console.error('page error:', e.message));
  page.on('console', m => { if (m.type() === 'error') console.error('console:', m.text()); });
  await page.route('http://race.local/**', async route => {
    const u = new URL(route.request().url()).pathname;
    let body, file;
    if (u === '/race.html') body = `<!doctype html><html><body style="margin:0;background:#000"><canvas id="c" width="${P.w}" height="${P.h}"></canvas><script type="module" src="/race/race.js"></script></body></html>`;
    else if (u === '/race/race.js') file = path.join(HERE, 'race.js');
    else if (u === '/race/race.json') file = json;
    else if (u === '/race/obstacles.glb') file = path.join(HERE, '..', 'marble', 'assets', 'obstacles.glb');
    else if (u.startsWith('/race/face/')) file = P.racers[+u.split('/').pop()].pic;
    else file = path.join(game, u);
    if (!body) {
      body = fs.readFileSync(file);
      if (u === '/js/stage.js') body = body.toString() + '\nexport const __in = { build, mats, get scene() { return scene; }, get chute() { return chute; } };\n';
      if (u === '/js/sim.js') body = body.toString().replace(/WIDE = [0-9.]+/, `WIDE = ${P.wide}`);   // the race's narrower board
    }
    route.fulfill({ status: 200, contentType: TYPES[path.extname(u)] || 'application/octet-stream', body });
  });
  await page.goto('http://race.local/race.html');
  await page.waitForFunction('window.ready === true', null, { timeout: 180000 });
  const n = P.frames.length, end = +to < 0 ? n : Math.min(n, +to);
  const t0 = Date.now();
  for (let k = Math.max(0, +from - 20); k < end; k++) {        // 20 frames of warm-up so glows carry over
    await page.evaluate(k => window.renderFrame(k), k);
    if (k < +from) continue;
    await page.screenshot({ path: path.join(outDir, String(k).padStart(5, '0') + '.jpg'), type: 'jpeg', quality: 92 });
    if (k % 100 === 0) console.log(`frame ${k}/${n} ${((Date.now() - t0) / (k - from + 1) / 1000).toFixed(2)} s/frame`);
  }
  await b.close();
})();
