"""Mega rings: one ball against thousands of thin rings (12-29, from outside research: "Can it escape
all 1500 / 2000 rings?" Shorts have 0.2-0.9M views on small channels).

The ball bounces in straight lines inside the innermost ring. Neighbouring rings line their gaps up
into corridors; when the ball finds the gap it streaks down the corridor, breaking hundreds of rings,
until the corridor ends and it bounces back. Space flows inwards all the time, so the next ring is
always the same size on screen and the ball never leaves the play area. Glancing contacts with the
corridor's edge reflect the ball sideways; everything else is a mirror reflection at constant speed.
Only the sub-seed is searched (for steady pacing), never the physics.

`n` rings (2027), `target` seconds (25), `ny=0` drops the New Year ending."""
import math
import random

import cairo
import numpy as np

from .. import sound
from . import _look as L
from ..canvas import Video, W, H, hsv, text, pop_scale, ease

FPS, SUB = 60, 8
CX, CY = W / 2, 850
R0, SP = 215.0, 6.0           # innermost ring's resting radius, distance between rings
SPEED, TAU = 950.0, 0.20      # ball speed; how fast space closes in (flight radius = R0 + SPEED*TAU)
RB = 12.0
GAP = 0.72                    # radians
FONT = L.FONT


def _wrap(a):
    return (a + math.pi) % (2 * math.pi) - math.pi


def _corridors(rng, n):
    """Gap angle of every ring: corridors of 60-330 rings, then three lone rings at the end."""
    left, segs = n - 3, []
    while left > 0:
        k = rng.randint(60, 330)
        if left - k < 60:
            k = left
        segs.append(k)
        left -= k
    segs += [1, 1, 1]
    phi, a = [], rng.uniform(0, 2 * math.pi)
    for k in segs:
        a += rng.choice((-1, 1)) * rng.uniform(1.2, 2.7)
        amp, per, ph = rng.uniform(0.15, 0.5), rng.uniform(150, 320), rng.uniform(0, 6.28)
        base = a - amp * math.sin(ph)
        for i in range(k):
            a = base + amp * math.sin(ph + 2 * math.pi * i / per)
            phi.append(a)
    return phi, segs


def simulate(seed, n, limit):
    rng = random.Random(seed)
    phi, segs = _corridors(rng, n)
    w = rng.choice((-1, 1)) * rng.uniform(0.9, 1.4)
    a = rng.uniform(0, 2 * math.pi)
    x, y = 60 * math.cos(a), 60 * math.sin(a)
    a = rng.uniform(0, 2 * math.pi)
    vx, vy = SPEED * math.cos(a), SPEED * math.sin(a)
    b, bs, t, dt = 0, 0.0, 0.0, 1 / (FPS * SUB)
    frames, breaks, hits = [], [], []
    while t < limit and b < n:
        for _ in range(SUB):
            flow = (b - bs) * (1 - math.exp(-dt / TAU))
            bs += flow
            x += vx * dt
            y += vy * dt
            d = math.hypot(x, y) or 1e-6
            k = max(0.0, d - flow * SP * min(1, d / R0)) / d      # the ball is carried by the flow too
            x, y, d = x * k, y * k, d * k
            R = R0 + (b - bs) * SP
            if d + RB >= R:
                nx, ny = x / d, y / d
                off = _wrap(math.atan2(y, x) - phi[b] - w * t)
                room = GAP / 2 - abs(off)
                if room <= 0:                                     # wall: mirror reflection
                    dot = vx * nx + vy * ny
                    if dot > 0:
                        vx -= 2 * dot * nx
                        vy -= 2 * dot * ny
                        hits.append((t, x + nx * RB, y + ny * RB))
                    x, y = nx * (R - RB), ny * (R - RB)
                else:
                    if room * R < RB:                             # touching the gap's edge: glance off it
                        s = 1 if off > 0 else -1
                        tx, ty = -ny * s, nx * s                  # towards the edge
                        dot = vx * tx + vy * ty
                        if dot > 0:
                            vx -= 2 * dot * tx
                            vy -= 2 * dot * ty
                        push = RB - room * R
                        x -= tx * push
                        y -= ty * push
                    if d >= R:
                        breaks.append(t)
                        b += 1
                        if b == n:
                            break
            t += dt
        frames.append((x, y, bs, b))
    return {"phi": phi, "segs": segs, "w": w, "frames": frames, "breaks": breaks, "hits": hits,
            "t": t, "done": b == n, "v": (vx, vy)}


def _score(s, target):
    if not s["done"]:
        return None
    br = [0.0] + s["breaks"]
    waits = sorted((b - a for a, b in zip(br, br[1:])), reverse=True)
    return waits[0] + 0.5 * waits[1] + 0.5 * abs(s["t"] - target) + (2 if s["breaks"][0] > 1.8 else 0)


