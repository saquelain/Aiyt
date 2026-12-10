// Render one Website Makeover episode to a silent MP4, frame by frame and deterministically.
// usage: node capture.mjs episode.json out.mp4
//        node capture.mjs episode.json outdir --stills 0.5,3,9.8   (preview PNGs at those seconds)
// Serves dist/ on localhost, installs Playwright's fake clock, then for every frame advances
// the clock by 1/fps, pins all Web Animations to it (window.__SYNC__) and screenshots.
import { createRequire } from "node:module";
import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import { spawn } from "node:child_process";

// the preinstalled Playwright is global (NODE_PATH): never install another copy
const { chromium } = createRequire(import.meta.url)("playwright");

const [epPath, outPath] = process.argv.slice(2);
const si = process.argv.indexOf("--stills");
const stills = si > 0 ? process.argv[si + 1].split(",").map(Number).sort((a, b) => a - b) : null;
const ep = JSON.parse(fs.readFileSync(epPath, "utf8"));
const fps = ep.fps || 30;
const dist = path.resolve(import.meta.dirname, "dist");
const types = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".svg": "image/svg+xml", ".woff2": "font/woff2", ".woff": "font/woff", ".jpg": "image/jpeg" };

const server = http.createServer((req, res) => {
  const f = path.join(dist, decodeURIComponent(req.url.split("?")[0]) === "/" ? "index.html" : decodeURIComponent(req.url.split("?")[0]));
  if (!f.startsWith(dist) || !fs.existsSync(f)) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { "content-type": types[path.extname(f)] || "application/octet-stream" });
  fs.createReadStream(f).pipe(res);
});
await new Promise(r => server.listen(0, "127.0.0.1", r));
const base = `http://127.0.0.1:${server.address().port}/`;

const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 540, height: 960 }, deviceScaleFactor: 2 });
const errors = [];
page.on("pageerror", e => errors.push(String(e)));
// offline: only our local server (Aceternity's optional remote noise textures are skipped)
await page.route("**/*", r => r.request().url().startsWith(base) || r.request().url().startsWith("about:") ? r.continue() : r.abort());
await page.addInitScript(e => {
  window.__EP__ = e;
  // seeded Math.random (particles, stars): the same episode renders the same video
  let a = (e.seed ?? 1) >>> 0 || 1;
  Math.random = () => { a |= 0; a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}, ep);
// the fake clock must be paused: installed alone it still flows with real time
await page.clock.install({ time: new Date("2026-01-01T00:00:00Z") });
await page.clock.pauseAt(new Date("2026-01-01T00:00:01Z"));
await page.goto(base);
for (let i = 0; i < 400 && !(await page.evaluate(() => window.__READY__ === true)); i++) await page.clock.runFor(20);
if (!(await page.evaluate(() => window.__READY__ === true))) {
  console.error("stage never became ready", errors.join("\n"));
  process.exit(1);
}
await page.evaluate(() => window.__START__());

const stepMs = f => Math.round((f + 1) * 1000 / fps) - Math.round(f * 1000 / fps);
if (stills) {
  fs.mkdirSync(outPath, { recursive: true });
  let f = 0;
  for (const s of stills) {
    // step frame by frame (like the real capture) so new animations get the right start time
    while ((f + 1) / fps <= s + 1e-6) {
      await page.clock.runFor(stepMs(f++));
      await page.evaluate(() => window.__SYNC__());
    }
    await page.screenshot({ path: path.join(outPath, `t${s.toFixed(2)}.png`) });
  }
  await browser.close();
  server.close();
  if (errors.length) console.error("page errors:\n" + errors.join("\n"));
  process.exit(0);
}

const ff = spawn("ffmpeg", ["-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", String(fps), "-c:v", "mjpeg", "-i", "-",
  "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", outPath], { stdio: ["pipe", "inherit", "inherit"] });
const n = Math.round(ep.times.dur * fps);
// (stepMs above: the fake clock moves in whole ms, so step 33/34/33 ms to stay exactly on f/fps)
for (let f = 0; f < n; f++) {
  if (f > 0) await page.clock.runFor(stepMs(f - 1));
  await page.evaluate(() => window.__SYNC__());
  const buf = await page.screenshot({ type: "jpeg", quality: 92 });
  if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once("drain", r));
}
ff.stdin.end();
await new Promise((res, rej) => ff.on("close", c => (c === 0 ? res() : rej(new Error("ffmpeg " + c)))));
await browser.close();
server.close();
if (errors.length) console.error("page errors:\n" + errors.join("\n"));
console.log(JSON.stringify({ frames: n }));
