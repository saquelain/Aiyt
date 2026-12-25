"""New Year pause challenge: a firework rocket flies over a night city once per level, faster each
level, from alternating sides. Exactly one frame per level has it inside the ring: the sky bursts
into "2027". Same skeleton as stop_star (dark look, bold challenge text, one moving element;
Rule 20). Seasonal, added 12-25: only for 12-26 to about 01-02."""
import math
import random

from .. import sound
from ..canvas import Video, bg, circle, hsv, rrect, text, W, H
from .stop_star import _glow

CX, CY, R = W / 2, 930, 84     # the ring (just fits the rocket, so neighbouring frames poke out); the rocket's centre sits here on the hit frame
PASSES = [2.2, 1.4, 0.9]       # seconds per crossing
GAP = 0.35
DX, DY = 0.93, -0.37           # flight direction (rising)
GOLD = (1, 0.85, 0.2)


def _rocket(ctx, x, y, ang, lit):
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(ang)
    ctx.move_to(-52, 0)                                     # stick
    ctx.line_to(-112, 0)
    ctx.set_source_rgb(0.75, 0.55, 0.35)
    ctx.set_line_width(7)
    ctx.stroke()
    rrect(ctx, -52, -21, 78, 42, 8)                         # body
    ctx.set_source_rgb(*((1, 0.45, 0.4) if lit else (0.95, 0.25, 0.3)))
    ctx.fill()
    for q in (-36, -8):
        ctx.rectangle(q, -21, 12, 42)
        ctx.set_source_rgb(1, 1, 1)
        ctx.fill()
    ctx.move_to(22, -29)                                    # nose
    ctx.line_to(66, 0)
    ctx.line_to(22, 29)
    ctx.close_path()
    ctx.set_source_rgb(*GOLD)
    ctx.fill()
    ctx.restore()


def _burst(ctx, x, y, r0, r1, n, hue, width):
    for i in range(n):
        a = 2 * math.pi * i / n
        c = hsv((hue + (i % 3) * 0.06) % 1, 0.6, 1)
        ca, sa = math.cos(a), math.sin(a)
        ctx.move_to(x + r0 * ca, y + r0 * sa)
        ctx.line_to(x + r1 * ca, y + r1 * sa)
        ctx.set_source_rgba(*c, 0.9)
        ctx.set_line_width(width)
        ctx.stroke()
        circle(ctx, x + (r1 + 14) * ca, y + (r1 + 14) * sa, width * 1.1, c)


