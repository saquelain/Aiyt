// Records generations of one of the owner's AI simulations (the private saquelain/ai-simulations
// repo, cloned next to this one) as JPEG frames plus per-frame stats, for the ai_learns format.
// The simulation code is loaded unchanged; we only seed Math.random, take over
// requestAnimationFrame and expose the page's block scope through an eval hook.
// usage: node capture.js <plan.json>   plan = {sim, root, seed, width, out, speed, hold, segments:[{gen}]}
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const ADAPTERS = {
  // per simulation: how to step one tick without evolving, read stats and draw one frame
  'rocket-landing': {
    canvas: '#world',
    tick: 'for(const k of pop)tick(k)',
    alive: 'pop.filter(k=>!k.done).length',
    stats: '({gen:S.gen+1,level:S.level,levelName:LEVELS[S.level].name,alive:pop.filter(k=>!k.done).length,ok:pop.filter(k=>k.ok).length,boom:pop.filter(k=>k.boom).length,done:pop.filter(k=>k.done).length,pop:pop.length})',
    draw: 'drawWorld()',
    evolve: 'evolve()',
    train: 'stepAll()',
    // video only: landed rockets drawn solid (the page fades finished rockets to half alpha)
    patch: '{const _d=drawRocket;drawRocket=(k,a,h)=>_d(k,k.ok?0.95:a,h)}',
  },
};

(async () => {
  const plan = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
  const A = ADAPTERS[plan.sim];
  if (!A) throw new Error('no adapter for ' + plan.sim);
  const file = path.join(plan.root, plan.sim, 'index.html');
  const html = fs.readFileSync(file, 'utf8')
    .replace('window.claude?.hot?.ready?', 'window.__ev=s=>eval(s);window.claude?.hot?.ready?')
    .replace('</head>', `<style>${A.canvas}{width:${plan.width}px!important;max-width:none!important}</style></head>`);
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: plan.width + 400, height: 1400 }, deviceScaleFactor: 1 });
  await p.addInitScript(seed => {
    let s = seed >>> 0; Math.random = () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; };
    window.__rs = v => { if (v !== undefined) s = v; return s; };   // drawing uses Math.random too: each drawn frame restores it, so a recorded run learns exactly like the probe run
    window.requestAnimationFrame = () => 1;
    try { localStorage.clear(); } catch (e) {}
  }, plan.seed);
  await p.route('**/' + plan.sim + '/index.html', r => r.fulfill({ contentType: 'text/html', body: html }));
  await p.goto('file://' + file);
  await p.waitForFunction(() => window.__ev);
  await p.evaluate(() => __ev('size()'));
  if (A.patch) await p.evaluate(c => __ev(c), A.patch);
  const crop = plan.crop || null;   // [x, y, w, h] of the canvas to keep
  fs.mkdirSync(plan.out, { recursive: true });
  if (plan.probe) {   // train without drawing and log every generation's result
    const code = `{const h=[];while(S.gen<${plan.probe}){let a=1,n=0;while(a>0){${A.tick};a=${A.alive};n++}h.push({...${A.stats},steps:n});${A.evolve}}h}`;
    const hist = await p.evaluate(c => __ev(c), code);
    fs.writeFileSync(path.join(plan.out, 'probe.json'), JSON.stringify(hist));
    await b.close(); return;
  }
  const frames = [], segs = [];
  let n = 0;
  const grab = async (extra) => {
    const [url, st] = await p.evaluate(([draw, stats, cvs, crop]) => {
      const st = __ev(`{const r=__rs();${draw};__rs(r)};${stats}`);
      let c = document.querySelector(cvs);
      if (crop) {
        const o = window.__crop || (window.__crop = document.createElement('canvas'));
        o.width = crop[2]; o.height = crop[3];
        o.getContext('2d').drawImage(c, crop[0], crop[1], crop[2], crop[3], 0, 0, crop[2], crop[3]);
        c = o;
      }
      return [c.toDataURL('image/jpeg', 0.92), st];
    }, [A.draw, A.stats, A.canvas, crop]);
    fs.writeFileSync(path.join(plan.out, `f${String(n).padStart(5, '0')}.jpg`), Buffer.from(url.split(',')[1], 'base64'));
    frames.push(extra ? { ...st, ...extra } : st); n++;
  };
  if (plan.schedule) {
    // continuous: play every generation from 1 to schedule.K.length; K[g-1] = ticks per video
    // frame while generation g runs (3 = the page's 3x speed, 1000 = flying through generations);
    // hold[g] = frames to freeze on generation g's result
    const K = plan.schedule.K, hold = plan.schedule.hold || {};
    let carry = 0;
    await p.evaluate(([g, train]) => __ev(`{let c=0;while(S.gen+1<${g}&&c<5e7){${train};c++}}`), [plan.schedule.from || 1, A.train]);
    for (let g = plan.schedule.from || 1; g <= K.length; g++) {
      const k = K[g - 1];
      for (;;) {
        const need = Math.max(1, Math.round(k - carry));
        const [alive, t] = await p.evaluate(([tk, al, need]) => __ev(`{let a=${al},t=0;while(a>0&&t<${need}){${tk};a=${al};t++}[a,t]}`), [A.tick, A.alive, need]);
        carry += t;
        if (carry >= k - 0.5) { await grab({ K: k }); carry = 0; }
        if (alive === 0) {
          if (hold[g]) { for (let h = 0; h < hold[g]; h++) await grab({ K: k, hold: h }); carry = 0; }
          if (g < K.length) await p.evaluate(ev => __ev(ev), A.evolve);
          break;
        }
      }
    }
    fs.writeFileSync(path.join(plan.out, 'meta.json'), JSON.stringify({ frames }));
    await b.close(); return;
  }
  for (const seg of plan.segments) {
    // train (no drawing) until the generation to show is the current one
    await p.evaluate(([g, train]) => __ev(`{let c=0;while(S.gen+1<${g}&&c<5e7){${train};c++}}`), [seg.gen, A.train]);
    const start = n;
    const speed = seg.speed || plan.speed;
    for (let f = 0; f < 60 * 40; f++) {
      const alive = await p.evaluate(([tk, al, sp]) => __ev(`{let a=${al};for(let i=0;i<${sp}&&a>0;i++){${tk};a=${al}}a}`), [A.tick, A.alive, speed]);
      await grab();
      if (alive === 0) break;
    }
    for (let h = 0; h < (seg.hold ?? plan.hold); h++) await grab();   // freeze on the result
    segs.push({ ...seg, start, end: n, result: frames[n - 1] });
    await p.evaluate(ev => __ev(ev), A.evolve);
  }
  const size = await p.evaluate(c => { const e = document.querySelector(c); return [e.width, e.height]; }, A.canvas);
  fs.writeFileSync(path.join(plan.out, 'meta.json'), JSON.stringify({ size, segs, frames }));
  await b.close();
})().catch(e => { console.error(e); process.exit(1); });
