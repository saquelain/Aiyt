"""Stop-in-the-green: a needle sweeps across a bar three times, faster each level.
Each sweep has exactly one frame where the needle sits in a thin green zone.
A cousin of stop_timer (the channel's winner) with a different look."""
import random

from .. import sound
from ..canvas import Video, bg, rrect, text, W

TITLES = [
    "Pause when the line is in the GREEN ⏱️ (level 3 is impossible)",
    "Only 1 in 1000 can stop it in the green 👀",
]

BAR_X0, BAR_X1, BAR_Y, BAR_H = 100, 980, 820, 130
ZONE_W = 16
SWEEPS = [2.4, 1.5, 0.9]      # seconds per left-to-right sweep
GAP = 0.35


def make(out, seed=1, **opts):
    rng = random.Random(seed)
    fps = 30
    sweeps = [float(s) for s in opts.get("sweeps", ",".join(map(str, SWEEPS))).split(",")]
    # timeline: (start, dur, level, hit_frame_offset, zone_x)
    levels, t0 = [], 0.4
    for i, d in enumerate(sweeps):
        n = round(d * fps)
        k = rng.randint(int(n * 0.35), int(n * 0.8))
        zx = BAR_X0 + (BAR_X1 - BAR_X0) * k / n
        levels.append((t0, d, i + 1, k, zx, n))
        t0 += d + GAP
    run = t0
    dur = run + 1.8          # end card: comment ask + follow line
    day = opts.get("day")    # numbered daily series ("GREEN ZONE · DAY 2"): a reason to follow

    mix = sound.Mix(dur)
    mix.add(0, sound.beat(dur, bpm=128, seed=seed, vol=0.55))
    for (s, d, lv, k, zx, n) in levels:
        mix.add(s, sound.whoosh(min(0.4, d), seed=seed + lv))
        for j in range(int(d * 4)):
            mix.add(s + j * 0.25, sound.tick(0.15))
    mix.add(run, sound.buzz())
    wav = out[:-4] + ".wav"
    mix.write(wav)

    v = Video(out, wav, fps)
    ctx = v.ctx
    green = (0.25, 0.95, 0.4)
    for fi in range(int(dur * fps)):
        t = fi / fps
        cur = None
        for L in levels:
            if t >= L[0]:
                cur = L
        if cur is None:
            cur = levels[0]
        s, d, lv, k, zx, n = cur
        j = fi - round(s * fps)              # frame index within this sweep
        if t >= run:
            nx, hit = BAR_X1, False
        elif j < 0:
            nx, hit = BAR_X0, False
        elif j <= n:
            nx, hit = BAR_X0 + (BAR_X1 - BAR_X0) * j / n, j == k
        else:                                # gap after a sweep: needle rests at the end
            nx, hit = BAR_X1, False

        bg(ctx, (0.03, 0.03, 0.06))
        end = t >= run
        if day:
            rrect(ctx, W / 2 - 380, 170, 760, 90, 45)
            ctx.set_source_rgba(0.25, 0.95, 0.4, 0.9)
            ctx.fill()
            text(ctx, f"GREEN ZONE · DAY {day}", W / 2, 232, 52, col=(0.03, 0.03, 0.06), max_w=680)
        text(ctx, "COMMENT YOUR LEVEL" if end else "PAUSE IN THE GREEN", W / 2, 360, 76,
             col=(1, 0.85, 0.2) if end else (1, 1, 1), outline=8)
        text(ctx, f"LEVEL {lv}", W / 2, 520, 150, col=(1, 0.85, 0.2), outline=12)
        dots = "".join("●" if i < lv else "○" for i in range(len(levels)))
        text(ctx, dots, W / 2, 640, 60, col=(1, 0.85, 0.2), outline=4)
        # bar
        rrect(ctx, BAR_X0 - 10, BAR_Y - 10, BAR_X1 - BAR_X0 + 20, BAR_H + 20, 24)
        ctx.set_source_rgba(1, 1, 1, 0.12)
        ctx.fill()
        rrect(ctx, BAR_X0, BAR_Y, BAR_X1 - BAR_X0, BAR_H, 18)
        ctx.set_source_rgb(0.85, 0.2, 0.25)
        ctx.fill()
        ctx.rectangle(zx - ZONE_W / 2, BAR_Y, ZONE_W, BAR_H)
        ctx.set_source_rgb(*green)
        ctx.fill()
        # needle
        ctx.rectangle(nx - 5, BAR_Y - 60, 10, BAR_H + 120)
        ctx.set_source_rgb(*(green if hit else (1, 1, 1)))
        ctx.fill()
        if hit:
            text(ctx, "PERFECT!", W / 2, 1180, 130, col=green, outline=10)
        if t >= run:
            rrect(ctx, 90, 1375, W - 180, 120, 36)
            ctx.set_source_rgba(1, 0.25, 0.3, 0.9)
            ctx.fill()
            text(ctx, "Which level did you get?", W / 2, 1458, 58, outline=6)
            text(ctx, f"new level every day · follow for day {int(day) + 1}" if day
                 else "new challenge every day · follow", W / 2, 1300, 46, col=(0.85, 0.85, 0.9), outline=4)
        else:
            text(ctx, "screenshot it or it didn't happen", W / 2, 1440, 44, col=(0.75, 0.75, 0.8), outline=4)
        v.emit()
    v.close()
    return {
        "length_s": round(dur, 1),
        "params": {"sweeps": sweeps, "day": day, "hits": [round(L[0] + L[3] / fps, 3) for L in levels]},
        "title": (f"Green zone challenge · Day {day}: {len(levels)} levels, can you beat the last one? ⏱️"
                  if day else rng.choice(TITLES)),
        "tags": ["stop in the green", "reaction test", "pause challenge", "reflex test", "challenge",
                 "timing challenge", "try not to"],
        "hashtags": "#shorts #challenge #reactiontest #pausechallenge #timing",
    }
