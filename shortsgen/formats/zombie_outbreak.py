"""Zombie Outbreak (preview 12-22, from the rps_battle spin-off ideas): one 🧟 starts in the
middle of 33 people. Everyone moves in straight lines with exact elastic bounces (mirror-angle
walls, equal-mass billiard collisions), the physics the owner chose for rps_battle. A person a
zombie touches turns into a zombie. A live timer runs until nobody is left; the last person gets
a "LAST SURVIVOR" spotlight. Hook: "guess how long until everyone is infected"."""
import math
import random

import numpy as np

from .. import sound
from ..canvas import Video, W, H, text, emoji, pop_scale, ease, rrect
from . import _battle as B

FPS, SUB = 60, 2
X0, X1, Y0, Y1 = 110, 970, 480, 1400
SIZE = 50
HIT = 44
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
    target = float(opts.get("target", 30))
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

    bg = B.background(THEME, seed, radial=(W / 2, 900))
    v = Video(out, wav, FPS)
    ctx = v.ctx
    arena = (X0 - 18, Y0 - 18, X1 - X0 + 36, Y1 - Y0 + 36)
    for fi in range(int(dur * FPS)):
        t = fi / FPS
        pos, zom = frames[min(fi, len(frames) - 1)]
        done = t >= end
        ctx.set_source_surface(bg)
        ctx.paint()
        rrect(ctx, *arena, 36)
        ctx.set_source_rgba(*THEME["panel"], 0.85)
        ctx.fill_preserve()
        ctx.set_source_rgba(*GREEN, 0.25)
        ctx.set_line_width(3)
        ctx.stroke()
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
            # keep the label inside the board (it stuck out left on 12-25), under the ring if near the top
            text(ctx, "PATIENT ZERO", min(max(x, X0 + 125), X1 - 125), y - 62 if y > Y0 + 110 else y + 88, 32, font=B.FONT, col=GREEN)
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
            ctx.save()
            ctx.translate(x, y + SIZE * 0.42)
            ctx.scale(1, 0.3)
            ctx.arc(0, 0, SIZE * 0.42, 0, 2 * math.pi)
            ctx.restore()
            ctx.set_source_rgba(0, 0, 0, 0.3)
            ctx.fill()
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

        # HUD: title, timer, share bar, counts
        if not done:
            text(ctx, "GUESS THE TIME", W / 2, 200, 68, font=B.FONT, col=THEME["ink"])
            text(ctx, "until everyone is infected", W / 2, 248, 36, font=B.FONT, bold=False, col=THEME["sub"])
        else:
            text(ctx, "EVERYONE INFECTED!", W / 2, 215, 70, font=B.FONT, col=GREEN)
        zc = len(zom) - humans
        bx, bw = 60, W - 120
        w = bw * zc / len(zom)
        ctx.rectangle(bx, 285, w, 26)
        ctx.set_source_rgb(*GREEN)
        ctx.fill()
        ctx.rectangle(bx + w, 285, bw - w, 26)
        ctx.set_source_rgb(*SKIN)
        ctx.fill()
        emoji(ctx, "🧑", 150, 375, 58)
        text(ctx, str(humans), 195, 397, 60, font=B.FONT, col=SKIN, align="left")
        emoji(ctx, ZOMBIE, 770, 375, 58)
        text(ctx, str(zc), 815, 397, 60, font=B.FONT, col=GREEN, align="left")
        tt = min(t, end)
        text(ctx, f"{tt:5.1f}s", W / 2, 400, 72, font=B.FONT, col=THEME["ink"] if not done else GREEN)
        if humans == 1 and not done:
            i1 = next(k for k, (bt, _) in enumerate(bites) if len(zom) - (k + 1) - 1 <= 0)
            age = t - bites[i1 - 1][0] if i1 > 0 else 1
            kk = pop_scale(age, 0.25)
            if kk > 0.03:
                ctx.save()
                ctx.translate(W / 2, Y0 + 48)
                ctx.scale(kk, kk)
                rrect(ctx, -240, -38, 480, 76, 38)
                ctx.set_source_rgba(0, 0, 0, 0.7)
                ctx.fill()
                text(ctx, "LAST SURVIVOR!", 0, 16, 44, font=B.FONT, col=SKIN)
                ctx.restore()
        if done:
            ts = t - end
            rrect(ctx, *arena, 36)
            ctx.set_source_rgba(*THEME["dim"], ease(ts / 0.3) * 0.82)
            ctx.fill()
            kk = pop_scale(ts - 0.15, 0.35)
            if kk > 0.03:
                emoji(ctx, ZOMBIE, W / 2, 800, 250 * kk)
                text(ctx, f"in {end:.1f} seconds", W / 2, 1030, 64, font=B.FONT, col=GREEN)
            B.closing(ctx, THEME, ts, 1150, "how close was your guess?")
        v.emit()
    v.close()
    return {
        "length_s": round(dur, 2),
        "params": {"people": n, "sub": sub, "secs": round(end, 2), "first_bite": round(bites[0][0], 2), "last_alone": round(end - bites[-2][0], 2)},
        "title": rng.choice(TITLES),
        "tags": ["satisfying", "zombie", "simulation", "outbreak", "guess the time", "physics", "asmr"],
        "hashtags": "#shorts #zombie #simulation #satisfying",
    }
