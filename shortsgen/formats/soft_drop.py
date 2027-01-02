"""Softness 0% -> 100%: one soft ball is dropped onto a marble shelf with a hole smaller than the ball,
once per softness level, seen from the side. 0-50% stay stuck (each sinks a little deeper), 75% squeezes
through slowly, 100% slips straight through onto the plinth. Real Blender cloth with volume-keeping pressure (a water
balloon), rendered in Cycles: the course once (bg.png), then only the ball's box on each frame, blended in
(shortsgen/softdrop/). From the 01-02 research (reports/research-2027-01-02-physics.md): softness tests are
the biggest satisfying-physics trend (0.5-4.5M each from small channels).
"""
import hashlib
import json
import math
import os
import random
import subprocess

import numpy as np
from PIL import Image

from .. import sound
from ..canvas import Video, W, H, text
from ..softdrop import comp
from ._look import FONT, GOLD, WHITE, caption

FPS = 30
RUN = 120                # frames simulated per level
SHOW = [42, 42, 42, 120, 96]  # frames shown per level (the stuck ones settle fast)
HOLD = 10                # frames the new level's number shows before the ball falls
END = 80                 # frames of the end card
BPY = os.environ.get("BPY", "/home/user/bvenv/bin/python")
HERE = os.path.dirname(__file__)
SCENE = os.path.join(HERE, "..", "softdrop", "scene.py")
# stiffness k and volume pressure p, tuned 01-02 on the shelf: 0/25/50 stay stuck (each deeper),
# 75 squeezes through at frame ~62, 100 slips through at ~26 (in real time). Both squeezes play in slow
# motion (`slow`: from that frame, at 0.3x, for 53 frames) so they last ~1.5 s instead of 5 frames, and the
# soft ones are smoothed more after the sim (`smooth`), or they land looking crumpled.
LEVELS = [dict(soft=0, k=300, p=20, damp=1), dict(soft=25, k=60, p=20, damp=3), dict(soft=50, k=4, p=20),
          dict(soft=75, k=2.2, p=20, slow=[50, 0.3, 53], smooth=14),
          dict(soft=100, k=0.7, p=20, slow=[18, 0.3, 53], smooth=14)]
FUNNEL_LOW = 0.53        # underside of the shelf (scene.py PZ - PT / 2)
BALLS = {"red": (0.75, 0.03, 0.02), "orange": (0.88, 0.2, 0.0), "blue": (0.02, 0.18, 0.78),
         "green": (0.04, 0.5, 0.1), "yellow": (0.92, 0.62, 0.0), "pink": (0.86, 0.1, 0.38)}
THEMES = ["lilac", "teal", "sand", "sky"]
TITLES = ["Which softness gets through the hole? 🔴 0% to 100%",
          "0% vs 100% softness 😳 can it squeeze through?",
          "Can a soft ball fit through a smaller hole? 0% to 100% softness"]


