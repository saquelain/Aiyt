"""Colour Battle, mode "cannon" (Turret War, sunset theme): a 20x20 board starts split into four
quarters, with a turret in each outer corner. Each turret sweeps its barrel and fires; a shell
flies over its own colour and flips the first enemy tile it reaches. A turret whose corner tile
is taken is knocked out. Most tiles after 30 s (or the last turret standing) wins; the last 10 s
fire faster."""
import math
import random

import cairo
import numpy as np

from .. import sound
from ..canvas import Video, W, H, rrect, text
from . import _battle as B

FPS, SUB = 60, 3
N, T = 20, 44
GX, GY = (W - N * T) / 2, 480
SHELL_V = 1150
BOUNCES = 2
POWER = 1.4                      # fire rate grows with territory: (tiles/100) ** POWER

SUNSET = {"bg": ((0.17, 0.07, 0.22), (0.5, 0.17, 0.25)), "ink": (1, 1, 1), "sub": (1.0, 0.84, 0.78),
          "panel": (0.12, 0.05, 0.15), "dim": (0.12, 0.04, 0.14),
          "cols": [("CRIMSON", (1.0, 0.28, 0.36)), ("GOLD", (1.0, 0.78, 0.22)),
                   ("AQUA", (0.22, 0.86, 0.86)), ("VIOLET", (0.64, 0.46, 1.0))]}

TITLES = [
    "Turret war: 4 colours, one board. Pick your cannon 👇",
    "Which turret takes the board? Pick before it starts 👇",
]

# corner tile and inward base angle for each turret (screen coords, y down)
CORNERS = [((0, 0), math.pi / 4), ((N - 1, 0), 3 * math.pi / 4),
           ((0, N - 1), -math.pi / 4), ((N - 1, N - 1), -3 * math.pi / 4)]


CORE_N = 2
CORE = [{(cx + dx * (1 if cx == 0 else -1), cy + dy * (1 if cy == 0 else -1))
         for dx in range(CORE_N) for dy in range(CORE_N)} for (cx, cy), _ in CORNERS]


def _centre(ix, iy):
    return GX + (ix + 0.5) * T, GY + (iy + 0.5) * T


