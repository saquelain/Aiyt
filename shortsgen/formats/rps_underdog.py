"""Rock Paper Scissors: the underdog (12-28, from outside research: "1 Paper vs 44 Pieces" got
14.2M views, "Pick one. Last one left wins" / "ONLY 1 PAIR LEFT!" 2.1M in 13 s).

ONE piece of one kind starts in the middle against 44 of the other two kinds, all scattered over
the board. Same fair physics as `rps_battle` (straight lines, mirror-angle wall bounces,
equal-mass billiard collisions, the loser of a touch turns into the winner's kind). Sub-seeds
are only *searched* for a run where the lone piece's kind ends up winning (never steered). Drama
is said on screen: "ONLY 1 SCISSORS LEFT!" whenever a kind is down to one, and the end card
"IT STARTED WITH ONE · 1 paper beat 44". Pieces are drawn as cartoon characters with eyes
(the big channels' look), not emoji. About 15-25 s."""
import math
import random
from functools import lru_cache

import cairo
import numpy as np

from .. import sound
from ..canvas import Video, W, H, text, pop_scale, ease, rrect

FPS, SUB = 60, 2
X0, X1, Y0, Y1 = 64, 1016, 410, 1460
HIT = 64
SIZE = 86
SPEED = 250
BEATS = np.array([2, 0, 1])            # rock beats scissors, paper beats rock, scissors beat paper
NAMES = ["ROCK", "PAPER", "SCISSORS"]
PLURAL = ["rocks", "papers", "scissors"]
COLS = [(0.62, 0.6, 0.66), (0.96, 0.96, 0.98), (0.93, 0.33, 0.45)]
FONT = "Inter Display"
BG = ((0.12, 0.19, 0.19), (0.09, 0.15, 0.15))
BOARD = (0.33, 0.49, 0.44)
WHITE = (1, 1, 1)
RED = (1, 0.42, 0.4)
GOLD = (1, 0.84, 0.3)


def _eyes(ctx, x, y, r, gap, look=(0.25, 0.1), angry=False):
    for sx in (-1, 1):
        cx = x + sx * gap
        ctx.new_path()
        ctx.save(); ctx.translate(cx, y); ctx.scale(1, 1.15); ctx.arc(0, 0, r, 0, 2 * math.pi); ctx.restore()
        ctx.set_source_rgb(1, 1, 1); ctx.fill_preserve()
        ctx.set_source_rgb(0.1, 0.1, 0.12); ctx.set_line_width(r * 0.22); ctx.stroke()
        ctx.new_path(); ctx.arc(cx + look[0] * r, y + look[1] * r, r * 0.5, 0, 2 * math.pi)
        ctx.set_source_rgb(0.08, 0.08, 0.1); ctx.fill()
        ctx.new_path(); ctx.arc(cx + look[0] * r - r * 0.18, y + look[1] * r - r * 0.2, r * 0.16, 0, 2 * math.pi)
        ctx.set_source_rgb(1, 1, 1); ctx.fill()
        if angry:
            ctx.new_path(); ctx.move_to(cx - sx * r * 1.1, y - r * 1.55); ctx.line_to(cx + sx * r * 0.9, y - r * 1.05)
            ctx.set_line_width(r * 0.38); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            ctx.set_source_rgb(0.1, 0.1, 0.12); ctx.stroke()


