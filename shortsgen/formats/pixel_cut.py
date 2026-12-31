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
import json
import math
import os
import random

import cairo
import numpy as np
import requests
from PIL import Image, ImageFilter

from .. import sound
from ..canvas import Video, W, H, text
from ._look import FONT, GOLD, WHITE, caption

FPS = 30
N = 128                     # final grid: N x N cells
TS = 1024                   # board texture size (px), 8 px per final cell
M = 28                      # texture margin, room for the halves to push apart
CELL = TS // N
# screen quad of the board (perspective: the far edge is narrower)
QUAD = [(140, 450), (940, 450), (990, 1215), (90, 1215)]   # tl, tr, br, bl
THICK = 34                  # front face of the board (px on screen)
# seconds per cut on each level (level k has 2^(k-1) vertical cuts, then as many horizontal ones)
PACE = [0.72, 0.5, 0.3, 0.16, 0.085, 0.045, 0.024]
INTRO, HOLD, REVEAL = 0.7, 0.55, 3.2

# animal -> iNaturalist photo (CC0), observation, square crop (centre x, centre y as fractions; side as a
# fraction of the short side). "a"/"an" for the caption.
ANIMALS = {
    "red panda": dict(id=523438207, ext="jpg", obs=290949501, crop=(0.5, 0.42, 1.0), art="a"),
    "capybara": dict(id=235001414, ext="jpg", obs=137581633, crop=(0.5, 0.45, 1.0), art="a"),
    "tiger": dict(id=673051195, ext="jpg", obs=368498398, crop=(0.47, 0.5, 1.0), art="a"),
    "hippo": dict(id=57201706, ext="jpg", obs=36204497, crop=(0.62, 0.5, 0.85), art="a"),
    "koala": dict(id=334142508, ext="jpg", obs=190585782, crop=(0.55, 0.42, 0.75), art="a"),
    "penguin": dict(id=108375608, ext="jpeg", obs=67126473, crop=(0.45, 0.5, 1.0), art="a"),
    "owl": dict(id=119330691, ext="jpeg", obs=73117506, crop=(0.66, 0.5, 1.0), art="an"),
    "giraffe": dict(id=110379206, ext="jpg", obs=68205321, crop=(0.42, 0.4, 0.85), art="a"),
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
    "Every cut adds pixels 🔪 at which cut did you get the animal?",
    "Guess the animal 🔪 1 pixel to 16,384 · how many cuts did you need?",
    "Name the animal before the knife finishes 🔪 comment your cut",
]
HERE = os.path.dirname(__file__)
KNIFE = os.path.join(HERE, "..", "pixelcut", "knife.png")


# ---------------------------------------------------------------- geometry
def _homography(src, dst):
    """3x3 H with dst ~ H @ src for 4 point pairs."""
    A = []
    for (x, y), (u, v) in zip(src, dst):
        A.append([x, y, 1, 0, 0, 0, -u * x, -u * y])
        A.append([0, 0, 0, x, y, 1, -v * x, -v * y])
    b = np.array([c for p in dst for c in p], float)
    h = np.linalg.solve(np.array(A, float), b)
    return np.append(h, 1).reshape(3, 3)


def _proj(Hm, x, y):
    p = Hm @ np.array([x, y, 1.0])
    return p[0] / p[2], p[1] / p[2]


WORLD = [(0, 0), (TS, 0), (TS, TS), (0, TS)]
H_W2S = _homography(WORLD, QUAD)                    # board/world texture px -> screen
H_S2W = np.linalg.inv(H_W2S)