def make(out, seed=1, **opts):
    rng = random.Random(seed)
    fps = 30
    passes = [float(s) for s in opts.get("passes", ",".join(map(str, PASSES))).split(",")]
    year = str(opts.get("year", 2027))
    levels, t0 = [], 0.4
    side = rng.choice([-1, 1])
    for i, d in enumerate(passes):
        n = round(d * fps)
        before, after = rng.uniform(600, 700), rng.uniform(640, 700)   # px from the ring
        k = round(n * before / (before + after))
        levels.append(dict(s=round(t0 * fps), lv=i + 1, k=k, n=n, v=before / k, dir=side * (-1) ** i))
        t0 += d + GAP
    run = t0
    dur = run + 1.8

    mix = sound.Mix(dur)
    mix.add(0, sound.beat(dur, bpm=124, seed=seed, vol=0.5))
    for L in levels:
        hit_t = (L["s"] + L["k"]) / fps
        mix.add(L["s"] / fps, sound.whoosh(min(0.8, L["n"] / fps), 0.35, seed=seed + L["lv"]))
        mix.add(hit_t, sound.bell(783.99 * 1.25 ** (L["lv"] - 1), 1.2, 0.3))
        mix.add(hit_t, sound.kick(0.6))
    mix.add(run, sound.buzz())
    wav = out[:-4] + ".wav"
    mix.write(wav)

    stars = [(rng.uniform(0, W), rng.uniform(0, 1150), rng.uniform(1.5, 4), rng.uniform(0, 6.28)) for _ in range(90)]
    city, x = [], -20
    while x < W:
        w, h = rng.randint(80, 150), rng.randint(70, 215)
        wins = [(x + 16 + c * 30, 1400 - h + 20 + r * 36, rng.random())
                for c in range((w - 24) // 30) for r in range(max(1, (h - 20) // 36))]
        city.append((x, w, h, wins))
        x += w + 6

    v = Video(out, wav, fps)
    ctx = v.ctx
    for fi in range(int(dur * fps)):
        t = fi / fps
        cur = levels[0]
        for L in levels:
            if fi >= L["s"]:
                cur = L
        j = fi - cur["s"]
        end = t >= run
        hit = not end and j == cur["k"]

        bg(ctx, (0.1, 0.06, 0.24) if hit else (0.03, 0.03, 0.11), (0.2, 0.1, 0.26) if hit else (0.07, 0.05, 0.16))
        for sx, sy, r, ph in stars:
            circle(ctx, sx, sy, r, (1, 1, 1), 0.35 + 0.2 * math.sin(t * 3 + ph))
        if hit:
            _glow(ctx, CX, CY, 620, (1, 0.75, 0.35), 0.45)
            _burst(ctx, CX, CY, 170, 262, 28, 0.08, 9)
            _burst(ctx, 215, 740, 25, 85, 14, 0.5, 6)
            _burst(ctx, 865, 740, 25, 85, 14, 0.85, 6)
        for bx, bw, bh, wins in city:
            ctx.rectangle(bx, 1400 - bh, bw, H)
            ctx.set_source_rgb(*((0.17, 0.13, 0.3) if hit else (0.08, 0.08, 0.19)))
            ctx.fill()
            for wx, wy, p in wins:
                if p < (0.85 if hit else 0.3):
                    ctx.rectangle(wx, wy, 13, 18)
                    ctx.set_source_rgba(1, 0.85, 0.45, 0.95 if hit else 0.45)
                    ctx.fill()

        off = (min(max(j, 0), cur["n"]) - cur["k"]) * cur["v"]
        d = cur["dir"]
        if end:                                      # parked just past the ring
            off = 190
        x, y = CX + d * DX * off, CY + DY * off
        ang = math.atan2(DY, d * DX)
        ctx.set_dash([] if hit else [26, 16])
        circle_col = (0.45, 1, 0.55) if hit else (1, 1, 1)
        ctx.new_path()
        ctx.arc(CX, CY, R, 0, 2 * math.pi)
        ctx.set_source_rgba(*circle_col, 1 if hit else 0.6)
        ctx.set_line_width(12 if hit else 7)
        ctx.stroke()
        ctx.set_dash([])
        if not hit and not end:
            circle(ctx, CX, CY, 9, (1, 1, 1), 0.6)
        for q in range(1, 13):                       # spark trail
            o = off - 95 - q * 17
            jit = 5 * math.sin(fi * 2.1 + q * 1.7)
            circle(ctx, CX + d * DX * o + jit, CY + DY * o - jit, 15 - q, (1, 0.65 + 0.02 * q, 0.25), 0.75 - q * 0.055)
        _glow(ctx, x - d * DX * 60, y - DY * 60, 120, (1, 0.7, 0.3), 0.4)
        _rocket(ctx, x, y, ang, hit)

        text(ctx, "COMMENT YOUR LEVEL" if end else "STOP THE ROCKET IN THE RING", W / 2, 330, 76,
             col=GOLD if end else (1, 1, 1), outline=8, max_w=W - 120)
        text(ctx, f"LEVEL {cur['lv']}", W / 2, 490, 140, col=GOLD, outline=12)
        dots = "".join("●" if i < cur["lv"] else "○" for i in range(len(levels)))
        text(ctx, dots, W / 2, 590, 56, col=GOLD, outline=4)

        if end:
            rrect(ctx, 120, 1375, W - 240, 120, 36)
            ctx.set_source_rgba(0.85, 0.15, 0.2, 0.95)
            ctx.fill()
            text(ctx, "Which level did you get?", W / 2, 1455, 58, outline=6, max_w=W - 320)
        elif hit:
            text(ctx, f"{year}!", CX, 1470, 150, col=GOLD, outline=14)
        else:
            text(ctx, f"only 1 frame per level lights up {year}", W / 2, 1460, 46, col=(0.85, 0.87, 0.95),
                 outline=6, max_w=W - 160)
        v.emit()
    v.close()
    return {
        "length_s": round(dur, 1),
        "params": {"passes": passes, "hit_frames": [L["s"] + L["k"] for L in levels],
                   "px_per_frame": [round(L["v"], 1) for L in levels]},
        "title": f"Only 1 in 1000 can stop the rocket in the ring 🎆 {year}",
        "tags": ["new year", f"new year {year}", "fireworks", "pause challenge", "reaction test", "reflex test",
                 "timing challenge"],
        "hashtags": "#shorts #challenge #newyear #pausechallenge #reactiontest",
    }
