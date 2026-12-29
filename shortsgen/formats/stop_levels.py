"""stop_timer with levels: the same stopwatch look, but three targets in a row
(default 3.33, 6.66, 9.99), each counted up faster, so each level gives a shorter
window. Every target is on screen for exactly one frame. Combines stop_timer (best
like rate, D8-1 3k views / 150 likes) with the levels idea behind stop_bar's 7.7k
Short. Added 12-09."""
import math
import random

from .. import sound, stopwatch3d
from ..canvas import Video, bg, hsv, rrect, text, W

TITLES = [
    "Only 1 in 1000 can beat level {n} ⏱️",
    "{n} levels: pause at exactly {last} ⏱️ (level {n} is impossible)",
]

TITLES_HI = [
    "Sirf 1000 mein 1 level {n} paar kar paata hai ⏱️",
]

# on-screen text per language (hi = Hinglish, Latin script so Cairo can draw it; added 12-17)
STR = {
    "en": {"ask": "COMMENT YOUR LEVEL", "follow": "new challenge every day · follow", "level": "LEVEL",
           "head": "PAUSE AT EXACTLY", "miss": "Missed one? Try again", "next": "NEXT LEVEL, FASTER",
           "last": "LAST ONE...", "speed": ["slow", "fast", "insane", "impossible"]},
    "hi": {"ask": "APNA LEVEL COMMENT KARO", "follow": "roz naya challenge · follow karo", "level": "LEVEL",
           "head": "EXACTLY YAHAN ROKO", "miss": "Miss hua? Phir try karo", "next": "AGLA LEVEL, AUR FAST",
           "last": "AAKHRI WALA...", "speed": ["slow", "fast", "pagal", "impossible"]},
}

LEVEL_T = 2.6      # real seconds of counting per level (target sits at 80%)
GAP = 0.5          # pause between levels (15 frames, keeps level starts on whole frames)


