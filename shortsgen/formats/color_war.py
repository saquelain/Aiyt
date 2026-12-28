"""Satisfying physics: a colour territory battle. The board starts split into 4 coloured
quarters, each with its own ball. A ball moves freely over its own colour; when it touches a
tile of another colour it flips that tile to its own colour and bounces off. Live share bars,
a countdown, and a speed-up for the final seconds; the biggest territory wins.
Hook: "pick a colour" (comments). Every flip plays a soft mallet note (each colour its own
voice in one pentatonic scale), with reverb. Rendered at 60 fps."""
import math
import random

import cairo
import numpy as np

from .. import sound
from . import _look as L
from ..canvas import Video, W, H, text, pop_scale, ease

FPS, SUB = 60, 4
FONT = "Inter Display"
N = 22                       # tiles per side (board ends at x=980: clear of YouTube's right-edge buttons)
TILE = 40
GX, GY = (W - N * TILE) / 2, 480
COLS = [("RED", (0.98, 0.29, 0.36)), ("BLUE", (0.24, 0.56, 0.98)),
        ("GREEN", (0.2, 0.83, 0.5)), ("YELLOW", (1.0, 0.79, 0.18))]

TITLES = [
    "Pick a colour 👇 which one takes over the board?",
    "4 colours, 30 seconds. Which one wins? Pick yours 👇",
    "Which colour conquers the most? Pick before it starts 👇",
]


def _dark(c, k=0.55):
    return tuple(x * k for x in c)


