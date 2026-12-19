"""Pause-at-exactly challenge: a fast stopwatch; the target value is on screen
for exactly one frame. Ends where it starts so it loops."""
import math
import random

from .. import sound
from ..canvas import Video, bg, hsv, rrect, text, W, H

TITLES = [
    "Pause at exactly {target} ⏱️ (I bet you can't)",
    "Stop the timer at {target} 😤",
    "Only 1 in 1000 can stop at {target} ⏱️",
    "Try to pause at {target} 👀",
]

# on-screen text per language (hi = Hinglish, Latin script so Cairo can draw it)
STR = {
    "en": {"head": "PAUSE AT EXACTLY", "hint": "screenshot it or it didn't happen", "miss": "Missed it? Try again",
           "ask": "COMMENT YOUR TIME", "follow": "new challenge every day · follow"},
    "hi": {"head": "EXACTLY YAHAN ROKO", "hint": "screenshot lo, warna koi nahi maanega", "miss": "Miss ho gaya? Phir try karo",
           "ask": "APNA TIME COMMENT KARO", "follow": "roz naya challenge · follow karo"},
}
TITLES_HI = [
    "Exactly {target} pe rok ke dikhao ⏱️ (99% fail)",
    "{target} pe pause karo 😤 sirf 1% kar paate hain",
]


def make(out, seed=1, **opts):
    rng = random.Random(seed)
    lang = opts.get("lang", "en")
    S = STR[lang]
    fps = 30
    speed = float(opts.get("speed", 1.35))      # timer seconds per real second
    run = float(opts.get("run", 8.0))           # real seconds of counting
    down = str(opts.get("down", "0")) not in ("0", "", "false")
    start = float(opts.get("start", 5.0))       # countdown start value (down=1)
    if down:
        # countdown (added 12-16): runs from `start` to 0.00; the target (default 0.01)
        # is the last value before zero, shown for exactly one frame
        target = round(float(opts.get("target", 0.01)), 2)
        n = round((start - target) * fps / speed)
        speed = (start - target) * fps / n
        run = start / speed + 0.2
    elif "target" in opts:
        # a chosen target (e.g. 17.17): nudge the speed so one frame shows it exactly,
        # and stop the clock with the target about 80% of the way through
        target = round(float(opts["target"]), 2)
        n = round(target * fps / speed)
        speed = target * fps / n
        run = n / fps / 0.8
    else:
        end_value = run * speed
        # target must land on a displayed frame value
        frame_vals = [round(fi / fps * speed, 2) for fi in range(int(run * fps))]
        candidates = [v for v in frame_vals if 0.55 * end_value < v < 0.95 * end_value]
        target = rng.choice(candidates)
    end_value = 0.0 if down else run * speed
    hue = rng.random()
    dur = run + 1.6         # end card: comment ask + follow line, long enough to read

    mix = sound.Mix(dur)
    mix.add(0, sound.beat(dur, bpm=128, seed=seed, vol=0.55))
    for k in range(int(run * 4)):
        mix.add(k * 0.25, sound.tick(0.18))
    mix.add(run, sound.buzz())
    wav = out[:-4] + ".wav"
    mix.write(wav)

    v = Video(out, wav, fps)
    ctx = v.ctx
    # deep blue/indigo at full saturation is too dark to read on the near-black background
    # (12-19, D19-3); lighten that band, keep every other hue as before
    acc = hsv(hue, 0.5 if 0.6 < hue < 0.8 else 0.85, 1.0)
    for fi in range(int(dur * fps)):
        t = fi / fps
        if down:
            val = max(0.0, round(start - t * speed, 2)) if t < run else 0.0
        else:
            val = min(end_value, round(t * speed, 2)) if t < run else end_value
        bg(ctx, (0.03, 0.03, 0.06))
        end = t >= run
        text(ctx, S["ask"] if end else S["head"], W / 2, 330, 76, col=(1, 0.85, 0.2) if end else (1, 1, 1),
             outline=8)
        text(ctx, f"{target:.2f}", W / 2, 520, 190, col=acc, outline=12)
        if end:
            text(ctx, S["follow"], W / 2, 625, 46, col=(0.85, 0.85, 0.9), outline=4)
        # stopwatch face
        cx, cy, R = W / 2, 1030, 330
        ctx.new_path()
        ctx.arc(cx, cy, R, 0, 2 * math.pi)
        ctx.set_source_rgba(1, 1, 1, 0.06)
        ctx.fill()
        frac = (val % 1.0)
        ctx.new_path()
        ctx.set_line_width(26)
        ctx.set_source_rgba(*acc, 0.9)
        ctx.arc(cx, cy, R - 20, -math.pi / 2, -math.pi / 2 + 2 * math.pi * frac)
        ctx.stroke()
        hit = abs(val - target) < 1e-6
        col = (0.3, 1, 0.4) if hit else (1, 1, 1)
        text(ctx, f"{val:05.2f}", cx, cy + 60, 165, col=col, outline=10, font="DejaVu Sans Mono")
        if t >= run:
            rrect(ctx, 90, 1375, W - 180, 120, 36)
            ctx.set_source_rgba(1, 0.25, 0.3, 0.9)
            ctx.fill()
            text(ctx, S["miss"], W / 2, 1458, 54 if lang != "en" else 62, outline=6)
        else:
            text(ctx, S["hint"], W / 2, 1440, 44, col=(0.75, 0.75, 0.8), outline=4)
        v.emit()
    v.close()
    return {
        "length_s": round(dur, 1),
        "params": {"target": target, "speed": speed, "run": run, "lang": lang,
                   **({"down": 1, "start": start} if down else {})},
        "title": (f"Only 1 in 1000 can stop it at {target:.2f} before zero ⏱️" if down else None) or rng.choice(TITLES_HI if lang == "hi" else TITLES).format(target=f"{target:.2f}"),
        "lang": lang,
        "tags": ["stop the timer", "stopwatch challenge", "reaction test", "pause challenge", "try not to",
                 "challenge", "reflex test"],
        "hashtags": "#shorts #challenge #stopwatch #reactiontest #pausechallenge",
    }
