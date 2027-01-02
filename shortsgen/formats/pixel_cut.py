"""Guess the animal: a knife cuts a photo into more and more pixels (12-31, the owner's ask; outside research:
"Guess the Animal: How Many Cuts Do You Need?" 4.6M views in 18 s, "Can You Guess the Animal Before the Last
Cut?" 62k from a 7.6k-subscriber channel, reports/research-2026-12-31-pixel-cut.md).

A photo of an animal starts as ONE block (its average colour) on a table. Every knife cut slices one full line
across the board and adds a row or a column: each half becomes the average colour of its part of the photo.
Level by level the cuts halve every column, then every row (1 -> 2 -> 4 ... -> 128 x 128 = 16,384 pixels in
254 cuts), slow at first, then faster and faster. Blocks are cubes: a bevelled top face, a darker front face,
a groove between them; the two halves push apart a little on a slow cut. The counter under the board says
"N cuts / M pixels". At the end the sharp photo fades in and the caption names the animal; one question:
"At which cut did you get it?".

Photos: iNaturalist observations with a CC0 photo licence only (no credit needed; we credit anyway), picked by
eye (subject large and clear). Only their ids are in this file; the photos are downloaded at make time into
out/inat/ and never committed. The knife is our own Blender model (shortsgen/pixelcut/make_knife.py).
"""
import hashlib
import json
import math
import os
import random
import subprocess

import cairo
import numpy as np
import requests
from PIL import Image, ImageDraw, ImageFilter

from .. import sound
from ..canvas import Video, W, H, text
from ._look import FONT, GOLD, WHITE, caption
from ..pixelcut import camera as cam, motion

FPS = 30
N = 128                     # final grid: N x N cells
TS = 1024                   # board texture size (px), 8 px per final cell
M = 28                      # texture margin, room for the halves to push apart
CELL = TS // N
# seconds per cut on each level (level k has 2^(k-1) vertical cuts, then as many horizontal ones)
# 01-01: 23.7 s -> ~16 s; the niche's biggest this week (2.6-4.8M) all last 15 s
PACE = [0.52, 0.34, 0.19, 0.095, 0.05, 0.026, 0.0135]
TURN = 0.18                 # extra time when the knife turns from columns to rows (or back)
INTRO, HOLD, REVEAL = 0.4, 0.4, 2.8