def _simulate(seed, secs, speed, boost_at, boost, per=3):
    rng = random.Random(seed)
    grid = np.zeros((N, N), np.int8)
    h = N // 2
    grid[:h, :h], grid[:h, h:], grid[h:, :h], grid[h:, h:] = 0, 1, 2, 3     # row-major: [row, col]
    r = 13.0
    balls = []
    for k, (row0, col0) in enumerate([(0, 0), (0, h), (h, 0), (h, h)]):
        for _ in range(per):
            x = GX + (col0 + rng.uniform(2, h - 2)) * TILE
            y = GY + (row0 + rng.uniform(2, h - 2)) * TILE
            a = rng.uniform(0, 2 * math.pi)
            a += 0.35 if abs(math.cos(a)) > 0.97 or abs(math.sin(a)) > 0.97 else 0   # avoid axis-aligned paths
            balls.append([x, y, math.cos(a), math.sin(a), k])
    frames, flips = [], []
    dt = 1 / (FPS * SUB)
    t = 0.0
    dirs = [(math.cos(i * math.pi / 4), math.sin(i * math.pi / 4)) for i in range(8)]
    for fi in range(int(secs * FPS)):
        sp = speed * (boost if t >= boost_at else 1.0)
        for _ in range(SUB):
            for b in balls:
                k = b[4]
                b[0] += b[2] * sp * dt
                b[1] += b[3] * sp * dt
                # arena walls
                if b[0] - r < GX:
                    b[0], b[2] = GX + r, abs(b[2])
                if b[0] + r > GX + N * TILE:
                    b[0], b[2] = GX + N * TILE - r, -abs(b[2])
                if b[1] - r < GY:
                    b[1], b[3] = GY + r, abs(b[3])
                if b[1] + r > GY + N * TILE:
                    b[1], b[3] = GY + N * TILE - r, -abs(b[3])
                # tiles of another colour: flip one and bounce off it
                for dx, dy in dirs:
                    if dx * b[2] + dy * b[3] <= 0:            # only the leading half of the ball
                        continue
                    px, py = b[0] + dx * r, b[1] + dy * r
                    c, rw = int((px - GX) // TILE), int((py - GY) // TILE)
                    if 0 <= c < N and 0 <= rw < N and grid[rw, c] != k:
                        grid[rw, c] = k
                        flips.append((t, k, rw, c))
                        cx, cy = GX + (c + 0.5) * TILE, GY + (rw + 0.5) * TILE
                        if abs(b[0] - cx) > abs(b[1] - cy):
                            b[2] = -b[2]
                        else:
                            b[3] = -b[3]
                        break
            t += dt
        frames.append(([(b[0], b[1], b[4]) for b in balls], grid.copy()))
    return frames, flips


def make(out, seed=1, **opts):
    rng = random.Random(seed * 104729 + 11)
    secs = float(opts.get("secs", 30))
    speed = float(opts.get("speed", 720))
    per = int(opts.get("per", 3))
    boost_at = secs - 10
    # a "which one wins?" video needs a visible winner: on a (near) tie take the next sub-seed
    for i in range(12):
        sub = seed + 100000 * i
        frames, flips = _simulate(sub, secs, speed, boost_at, 1.4, per)
        top = sorted(int((frames[-1][1] == k).sum()) for k in range(4))
        if top[-1] - top[-2] >= 5:
            break
    tail = 2.6
    dur = secs + tail
    final = frames[-1][1]
    share = [int((final == k).sum()) for k in range(4)]
    order = sorted(range(4), key=lambda k: (-share[k], k))
    tie = share[order[0]] == share[order[1]]

    # --- sound: every flip is a mallet note; each colour walks its own path through one pentatonic scale
    penta = [0, 2, 4, 7, 9]
    root = 196.0 * 2 ** (rng.randrange(0, 6) / 12)
    scale = [root * 2 ** (o + penta[j] / 12) for o in range(4) for j in range(5)]
    base = [5, 8, 10, 12]
    step = [0, 0, 0, 0]
    pattern = [0, 2, 1, 3, 2, 4, 3, 1]
    mix = sound.Mix(dur + 0.5)
    last = -1.0
    for t, k, _, _ in flips:
        if t - last < 0.04:
            continue
        last = t
        f = scale[min(len(scale) - 1, base[k] + pattern[step[k] % 8])]
        step[k] += 1
        mix.add(t, sound.mallet(f, 0.45, 0.2))
    mix.add(boost_at, sound.whoosh(0.5, 0.25, seed=seed))
    for j, iv in enumerate((0, 4, 7, 12)):
        mix.add(secs + 0.05 + j * 0.09, sound.bell(scale[10] * 2 ** (iv / 12), 2.6, 0.35))
    mix.buf = sound.reverb(mix.buf, 1.6, 0.25)
    wav = out[:-4] + ".wav"
    mix.write(wav)

    # flip times per tile, for the pop animation
    flip_at = {}
    fl_idx = 0

    bg = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    c = cairo.Context(bg)
    gr = cairo.LinearGradient(0, 0, 0, H)
    gr.add_color_stop_rgb(0, 0.06, 0.06, 0.1)
    gr.add_color_stop_rgb(1, 0.02, 0.02, 0.04)
    c.set_source(gr)
    c.paint()
    bg.flush()
    px = np.ndarray((H, W, 4), np.uint8, bg.get_data())
    noise = np.random.default_rng(seed).integers(-1, 2, (H, W, 1))
    px[..., :3] = np.clip(px[..., :3].astype(np.int16) + noise, 0, 255).astype(np.uint8)
    bg.mark_dirty()

    v = Video(out, wav, FPS)
    ctx = v.ctx
    trails = [[] for _ in range(4 * per)]
    total = N * N
    for fi in range(int(dur * FPS)):
        t = fi / FPS
        pos, grid = frames[min(fi, len(frames) - 1)]
        done = t >= secs
        while fl_idx < len(flips) and flips[fl_idx][0] <= t:
            _, k, rw, cc = flips[fl_idx]
            flip_at[(rw, cc)] = flips[fl_idx][0]
            fl_idx += 1
        ctx.set_source_surface(bg)
        ctx.paint()

        # board: rounded tiles with a 3px gutter; a freshly flipped tile pops (white flash, overshoot)
        ctx.save()
        ctx.rectangle(GX - 6, GY - 6, N * TILE + 12, N * TILE + 12)
        ctx.set_source_rgb(0.1, 0.1, 0.15)
        ctx.fill()
        for k in range(4):
            col = COLS[k][1]
            ctx.set_source_rgb(*_dark(col, 0.82))
            rows, cols = np.nonzero(grid == k)
            for rw, cc in zip(rows, cols):
                age = t - flip_at.get((rw, cc), -9)
                if age < 0.35:
                    continue
                x, y = GX + cc * TILE + 1.5, GY + rw * TILE + 1.5
                ctx.rectangle(x, y, TILE - 3, TILE - 3)
            ctx.fill()
        for (rw, cc), t0 in flip_at.items():
            age = t - t0
            if age >= 0.35:
                continue
            k = grid[rw, cc]
            col = COLS[k][1]
            s = 1 + 0.25 * math.sin(math.pi * min(1, age / 0.35))
            w = (TILE - 3) * s
            x = GX + (cc + 0.5) * TILE - w / 2
            y = GY + (rw + 0.5) * TILE - w / 2
            mixw = max(0, 1 - age / 0.2)
            ctx.set_source_rgb(*[a + (1 - a) * mixw for a in col])
            ctx.rectangle(x, y, w, w)
            ctx.fill()
        ctx.restore()

        # balls: white core, colour ring, glow and trail (a ball always sits on its own colour)
        for bi, (x, y, k) in enumerate(pos):
            col = COLS[k][1]
            tr = trails[bi]
            tr.append((x, y))
            if len(tr) > 12:
                tr.pop(0)
            for j in range(1, len(tr)):
                f = j / len(tr)
                ctx.new_path()
                ctx.move_to(*tr[j - 1])
                ctx.line_to(*tr[j])
                ctx.set_line_width(22 * f)
                ctx.set_line_cap(cairo.LINE_CAP_ROUND)
                ctx.set_source_rgba(1, 1, 1, 0.22 * f)
                ctx.stroke()
            halo = cairo.RadialGradient(x, y, 8, x, y, 44)
            halo.add_color_stop_rgba(0, 1, 1, 1, 0.45)
            halo.add_color_stop_rgba(1, 1, 1, 1, 0)
            ctx.set_source(halo)
            ctx.arc(x, y, 44, 0, 2 * math.pi)
            ctx.fill()
            ctx.new_path()
            ctx.arc(x, y, 15, 0, 2 * math.pi)
            ctx.set_source_rgb(*_dark(col, 0.45))
            ctx.fill()
            ctx.new_path()
            ctx.arc(x, y, 11, 0, 2 * math.pi)
            ctx.set_source_rgb(1, 1, 1)
            ctx.fill()

        # HUD: title, stacked share bar, percentages, countdown
        cnt = [int((grid == k).sum()) for k in range(4)]
        # 12-28 look: one caption line, plain numbers under it (no share bar), like the big channels
        if not done:
            if t >= boost_at:
                L.caption(ctx, [("Speed up! ", (1, 0.55, 0.35)), (f"{max(0.0, secs - t):.1f}s left", L.WHITE)])
            else:
                L.caption(ctx, [("Pick a colour. ", L.GOLD), ("Biggest area wins.", L.WHITE)])
        else:
            name, col = COLS[order[0]]
            if tie:
                L.caption(ctx, [("It's a tie!", L.WHITE)])
            else:
                L.caption(ctx, [(f"{name.capitalize()} ", col), ("wins!", L.WHITE)])
        for k in range(4):
            name, col = COLS[k]
            cx = W / 2 + (k - 1.5) * 240
            ctx.new_path()
            ctx.arc(cx - 62, 372, 17, 0, 2 * math.pi)
            ctx.set_source_rgb(*col)
            ctx.fill()
            text(ctx, f"{100 * cnt[k] / total:.0f}%", cx - 34, 392, 58, font=FONT, col=(1, 1, 1), align="left")

        if done:
            # dim the board and show the final ranking on it
            a = ease((t - secs) / 0.3) * 0.72
            ctx.rectangle(GX - 6, GY - 6, N * TILE + 12, N * TILE + 12)
            ctx.set_source_rgba(0.02, 0.02, 0.05, a)
            ctx.fill()
            for row, k in enumerate(order):
                kk = pop_scale(t - secs - 0.2 - 0.12 * row, 0.3)
                if kk <= 0:
                    continue
                name, col = COLS[k]
                ctx.save()
                ctx.translate(W / 2, 790 + row * 100)
                ctx.scale(kk, kk)
                ctx.new_path()
                ctx.arc(-200, -20, 20, 0, 2 * math.pi)
                ctx.set_source_rgb(*col)
                ctx.fill()
                text(ctx, f"{row + 1}.", -290, 0, 52, font=FONT, col=(0.75, 0.75, 0.85), align="left")
                text(ctx, name, -165, 0, 52, font=FONT, col=col, align="left")
                text(ctx, f"{100 * share[k] / total:.1f}%", 120, 0, 52, font=FONT, col=(1, 1, 1), align="left")
                ctx.restore()
            kk = pop_scale(t - secs - 0.75, 0.3)
            if kk > 0:
                ctx.save()
                ctx.translate(W / 2, 1270)
                ctx.scale(kk, kk)
                text(ctx, "did your colour win?", 0, 0, 56, font=FONT)
                ctx.restore()
                text(ctx, "comment below · follow for more", W / 2, 1330, 34, font=FONT, bold=False,
                     col=(0.72, 0.72, 0.82))
        v.emit()
    v.close()
    return {
        "length_s": round(dur, 2),
        "params": {"sub": sub, "secs": secs, "speed": speed, "per": per, "share": share, "flips": len(flips)},
        "title": rng.choice(TITLES),
        "tags": ["satisfying", "oddly satisfying", "satisfying video", "simulation", "color battle",
                 "territory", "pick a color", "physics", "asmr", "relaxing"],
        "hashtags": "#shorts #satisfying #oddlysatisfying #simulation #colorbattle",
    }