def make(out, seed=1, **opts):
    rng = random.Random(seed)
    look = opts.get("look", "watch")                # watch = flat ring, 3d = the owner's model (12-29)
    fps = 30
    lang = opts.get("lang", "en")
    S = STR[lang]
    targets = [round(float(x), 2) for x in opts.get("targets", "3.33,6.66,9.99").split(",")]
    level_t = float(opts.get("level_t", LEVEL_T))   # shorter levels keep 4-level videos <=12.5s
    levels, t0 = [], 0.3
    for i, tg in enumerate(targets):
        n = round(level_t * 0.8 * fps)               # frame index that shows the target
        speed = tg * fps / n                         # timer seconds per real second
        levels.append({"start": t0, "target": tg, "speed": speed, "n": n, "lv": i + 1, "run": level_t})
        t0 += level_t + GAP
    run = t0
    dur = run + 1.6
    hue = rng.random()

    mix = sound.Mix(dur)
    mix.add(0, sound.beat(dur, bpm=128, seed=seed, vol=0.55))
    for L in levels:
        for k in range(int(L["run"] * (4 + 2 * L["lv"]))):
            mix.add(L["start"] + k / (4 + 2 * L["lv"]), sound.tick(0.12))
        mix.add(L["start"] + L["run"], sound.buzz())
    wav = out[:-4] + ".wav"
    mix.write(wav)

    v = Video(out, wav, fps)
    ctx = v.ctx
    for fi in range(int(dur * fps)):
        t = fi / fps
        bg(ctx, (0.03, 0.03, 0.06))
        end = t >= run
        # current level: the last one that has started
        L = levels[0]
        for cand in levels:
            if t >= cand["start"]:
                L = cand
        h = (hue + 0.18 * (L["lv"] - 1)) % 1
        if look == "3d":
            h = stopwatch3d.hue(h)
        acc = hsv(h, 0.5 if 0.6 < h < 0.8 else 0.85, 1.0)   # deep blue is unreadable here (Rule 31)
        lt = t - L["start"]
        if lt < 0:
            val = 0.0
        elif lt < L["run"]:
            val = round(round(lt * fps) / fps * L["speed"], 2)
            if round(lt * fps) == L["n"]:
                val = L["target"]                    # exact, no float drift
        else:
            val = round(L["run"] * L["speed"], 2)    # stopped past the target
        hit = abs(val - L["target"]) < 1e-6

        tall = look == "3d"                          # the 3D watch is taller, so its header sits higher
        if end and tall:
            text(ctx, S["ask"], W / 2, 215, 76, max_w=W - 160, col=(1, 0.85, 0.2), outline=8)
            text(ctx, S["follow"], W / 2, 295, 46, max_w=W - 160, col=(0.85, 0.85, 0.9), outline=4)
        elif tall:
            rrect(ctx, W / 2 - 190, 105, 380, 82, 41)
            ctx.set_source_rgba(*acc, 0.95)
            ctx.fill()
            text(ctx, f"{S['level']} {L['lv']} / {len(levels)}", W / 2, 164, 50, col=(0.05, 0.05, 0.1), max_w=340)
            text(ctx, S["head"], W / 2, 253, 54, max_w=W - 160, outline=6)
            text(ctx, f"{L['target']:.2f}", W / 2, 392, 160, col=acc, outline=12)
        elif end:
            text(ctx, S["ask"], W / 2, 330, 76, max_w=W - 160, col=(1, 0.85, 0.2), outline=8)
            text(ctx, S["follow"], W / 2, 430, 46, max_w=W - 160, col=(0.85, 0.85, 0.9), outline=4)
        else:
            # level badge
            rrect(ctx, W / 2 - 230, 215, 460, 100, 50)
            ctx.set_source_rgba(*acc, 0.95)
            ctx.fill()
            text(ctx, f"{S['level']} {L['lv']} / {len(levels)}", W / 2, 285, 60, col=(0.05, 0.05, 0.1), max_w=420)
            text(ctx, S["head"], W / 2, 410, 64, max_w=W - 160, outline=7)
            text(ctx, f"{L['target']:.2f}", W / 2, 580, 180, col=acc, outline=12)

        cx, cy, R = W / 2, 1030, 320
        if tall:
            stopwatch3d.draw(ctx, val, acc, hit, pressed=L["run"] <= lt < L["run"] + 0.25,
                             label=f"{len(levels)} / {len(levels)} ?" if end else None)
        else:
            ctx.new_path()
            ctx.arc(cx, cy, R, 0, 2 * math.pi)
            ctx.set_source_rgba(1, 1, 1, 0.06)
            ctx.fill()
            ctx.new_path()
            ctx.set_line_width(26)
            ctx.set_source_rgba(*acc, 0.9)
            ctx.arc(cx, cy, R - 20, -math.pi / 2, -math.pi / 2 + 2 * math.pi * (val % 1.0))
            ctx.stroke()
        if tall:
            pass
        elif end:
            text(ctx, f"{len(levels)} / {len(levels)} ?", cx, cy + 52, 145, col=(1, 1, 1), outline=10)
        else:
            text(ctx, f"{val:05.2f}", cx, cy + 60, 165, col=(0.3, 1, 0.4) if hit else (1, 1, 1),
                 outline=10, font="DejaVu Sans Mono")

        if end:
            rrect(ctx, 90, 1375, W - 180, 120, 36)
            ctx.set_source_rgba(1, 0.25, 0.3, 0.9)
            ctx.fill()
            text(ctx, S["miss"], W / 2, 1458, 62, outline=6, max_w=W - 240)
        elif lt >= L["run"]:
            text(ctx, S["next"] if L["lv"] < len(levels) else S["last"],
                 W / 2, 1440, 56, col=(1, 0.85, 0.2), outline=5)
        else:
            speed_lbl = S["speed"][min(L["lv"] - 1, 3)]
            text(ctx, f"speed: {speed_lbl}", W / 2, 1440, 48, col=(0.75, 0.75, 0.8), outline=4)
        v.emit()
    v.close()
    return {
        "length_s": round(dur, 1),
        "lang": lang,
        "params": {"targets": targets, "level_t": level_t, "lang": lang, **({"look": look} if look != "watch" else {}), "speeds": [round(L["speed"], 3) for L in levels],
                   "hit_frames": [round(L["start"] * fps) + L["n"] for L in levels]},
        "title": rng.choice(TITLES_HI if lang == "hi" else TITLES).format(last=f"{targets[-1]:.2f}", n=len(levels)),
        "tags": ["stop the timer", "stopwatch challenge", "reaction test", "pause challenge", "levels",
                 "challenge", "reflex test"],
        "hashtags": "#shorts #challenge #stopwatch #reactiontest #pausechallenge",
    }