# animal -> iNaturalist photo (CC0), observation, square crop (centre x, centre y as fractions; side as a
# fraction of the short side). "a"/"an" for the caption.
ANIMALS = {
    "red panda": dict(id=523438207, ext="jpg", obs=290949501, crop=(0.38, 0.30, 0.62), art="a"),
    "capybara": dict(id=235001414, ext="jpg", obs=137581633, crop=(0.5, 0.45, 1.0), art="a"),
    "tiger": dict(id=673051195, ext="jpg", obs=368498398, crop=(0.47, 0.5, 1.0), art="a"),
    "hippo": dict(id=57201706, ext="jpg", obs=36204497, crop=(0.62, 0.5, 0.85), art="a"),
    "koala": dict(id=334142508, ext="jpg", obs=190585782, crop=(0.55, 0.42, 0.75), art="a"),
    "penguin": dict(id=108375608, ext="jpeg", obs=67126473, crop=(0.45, 0.5, 1.0), art="a"),
    "owl": dict(id=119330691, ext="jpeg", obs=73117506, crop=(0.66, 0.5, 1.0), art="an"),
    "giraffe": dict(id=110379206, ext="jpg", obs=68205321, crop=(0.47, 0.42, 0.68), art="a"),
    "zebra": dict(id=96190867, ext="jpg", obs=60169953, crop=(0.48, 0.5, 1.0), art="a"),
    "raccoon": dict(id=22029254, ext="jpg", obs=14764500, crop=(0.48, 0.5, 1.0), art="a"),
    "toucan": dict(id=551650760, ext="jpg", obs=305929612, crop=(0.5, 0.5, 1.0), art="a"),
    "meerkat": dict(id=561638645, ext="jpg", obs=311141612, crop=(0.5, 0.45, 1.0), art="a"),
    "lion": dict(id=158168744, ext="jpg", obs=95286309, crop=(0.5, 0.5, 1.0), art="a"),
    "fox": dict(id=593398391, ext="jpg", obs=327531235, crop=(0.5, 0.5, 1.0), art="a"),
    "flamingo": dict(id=324582155, ext="jpg", obs=185812778, crop=(0.45, 0.5, 1.0), art="a"),
    "peacock": dict(id=321879402, ext="jpeg", obs=184401253, crop=(0.5, 0.5, 1.0), art="a"),
    "octopus": dict(id=565526209, ext="jpg", obs=313177562, crop=(0.5, 0.5, 1.0), art="an"),
}
THEMES = {   # the table under the board
    "mat": dict(base=(0.11, 0.33, 0.25), line=(0.55, 0.78, 0.66), kind="mat"),
    "navy": dict(base=(0.09, 0.16, 0.30), line=(0.55, 0.68, 0.90), kind="mat"),
    "walnut": dict(base=(0.30, 0.18, 0.10), line=(0.20, 0.11, 0.06), kind="wood"),
}
TITLES = [
    "Can you guess the animal? 🔪 Wait for the face",
    "Every cut adds pixels 🔪 at which cut did you get the animal?",
    "Guess the animal 🔪 1 pixel to 16,384 · how many cuts did you need?",
    "Name the animal before the knife finishes 🔪 comment your cut",
]
HERE = os.path.dirname(__file__)
LIGHT = np.array([-0.45, -0.35, 0.75])      # the key light (knife3d.py): shadows fall right and away


# ---------------------------------------------------------------- geometry (the shared camera)
def _fit(src, dst):
    A, bb = [], []
    for (x, y), (p, q) in zip(src, dst):
        A.append([x, y, 1, 0, 0, 0, -p * x, -p * y]); bb.append(p)
        A.append([0, 0, 0, x, y, 1, -q * x, -q * y]); bb.append(q)
    h = np.linalg.solve(np.array(A, float), np.array(bb, float))
    return np.append(h, 1).reshape(3, 3)


def _hull(pts):
    """Convex hull (monotone chain) of 2D points, as a list of tuples."""
    P = sorted(set((float(x), float(y)) for x, y in pts))
    if len(P) < 3:
        return P
    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for p in P:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(P):
        while len(up) >= 2 and cross(up[-2], up[-1], p) <= 0:
            up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]


def _coeffs(Hm):
    """PIL PERSPECTIVE coefficients (screen -> source) from a source -> screen homography."""
    G = np.linalg.inv(Hm)
    G = G / G[2, 2]
    return tuple(G.flatten()[:8])


def _board_H():
    """Board texture px (with the margin M) -> screen, on the plane of the blocks' tops."""
    n = TS + 2 * M
    src = [(0, 0), (n, 0), (n, n), (0, n)]
    dst = [tuple(cam.project(cam.texture_to_world(u - M, v - M, TS))) for u, v in src]
    return _fit(src, dst)


def _front_H(fh):
    """Front face strip px (u along the board with margin, v down 0..fh) -> screen."""
    n = TS + 2 * M
    src = [(0, 0), (n, 0), (n, fh), (0, fh)]
    pts = [((0 - M) / TS - 0.5) * cam.B, ((n - M) / TS - 0.5) * cam.B]
    dst = [tuple(cam.project([pts[0], -cam.B / 2, cam.HB])), tuple(cam.project([pts[1], -cam.B / 2, cam.HB])),
           tuple(cam.project([pts[1], -cam.B / 2, 0])), tuple(cam.project([pts[0], -cam.B / 2, 0]))]
    return _fit(src, dst)


