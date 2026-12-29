"""Pause-at-exactly challenge: a fast stopwatch; the target value is on screen
for exactly one frame. Ends where it starts so it loops."""
import math
import random

from .. import sound, stopwatch3d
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


SEGS = {"0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc", "5": "afgcd", "6": "afgedc",
        "7": "abc", "8": "abcdefg", "9": "abcdfg"}


def _seg(ctx, x, y, w, h, on, col, alpha):
    """One seven-segment digit in the box (x, y, w, h); `on` lists the lit segments (pointed bars)."""
    r, m = 15, h / 2
    boxes = {"a": (0, 0, w, 0), "g": (0, m, w, m), "d": (0, h, w, h),
             "f": (0, 0, 0, m), "b": (w, 0, w, m), "e": (0, m, 0, h), "c": (w, m, w, h)}
    for k, (x0, y0, x1, y1) in boxes.items():
        ux, uy = (1, 0) if y0 == y1 else (0, 1)
        x0, y0, x1, y1 = x + x0 + ux * 3, y + y0 + uy * 3, x + x1 - ux * 3, y + y1 - uy * 3
        ctx.new_path()
        ctx.move_to(x0, y0)
        ctx.line_to(x0 + ux * r + uy * r, y0 + uy * r + ux * r)
        ctx.line_to(x1 - ux * r + uy * r, y1 - uy * r + ux * r)
        ctx.line_to(x1, y1)
        ctx.line_to(x1 - ux * r - uy * r, y1 - uy * r - ux * r)
        ctx.line_to(x0 + ux * r - uy * r, y0 + uy * r - ux * r)
        ctx.close_path()
        ctx.set_source_rgba(*col, alpha if k in on else 0.07)
        ctx.fill()


def _led(ctx, val, col):
    """look=led: a digital scoreboard panel instead of the round stopwatch face."""
    rrect(ctx, 100, 760, 880, 480, 50)
    ctx.set_source_rgb(0.07, 0.07, 0.1)
    ctx.fill_preserve()
    ctx.set_source_rgba(*col, 0.55)
    ctx.set_line_width(8)
    ctx.stroke()
    for ch, x in zip(f"{val:05.2f}".replace(".", ""), (165, 350, 595, 780)):
        _seg(ctx, x, 875, 125, 250, SEGS[ch], col, 1)
    rrect(ctx, 519, 1108, 32, 32, 8)
    ctx.set_source_rgb(*col)
    ctx.fill()


def make(out, seed=1, **opts):
    rng = random.Random(seed)
    lang = opts.get("lang", "en")
    S = STR[lang]
    fps = 30
    look = opts.get("look", "watch")            # watch = round stopwatch, led = digital panel (added 12-27), 3d = the owner's model (12-29)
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
    if look == "3d":
        hue = stopwatch3d.hue(hue)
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
        tall = look == "3d"                     # the 3D watch is taller, so its header sits higher
        text(ctx, S["ask"] if end else S["head"], W / 2, 215 if tall else 330, 76,
             col=(1, 0.85, 0.2) if end else (1, 1, 1), outline=8)
        if not tall:
            text(ctx, f"{target:.2f}", W / 2, 520, 190, col=acc, outline=12)
        elif not end:
            text(ctx, f"{target:.2f}", W / 2, 385, 180, col=acc, outline=12)
        if end:
            text(ctx, S["follow"], W / 2, 295 if tall else 625, 46, col=(0.85, 0.85, 0.9), outline=4)
        # stopwatch face
        cx, cy, R = W / 2, 1030, 330
        hit = abs(val - target) < 1e-6
        col = (0.3, 1, 0.4) if hit else (1, 1, 1)
        if look == "led":
            _led(ctx, val, col if hit else (1, 0.6, 0.12))      # amber digits, green only on the hit
        elif look == "3d":
            stopwatch3d.draw(ctx, val, acc, hit, pressed=run <= t < run + 0.25)
        else:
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
        "params": {"target": target, "speed": speed, "run": run, "lang": lang, "look": look,
                   **({"down": 1, "start": start} if down else {})},
        "title": (f"Only 1 in 1000 can stop it at {target:.2f} before zero ⏱️" if down else None) or rng.choice(TITLES_HI if lang == "hi" else TITLES).format(target=f"{target:.2f}"),
        "lang": lang,
        "tags": ["stop the timer", "stopwatch challenge", "reaction test", "pause challenge", "try not to",
                 "challenge", "reflex test"],
        "hashtags": "#shorts #challenge #stopwatch #reactiontest #pausechallenge",
    }
