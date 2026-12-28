"""Country Flags battle (added 12-21, the owner's pick from the rps_battle spin-off ideas):
8 countries, 6 flags each, start in their own blocks and move in straight lines with exact
elastic bounces (mirror-angle walls, equal-mass billiard collisions), like rps_battle. When two
different flags collide, a fair coin flip (seeded) decides who wins and the loser turns into the
winner's flag. A country with no flags left is OUT; the last country standing takes over.
Hook: "pick your country". `winner=IN` (a country code) searches sub-seeds for a run where that
country wins on its own; the physics and coin flips are never altered."""
import math
import random

import cairo
import numpy as np

from .. import sound
from ..canvas import Video, W, H, text, emoji, pop_scale, ease, rrect
from . import _battle as B
from . import _look as L

FPS, SUB = 60, 2
X0, X1, Y0, Y1 = 64, 1016, 480, 1460      # 12-28: the board fills the width, like the big channels
SIZE = 70
HIT = 60
SPEED = 260

COUNTRIES = [  # code, flag, name, colour for the share bar
    ("IN", "🇮🇳", "INDIA", (1.0, 0.56, 0.16)),
    ("US", "🇺🇸", "USA", (0.24, 0.33, 0.64)),
    ("BR", "🇧🇷", "BRAZIL", (0.1, 0.62, 0.32)),
    ("ID", "🇮🇩", "INDONESIA", (0.86, 0.13, 0.18)),
    ("JP", "🇯🇵", "JAPAN", (0.97, 0.62, 0.68)),
    ("MX", "🇲🇽", "MEXICO", (0.0, 0.42, 0.33)),
    ("DE", "🇩🇪", "GERMANY", (0.22, 0.22, 0.24)),
    ("GB", "🇬🇧", "UK", (0.52, 0.2, 0.45)),
]
N = len(COUNTRIES)

THEME = {"bg": ((0.95, 0.97, 1.0), (0.86, 0.91, 0.98)), "ink": (0.1, 0.14, 0.28), "sub": (0.38, 0.44, 0.58),
         "panel": (0.8, 0.86, 0.95), "dim": (0.95, 0.97, 1.0)}

TITLES = [
    "Country flags battle: which country takes over? Pick yours 👇",
    "8 countries, one arena. Which flag survives? Pick yours 👇",
]


def _simulate(seed, per, limit):
    rng = np.random.default_rng(seed)
    coin = random.Random(seed * 31 + 7)
    # 8 blocks (2 columns x 4 rows); which country gets which block is shuffled
    blocks = [(X0 + (X1 - X0) * (0.25 + 0.5 * c), Y0 + (Y1 - Y0) * (0.125 + 0.25 * r))
              for r in range(4) for c in range(2)]
    order = rng.permutation(N)
    pos, typ = [], []
    gap = HIT + 16
    for k in range(N):
        bx, by = blocks[order[k]]
        cells = [(i, j) for i in range(3) for j in range(2)]
        for i, j in cells[:per]:
            pos.append((bx + (i - 1) * gap + rng.uniform(-6, 6), by + (j - 0.5) * gap + rng.uniform(-6, 6)))
            typ.append(k)
    pos = np.array(pos, float)
    typ = np.array(typ)
    n = len(typ)
    ang = rng.uniform(0, 2 * np.pi, n)
    vel = np.column_stack([np.cos(ang), np.sin(ang)]) * SPEED
    R = HIT / 2
    frames, conv, outs = [], [], []
    alive = set(range(N))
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
                nx, ny = D[i, j] / d
                rel = (vel[i, 0] - vel[j, 0]) * nx + (vel[i, 1] - vel[j, 1]) * ny
                if rel > 0:                              # a real collision (approaching), counted once
                    vel[i, 0] -= rel * nx; vel[i, 1] -= rel * ny
                    vel[j, 0] += rel * nx; vel[j, 1] += rel * ny
                    if typ[i] != typ[j]:
                        w, l = (i, j) if coin.random() < 0.5 else (j, i)
                        typ[l] = typ[w]
                        conv.append((t, int(typ[w]), int(l)))
                push = (HIT - d) / 2
                pos[i] -= (nx * push, ny * push)
                pos[j] += (nx * push, ny * push)
            now = set(typ.tolist())
            for k in sorted(alive - now):
                outs.append((t, k))
            alive = now
            t += dt
        frames.append((pos.copy(), typ.copy()))
        if len(alive) == 1:
            end = t
            break
    return frames, conv, outs, end


