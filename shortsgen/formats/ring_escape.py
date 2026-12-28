"""Satisfying physics: balls bounce inside a nest of rotating rainbow rings, each ring with one
gap. When a ball slips through a gap, that ring shatters into glowing shards with a bell note,
and the notes climb a scale ring by ring. Every bounce plays a soft mallet note.

`balls=1`: "Can it escape all N rings?" with a live counter.
`balls=2..4`: coloured balls race; each shattered ring is credited to the ball that broke it
(scoreboard), and the end card asks viewers whether the colour they picked won (comments).

Rendered at 60 fps with glow, motion trails, shards and shockwaves; the gap size is searched per
seed so a video lasts about `target` seconds."""
import math
import random

import cairo
import numpy as np

from .. import sound
from . import _look as L
from ..canvas import Video, W, H, hsv, text, pop_scale, ease

FPS, SUB = 60, 6
CX, CY = W / 2, 955
THICK = 5.0
FONT = "Inter Display"

BALL_COLS = [("RED", (1.0, 0.27, 0.33)), ("BLUE", (0.25, 0.6, 1.0)),
             ("GREEN", (0.25, 0.92, 0.5)), ("YELLOW", (1.0, 0.82, 0.2))]

TITLES_1 = [
    "Can this ball escape all {n} rings? 😮",
    "Every ring it escapes plays a note 🔔 ({n} rings)",
    "Will it break out of all {n} rings? 👀",
]
TITLES_N = [
    "Pick a colour 👇 which ball breaks the most rings?",
    "Which ball escapes more rings? Pick one before it starts 👇",
]


def _wrap(a):
    return (a + math.pi) % (2 * math.pi) - math.pi


