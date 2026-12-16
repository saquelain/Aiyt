"""Colour Battle, mode "ink" (Paint Battle, paper theme): a blank board of hexagon cells.
Two ink balls per colour roll around from the corners and paint every cell they pass over;
when balls of two different colours collide, both splash a blob of ink. Most of the board
painted after 30 s wins (the last 10 s speed up)."""
import math
import random

import cairo
import numpy as np

from .. import sound
from ..canvas import Video, W, H
from . import _battle as B

FPS, SUB = 60, 4
X0, X1, Y0, Y1 = 105, 975, 470, 1400
HR = 21.0                                  # hex radius (pointy-top)
HW = math.sqrt(3) * HR                     # hex width
BALL_R = 17

TITLES = [
    "Paint battle: which colour covers the most? Pick one 👇",
    "4 inks, 30 seconds. Which colour paints the most? 👇",
]


def _grid():
    cells = []
    row = 0
    y = Y0 + HR
    while y + HR <= Y1 + 0.5:
        x = X0 + HW / 2 + (HW / 2 if row % 2 else 0)
        while x + HW / 2 <= X1 + 0.5:
            cells.append((x, y))
            x += HW
        y += 1.5 * HR
        row += 1
    return np.array(cells)


CELLS = _grid()


def _cells_near(x, y, rad):
    d = np.hypot(CELLS[:, 0] - x, CELLS[:, 1] - y)
    return np.nonzero(d < rad)[0]


def _simulate(seed, secs, speed, per, boost_at, boost):
    rng = random.Random(seed)
    owner = np.full(len(CELLS), -1, np.int8)
    corners = [(X0 + 90, Y0 + 90), (X1 - 90, Y0 + 90), (X0 + 90, Y1 - 90), (X1 - 90, Y1 - 90)]
    rng.shuffle(corners)
    balls = []
    for k in range(4):
        for j in range(per):
            cx, cy = corners[k]
            a = math.atan2((Y0 + Y1) / 2 - cy, (X0 + X1) / 2 - cx) + rng.uniform(-0.7, 0.7)
            balls.append([cx + rng.uniform(-30, 30), cy + rng.uniform(-30, 30), math.cos(a), math.sin(a), k])
    frames, paints, splats = [], [], []
    dt = 1 / (FPS * SUB)
    t = 0.0
    for _ in range(int(secs * FPS)):
        sp = speed * (boost if t >= boost_at else 1.0)
        for _ in range(SUB):
            for b in balls:
                b[0] += b[2] * sp * dt
                b[1] += b[3] * sp * dt
                for ax, lo, hi in ((0, X0 + BALL_R, X1 - BALL_R), (1, Y0 + BALL_R, Y1 - BALL_R)):
                    if b[ax] < lo:
                        b[ax], b[2 + ax] = lo, abs(b[2 + ax])
                    if b[ax] > hi:
                        b[ax], b[2 + ax] = hi, -abs(b[2 + ax])
                for i in _cells_near(b[0], b[1], HR * 1.05):
                    if owner[i] != b[4]:
                        owner[i] = b[4]
                        paints.append((t, b[4], int(i)))
            for i in range(len(balls)):
                for j in range(i + 1, len(balls)):
                    a, c = balls[i], balls[j]
                    dx, dy = c[0] - a[0], c[1] - a[1]
                    d = math.hypot(dx, dy)
                    if 0 < d < 2 * BALL_R:
                        nx, ny = dx / d, dy / d
                        rel = (a[2] - c[2]) * nx + (a[3] - c[3]) * ny
                        if rel > 0:
                            a[2] -= rel * nx; a[3] -= rel * ny
                            c[2] += rel * nx; c[3] += rel * ny
                            if a[4] != c[4]:                 # different inks: both splash a blob
                                for q in (a, c):
                                    splats.append((t, q[4], q[0], q[1]))
                                    for ci in _cells_near(q[0], q[1], HR * 3.2):
                                        if owner[ci] != q[4]:
                                            owner[ci] = q[4]
                                            paints.append((t, q[4], int(ci)))
                        for q in (a, c):
                            n = math.hypot(q[2], q[3]) or 1
                            q[2] /= n; q[3] /= n
                        push = (2 * BALL_R - d) / 2
                        a[0] -= nx * push; a[1] -= ny * push
                        c[0] += nx * push; c[1] += ny * push
            t += dt
        frames.append(([(b[0], b[1], b[4], b[2], b[3]) for b in balls], owner.copy()))
    return frames, paints, splats


