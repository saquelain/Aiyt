// Render the marble_music stage frame by frame: node render.js plan.json outdir [first last]
// Serves this folder over a local HTTP port (module scripts don't load from file://), runs Chromium
// with software WebGL (SwiftShader), and writes outdir/000000.jpg ...
const http = require('http');
const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright');

const [planPath, outDir, a, b] = process.argv.slice(2);
const plan = JSON.parse(fs.readFileSync(planPath, 'utf8'));
const root = __dirname;
const types = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json' };

const server = http.createServer((req, res) => {
  const p = path.join(root, decodeURIComponent(req.url.split('?')[0]));
  if (!p.startsWith(root) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { 'Content-Type': types[path.extname(p)] || 'application/octet-stream' });
  fs.createReadStream(p).pipe(res);
});

(async () => {
  await new Promise(r => server.listen(0, '127.0.0.1', r));
  const port = server.address().port;
  fs.mkdirSync(outDir, { recursive: true });
  const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const page = await browser.newPage({ viewport: { width: plan.width, height: plan.height } });
  page.on('pageerror', e => { console.error('page error:', e.message); process.exit(2); });
  await page.addInitScript(p => { window.PLAN = p; }, plan);
  await page.goto(`http://127.0.0.1:${port}/stage.html`);
  await page.waitForFunction(() => window.READY === true, null, { timeout: 120000 });
  const first = a ? +a : 0, last = b ? +b : plan.frames.length - 1;
  const t0 = Date.now();
  for (let i = first; i <= last; i++) {
    const url = await page.evaluate(k => window.renderFrame(k), i);
    fs.writeFileSync(path.join(outDir, String(i).padStart(6, '0') + '.jpg'), Buffer.from(url.split(',')[1], 'base64'));
    if (i % 60 === 0) process.stderr.write(`frame ${i}/${last} ${((Date.now() - t0) / 1000 / (i - first + 1)).toFixed(2)} s/frame\n`);
  }
  await browser.close();
  server.close();
})().catch(e => { console.error(e); process.exit(1); });