def make(out, seed=1, **opts):
    rng = random.Random(seed * 4421 + 3)
    per = int(opts.get("per", 6))
    want = opts.get("winner")
    want_k = next((k for k, c in enumerate(COUNTRIES) if c[0] == str(want).upper()), None) if want else None
    best = None
    for j in range(200 if want_k is not None else 30):
        sub = seed * 1000 + j
        frames, conv, outs, end = _simulate(sub, per, 48)
        if end is None:
            continue
        win = int(frames[-1][1][0])
        if want_k is not None and win != want_k:
            continue
        # about 30-38 s, with the last two countries fighting for a while
        duel = end - (outs[-2][0] if len(outs) >= 2 else 0)
        # and no long mop-up: penalise the time after one flag holds >=85% (Rule 33, 12-22),
        # and reward lead changes so the result isn't obvious from the start
        decided, changes, lead = end, 0, None
        for fi in range(0, len(frames), 15):
            c = np.bincount(frames[fi][1], minlength=N)
            ld = int(c.argmax())
            if c[ld] >= 0.85 * c.sum():
                decided = fi / FPS
                break
            if (c == c[ld]).sum() == 1 and ld != lead:
                changes += lead is not None
                lead = ld
        score = (max(0.0, 20 - end) + max(0.0, end - 28) - 0.3 * min(duel, 8)
                 + 0.6 * max(0.0, end - decided - 4) - 0.4 * min(changes, 4))
        if best is None or score < best[0]:
            best = (score, sub)
        if score <= -3.4:
            break
    if best is None:
        raise SystemExit("no run found for that winner; try another seed")
    sub = best[1]
    frames, conv, outs, end = _simulate(sub, per, 48)
    secs = end
    win = int(frames[-1][1][0])
    dur = secs + 3.0

    penta = [0, 2, 4, 7, 9]
    root = 196.0 * 2 ** (rng.randrange(0, 5) / 12)
    scale = [root * 2 ** (o + penta[j] / 12) for o in range(4) for j in range(5)]
    mix = sound.Mix(dur + 0.5)
    last, step = -1.0, [0] * N
    for t, k, _ in conv:
        if t - last < 0.035:
            continue
        last = t
        f = scale[5 + (k * 2 + [0, 2, 1, 3][step[k] % 4]) % 12]
        step[k] += 1
        mix.add(t, sound.mallet(f, 0.45, 0.2))
    for t, k in outs:
        mix.add(t, sound.bell(scale[2], 2.0, 0.3))
        mix.add(t, sound.whoosh(0.35, 0.12, seed=k))
    for j, iv in enumerate((0, 4, 7, 12)):
        mix.add(secs + 0.05 + j * 0.1, sound.bell(scale[10] * 2 ** (iv / 12), 2.8, 0.38))
    mix.buf = sound.reverb(mix.buf, 1.5, 0.22)
    wav = out[:-4] + ".wav"
    mix.write(wav)

    bg = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
    c0 = cairo.Context(bg)
    g = cairo.LinearGradient(0, 0, 0, H)
    g.add_color_stop_rgb(0, 0.11, 0.14, 0.22); g.add_color_stop_rgb(1, 0.06, 0.08, 0.13)
    c0.set_source(g); c0.paint()
    L.board(c0, X0, Y0, X1, Y1, (0.3, 0.37, 0.52))
    v = Video(out, wav, FPS)
    ctx = v.ctx
    conv_at, ci = {}, 0
    out_at = {k: t for t, k in outs}
    name = lambda k: COUNTRIES[k][2].title().replace("Usa", "USA").replace("Uk", "UK")
    for fi in range(int(dur * FPS)):
        t = fi / FPS
        pos, typ = frames[min(fi, len(frames) - 1)]
        done = t >= secs
        while ci < len(conv) and conv[ci][0] <= t:
            conv_at[conv[ci][2]] = (conv[ci][0], conv[ci][1])
            ci += 1
        ctx.set_source_surface(bg)
        ctx.paint()
        for i in np.argsort(pos[:, 1]):
            x, y = pos[i]
            k = int(typ[i])
            s = SIZE
            c = conv_at.get(i)
            if c and t - c[0] < 0.4:
                age = t - c[0]
                s = SIZE * (1 + 0.35 * math.sin(math.pi * min(1, age / 0.28)))
            emoji(ctx, COUNTRIES[k][1], x, y, s)

        cnt = [int((typ == k).sum()) for k in range(N)]
        # one caption line (who just went out is said here, not over the board), then the counts
        recent = [(ot, k) for k, ot in out_at.items() if 0 <= t - ot < 1.6]
        if done:
            L.caption(ctx, [(f"{name(win)} ", L.GOLD), ("took over.", L.WHITE)])
        elif recent:
            k = max(recent)[1]
            L.caption(ctx, [(f"{name(k)} ", (1, 0.45, 0.42)), ("is out!", L.WHITE)])
        else:
            L.caption(ctx, [("Pick your country. ", L.GOLD), ("Last one wins.", L.WHITE)])
        for k in range(N):                      # one row: flag over its number
            cx = W / 2 + (k - (N - 1) / 2) * 124
            gone = k in out_at and t >= out_at[k]
            if gone:
                ctx.push_group()
            emoji(ctx, COUNTRIES[k][1], cx, 322, 60)
            text(ctx, str(cnt[k]), cx, 410, 50, font=L.FONT, col=L.WHITE)
            if gone:
                ctx.pop_group_to_source()
                ctx.paint_with_alpha(0.25)
        if done:
            ts = t - secs
            L.dim(ctx, X0, Y0, X1, Y1, min(0.72, ease(ts / 0.35) * 0.72))
            L.result(ctx, ts, lambda c, x, y, s: emoji(c, COUNTRIES[win][1], x, y, s),
                     f"{COUNTRIES[win][2]} WINS", "", "did your country win?", y=660)
        v.emit()
    v.close()
    return {
        "length_s": round(dur, 2),
        "params": {"per": per, "sub": sub, "winner": COUNTRIES[win][0], "secs": round(secs, 2),
                   "captures": len(conv), "out_order": [COUNTRIES[k][0] for _, k in outs]},
        "title": rng.choice(TITLES),
        "tags": ["satisfying", "country flags", "flag battle", "simulation", "countryballs", "pick your country", "asmr"],
        "hashtags": "#shorts #satisfying #flags #simulation #countries",
    }