@lru_cache(maxsize=None)
def sprite(kind, px=SIZE * 2):
    """A cartoon piece with eyes on a transparent square of px pixels."""
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, px, px)
    c = cairo.Context(s)
    k = px / 100
    c.scale(k, k)
    c.set_line_join(cairo.LINE_JOIN_ROUND)
    ink = (0.1, 0.1, 0.12)
    if kind == 0:                                   # rock: lumpy grey stone
        pts = [(50, 10), (74, 16), (90, 38), (88, 66), (70, 86), (40, 90), (16, 74), (10, 46), (24, 20)]
        c.move_to(*pts[0])
        for i in range(1, len(pts) + 1):
            a, b = pts[i - 1], pts[i % len(pts)]
            c.curve_to(a[0] + (b[0] - a[0]) * 0.3, a[1] + (b[1] - a[1]) * 0.3 - 3,
                       b[0] - (b[0] - a[0]) * 0.3, b[1] - (b[1] - a[1]) * 0.3 - 3, b[0], b[1])
        c.close_path()
        g = cairo.LinearGradient(0, 10, 0, 90)
        g.add_color_stop_rgb(0, 0.72, 0.7, 0.76); g.add_color_stop_rgb(1, 0.48, 0.46, 0.53)
        c.set_source(g); c.fill_preserve()
        c.set_source_rgb(*ink); c.set_line_width(5); c.stroke()
        for x, y, r in ((30, 66, 4), (66, 30, 3), (70, 70, 3.5)):
            c.new_path(); c.arc(x, y, r, 0, 2 * math.pi); c.set_source_rgba(0.3, 0.28, 0.34, 0.6); c.fill()
        _eyes(c, 50, 46, 10, 15, angry=True)
    elif kind == 1:                                 # paper: a sheet with a folded corner
        c.move_to(20, 10); c.line_to(66, 10); c.line_to(82, 26); c.line_to(82, 90); c.line_to(20, 90); c.close_path()
        c.set_source_rgb(0.99, 0.99, 1); c.fill_preserve()
        c.set_source_rgb(*ink); c.set_line_width(5); c.stroke()
        c.move_to(66, 10); c.line_to(66, 26); c.line_to(82, 26); c.close_path()
        c.set_source_rgb(0.82, 0.85, 0.9); c.fill_preserve(); c.set_source_rgb(*ink); c.set_line_width(4); c.stroke()
        for y in (68, 76):
            c.move_to(32, y); c.line_to(70, y); c.set_source_rgba(0.55, 0.65, 0.85, 0.8); c.set_line_width(3); c.stroke()
        _eyes(c, 51, 44, 10, 14)
    else:                                           # scissors: two long blades crossing, two handle rings with eyes
        for sx in (-1, 1):
            c.move_to(50 - sx * 6, 62); c.curve_to(50 - sx * 2, 40, 50 + sx * 8, 18, 50 + sx * 22, 2)
            c.curve_to(50 + sx * 24, 14, 50 + sx * 14, 40, 50 + sx * 6, 62); c.close_path()
            g = cairo.LinearGradient(40, 0, 60, 0)
            g.add_color_stop_rgb(0, 0.95, 0.96, 0.98); g.add_color_stop_rgb(1, 0.7, 0.73, 0.8)
            c.set_source(g); c.fill_preserve()
            c.set_source_rgb(*ink); c.set_line_width(4.5); c.stroke()
        for sx in (-1, 1):
            c.new_path(); c.arc(50 + sx * 17, 78, 14, 0, 2 * math.pi)
            c.set_source_rgb(*COLS[2]); c.fill_preserve(); c.set_source_rgb(*ink); c.set_line_width(5); c.stroke()
            c.new_path(); c.arc(50 + sx * 17, 78, 6, 0, 2 * math.pi); c.set_source_rgb(*BOARD); c.fill()
        c.new_path(); c.arc(50, 60, 5.5, 0, 2 * math.pi); c.set_source_rgb(0.85, 0.7, 0.3); c.fill_preserve()
        c.set_source_rgb(*ink); c.set_line_width(2.5); c.stroke()
        _eyes(c, 50, 36, 8, 10, angry=True)
    return s


