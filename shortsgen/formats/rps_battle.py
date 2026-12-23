"""Rock Paper Scissors battle (a Colour Battle spin-off, owner-approved 12-16): three armies, rock, paper and scissors, start in
their own corners and move in straight lines with exact elastic bounces (walls and each other);
when two different pieces touch, the loser turns into the winner's kind. Ends when only one
kind is left (seeds are searched so that happens in about 20-40 s). Hook: "pick one"."""
import math
import random

import cairo
import numpy as np

from .. import sound
from ..canvas import Video, W, H, text, emoji, pop_scale, ease
from . import _battle as B

FPS, SUB = 60, 2
X0, X1, Y0, Y1 = 110, 970, 470, 1390
SIZE = 50
HIT = 44
ICON = ["🪨", "📄", "✂️"]
COLS = [("ROCK", (0.48, 0.45, 0.52)), ("PAPER", (0.33, 0.6, 0.96)), ("SCISSORS", (0.92, 0.3, 0.42))]
SPEED = 220                             # px/s, the same for every piece at the start
BEATS = np.array([2, 0, 1])            # rock beats scissors, paper beats rock, scissors beat paper

LIGHT = ["candy", "paper", "sky", "peach"]       # background rotates with the seed
LIGHT_THEMES = {
    "sky": {"bg": ((0.93, 0.97, 1.0), (0.84, 0.91, 0.99)), "ink": (0.1, 0.16, 0.3), "sub": (0.36, 0.44, 0.58),
            "panel": (0.8, 0.87, 0.96), "dim": (0.93, 0.97, 1.0)},
    "peach": {"bg": ((1.0, 0.95, 0.9), (0.99, 0.86, 0.78)), "ink": (0.3, 0.14, 0.1), "sub": (0.58, 0.4, 0.34),
              "panel": (0.95, 0.82, 0.74), "dim": (1.0, 0.95, 0.9)},
}

TITLES = [
    "Rock, paper or scissors? Pick one before it starts 👇",
    "Rock Paper Scissors battle: who takes over? Pick one 👇",
]


def _simulate(seed, per, limit, speed=SPEED):
    """Straight-line motion with exact elastic physics (owner's ask, 12-16): every piece moves
    in a straight line at the same speed, reflects off the walls at the mirror angle and bounces
    off other pieces like equal-mass billiard balls. When two different kinds touch, the loser
    also turns into the winner's kind. No steering, no randomness after the start."""
    rng = np.random.default_rng(seed)
    corners = [(X0 + 170, Y0 + 170), (X1 - 170, Y0 + 170), ((X0 + X1) / 2, Y1 - 170)]
    order = rng.permutation(3)
    side = int(math.ceil(math.sqrt(per)))
    gap = HIT + 14
    pos, typ = [], []
    for k in range(3):
        cx, cy = corners[order[k]]
        cells = [(i, j) for i in range(side) for j in range(side)]
        rng.shuffle(cells)
        for i, j in cells[:per]:
            pos.append((cx + (i - (side - 1) / 2) * gap + rng.uniform(-5, 5),
                        cy + (j - (side - 1) / 2) * gap + rng.uniform(-5, 5)))
            typ.append(k)
    pos = np.array(pos, float)
    typ = np.array(typ)
    n = len(typ)
    ang = rng.uniform(0, 2 * np.pi, n)
    vel = np.column_stack([np.cos(ang), np.sin(ang)]) * speed
    R = HIT / 2
    frames, conv = [], []
    dt = 1 / (FPS * SUB)
    t = 0.0
    end = None
    while t < limit:
        for _ in range(SUB):
            pos += vel * dt
            for ax, lo, hi in ((0, X0 + R, X1 - R), (1, Y0 + R, Y1 - R)):
                m = pos[:, ax] < lo
                pos[m, ax] = 2 * lo - pos[m, ax]
                vel[m, ax] = np.abs(vel[m, ax])
                m = pos[:, ax] > hi
                pos[m, ax] = 2 * hi - pos[m, ax]
                vel[m, ax] = -np.abs(vel[m, ax])
            D = pos[None, :, :] - pos[:, None, :]
            dist = np.hypot(D[..., 0], D[..., 1])
            ii, jj = np.nonzero(np.triu(dist < HIT, 1))
            for i, j in zip(ii, jj):
                d = max(dist[i, j], 1e-6)
                nx, ny = D[i, j] / d                     # i -> j
                rel = (vel[i, 0] - vel[j, 0]) * nx + (vel[i, 1] - vel[j, 1]) * ny
                if rel > 0:                              # approaching: swap normal components
                    vel[i, 0] -= rel * nx; vel[i, 1] -= rel * ny
                    vel[j, 0] += rel * nx; vel[j, 1] += rel * ny
                push = (HIT - d) / 2
                pos[i] -= (nx * push, ny * push)
                pos[j] += (nx * push, ny * push)
                if typ[i] != typ[j]:
                    w, l = (i, j) if BEATS[typ[i]] == typ[j] else (j, i)
                    typ[l] = typ[w]
                    conv.append((t, int(typ[w]), int(l)))
            t += dt
        frames.append((pos.copy(), typ.copy()))
        if len(set(typ.tolist())) == 1:
            end = t
            break
    return frames, conv, end


