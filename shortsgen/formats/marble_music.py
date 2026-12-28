"""Marble Music (12-28, rebuilt from outside research after the owner called the flat 2D `bounce_song` ugly).

What the big marble-music Shorts do (93M, 82M, 21M, 16M, 14M views; frames in reports/research-2026-12-28.md):
real 3D renders, a glossy glass marble falling past instruments mounted on a coloured wall with pegs
(glowing glass tubes, xylophone keys), soft shadows on the wall, glow on the struck tube, an angled
camera that follows the marble down, and a list caption ("Top 6 most recognizable melodies") whose
blanks fill in as each song plays. Most of them use copyrighted pop songs; we can't (hard rule), so
this plays PUBLIC-DOMAIN melodies only (Beethoven, Mozart, Grieg, Brahms, folk), on our own synth.

Pipeline: this module plans everything (note times, the marble's flight, where each tube sits and
how it is tilted, the camera), `shortsgen/marble/stage.html` (three.js: PBR materials, environment
light, soft shadows, bloom) renders frame by frame in headless Chromium via `render.js`, and the
frames get the caption overlay here (`_look.py`). Physics: between two notes the marble flies a real
parabola under gravity; at each note time a tube sits exactly where the marble is, tilted so it turns
the incoming velocity into the outgoing one (normal = change in velocity), so every hit is on its note.
Software WebGL: about 0.5-1 s a frame, so a 30 s Short takes 10-20 minutes.
"""
import json
import math
import os
import random
import shutil
import subprocess

import cairo
import numpy as np
from PIL import Image

from .. import sound
from . import _look as L
from ..canvas import Video, W, H, text, pop_scale, ease

FPS = 30
G = 18.0                        # world units (1 unit = about 100 px of the old 2D plan) per s^2
R = 0.22                        # marble radius
MZ = 0.62                       # the marble flies this far in front of the wall
XLIM = 3.3
HERE = os.path.dirname(os.path.abspath(__file__))
STAGE = os.path.join(os.path.dirname(HERE), "marble")

# name, composer, seconds per unit, [(midi, units until the next note)]: each the famous opening phrase
SONGS = {
    "fur_elise": ("Für Elise", "Beethoven", 0.2, [
        (76, 1), (75, 1), (76, 1), (75, 1), (76, 1), (71, 1), (74, 1), (72, 1), (69, 3),
        (60, 1), (64, 1), (69, 1), (71, 3), (64, 1), (68, 1), (71, 1), (72, 4)]),
    "ode_to_joy": ("Ode to Joy", "Beethoven", 0.19, [
        (64, 2), (64, 2), (65, 2), (67, 2), (67, 2), (65, 2), (64, 2), (62, 2),
        (60, 2), (60, 2), (62, 2), (64, 2), (64, 3), (62, 1), (62, 4)]),
    "fifth": ("Symphony No. 5", "Beethoven", 0.16, [
        (67, 1), (67, 1), (67, 1), (63, 6), (65, 1), (65, 1), (65, 1), (62, 7)]),
    "mountain_king": ("Hall of the Mountain King", "Grieg", 0.19, [
        (59, 1), (61, 1), (62, 1), (64, 1), (66, 1), (62, 1), (66, 2),
        (65, 1), (61, 1), (65, 2), (64, 1), (60, 1), (64, 3)]),
    "turkish_march": ("Turkish March", "Mozart", 0.15, [
        (71, 1), (69, 1), (68, 1), (69, 1), (72, 4), (74, 1), (72, 1), (71, 1), (72, 1), (76, 4),
        (77, 1), (76, 1), (75, 1), (76, 1), (83, 1), (81, 1), (80, 1), (81, 1), (84, 6)]),
    "nachtmusik": ("Eine kleine Nachtmusik", "Mozart", 0.16, [
        (67, 2), (62, 1), (67, 2), (62, 1), (67, 1), (62, 1), (67, 1), (71, 1), (74, 5)]),
    "lullaby": ("Brahms' Lullaby", "Brahms", 0.2, [
        (64, 1), (64, 1), (67, 3), (64, 1), (64, 1), (67, 3), (64, 1), (67, 1), (72, 2), (71, 2), (69, 2), (69, 1), (67, 3)]),
    "twinkle": ("Twinkle Twinkle Little Star", "folk song", 0.19, [
        (60, 2), (60, 2), (67, 2), (67, 2), (69, 2), (69, 2), (67, 4),
        (65, 2), (65, 2), (64, 2), (64, 2), (62, 2), (62, 2), (60, 4)]),
}
WALLS = [  # wall colour, tile grid, exposure, key light, fill
    ("#5d6196", False, 0.9, 1.7, 0.18),     # lavender plaster
    ("#3f9a94", True, 0.9, 1.6, 0.18),      # teal tiles
    ("#24252c", False, 1.0, 1.9, 0.15),     # dark graphite
    ("#9d968c", False, 0.85, 1.6, 0.18),    # warm stone
]
MARBLES = [("#f4f6ff", "#2a62ff", "#18c37e"), ("#fff4ec", "#ff3b3b", "#ffb21e"), ("#f3fbff", "#7b2cff", "#22d3ee")]
TITLES = [
    "5 melodies everyone knows 🎵 can you name them all?",
    "Name all 5 songs 🎵 every bounce is one note",
    "Marble music: 5 famous melodies 🎵 how many do you know?",
]


