"""Satisfying: a ball bounces inside a ring and grows a little on every bounce, playing the next
note of a melody each time. Every bounce point stays connected to the ball by a coloured string,
so the picture fills with string art. Ends when the ball fills the ring.
Hook: "guess how many bounces" (comments). Growth is tuned so it fills in ~`fill_s` seconds."""
import math
import random


from .. import sound
from . import _look as L
from ..canvas import Video, bg, circle, hsv, pop_scale, text, W

CX, CY, RING = W / 2, 880, 440      # 12-28: bigger ring, stats under it, like the big channels
FPS, SUB = 30, 8

TITLES = [
    "Guess how many bounces until it fills the circle 😮",
    "Every bounce it grows… guess the final count 👀",
    "It grows every time it bounces 🔴 how many until it's full?",
]


def _simulate(seed, grow, limit=40.0):
    """Physics with SUB substeps per frame. Returns per-frame (x, y, r, n_bounces) and bounce list."""
    rng = random.Random(seed)
    x, y = CX + rng.uniform(-120, 120), CY - rng.uniform(100, 220)
    ang = rng.uniform(0, 2 * math.pi)
    vx, vy = 900 * math.cos(ang), 900 * math.sin(ang)
    r, g, dt = 26.0, 1400.0, 1 / (FPS * SUB)
    frames, bounces = [], []
    t = 0.0
    while t < limit:
        for _ in range(SUB):
            vy += g * dt
            x += vx * dt
            y += vy * dt
            dx, dy = x - CX, y - CY
            d = math.hypot(dx, dy)
            if d + r >= RING:
                nx, ny = dx / d, dy / d
                dot = vx * nx + vy * ny
                if dot > 0:                                  # moving outward: reflect
                    vx, vy = vx - 2 * dot * nx, vy - 2 * dot * ny
                    sp = math.hypot(vx, vy)
                    k = max(sp, 950) / sp                    # keep it lively: never slower than 950
                    vx, vy = vx * k, vy * k
                    bounces.append((t, CX + nx * RING, CY + ny * RING))
                    r += grow
                x, y = CX + nx * (RING - r - 0.5), CY + ny * (RING - r - 0.5)
            t += dt
        frames.append((x, y, r, len(bounces)))
        if r >= RING * 0.97:
            break
    return frames, bounces


def make(out, seed=1, **opts):
    rng = random.Random(seed)
    fill_s = float(opts.get("fill_s", 14))
    lo, hi = 0.5, 40.0                                       # binary-search growth per bounce
    for _ in range(18):
        mid = (lo + hi) / 2
        frames, bounces = _simulate(seed, mid)
        if len(frames) / FPS > fill_s:
            lo = mid
        else:
            hi = mid
    frames, bounces = _simulate(seed, hi)
    run = len(frames) / FPS
    dur = run + 2.2
    hue0 = rng.random()

    # melody: a seeded walk over two octaves of a pentatonic scale, one note per bounce
    scale = [1, 9 / 8, 5 / 4, 3 / 2, 5 / 3]
    root = 220 * 2 ** (rng.randrange(0, 7) / 12)
    notes = [root * m * o for o in (1, 2, 4) for m in scale]
    i = rng.randrange(3, 8)
    mix = sound.Mix(dur)
    for t, _, _ in bounces:
        i = max(0, min(len(notes) - 1, i + rng.choice([-2, -1, 1, 1, 2])))
        mix.add(t, sound.tone(notes[i], 0.5, 0.32, decay=7, harmonics=(1, 0.35, 0.12)))
    mix.add(run, sound.win(0.45))
    wav = out[:-4] + ".wav"
    mix.write(wav)

    v = Video(out, wav, FPS)
    ctx = v.ctx
    n_total = len(bounces)
    for fi in range(int(dur * FPS)):
        t = fi / FPS
        x, y, r, nb = frames[min(fi, len(frames) - 1)]
        done = fi >= len(frames)
        if done:                      # settle the full ball exactly inside its ring
            k = min(1.0, (t - run) / 0.25)
            x, y, r = x + (CX - x) * k, y + (CY - y) * k, r + (RING - 3 - r) * k
        bg(ctx, (0.03, 0.03, 0.06))
        col = hsv(hue0 + nb * 0.03, 0.75, 1)
        if not done:
            L.caption(ctx, [("Every bounce, ", L.WHITE), ("the ball grows.", L.GOLD)], y=300)
        else:
            L.caption(ctx, [("It's full ", L.GOLD), (f"after {n_total} bounces.", L.WHITE)], y=300)
        # stats under the ring: small label, big number
        free = 0.0 if done else max(0.0, 1 - (r / RING) ** 2) * 100
        for lab, val, cx in (("BOUNCES", f"{nb}", W / 2 - 220), ("FREE SPACE", f"{free:.1f}%", W / 2 + 220)):
            text(ctx, lab, cx, 1400, 30, font=L.FONT, col=(0.6, 0.62, 0.72))
            text(ctx, val, cx, 1478, 72, font=L.FONT, col=col if lab == "BOUNCES" else L.GOLD)
        # ring
        ctx.new_path()
        ctx.arc(CX, CY, RING + 8, 0, 2 * math.pi)
        ctx.set_line_width(10)
        ctx.set_source_rgb(0.9, 0.9, 0.95)
        ctx.stroke()
        # strings from every bounce point to the ball
        ctx.set_line_width(3.2)
        for k, (_, bx, by) in enumerate(bounces[:nb]):
            ctx.new_path()
            ctx.move_to(bx, by)
            ctx.line_to(x, y)
            ctx.set_source_rgba(*hsv(hue0 + k * 0.03, 0.75, 1), 0.75)
            ctx.stroke()
        for k, (_, bx, by) in enumerate(bounces[:nb]):
            circle(ctx, bx, by, 6, hsv(hue0 + k * 0.03, 0.75, 1))
        # ball
        col = hsv(hue0 + nb * 0.03, 0.75, 1)
        circle(ctx, x, y, r + 5, (1, 1, 1))
        circle(ctx, x, y, r, col)
        if done:
            k = pop_scale(t - run - 0.2, 0.3)
            if k > 0.05:
                text(ctx, "did you guess it?", W / 2, 378, 44 * k, font=L.FONT, col=(0.85, 0.88, 0.95), bold=False)
        v.emit()
    v.close()
    return {
        "length_s": round(dur, 1),
        "params": {"fill_s": fill_s, "bounces": n_total, "grow": round(hi, 3)},
        "title": rng.choice(TITLES),
        "tags": ["satisfying", "oddly satisfying", "satisfying video", "bouncing ball", "physics", "asmr",
                 "relaxing", "string art", "simulation"],
        "hashtags": "#shorts #satisfying #oddlysatisfying #physics #bouncingball",
    }
