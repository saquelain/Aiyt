"""Counting challenge: emoji fly across the board from every side, count only one kind. After a
short "how many?" pause the answer counts itself up, one icon per item that really flew past.
Targets never overlap anything else, so every one of them can be seen. Keeps the channel look
(dark, bold challenge text on top; Rule 20). Added 12-24 for Christmas Day; pass other emoji for
other days (`target`, `decoys`)."""
import math
import random

from .. import sound
from ..canvas import Video, bg, circle, ease, emoji, pop_scale, rrect, text, W, H

FPS = 60
X0, X1, Y0, Y1 = 60, 1020, 470, 1360     # the board
SIZE = 128
CLEAR = 142                              # min distance between a target and anything else


def _pos(it, t):
    u = (t - it["t"]) / it["d"]
    return it["x0"] + (it["x1"] - it["x0"]) * u, it["y0"] + (it["y1"] - it["y0"]) * u


def _clear(a, b):
    """True if two items keep their distance for as long as both are on the board."""
    gap = CLEAR if a["target"] or b["target"] else SIZE * 0.8
    t, end = max(a["t"], b["t"]), min(a["t"] + a["d"], b["t"] + b["d"])
    while t < end:
        (ax, ay), (bx, by) = _pos(a, t), _pos(b, t)
        if (ax - bx) ** 2 + (ay - by) ** 2 < gap * gap:
            return False
        t += 1 / 30
    return True


def _plan(rng, n_target, n_decoy, decoys, secs):
    kinds = [None] * n_target + [decoys[i % len(decoys)] for i in range(n_decoy)]
    rng.shuffle(kinds)
    items, n, pad = [], len(kinds), SIZE * 0.6
    for i, k in enumerate(kinds):
        prog = i / max(1, n - 1)
        for _ in range(3000):
            d = (3.0 - 1.2 * prog) * rng.uniform(0.9, 1.1)      # crossings get faster
            # spawns get denser towards the end; the last item has left the board by `secs`
            t = 0.25 + (secs - 2.3) * prog ** 0.85 + rng.uniform(-0.35, 0.35)
            t = min(max(0.1, t), secs - d)
            side = rng.choice("LRLRTB")
            if side in "LR":
                y0, y1 = (rng.uniform(Y0 + 80, Y1 - 80) for _ in range(2))
                x0, x1 = (X0 - pad, X1 + pad) if side == "L" else (X1 + pad, X0 - pad)
            else:
                x0, x1 = (rng.uniform(X0 + 90, X1 - 130) for _ in range(2))
                y0, y1 = (Y0 - pad, Y1 + pad) if side == "T" else (Y1 + pad, Y0 - pad)
            it = dict(target=k is None, ch=k, t=t, d=d, x0=x0, x1=x1, y0=y0, y1=y1,
                      wob=rng.uniform(0, 6.28))
            if all(_clear(it, o) for o in items):
                items.append(it)
                break
        else:
            return None
    return items


