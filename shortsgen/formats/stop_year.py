"""New Year pause challenge: a big year counter runs through 2027, once per level. Level 1 counts
up slowly, level 2 counts down faster, level 3 rushes up with every year on screen for one frame.
On 2027 the counter turns gold and fireworks open. The hint tells how many frames each level gives.
Same skeleton as stop_levels (big digits, dark look; Rule 20). Seasonal, added 12-26: only until
about 01-02."""
import math
import random

from .. import sound
from ..canvas import Video, bg, circle, hsv, rrect, text, W, H
from .stop_rocket import _burst
from .stop_star import _glow

FPS = 30
HOLDS = [3, 2, 1]        # frames each year stays on screen, per level
SECS = [2.6, 2.5, 2.4]   # about how long each level runs
GAP = 0.4
CY = 900
GOLD = (1, 0.85, 0.2)
HUES = [0.52, 0.38, 0.95]


def make(out, seed=1, **opts):
    rng = random.Random(seed)
    year = int(opts.get("year", 2027))
    holds = [int(s) for s in opts.get("holds", ",".join(map(str, HOLDS))).split(",")]
    levels, f = [], round(0.4 * FPS)
    for i, hold in enumerate(holds):
        n = round(SECS[min(i, len(SECS) - 1)] * FPS / hold)      # how many years the level shows
        k = round(n * rng.uniform(0.68, 0.8))                    # index of the target year
        step = 1 if i % 2 == 0 else -1
        levels.append(dict(lv=i + 1, s=f, hold=hold, n=n, k=k, step=step, first=year - step * k))
        f += n * hold + round(GAP * FPS)
    run = f
    total = run + round(1.8 * FPS)
    dur = total / FPS

    mix = sound.Mix(dur)
    mix.add(0, sound.beat(dur, bpm=126, seed=seed, vol=0.5))
    for L in levels:
        hit_t = (L["s"] + L["k"] * L["hold"]) / FPS
        for q in range(0, L["n"], max(1, round(4 / L["hold"]))):
            mix.add((L["s"] + q * L["hold"]) / FPS, sound.tick(0.16))
        mix.add(hit_t, sound.bell(783.99 * 1.25 ** (L["lv"] - 1), 1.2, 0.3))
        mix.add(hit_t, sound.kick(0.6))
    mix.add(run / FPS, sound.buzz())
    wav = out[:-4] + ".wav"
    mix.write(wav)

    stars = [(rng.uniform(0, W), rng.uniform(0, H), rng.uniform(1.5, 4), rng.uniform(0, 6.28)) for _ in range(110)]
    v = Video(out, wav, FPS)
    ctx = v.ctx
    for fi in range(total):
        t = fi / FPS
        cur = levels[0]
        for L in levels:
            if fi >= L["s"]:
                cur = L
        end = fi >= run
        q = min(max(0, fi - cur["s"]) // cur["hold"], cur["n"] - 1)
        shown = cur["first"] + cur["step"] * q
        hit = not end and shown == year
        col = hsv(HUES[(cur["lv"] - 1) % 3], 0.55, 1)

        bg(ctx, (0.12, 0.07, 0.25) if hit else (0.03, 0.03, 0.1), (0.24, 0.12, 0.2) if hit else (0.07, 0.04, 0.15))
        for sx, sy, r, ph in stars:
            circle(ctx, sx, sy, r, (1, 1, 1), 0.3 + 0.2 * math.sin(t * 3 + ph))
        if hit:
            _glow(ctx, W / 2, CY, 640, (1, 0.75, 0.35), 0.4)
            _burst(ctx, 195, 620, 20, 70, 14, 0.5, 6)
            _burst(ctx, 870, 620, 20, 70, 14, 0.85, 6)
            _burst(ctx, 235, 1235, 22, 70, 14, 0.95, 6)
            _burst(ctx, 835, 1235, 22, 70, 14, 0.12, 6)

        # counter panel
        rrect(ctx, 100, CY - 185, W - 200, 370, 56)
        ctx.set_source_rgba(1, 1, 1, 0.14 if hit else 0.06)
        ctx.fill_preserve()
        ctx.set_source_rgba(*(GOLD if hit else col), 1 if hit else 0.75)
        ctx.set_line_width(12 if hit else 7)
        ctx.stroke()
        text(ctx, "????" if end else str(shown), W / 2, CY + 112, 320, col=GOLD if hit or end else (1, 1, 1),
             outline=18, max_w=W - 260)

        text(ctx, "COMMENT YOUR LEVEL" if end else f"STOP AT {year}", W / 2, 330, 84 if end else 124,
             col=GOLD if end else (1, 1, 1), outline=10, max_w=W - 120)
        text(ctx, f"LEVEL {cur['lv']}", W / 2, 480, 120, col=col, outline=12)
        dots = "".join("●" if i < cur["lv"] else "○" for i in range(len(levels)))
        text(ctx, dots, W / 2, 575, 56, col=col, outline=4)

        if end:
            rrect(ctx, 120, 1345, W - 240, 120, 36)
            ctx.set_source_rgba(0.85, 0.15, 0.2, 0.95)
            ctx.fill()
            text(ctx, "Which level did you get?", W / 2, 1425, 58, outline=6, max_w=W - 320)
        elif hit:
            text(ctx, "HAPPY NEW YEAR!", W / 2, 1430, 100, col=GOLD, outline=12, max_w=W - 160)
        else:
            h = cur["hold"]
            text(ctx, f"{year} is on screen for {h} frame{'s' if h > 1 else ''}", W / 2, 1425, 50,
                 col=(0.85, 0.87, 0.95), outline=6, max_w=W - 160)
        v.emit()
    v.close()
    return {
        "length_s": round(dur, 1),
        "params": {"holds": holds, "hit_frames": [L["s"] + L["k"] * L["hold"] for L in levels],
                   "ranges": [[L["first"], L["first"] + L["step"] * (L["n"] - 1)] for L in levels]},
        "title": f"Only 1 in 1000 can stop at {year} 🎆",
        "tags": ["new year", f"new year {year}", f"happy new year {year}", "pause challenge", "reaction test",
                 "reflex test", "timing challenge"],
        "hashtags": "#shorts #challenge #newyear #pausechallenge #reactiontest",
    }