class Sim:
    def __init__(self, seed, n_rings, n_balls, gap_scale, r_ball):
        rng = random.Random(seed)
        self.r = r_ball
        r0, r1 = 70.0, 435.0      # outer ring ends at x=975, clear of YouTube's right-edge buttons
        step = (r1 - r0) / (n_rings - 1)
        self.rings = []
        sign = rng.choice([-1, 1])
        for i in range(n_rings):
            sign = -sign if rng.random() < 0.7 else sign
            R = r0 + i * step
            # gap in radians: about 3 ball-widths on the inner rings, narrower further out
            gap = gap_scale * (2.2 * r_ball / R + 0.50)
            self.rings.append({
                "R": R, "th0": rng.uniform(0, 2 * math.pi),
                "w": sign * rng.uniform(1.1, 1.9) * (1.15 - 0.4 * i / n_rings),
                "gap": min(gap, 1.9), "broken": None, "by": None,
            })
        self.balls = []
        for k in range(n_balls):
            a = rng.uniform(0, 2 * math.pi)
            sp = rng.uniform(1050, 1200)
            off = 0 if n_balls == 1 else 26
            self.balls.append({"x": CX + off * math.cos(2 * math.pi * k / n_balls),
                               "y": CY - 10 + off * math.sin(2 * math.pi * k / n_balls),
                               "vx": sp * math.cos(a), "vy": sp * math.sin(a), "k": k})
        self.jit = random.Random(seed * 31 + 7)
        self.t = 0.0
        self.events = []            # (t, kind, data): bounce (ring i, ball k, x, y) / break (ring i, ball k, x, y)

    def theta(self, ring, t=None):
        return ring["th0"] + ring["w"] * (self.t if t is None else t)

    def inner_intact(self):
        for i, rg in enumerate(self.rings):
            if rg["broken"] is None:
                return i
        return None

    def step(self, dt):
        g = 820.0
        r = self.r
        for b in self.balls:
            b["vy"] += g * dt
            b["x"] += b["vx"] * dt
            b["y"] += b["vy"] * dt
        # ball-ball elastic collisions
        for i in range(len(self.balls)):
            for j in range(i + 1, len(self.balls)):
                a, c = self.balls[i], self.balls[j]
                dx, dy = c["x"] - a["x"], c["y"] - a["y"]
                d = math.hypot(dx, dy)
                if 0 < d < 2 * r:
                    nx, ny = dx / d, dy / d
                    rel = (a["vx"] - c["vx"]) * nx + (a["vy"] - c["vy"]) * ny
                    if rel > 0:
                        a["vx"] -= rel * nx; a["vy"] -= rel * ny
                        c["vx"] += rel * nx; c["vy"] += rel * ny
                    push = (2 * r - d) / 2
                    a["x"] -= nx * push; a["y"] -= ny * push
                    c["x"] += nx * push; c["y"] += ny * push
        i0 = self.inner_intact()
        for b in self.balls:
            if i0 is None:
                continue
            dx, dy = b["x"] - CX, b["y"] - CY
            d = math.hypot(dx, dy) or 1e-6
            # the innermost intact ring that still encloses (part of) this ball
            idx = next((i for i in range(i0, len(self.rings))
                        if self.rings[i]["broken"] is None and self.rings[i]["R"] + THICK / 2 > d - r), None)
            if idx is None:
                continue
            rg = self.rings[idx]
            R = rg["R"]
            if d - r > R + THICK / 2:
                continue
            a = math.atan2(dy, dx)
            phi = _wrap(a - self.theta(rg))
            half = rg["gap"] / 2
            nx, ny = dx / d, dy / d
            if abs(phi) >= half:
                # solid wall: reflect if moving outward and touching from inside
                if d + r >= R - THICK / 2 and d < R:
                    dot = b["vx"] * nx + b["vy"] * ny
                    if dot > 0:
                        b["vx"] -= 2 * dot * nx
                        b["vy"] -= 2 * dot * ny
                        self._lively(b, self.jit.uniform(-0.22, 0.22))
                        self.events.append((self.t, "bounce", (idx, b["k"], CX + nx * R, CY + ny * R)))
                    pen = d + r - (R - THICK / 2)
                    b["x"] -= nx * pen
                    b["y"] -= ny * pen
            else:
                # inside the gap's angular span: only the two gap ends (round caps) can be hit
                for s in (-1, 1):
                    ea = self.theta(rg) + s * half
                    ex, ey = CX + R * math.cos(ea), CY + R * math.sin(ea)
                    ddx, ddy = b["x"] - ex, b["y"] - ey
                    dd = math.hypot(ddx, ddy)
                    if 0 < dd < r + THICK / 2:
                        mx, my = ddx / dd, ddy / dd
                        dot = b["vx"] * mx + b["vy"] * my
                        if dot < 0:
                            b["vx"] -= 2 * dot * mx
                            b["vy"] -= 2 * dot * my
                            self._lively(b)
                            self.events.append((self.t, "bounce", (idx, b["k"], ex, ey)))
                        pen = r + THICK / 2 - dd
                        b["x"] += mx * pen
                        b["y"] += my * pen
                if d - r > R + THICK / 2 - 1:
                    rg["broken"], rg["by"] = self.t, b["k"]
                    self.events.append((self.t, "break", (idx, b["k"], CX + nx * R, CY + ny * R)))
        self.t += dt

    @staticmethod
    def _lively(b, turn=0.0):
        """Keep speed in a lively band; a small seeded turn stops the ball settling into a loop."""
        sp = math.hypot(b["vx"], b["vy"])
        k = min(1650, max(1050, sp)) / sp
        c, s = math.cos(turn), math.sin(turn)
        b["vx"], b["vy"] = (b["vx"] * c - b["vy"] * s) * k, (b["vx"] * s + b["vy"] * c) * k


def _run(seed, n_rings, n_balls, gap_scale, r_ball, limit):
    sim = Sim(seed, n_rings, n_balls, gap_scale, r_ball)
    frames = []
    dt = 1 / (FPS * SUB)
    while sim.t < limit:
        for _ in range(SUB):
            sim.step(dt)
        frames.append(([(b["x"], b["y"]) for b in sim.balls],))
        if sim.inner_intact() is None:
            break
    return sim, frames


