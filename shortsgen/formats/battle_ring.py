"""Colour Battle, mode "ring" (Ring War, neon theme): the arena is a circle whose wall is cut
into 60 coloured segments, a quarter per team. Two balls per colour bounce around a spinning
bar in the middle; a ball that hits a wall segment of another colour flips it to its own.
Most wall owned after 30 s wins (the last 10 s speed up)."""
import math
import random

import cairo

from .. import sound
from ..canvas import Video, W, H
from . import _battle as B

FPS, SUB = 60, 4
CX, CY, R = W / 2, 930, 415
SEG = 60
WALL = 30
BAR = 165                      # half-length of the spinning bar
BAR_W = 11
BALL_R = 15

TITLES = [
    "Pick a colour 👇 which one takes the whole ring?",
    "Ring War: 4 colours fight for the wall. Pick yours 👇",
]


def _simulate(seed, secs, speed, per, boost_at, boost):
    rng = random.Random(seed)
    owner = [min(3, i * 4 // SEG) for i in range(SEG)]
    rot0 = rng.uniform(0, 2 * math.pi)                         # rotate the starting quarters
    shift = rng.randrange(SEG)
    owner = owner[shift:] + owner[:shift]
    balls = []
    for k in range(4):
        mid = (2 * math.pi) * ((k * SEG // 4 + SEG // 8 - shift) % SEG + 0.5) / SEG
        for j in range(per):
            a = mid + rng.uniform(-0.35, 0.35)
            d = rng.uniform(R * 0.45, R * 0.75)
            h = rng.uniform(0, 2 * math.pi)
            balls.append([CX + d * math.cos(a), CY + d * math.sin(a), math.cos(h), math.sin(h), k])
    w_bar = rng.choice([-1, 1]) * rng.uniform(1.4, 1.9)
    jit = random.Random(seed * 13 + 5)
    frames, flips, hits = [], [], []
    dt = 1 / (FPS * SUB)
    t = 0.0
    inner = R - WALL / 2
    for _ in range(int(secs * FPS)):
        sp = speed * (boost if t >= boost_at else 1.0)
        wb = w_bar * (1.6 if t >= boost_at else 1.0)
        for _ in range(SUB):
            th = rot0 + w_bar * min(t, boost_at) + wb * max(0.0, t - boost_at)
            ux, uy = math.cos(th), math.sin(th)
            for b in balls:
                b[0] += b[2] * sp * dt
                b[1] += b[3] * sp * dt
                dx, dy = b[0] - CX, b[1] - CY
                d = math.hypot(dx, dy) or 1e-6
                # wall
                if d + BALL_R > inner:
                    nx, ny = dx / d, dy / d
                    dot = b[2] * nx + b[3] * ny
                    if dot > 0:
                        b[2] -= 2 * dot * nx
                        b[3] -= 2 * dot * ny
                        turn = jit.uniform(-0.12, 0.12)
                        c, s = math.cos(turn), math.sin(turn)
                        b[2], b[3] = b[2] * c - b[3] * s, b[2] * s + b[3] * c
                        i = int((math.atan2(ny, nx) % (2 * math.pi)) / (2 * math.pi) * SEG) % SEG
                        if owner[i] != b[4]:
                            owner[i] = b[4]
                            flips.append((t, b[4], i))
                    b[0], b[1] = CX + nx * (inner - BALL_R), CY + ny * (inner - BALL_R)
                # spinning bar (a capsule through the centre)
                along = max(-BAR, min(BAR, dx * ux + dy * uy))
                px, py = CX + ux * along, CY + uy * along
                ex, ey = b[0] - px, b[1] - py
                e = math.hypot(ex, ey) or 1e-6
                if e < BALL_R + BAR_W:
                    nx, ny = ex / e, ey / e
                    dot = b[2] * nx + b[3] * ny
                    if dot < 0:
                        b[2] -= 2 * dot * nx
                        b[3] -= 2 * dot * ny
                        hits.append(t)
                    b[0], b[1] = px + nx * (BALL_R + BAR_W), py + ny * (BALL_R + BAR_W)
            # ball-ball elastic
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
                        for q in (a, c):                       # keep unit direction vectors
                            n = math.hypot(q[2], q[3]) or 1
                            q[2] /= n; q[3] /= n
                        push = (2 * BALL_R - d) / 2
                        a[0] -= nx * push; a[1] -= ny * push
                        c[0] += nx * push; c[1] += ny * push
            t += dt
        frames.append(([(b[0], b[1], b[4]) for b in balls], list(owner), th))
    return frames, flips, hits


def make(out, seed=1, **opts):
    rng = random.Random(seed * 7727 + 1)
    theme = B.THEMES[opts.get("theme", "neon")]
    cols = theme["cols"]
    secs = float(opts.get("secs", 30))
    speed = float(opts.get("speed", 640))
    per = int(opts.get("per", 3))
    boost_at = secs - 10
    frames, flips, hits = _simulate(seed, secs, speed, per, boost_at, 1.35)
    dur = secs + 2.6
    final = frames[-1][1]
    score = [final.count(k) for k in range(4)]
    order = sorted(range(4), key=lambda k: (-score[k], k))

    penta = [0, 2, 4, 7, 9]
    root = 196.0 * 2 ** (rng.randrange(0, 6) / 12)
    scale = [root * 2 ** (o + penta[j] / 12) for o in range(4) for j in range(5)]
    base, pat, step = [5, 7, 9, 11], [0, 2, 4, 1, 3, 2, 4, 3], [0] * 4
    mix = sound.Mix(dur + 0.5)
    last = -1.0
    for t, k, _ in flips:
        if t - last < 0.035:
            continue
        last = t
        mix.add(t, sound.bell(scale[base[k] + pat[step[k] % 8]], 1.2, 0.22))
        step[k] += 1
    lh = -1.0
    for t in hits:
        if t - lh > 0.08:
            mix.add(t, sound.tick(0.12))
            lh = t
    mix.add(boost_at, sound.whoosh(0.5, 0.25, seed=seed))
    for j, iv in enumerate((0, 4, 7, 12)):
        mix.add(secs + 0.05 + j * 0.09, sound.bell(scale[10] * 2 ** (iv / 12), 2.6, 0.35))
    mix.buf = sound.reverb(mix.buf, 1.8, 0.28)
    wav = out[:-4] + ".wav"
    mix.write(wav)

    bg = B.background(theme, seed, radial=(CX, CY))
    v = Video(out, wav, FPS)
    ctx = v.ctx
    ctx.set_line_cap(cairo.LINE_CAP_BUTT)
    flip_at = {}
    fi_idx = 0
    trails = {}
    span = 2 * math.pi / SEG
    for fi in range(int(dur * FPS)):
        t = fi / FPS
        pos, owner, th = frames[min(fi, len(frames) - 1)]
        done = t >= secs
        while fi_idx < len(flips) and flips[fi_idx][0] <= t:
            flip_at[flips[fi_idx][2]] = flips[fi_idx][0]
            fi_idx += 1
        ctx.set_source_surface(bg)
        ctx.paint()
        # arena floor
        ctx.new_path()
        ctx.arc(CX, CY, R - WALL, 0, 2 * math.pi)
        ctx.set_source_rgba(0, 0, 0, 0.28)
        ctx.fill()
        # wall segments: glow + core; a freshly flipped one flashes white and bulges outward
        for i in range(SEG):
            col = cols[owner[i]][1]
            age = t - flip_at.get(i, -9)
            bulge = 12 * max(0.0, 1 - age / 0.35)
            flash = max(0.0, 1 - age / 0.22)
            a0, a1 = i * span + 0.012, (i + 1) * span - 0.012
            for lw, al in ((WALL + 22, 0.12), (WALL, 1.0)):
                ctx.new_path()
                ctx.arc(CX, CY, R + bulge, a0, a1)
                ctx.set_line_width(lw)
                c = [x + (1 - x) * flash for x in col]
                ctx.set_source_rgba(*c, al)
                ctx.stroke()
        # spinning bar
        ux, uy = math.cos(th), math.sin(th)
        for lw, al in ((BAR_W * 2 + 18, 0.15), (BAR_W * 2, 1.0)):
            ctx.new_path()
            ctx.move_to(CX - ux * BAR, CY - uy * BAR)
            ctx.line_to(CX + ux * BAR, CY + uy * BAR)
            ctx.set_line_width(lw)
            ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            ctx.set_source_rgba(1, 1, 1, al)
            ctx.stroke()
        ctx.new_path()
        ctx.arc(CX, CY, 9, 0, 2 * math.pi)
        ctx.set_source_rgb(*theme["panel"])
        ctx.fill()
        ctx.set_line_cap(cairo.LINE_CAP_BUTT)
        # balls with trails and glow
        for bi, (x, y, k) in enumerate(pos):
            col = cols[k][1]
            tr = trails.setdefault(bi, [])
            tr.append((x, y))
            if len(tr) > 12:
                tr.pop(0)
            ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            for j in range(1, len(tr)):
                f = j / len(tr)
                ctx.new_path()
                ctx.move_to(*tr[j - 1])
                ctx.line_to(*tr[j])
                ctx.set_line_width(2 * BALL_R * f)
                ctx.set_source_rgba(*col, 0.3 * f)
                ctx.stroke()
            halo = cairo.RadialGradient(x, y, 6, x, y, BALL_R * 3.4)
            halo.add_color_stop_rgba(0, *col, 0.6)
            halo.add_color_stop_rgba(1, *col, 0)
            ctx.set_source(halo)
            ctx.arc(x, y, BALL_R * 3.4, 0, 2 * math.pi)
            ctx.fill()
            ctx.new_path()
            ctx.arc(x, y, BALL_R, 0, 2 * math.pi)
            ctx.set_source_rgb(*col)
            ctx.fill()
            ctx.new_path()
            ctx.arc(x - 4, y - 4, 5, 0, 2 * math.pi)
            ctx.set_source_rgba(1, 1, 1, 0.75)
            ctx.fill()
        ctx.set_line_cap(cairo.LINE_CAP_BUTT)

        cnt = [owner.count(k) for k in range(4)]
        if not done:
            hot = t >= boost_at
            B.share_hud(ctx, theme, cols, cnt, "PICK A COLOUR",
                        sub=f"{max(0.0, secs - t):4.1f}s" + ("  ·  SPEED UP!" if hot else ""),
                        sub_col=(1, 0.55, 0.35) if hot else None)
        else:
            B.share_hud(ctx, theme, cols, cnt, "")
            B.winner_title(ctx, theme, cols, order, score)
            ts = t - secs
            ctx.new_path()
            ctx.arc(CX, CY, R + WALL, 0, 2 * math.pi)
            a = B.ease(ts / 0.3) * 0.75
            ctx.set_source_rgba(*theme["dim"], a)
            ctx.fill()
            B.ranking(ctx, theme, cols, order, [100 * s / SEG for s in score], ts, CY - 60, lambda v: f"{v:.0f}%")
            B.closing(ctx, theme, ts, CY + 230, "did your colour win?")
        v.emit()
    v.close()
    return {
        "length_s": round(dur, 2),
        "params": {"mode": "ring", "secs": secs, "speed": speed, "per": per, "score": score, "flips": len(flips)},
        "title": rng.choice(TITLES),
        "tags": ["satisfying", "oddly satisfying", "simulation", "color battle", "pick a color", "physics", "asmr"],
        "hashtags": "#shorts #satisfying #oddlysatisfying #simulation #colorbattle",
    }
