"""Christmas pause challenge: a glowing star flies over a dark Christmas tree once per level,
faster each level, from alternating sides. Exactly one frame per level has the star on the
treetop: the tree lights up. Same skeleton as stop_eclipse / stop_ring (dark look, bold
challenge text, one moving element; Rule 20). Seasonal, added 12-23 for Christmas Eve."""
import math
import random

import cairo

from .. import sound
from ..canvas import Video, bg, circle, hsv, rrect, text, W, H

TITLES = ["Only 1 in 1000 can stop the star on top of the tree 🎄"]

CX, TIP = W / 2, 800          # the treetop; the star's centre sits here on the hit frame
PASSES = [2.2, 1.4, 0.9]      # seconds per crossing
GAP = 0.35
# tree tiers: (top y, bottom y, half width at the bottom)
TIERS = [(TIP + 10, 985, 135), (900, 1135, 205), (1035, 1300, 275)]


def _star(ctx, x, y, r, col, alpha=1.0, rot=0.0, line=None):
    ctx.new_path()
    for i in range(10):
        a = rot - math.pi / 2 + i * math.pi / 5
        q = r if i % 2 == 0 else r * 0.45
        ctx.line_to(x + q * math.cos(a), y + q * math.sin(a))
    ctx.close_path()
    ctx.set_source_rgba(*col, alpha)
    if line:
        ctx.set_line_width(line)
        ctx.stroke()
    else:
        ctx.fill()


def _glow(ctx, x, y, r, col, alpha):
    g = cairo.RadialGradient(x, y, 0, x, y, r)
    g.add_color_stop_rgba(0, *col, alpha)
    g.add_color_stop_rgba(1, *col, 0)
    ctx.set_source(g)
    ctx.arc(x, y, r, 0, 2 * math.pi)
    ctx.fill()


def _tree(ctx, lit, lamps, t):
    ctx.rectangle(CX - 32, 1290, 64, 62)
    ctx.set_source_rgb(*((0.45, 0.27, 0.14) if lit else (0.24, 0.15, 0.1)))
    ctx.fill()
    for top, bot, hw in reversed(TIERS):
        ctx.new_path()
        ctx.move_to(CX, top)
        ctx.curve_to(CX + hw * 0.25, top + (bot - top) * 0.55, CX + hw * 0.7, bot - 25, CX + hw, bot)
        ctx.curve_to(CX + hw * 0.5, bot + 24, CX - hw * 0.5, bot + 24, CX - hw, bot)
        ctx.curve_to(CX - hw * 0.7, bot - 25, CX - hw * 0.25, top + (bot - top) * 0.55, CX, top)
        g = cairo.LinearGradient(0, top, 0, bot)
        a, b = ((0.2, 0.75, 0.38), (0.06, 0.42, 0.2)) if lit else ((0.1, 0.33, 0.2), (0.04, 0.17, 0.11))
        g.add_color_stop_rgb(0, *a)
        g.add_color_stop_rgb(1, *b)
        ctx.set_source(g)
        ctx.fill()
    for i, (x, y, hue) in enumerate(lamps):
        c = hsv(hue, 0.75, 1)
        on = 1.0 if lit else 0.3 + 0.12 * math.sin(t * 4 + i * 1.9)
        if lit:
            _glow(ctx, x, y, 46, c, 0.6)
        circle(ctx, x, y, 11, c, on)