def make(out, seed=1, **opts):
    rng = random.Random(seed * 7919 + 3)
    n_balls = int(opts.get("balls", 1))
    n_rings = int(opts.get("rings", 12 if n_balls == 1 else 14))
    target = float(opts.get("target", 24))
    r_ball = 12.0 if n_balls == 1 else 10.5

    # pick the variant (sub-seed x gap scale) with the steadiest pacing: no long dull waits
    # between shatters, and a total length near the target
    best = None
    for j in range(8):
        sub = seed * 100 + j
        for gs in [0.6 + 0.1 * i for i in range(15)]:
            sim, _ = _run(sub, n_rings, n_balls, gs, r_ball, target + 8)
            if sim.inner_intact() is not None:
                continue
            bt = [0.0] + [t for t, kind, _ in sim.events if kind == "break"]
            worst = max(b - a for a, b in zip(bt, bt[1:]))
            score = worst + 0.35 * abs(sim.t - target)
            if n_balls > 1:      # "which ball wins?" needs a winner: avoid sub-seeds that end tied (12-23)
                tally = [sum(1 for _, kind, d in sim.events if kind == "break" and d[1] == k) for k in range(n_balls)]
                if sorted(tally)[-1] == sorted(tally)[-2]:
                    score += 8
            if best is None or score < best[0]:
                best = (score, sub, gs)
    if best is None:
        raise SystemExit(f"ring_escape: seed {seed} never escapes; try another seed")
    _, sub, gap_scale = best
    sim, frames = _run(sub, n_rings, n_balls, gap_scale, r_ball, target + 8)
    run = sim.t
    tail = 2.2
    dur = run + tail
    # after the last ring breaks, let the balls fly out under gravity for the tail
    lastb = [dict(b) for b in sim.balls]
    for _ in range(int(tail * FPS) + 2):
        for b in lastb:
            for _ in range(SUB):
                b["vy"] += 820 / (FPS * SUB)
                b["x"] += b["vx"] / (FPS * SUB)
                b["y"] += b["vy"] / (FPS * SUB)
        frames.append(([(b["x"], b["y"]) for b in lastb],))

    hue0 = rng.random()
    if n_balls == 1:
        ring_col = [hsv(hue0 + 0.85 * i / n_rings, 0.72, 1.0) for i in range(n_rings)]
    else:   # race: soft white rings so the balls' colours pop; a ring shatters in its breaker's colour
        ring_col = [(0.78 + 0.12 * i / n_rings, 0.8 + 0.1 * i / n_rings, 0.95) for i in range(n_rings)]

    # --- sound: soft mallet per bounce (pitch of the ring it hit), bell + glass per break,
    # break notes climb a major-pentatonic scale over three octaves
    penta = [0, 2, 4, 7, 9]
    root = 196.0 * 2 ** (rng.randrange(0, 6) / 12)
    scale = [root * 2 ** (o + penta[j] / 12) for o in range(4) for j in range(5)]
    mix = sound.Mix(dur + 0.5)
    last_bounce = -1
    for t, kind, (i, k, x, y) in sim.events:
        if kind == "bounce":
            if t - last_bounce < 0.045:
                continue
            last_bounce = t
            mix.add(t, sound.mallet(scale[min(len(scale) - 1, i % 10)], 0.5, 0.16))
        else:
            f = scale[min(len(scale) - 1, 4 + i)]
            mix.add(t, sound.bell(f, 2.0, 0.42))
            mix.add(t, sound.mallet(f / 2, 0.6, 0.22))
            mix.add(t, sound.shatter(0.16, seed=i))
    for j, iv in enumerate((0, 4, 7, 12)):
        mix.add(run + 0.05 + j * 0.08, sound.bell(scale[10] * 2 ** (iv / 12), 2.6, 0.32))
    mix.buf = sound.reverb(mix.buf, 1.8, 0.28)
    wav = out[:-4] + ".wav"
    mix.write(wav)

    # --- precompute shards for each break
    breaks = [(t, i, k, x, y) for t, kind, (i, k, x, y) in sim.events if kind == "break"]
    shards = []
    for t, i, k, _, _ in breaks:
        rg = sim.rings[i]
        th = sim.theta(rg, t)
        half = rg["gap"] / 2
        n = 26 + i
        span = (2 * math.pi - 2 * half) / n
        srng = random.Random(sub * 1000 + i)
        for j in range(n):
            a0 = th + half + j * span
            am = a0 + span / 2
            sp = srng.uniform(120, 420)
            shards.append({"t": t, "i": i, "col": ring_col[i] if n_balls == 1 else BALL_COLS[k][1], "a0": a0, "span": span * 0.82, "R": rg["R"],
                           "vx": math.cos(am) * sp + srng.uniform(-60, 60),
                           "vy": math.sin(am) * sp - srng.uniform(0, 260),
                           "spin": srng.uniform(-6, 6), "life": srng.uniform(0.9, 1.5)})

    # background, cached
    bg = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    c = cairo.Context(bg)
    gr = cairo.RadialGradient(CX, CY, 60, CX, CY, 1300)
    gr.add_color_stop_rgb(0, 0.075, 0.07, 0.14)
    gr.add_color_stop_rgb(1, 0.01, 0.01, 0.03)
    c.set_source(gr)
    c.paint()
    bg.flush()   # dither: +-1 level of noise hides the gradient's 8-bit banding rings
    px = np.ndarray((H, W, 4), np.uint8, bg.get_data())
    noise = np.random.default_rng(seed).integers(-1, 2, (H, W, 1))
    px[..., :3] = np.clip(px[..., :3].astype(np.int16) + noise, 0, 255).astype(np.uint8)
    bg.mark_dirty()

    v = Video(out, wav, FPS)
    ctx = v.ctx
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    trails = [[] for _ in range(n_balls)]
    n_frames = int(dur * FPS)
    for fi in range(n_frames):
        t = fi / FPS
        pos = frames[min(fi, len(frames) - 1)][0]
        ctx.set_source_surface(bg)
        ctx.paint()

        ctx.save()
        ctx.rectangle(0, 440, W, H - 440)
        ctx.clip()
        # intact rings (glow + core)
        for i, rg in enumerate(sim.rings):
            if rg["broken"] is not None and rg["broken"] <= t:
                continue
            th = rg["th0"] + rg["w"] * t
            half = rg["gap"] / 2
            col = ring_col[i]
            for lw, al in ((THICK * 4.2, 0.10), (THICK * 2.2, 0.22), (THICK, 1.0)):
                ctx.new_path()
                ctx.arc(CX, CY, rg["R"], th + half, th + 2 * math.pi - half)
                ctx.set_line_width(lw)
                ctx.set_source_rgba(*col, al)
                ctx.stroke()

        # shockwaves and shards
        for t0, i, k, _, _ in breaks:
            age = t - t0
            if 0 <= age < 0.7:
                e = ease(age / 0.7)
                ctx.new_path()
                ctx.arc(CX, CY, sim.rings[i]["R"] + 140 * e, 0, 2 * math.pi)
                ctx.set_line_width(10 * (1 - e) + 1)
                ctx.set_source_rgba(*((1, 1, 1) if n_balls == 1 else BALL_COLS[k][1]), 0.5 * (1 - e))
                ctx.stroke()
        for s in shards:
            age = t - s["t"]
            if age < 0 or age > s["life"]:
                continue
            fade = 1 - age / s["life"]
            ox = s["vx"] * age
            oy = s["vy"] * age + 0.5 * 900 * age * age
            rot = s["spin"] * age
            col = s["col"]
            ctx.save()
            ctx.translate(ox, oy)
            for lw, al in ((THICK * 3, 0.18), (THICK, 1.0)):
                ctx.new_path()
                am = s["a0"] + s["span"] / 2
                px, py = CX + s["R"] * math.cos(am), CY + s["R"] * math.sin(am)
                ctx.translate(px, py)
                ctx.rotate(rot)
                ctx.translate(-px, -py)
                ctx.arc(CX, CY, s["R"], s["a0"], s["a0"] + s["span"])
                ctx.set_line_width(lw)
                ctx.set_source_rgba(*col, al * fade)
                ctx.stroke()
                ctx.translate(px, py)
                ctx.rotate(-rot)
                ctx.translate(-px, -py)
            ctx.restore()

        # trails and balls
        for k, (x, y) in enumerate(pos):
            trails[k].append((x, y))
            if len(trails[k]) > 14:
                trails[k].pop(0)
            col = (1, 1, 1) if n_balls == 1 else BALL_COLS[k][1]
            tr = trails[k]
            for j in range(1, len(tr)):
                f = j / len(tr)
                ctx.new_path()
                ctx.move_to(*tr[j - 1])
                ctx.line_to(*tr[j])
                ctx.set_line_width(2 * r_ball * f * 0.9)
                ctx.set_source_rgba(*(ring_col[-1] if n_balls == 1 else col), 0.35 * f)
                ctx.stroke()
            halo = cairo.RadialGradient(x, y, r_ball * 0.5, x, y, r_ball * 3.2)
            hc = ring_col[min(n_rings - 1, sum(1 for rg in sim.rings if rg["broken"] is not None and rg["broken"] <= t))] if n_balls == 1 else col
            halo.add_color_stop_rgba(0, *hc, 0.55)
            halo.add_color_stop_rgba(1, *hc, 0)
            ctx.set_source(halo)
            ctx.new_path()
            ctx.arc(x, y, r_ball * 3.2, 0, 2 * math.pi)
            ctx.fill()
            ctx.new_path()
            ctx.arc(x, y, r_ball, 0, 2 * math.pi)
            ctx.set_source_rgb(*col)
            ctx.fill()
            ctx.new_path()
            ctx.arc(x - r_ball * 0.3, y - r_ball * 0.3, r_ball * 0.35, 0, 2 * math.pi)
            ctx.set_source_rgba(1, 1, 1, 0.7)
            ctx.fill()

        ctx.restore()

        # HUD
        nb = sum(1 for rg in sim.rings if rg["broken"] is not None and rg["broken"] <= t)
        done = t >= run
        # 12-28 look: one caption line, plain numbers under it (like the big channels)
        if n_balls == 1:
            if not done:
                L.caption(ctx, [("Can the ball ", L.WHITE), ("escape", L.GOLD), (f" {n_rings} rings?", L.WHITE)])
            else:
                L.caption(ctx, [("It escaped ", L.GOLD), (f"in {run:.1f}s!", L.WHITE)])
            last = max((b[0] for b in breaks if b[0] <= t), default=-9)
            k = 1 + 0.18 * max(0, 1 - (t - last) / 0.18)
            if not done:                  # the result badge takes over at the end
                ctx.save()
                ctx.translate(W / 2, 395)
                ctx.scale(k, k)
                text(ctx, f"{n_rings - nb}", 0, 0, 110, font=FONT, col=(1, 1, 1))
                ctx.restore()
                text(ctx, f"rings left  ·  {min(t, run):.1f}s", W / 2, 455, 34, font=FONT, bold=False, col=(0.72, 0.72, 0.82))
        else:
            score = [sum(1 for b in breaks if b[2] == k and b[0] <= t) for k in range(n_balls)]
            if done:
                win = max(range(n_balls), key=lambda k: (score[k], -k))
                tie = sorted(score)[-1] == sorted(score)[-2]
                name, col = BALL_COLS[win]
                if tie:
                    L.caption(ctx, [("It's a tie!", L.WHITE)])
                else:
                    L.caption(ctx, [(f"{name.capitalize()} ", col), ("wins!", L.WHITE)])
            else:
                L.caption(ctx, [("Pick a colour. ", L.GOLD), ("Most rings wins.", L.WHITE)])
            pw = 220
            x0 = W / 2 - pw * n_balls / 2
            for k in range(n_balls):
                name, col = BALL_COLS[k]
                cx = x0 + pw * (k + 0.5)
                ctx.new_path()
                ctx.arc(cx - 40, 370, 18, 0, 2 * math.pi)
                ctx.set_source_rgb(*col)
                ctx.fill()
                text(ctx, str(score[k]), cx - 8, 392, 66, font=FONT, col=(1, 1, 1), align="left")

        if done and n_balls > 1:
            order = sorted(range(n_balls), key=lambda k: (-score[k], k))
            for row, k in enumerate(order):
                kk = pop_scale(t - run - 0.15 - 0.12 * row, 0.3)
                if kk <= 0:
                    continue
                name, col = BALL_COLS[k]
                y = CY - 150 + row * 100
                ctx.save()
                ctx.translate(W / 2, y)
                ctx.scale(kk, kk)
                ctx.new_path()
                ctx.arc(-200, -20, 20, 0, 2 * math.pi)
                ctx.set_source_rgb(*col)
                ctx.fill()
                text(ctx, f"{1 + sum(s > score[k] for s in score)}.", -290, 0, 52, font=FONT, col=(0.75, 0.75, 0.85), align="left")
                text(ctx, name, -165, 0, 52, font=FONT, col=col, align="left")
                text(ctx, f"{score[k]} ring{'s' if score[k] != 1 else ''}", 120, 0, 52, font=FONT, col=(1, 1, 1), align="left")
                ctx.restore()
        if done and n_balls == 1:
            # result badge in the emptied arena (12-16: the end card used to leave it blank)
            kk = pop_scale(t - run - 0.1, 0.35)
            if kk > 0:
                gold = (1, 0.86, 0.3)
                ctx.save()
                ctx.translate(CX, CY)
                ctx.scale(kk, kk)
                for lw, al in ((THICK * 5, 0.10), (THICK * 2.4, 0.25), (THICK * 1.2, 1.0)):
                    ctx.new_path()
                    ctx.arc(0, 0, 250, 0, 2 * math.pi)
                    ctx.set_line_width(lw)
                    ctx.set_source_rgba(*gold, al)
                    ctx.stroke()
                text(ctx, "ESCAPE TIME", 0, -95, 44, font=FONT, col=(0.75, 0.75, 0.85))
                text(ctx, f"{run:.1f}s", 0, 55, 160, font=FONT, col=gold)
                text(ctx, f"{n_rings} rings", 0, 135, 44, font=FONT, bold=False, col=(0.75, 0.75, 0.85))
                ctx.restore()
        if done:
            k = pop_scale(t - run - 0.25, 0.3)
            if k > 0:
                ctx.save()
                ctx.translate(W / 2, 1432)
                ctx.scale(k, k)
                msg = ("did you guess close?" if n_balls == 1 else "did your colour win?")
                text(ctx, msg, 0, 0, 54, font=FONT, col=(1, 1, 1))
                ctx.restore()
        v.emit()
    v.close()

    title = rng.choice(TITLES_1 if n_balls == 1 else TITLES_N).format(n=n_rings)
    return {
        "length_s": round(dur, 2),
        "params": {"sub": sub, "balls": n_balls, "rings": n_rings, "gap_scale": round(gap_scale, 2), "run": round(run, 2),
                   "score": None if n_balls == 1 else [sum(1 for b in breaks if b[2] == k) for k in range(n_balls)]},
        "title": title,
        "tags": ["satisfying", "oddly satisfying", "satisfying video", "physics", "simulation", "ball escape",
                 "rings", "asmr", "relaxing", "bouncing ball"],
        "hashtags": "#shorts #satisfying #oddlysatisfying #physics #simulation",
    }
