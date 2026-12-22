"""Pause at the total eclipse: a dark moon crosses a glowing sun once per level, faster each
level, from a new direction every time. Exactly one frame per level has the moon centred on
the sun: the sky goes dark, stars come out and the corona flares. A cousin of stop_ring /
stop_bar with the same dark look, bold challenge text and single moving element (Rule 20).
Added 12-22."""
import math
import random

import cairo

from .. import sound
from ..canvas import Video, bg, circle, rrect, text, W, H

TITLES = ["Only 1 in 1000 can pause at the total eclipse 🌑 (level 3 is impossible)"]

CX, CY, R = W / 2, 975, 215
RM = R + 3                    # the moon only just covers the sun, so one frame off shows a sliver
PASSES = [2.3, 1.4, 0.9]      # seconds per crossing
GAP = 0.35


def _radial(ctx, x, y, r0, r1, stops):
    g = cairo.RadialGradient(x, y, r0, x, y, r1)
    for o, c in stops:
        g.add_color_stop_rgba(o, *c)
    ctx.set_source(g)
    ctx.arc(x, y, r1, 0, 2 * math.pi)
    ctx.fill()


def make(out, seed=1, **opts):
    rng = random.Random(seed)
    fps = 30
    passes = [float(s) for s in opts.get("passes", ",".join(map(str, PASSES))).split(",")]
    levels, t0 = [], 0.4
    side = rng.choice([0, 1])
    for i, d in enumerate(passes):
        n = round(d * fps)
        before, after = rng.uniform(460, 760), rng.uniform(470, 620)   # px from the sun's centre
        k = round(n * before / (before + after))
        ang = math.radians(rng.uniform(-16, 16)) + math.pi * ((side + i) % 2)
        levels.append(dict(s=round(t0 * fps), lv=i + 1, k=k, n=n, v=before / k, ang=ang))
        t0 += d + GAP
    run = t0
    dur = run + 1.8

    mix = sound.Mix(dur)
    mix.add(0, sound.beat(dur, bpm=116, seed=seed, vol=0.5))
    for L in levels:
        mix.add(L["s"] / fps, sound.whoosh(min(0.4, L["n"] / fps), seed=seed + L["lv"]))
        mix.add((L["s"] + L["k"]) / fps, sound.bell(523.25 * 1.25 ** (L["lv"] - 1), 1.2, 0.3))
    mix.add(run, sound.buzz())
    wav = out[:-4] + ".wav"
    mix.write(wav)

    stars = [(rng.uniform(20, W - 20), rng.uniform(40, H - 40), rng.uniform(1.2, 3.4)) for _ in range(150)]
    rays = [(rng.uniform(0, 2 * math.pi), rng.uniform(110, 260), rng.uniform(0.05, 0.13)) for _ in range(34)]
    craters = [(rng.uniform(0, 2 * math.pi), rng.uniform(0.1, 0.78) * RM, rng.uniform(14, 36)) for _ in range(11)]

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
        if end:                                   # parked as a crescent: never an empty ending
            off, ang = -150.0, math.radians(-28)
        else:
            off = (min(max(j, 0), cur["n"]) - cur["k"]) * cur["v"]
            ang = cur["ang"]
        mx, my = CX + off * math.cos(ang), CY + off * math.sin(ang)

        bg(ctx, (0.01, 0.01, 0.035) if hit else (0.04, 0.03, 0.09))
        for x, y, r in stars:
            circle(ctx, x, y, r * (1.3 if hit else 1), (1, 1, 1), 0.95 if hit else 0.22)

        if hit:      # corona
            for a, ln, w in rays:
                ctx.move_to(CX + R * math.cos(a - w), CY + R * math.sin(a - w))
                ctx.line_to(CX + (R + ln) * math.cos(a), CY + (R + ln) * math.sin(a))
                ctx.line_to(CX + R * math.cos(a + w), CY + R * math.sin(a + w))
                ctx.set_source_rgba(0.85, 0.93, 1, 0.3)
                ctx.fill()
            _radial(ctx, CX, CY, R, R + 200, [(0, (1, 1, 1, 0.95)), (0.12, (0.85, 0.93, 1, 0.6)),
                                              (1, (0.6, 0.75, 1, 0))])
        else:        # sun
            _radial(ctx, CX, CY, R * 0.9, R + 210, [(0, (1, 0.65, 0.15, 0.6)), (1, (1, 0.45, 0.1, 0))])
            _radial(ctx, CX, CY, 0, R, [(0, (1, 0.97, 0.75, 1)), (0.7, (1, 0.83, 0.3, 1)),
                                        (1, (1, 0.6, 0.12, 1))])
        # moon: near-black disc with faint craters and a thin rim so it reads against the sky
        circle(ctx, mx, my, RM, (0.075, 0.075, 0.12))
        for a, d, r in craters:
            r = min(r, RM - d - 6)
            circle(ctx, mx + d * math.cos(a), my + d * math.sin(a), r, (0.12, 0.12, 0.18))
        ctx.new_path()
        ctx.arc(mx, my, RM - 1.5, 0, 2 * math.pi)
        ctx.set_line_width(3)
        ctx.set_source_rgba(*((1, 1, 1, 0.95) if hit else (0.5, 0.52, 0.68, 0.9)))
        ctx.stroke()

        text(ctx, "COMMENT YOUR LEVEL" if end else "PAUSE AT THE TOTAL ECLIPSE", W / 2, 330, 76,
             col=gold if end else (1, 1, 1), outline=8, max_w=W - 120)
        text(ctx, f"LEVEL {cur['lv']}", W / 2, 490, 140, col=gold, outline=12)
        dots = "".join("●" if i < cur["lv"] else "○" for i in range(len(levels)))
        text(ctx, dots, W / 2, 600, 56, col=gold, outline=4)

        if end:
            rrect(ctx, 120, 1375, W - 240, 120, 36)
            ctx.set_source_rgba(1, 0.25, 0.3, 0.9)
            ctx.fill()
            text(ctx, "Which level did you get?", W / 2, 1455, 58, outline=6, max_w=W - 320)
        elif hit:
            text(ctx, "TOTAL ECLIPSE!", CX, 1440, 100, col=(0.85, 0.95, 1), outline=8)
        else:
            text(ctx, "only 1 frame per level is perfect", W / 2, 1440, 46, col=(0.78, 0.78, 0.85),
                 outline=4)
        v.emit()
    v.close()
    return {
        "length_s": round(dur, 1),
        "params": {"passes": passes, "hit_frames": [L["s"] + L["k"] for L in levels],
                   "px_per_frame": [round(L["v"], 1) for L in levels]},
        "title": rng.choice(TITLES),
        "tags": ["total eclipse", "pause challenge", "reaction test", "reflex test", "eclipse",
                 "timing challenge", "moon and sun"],
        "hashtags": "#shorts #challenge #eclipse #pausechallenge #reactiontest",
    }
