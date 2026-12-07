"""Pause-on-777: a three-reel slot machine spins fast; exactly one frame shows
7 7 7 across the payline. Another cousin of stop_timer / stop_bar (pause challenges
are what this channel's viewers play), with a jackpot look. Added 12-07."""
import math
import random

from .. import sound
from ..canvas import Video, bg, emoji, rrect, text, W

TITLES = [
    "Pause on 7 7 7 🎰 (only one frame has it)",
    "Only 1 in 1000 can pause on 777 🎰",
]
SYMBOLS = ["7", "🍒", "🍋", "🔔", "💎", "🍉", "⭐", "🍇"]   # index 0 is the jackpot 7
N = len(SYMBOLS)
REEL_X = [230, 540, 850]      # reel centres
REEL_W, CELL, CY = 270, 230, 960
WIN_H = 2 * CELL + 120        # visible window: the payline symbol plus parts of its neighbours


def _centre(p):
    return round(p) % N


def make(out, seed=1, **opts):
    rng = random.Random(seed)
    fps = 30
    run = float(opts.get("run", 7.0))
    mult = float(opts.get("speed", 1.0))
    nf = int(run * fps)
    # reel positions p_i(f) = v_i * (f - k) in cells: all three sit exactly on 7 at frame k.
    # Retry until no other frame shows 7 7 7 on the payline.
    for _ in range(500):
        k = rng.randint(int(nf * 0.55), int(nf * 0.85))
        # every reel moves >=0.55 cells per frame so the frames next to the hit are clearly off 777
        v = [rng.uniform(0.56, 0.66) * mult, rng.uniform(0.7, 0.8) * mult, rng.uniform(0.84, 0.94) * mult]
        hits = [f for f in range(nf) if all(_centre(vi * (f - k)) == 0 for vi in v)]
        if hits == [k]:
            break
    else:
        raise RuntimeError("could not find a single-777 spin")
    dur = run + 1.8

    mix = sound.Mix(dur)
    mix.add(0, sound.beat(dur, bpm=128, seed=seed, vol=0.55))
    for j in range(int(run * 6)):
        mix.add(j / 6, sound.tick(0.14))
    mix.add(run, sound.buzz())
    wav = out[:-4] + ".wav"
    mix.write(wav)

    v_ = Video(out, wav, fps)
    ctx = v_.ctx
    gold = (1, 0.82, 0.2)
    green = (0.3, 1, 0.4)
    for fi in range(int(dur * fps)):
        t = fi / fps
        end = fi >= nf
        f = min(fi, nf - 1)
        ps = [vi * (f - k) for vi in v]
        hit = (not end) and fi == k
        bg(ctx, (0.05, 0.02, 0.08), (0.02, 0.02, 0.04))
        text(ctx, "COMMENT IF YOU GOT IT" if end else "PAUSE ON", W / 2, 330, 76,
             col=gold if end else (1, 1, 1), outline=8)
        if end:
            text(ctx, "new challenge every day · follow", W / 2, 600, 46, col=(0.85, 0.85, 0.9), outline=4)
        else:
            text(ctx, "7  7  7", W / 2, 540, 180, col=(1, 0.2, 0.25), outline=12)
        # machine body
        rrect(ctx, 60, CY - WIN_H / 2 - 50, W - 120, WIN_H + 100, 50)
        ctx.set_source_rgb(*((0.15, 0.6, 0.25) if hit else (0.55, 0.1, 0.15)))
        ctx.fill()
        for rx, p in zip(REEL_X, ps):
            x0, y0 = rx - REEL_W / 2, CY - WIN_H / 2
            ctx.save()
            rrect(ctx, x0, y0, REEL_W, WIN_H, 24)
            ctx.set_source_rgb(0.97, 0.95, 0.9)
            ctx.fill_preserve()
            ctx.clip()
            base = round(p)
            for j in range(-2, 3):
                idx = (base + j) % N
                y = CY - (j + base - p) * CELL
                s = SYMBOLS[idx]
                if s == "7":
                    text(ctx, "7", rx, y + 70, 200, col=(0.9, 0.1, 0.15), outline=6)
                else:
                    emoji(ctx, s, rx, y, 150)
            # shade top and bottom so the payline symbol stands out
            ctx.rectangle(x0, y0, REEL_W, 70)
            ctx.rectangle(x0, y0 + WIN_H - 70, REEL_W, 70)
            ctx.set_source_rgba(0, 0, 0, 0.35)
            ctx.fill()
            ctx.restore()
        # payline
        ctx.set_line_width(8)
        ctx.set_source_rgb(*(green if hit else gold))
        for sx in (70, W - 70):
            ctx.new_path()
            ctx.move_to(sx, CY - 40)
            ctx.line_to(sx + (40 if sx < W / 2 else -40), CY)
            ctx.line_to(sx, CY + 40)
            ctx.close_path()
            ctx.fill()
        if hit:
            text(ctx, "JACKPOT!", W / 2, 1460, 140, col=green, outline=10)
        if end:
            rrect(ctx, 90, 1375, W - 180, 120, 36)
            ctx.set_source_rgba(1, 0.25, 0.3, 0.9)
            ctx.fill()
            text(ctx, "Missed it? Try again", W / 2, 1458, 62, outline=6)
        elif not hit:
            text(ctx, "screenshot it or it didn't happen", W / 2, 1440, 44, col=(0.75, 0.75, 0.8), outline=4)
        v_.emit()
    v_.close()
    return {
        "length_s": round(dur, 1),
        "params": {"run": run, "speeds": [round(x, 3) for x in v], "hit": round(k / fps, 3)},
        "title": rng.choice(TITLES),
        "tags": ["pause challenge", "slot machine", "777", "jackpot", "reaction test", "challenge",
                 "try not to", "reflex test"],
        "hashtags": "#shorts #challenge #pausechallenge #777 #reactiontest",
    }
