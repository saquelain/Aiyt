/* Subscriber race in the owner's "Fall in Tune" stage (12-30, the owner: "use the ball, marble, instrument, physics all from that").
   The game's files are not in this public repo: they are fetched from the owner's artifact into out/fallintune/
   (see sub_race.py). capture.js serves them and this page, and adds one line to js/stage.js when serving it,
   `export const __in = {...}`, so the race can make one of the game's marbles per racer. Nothing else is changed.
   The positions, hits and camera of every frame come from Python (sub_race.py, the game's sim.js rules). */
import { THREE } from '../shared/3d/three.js';
import { Stage, __in, colorOf } from '../js/stage.js';
import { GLTFLoader } from '../shared/3d/vendor/loaders/GLTFLoader.js';

const P = await (await fetch('/race/race.json')).json();
const canvas = document.getElementById('c');
await Stage.init(canvas);
Stage.resize(P.w, P.h, 1);
Stage.pad(P.pad[0], P.pad[1], P.pad[2], P.pad[3]);
await Stage.wall(P.wall);
const items = P.pieces.map(p => Stage.add({ x: p.x, y: p.y, a: p.a, midi: p.midi, kind: p.kind }));
Stage.marble({ x: 0, y: 0 }, 0, false);                  // the game's own single marble stays hidden
__in.chute.visible = false;                              // and its start chute (the race has a gate)

// one of the game's marbles per racer: its glass and ribbons (tinted with the racer's colour), the picture inside
const scene = __in.scene, L = new THREE.TextureLoader(), marbles = [];
for (const [i, r] of P.racers.entries()) {
  const o = __in.build('marble', 0); o.scale.setScalar(P.R / .22);
  o.traverse(q => { if (!q.isMesh) return; const n = (Object.entries(__in.mats).find(e => e[1] === q.material) || [''])[0];   // the game's materials have no name of their own
    if (/ribbon/i.test(n)) { q.material = q.material.clone(); const c = new THREE.Color(r.col[n.includes('white') ? 1 : n.includes('green') ? 2 : 0]); q.material.color.copy(c); q.material.emissive.copy(c); }
    q.castShadow = q.material !== __in.mats['Marble glass']; });
  const ball = new THREE.Mesh(new THREE.SphereGeometry(.2, 20, 14), new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false })); ball.castShadow = true; o.add(ball);
  const tex = await L.loadAsync('/race/face/' + i); tex.colorSpace = THREE.SRGBColorSpace;
  const face = new THREE.Mesh(new THREE.CircleGeometry(P.R * P.face, 40), new THREE.MeshBasicMaterial({ map: tex, toneMapped: false, transparent: true }));
  face.renderOrder = 2; const g = new THREE.Group(); g.add(face); scene.add(o, g); marbles.push({ o, g });
}
// finish line on the wall, and the start gate
const chk = document.createElement('canvas'); chk.width = 512; chk.height = 32; const x = chk.getContext('2d');
for (let k = 0; k < 32; k++) for (let j = 0; j < 2; j++) { x.fillStyle = (k + j) % 2 ? '#f4f4f4' : '#15161a'; x.fillRect(k * 16, j * 16, 16, 16); }
const ct = new THREE.CanvasTexture(chk); ct.colorSpace = THREE.SRGBColorSpace;
const finish = new THREE.Mesh(new THREE.PlaneGeometry(P.wide * 2, P.wide * 2 / 16), new THREE.MeshStandardMaterial({ map: ct, roughness: .6 }));
finish.position.set(0, P.finish, -.46); finish.receiveShadow = true; scene.add(finish);
const gate = new THREE.Mesh(new THREE.BoxGeometry(P.wide * 2, .05, .3), new THREE.MeshStandardMaterial({ color: '#e8bb6b', metalness: 1, roughness: .25 }));
gate.position.set(0, P.gate, -.05); gate.castShadow = true; scene.add(gate);

