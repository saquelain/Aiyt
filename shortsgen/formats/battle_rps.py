"""Colour Battle, mode "rps" (candy theme): three armies, rock, paper and scissors, start in
their own corners. Each piece chases the kind it beats and runs from the kind that beats it;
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
HIT = 40
ICON = ["🪨", "📄", "✂️"]
COLS = [("ROCK", (0.48, 0.45, 0.52)), ("PAPER", (0.33, 0.6, 0.96)), ("SCISSORS", (0.92, 0.3, 0.42))]
BEATS = np.array([2, 0, 1])            # rock beats scissors, paper beats rock, scissors beat paper

TITLES = [
    "Rock, paper or scissors? Pick one before it starts 👇",
    "Rock Paper Scissors battle: who takes over? Pick one 👇",
]


def _simulate(seed, per, limit):
    rng = np.random.default_rng(seed)
    corners = [(X0 + 170, Y0 + 170), (X1 - 170, Y0 + 170), ((X0 + X1) / 2, Y1 - 170)]
    order = rng.permutation(3)
    pos, typ = [], []
    for k in range(3):
        cx, cy = corners[order[k]]
        pos.append(np.column_stack([rng.normal(cx, 60, per), rng.normal(cy, 60, per)]))
        typ += [k] * per
    pos = np.vstack(pos)
    typ = np.array(typ)
    n = len(typ)
    vel = rng.normal(0, 40, (n, 2))
    frames, conv = [], []
    dt = 1 / (FPS * SUB)
    t = 0.0
    end = None
    while t < limit:
        vmax = 210 + 90 * min(1.0, t / 25)          # gets a little faster as it goes
        for _ in range(SUB):
            D = pos[None, :, :] - pos[:, None, :]               # i -> j
            dist = np.hypot(D[..., 0], D[..., 1]) + np.eye(n) * 1e9
            prey = BEATS[typ][:, None] == typ[None, :]
            pred = BEATS[typ][None, :] == typ[:, None]
            same = typ[:, None] == typ[None, :]
            dp = np.where(prey, dist, np.inf)
            dq = np.where(pred, dist, np.inf)
            acc = rng.normal(0, 90, (n, 2))
            ip = np.argmin(dp, axis=1)
            iq = np.argmin(dq, axis=1)
            has_p = np.isfinite(dp[np.arange(n), ip])
            has_q = np.isfinite(dq[np.arange(n), iq])
            vp = D[np.arange(n), ip] / dp[np.arange(n), ip][:, None].clip(1)
            vq = D[np.arange(n), iq] / dq[np.arange(n), iq][:, None].clip(1)
            wq = np.clip(1 - dq[np.arange(n), iq] / 220, 0, 1)[:, None]
            acc += np.where(has_p[:, None], vp * 480, 0)
            acc -= np.where(has_q[:, None], vq * 420 * wq, 0)
            # personal space within a team
            close = same & (dist < SIZE * 0.95)
            push = np.where(close[..., None], -D / dist[..., None].clip(1), 0).sum(1)
            acc += push * 900
            vel = vel * 0.985 + acc * dt
            sp = np.hypot(vel[:, 0], vel[:, 1]).clip(1e-6)
            vel *= (np.minimum(sp, vmax) / sp)[:, None]
            pos += vel * dt
            # walls
            for ax, lo, hi in ((0, X0 + SIZE / 2, X1 - SIZE / 2), (1, Y0 + SIZE / 2, Y1 - SIZE / 2)):
                m = pos[:, ax] < lo
                pos[m, ax] = lo
                vel[m, ax] = np.abs(vel[m, ax])
                m = pos[:, ax] > hi
                pos[m, ax] = hi
                vel[m, ax] = -np.abs(vel[m, ax])
            # captures
            ii, jj = np.nonzero((dist < HIT) & ~same)
            for i, j in zip(ii, jj):
                if i < j and typ[i] != typ[j]:
                    w, l = (i, j) if BEATS[typ[i]] == typ[j] else (j, i)
                    typ[l] = typ[w]
                    conv.append((t, int(typ[w]), int(l)))
            t += dt
        frames.append((pos.copy(), typ.copy()))
        if end is None and len(set(typ.tolist())) == 1:
            end = t
            break
    return frames, conv, end


def make(out, seed=1, **opts):
    rng = random.Random(seed * 3571 + 9)
    theme = B.THEMES[opts.get("theme", "candy")]
    per = int(opts.get("per", 16))
    best = None
    for j in range(14):
        frames, conv, end = _simulate(seed * 100 + j, per, 44)
        if end is None:
            continue
        score = abs(end - 30)
        if best is None or score < best[0]:
            best = (score, seed * 100 + j)
        if score < 4:
            break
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
            text(ctx, f"{name} WINS!", W / 2, 212, 76, font=B.FONT, col=col)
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
                emoji(ctx, ICON[win], W / 2, 860, 260 * kk)
                text(ctx, f"{COLS[win][0]} TOOK OVER", W / 2, 1080, 60, font=B.FONT, col=COLS[win][1])
            B.closing(ctx, theme, ts, 1200, "did your pick win?")
        v.emit()
    v.close()
    return {
        "length_s": round(dur, 2),
        "params": {"mode": "rps", "per": per, "sub": sub, "winner": COLS[win][0], "secs": round(secs, 2),
                   "captures": len(conv)},
        "title": rng.choice(TITLES),
        "tags": ["satisfying", "rock paper scissors", "simulation", "battle simulation", "pick one", "asmr"],
        "hashtags": "#shorts #satisfying #rockpaperscissors #simulation",
    }
