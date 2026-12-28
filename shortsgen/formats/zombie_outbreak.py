"""Zombie Outbreak (preview 12-22, from the rps_battle spin-off ideas): one 🧟 starts in the
middle of 33 people. Everyone moves in straight lines with exact elastic bounces (mirror-angle
walls, equal-mass billiard collisions), the physics the owner chose for rps_battle. A person a
zombie touches turns into a zombie. A live timer runs until nobody is left; the last person gets
a "LAST SURVIVOR" spotlight. Hook: "guess how long until everyone is infected"."""
import math
import random

import cairo
import numpy as np

from .. import sound
from ..canvas import Video, W, H, text, emoji, pop_scale, ease, rrect
from . import _battle as B
from . import _look as L

FPS, SUB = 60, 2
X0, X1, Y0, Y1 = 64, 1016, 410, 1460      # 12-28: the board fills the width, like the big channels
SIZE = 66
HIT = 56
SPEED = 150
BITE = 0.35                              # chance a bite infects; otherwise the person fights it off
PEOPLE = ["🧑", "👩", "👨", "👵", "👴", "🧒", "👧", "👦"]
ZOMBIE = "🧟"
GREEN = (0.45, 0.9, 0.35)
SKIN = (1.0, 0.78, 0.3)

THEME = {"bg": ((0.07, 0.11, 0.09), (0.02, 0.03, 0.03)), "ink": (1, 1, 1), "sub": (0.7, 0.8, 0.72),
         "panel": (0.12, 0.17, 0.14), "dim": (0.03, 0.05, 0.04)}

TITLES = [
    "1 zombie vs 33 people: how long until everyone is infected? Guess 👇",
    "Zombie outbreak 🧟 guess how many seconds until nobody is left 👇",
]


def _simulate(seed, n, limit, bite=BITE):
    rng = np.random.default_rng(seed)
    coin = random.Random(seed * 13 + 5)
    # people on a jittered grid, the zombie in the middle
    cols, rows = 6, 6 if n <= 35 else 7          # 6x6 holds 35 people + the zombie
    gx = np.linspace(X0 + 70, X1 - 70, cols)
    gy = np.linspace(Y0 + 70, Y1 - 70, rows)
    cells = [(x, y) for y in gy for x in gx]
    mid = len(cells) // 2
    zombie_cell = cells.pop(mid)
    rng.shuffle(cells)
    pos = np.array([zombie_cell] + cells[:n], float)
    pos += rng.uniform(-14, 14, pos.shape)
    m = len(pos)
    face = rng.integers(0, len(PEOPLE), m)
    zom = np.zeros(m, bool)
    zom[0] = True
    ang = rng.uniform(0, 2 * np.pi, m)
    vel = np.column_stack([np.cos(ang), np.sin(ang)]) * SPEED
    R = HIT / 2
    frames, bites, blocks = [], [], []
    dt = 1 / (FPS * SUB)
    t = 0.0
    end = None
    while t < limit:
        for _ in range(SUB):
            pos += vel * dt
            for ax, lo, hi in ((0, X0 + R, X1 - R), (1, Y0 + R, Y1 - R)):
                lo_m = pos[:, ax] < lo
                pos[lo_m, ax] = 2 * lo - pos[lo_m, ax]
                vel[lo_m, ax] = np.abs(vel[lo_m, ax])
                hi_m = pos[:, ax] > hi
                pos[hi_m, ax] = 2 * hi - pos[hi_m, ax]
                vel[hi_m, ax] = -np.abs(vel[hi_m, ax])
            D = pos[None, :, :] - pos[:, None, :]
            dist = np.hypot(D[..., 0], D[..., 1])
            ii, jj = np.nonzero(np.triu(dist < HIT, 1))
            for i, j in zip(ii, jj):
                d = max(dist[i, j], 1e-6)
                nx, ny = D[i, j] / d
                rel = (vel[i, 0] - vel[j, 0]) * nx + (vel[i, 1] - vel[j, 1]) * ny
                if rel > 0:
                    vel[i, 0] -= rel * nx; vel[i, 1] -= rel * ny
                    vel[j, 0] += rel * nx; vel[j, 1] += rel * ny
                if rel > 0 and zom[i] != zom[j]:          # one bite per real collision
                    h = j if zom[i] else i
                    if coin.random() < bite:
                        zom[h] = True
                        bites.append((t, int(h)))
                    else:
                        blocks.append((t, int(h)))
                push = (HIT - d) / 2
                pos[i] -= (nx * push, ny * push)
                pos[j] += (nx * push, ny * push)
            t += dt
        frames.append((pos.copy(), zom.copy()))
        if zom.all():
            end = t
            break
    return frames, bites, end, face, blocks