def _simulate(seed, under, n_other, limit):
    """Same physics as rps_battle._simulate; only the start differs (scattered, the lone piece
    in the middle)."""
    rng = np.random.default_rng(seed)
    R = HIT / 2
    pos = [((X0 + X1) / 2, (Y0 + Y1) / 2)]
    typ = [under]
    others = [k for k in range(3) if k != under]
    kinds = [others[i % 2] for i in range(n_other)]
    rng.shuffle(kinds)
    while len(pos) < n_other + 1:
        p = (rng.uniform(X0 + R, X1 - R), rng.uniform(Y0 + R, Y1 - R))
        if all(math.hypot(p[0] - q[0], p[1] - q[1]) > HIT + 26 for q in pos) and \
                math.hypot(p[0] - pos[0][0], p[1] - pos[0][1]) > 190:
            pos.append(p)
            typ.append(kinds[len(pos) - 2])
    pos = np.array(pos, float)
    typ = np.array(typ)
    n = len(typ)
    ang = rng.uniform(0, 2 * np.pi, n)
    vel = np.column_stack([np.cos(ang), np.sin(ang)]) * SPEED
    frames, conv = [], []
    dt = 1 / (FPS * SUB)
    t, end = 0.0, None
    while t < limit:
        for _ in range(SUB):
            pos += vel * dt
            for ax, lo, hi in ((0, X0 + R, X1 - R), (1, Y0 + R, Y1 - R)):
                m = pos[:, ax] < lo
                pos[m, ax] = 2 * lo - pos[m, ax]; vel[m, ax] = np.abs(vel[m, ax])
                m = pos[:, ax] > hi
                pos[m, ax] = 2 * hi - pos[m, ax]; vel[m, ax] = -np.abs(vel[m, ax])
            D = pos[None, :, :] - pos[:, None, :]
            dist = np.hypot(D[..., 0], D[..., 1])
            ii, jj = np.nonzero(np.triu(dist < HIT, 1))
            for i, j in zip(ii, jj):
                d = max(dist[i, j], 1e-6)
                nx, ny = D[i, j] / d
                rel = (vel[i, 0] - vel[j, 0]) * nx + (vel[i, 1] - vel[j, 1]) * ny
                if rel > 0:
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


def _story(frames, under):
    """Per-frame counts, and the moments a kind is down to its last piece ("ONLY 1 X LEFT!")."""
    cnt = [np.bincount(ft, minlength=3) for _, ft in frames]
    lows = []
    for k in range(3):
        prev = None
        for fi, c in enumerate(cnt):
            if c[k] == 1 and prev is not None and prev > 1:
                lows.append((fi, k))
            prev = c[k]
    return cnt, sorted(lows)