def _table_H(x0, y0, ppm):
    """Table texture px (ppm px per metre, (0, 0) at world (x0, y1 top)) -> screen on z = 0."""
    src = [(0, 0), (1000, 0), (1000, 1000), (0, 1000)]
    dst = [tuple(cam.project([x0 + u / ppm, y0 - v / ppm, 0])) for u, v in src]
    return _fit(src, dst)


# ---------------------------------------------------------------- photo
def _photo(name):
    a = ANIMALS[name]
    os.makedirs("out/inat", exist_ok=True)
    path = f"out/inat/{a['id']}.jpg"
    if not os.path.exists(path):
        url = f"https://inaturalist-open-data.s3.amazonaws.com/photos/{a['id']}/large.{a['ext']}"
        r = requests.get(url, timeout=60)
        r.raise_for_status()
        open(path, "wb").write(r.content)
    im = Image.open(path).convert("RGB")
    cx, cy, s = a["crop"]
    side = s * min(im.size)
    x0 = min(max(0, cx * im.width - side / 2), im.width - side)
    y0 = min(max(0, cy * im.height - side / 2), im.height - side)
    return im.crop((int(x0), int(y0), int(x0 + side), int(y0 + side))).resize((TS, TS), Image.LANCZOS)


# ---------------------------------------------------------------- the cuts
def _cuts():
    """[(axis, boundary in cells)]: per level, every column is halved left to right, then every row top to
    bottom."""
    out = []
    for k in range(1, 8):
        step = N >> k
        for ax in (0, 1):
            for j in range(1 << (k - 1)):
                out.append((ax, step * (2 * j + 1), k))
    return out


def _timeline(pace):
    cuts = _cuts()
    t, ts, prev = INTRO, [], 0
    for ax, b, k in cuts:
        d = pace[k - 1]
        if ax != prev:
            d += TURN
        prev = ax
        t += d
        ts.append((t, ax, b, k, d))
    return ts