def make(out, seed=1, **opts):
    rng = random.Random(seed)
    fps = 30
    passes = [float(s) for s in opts.get("passes", ",".join(map(str, PASSES))).split(",")]
    levels, t0 = [], 0.4
    side = rng.choice([-1, 1])
    for i, d in enumerate(passes):
        n = round(d * fps)
        before, after = rng.uniform(520, 640), rng.uniform(520, 620)   # px from the treetop
        k = round(n * before / (before + after))
        levels.append(dict(s=round(t0 * fps), lv=i + 1, k=k, n=n, v=before / k,
                           dir=side * (-1) ** i, arc=rng.uniform(50, 110)))
        t0 += d + GAP
    run = t0
    dur = run + 1.8

    mix = sound.Mix(dur)
    mix.add(0, sound.beat(dur, bpm=120, seed=seed, vol=0.45))
    for j in range(int(run * 4)):                    # sleigh bells (synthesised, no melody)
        mix.add(j * 0.25, sound.hat(0.10 if j % 2 else 0.16, seed=j))
    for L in levels:
        mix.add(L["s"] / fps, sound.whoosh(min(0.4, L["n"] / fps), seed=seed + L["lv"]))
        mix.add((L["s"] + L["k"]) / fps, sound.bell(783.99 * 1.25 ** (L["lv"] - 1), 1.2, 0.3))
    mix.add(run, sound.buzz())
    wav = out[:-4] + ".wav"
    mix.write(wav)

    snow = [(rng.uniform(0, W), rng.uniform(0, H), rng.uniform(2, 5.5), rng.uniform(60, 150),
             rng.uniform(0, 6.28)) for _ in range(110)]
    lamps = []
    for top, bot, hw in TIERS:
        for row in (0.62, 0.92):
            w = hw * row * 0.72
            m = max(2, round(w * 2 / 78))
            for q in range(m):
                x = CX - w + 2 * w * q / (m - 1)
                lamps.append((x, top + (bot - top) * row + 12 * math.cos((x - CX) / max(w, 1) * 1.5),
                              rng.choice([0.0, 0.13, 0.55, 0.85])))

    v = Video(out, wav, fps)
    ctx = v.ctx
    gold = (1, 0.85, 0.2)
    for fi in range(int(dur * fps)):
        t = fi / fps
        cur = levels[0]
        for L in levels:
            if fi >= L["s"]:
                cur = L
        j = fi - cur["s"]
        end = t >= run
        hit = not end and j == cur["k"]

        bg(ctx, (0.05, 0.08, 0.2) if hit else (0.03, 0.04, 0.12), (0.1, 0.1, 0.22) if hit else (0.05, 0.05, 0.13))
        for x, y, r, sp, ph in snow:
            circle(ctx, x + 18 * math.sin(t + ph), (y + sp * t) % H, r, (1, 1, 1), 0.35)
        # snowy ground
        ctx.new_path()
        ctx.move_to(0, 1355)
        ctx.curve_to(W * 0.3, 1310, W * 0.7, 1335, W, 1350)
        ctx.line_to(W, H)
        ctx.line_to(0, H)
        ctx.close_path()
        ctx.set_source_rgb(*((0.32, 0.36, 0.52) if hit else (0.13, 0.15, 0.26)))
        ctx.fill()
        if hit:
            _glow(ctx, CX, 1050, 520, (1, 0.8, 0.35), 0.35)
        _tree(ctx, hit, lamps, t)

        if not hit:                                  # where the star belongs
            _star(ctx, CX, TIP, 62, (1, 1, 1), 0.4, line=4)
        off = (min(max(j, 0), cur["n"]) - cur["k"]) * cur["v"]
        if end:                                      # parked just off the treetop
            off, x, y = 0, CX + 150, TIP - 40
        else:
            x = CX + cur["dir"] * off
            y = TIP - cur["arc"] * (abs(off) / 560) ** 2
            for q in range(1, 9):                    # comet tail
                o = off - q * 20
                _star(ctx, CX + cur["dir"] * o, TIP - cur["arc"] * (abs(o) / 560) ** 2,
                      50 - q * 5, gold, 0.0 if hit else 0.22 - q * 0.022)
        _glow(ctx, x, y, 240 if hit else 130, (1, 0.9, 0.5), 0.75 if hit else 0.45)
        _star(ctx, x, y, 62, (1, 1, 0.85) if hit else gold)

        text(ctx, "COMMENT YOUR LEVEL" if end else "STOP THE STAR ON THE TREE", W / 2, 330, 76,
             col=gold if end else (1, 1, 1), outline=8, max_w=W - 120)
        text(ctx, f"LEVEL {cur['lv']}", W / 2, 490, 140, col=gold, outline=12)
        dots = "".join("●" if i < cur["lv"] else "○" for i in range(len(levels)))
        text(ctx, dots, W / 2, 590, 56, col=gold, outline=4)

        if end:
            rrect(ctx, 120, 1375, W - 240, 120, 36)
            ctx.set_source_rgba(0.85, 0.15, 0.2, 0.95)
            ctx.fill()
            text(ctx, "Which level did you get?", W / 2, 1455, 58, outline=6, max_w=W - 320)
        elif hit:
            text(ctx, "PERFECT!", CX, 1465, 110, col=(0.45, 1, 0.55), outline=10)
        else:
            text(ctx, "only 1 frame per level is perfect", W / 2, 1450, 46, col=(0.85, 0.87, 0.95), outline=4)
        v.emit()
    v.close()
    return {
        "length_s": round(dur, 1),
        "params": {"passes": passes, "hit_frames": [L["s"] + L["k"] for L in levels],
                   "px_per_frame": [round(L["v"], 1) for L in levels]},
        "title": rng.choice(TITLES),
        "tags": ["christmas", "christmas tree", "pause challenge", "reaction test", "reflex test",
                 "christmas game", "timing challenge"],
        "hashtags": "#shorts #challenge #christmas #pausechallenge #reactiontest",
    }