def make(out, seed=1, n=44, under=None, **_):
    seed = int(seed)
    rng = random.Random(seed * 7121 + 3)
    under = int(under) if under is not None else seed % 3
    n = int(n)
    best = None
    for j in range(400):
        sub = seed * 1000 + j
        frames, conv, end = _simulate(sub, under, n, 32)
        if end is None or frames[-1][1][0] != under:
            continue
        cnt, lows = _story(frames, under)
        secs = len(frames) / FPS
        u = [c[under] for c in cnt]
        # drama: the underdog gets low again after growing, and other kinds hit their last piece
        peak = np.maximum.accumulate(u)
        dip = bool(np.any((np.array(u) <= 2) & (peak >= 6)))
        score = abs(secs - 19) * 0.6 - 3 * dip - 1.2 * min(len(lows), 3)
        if best is None or score < best[0]:
            best = (score, sub)
        if best[0] < -6 and j > 60:
            break
    if best is None:
        raise SystemExit(f"rps_underdog: no run where the lone {NAMES[under].lower()} wins in 400 sub-seeds")
    sub = best[1]
    frames, conv, end = _simulate(sub, under, n, 32)
    secs = len(frames) / FPS
    cnt, lows = _story(frames, under)
    dur = secs + 3.4

    # sound: winner's voice per capture, a heartbeat-ish thud when a kind is down to one, a chord at the end
    root = 196.0 * 2 ** (rng.randrange(0, 5) / 12)
    penta = [0, 2, 4, 7, 9]
    scale = [root * 2 ** (o + penta[j] / 12) for o in range(3) for j in range(5)]
    mix = sound.Mix(dur + 0.5)
    last, step = -1.0, 0
    for t, k, _ in conv:
        if t - last < 0.035:
            continue
        last, step = t, step + 1
        f = scale[(step * 2 + k * 3) % 10 + (0 if k == 0 else 3)]
        if k == 0:
            mix.add(t, sound.mallet(f / 2, 0.5, 0.3))
        elif k == 1:
            mix.add(t, sound.bell(f, 1.0, 0.22))
        else:
            mix.add(t, sound.tone(f * 2, 0.18, 0.16, decay=24, harmonics=(1, 0.5, 0.3)))
    for fi, k in lows:
        mix.add(fi / FPS, sound.kick(0.5)); mix.add(fi / FPS + 0.22, sound.kick(0.35))
    for j, iv in enumerate((0, 4, 7, 12)):
        mix.add(secs + 0.05 + j * 0.09, sound.bell(scale[5] * 2 ** (iv / 12), 2.6, 0.35))
    mix.buf = sound.reverb(mix.buf, 1.5, 0.22)
    wav = out[:-4] + ".wav"
    mix.write(wav)

    bg = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
    c0 = cairo.Context(bg)
    g = cairo.LinearGradient(0, 0, 0, H)
    g.add_color_stop_rgb(0, *BG[0]); g.add_color_stop_rgb(1, *BG[1])
    c0.set_source(g); c0.paint()
    rrect(c0, X0 - 14, Y0 - 14, X1 - X0 + 28, Y1 - Y0 + 28, 22)
    c0.set_source_rgb(*BOARD); c0.fill()
    c0.set_source_rgba(1, 1, 1, 0.07); c0.set_line_width(2)          # a soft grid, like the big channels' boards
    for x in range(X0 + 68, X1, 68):
        c0.move_to(x, Y0 - 14); c0.line_to(x, Y1 + 14)
    for y in range(Y0 + 68, Y1, 68):
        c0.move_to(X0 - 14, y); c0.line_to(X1 + 14, y)
    c0.stroke()
    rrect(c0, X0 - 14, Y0 - 14, X1 - X0 + 28, Y1 - Y0 + 28, 22)
    c0.set_source_rgba(0, 0, 0, 0.25); c0.set_line_width(6); c0.stroke()

    def rich(parts, y, size):
        """One caption line, some words coloured (e.g. "1 rock" in gold), centred."""
        ctx.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(size)
        ws = [ctx.text_extents(p).x_advance for p, _ in parts]
        k = min(1, 960 / sum(ws))
        x = W / 2 - sum(ws) * k / 2
        for (p, col), w in zip(parts, ws):
            text(ctx, p, x, y, size * k, font=FONT, col=col, align="left", max_w=4000)
            x += w * k

    def piece(k, x, y, s):
        sp = sprite(k)
        ctx.save(); ctx.translate(x - s / 2, y - s / 2); ctx.scale(s / sp.get_width(), s / sp.get_width())
        ctx.set_source_surface(sp, 0, 0); ctx.paint(); ctx.restore()

    v = Video(out, wav, FPS)
    ctx = v.ctx
    conv_at, ci = {}, 0
    low_at = {fi: k for fi, k in lows}
    banner = None
    name_u = NAMES[under].lower()
    for fi in range(int(dur * FPS)):
        t = fi / FPS
        f = min(fi, len(frames) - 1)
        pos, typ = frames[f]
        c = cnt[f]
        done = fi >= len(frames)
        while ci < len(conv) and conv[ci][0] <= t:
            conv_at[conv[ci][2]] = (conv[ci][0], conv[ci][1]); ci += 1
        if fi in low_at and fi > FPS * 2.6:
            banner = (fi, low_at[fi])
        ctx.set_source_surface(bg); ctx.paint()

        # pieces (the lone underdog glows softly until its side has 4); nothing is drawn over the fight
        for i in np.argsort(pos[:, 1]):
            x, y = pos[i]
            k = int(typ[i])
            s = SIZE
            cv = conv_at.get(i)
            if cv and t - cv[0] < 0.4:
                age = t - cv[0]
                s = SIZE * (1 + 0.35 * math.sin(math.pi * min(1, age / 0.28)))
            if i == 0 and typ[0] == under and c[under] < 4 and not done:
                gl = cairo.RadialGradient(x, y, 0, x, y, SIZE)
                gl.add_color_stop_rgba(0, 1, 0.95, 0.6, 0.55); gl.add_color_stop_rgba(1, 1, 0.95, 0.6, 0)
                ctx.set_source(gl); ctx.arc(x, y, SIZE, 0, 2 * math.pi); ctx.fill()
            piece(k, x, y, s)

        # the one caption line at the top; drama is said here, never over the board
        if done:
            rich([("IT STARTED WITH ", WHITE), ("ONE", GOLD)], 250, 74)
        elif banner and fi - banner[0] < 150 and c[banner[1]] == 1:      # only while it is true
            bk = banner[1]
            rich([("ONLY 1 ", WHITE), (f"{NAMES[bk]} LEFT!", GOLD if bk == under else RED)], 250, 74)
        elif t < 2.6:
            rich([(f"1 {name_u}", GOLD), (f" vs {n}. Can it win?", WHITE)], 250, 70)
        else:
            rich([("Pick one. ", GOLD), ("Last one left wins.", WHITE)], 250, 70)
        # counts: icon x number, plain
        for k in range(3):
            cx = W / 2 + (k - 1) * 300
            piece(k, cx - 46, 330, 70)
            text(ctx, f"{int(c[k])}", cx + 2, 352, 60, font=FONT, col=GOLD if k == under else WHITE, align="left")

        if done:   # the fight is over: the result on the board, like the big channels
            ts = t - secs
            rrect(ctx, X0 - 14, Y0 - 14, X1 - X0 + 28, Y1 - Y0 + 28, 22)
            ctx.set_source_rgba(0.05, 0.09, 0.09, min(0.72, ease(ts / 0.35) * 0.72)); ctx.fill()
            kk = pop_scale(ts - 0.1, 0.35)
            if kk > 0.05:
                sp = sprite(under, 360)
                sz = 300 * kk
                ctx.save(); ctx.translate(W / 2 - sz / 2, 640); ctx.scale(sz / sp.get_width(), sz / sp.get_width())
                ctx.set_source_surface(sp, 0, 0); ctx.paint(); ctx.restore()
                text(ctx, f"{NAMES[under]} {'WIN' if under == 2 else 'WINS'}", W / 2, 1080, 110 * kk, font=FONT, col=GOLD,
                     outline=8, outline_col=(0, 0, 0))
            k2 = pop_scale(ts - 0.5, 0.35)
            if k2 > 0.05:
                text(ctx, f"1 {name_u} beat {n} pieces", W / 2, 1170, 56 * k2, font=FONT, col=WHITE)
            k3 = pop_scale(ts - 1.1, 0.35)
            if k3 > 0.05:
                text(ctx, "did you think it could win?", W / 2, 1270, 42 * k3, font=FONT, col=(0.82, 0.9, 0.86), bold=False)
        v.emit()
    v.close()
    return {
        "length_s": round(dur, 2),
        "params": {"under": NAMES[under], "n": n, "sub": sub, "secs": round(secs, 2), "captures": len(conv),
                   "last_piece_moments": len(lows)},
        "title": f"Rock Paper Scissors: 1 {NAMES[under].title()} vs {n} Pieces {['🪨', '📄', '✂️'][under]}",
        "tags": ["rock paper scissors", "simulation", "satisfying", "underdog", "1 vs 44", "battle simulation"],
        "hashtags": "#shorts #rockpaperscissors #simulation #satisfying",
    }