# ---------------------------------------------------------------- board texture
class Board:
    def __init__(self, photo):
        a = np.asarray(photo, np.float32) / 255.0
        cells = a.reshape(N, CELL, N, CELL, 3).mean(axis=(1, 3))
        S = np.zeros((N + 1, N + 1, 3), np.float64)
        S[1:, 1:] = cells.cumsum(0).cumsum(1)
        self.S = S
        self.size = TS + 2 * M

    def colours(self, X, Y):
        X, Y = np.asarray(X), np.asarray(Y)
        S = self.S
        A = S[Y[1:]][:, X[1:]] - S[Y[:-1]][:, X[1:]] - S[Y[1:]][:, X[:-1]] + S[Y[:-1]][:, X[:-1]]
        area = np.outer(np.diff(Y), np.diff(X))[..., None]
        return (A / area).astype(np.float32)

    def _axis(self, bounds, seams):
        """Per output px along one axis: block index, distance to the block's start and end, block size,
        inside-board flag, seam-gap flag."""
        n = self.size
        x = np.arange(n, dtype=np.float32) + 0.5
        disp = np.zeros(n, np.float32)
        gap = np.zeros(n, bool)
        for B, a in seams:                       # B in texture px (without margin), a = half opening
            Bm = B + M
            disp += np.clip(x - Bm, -a, a)
            gap |= np.abs(x - Bm) < a
        src = x - disp - M                       # texture px of the unsplit board
        inside = (src >= 0) & (src < TS)
        bp = np.asarray(bounds, np.float32) * CELL
        idx = np.clip(np.searchsorted(bp, src, side="right") - 1, 0, len(bounds) - 2)
        d0 = src - bp[idx]
        d1 = bp[idx + 1] - src
        return idx, d0, d1, (bp[idx + 1] - bp[idx]), inside, gap

    def render(self, X, Y, seamsX=(), seamsY=()):
        C = self.colours(X, Y)
        ci, dx0, dx1, w, inx, gx = self._axis(X, seamsX)
        ri, dy0, dy1, h, iny, gy = self._axis(Y, seamsY)
        col = C[ri[:, None], ci[None, :]]                       # (n, n, 3)
        mn = np.minimum(w[None, :], h[:, None])
        g = np.clip(0.045 * mn, 1.0, 6.0)                       # groove at each block's right and bottom
        f = np.clip(0.14 * h, 0.0, 18.0)[:, None]               # front face strip
        hb = np.clip(0.035 * mn, 0.0, 4.0)
        dx1b, dy1b = dx1[None, :], dy1[:, None]
        groove = (dx1b < g) | (dy1b < g)
        front = (~groove) & (dy1b < g + f)
        shade = np.ones(col.shape[:2], np.float32)
        top = ~(groove | front)
        v = (dy0 / np.maximum(h, 1))[:, None]
        shade = np.where(top, 1.05 - 0.08 * v, shade)
        shade = np.where(top & (dy0[:, None] < hb), shade * 1.16 + 0.0, shade)
        shade = np.where(top & (dx0[None, :] < hb), shade * 1.07, shade)
        shade = np.where(top & (dx1b < g + hb), shade * 0.9, shade)
        fv = np.clip((g + f - dy1b) / np.maximum(f, 1), 0, 1)   # front face: darker towards its bottom
        shade = np.where(front, 0.66 - 0.12 * fv, shade)
        shade = np.where(groove, 0.22, shade)
        out = col * shade[..., None] + np.where(top & (dy0[:, None] < hb), 0.03, 0)[..., None]
        seam = gx[None, :] | gy[:, None]
        out = np.where(seam[..., None], 0.07, out)
        alpha = (inx[None, :] & iny[:, None]) | seam & (inx[None, :] | gx[None, :]) & (iny[:, None] | gy[:, None])
        rgba = np.concatenate([np.clip(out, 0, 1), alpha[..., None].astype(np.float32)], -1)
        return Image.fromarray((rgba * 255).astype(np.uint8), "RGBA"), C