def _run(job, path):
    json.dump(job, open(path, "w"))
    return subprocess.Popen([BPY, SCENE, path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def _wait(ps):
    for p in ps:
        if p.wait() != 0:
            raise SystemExit("soft_drop: a Blender job failed (run shortsgen/softdrop/scene.py on its job file)")


def _check(sim):
    """The story: 0/25/50 end in the funnel, 75 and 100 end below it, 75 later than 100."""
    def through(r):
        for i, x in enumerate(r):
            if x[1] < FUNNEL_LOW - 0.06:
                return i
        return None
    t = [through(sim[str(i)]) for i in range(len(LEVELS))]
    ok = (t[0] is None and t[1] is None and t[2] is None and t[3] is not None and t[4] is not None
          and t[3] > t[4] and all(t[i] + 20 <= SHOW[i] for i in (3, 4)))
    return ok, t


def _todo(run):
    """Frames whose ball differs from the last rendered one (a still ball is drawn once)."""
    out, last = [], None
    for i, x in enumerate(run):
        if last is None or max(abs(a - b) for a, b in zip(x, last)) > 0.0004:
            out.append(i)
            last = x
    return out


def _sound(sim, t0s, dur, seed):
    mix = sound.Mix(dur)
    rng = np.random.default_rng(seed)
    for ri, t0 in enumerate(t0s):
        run = sim[str(ri)][:SHOW[ri]]
        z = np.array([x[1] for x in run])
        h = np.array([x[2] for x in run])
        v = np.diff(z) * FPS
        soft = LEVELS[ri]["soft"] / 100
        mix.add(t0 - HOLD / FPS, sound.tone(660 * 2 ** (ri * 2 / 12), 0.5, 0.12, decay=6))
        last = -1
        for i in range(1, len(v)):
            dv = v[i] - v[i - 1]
            if dv > 0.6 and i - last > 3:              # a hit: the fall stops
                vol = min(0.5, 0.08 + dv * 0.09)
                tt = np.arange(int(sound.SR * 0.25)) / sound.SR
                f = 95 + 160 * (1 - soft)
                thud = np.sin(2 * np.pi * f * tt) * np.exp(-tt * (28 - 14 * soft))
                knock = rng.normal(0, 1, len(tt)) * np.exp(-tt * 90) * (1 - soft) * 0.5
                mix.add(t0 + i / FPS, vol * (thud + knock))
                last = i
        # squish while it changes shape fast (soft ones), a pop when it gets through the hole
        dh = np.abs(np.diff(h)) * FPS
        for i in range(0, len(dh), 2):
            if dh[i] > 0.12 and soft > 0.3:
                n = rng.normal(0, 1, int(sound.SR * 0.09))
                n = np.convolve(n, np.ones(30) / 30, mode="same")
                env = np.sin(np.linspace(0, np.pi, len(n)))
                mix.add(t0 + i / FPS, min(0.35, dh[i] * 0.5) * n * env * 2.5)
        for i in range(1, len(z)):
            if z[i - 1] >= FUNNEL_LOW - 0.03 > z[i]:
                mix.add(t0 + i / FPS, sound.pop(0.35))
                break
    mix.add(t0s[-1] + SHOW[-1] / FPS, sound.win(0.3))
    mix.buf = sound.reverb(mix.buf, 1.0, 0.14)
    return mix


def make(out, seed, ball=None, theme=None, samples=16, procs=2, only=None, **_):
    rng = random.Random(seed)
    ball = ball or list(BALLS)[seed % len(BALLS)]
    theme = theme or THEMES[(seed // len(BALLS)) % len(THEMES)]
    base = dict(levels=LEVELS, run_frames=RUN, fps=FPS, samples=int(samples), theme=theme,
                ball_rgb=BALLS[ball])
    key = hashlib.sha1((open(SCENE).read() + json.dumps(base, sort_keys=True)).encode()).hexdigest()[:12]
    d = os.path.abspath(f"out/softdrop/{key}")
    os.makedirs(d, exist_ok=True)
    # 1. physics for all levels, and the story check
    if not os.path.exists(f"{d}/sim.json"):
        _wait([_run(dict(base, mode="sim", out=d, threads=4), f"{d}/sim_job.json")])
    sim = json.load(open(f"{d}/sim.json"))
    ok, through = _check(sim)
    print(f"soft_drop: through the hole at frame {through}", flush=True)
    if not ok:
        raise SystemExit(f"soft_drop: the levels don't tell the story (through at {through}); retune LEVELS")
    # 2. the course (one process) and the ball's boxes (the others), in parallel
    todo = {ri: [f for f in _todo(sim[str(ri)][:SHOW[ri]]) if not os.path.exists(f"{d}/r{ri}_{f:03d}.png")]
            for ri in range(len(LEVELS))}
    jobs = []
    if not os.path.exists(f"{d}/bg.png"):
        jobs.append(_run(dict(base, mode="bg", out=d, threads=2, runs=[0], bg_samples=96), f"{d}/bg_job.json"))
    n = sum(len(v) for v in todo.values())
    if n:
        print(f"soft_drop: rendering {n} ball frames ({procs} processes)", flush=True)
        for p in range(int(procs)):
            runs = [ri for ri in range(len(LEVELS)) if ri % int(procs) == p and todo[ri]]
            if runs:
                fr = [todo[ri] if ri in runs else [] for ri in range(len(LEVELS))]
                jobs.append(_run(dict(base, mode="render", out=d, threads=max(1, 4 // (int(procs) + 1)),
                                      runs=runs, frames=fr), f"{d}/r_job{p}.json"))
    _wait(jobs)
    boxes = {}
    for ri in range(len(LEVELS)):
        if os.path.exists(f"{d}/box{ri}.json"):
            boxes[ri] = {int(k): v for k, v in json.load(open(f"{d}/box{ri}.json")).items()}
    # 3. the video
    starts = [sum(HOLD + SHOW[j] for j in range(ri)) for ri in range(len(LEVELS))]
    t0s = [(s0 + HOLD) / FPS for s0 in starts]
    body = starts[-1] + HOLD + SHOW[-1]
    nfr = body + END
    dur = nfr / FPS
    wav = out[:-4] + ".wav"
    _sound(sim, t0s, dur, seed).write(wav)
    bg = np.asarray(Image.open(f"{d}/bg.png").convert("RGB"), np.float32)
    v = Video(out, wav, FPS)
    ctx = v.ctx
    buf = np.ndarray((H, W, 4), np.uint8, v.surf.get_data())
    lo, hi = (int(x) for x in only.split(",")) if only else (0, nfr)
    cache = {}

    def ball_frame(ri, f):
        rendered = [x for x in sorted(boxes.get(ri, {})) if x <= f]
        if not rendered:
            return bg
        g = rendered[-1]
        if (ri, g) not in cache:
            cache.clear()
            cache[(ri, g)] = comp.frame(bg, f"{d}/r{ri}_{g:03d}.png", boxes[ri][g])
        return cache[(ri, g)]

    for fi in range(nfr):
        if not (lo <= fi < hi):
            v.emit()
            continue
        if fi < body:
            ri = max(j for j in range(len(LEVELS)) if starts[j] <= fi)
            k = fi - starts[ri]
            img = ball_frame(ri, max(0, k - HOLD))
            dim = 0.0
        else:
            ri, k = len(LEVELS) - 1, fi - body
            img = ball_frame(ri, SHOW[-1] - 1)
            dim = min(0.55, k / 12 * 0.55)
        arr = np.clip(img * (1 - dim), 0, 255).astype(np.uint8)
        buf[..., 0] = arr[..., 2]
        buf[..., 1] = arr[..., 1]
        buf[..., 2] = arr[..., 0]
        buf[..., 3] = 255
        v.surf.mark_dirty()
        if fi < body:
            caption(ctx, [("Can it squeeze ", WHITE), ("through?", GOLD)], y=230, size=72)
            pop = min(1.0, k / 4) if k < HOLD else 1.0
            text(ctx, f"{LEVELS[ri]['soft']}%", W / 2, 360, int(112 * (0.8 + 0.2 * pop)), col=WHITE, font=FONT,
                 outline=9)
            text(ctx, "softness", W / 2, 410, 40, col=(0.95, 0.95, 0.95), font=FONT, outline=5)
        else:
            caption(ctx, [("Only ", WHITE), ("75%", GOLD), (" and ", WHITE), ("100%", GOLD),
                          (" got through!", WHITE)], y=230, size=70)
            text(ctx, "Which one was the most", W / 2, 700, 66, col=WHITE, font=FONT, outline=8)
            text(ctx, "satisfying?", W / 2, 790, 66, col=GOLD, font=FONT, outline=8)
        v.emit()
    v.close()
    os.remove(wav)
    return {
        "length_s": round(nfr / FPS, 2),
        "params": {"ball": ball, "theme": theme, "through": through, "frames_dir": key},
        "title": TITLES[seed % len(TITLES)],
        "description_extra": ("One soft ball, five softness levels, one hole smaller than the ball. "
                              "Real soft-body physics simulated and rendered in Blender. "
                              "Which one was the most satisfying?"),
        "tags": ["softness", "soft body", "physics simulation", "satisfying", "asmr", "blender", "0% to 100%"],
        "hashtags": "#shorts #satisfying #physics",
    }