def _hex(ctx, x, y, r):
    ctx.move_to(x, y - r)
    for k in range(1, 6):
        a = -math.pi / 2 + k * math.pi / 3
        ctx.line_to(x + r * math.cos(a), y + r * math.sin(a))
    ctx.close_path()


def make(out, seed=1, **opts):
    rng = random.Random(seed * 6151 + 4)
    theme = B.THEMES[opts.get("theme", "paper")]
    cols = theme["cols"]
    secs = float(opts.get("secs", 30))
    speed = float(opts.get("speed", 430))
    per = int(opts.get("per", 2))
    boost_at = secs - 10
    frames, paints, splats = _simulate(seed, secs, speed, per, boost_at, 1.45)
    dur = secs + 2.6
    final = frames[-1][1]
    score = [int((final == k).sum()) for k in range(4)]
    order = sorted(range(4), key=lambda k: (-score[k], k))
    n = len(CELLS)

    # per-cell tone variation, like watercolour on paper
    tone = np.random.default_rng(seed).uniform(-0.06, 0.06, n)

    penta = [0, 2, 4, 7, 9]
    root = 196.0 * 2 ** (rng.randrange(0, 6) / 12)
    scale = [root * 2 ** (o + penta[j] / 12) for o in range(4) for j in range(5)]
    base, pat, step = [5, 7, 9, 11], [0, 2, 1, 3, 2, 4, 3, 1], [0] * 4
    mix = sound.Mix(dur + 0.5)
    last = -1.0
    for t, k, _ in paints:
        if t - last < 0.06:
            continue
        last = t
        mix.add(t, sound.mallet(scale[base[k] + pat[step[k] % 8]], 0.4, 0.13))
        step[k] += 1
    for t, k, _, _ in splats[::2]:
        mix.add(t, sound.pop(0.3))
        mix.add(t, sound.bell(scale[base[k] + 5], 1.4, 0.22))
    mix.add(boost_at, sound.whoosh(0.5, 0.25, seed=seed))
    for j, iv in enumerate((0, 4, 7, 12)):
        mix.add(secs + 0.05 + j * 0.09, sound.bell(scale[10] * 2 ** (iv / 12), 2.6, 0.35))
    mix.buf = sound.reverb(mix.buf, 1.4, 0.2)
    wav = out[:-4] + ".wav"
    mix.write(wav)

    bg = B.background(theme, seed)
    # blank board, cached: faint hex outlines on a slightly darker sheet
    board = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    c = cairo.Context(board)
    from ..canvas import rrect
    rrect(c, X0 - 16, Y0 - 16, X1 - X0 + 32, Y1 - Y0 + 32, 26)
    c.set_source_rgba(1, 1, 1, 0.55)
    c.fill()
    for (x, y) in CELLS:
        _hex(c, x, y, HR - 1.2)
    c.set_source_rgba(*theme["panel"], 0.9)
    c.set_line_width(1.2)
    c.stroke()

    v = Video(out, wav, FPS)
    ctx = v.ctx
    paint_at = np.full(n, -9.0)
    pi_ = 0
    trails = {}
    for fi in range(int(dur * FPS)):
        t = fi / FPS
        pos, owner = frames[min(fi, len(frames) - 1)]
        done = t >= secs
        while pi_ < len(paints) and paints[pi_][0] <= t:
            paint_at[paints[pi_][2]] = paints[pi_][0]
            pi_ += 1
        ctx.set_source_surface(bg)
        ctx.paint()
        ctx.set_source_surface(board)
        ctx.paint()
        for k in range(4):
            col = np.array(cols[k][1])
            idx = np.nonzero(owner == k)[0]
            fresh = idx[(t - paint_at[idx]) < 0.3]
            settled = idx[(t - paint_at[idx]) >= 0.3]
            for tv in (-0.04, 0.0, 0.04):          # three tones per ink, grouped for speed
                sel = settled[np.abs(tone[settled] - tv) <= 0.02 + 1e-9] if tv else settled[np.abs(tone[settled]) < 0.02]
                if not len(sel):
                    continue
                for i in sel:
                    _hex(ctx, CELLS[i, 0], CELLS[i, 1], HR - 1.4)
                ctx.set_source_rgb(*np.clip(col * (1 + tv), 0, 1))
                ctx.fill()
            for i in fresh:
                age = t - paint_at[i]
                s = 1 + 0.35 * math.sin(math.pi * min(1, age / 0.3))
                _hex(ctx, CELLS[i, 0], CELLS[i, 1], (HR - 1.4) * s)
                ctx.set_source_rgb(*np.clip(col + (1 - col) * max(0, 1 - age / 0.15), 0, 1))
                ctx.fill()
        # splash rings
        for st, k, x, y in splats:
            age = t - st
            if 0 <= age < 0.5:
                e = B.ease(age / 0.5)
                ctx.new_path()
                ctx.arc(x, y, 20 + 80 * e, 0, 2 * math.pi)
                ctx.set_line_width(7 * (1 - e) + 1)
                ctx.set_source_rgba(*cols[k][1], 0.7 * (1 - e))
                ctx.stroke()
        # ink drops: dark rim, ink body, highlight, short drip trail
        for bi, (x, y, k, vx, vy) in enumerate(pos):
            col = cols[k][1]
            tr = trails.setdefault(bi, [])
            tr.append((x, y))
            if len(tr) > 10:
                tr.pop(0)
            ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            for j in range(1, len(tr)):
                f = j / len(tr)
                ctx.new_path()
                ctx.move_to(*tr[j - 1])
                ctx.line_to(*tr[j])
                ctx.set_line_width(BALL_R * 1.6 * f)
                ctx.set_source_rgba(*[a * 0.7 for a in col], 0.35 * f)
                ctx.stroke()
            ctx.new_path()
            ctx.arc(x + 3, y + 5, BALL_R, 0, 2 * math.pi)
            ctx.set_source_rgba(0, 0, 0, 0.18)
            ctx.fill()
            ctx.new_path()
            ctx.arc(x, y, BALL_R + 3, 0, 2 * math.pi)
            ctx.set_source_rgb(1, 1, 1)
            ctx.fill()
            ctx.new_path()
            ctx.arc(x, y, BALL_R, 0, 2 * math.pi)
            ctx.set_source_rgb(*[a * 0.8 for a in col])
            ctx.fill()
            ctx.new_path()
            ctx.arc(x - 5, y - 5, 5, 0, 2 * math.pi)
            ctx.set_source_rgba(1, 1, 1, 0.7)
            ctx.fill()

        cnt = [int((owner == k).sum()) for k in range(4)]
        if not done:
            hot = t >= boost_at
            B.share_hud(ctx, theme, cols, cnt + [], "PICK AN INK",
                        sub=f"{max(0.0, secs - t):4.1f}s" + ("  ·  SPEED UP!" if hot else ""),
                        sub_col=(0.85, 0.35, 0.2) if hot else None)
        else:
            B.share_hud(ctx, theme, cols, cnt, "")
            B.winner_title(ctx, theme, cols, order, score)
            ts = t - secs
            B.dim(ctx, theme, ts, rect=(X0 - 16, Y0 - 16, X1 - X0 + 32, Y1 - Y0 + 32), alpha=0.8)
            B.ranking(ctx, theme, cols, order, [100 * s / n for s in score], ts, 860, lambda v: f"{v:.0f}%")
            B.closing(ctx, theme, ts, 1170, "did your ink win?")
        v.emit()
    v.close()
    return {
        "length_s": round(dur, 2),
        "params": {"mode": "ink", "secs": secs, "speed": speed, "per": per, "score": score, "cells": n},
        "title": rng.choice(TITLES),
        "tags": ["satisfying", "oddly satisfying", "simulation", "paint", "color battle", "pick a color", "asmr"],
        "hashtags": "#shorts #satisfying #oddlysatisfying #simulation #colorbattle",
    }
