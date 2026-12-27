"""New Year pause challenge: a clock races from about 11:15 past midnight once per level, faster each
level. Exactly one frame per level reads 12:00 with both hands straight up: fireworks and the new
year light up. The readout under the hands shows the same time as the hands, so a paused frame says
how close it was. Same skeleton as stop_rocket (dark look, bold challenge text, one moving element;
Rule 20). Seasonal, added 12-27: only until about 01-02."""
import math
import random

from .. import sound
from ..canvas import Video, bg, circle, hsv, rrect, text, W, H
from .stop_rocket import GOLD, _burst
from .stop_star import _glow

CX, CY, R = W / 2, 985, 335
PASSES = [2.4, 1.5, 0.95]      # seconds per run of about 80 clock minutes
GAP = 0.35


def _hand(ctx, ang, length, width, col, tail=34):
    ctx.new_path()
    ctx.move_to(CX - tail * math.sin(ang), CY + tail * math.cos(ang))
    ctx.line_to(CX + length * math.sin(ang), CY - length * math.cos(ang))
    ctx.set_line_cap(1)
    ctx.set_source_rgb(*col)
    ctx.set_line_width(width)
    ctx.stroke()
    ctx.set_line_cap(0)


def make(out, seed=1, **opts):
    rng = random.Random(seed)
    fps = 30
    passes = [float(s) for s in opts.get("passes", ",".join(map(str, PASSES))).split(",")]
    year = str(opts.get("year", 2027))
    levels, t0 = [], 0.4
    for i, d in enumerate(passes):
        n = round(d * fps)
        before, after = rng.uniform(42, 52), rng.uniform(22, 34)     # clock minutes around midnight
        k = round(n * before / (before + after))
        levels.append(dict(s=round(t0 * fps), lv=i + 1, k=k, n=n, v=before / k))
        t0 += d + GAP
    run = t0
    dur = run + 1.8

    mix = sound.Mix(dur)
    mix.add(0, sound.beat(dur, bpm=124, seed=seed, vol=0.5))
    for L in levels:
        for q in range(0, L["n"], 4):
            mix.add((L["s"] + q) / fps, sound.tick(0.2))
        hit_t = (L["s"] + L["k"]) / fps
        mix.add(hit_t, sound.bell(523.25 * 1.25 ** (L["lv"] - 1), 1.4, 0.35))
        mix.add(hit_t, sound.kick(0.6))
    mix.add(run, sound.buzz())
    wav = out[:-4] + ".wav"
    mix.write(wav)

    stars = [(rng.uniform(0, W), rng.uniform(0, 1500), rng.uniform(1.5, 4), rng.uniform(0, 6.28)) for _ in range(90)]
    v = Video(out, wav, fps)
    ctx = v.ctx
    for fi in range(int(dur * fps)):
        t = fi / fps
        cur = levels[0]
        for L in levels:
            if fi >= L["s"]:
                cur = L
        j = min(max(fi - cur["s"], 0), cur["n"])
        end = t >= run
        hit = not end and j == cur["k"]
        mins = (j - cur["k"]) * cur["v"]             # clock minutes from midnight

        bg(ctx, (0.1, 0.06, 0.24) if hit else (0.03, 0.03, 0.11), (0.2, 0.1, 0.26) if hit else (0.07, 0.05, 0.16))
        for sx, sy, r, ph in stars:
            circle(ctx, sx, sy, r, (1, 1, 1), 0.35 + 0.2 * math.sin(t * 3 + ph))
        if hit:
            _glow(ctx, CX, CY, 640, (1, 0.75, 0.35), 0.5)
            _burst(ctx, 135, 690, 25, 85, 14, 0.5, 6)
            _burst(ctx, 945, 690, 25, 85, 14, 0.85, 6)
        circle(ctx, CX, CY, R, (0.1, 0.1, 0.22) if not hit else (0.24, 0.17, 0.3))
        ctx.new_path()
        ctx.arc(CX, CY, R, 0, 2 * math.pi)
        ctx.set_source_rgb(*(GOLD if hit else (0.85, 0.87, 0.95)))
        ctx.set_line_width(14)
        ctx.stroke()
        for q in range(60):
            a = q * math.pi / 30
            r0 = R - (44 if q % 5 == 0 else 26)
            ctx.move_to(CX + r0 * math.sin(a), CY - r0 * math.cos(a))
            ctx.line_to(CX + (R - 14) * math.sin(a), CY - (R - 14) * math.cos(a))
            ctx.set_source_rgba(1, 1, 1, 0.9 if q % 5 == 0 else 0.35)
            ctx.set_line_width(9 if q % 5 == 0 else 4)
            ctx.stroke()
        for q in (3, 6, 9, 12):
            a = q * math.pi / 6
            text(ctx, str(q), CX + (R - 86) * math.sin(a), CY - (R - 86) * math.cos(a) + 24, 66,
                 col=GOLD if q == 12 else (1, 1, 1), outline=4)
        # digital readout inside the dial, below the centre; whole minutes, 12:00 only on the hit frame
        m = 0 if hit else (min(-1, round(mins)) if mins < 0 else max(1, round(mins)))
        total = (12 * 60 + m) % 720
        clock = f"{(total // 60) or 12}:{total % 60:02d}"
        rrect(ctx, CX - 125, CY + 82, 250, 92, 20)
        ctx.set_source_rgba(0, 0, 0, 0.55)
        ctx.fill()
        text(ctx, clock, CX, CY + 152, 72, col=(0.45, 1, 0.55) if hit else (1, 1, 1),
             font="DejaVu Sans Mono", max_w=220)
        _hand(ctx, mins * math.pi / 360, 140, 22, GOLD if hit else (1, 1, 1))
        _hand(ctx, mins * math.pi / 30, 212, 12, (0.45, 1, 0.55) if hit else hsv(0.98, 0.65, 1))
        circle(ctx, CX, CY, 20, GOLD)

        text(ctx, "COMMENT YOUR LEVEL" if end else "STOP THE CLOCK AT MIDNIGHT", W / 2, 330, 76,
             col=GOLD if end else (1, 1, 1), outline=8, max_w=W - 120)
        text(ctx, f"LEVEL {cur['lv']}", W / 2, 480, 134, col=GOLD, outline=12)
        dots = "".join("●" if i < cur["lv"] else "○" for i in range(len(levels)))
        text(ctx, dots, W / 2, 570, 56, col=GOLD, outline=4)

        if end:
            rrect(ctx, 120, 1375, W - 240, 120, 36)
            ctx.set_source_rgba(0.85, 0.15, 0.2, 0.95)
            ctx.fill()
            text(ctx, "Which level did you get?", W / 2, 1455, 58, outline=6, max_w=W - 320)
        elif hit:
            text(ctx, f"{year}!", CX, 1475, 140, col=GOLD, outline=14)
        else:
            text(ctx, "only 1 frame per level is exactly 12:00", W / 2, 1440, 46, col=(0.85, 0.87, 0.95),
                 outline=6, max_w=W - 160)
        v.emit()
    v.close()
    return {
        "length_s": round(dur, 1),
        "params": {"passes": passes, "hit_frames": [L["s"] + L["k"] for L in levels],
                   "min_per_frame": [round(L["v"], 2) for L in levels]},
        "title": f"Only 1 in 1000 can stop the clock at midnight 🎆 {year}",
        "tags": ["new year", f"new year {year}", "midnight", "countdown", "pause challenge", "reaction test",
                 "reflex test", "timing challenge"],
        "hashtags": "#shorts #challenge #newyear #pausechallenge #reactiontest",
    }
