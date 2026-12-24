// Records one of the owner's AI simulations (the private saquelain/ai-simulations repo, cloned
// next to this one) as JPEG frames plus per-frame stats, for the ai_learns format.
// The simulation code runs unchanged. We only: seed Math.random; take over requestAnimationFrame;
// expose the page's block scope through an eval hook; size the canvas (portrait); and replace
// `evolve` with a stub that marks "this generation is over", so we decide when the next one starts.
// Works for every page that has the common shape: S, stepAll(), evolve(), frame(), K or pop.
//
// usage: node capture.js <plan.json>
//   plan = {sim, root, seed, width, height, out, probe: N}                     -> out/probe.json
//   plan = {sim, root, seed, width, height, out, schedule: {K: [...], hold: {gen: frames}}}
//          K[g-1] = stepAll() calls per video frame while generation g runs     -> out/f*.jpg + meta.json
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const ARR = '(typeof K!=="undefined"&&Array.isArray(K)?K:pop)';
const STATS = `({gen:S.gen+1,level:S.level,ok:${ARR}.filter(k=>k.ok).length,bad:${ARR}.filter(k=>k.done&&!k.ok).length,alive:${ARR}.filter(k=>!k.done).length,pop:${ARR}.length})`;

(async () => {
  const plan = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
  const file = path.join(plan.root, plan.sim, 'index.html');
  const html = fs.readFileSync(file, 'utf8')
    .replace('window.claude?.hot?.ready?', 'window.__ev=s=>eval(s);window.claude?.hot?.ready?')
    .replace('</head>', `<style>#world{width:${plan.width}px!important;max-width:none!important;aspect-ratio:${plan.width}/${plan.height}!important}</style></head>`);
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: plan.width + 600, height: plan.height + 600 }, deviceScaleFactor: 1 });
  await p.addInitScript(seed => {
    let s = seed >>> 0; Math.random = () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; };
    // drawing uses Math.random too: each drawn frame restores it, so a recorded run learns exactly like the probe
    window.__rs = v => { if (v !== undefined) s = v; return s; };
    window.requestAnimationFrame = () => 1;
    try { localStorage.clear(); } catch (e) {}
  }, plan.seed);
  const errs = [];
  p.on('pageerror', e => errs.push(String(e)));
  await p.route('**/' + plan.sim + '/index.html', r => r.fulfill({ contentType: 'text/html', body: html }));
  await p.goto('file://' + file);
  await p.waitForFunction(() => window.__ev);
  await p.waitForTimeout(300);
  await p.evaluate(() => __ev(`size();speed=3;
    {const _e=evolve;evolve=function(){window.__done=true};window.__next=()=>{window.__done=false;_e()}}
    window.__dt=typeof DT!=='undefined'?DT:1/60;`));
  const dt = await p.evaluate(() => window.__dt);
  fs.mkdirSync(plan.out, { recursive: true });

  if (plan.probe) {   // train with the same stepAll calls as the recording, logging each generation's result
    // rs0/rs1 = Math.random state when the generation starts / when it ends: the recording restores
    // both, because some pages' drawing consumes random numbers (e.g. effects for the surfer the
    // camera follows), which would otherwise make the recorded run drift from this one
    const hist = await p.evaluate(([n, stats]) => __ev(`{const h=[];while(S.gen<${n}){const rs0=__rs();let c=0;while(!window.__done&&c<1e6){stepAll();c++}h.push({...${stats},steps:c,rs0,rs1:__rs()});__next()}h}`), [plan.probe, STATS]);
    const info = await p.evaluate(() => __ev(`({adv:typeof CF!=='undefined'?CF.adv:null,levels:typeof LEVELS!=='undefined'?LEVELS.map(l=>l.name):[]})`));
    fs.writeFileSync(path.join(plan.out, 'probe.json'), JSON.stringify({ dt, hist, errs, ...info }));
    await b.close(); return;
  }

  const frames = [];
  let n = 0;
  const grab = async (extra) => {
    const [url, st] = await p.evaluate(stats => {
      const st = __ev(`{const r=__rs();const sp=speed;speed=0;frame();speed=sp;__rs(r)};${stats}`);
      return [document.querySelector('#world').toDataURL('image/jpeg', 0.92), st];
    }, STATS);
    fs.writeFileSync(path.join(plan.out, `f${String(n).padStart(5, '0')}.jpg`), Buffer.from(url.split(',')[1], 'base64'));
    frames.push({ ...st, ...extra }); n++;
  };
  const K = plan.schedule.K, hold = plan.schedule.hold || {};
  const gens = [];   // each generation's result, to check the recording learned exactly like the probe
  let carry = 0;
  const RS = plan.schedule.rs || [];   // [rs0, rs1] per generation from the probe
  for (let g = 1; g <= K.length; g++) {
    const k = K[g - 1];
    if (RS[g - 1]) await p.evaluate(v => __rs(v), RS[g - 1][0]);
    for (;;) {
      const need = Math.max(1, Math.round(k - carry));
      const [done, t] = await p.evaluate(need => __ev(`{let t=0;while(!window.__done&&t<${need}){stepAll();t++}[!!window.__done,t]}`), need);
      carry += t;
      if (carry >= k - 0.5) { await grab({ K: k }); carry = 0; }
      if (done) {
        gens.push(await p.evaluate(stats => __ev(stats), STATS));
        if (hold[g]) { for (let h = 0; h < hold[g]; h++) await grab({ K: k, hold: h }); carry = 0; }
        if (g < K.length) await p.evaluate(v => { if (v !== null) __rs(v); __next(); }, RS[g - 1] ? RS[g - 1][1] : null);
        break;
      }
    }
  }
  fs.writeFileSync(path.join(plan.out, 'meta.json'), JSON.stringify({ dt, frames, gens, errs }));
  await b.close();
})().catch(e => { console.error(e); process.exit(1); });
