"""New Year pause challenge: a tear-off desk calendar flips through the days around New Year, once
per level. "1 JAN" is up for 3, 2, then 1 frame; on it the page turns gold and "2027!" lights up.
Built on stop_year (1.5k views / 39 likes in 17h) with its own look: a paper page, red header,
dates instead of years. Seasonal, added 12-28: only until about 01-02."""
import datetime
import math
import random

from .. import sound
from ..canvas import Video, bg, circle, hsv, rrect, text, W, H
from .stop_rocket import _burst
from .stop_star import _glow

FPS = 30
HOLDS = [3, 2, 1]        # frames each day stays up, per level
SECS = [2.5, 2.4, 2.2]   # about how long each level runs
GAP = 0.4
GOLD = (1, 0.85, 0.2)
HUES = [0.47, 0.13, 0.93]
MONTHS = "JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split()
X0, X1, Y0, Y1 = 215, 865, 640, 1310     # the page


def _page(ctx, day, hit, end):
    # the stack of pages under the top one
    for k in (3, 2, 1):
        rrect(ctx, X0 + 6 * k, Y0 + 12 * k, X1 - X0 - 12 * k, Y1 - Y0, 34)
        ctx.set_source_rgb(*[0.62 + 0.08 * (3 - k)] * 3)
        ctx.fill()
    rrect(ctx, X0, Y0, X1 - X0, Y1 - Y0, 34)
    ctx.set_source_rgb(*((1, 0.93, 0.62) if hit else (0.97, 0.96, 0.93)))
    ctx.fill()
    # header
    ctx.save()
    rrect(ctx, X0, Y0, X1 - X0, Y1 - Y0, 34)
    ctx.clip()
    ctx.rectangle(X0, Y0, X1 - X0, 190)
    ctx.set_source_rgb(*((0.93, 0.62, 0.05) if hit else (0.86, 0.16, 0.2)))
    ctx.fill()
    ctx.restore()
    for x in (X0 + 150, X1 - 150):       # binding rings
        circle(ctx, x, Y0 + 28, 17, (0.12, 0.05, 0.08))
        rrect(ctx, x - 9, Y0 - 42, 18, 74, 9)
        ctx.set_source_rgb(0.78, 0.8, 0.86)
        ctx.fill()
    ink = (0.55, 0.3, 0) if hit else (0.13, 0.13, 0.2)
    text(ctx, "???" if end else MONTHS[day.month - 1], W / 2, Y0 + 158, 130, max_w=X1 - X0 - 80)
    text(ctx, "?" if end else str(day.day), W / 2, Y0 + 545, 400, col=ink, max_w=X1 - X0 - 60)


def make(out, seed=1, **opts):
    rng = random.Random(seed)
    year = int(opts.get("year", 2027))
    goal = datetime.date(year, 1, 1)
    holds = [int(s) for s in opts.get("holds", ",".join(map(str, HOLDS))).split(",")]
    levels, f = [], round(0.4 * FPS)
    for i, hold in enumerate(holds):
        n = round(SECS[min(i, len(SECS) - 1)] * FPS / hold)      # how many days the level shows
        k = round(n * rng.uniform(0.66, 0.8))                    # index of 1 January
        levels.append(dict(lv=i + 1, s=f, hold=hold, n=n, k=k))
        f += n * hold + round(GAP * FPS)
    run = f
    total = run + round(1.8 * FPS)
    dur = total / FPS

    mix = sound.Mix(dur)
    mix.add(0, sound.beat(dur, bpm=122, seed=seed, vol=0.5))
    for L in levels:
        hit_t = (L["s"] + L["k"] * L["hold"]) / FPS
        for q in range(0, L["n"], max(1, round(4 / L["hold"]))):
            mix.add((L["s"] + q * L["hold"]) / FPS, sound.tick(0.16))
        mix.add(hit_t, sound.bell(659.25 * 1.25 ** (L["lv"] - 1), 1.2, 0.3))
        mix.add(hit_t, sound.kick(0.6))
    mix.add(run / FPS, sound.buzz())
    wav = out[:-4] + ".wav"
    mix.write(wav)

    snow = [(rng.uniform(0, W), rng.uniform(0, H), rng.uniform(2, 5), rng.uniform(40, 110), rng.uniform(0, 6.28))
            for _ in range(90)]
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
        day = goal + datetime.timedelta(days=q - cur["k"])
        hit = not end and day == goal
        col = hsv(HUES[(cur["lv"] - 1) % 3], 0.5, 1)

        bg(ctx, (0.2, 0.09, 0.16) if hit else (0.02, 0.07, 0.11), (0.3, 0.14, 0.1) if hit else (0.03, 0.12, 0.16))
        for sx, sy, r, sp, ph in snow:
            circle(ctx, sx + 14 * math.sin(t * 1.5 + ph), (sy + sp * t) % H, r, (1, 1, 1), 0.28)
        if hit:
            _glow(ctx, W / 2, 970, 640, (1, 0.75, 0.35), 0.45)
            for bx, by, h in ((110, 700, 0.5), (965, 700, 0.85), (110, 1240, 0.95), (965, 1240, 0.12)):
                _burst(ctx, bx, by, 18, 62, 14, h, 6)
        _page(ctx, day, hit, end)

        text(ctx, "COMMENT YOUR LEVEL" if end else "STOP ON 1 JAN", W / 2, 320, 84 if end else 116,
             col=GOLD if end else (1, 1, 1), outline=10, max_w=W - 120)
        text(ctx, f"LEVEL {cur['lv']}", W / 2, 455, 104, col=col, outline=12)
        dots = "".join("●" if i < cur["lv"] else "○" for i in range(len(levels)))
        text(ctx, dots, W / 2, 540, 52, col=col, outline=4)

        if end:
            rrect(ctx, 120, 1372, W - 240, 112, 36)
            ctx.set_source_rgba(0.85, 0.15, 0.2, 0.95)
            ctx.fill()
            text(ctx, "Which level did you get?", W / 2, 1448, 58, outline=6, max_w=W - 320)
        elif hit:
            text(ctx, f"HELLO {year}!", W / 2, 1460, 104, col=GOLD, outline=12, max_w=W - 160)
        else:
            h = cur["hold"]
            text(ctx, f"1 JAN is up for {h} frame{'s' if h > 1 else ''}", W / 2, 1440, 50,
                 col=(0.85, 0.9, 0.95), outline=6, max_w=W - 160)
        v.emit()
    v.close()
    return {
        "length_s": round(dur, 1),
        "params": {"holds": holds, "hit_frames": [L["s"] + L["k"] * L["hold"] for L in levels],
                   "days": [L["n"] for L in levels]},
        "title": "Only 1 in 1000 can stop on 1 January 📅",
        "tags": ["new year", f"new year {year}", f"happy new year {year}", "calendar", "pause challenge",
                 "reaction test", "reflex test", "timing challenge"],
        "hashtags": "#shorts #challenge #newyear #pausechallenge #reactiontest",
    }