# ---------------------------------------------------------------- the table (background)
def _table(theme, seed):
    th = THEMES[theme]
    rng = np.random.default_rng(seed)
    # the part of the table on screen, in metres
    Hs = np.linalg.inv(_table_H(0, 0, 1000.0))
    corners = []
    for x, y in ((0, 0), (W, 0), (W, H), (0, H)):
        p = Hs @ [x, y, 1]
        corners.append((p[0] / p[2] / 1000.0, -p[1] / p[2] / 1000.0))
    x0 = min(c[0] for c in corners) - 0.02
    x1 = max(c[0] for c in corners) + 0.02
    y0 = min(c[1] for c in corners) - 0.02
    y1 = max(c[1] for c in corners) + 0.02
    ppm = 2400.0
    ww, wh = int((x1 - x0) * ppm), int((y1 - y0) * ppm)
    xs = x0 + np.arange(ww) / ppm
    ys = y1 - np.arange(wh) / ppm
    base = np.array(th["base"], np.float32)
    if th["kind"] == "mat":
        img = np.ones((wh, ww, 3), np.float32) * base
        noise = rng.normal(0, 0.012, (wh // 4, ww // 4)).astype(np.float32)
        noise = np.asarray(Image.fromarray(((noise + 0.5) * 255).clip(0, 255).astype(np.uint8)).resize((ww, wh), Image.BILINEAR), np.float32) / 255 - 0.5
        img += noise[..., None]
        line = np.array(th["line"], np.float32)
        for step, a, wm in ((0.01, 0.16, 0.0007), (0.05, 0.34, 0.0013)):
            mx = np.abs(((xs + step / 2) % step) - step / 2) < wm / 2
            my = np.abs(((ys + step / 2) % step) - step / 2) < wm / 2
            m = mx[None, :] | my[:, None]
            img = np.where(m[..., None], img * (1 - a) + line * a, img)
    else:   # walnut planks running away from the viewer
        pw = 0.09
        plank = np.floor(xs / pw).astype(int)
        tone = rng.uniform(0.85, 1.12, plank.max() - plank.min() + 2)[plank - plank.min()]
        g = rng.normal(0, 1, (max(2, wh // 24), ww)).astype(np.float32)
        g = np.asarray(Image.fromarray(((g * 0.12 + 0.5) * 255).clip(0, 255).astype(np.uint8)).resize((ww, wh), Image.BICUBIC), np.float32) / 255 - 0.5
        fine = np.sin(xs[None, :] * 900 + g * 9.0) * 0.5 + 0.5
        img = base[None, None, :] * (tone[None, :, None] * (0.9 + 0.2 * fine[..., None]))
        gap = ((xs % pw) < 0.0015)[None, :, None]
        img = np.where(gap, img * 0.45, img)
    tex = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8), "RGB")
    scr = tex.transform((W, H), Image.PERSPECTIVE, _coeffs(_table_H(x0, y1, ppm)), Image.BILINEAR)
    a = np.asarray(scr, np.float32) / 255
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.hypot((xx - W * 0.42) / W, (yy - H * 0.42) / H)
    a = a * (1.12 - 0.7 * r[..., None] ** 1.6)
    # the board's shadow on the table, from the key light
    base_pts = [(-cam.B / 2, cam.B / 2), (cam.B / 2, cam.B / 2), (cam.B / 2, -cam.B / 2), (-cam.B / 2, -cam.B / 2)]
    poly = []
    for x, y in base_pts:
        for z in (0, cam.HB):
            P = np.array([x, y, z])
            s_ = (0 - LIGHT[2]) / (P[2] - LIGHT[2])
            S = LIGHT + (P - LIGHT) * s_
            poly.append(tuple(cam.project(S)))
    sh = Image.new("L", (W, H), 0)
    ImageDraw.Draw(sh).polygon(_hull(poly), fill=170)
    sh = np.asarray(sh.filter(ImageFilter.GaussianBlur(10)), np.float32)[..., None] / 255
    a = a * (1 - 0.6 * sh)
    return (np.clip(a, 0, 1) * 255).astype(np.uint8)


# ---------------------------------------------------------------- sound
def _chop(vol, rng):
    t = np.arange(int(sound.SR * 0.12)) / sound.SR
    knock = sum(a * np.sin(2 * np.pi * f * t + rng.uniform(0, 6)) * np.exp(-t * d)
                for f, a, d in ((rng.uniform(760, 880), 0.8, 70), (rng.uniform(1450, 1650), 0.45, 110), (2700, 0.25, 160)))
    thump = np.sin(2 * np.pi * 120 * t) * np.exp(-t * 45) * 0.9
    noise = rng.normal(0, 1, len(t)) * np.exp(-t * 260) * 0.35
    return vol * (knock + thump + noise) * np.minimum(1, t * 3000)


def _sound(tl, dur, seed, path):
    rng = np.random.default_rng(seed)
    mix = sound.Mix(dur + 0.6)
    mix.add(0.05, sound.whoosh(0.5, 0.12, seed=seed))                     # the knife comes in
    last = -1
    for i, (t, ax, b, k, d) in enumerate(tl):
        v = 0.55 * min(1.0, (d / 0.5) ** 0.45)
        if t - last < 0.018:
            continue
        last = t
        mix.add(t, _chop(v, rng))
        if d >= 0.15:
            mix.add(t - d * 0.55, sound.whoosh(min(0.3, d * 0.5), 0.07, seed=i))
            mix.add(t, sound.tone(3150 + 90 * k, 0.5, 0.05, decay=10, harmonics=(1, 0.45, 0.15)))
    # a low pad that climbs a step on every level: tension
    t_end = tl[-1][0]
    root = 110.0
    for k in range(1, 8):
        t0 = INTRO if k == 1 else [x[0] for x in tl if x[3] == k][0] - [x[4] for x in tl if x[3] == k][0]
        t1 = [x[0] for x in tl if x[3] == k][-1]
        f = root * 2 ** ([0, 2, 3, 5, 7, 8, 10][k - 1] / 12)
        tt = np.arange(int(sound.SR * (t1 - t0 + 0.3))) / sound.SR
        env = np.minimum(1, tt * 4) * np.minimum(1, (tt[-1] - tt) * 6 + 0.001)
        pad = sum(a * np.sin(2 * np.pi * f * m * tt) for m, a in ((1, 0.5), (2, 0.25), (3, 0.08), (1.5, 0.12)))
        mix.add(t0, 0.07 * (0.6 + 0.1 * k) * env * pad)
    tr = t_end + HOLD
    for j, iv in enumerate((0, 4, 7, 12, 16)):
        mix.add(tr + j * 0.07, sound.bell(523.25 * 2 ** (iv / 12), 2.4, 0.3))
    mix.add(tr, sound.win(0.35))
    mix.buf = sound.reverb(mix.buf, 1.2, 0.16)
    mix.write(path)


# ---------------------------------------------------------------- the knife
def _knife_outlines():
    """Knife outlines in its own frame (see knife3d.py), for its shadow: the blade plate, bolster, handle."""
    us = np.linspace(0, 1, 40)
    edge = [(u * motion.BL, 0.0 if u < 0.68 else 0.013 * ((u - 0.68) / 0.32) ** 2, 0) for u in us]
    spine = [(u * motion.BL, 0.05 if u < 0.55 else 0.05 - 0.037 * ((u - 0.55) / 0.45) ** 1.5, 0) for u in us[::-1]]
    blade = edge + spine
    def box(x0, x1, y0, y1, hz):
        return [(x, y, z) for z in (-hz, hz) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    return [np.array(blade), np.array(box(-0.016, 0.003, 0.006, 0.0495, 0.0058)),
            np.array(box(-0.135, -0.015, 0.012, 0.045, 0.0108))]


OUTLINES = _knife_outlines()


def _shadow(Mk):
    """The knife's shadow on the board (blocks' tops) and the table, as an L image, and how high the knife is."""
    img = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(img)
    hs = []
    for k, pts in enumerate(OUTLINES):
        P = np.c_[pts, np.ones(len(pts))] @ Mk.T
        P = P[:, :3]
        P[:, 2] = np.maximum(P[:, 2], cam.HB)
        hs.append(P[:, 2].mean() - cam.HB)
        out = []
        for p in P:
            for z in (cam.HB, 0.0):
                s_ = (z - LIGHT[2]) / (p[2] - LIGHT[2])
                S = LIGHT + (p - LIGHT) * s_
                if z == 0.0 or (abs(S[0]) <= cam.B / 2 and abs(S[1]) <= cam.B / 2):
                    break
            out.append(cam.project(S))
        out = np.array(out)
        if k == 0:
            d.polygon([tuple(q) for q in out], fill=255)
        else:
            d.polygon(_hull(out), fill=255)
    h = float(np.mean(hs))
    img = img.filter(ImageFilter.GaussianBlur(2.5 + 420 * h))
    return img, h


def _knife_frames(poses, samples, procs, lo=0, hi=None):
    """Render the knife on every frame with Blender (cached by the poses). Returns the frame directory."""
    mats = [np.round(Mk, 6).tolist() for Mk, _ in poses]
    src = open(os.path.join(HERE, "..", "pixelcut", "knife3d.py")).read() + json.dumps(mats) + str(samples)
    key = hashlib.sha1(src.encode()).hexdigest()[:12]
    outd = os.path.abspath(f"out/pixelcut/k_{key}")
    os.makedirs(outd, exist_ok=True)
    todo = []
    for f, (Mk, _) in enumerate(poses):
        bb = motion.bbox(Mk)
        if bb[2] < 0 or bb[0] > W or bb[3] < 0 or bb[1] > H or f < lo or (hi is not None and f >= hi):
            continue
        if not os.path.exists(f"{outd}/k{f:04d}.png"):
            todo.append([f, mats[f], bb])
    if todo:
        print(f"pixel_cut: rendering {len(todo)} knife frames in Blender ({procs} processes)", flush=True)
        jobs = []
        for p in range(procs):
            job = dict(cam=cam.blender_matrix(), lens=cam.lens_mm(), board=cam.B, hb=cam.HB, samples=samples,
                       threads=max(1, 4 // procs), frames=todo[p::procs], all=mats, out=outd)
            jp = f"{outd}/job{p}.json"
            json.dump(job, open(jp, "w"))
            jobs.append(subprocess.Popen([BPY, os.path.join(HERE, "..", "pixelcut", "knife3d.py"), jp],
                                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
        for j in jobs:
            if j.wait() != 0:
                raise SystemExit("pixel_cut: the Blender knife render failed (run knife3d.py on a job file to see why)")
    return outd


BPY = os.environ.get("BPY", "/home/user/bvenv/bin/python")


def _choose(seed, animal):
    if animal:
        return animal
    used = set()
    try:
        for line in open("manifest.jsonl"):
            r = json.loads(line)
            if r.get("format") == "pixel_cut" and r.get("video_id") and not r.get("withdrawn"):
                used.add(r.get("params", {}).get("animal"))
    except FileNotFoundError:
        pass
    names = list(ANIMALS)
    random.Random(seed).shuffle(names)
    fresh = [n for n in names if n not in used]
    return (fresh or names)[0]


def make(out, seed, animal=None, theme=None, pace=None, only=None, samples=14, procs=2, **_):
    rng = random.Random(seed)
    animal = _choose(seed, animal)
    theme = theme or ["mat", "walnut", "navy"][seed % 3]
    pace_l = [float(x) for x in pace.split(",")] if pace else PACE
    tl = _timeline(pace_l)
    t_last = tl[-1][0]
    dur = t_last + HOLD + REVEAL
    nfr = int(dur * FPS)
    wav = out[:-4] + ".wav"
    _sound(tl, dur, seed, wav)

    photo = _photo(animal)
    board = Board(photo)
    bg = _table(theme, seed)
    poses = motion.poses(tl, N, FPS, nfr, t_last + 0.2)
    lo, hi = (int(x) for x in only.split(",")) if only else (0, nfr)
    kdir = _knife_frames(poses, int(samples), int(procs), lo, hi)
    Hb = _board_H()
    cb = _coeffs(Hb)
    FH = 24
    cf = _coeffs(_front_H(FH))
    sharp = Image.new("RGBA", (TS + 2 * M, TS + 2 * M), (0, 0, 0, 0))
    sharp.paste(photo.convert("RGBA"), (M, M))
    sharp_w = sharp.transform((W, H), Image.PERSPECTIVE, cb, Image.BICUBIC)
    fade = np.linspace(0.62, 0.36, FH)[:, None, None]
    sharp_row = np.asarray(photo, np.float32)[TS - 3]

    v = Video(out, wav, FPS)
    ctx = v.ctx
    buf = np.ndarray((H, W, 4), np.uint8, v.surf.get_data())
    ci = 0
    X, Y = [0, N], [0, N]
    a_name = ANIMALS[animal]["art"]
    for fi in range(nfr):
        t = fi / FPS
        while ci < len(tl) and tl[ci][0] <= t:
            _, ax, b, k, d = tl[ci]
            (X if ax == 0 else Y).append(b)
            (X if ax == 0 else Y).sort()
            ci += 1
        if not (lo <= fi < hi):
            v.emit()
            continue
        Mk, sink = poses[fi]
        # the blade in the board pushes the two halves of its line apart
        sx, sy = [], []
        if ci > 0 and sink > 0:
            _, ax, b, k, d = tl[ci - 1]
            (sx if ax == 0 else sy).append((b * CELL, 1.0 + 7.0 * sink))
        tex, C = board.render(X, Y, sx, sy)
        frame = Image.fromarray(bg, "RGB")
        # front face of the board: the cubes of the bottom row, darker
        rv = min(1.0, max(0.0, (t - t_last - HOLD) / 0.6))
        row = np.asarray(tex)[M + TS - 3].astype(np.float32)
        if rv > 0:
            row[M:M + TS, :3] = row[M:M + TS, :3] * (1 - rv) + sharp_row * rv
        face = np.concatenate([np.clip(row[None, :, :3] / 255.0 * fade, 0, 1), np.repeat(row[None, :, 3:] / 255.0, FH, 0)], -1)
        face_im = Image.fromarray((face * 255).astype(np.uint8), "RGBA")
        fw = face_im.transform((W, H), Image.PERSPECTIVE, cf, Image.BILINEAR)
        frame.paste(fw, (0, 0), fw)
        warped = tex.transform((W, H), Image.PERSPECTIVE, cb, Image.BILINEAR)
        if rv > 0:
            warped = Image.blend(warped, sharp_w, rv)
        frame.paste(warped, (0, 0), warped)
        # the knife: its shadow, then the Blender render
        kp = f"{kdir}/k{fi:04d}.png"
        if os.path.exists(kp):
            sh, hk = _shadow(Mk)
            dark = Image.new("RGB", (W, H), (0, 0, 0))
            frame = Image.composite(dark, frame, sh.point(lambda q: int(q * (0.5 - min(0.25, hk * 3)))))
            frame = frame.convert("RGBA")
            frame.alpha_composite(Image.open(kp))
            frame = frame.convert("RGB")
        arr = np.asarray(frame)
        buf[..., 0] = arr[..., 2]
        buf[..., 1] = arr[..., 1]
        buf[..., 2] = arr[..., 0]
        buf[..., 3] = 255
        v.surf.mark_dirty()
        cuts = ci
        pixels = (len(X) - 1) * (len(Y) - 1)
        if rv < 0.5:
            caption(ctx, [("Can you guess the ", WHITE), ("animal?", GOLD)], y=300, size=76)
            text(ctx, f"{cuts} cut" + ("" if cuts == 1 else "s"), W / 2, 1338, 46, col=(0.92, 0.92, 0.92), font=FONT, outline=6)
            text(ctx, f"{pixels:,} pixel" + ("" if pixels == 1 else "s"), W / 2, 1448, 104, col=WHITE, font=FONT, outline=10)
        else:
            caption(ctx, [("It's " + a_name + " ", WHITE), (animal + "!", GOLD)], y=300, size=84)
            text(ctx, "At which cut did you get it?", W / 2, 1360, 62, col=WHITE, font=FONT, outline=8)
            text(ctx, "Comment your number", W / 2, 1450, 50, col=GOLD, font=FONT, outline=7)
        v.emit()
    v.close()
    os.remove(wav)
    a = ANIMALS[animal]
    return {
        "length_s": round(nfr / FPS, 2),
        "params": {"animal": animal, "theme": theme, "cuts": len(tl), "pixels": N * N, "photo": a["id"],
                   "obs": a["obs"], "reveal_at": round(t_last + HOLD, 2), "knife": "blender"},
        "title": TITLES[seed % len(TITLES)],
        "description_extra": ("Every knife cut adds a row or a column of pixels: from 1 pixel to 16,384. "
                              "At which cut did you get the animal? Comment your number! "
                              f"Photo: iNaturalist observation {a['obs']} (CC0)."),
        "tags": ["guess the animal", "pixel", "knife", "satisfying", "puzzle", "quiz", "guess"],
        "hashtags": "#shorts #guesstheanimal #satisfying",
    }