def make(out, seed=1, **opts):
    n = int(opts.get("n", 2027))
    target = float(opts.get("target", 25))
    ny = int(opts.get("ny", 1))
    best = None
    for j in range(900):
        s = simulate(seed * 1000 + j, n, target + 7)
        sc = _score(s, target)
        if sc is not None and (best is None or sc < best[0]):
            best = (sc, seed * 1000 + j, s)
    if best is None:
        raise SystemExit(f"mega_rings: seed {seed} never escapes in time; try another seed")
    _, sub, S = best
    run, tail = S["t"], 3.0
    dur = run + tail
    rng = random.Random(sub)
    hue0 = rng.random()

    # sound: a soft note per bounce; a rising run of notes while rings break; bells at the end
    penta = [0, 2, 4, 7, 9]
    root = 196.0 * 2 ** (rng.randrange(0, 5) / 12)
    scale = [root * 2 ** (o + p / 12) for o in range(5) for p in penta]
    mix = sound.Mix(dur + 0.5)
    last = -1
    for t, _, _ in S["hits"]:
        if t - last > 0.06:
            mix.add(t, sound.mallet(scale[rng.randrange(0, 5)], 0.5, 0.26))
            last = t
    prev, last, step = -9, -9, 0
    for t in S["breaks"]:
        if t - prev > 0.12:                       # a new corridor opens
            step = 3
            mix.add(t, sound.bell(scale[8], 1.6, 0.24))
            last = -9
        if t - last > 0.062:
            mix.add(t, sound.mallet(scale[min(len(scale) - 1, step)], 0.35, 0.17))
            step, last = step + 1 if step < 21 else 14, t
        prev = t
    for j, iv in enumerate((0, 4, 7, 12, 16)):
        mix.add(run + 0.03 + j * 0.09, sound.bell(scale[10] * 2 ** (iv / 12), 2.6, 0.30))
    mix.add(run, sound.shatter(0.22, seed=seed))
    mix.buf = sound.reverb(mix.buf, 1.8, 0.25)
    wav = out[:-4] + ".wav"
    mix.write(wav)

    bg = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    c = cairo.Context(bg)
    gr = cairo.RadialGradient(CX, CY, 60, CX, CY, 1300)
    gr.add_color_stop_rgb(0, 0.06, 0.05, 0.14)
    gr.add_color_stop_rgb(1, 0.015, 0.012, 0.04)
    c.set_source(gr)
    c.paint()
    bg.flush()                # dither against banding (Rule 26)
    px = np.ndarray((H, W, 4), np.uint8, bg.get_data())
    noise = np.random.default_rng(seed).integers(-1, 2, (H, W, 1))
    px[..., :3] = np.clip(px[..., :3].astype(np.int16) + noise, 0, 255).astype(np.uint8)
    bg.mark_dirty()

    # soft dark ellipses behind the caption and the counter, so thin rings never cut through the text
    def shade(ctx, cy, rx, ry, a):
        ctx.save()
        ctx.translate(W / 2, cy)
        ctx.scale(rx, ry)
        g = cairo.RadialGradient(0, 0, 0, 0, 0, 1)
        for p, k in ((0, a), (0.45, a), (0.75, a * 0.45), (1, 0)):
            g.add_color_stop_rgba(p, 0.02, 0.015, 0.06, k)
        ctx.set_source(g)
        ctx.arc(0, 0, 1, 0, 2 * math.pi)
        ctx.fill()
        ctx.restore()

    # end fireworks: gold and coloured sparks around the board
    sparks = []
    for j in range(7):
        t0 = 0.05 + 0.32 * j
        fx, fy = rng.uniform(170, 910), rng.uniform(480, 1220)
        col = hsv(rng.choice((0.12, 0.12, 0.55, 0.92)), 0.6, 1.0)
        for m in range(44):
            aa, sp = 2 * math.pi * m / 44, rng.uniform(260, 420)
            sparks.append((t0, fx, fy, sp * math.cos(aa), sp * math.sin(aa), col))

    v = Video(out, wav, FPS)
    ctx = v.ctx
    ctx.set_line_cap(cairo.LINE_CAP_BUTT)
    phi, w, br, frames = S["phi"], S["w"], S["breaks"], S["frames"]
    trail, reach = [], math.hypot(W, H) * 0.62
    ex, ey = frames[-1][0], frames[-1][1]
    for fi in range(int(dur * FPS)):
        t = fi / FPS
        if fi < len(frames):
            x, y, bs, b = frames[fi]
        else:                                     # after the last ring: straight on, out of the picture
            x, y = ex + S["v"][0] * (t - run), ey + S["v"][1] * (t - run)
            bs, b = n - (n - frames[-1][2]) * math.exp(-(t - run) / TAU), n
        ctx.set_source_surface(bg)
        ctx.paint()
        hue = hue0 + 0.55 * b / n
        # broken rings: dashes that spin and fade while space carries them inwards
        i = b - 1
        while i >= 0 and t - br[i] < 0.75:
            age = max(0.0, t - br[i])
            R = R0 + (i - bs) * SP
            if R > 6:
                f = 1 - age / 0.75
                seg = R * (0.10 + 0.05 * ((i * 7) % 5))
                ctx.set_dash([seg * f + 1, seg * 0.8 + 6], i * 37.0)
                ctx.new_path()
                ra = phi[i] + w * t + (0.9 if i % 2 else -0.9) * age
                ctx.arc(CX, CY, R, ra, ra + 2 * math.pi)
                ctx.set_line_width(2.4)
                ctx.set_source_rgba(*hsv(hue + 0.08, 0.45, 1.0), 0.75 * f)
                ctx.stroke()
            i -= 1
        ctx.set_dash([])
        # intact rings
        for i in range(b, n):
            R = R0 + (i - bs) * SP
            if R > reach:
                break
            q = (R - R0) / (reach - R0)
            a0 = phi[i] + w * t + GAP / 2
            col = hsv(hue + 0.22 * q, 0.62, 1.0)
            if i == b:
                ctx.new_path()
                ctx.arc(CX, CY, R, a0, a0 + 2 * math.pi - GAP)
                ctx.set_line_width(14)
                ctx.set_source_rgba(*col, 0.25)
                ctx.stroke()
            ctx.new_path()
            ctx.arc(CX, CY, R, a0, a0 + 2 * math.pi - GAP)
            ctx.set_line_width(5 if i == b else 2.2)
            ctx.set_source_rgba(*col, 1.0 if i == b else 0.22 + 0.62 * (1 - q) ** 1.6)
            ctx.stroke()
        # ball and trail
        trail.append((x, y))
        trail = trail[-16:]
        for j in range(1, len(trail)):
            f = j / len(trail)
            ctx.new_path()
            ctx.move_to(CX + trail[j - 1][0], CY + trail[j - 1][1])
            ctx.line_to(CX + trail[j][0], CY + trail[j][1])
            ctx.set_line_width(2 * RB * f * 0.9)
            ctx.set_source_rgba(1, 0.84, 0.3, 0.5 * f)
            ctx.stroke()
        halo = cairo.RadialGradient(CX + x, CY + y, RB * 0.5, CX + x, CY + y, RB * 4)
        halo.add_color_stop_rgba(0, 1, 0.85, 0.4, 0.7)
        halo.add_color_stop_rgba(1, 1, 0.85, 0.4, 0)
        ctx.set_source(halo)
        ctx.new_path()
        ctx.arc(CX + x, CY + y, RB * 4, 0, 2 * math.pi)
        ctx.fill()
        ctx.new_path()
        ctx.arc(CX + x, CY + y, RB, 0, 2 * math.pi)
        ctx.set_source_rgb(1, 1, 1)
        ctx.fill()

        ts = t - run
        if ts < 0:
            shade(ctx, 228, 760, 120, 0.85)
            L.caption(ctx, [("Can it ", L.WHITE), ("escape", L.GOLD), (f" all {n} rings?", L.WHITE)])
            shade(ctx, 1395, 330, 165, 0.85)
            text(ctx, str(n - b), W / 2, 1420, 140, font=FONT, col=(1, 1, 1))
            text(ctx, "ring left" if n - b == 1 else "rings left", W / 2, 1475, 40, font=FONT, bold=False, col=(0.8, 0.8, 0.9))
        else:
            for t0, fx, fy, sx, sy, col in sparks:
                g = ts - t0
                if 0 < g < 1.3:
                    e = ease(min(1, g / 1.0)) * 0.62
                    ctx.new_path()
                    ctx.arc(fx + sx * e, fy + sy * e + 70 * g * g, 4.5 * (1 - g / 1.3) + 1, 0, 2 * math.pi)
                    ctx.set_source_rgba(*col, 1 - g / 1.3)
                    ctx.fill()
            L.caption(ctx, [("It escaped ", L.GOLD), (f"in {run:.1f}s!", L.WHITE)])
            k = pop_scale(ts - 0.1, 0.35)
            if k > 0.05:
                text(ctx, str(n), W / 2, CY + 60, 300 * k, font=FONT, col=L.GOLD)
            k = pop_scale(ts - 0.45, 0.35)
            if k > 0.05:
                text(ctx, "Happy New Year!" if ny else "rings broken", W / 2, CY + 190, 84 * k, font=FONT, col=L.WHITE)
            k = pop_scale(ts - 0.9, 0.35)
            if k > 0.05:
                text(ctx, "What's your goal for 2027?" if ny else "did you think it would?", W / 2, CY + 320, 54 * k,
                     font=FONT, bold=False, col=(0.88, 0.88, 0.95))
        v.emit()
    v.close()

    b2 = [0.0] + br
    return {
        "length_s": round(dur, 2),
        "params": {"sub": sub, "n": n, "run": round(run, 2), "first": round(br[0], 2), "corridors": len(S["segs"]),
                   "worst_waits": [round(z, 2) for z in sorted((q - p for p, q in zip(b2, b2[1:])), reverse=True)[:4]]},
        "title": f"Can it escape all {n} rings? 😳" + (" 🎆" if ny else ""),
        "tags": ["satisfying", "oddly satisfying", "ball escape", "rings", "simulation", "physics", "bouncing ball", "asmr"]
                + (["new year", "new year 2027"] if ny else []),
        "hashtags": "#shorts #satisfying #simulation #physics" + (" #newyear2027" if ny else " #oddlysatisfying"),
    }