def make(out, seed=1, **opts):
    rng = random.Random(seed * 3571 + 9)
    tname = opts.get("theme") or LIGHT[seed % len(LIGHT)]
    theme = LIGHT_THEMES.get(tname) or B.THEMES[tname]
    per = int(opts.get("per", 16))
    best = None
    for j in range(24):
        frames, conv, end = _simulate(seed * 100 + j, per, 44)
        if end is None:
            continue
        # about 30 s, and more lead changes is better (comebacks keep people watching)
        # and a short one-sided mop-up at the end (12-17: D17-2 was 42/4/2 at half time,
        # leaving ~15 s of one kind cleaning up)
        lead, changes, decided = None, 0, None
        for k, (fp, ft) in enumerate(frames[::30]):
            c = np.bincount(ft, minlength=3)
            ld = int(np.argmax(c))
            if decided is None and c[ld] >= 0.85 * len(ft):
                decided = k * 30 / FPS
            if lead is not None and ld != lead:
                changes += 1
            lead = ld
        tail = end - (decided if decided is not None else end)
        score = abs(end - 30) - 1.5 * min(changes, 4) + 0.6 * max(0.0, tail - 5)
        if best is None or score < best[0]:
            best = (score, seed * 100 + j)
    sub = best[1] if best else seed * 100
    frames, conv, end = _simulate(sub, per, 44)
    secs = end if end is not None else len(frames) / FPS
    final = frames[-1][1]
    counts = [int((final == k).sum()) for k in range(3)]
    win = max(range(3), key=lambda k: counts[k])
    dur = secs + 2.8

    # sound: each capture plays the winner's voice (rock: low mallet, paper: bell, scissors: bright pluck)
    root = 220.0 * 2 ** (rng.randrange(0, 5) / 12)
    penta = [0, 2, 4, 7, 9]
    scale = [root * 2 ** (o + penta[j] / 12) for o in range(3) for j in range(5)]
    mix = sound.Mix(dur + 0.5)
    last, step = -1.0, 0
    for t, k, _ in conv:
        if t - last < 0.03:
            continue
        last = t
        f = scale[(step * 2 + k * 3) % 10 + (0 if k == 0 else 3)]
        step += 1
        if k == 0:
            mix.add(t, sound.mallet(f / 2, 0.5, 0.3))
        elif k == 1:
            mix.add(t, sound.bell(f, 1.0, 0.22))
        else:
            mix.add(t, sound.tone(f * 2, 0.18, 0.16, decay=24, harmonics=(1, 0.5, 0.3)))
    for j, iv in enumerate((0, 4, 7, 12)):
        mix.add(secs + 0.05 + j * 0.09, sound.bell(scale[5] * 2 ** (iv / 12), 2.6, 0.35))
    mix.buf = sound.reverb(mix.buf, 1.5, 0.22)
    wav = out[:-4] + ".wav"
    mix.write(wav)

    bg = B.background(theme, seed)
    v = Video(out, wav, FPS)
    ctx = v.ctx
    conv_at = {}
    ci = 0
    for fi in range(int(dur * FPS)):
        t = fi / FPS
        pos, typ = frames[min(fi, len(frames) - 1)]
        done = t >= secs
        while ci < len(conv) and conv[ci][0] <= t:
            conv_at[conv[ci][2]] = (conv[ci][0], conv[ci][1])
            ci += 1
        ctx.set_source_surface(bg)
        ctx.paint()
        # arena card
        B_rect = (X0 - 18, Y0 - 18, X1 - X0 + 36, Y1 - Y0 + 36)
        from ..canvas import rrect
        rrect(ctx, *B_rect, 36)
        ctx.set_source_rgba(1, 1, 1, 0.55)
        ctx.fill_preserve()
        ctx.set_source_rgba(*theme["panel"], 1)
        ctx.set_line_width(3)
        ctx.stroke()
        # pieces: soft shadow, capture burst, emoji (a fresh convert pops)
        for i in np.argsort(pos[:, 1]):
            x, y = pos[i]
            k = int(typ[i])
            ctx.save()
            ctx.translate(x, y + SIZE * 0.42)
            ctx.scale(1, 0.32)
            ctx.arc(0, 0, SIZE * 0.42, 0, 2 * math.pi)
            ctx.restore()
            ctx.set_source_rgba(0.2, 0.15, 0.3, 0.13)
            ctx.fill()
            s = SIZE
            c = conv_at.get(i)
            if c and t - c[0] < 0.45:
                age = t - c[0]
                e = ease(age / 0.45)
                ctx.new_path()
                ctx.arc(x, y, 18 + 46 * e, 0, 2 * math.pi)
                ctx.set_line_width(6 * (1 - e) + 1)
                ctx.set_source_rgba(*COLS[c[1]][1], 0.8 * (1 - e))
                ctx.stroke()
                s = SIZE * (1 + 0.45 * math.sin(math.pi * min(1, age / 0.3)))
            emoji(ctx, ICON[k], x, y, s)

        cnt = [int((typ == k).sum()) for k in range(3)]
        # HUD: share bar + icon counts + rule legend
        total = sum(cnt)
        bx, bw = 60, W - 120
        xx = bx
        for k in range(3):
            w = bw * cnt[k] / total
            ctx.rectangle(xx, 250, w, 30)
            ctx.set_source_rgb(*COLS[k][1])
            ctx.fill()
            xx += w
        if not done:
            text(ctx, "PICK ONE", W / 2, 212, 70, font=B.FONT, col=theme["ink"])
        else:
            name, col = COLS[win]
            text(ctx, f"{name} {'WIN' if name == 'SCISSORS' else 'WINS'}!", W / 2, 212, 76, font=B.FONT, col=col)
        for k in range(3):
            cx = W / 2 + (k - 1) * 300
            emoji(ctx, ICON[k], cx - 50, 328, 58)
            text(ctx, str(cnt[k]), cx + 30, 350, 60, font=B.FONT, col=COLS[k][1])
        # rule legend: rock > scissors > paper > rock, on a soft pill
        lx, sp = W / 2 - 1.5 * 175, 175
        rrect(ctx, lx - 60, 382, 3 * sp + 120, 64, 32)
        ctx.set_source_rgba(1, 1, 1, 0.75)
        ctx.fill()
        for j, k in enumerate([0, 2, 1, 0]):
            emoji(ctx, ICON[k], lx + j * sp, 414, 48)
            if j < 3:
                text(ctx, "beats", lx + j * sp + sp / 2, 426, 30, font=B.FONT, col=theme["sub"])

        if done:
            ts = t - secs
            rrect(ctx, *B_rect, 36)
            ctx.set_source_rgba(*theme["dim"], ease(ts / 0.3) * 0.8)
            ctx.fill()
            kk = pop_scale(ts - 0.15, 0.35)
            if kk > 0:
                emoji(ctx, ICON[win], W / 2, 835, 230 * kk)
                text(ctx, f"{COLS[win][0]} TOOK OVER", W / 2, 1095, 60, font=B.FONT, col=COLS[win][1])
            B.closing(ctx, theme, ts, 1200, "did your pick win?")
        v.emit()
    v.close()
    return {
        "length_s": round(dur, 2),
        "params": {"theme": tname, "per": per, "sub": sub, "winner": COLS[win][0], "secs": round(secs, 2),
                   "captures": len(conv)},
        "title": rng.choice(TITLES),
        "tags": ["satisfying", "rock paper scissors", "simulation", "battle simulation", "pick one", "asmr"],
        "hashtags": "#shorts #satisfying #rockpaperscissors #simulation",
    }
