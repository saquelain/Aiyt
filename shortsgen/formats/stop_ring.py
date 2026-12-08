"""Stop-in-the-green on a dial: a clock hand spins once per level, faster each level.
Each spin has exactly one frame where the hand sits in a thin green notch on the ring.
A cousin of stop_bar (the channel's widest-reaching Short) with a clock look closer to
stop_timer (the channel's best like rate). Added 12-08."""
import math
import random

from .. import sound
from ..canvas import Video, bg, rrect, text, W

TITLES = [
    "Stop the hand in the GREEN ⏱️ (level 3 is impossible)",
    "Only 1 in 1000 can stop it in the green 👀",
]

CX, CY, R = W / 2, 990, 290
ZONE_DEG = 4.0
SPINS = [2.4, 1.5, 0.95]      # seconds per full turn
GAP = 0.35


def make(out, seed=1, **opts):
    rng = random.Random(seed)
    fps = 30
    spins = [float(s) for s in opts.get("spins", ",".join(map(str, SPINS))).split(",")]
    levels, t0 = [], 0.4
    for i, d in enumerate(spins):
        n = round(d * fps)
        k = rng.randint(int(n * 0.3), int(n * 0.8))
        levels.append((t0, d, i + 1, k, n))
        t0 += d + GAP
    run = t0
    dur = run + 1.8

    mix = sound.Mix(dur)
    mix.add(0, sound.beat(dur, bpm=124, seed=seed, vol=0.55))
    for (s, d, lv, k, n) in levels:
        mix.add(s, sound.whoosh(min(0.4, d), seed=seed + lv))
        for j in range(int(d * 4)):
            mix.add(s + j * 0.25, sound.tick(0.15))
    mix.add(run, sound.buzz())
    wav = out[:-4] + ".wav"
    mix.write(wav)

    v = Video(out, wav, fps)
    ctx = v.ctx
    green = (0.25, 0.95, 0.4)
    gold = (1, 0.85, 0.2)
    for fi in range(int(dur * fps)):
        t = fi / fps
        cur = levels[0]
        for L in levels:
            if t >= L[0]:
                cur = L
        s, d, lv, k, n = cur
        j = fi - round(s * fps)
        zone = 360 * k / n                    # degrees clockwise from 12 o'clock
        end = t >= run
        if end or j > n:
            ang, hit = 360.0, False
        elif j < 0:
            ang, hit = 0.0, False
        else:
            ang, hit = 360 * j / n, j == k

        bg(ctx, (0.04, 0.03, 0.08))
        text(ctx, "COMMENT YOUR LEVEL" if end else "STOP IT IN THE GREEN", W / 2, 330, 76,
             col=gold if end else (1, 1, 1), outline=8)
        text(ctx, f"LEVEL {lv}", W / 2, 490, 140, col=gold, outline=12)
        dots = "".join("●" if i < lv else "○" for i in range(len(levels)))
        text(ctx, dots, W / 2, 600, 56, col=gold, outline=4)

        # dial: outer glow, red ring, green notch
        ctx.set_line_width(70)
        ctx.arc(CX, CY, R, 0, 2 * math.pi)
        ctx.set_source_rgba(1, 1, 1, 0.10)
        ctx.stroke()
        ctx.set_line_width(54)
        ctx.arc(CX, CY, R, 0, 2 * math.pi)
        ctx.set_source_rgb(0.85, 0.2, 0.25)
        ctx.stroke()
        za = math.radians(zone - 90)
        h = math.radians(ZONE_DEG / 2)
        ctx.arc(CX, CY, R, za - h, za + h)
        ctx.set_source_rgb(*green)
        ctx.stroke()
        # hand
        a = math.radians(ang - 90)
        ctx.set_line_width(12)
        ctx.set_line_cap(1)  # round
        ctx.move_to(CX, CY)
        ctx.line_to(CX + (R + 40) * math.cos(a), CY + (R + 40) * math.sin(a))
        ctx.set_source_rgb(*(green if hit else (1, 1, 1)))
        ctx.stroke()
        ctx.set_line_cap(0)
        ctx.arc(CX, CY, 26, 0, 2 * math.pi)
        ctx.fill()
        if hit:   # below the ring so it never covers the hand
            text(ctx, "PERFECT!", CX, 1430, 100, col=green, outline=8)

        if end:
            text(ctx, "new challenge every day · follow", W / 2, 1345, 46, col=(0.85, 0.85, 0.9), outline=4)
            rrect(ctx, 90, 1375, W - 180, 120, 36)
            ctx.set_source_rgba(1, 0.25, 0.3, 0.9)
            ctx.fill()
            text(ctx, "Which level did you get?", W / 2, 1458, 58, outline=6, max_w=W - 260)
        elif not hit:
            text(ctx, "screenshot it or it didn't happen", W / 2, 1440, 44, col=(0.75, 0.75, 0.8), outline=4)
        v.emit()
    v.close()
    return {
        "length_s": round(dur, 1),
        "params": {"spins": spins, "hits": [round(L[0] + L[3] / fps, 3) for L in levels]},
        "title": rng.choice(TITLES),
        "tags": ["stop in the green", "reaction test", "pause challenge", "reflex test", "challenge",
                 "timing challenge", "try not to"],
        "hashtags": "#shorts #challenge #reactiontest #pausechallenge #timing",
    }
