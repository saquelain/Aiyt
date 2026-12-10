// One clock for the whole stage. capture.mjs installs Playwright's fake clock, so
// performance.now() and requestAnimationFrame only move when it advances them; every frame
// is then rendered synchronously (flushSync) and screenshotted. Web Animations (CSS keyframes
// and the ones Motion hands to the browser) run on real time, so __sync() pins each one to
// the fake clock too. Result: the same video every time, however slow the machine.
import { useEffect, useState } from "react";
import { flushSync } from "react-dom";

let t0: number | null = null;
const births = new WeakMap<Animation, number>();
const listeners = new Set<(t: number) => void>();

export const now = () => (t0 === null ? 0 : (performance.now() - t0) / 1000);

declare global {
  interface Window { __START__: () => void; __SYNC__: () => number; __READY__: boolean; __EP__: any; }
}

window.__START__ = () => { t0 = performance.now(); tick(); };
window.__SYNC__ = () => {
  const ms = performance.now();
  for (const a of document.getAnimations()) {
    if (!births.has(a)) births.set(a, ms);
    a.pause();
    a.currentTime = (ms - births.get(a)!) * (a.playbackRate || 1);
  }
  return now();
};

function tick() {
  const t = now();
  flushSync(() => listeners.forEach(fn => fn(t)));
  requestAnimationFrame(tick);
}

export function useNow() {
  const [t, setT] = useState(0);
  useEffect(() => { listeners.add(setT); return () => { listeners.delete(setT); }; }, []);
  return t;
}