def _hex(rgb):
    return "#%02x%02x%02x" % tuple(int(max(0, min(1, c)) * 255) for c in rgb)


def _hsv(h, s, v):
    import colorsys
    return colorsys.hsv_to_rgb(h % 1, s, v)


def _plan_path(notes_t, seed, vx, k):
    """notes_t: note times (s). Returns bounce points, outgoing velocities, normals, start velocity.

    Every bounce must be physically possible: the marble leaves the tube on the side it came from
    (outgoing velocity . normal > 0, normal = change in velocity). Long notes: a real upward arc.
    Short notes: the marble zigzags (the sideways flip makes the bounce valid while it keeps falling).
    """
    rng = random.Random(seed)
    d = rng.choice([-1, 1])
    p = np.array([rng.uniform(-1.0, 1.0), 0.0])
    v = np.array([d * vx * 0.5, 0.0])
    v0 = v.copy()
    pts, vout, nrm = [], [], []
    tp = 0.0
    for i, t in enumerate(notes_t):
        dt = t - tp
        p = p + v * dt + np.array([0, -0.5 * G * dt * dt])
        v_in = v + np.array([0, -G * dt])
        nxt = notes_t[i + 1] - t if i + 1 < len(notes_t) else 0.7

        def out(dd, drop):
            room = XLIM - 0.6 - dd * p[0]
            sx = max(0.5, min(vx, max(0.0, room) / nxt))
            return np.array([dd * sx, (-drop + 0.5 * G * nxt * nxt) / nxt])

        def ok(vo):
            n = vo - v_in
            return vo @ n / (np.linalg.norm(vo) * np.linalg.norm(n) + 1e-9) > 0.3

        drop = k * nxt
        cands = [(d, drop), (-d, drop)]                     # keep going, or zigzag back
        cands += [(dd, drop * f) for f in (0.6, 0.3, 0.0, -0.3) for dd in (d, -d)]   # bounce higher
        for dd, dr in cands:
            vo = out(dd, dr)
            if ok(vo) and abs(p[0] + vo[0] * nxt) < XLIM - 0.4:
                d = dd
                break
        n = vo - v_in
        n /= np.linalg.norm(n) + 1e-9
        pts.append(p.copy()); vout.append(vo); nrm.append(n)
        v = vo
        tp = t
    return np.array(pts), np.array(vout), np.array(nrm), v0


def _seg_pt(a, b, p):
    ab = b - a
    t = np.clip((p - a) @ ab / (ab @ ab + 1e-9), 0, 1)
    return float(np.linalg.norm(a + t * ab - p))


def _pos(times, pts, vout, v0, t):
    if t < times[0]:
        T = times[0]
        p0 = pts[0] - v0 * T - np.array([0, -0.5 * G * T * T])
        return p0 + v0 * t + np.array([0, -0.5 * G * t * t])
    i = int(np.searchsorted(times, t, side="right") - 1)
    dt = t - times[i]
    return pts[i] + vout[i] * dt + np.array([0, -0.5 * G * dt * dt])


def _clearance(times, pts, vout, v0, nrm, lens, rt):
    c = pts - nrm * (R + rt)
    tang = np.stack([-nrm[:, 1], nrm[:, 0]], 1)
    worst = 1e9
    for t in np.arange(times[0], times[-1], 1 / 120):
        b = _pos(times, pts, vout, v0, t)
        i = int(np.searchsorted(times, t, side="right") - 1)
        for j in range(max(0, i - 6), min(len(pts), i + 7)):
            if j in (i, i + 1):
                continue
            rel = b - c[j]
            along = np.clip(rel @ tang[j], -lens[j] / 2, lens[j] / 2)
            worst = min(worst, float(np.linalg.norm(rel - along * tang[j])) - rt - R)
    return worst