// the moving obstacles, modelled in Blender in the style of the owner's kit (shortsgen/marble/assets/make_obstacles.py):
// the part that moves turns about its origin, its mount stays; metals use the game's own materials
const glb = P.obstacles.length ? await new GLTFLoader().loadAsync('/race/obstacles.glb') : null, obs = [];
const own = {};
const metal = m => { const g = __in.mats[m.name]; if (!g) return m; return own[m.name] ||= Object.assign(g.clone(), { vertexColors: false }); };
for (const f of P.obstacles) {
  const name = 'OBS_' + f.type[0].toUpperCase() + f.type.slice(1), src = glb.scene.getObjectByName(name);
  const tone = new THREE.MeshPhysicalMaterial({ color: colorOf(f.midi), roughness: .3, clearcoat: 1, clearcoatRoughness: .06, metalness: f.type === 'pendulum' ? .4 : 0, emissive: colorOf(f.midi, .75, .17), emissiveIntensity: 0 });
  const g = new THREE.Group(); g.position.set(f.cx, f.cy, 0); g.scale.set(f.s, f.s, 1);   // across the wall only: the mount still reaches it
  const mov = src.clone(true), mounts = mov.children.filter(c => /_mount$/.test(c.name));
  for (const m of mounts) { mov.remove(m); g.add(m); }
  mov.position.set(0, 0, 0); g.add(mov);
  g.traverse(q => { if (!q.isMesh) return; q.material = /^TONE/.test(q.material.name) ? tone : metal(q.material); q.castShadow = q.receiveShadow = true; });
  const glow = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ map: Stage.soft, color: colorOf(f.midi, .7, .2), transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false, toneMapped: false }));
  const r = { wheel: 1.3, spinner: 1.5, bumper: .55, pendulum: .9 }[f.type]; glow.scale.set(r * 2.2, r * 2.2, 1); glow.position.set(0, f.type === 'pendulum' ? -.45 : 0, -.45); glow.renderOrder = 1; g.add(glow);
  scene.add(g); obs.push({ f, mov, tone, glow, e: 0, kick: 0, fake: { p: { midi: f.midi }, h: { material: { color: new THREE.Color() } } } });
}

let last = -1;
window.renderFrame = k => {
  const f = P.frames[k], dt = last < 0 ? 0 : (k - last) / P.fps; last = k;
  for (const [i, m] of marbles.entries()) {
    const [px, py, vx, vy, vis] = f.m[i]; m.o.visible = m.g.visible = !!vis;
    m.o.position.set(px, py, 0); m.g.position.set(px, py, P.R * .8);   // in front of the ribbons (they reach past .42 R and covered the faces)
    if (dt) { m.o.rotateOnWorldAxis(new THREE.Vector3(0, 0, 1), -vx * dt / P.R); m.o.rotateOnWorldAxis(new THREE.Vector3(1, 0, 0), -vy * dt / P.R * .3); }
    m.g.quaternion.copy(Stage.cam.quaternion);
  }
  for (const [j, hx, hy, v] of f.hits) Stage.strike(items[j], hx, hy, v);
  for (const [j, hx, hy, v] of f.oh || []) { const o = obs[j]; Stage.strike(o.fake, hx, hy, v); o.e = 1; o.kick = 1; }
  for (const [j, o] of obs.entries()) {
    const d = dt || 1 / P.fps; o.e *= Math.exp(-d * 4.2); o.kick *= Math.exp(-d * 10);
    o.mov.rotation.z = f.th[j]; o.tone.emissiveIntensity = o.e * 1.25; o.glow.material.opacity = Math.min(1, o.e * .62);
    if (o.f.type === 'bumper') o.mov.position.z = -.035 * o.kick;           // the cap sinks in when it kicks
  }
  gate.visible = k / P.fps < P.release;
  const [cx, cy, hw, hh] = f.cam; Stage.look(cx, cy, hw, hh, .1, .12, 5); Stage.snap();   // the camera is smoothed in Python
  Stage.frame(dt || 1 / P.fps, k / P.fps);
};
window.ready = true;