def make(out, seed=1, **opts):
    rng = random.Random(seed * 5297 + 1)
    n = int(opts.get("people", 33))
    target = float(opts.get("target", 24))   # 12-28: winners run 13-24 s
    best = None
    for j in range(96):
        sub = seed * 100 + j
        frames, bites, end, face, blocks = _simulate(sub, n, 50)
        if end is None:
            continue
        # about `target` s, a slow start (suspense) and a last survivor who lasts a while
        t_half = next(t for k, (t, _) in enumerate(bites) if k + 2 >= (n + 1) / 2)
        last = end - bites[-2][0] if len(bites) >= 2 else 0
        score = abs(end - target) - 0.4 * min(last, 6) - 0.1 * min(t_half, 12)
        score += 1.5 * max(0, bites[0][0] - 3)   # a slow start, but the first bite within ~3 s
        score += 3 * max(0, 2 - last)            # keep the LAST SURVIVOR moment
        if best is None or score < best[0]:
            best = (score, sub)
    sub = best[1]
    frames, bites, end, face, blocks = _simulate(sub, n, 50)
    dur = end + 3.0
    bitten = {h: t for t, h in bites}
    fought = {}
    for t, h in blocks:
        fought.setdefault(h, []).append(t)

    # sound: each bite a low mallet climbing a minor pentatonic as the outbreak grows;
    # a heartbeat while 3 or fewer people are left; a dark chord at the end
    minor = [0, 3, 5, 7, 10]
    root = 110.0 * 2 ** (rng.randrange(0, 4) / 12)
    scale = [root * 2 ** (o + minor[k] / 12) for o in range(4) for k in range(5)]
    mix = sound.Mix(dur + 0.5)
    last = -1.0
    for k, (t, _) in enumerate(bites):
        if t - last < 0.04:
            continue
        last = t
        mix.add(t, sound.mallet(scale[min(len(scale) - 1, 2 + k * 14 // max(1, n))], 0.5, 0.32))
        mix.add(t, sound.pop(0.12))
    lastb = -1.0
    for t, _ in blocks:
        if t - lastb >= 0.08:
            mix.add(t, sound.tick(0.18))
            lastb = t
    few = next((t for k, (t, _) in enumerate(bites) if n - (k + 1) <= 3), end)
    hb = few
    while hb < end - 0.2:
        mix.add(hb, sound.tone(55, 0.18, 0.45, decay=18))
        mix.add(hb + 0.16, sound.tone(52, 0.16, 0.3, decay=18))
        hb += 0.62
    for k, iv in enumerate((0, 3, 7, 10)):
        mix.add(end + 0.05 + k * 0.08, sound.bell(scale[5] * 2 ** (iv / 12), 2.8, 0.3))
    mix.buf = sound.reverb(mix.buf, 1.6, 0.25)
    wav = out[:-4] + ".wav"
    mix.write(wav)

    bg = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
    c0 = cairo.Context(bg)
    g = cairo.LinearGradient(0, 0, 0, H)
    g.add_color_stop_rgb(0, 0.1, 0.14, 0.12); g.add_color_stop_rgb(1, 0.05, 0.07, 0.06)
    c0.set_source(g); c0.paint()
    L.board(c0, X0, Y0, X1, Y1, (0.22, 0.29, 0.25))
    v = Video(out, wav, FPS)
    ctx = v.ctx
    arena = (X0 - 18, Y0 - 18, X1 - X0 + 36, Y1 - Y0 + 36)
    for fi in range(int(dur * FPS)):
        t = fi / FPS
        pos, zom = frames[min(fi, len(frames) - 1)]
        done = t >= end
        ctx.set_source_surface(bg)
        ctx.paint()
        humans = int((~zom).sum())
        # patient zero: pulsing ring and label for the first 2.5 s
        if t < 2.5:
            x, y = pos[0]
            pulse = 0.5 + 0.5 * math.sin(t * 8)
            fade = min(1.0, (2.5 - t) / 0.4)
            ctx.new_path()
            ctx.arc(x, y, 44 + 8 * pulse, 0, 2 * math.pi)
            ctx.set_line_width(4)
            ctx.set_source_rgba(*GREEN, 0.9 * fade)
            ctx.stroke()
        # last survivor spotlight
        if humans == 1 and not done:
            i = int(np.nonzero(~zom)[0][0])
            x, y = pos[i]
            pulse = 0.5 + 0.5 * math.sin(t * 9)
            ctx.new_path()
            ctx.arc(x, y, 46 + 8 * pulse, 0, 2 * math.pi)
            ctx.set_source_rgba(*SKIN, 0.18 + 0.12 * pulse)
            ctx.fill()
            ctx.new_path()
            ctx.arc(x, y, 46 + 8 * pulse, 0, 2 * math.pi)
            ctx.set_line_width(4)
            ctx.set_source_rgba(*SKIN, 0.9)
            ctx.stroke()
        for i in np.argsort(pos[:, 1]):
            x, y = pos[i]
            s = SIZE
            bt = bitten.get(int(i))
            if bt is not None and 0 <= t - bt < 0.5:
                age = t - bt
                e = ease(age / 0.5)
                ctx.new_path()
                ctx.arc(x, y, 18 + 50 * e, 0, 2 * math.pi)
                ctx.set_line_width(7 * (1 - e) + 1)
                ctx.set_source_rgba(*GREEN, 0.85 * (1 - e))
                ctx.stroke()
                s = SIZE * (1 + 0.45 * math.sin(math.pi * min(1, age / 0.3)))
            if not zom[i]:
                for ft in fought.get(int(i), ()):
                    age = t - ft
                    if 0 <= age < 0.35:                  # fought off a bite: quick white ring
                        e = ease(age / 0.35)
                        ctx.new_path()
                        ctx.arc(x, y, 26 + 22 * e, 0, 2 * math.pi)
                        ctx.set_line_width(5 * (1 - e) + 1)
                        ctx.set_source_rgba(1, 1, 1, 0.9 * (1 - e))
                        ctx.stroke()
            emoji(ctx, ZOMBIE if zom[i] else PEOPLE[face[i]], x, y, s)

        # one caption line (the drama is said here, never over the board), then counts and the timer
        zc = len(zom) - humans
        if done:
            L.caption(ctx, [("Everyone infected ", GREEN), (f"in {end:.1f}s.", L.WHITE)])
        elif humans == 1:
            L.caption(ctx, [("Only 1 ", L.WHITE), ("survivor left!", SKIN)])
        elif t < 2.5:
            L.caption(ctx, [("1 zombie ", GREEN), (f"vs {len(zom) - 1} people.", L.WHITE)])
        else:
            L.caption(ctx, [("How long ", L.GOLD), ("until all are zombies?", L.WHITE)])
        emoji(ctx, "🧑", 120, 330, 62)
        text(ctx, str(humans), 162, 352, 60, font=L.FONT, col=L.WHITE, align="left")
        emoji(ctx, ZOMBIE, 840, 330, 62)
        text(ctx, str(zc), 882, 352, 60, font=L.FONT, col=L.WHITE, align="left")
        tt = min(t, end)
        text(ctx, f"{tt:.1f}s", W / 2, 354, 66, font=L.FONT, col=L.WHITE if not done else GREEN)
        if done:
            ts = t - end
            L.dim(ctx, X0, Y0, X1, Y1, min(0.72, ease(ts / 0.35) * 0.72))
            L.result(ctx, ts, lambda c, x, y, s: emoji(c, ZOMBIE, x, y, s), f"{end:.1f} SECONDS", "",
                     "how close was your guess?", head_col=GREEN)
        v.emit()
    v.close()
    return {
        "length_s": round(dur, 2),
        "params": {"people": n, "sub": sub, "secs": round(end, 2), "first_bite": round(bites[0][0], 2), "last_alone": round(end - bites[-2][0], 2)},
        "title": rng.choice(TITLES),
        "tags": ["satisfying", "zombie", "simulation", "outbreak", "guess the time", "physics", "asmr"],
        "hashtags": "#shorts #zombie #simulation #satisfying",
    }