BPY = os.environ.get("BPY", "/home/user/bvenv/bin/python")   # Python 3.11 venv with the `bpy` wheel


def make(out, seed=1, **opts):
    rng = random.Random(seed * 7349 + 5)
    n_songs = int(opts.get("songs", 5))
    pool = list(SONGS)
    rng.shuffle(pool)
    if opts.get("pick"):
        pool = opts["pick"].split(",")
    attempt = int(opts.get("_attempt", 0))
    if attempt:                                   # a retry: same songs, another order
        r2 = random.Random(seed * 31 + attempt)
        head = pool[:n_songs]
        r2.shuffle(head)
        pool = head + pool[n_songs:]
    picks = pool[:n_songs]
    lead, gap = 1.0, 0.55
    notes, times, song_of, ends = [], [], [], []
    t = lead
    for si, key in enumerate(picks):
        _, _, unit, mel = SONGS[key]
        for j, (m, u) in enumerate(mel):
            notes.append(m); times.append(t); song_of.append(si)
            t += u * unit + (gap if j == len(mel) - 1 else 0)
        ends.append(t - gap + 0.15)
    times = np.array(times)
    end = times[-1] + 0.6
    dur = end + 3.4

    # tubes: lower notes are longer (like real chimes); each song gets its own colour family
    lo, hi = min(notes), max(notes)
    lens = np.array([1.25 - 0.45 * (m - lo) / max(1, hi - lo) for m in notes])
    rt = 0.12
    hue0 = rng.random()
    cols = []
    for m, si in zip(notes, song_of):
        h = hue0 + si * 0.21 + 0.08 * (m - lo) / max(1, hi - lo)
        cols.append(_hex(_hsv(h, 0.78, 1.0)))

    def fit(sub, vx, k):
        """Plan the path, then shorten tubes the marble would pass through; (bad tubes, total cut, ...)."""
        pts, vout, nrm, v0 = _plan_path(times, sub, vx, k)
        ln = lens0.copy()
        centres = pts - nrm * (R + rt)
        tang = np.stack([-nrm[:, 1], nrm[:, 0]], 1)
        samp_t = np.arange(0, times[-1] + 0.6, 1 / 240)
        samp = np.array([_pos(times, pts, vout, v0, tt) for tt in samp_t])
        bad, cut = 0, 0.0
        for j in range(len(pts)):
            lo_t = times[j - 1] if j > 0 else 0
            hi_t = times[j + 1] if j + 1 < len(times) else 1e9
            rel = samp[(samp_t < lo_t) | (samp_t > hi_t)] - centres[j]
            if not len(rel):
                continue
            ax = rel @ tang[j]
            off = np.linalg.norm(rel - ax[:, None] * tang[j], axis=1)
            close = np.abs(ax[off < R + rt + 0.04])          # where the marble passes the tube's line
            need = close.min() - np.sqrt(max(0.0, (R + rt + 0.04) ** 2)) * 0 if len(close) else None
            if need is not None:
                # the tube must end before the nearest crossing (minus the marble's radius)
                L = 2 * (close.min() - (R + 0.04))
                if L < ln[j]:
                    cut += ln[j] - max(L, 0)
                    ln[j] = L
                    if L < 0.55:
                        bad += 1
        # tubes must not overlap each other either
        for j in range(len(pts)):
            for i2 in range(max(0, j - 5), j):
                for _ in range(30):
                    a1, a2 = centres[j] - tang[j] * ln[j] / 2, centres[j] + tang[j] * ln[j] / 2
                    b1, b2 = centres[i2] - tang[i2] * ln[i2] / 2, centres[i2] + tang[i2] * ln[i2] / 2
                    dmin = min(_seg_pt(a1, a2, b1), _seg_pt(a1, a2, b2), _seg_pt(b1, b2, a1), _seg_pt(b1, b2, a2),
                               _seg_pt(a1, a2, centres[i2]), _seg_pt(b1, b2, centres[j]))
                    if dmin >= 2 * rt + 0.06 or (ln[j] <= 0.5 and ln[i2] <= 0.5):
                        break
                    big = j if ln[j] >= ln[i2] else i2
                    ln[big] -= 0.05
                    cut += 0.05
                if dmin < 2 * rt + 0.06:
                    bad += 1
        return bad, cut, sub, vx, k, ln, (pts, vout, nrm, v0)

    lens0 = lens.copy()
    best = None
    for j in range(120):
        vx = 3.6 + 0.6 * (j % 4) + rng.uniform(-0.1, 0.1)
        k = 4.8 + 1.0 * ((j // 4) % 4) + rng.uniform(-0.1, 0.1)
        r = fit(seed * 100 + j, vx, k)
        if best is None or r[:2] < best[:2]:
            best = r
        if r[0] == 0 and r[1] < 1.0:
            break
    bad, cut, sub, vx, k, lens, (pts, vout, nrm, v0) = best
    if bad and attempt < 6:                       # a tube would still be in the marble's way: reorder the songs
        return make(out, seed, **{**opts, "_attempt": attempt + 1})
    if bad:
        raise SystemExit(f"marble_music: no clean path for seed {seed}; try another seed")
    shortened = round(float(cut), 2)
    clear = -float(bad)
    centres = pts - nrm * (R + rt)
    angles = np.arctan2(-nrm[:, 0], nrm[:, 1])          # tube axis along the tangent

    # frames: marble position, roll, smoothed camera (never goes back up)
    nfr = int(dur * FPS)
    frames, roll, prev = [], 0.0, None
    cy = cx = None
    for fi in range(nfr):
        tt = min(fi / FPS, end)
        p = _pos(times, pts, vout, v0, tt)
        if prev is not None:
            roll -= (p[0] - prev[0]) / R
        prev = p
        cy = p[1] if cy is None else min(cy, cy + (p[1] - cy) * 0.14)
        cx = p[0] * 0.8 if cx is None else cx + (p[0] * 0.8 - cx) * 0.08
        frames.append([round(fi / FPS, 4), round(float(p[0]), 4), round(float(p[1]), 4), round(roll, 4),
                       round(float(cx), 4), round(float(cy), 4)])
    wall = WALLS[seed % len(WALLS)]
    scale = float(opts.get("scale", 1.0))          # <1 for quick previews
    plan = {
        "width": int(W * scale) // 2 * 2, "height": int(H * scale) // 2 * 2,
        "wall": wall[0], "tiles": wall[1], "exposure": wall[2], "key": wall[3], "fill": wall[4],
        "marble": list(MARBLES[seed % len(MARBLES)]), "r": R, "mz": MZ,
        "fov": 40, "cam": [2.0, 4.0, 7.8], "look": -0.9, "env": 0.45,
        "bloom": [0.45, 0.45, 0.9], "idle": 0.0, "lit": 0.9, "flash": 3.2,
        "bars": [{"x": float(c[0]), "y": float(c[1]), "z": MZ, "angle": float(a), "len": float(l), "r": rt,
                  "color": col, "t": float(tm)} for c, a, l, col, tm in zip(centres, angles, lens, cols, times)],
        "frames": frames,
    }
    work = os.path.abspath(out[:-4] + "_frames")
    shutil.rmtree(work, ignore_errors=True)
    os.makedirs(work)
    with open(work + ".json", "w") as f:
        json.dump(plan, f)
    last = opts.get("only")                                 # e.g. only=0,90: render a slice for checks
    if opts.get("engine", "blender") == "blender" and os.path.exists(BPY):
        # real Blender (Cycles path tracing): soft area shadows, real glass; see marble/blender_render.py
        plan["blender_scale"] = float(opts.get("bscale", 0.5)) * scale
        plan["samples"] = int(opts.get("samples", 16))
        with open(work + ".json", "w") as f:
            json.dump(plan, f)
        rng = [0, len(frames) - 1] if not last else [int(v) for v in str(last).split(",")]
        procs = int(opts.get("procs", 2))                   # Cycles uses all cores; 2 processes overlap set-up
        cuts = [rng[0] + (rng[1] - rng[0] + 1) * k // procs for k in range(procs + 1)]
        ps = [subprocess.Popen([BPY, os.path.join(STAGE, "blender_render.py"), work + ".json", work,
                                str(cuts[k]), str(cuts[k + 1] - 1)], cwd=STAGE, stdout=subprocess.DEVNULL)
              for k in range(procs) if cuts[k + 1] > cuts[k]]
        for p in ps:
            if p.wait():
                raise RuntimeError("blender render failed")
    else:
        args = ["node", os.path.join(STAGE, "render.js"), work + ".json", work]
        if last:
            args += str(last).split(",")
        subprocess.run(args, check=True, cwd=STAGE)
    if last:                                                # a check render: frames only
        return {"length_s": 0, "params": {"frames_dir": work, "clearance": round(clear, 3), "shortened": shortened}, "title": ""}

    # sound: a glassy chime per note (struck tube), a soft low octave for body, one chord at the end
    mix = sound.Mix(dur + 0.5)
    for tt, m in zip(times, notes):
        f = 440 * 2 ** ((m - 69) / 12)
        mix.add(tt, sound.tone(f, 1.4, 0.3, decay=3.2, harmonics=(1, 0.55, 0.22, 0.12, 0.05)))
        mix.add(tt, sound.bell(f * 2, 0.9, 0.06))
        mix.add(tt, sound.tone(f / 2, 0.9, 0.08, decay=4, harmonics=(1, 0.2)))
    for j, iv in enumerate((-12, -5, 0, 4, 7)):
        mix.add(end + 0.05 + j * 0.03, sound.tone(440 * 2 ** ((notes[-1] + iv - 69) / 12), 2.6, 0.1, decay=2,
                                                  harmonics=(1, 0.3, 0.1)))
    mix.buf = sound.reverb(mix.buf, 2.0, 0.3)
    wav = out[:-4] + ".wav"
    mix.write(wav)

    names = [SONGS[s][0] for s in picks]
    v = Video(out, wav, FPS)
    ctx = v.ctx
    files = sorted(os.listdir(work))
    for fi in range(nfr):
        t = fi / FPS
        fn = os.path.join(work, files[min(fi, len(files) - 1)])
        im = Image.open(fn).convert("RGB")
        if im.size != (W, H):
            im = im.resize((W, H), Image.LANCZOS)
        a = np.asarray(im)
        buf = np.empty((H, W, 4), np.uint8)
        buf[..., 0], buf[..., 1], buf[..., 2], buf[..., 3] = a[..., 2], a[..., 1], a[..., 0], 255
        surf = cairo.ImageSurface.create_for_data(memoryview(buf), cairo.FORMAT_RGB24, W, H)
        ctx.set_source_surface(surf); ctx.paint()
        if t >= end:                                   # the end: the whole scene dims softly
            ctx.set_source_rgba(0, 0, 0, min(0.55, ease((t - end) / 0.5) * 0.55))
            ctx.paint()
        # a soft dark band behind the caption so it reads on any wall
        g = cairo.LinearGradient(0, 120, 0, 700)
        g.add_color_stop_rgba(0, 0, 0, 0, 0.55); g.add_color_stop_rgba(1, 0, 0, 0, 0)
        ctx.set_source(g); ctx.rectangle(0, 0, W, 700); ctx.fill()
        L.caption(ctx, [(f"{n_songs} melodies ", L.GOLD), ("everyone knows", L.WHITE)], y=245, size=66)
        text(ctx, "Can you name them all?", W / 2, 305, 44, font=L.FONT, col=(0.92, 0.92, 0.96), bold=False)
        for si in range(n_songs):
            y = 385 + si * 54
            text(ctx, f"{si + 1}:", 120, y, 42, font=L.FONT, col=L.WHITE, align="left")
            if t >= ends[si]:
                kr = min(1.0, (t - ends[si]) / 0.25)
                col = tuple(c1 + (c2 - c1) * min(1.0, (t - ends[si]) / 0.8) for c1, c2 in zip(L.GOLD, L.WHITE))
                text(ctx, names[si], 175, y, 42 * (0.8 + 0.2 * kr), font=L.FONT, col=col, align="left", max_w=800)
            elif si == sum(1 for e in ends if t >= e) and t >= times[0]:
                text(ctx, "?", 175, y, 42, font=L.FONT, col=L.GOLD, align="left")
        if t >= end:
            ts = t - end
            kk = pop_scale(ts - 0.2, 0.35)
            if kk > 0.05:
                text(ctx, "How many did you get?", W / 2, 1020, 76 * kk, font=L.FONT, col=L.GOLD, outline=7, outline_col=(0, 0, 0))
            k2 = pop_scale(ts - 0.7, 0.35)
            if k2 > 0.05:
                text(ctx, f"comment 0 to {n_songs}", W / 2, 1110, 50 * k2, font=L.FONT, col=L.WHITE)
        v.emit()
    v.close()
    if not opts.get("keep"):
        shutil.rmtree(work, ignore_errors=True)
        os.remove(work + ".json")
    return {
        "length_s": round(dur, 2),
        "params": {"attempt": attempt, "songs": picks, "sub": sub, "vx": round(vx, 2), "drop": round(k, 2), "clearance": round(clear, 2), "shortened": shortened,
                   "wall": wall[0]},
        "title": rng.choice(TITLES),
        "description": "Every bounce plays one note. All melodies are public domain (" +
                       ", ".join(f"{SONGS[s][0]} by {SONGS[s][1]}" for s in picks) + "), played by our own synth.",
        "tags": ["marble music", "satisfying", "guess the song", "music", "3d animation", "asmr", "classical music"],
        "hashtags": "#shorts #marblemusic #satisfying #guessthesong",
    }