def _simulate(seed, secs, boost_at):
    rng = random.Random(seed)
    own = np.zeros((N, N), np.int8)
    h = N // 2
    own[:h, :h], own[h:, :h], own[:h, h:], own[h:, h:] = 0, 1, 2, 3   # [ix, iy]
    sweep = [(rng.uniform(0.3, 0.5), rng.uniform(0, 2 * math.pi), rng.uniform(0.62, 0.72)) for _ in range(4)]
    rate = [rng.uniform(5.2, 6.2) for _ in range(4)]
    alive = [True] * 4
    next_shot = [rng.uniform(0, 0.2) for _ in range(4)]
    shells = []                                  # [x, y, vx, vy, k]
    frames, flips, shots, kos = [], [], [], []
    dt = 1 / (FPS * SUB)
    t = 0.0
    for _ in range(int(secs * FPS)):
        for _ in range(SUB):
            boost = 1.7 if t >= boost_at else 1.0
            cnt = np.bincount(own.ravel(), minlength=4)
            for k in range(4):
                if not alive[k]:
                    continue
                if t >= next_shot[k]:
                    (cx, cy), base = CORNERS[k]
                    f, ph, amp = sweep[k]
                    a = base + amp * math.pi / 2 * math.sin(2 * math.pi * f * t * boost ** 0.5 + ph)
                    x, y = _centre(cx, cy)
                    shells.append([x + math.cos(a) * 30, y + math.sin(a) * 30,
                                   math.cos(a) * SHELL_V, math.sin(a) * SHELL_V, k, 0])
                    shots.append((t, k))
                    next_shot[k] = t + 1 / (rate[k] * boost * max(0.15, cnt[k] / 100) ** POWER)
            keep = []
            for s in shells:
                s[0] += s[2] * dt
                s[1] += s[3] * dt
                if not (GX < s[0] < GX + N * T):        # shells ricochet off the rim (max BOUNCES)
                    s[0] = min(max(s[0], GX + 1), GX + N * T - 1)
                    s[2] = -s[2]
                    s[5] += 1
                if not (GY < s[1] < GY + N * T):
                    s[1] = min(max(s[1], GY + 1), GY + N * T - 1)
                    s[3] = -s[3]
                    s[5] += 1
                if s[5] > BOUNCES:
                    continue
                ix, iy = int((s[0] - GX) // T), int((s[1] - GY) // T)
                o = own[ix, iy]
                if o != s[4]:
                    own[ix, iy] = s[4]
                    flips.append((t, s[4], ix, iy, int(o)))
                    for q in range(4):
                        if alive[q] and q != s[4] and (ix, iy) in CORE[q]:
                            alive[q] = False
                            kos.append((t, q, s[4]))
                    continue
                keep.append(s)
            shells = [s for s in keep if alive[s[4]]]
            t += dt
        aims = []
        for k in range(4):
            (cx, cy), base = CORNERS[k]
            f, ph, amp = sweep[k]
            boost = 1.7 if t >= boost_at else 1.0
            aims.append(base + amp * math.pi / 2 * math.sin(2 * math.pi * f * t * boost ** 0.5 + ph))
        frames.append((own.copy(), [tuple(s) for s in shells], aims, list(alive)))
        if sum(alive) == 1:
            break
    return frames, flips, shots, kos


def make(out, seed=1, **opts):
    rng = random.Random(seed * 7919 + 11)
    theme = B.THEMES.get(opts.get("theme"), SUNSET) if opts.get("theme") else SUNSET
    perm = rng.sample(range(4), 4)               # which colour sits in which corner changes per video
    cols = [theme["cols"][p] for p in perm]
    secs = float(opts.get("secs", 30))
    boost_at = secs - 10
    # pick the sub-seed with a knock-out or two and a close finish
    best = None
    for j in range(10):
        sub = seed * 100 + j
        fr, fl, sh, ko = _simulate(sub, secs, boost_at)
        fin = fr[-1][0]
        sc = sorted((int((fin == k).sum()) for k in range(4)), reverse=True)
        score = abs(len(ko) - 1.5) * 2 + (sc[0] - sc[1]) / 40
        if best is None or score < best[0]:
            best = (score, sub, fr, fl, sh, ko)
    _, sub, frames, flips, shots, kos = best
    end = len(frames) / FPS
    dur = end + 2.6
    final, alive_end = frames[-1][0], frames[-1][3]
    score = [int((final == k).sum()) for k in range(4)]
    ko_t = {q: kt for kt, q, _ in kos}
    order = sorted(range(4), key=lambda k: (-alive_end[k], -score[k], -ko_t.get(k, 0), k))

    penta = [0, 2, 4, 7, 9]
    root = 174.6 * 2 ** (rng.randrange(0, 7) / 12)
    scale = [root * 2 ** (o + penta[j] / 12) for o in range(4) for j in range(5)]
    base, pat, step = [5, 7, 9, 11], [0, 2, 4, 1, 3, 2, 4, 0], [0] * 4
    mix = sound.Mix(dur + 0.5)
    last = -1.0
    for t, k, _, _, _ in flips:
        if t - last < 0.05:
            continue
        last = t
        mix.add(t, sound.mallet(scale[base[k] + pat[step[k] % 8]], 0.35, 0.12))
        step[k] += 1
    lastshot = -1.0
    for t, k in shots:
        if t - lastshot >= 0.09:
            mix.add(t, sound.tick(0.05))
            lastshot = t
    for t, q, _ in kos:
        mix.add(t, sound.shatter(0.5, seed=q + seed))
        mix.add(t, sound.bell(scale[2], 2.4, 0.4))
    mix.add(boost_at, sound.whoosh(0.5, 0.25, seed=seed))
    for j, iv in enumerate((0, 4, 7, 12)):
        mix.add(end + 0.05 + j * 0.09, sound.bell(scale[10] * 2 ** (iv / 12), 2.6, 0.35))
    mix.buf = sound.reverb(mix.buf, 1.5, 0.22)
    wav = out[:-4] + ".wav"
    mix.write(wav)

    bg = B.background(theme, seed)
    v = Video(out, wav, FPS)
    ctx = v.ctx
    flip_at = np.full((N, N), -9.0)
    fi_ = 0
    trail = {}
    board_rect = (GX - 14, GY - 14, N * T + 28, N * T + 28)
    for fi in range(int(dur * FPS)):
        t = fi / FPS
        own, shells, aims, alive = frames[min(fi, len(frames) - 1)]
        done = fi >= len(frames)
        while fi_ < len(flips) and flips[fi_][0] <= t:
            flip_at[flips[fi_][2], flips[fi_][3]] = flips[fi_][0]
            fi_ += 1
        ctx.set_source_surface(bg)
        ctx.paint()
        rrect(ctx, *board_rect, 22)
        ctx.set_source_rgb(*theme["panel"])
        ctx.fill()
        # tiles: settled ones grouped per colour, fresh ones squash-flip and flash
        for k in range(4):
            col = cols[k][1]
            fresh = []
            for ix, iy in zip(*np.nonzero(own == k)):
                age = t - flip_at[ix, iy]
                x, y = GX + ix * T, GY + iy * T
                if age < 0.25:
                    fresh.append((x, y, age))
                    continue
                ctx.rectangle(x + 2, y + 2, T - 4, T - 4)
            ctx.set_source_rgb(*[c * 0.93 for c in col])
            ctx.fill()
            for x, y, age in fresh:
                sc = 1 + 0.3 * math.sin(math.pi * min(1, age / 0.25))
                w = (T - 4) * sc
                ctx.rectangle(x + T / 2 - w / 2, y + T / 2 - w / 2, w, w)
                wht = max(0, 1 - age / 0.2)
                ctx.set_source_rgb(*[c + (1 - c) * wht for c in col])
                ctx.fill()
        # subtle checker sheen
        for ix in range(N):
            for iy in range(ix % 2, N, 2):
                ctx.rectangle(GX + ix * T + 2, GY + iy * T + 2, T - 4, T - 4)
        ctx.set_source_rgba(1, 1, 1, 0.06)
        ctx.fill()
        # shells with short trails, kept inside the board
        ctx.save()
        rrect(ctx, *board_rect, 22)
        ctx.clip()
        for x, y, vx, vy, k, _ in shells:
            col = cols[k][1]
            ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            ctx.new_path()
            ctx.move_to(x - vx * 0.04, y - vy * 0.04)
            ctx.line_to(x, y)
            ctx.set_line_width(10)
            ctx.set_source_rgba(*col, 0.5)
            ctx.stroke()
            ctx.new_path()
            ctx.arc(x, y, 10, 0, 2 * math.pi)
            ctx.set_source_rgb(0.12, 0.08, 0.14)
            ctx.fill()
            ctx.new_path()
            ctx.arc(x, y, 7, 0, 2 * math.pi)
            ctx.set_source_rgb(*col)
            ctx.fill()
        ctx.restore()
        # turrets
        for k in range(4):
            (cx, cy), _ = CORNERS[k]
            x, y = _centre(cx, cy)
            col = cols[k][1]
            ko = next((kt for kt, q, _ in kos if q == k), None)
            if ko is not None and t >= ko:
                age = t - ko
                if age < 0.6:                          # burst ring
                    e = B.ease(age / 0.6)
                    ctx.new_path()
                    ctx.arc(x, y, 36 + 140 * e, 0, 2 * math.pi)
                    ctx.set_line_width(10 * (1 - e) + 1)
                    ctx.set_source_rgba(1, 1, 1, 0.9 * (1 - e))
                    ctx.stroke()
                ctx.new_path()
                ctx.arc(x, y, 34, 0, 2 * math.pi)
                ctx.set_source_rgb(0.1, 0.05, 0.1)
                ctx.fill_preserve()
                ctx.set_line_width(4)
                ctx.set_source_rgba(*col, 0.6)
                ctx.stroke()
                ctx.set_line_cap(cairo.LINE_CAP_ROUND)
                for d in (1, -1):
                    ctx.move_to(x - 13, y - 13 * d)
                    ctx.line_to(x + 13, y + 13 * d)
                ctx.set_line_width(6)
                ctx.set_source_rgb(*col)
                ctx.stroke()
                continue
            a = aims[k]
            recoil = 0
            ctx.save()
            ctx.translate(x, y)
            ctx.rotate(a)
            rrect(ctx, 4 - recoil, -11, 62, 22, 7)
            ctx.set_source_rgb(0.12, 0.08, 0.14)
            ctx.fill_preserve()
            ctx.set_line_width(3)
            ctx.set_source_rgb(*col)
            ctx.stroke()
            ctx.restore()
            ctx.new_path()
            ctx.arc(x, y, 38, 0, 2 * math.pi)
            ctx.set_source_rgb(0.12, 0.08, 0.14)
            ctx.fill()
            ctx.new_path()
            ctx.arc(x, y, 31, 0, 2 * math.pi)
            ctx.set_source_rgb(*col)
            ctx.fill()
            ctx.new_path()
            ctx.arc(x - 9, y - 9, 8, 0, 2 * math.pi)
            ctx.set_source_rgba(1, 1, 1, 0.55)
            ctx.fill()

        cnt = [int((own == k).sum()) for k in range(4)]
        # knock-out banner, briefly
        for kt, q, by in kos:
            if 0 <= t - kt < 1.4 and not done:
                kk = B.pop_scale(t - kt, 0.25)
                ctx.save()
                ctx.translate(W / 2, GY + N * T / 2)
                ctx.scale(kk, kk)
                rrect(ctx, -330, -58, 660, 100, 50)
                ctx.set_source_rgba(0.1, 0.03, 0.12, 0.85)
                ctx.fill()
                text(ctx, f"{cols[q][0]} IS OUT!", 0, 20, 62, font=B.FONT, col=cols[q][1])
                ctx.restore()
        if not done:
            hot = t >= boost_at
            B.share_hud(ctx, theme, cols, cnt, "PICK A TURRET",
                        sub=f"{max(0.0, secs - t):4.1f}s" + ("  ·  RAPID FIRE!" if hot else ""),
                        sub_col=(1.0, 0.85, 0.3) if hot else None)
        else:
            B.share_hud(ctx, theme, cols, cnt, "")
            B.winner_title(ctx, theme, cols, order, [score[k] + 1000 * alive_end[k] for k in range(4)])
            ts = t - end
            B.dim(ctx, theme, ts, rect=board_rect, alpha=0.8)
            B.ranking(ctx, theme, cols, order, score, ts, 860,
                      lambda v: f"{v} tiles")
            B.closing(ctx, theme, ts, 1170, "did your turret win?")
        v.emit()
    v.close()
    return {
        "length_s": round(dur, 2),
        "params": {"mode": "cannon", "secs": secs, "sub": sub, "score": score, "knockouts": [cols[q][0] for _, q, _ in kos],
                   "end": round(end, 2)},
        "title": rng.choice(TITLES),
        "tags": ["satisfying", "oddly satisfying", "simulation", "color battle", "turret", "pick a color", "asmr"],
        "hashtags": "#shorts #satisfying #oddlysatisfying #simulation #colorbattle",
    }