def _warp_coeffs(Hs2w, ox, oy, m=0):
    """PIL PERSPECTIVE coefficients for an output box whose top-left is (ox, oy) on screen, sampling a texture
    whose (0, 0) is world (-m, -m)."""
    T = np.array([[1, 0, ox], [0, 1, oy], [0, 0, 1.0]])
    S = np.array([[1, 0, m], [0, 1, m], [0, 0, 1.0]])
    G = S @ Hs2w @ T
    G = G / G[2, 2]
    return tuple(G.flatten()[:8])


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
    t, ts = INTRO, []
    for ax, b, k in cuts:
        d = pace[k - 1]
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
    # world texture covering the screen: world x in [-1100, 2124], y in [-2400, 1900] (1 px per unit)
    wx0, wy0, ww, wh = -1100, -2400, 3224, 4300
    base = np.array(th["base"], np.float32)
    if th["kind"] == "mat":
        img = np.ones((wh, ww, 3), np.float32) * base
        noise = rng.normal(0, 0.012, (wh // 4, ww // 4)).astype(np.float32)
        noise = np.asarray(Image.fromarray(((noise + 0.5) * 255).clip(0, 255).astype(np.uint8)).resize((ww, wh), Image.BILINEAR), np.float32) / 255 - 0.5
        img += noise[..., None]
        line = np.array(th["line"], np.float32)
        ys, xs = np.arange(wh) + wy0, np.arange(ww) + wx0
        for step, a, wpx in ((64, 0.16, 2), (320, 0.34, 4)):
            mx = (np.abs(((xs + 32) % step) - step / 2) < wpx / 2)
            my = (np.abs(((ys + 32) % step) - step / 2) < wpx / 2)
            m = (mx[None, :] | my[:, None])
            img = np.where(m[..., None], img * (1 - a) + line * a, img)
    else:   # walnut planks running away from the viewer
        xs = np.arange(ww) + wx0
        plank = (xs // 260).astype(int)
        tone = (rng.uniform(0.85, 1.12, plank.max() - plank.min() + 2))[plank - plank.min()]
        g = rng.normal(0, 1, (wh // 24, ww)).astype(np.float32)
        g = np.asarray(Image.fromarray(((g * 0.12 + 0.5) * 255).clip(0, 255).astype(np.uint8)).resize((ww, wh), Image.BICUBIC), np.float32) / 255 - 0.5
        fine = np.sin(xs[None, :] * 0.35 + g * 9.0) * 0.5 + 0.5
        img = base[None, None, :] * (tone[None, :, None] * (0.9 + 0.2 * fine[..., None]))
        gap = ((xs % 260) < 4)[None, :, None]
        img = np.where(gap, img * 0.45, img)
    tex = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8), "RGB")
    co = _warp_coeffs(H_S2W, 0, 0, 0)
    # shift: texture (0,0) is world (wx0, wy0)
    G = np.array(list(co) + [1.0]).reshape(3, 3)
    G = np.array([[1, 0, -wx0], [0, 1, -wy0], [0, 0, 1.0]]) @ G
    G = G / G[2, 2]
    scr = tex.transform((W, H), Image.PERSPECTIVE, tuple(G.flatten()[:8]), Image.BILINEAR)
    a = np.asarray(scr, np.float32) / 255
    # vignette and a soft light from the top left
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.hypot((xx - W * 0.45) / W, (yy - H * 0.42) / H)
    a = a * (1.15 - 0.75 * r[..., None] ** 1.6)
    # the board's shadow on the table
    sh = Image.new("L", (W, H), 0)
    from PIL import ImageDraw
    d = ImageDraw.Draw(sh)
    q = [(x + 22, y + 34) for x, y in QUAD]
    q[2] = (q[2][0], q[2][1] + THICK)
    q[3] = (q[3][0], q[3][1] + THICK)
    d.polygon(q, fill=190)
    sh = np.asarray(sh.filter(ImageFilter.GaussianBlur(26)), np.float32)[..., None] / 255
    a = a * (1 - 0.62 * sh)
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
def _knife_sprites():
    k = Image.open(KNIFE).convert("RGBA")
    k = k.crop(k.getbbox())
    # squash across the blade: it stands nearly upright, seen from above at an angle
    k = k.resize((int(k.width * 0.6), max(8, int(k.height * 0.6 * 0.68))), Image.LANCZOS)
    a = k.split()[3]
    sh = Image.new("RGBA", k.size, (0, 0, 0, 0))
    sh.putalpha(a.point(lambda v: int(v * 0.5)))
    pad = 40
    shp = Image.new("RGBA", (k.width + 2 * pad, k.height + 2 * pad), (0, 0, 0, 0))
    shp.paste(sh, (pad, pad))
    shp = shp.filter(ImageFilter.GaussianBlur(9))
    return k, shp, pad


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


def make(out, seed, animal=None, theme=None, pace=None, only=None, **_):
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
    knife, kshadow, kpad = _knife_sprites()
    # output box of the warped board
    bx0, by0 = int(min(p[0] for p in QUAD)) - 40, int(min(p[1] for p in QUAD)) - 40
    bx1, by1 = int(max(p[0] for p in QUAD)) + 40, int(max(p[1] for p in QUAD)) + 40
    coeffs = _warp_coeffs(H_S2W, bx0, by0, M)
    sharp = photo.copy().convert("RGBA")
    sharp_m = Image.new("RGBA", (TS + 2 * M, TS + 2 * M), (0, 0, 0, 0))
    sharp_m.paste(sharp, (M, M))
    sharp_w = sharp_m.transform((bx1 - bx0, by1 - by0), Image.PERSPECTIVE, coeffs, Image.BICUBIC)

    v = Video(out, wav, FPS)
    ctx = v.ctx
    buf = np.ndarray((H, W, 4), np.uint8, v.surf.get_data())
    lo, hi = (int(x) for x in only.split(",")) if only else (0, nfr)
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
        # seams opening on recent slow cuts
        sx, sy = [], []
        for j in range(max(0, ci - 3), ci):
            tc, ax, b, k, d = tl[j]
            tau = t - tc
            amp = 9.0 * min(1.0, d / 0.3)
            if amp < 1.0 or tau > 0.6:
                continue
            a = amp * (tau / 0.05 if tau < 0.05 else math.exp(-(tau - 0.05) / 0.16))
            (sx if ax == 0 else sy).append((b * CELL, a))
        tex, C = board.render(X, Y, sx, sy)
        frame = Image.fromarray(bg, "RGB")
        # front face of the board: the bottom row's cubes, darker
        bl, br = QUAD[3], QUAD[2]
        strip = np.clip(C[-1][np.clip(np.searchsorted(np.asarray(X) * CELL, np.arange(TS) + 0.5, side="right") - 1, 0, len(X) - 2)], 0, 1)
        fw = int(br[0] - bl[0])
        sidx = np.clip((np.arange(fw) / fw * TS).astype(int), 0, TS - 1)
        face = strip[sidx][None, :, :] * np.linspace(0.5, 0.3, THICK)[:, None, None]
        frame.paste(Image.fromarray((face * 255).astype(np.uint8), "RGB"), (int(bl[0]), int(bl[1])))
        warped = tex.transform((bx1 - bx0, by1 - by0), Image.PERSPECTIVE, coeffs, Image.BILINEAR)
        rv = min(1.0, max(0.0, (t - t_last - HOLD) / 0.6))
        if rv > 0:
            warped = Image.blend(warped, sharp_w, rv)
        frame.paste(warped, (bx0, by0), warped)
        # knife: pressed on the latest cut, lifted and moving towards the next one
        if t < t_last + HOLD * 0.5:
            j = min(ci, len(tl) - 1)
            tc, ax, b, k, d = tl[j]
            tp, pax, pb = (tl[j - 1][0], tl[j - 1][1], tl[j - 1][2]) if j > 0 else (0.0, 0, N // 2)
            if ci >= len(tl):
                u, lift = 1.0, min(1.0, (t - t_last) / 0.25)
                ax, b = tl[-1][1], tl[-1][2]
                pax, pb = ax, b
            else:
                u = min(1.0, max(0.0, (t - tp) / max(tc - tp, 1e-3)))
                lift = math.sin(math.pi * u) * min(1.0, d / 0.3)
            m = min(1.0, max(0.0, (u - 0.1) / 0.65))
            m = m * m * (3 - 2 * m)
            def line(axis, bb):
                p = bb * CELL
                if axis == 0:
                    a0, a1 = _proj(H_W2S, p, TS + 40), _proj(H_W2S, p, -90)      # handle at the bottom
                else:
                    a0, a1 = _proj(H_W2S, TS + 40, p), _proj(H_W2S, -90, p)      # handle on the right
                return np.array(a0), np.array(a1)
            p0a, p1a = line(pax, pb)
            p0b, p1b = line(ax, b)
            if pax != ax and d < 0.15:
                m = 1.0
            p0 = p0a + (p0b - p0a) * m
            p1 = p1a + (p1b - p1a) * m
            ang = math.degrees(math.atan2(-(p1[1] - p0[1]), p1[0] - p0[0]))
            # sprite: handle at its left, tip at its right; the board part (heel -> tip) spans p0 -> p1
            blade0 = 0.37                                    # heel of the blade along the sprite (fraction)
            L = float(np.hypot(*(p1 - p0)))
            s = L / ((1 - blade0) * knife.width)
            kw, kh = max(2, int(knife.width * s)), max(2, int(knife.height * s * 1.0))
            ks = knife.resize((kw, kh), Image.BILINEAR)
            ss = kshadow.resize((int(kshadow.width * s), int(kshadow.height * s)), Image.BILINEAR)
            # place: the sprite's point at (blade0 * kw, kh / 2) goes on p0, rotated by ang
            def place(img, anchor, off, pad=0):
                r = img.rotate(ang, resample=Image.BICUBIC, expand=True)
                cxs, cys = img.width / 2, img.height / 2
                ax_, ay_ = anchor[0] - cxs, anchor[1] - cys
                ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
                rx, ry = ax_ * ca + ay_ * sa, -ax_ * sa + ay_ * ca
                x = p0[0] + off[0] - (r.width / 2 + rx)
                y = p0[1] + off[1] - (r.height / 2 + ry)
                frame.paste(r, (int(round(x)), int(round(y))), r)
            lift_px = 26 * lift
            place(ss, (blade0 * kw + kpad * s, kh / 2 + kpad * s), (8 + 1.2 * lift_px, 12 + 1.6 * lift_px))
            place(ks, (blade0 * kw, kh / 2), (-0.5 * lift_px, -1.0 * lift_px))
        arr = np.asarray(frame)
        buf[..., 0] = arr[..., 2]
        buf[..., 1] = arr[..., 1]
        buf[..., 2] = arr[..., 0]
        buf[..., 3] = 255
        v.surf.mark_dirty()
        # text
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
                   "obs": a["obs"], "reveal_at": round(t_last + HOLD, 2)},
        "title": TITLES[seed % len(TITLES)],
        "description_extra": ("Every knife cut adds a row or a column of pixels: from 1 pixel to 16,384. "
                              "At which cut did you get the animal? Comment your number! "
                              f"Photo: iNaturalist observation {a['obs']} (CC0)."),
        "tags": ["guess the animal", "pixel", "knife", "satisfying", "puzzle", "quiz", "guess"],
        "hashtags": "#shorts #guesstheanimal #satisfying",
    }