def make(out, seed=1, **opts):
    rng = random.Random(seed)
    target = opts.get("target", "🎁")
    noun = opts.get("noun", "gifts")
    decoys = opts.get("decoys", "🎄,⛄,🦌").split(",")
    secs = float(opts.get("secs", 11))
    n_target = int(opts.get("n", rng.randint(14, 19)))
    n_decoy = int(opts.get("n_decoy", 20))
    items = None
    while items is None:
        items = _plan(rng, n_target, n_decoy, decoys, secs)
    answer = sum(it["target"] for it in items)
    assert answer == n_target

    ask = secs + 0.1                     # "how many?" with a 3-2-1
    reveal = ask + 1.8
    step = 1.7 / answer
    done = reveal + 1.7
    dur = done + 1.7

    mix = sound.Mix(dur)
    mix.add(0, sound.beat(secs, bpm=124, seed=seed, vol=0.6))
    for i, it in enumerate(items):       # the same soft pop for every item: the sound gives nothing away
        mix.add(it["t"] + 0.12, sound.pop(0.14))
    mix.add(secs * 0.6, sound.whoosh(0.5, 0.3, seed=seed))
    for i in range(3):
        mix.add(ask + i * 0.6, sound.tick(0.5))
    scale = [0, 2, 4, 7, 9]
    for i in range(answer):
        mix.add(reveal + i * step, sound.mallet(392 * 2 ** ((scale[i % 5] + 12 * (i // 5)) / 12), 0.5, 0.35))
    mix.add(done, sound.win(0.4))
    wav = out[:-4] + ".wav"
    mix.write(wav)

    snow = [(rng.uniform(0, W), rng.uniform(0, H), rng.uniform(2, 5), rng.uniform(50, 130),
             rng.uniform(0, 6.28)) for _ in range(90)]
    gold, white = (1, 0.85, 0.2), (1, 1, 1)
    cols = 5
    rows = math.ceil(answer / cols)

    v = Video(out, wav, FPS)
    ctx = v.ctx
    for fi in range(round(dur * FPS)):
        t = fi / FPS
        bg(ctx, (0.04, 0.05, 0.14), (0.08, 0.05, 0.13))
        for x, y, r, sp, ph in snow:
            circle(ctx, x + 16 * math.sin(t + ph), (y + sp * t) % H, r, white, 0.25)

        rrect(ctx, X0, Y0, X1 - X0, Y1 - Y0, 44)
        ctx.set_source_rgba(1, 1, 1, 0.06)
        ctx.fill_preserve()
        ctx.set_source_rgba(1, 1, 1, 0.28)
        ctx.set_line_width(5)
        ctx.stroke()

        # headline: COUNT THE <emoji>
        if t < reveal:
            text(ctx, "COUNT THE", 430, 340, 116, outline=12, max_w=700)
            emoji(ctx, target, 905, 300, 145 * (1 + 0.06 * math.sin(t * 7)))
            text(ctx, f"only the {noun}, nothing else", W / 2, 425, 46, col=(0.85, 0.87, 0.95), outline=4)
        else:
            text(ctx, "THE ANSWER", W / 2, 370, 116, col=gold, outline=12, max_w=W - 160)

        if t < ask:
            ctx.save()
            rrect(ctx, X0 + 3, Y0 + 3, X1 - X0 - 6, Y1 - Y0 - 6, 42)
            ctx.clip()
            for it in items:
                if it["t"] <= t <= it["t"] + it["d"]:
                    x, y = _pos(it, t)
                    emoji(ctx, target if it["target"] else it["ch"], x, y, SIZE,
                          angle=0.16 * math.sin(t * 4 + it["wob"]))
            ctx.restore()
            fast = t - secs * 0.6
            if 0 <= fast < 1.2:
                text(ctx, "FASTER!", W / 2, 1465, 92 * pop_scale(fast), col=(1, 0.45, 0.4), outline=10)
            else:                         # time left
                rrect(ctx, 190, 1432, 700, 22, 11)
                ctx.set_source_rgba(1, 1, 1, 0.15)
                ctx.fill()
                rrect(ctx, 190, 1432, max(22, 700 * (1 - t / secs)), 22, 11)
                ctx.set_source_rgb(*gold)
                ctx.fill()
        elif t < reveal:
            k = min(2, int((t - ask) / 0.6))
            text(ctx, "HOW MANY?", W / 2, 760, 150, col=gold, outline=14, max_w=X1 - X0 - 80)
            text(ctx, str(3 - k), W / 2, 1140, 300 * max(0.05, pop_scale(t - ask - k * 0.6)), outline=16)
            text(ctx, "lock in your number", W / 2, 1465, 54, outline=5)
        else:
            shown = min(answer, int((t - reveal) / step) + 1)
            gap_y = min(165, 560 / rows)
            for i in range(shown):
                r, c = divmod(i, cols)
                n_row = min(cols, answer - r * cols)
                age = t - reveal - i * step
                emoji(ctx, target, W / 2 + (c - (n_row - 1) / 2) * 165, Y0 + 105 + r * gap_y,
                      112 * max(0.0, pop_scale(age, 0.2)))
            big = 1 + (0.18 * (1 - ease((t - done) / 0.3)) if t >= done else 0)
            text(ctx, str(shown), W / 2, 1290, 230 * big, col=(0.45, 1, 0.55) if shown == answer else white,
                 outline=16)
            text(ctx, "COMMENT YOUR NUMBER" if t >= done else "counting…", W / 2, 1465, 64, outline=6,
                 max_w=W - 160)
        v.emit()
    v.close()
    return {
        "length_s": round(dur, 1),
        "params": {"target": target, "answer": answer, "decoys": n_decoy, "secs": secs,
                   "seen_s": round(min(i["d"] for i in items if i["target"]), 2)},
        "title": f"How many {noun} did you count? {target} Comment your number 👇",
        "tags": ["counting challenge", "how many", "brain test", "focus test", "attention test", "challenge"]
                + (["christmas", "christmas game"] if target in "🎁🎄🎅" else []),
        "hashtags": "#shorts #challenge #braintest #counting" + (" #christmas" if target in "🎁🎄🎅" else ""),
    }
