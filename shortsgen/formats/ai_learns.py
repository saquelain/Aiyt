"""AI Learns (preview 12-24, the owner's idea): the owner's own neuroevolution simulations from the
private repo saquelain/ai-simulations (60 random neural-network brains, the best copied with
mutations each generation; nothing pretrained). We run one simulation unchanged in headless
Chromium (`shortsgen/aisim/capture.js`, Math.random seeded so a run is repeatable).

One continuous run, no cuts (owner, 12-24): every generation from 1 to the end plays in order.
Between important generations the video flies through at up to ~1000x; it eases down to the
page's 3x speed for the generations that matter (generation 1, the first success, 20 successes,
mastering level 1, the first try at a harder level, mastering that) and a stamp pops the moment
the milestone happens. Live generation counter, speed tag, success/fail counters and a
per-generation chart. Icons, never emoji (owner, 12-24): Tabler icons via `shortsgen.icons`.

The simulation repo is private and this repo is public: never copy its code or frames into this
repo. It must be cloned at `sims_root` (default /home/user/ai-simulations)."""
import json
import math
import os
import random
import shutil
import subprocess
import tempfile

import cairo
import numpy as np
from PIL import Image

from .. import sound
from ..canvas import Video, W, H, text, pil_to_surface, pop_scale, ease, rrect
from ..icons import icon

FONT = "Inter Display"
FPS = 60
CAPTURE = os.path.join(os.path.dirname(__file__), "..", "aisim", "capture.js")
SLOW = 3                 # ticks per frame at a milestone (the page's default 3x)
GREEN, FIRE, GOLD, BLUE = (0.35, 0.9, 0.45), (1, 0.55, 0.2), (1, 0.84, 0.3), (0.6, 0.85, 1)

SIMS = {
    "rocket-landing": {
        "title": "AI learns to land a rocket", "icon": "rocket", "pop": 60, "adv": 40,
        "ok": "landed", "bad": "crashed", "verb": "LANDING", "tries": "landing attempts",
        "render_w": 1620, "crop": [270, 0, 1080, 1182],
        "levels": ["Drop onto the pad", "Start far off to the side", "Start upside down", "Fight a crosswind"],
        # candidate "harder" chapters: level index -> (caption, bonus); the search picks the most dramatic
        "hard": {2: ("Harder: now it starts UPSIDE DOWN", 15), 1: ("Harder: now it starts far off to the side", 0)},
        # shown while a milestone generation plays, before its stamp (never gives the result away)
        "pre": {"first": "Random brains. Nobody told them how to fly.", "first_ok": "Will a single rocket land?",
                "twenty": "Can 20 of them land?", "clear": "40 landings unlock the next level...",
                "hard_clear": "Can it master this level too?"},
        "stamp": {"first_ok": "FIRST LANDING!", "twenty": "20 LANDINGS!", "clear": "IT LEARNED TO LAND!",
                  "hard_first": "Back to crashing", "hard_clear": "LEARNED THAT TOO!"},
        "titles": ["AI learns to land a rocket from zero to perfect landings",
                   "I let an AI learn to land a rocket: generation 1 vs {last}"],
    },
}

TOP = 300            # y where the simulation picture starts


def _node(plan, tmp):
    path = os.path.join(tmp, "plan.json")
    with open(path, "w") as f:
        json.dump(plan, f)
    env = dict(os.environ)
    root = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
    env["NODE_PATH"] = root + (":" + env["NODE_PATH"] if env.get("NODE_PATH") else "")
    subprocess.run(["node", CAPTURE, path], check=True, env=env)


def _milestones(hist, cfg, hard):
    """[(kind, gen, threshold)] in order; threshold = success count at which the stamp pops
    (None = at the end of the generation)."""
    pop, adv = cfg["pop"], cfg["adv"]
    l0 = [x for x in hist if x["level"] == 0]
    clear = l0[-1] if len(l0) < len(hist) else max(l0, key=lambda x: x["ok"])
    ms = [("first", 1, None)]
    fo = next((x for x in l0 if x["ok"] >= 1), None)
    tw = next((x for x in l0 if x["ok"] >= 20), None)
    if fo and fo["gen"] < clear["gen"]:
        ms.append(("first_ok", fo["gen"], 1))
    if tw and tw["gen"] < clear["gen"] and (not fo or tw["gen"] > fo["gen"]):
        ms.append(("twenty", tw["gen"], 20))
    ms.append(("clear", clear["gen"], adv))
    hl = [x for x in hist if x["level"] == hard]
    if hl:
        later = [x for x in hist if x["level"] > hard]
        hc = hl[-1] if later else max(hl, key=lambda x: x["ok"])
        ms += [("hard_first", hl[0]["gen"], None), ("hard_clear", hc["gen"], adv)]
    return ms


def _score(ms, hist, cfg):
    """Good story: the harder level's first try mostly fails and is then mastered, the run is not
    too long, and the milestones are spread out."""
    d = {k: hist[g - 1] for k, g, _ in ms}
    if "hard_first" not in d:
        return -1e9
    return (cfg["pop"] - d["hard_first"]["ok"]) * 1.5 + d["hard_clear"]["ok"] + len(ms) * 8 \
        - max(0, d["hard_clear"]["gen"] - 600) * 0.1


def _schedule(ms, hist, fast_s=9.0, r=0.12):
    """Ticks per frame for every generation: SLOW at milestones, easing to fast in between."""
    G = ms[-1][1]
    mg = [g for _, g, _ in ms]
    steps = [hist[g - 1]["steps"] for g in range(1, G + 1)]
    slow_f = [s / SLOW for s in steps]
    dist = [min(abs(g - m) for m in mg) for g in range(1, G + 1)]
    n_far = sum(1 for d in dist if d >= 3)
    fmin = max(0.12, min(3.0, fast_s * FPS / max(1, n_far)))
    K = []
    for i in range(G):
        f = slow_f[i] if dist[i] == 0 else max(fmin, slow_f[i] * r ** dist[i])
        K.append(max(SLOW, steps[i] / f))
    return K


def make(out_path, seed, sim="rocket-landing", sims_root="/home/user/ai-simulations", probe=700, tries=4,
         fast_s=9.0, **_):
    cfg = SIMS[sim]
    seed = int(seed)
    rng = random.Random(seed)
    tmp = tempfile.mkdtemp(prefix="ai_learns_")
    try:
        best = None
        for k in range(int(tries)):           # a few training runs; keep the one with the best story
            base = {"sim": sim, "root": sims_root, "seed": seed * 7919 + 1 + 104729 * k, "width": cfg["render_w"],
                    "crop": cfg["crop"]}
            _node({**base, "probe": int(probe), "out": os.path.join(tmp, f"probe{k}")}, tmp)
            hist = json.load(open(os.path.join(tmp, f"probe{k}", "probe.json")))
            for lvl, (_, bonus) in cfg["hard"].items():
                ms = _milestones(hist, cfg, lvl)
                sc = _score(ms, hist, cfg) + bonus
                if best is None or sc > best[0]:
                    best = (sc, base, ms, lvl, hist)
        _, base, ms, lvl, hist = best
        K = _schedule(ms, hist, float(fast_s))
        hold = {g: 45 for _, g, _ in ms}
        cap = os.path.join(tmp, "cap")
        _node({**base, "out": cap, "schedule": {"K": K, "hold": hold}}, tmp)
        frames = json.load(open(os.path.join(cap, "meta.json")))["frames"]
        return _compose(out_path, seed, cfg, cap, frames, ms, lvl, hist, rng)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _pill(ctx, cx, cy, w, h, alpha=0.55):
    rrect(ctx, cx - w / 2, cy - h / 2, w, h, h / 2)
    ctx.set_source_rgba(0.03, 0.05, 0.1, alpha)
    ctx.fill()


def _text_w(ctx, s, size, bold=True):
    ctx.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size)
    return ctx.text_extents(s).x_advance


def _icon_text(ctx, name, s, cx, y, size, col=(1, 1, 1), icol=None, style="filled", bold=True):
    """Icon then text, centred together on cx (y = text baseline)."""
    px = size * 1.05
    tw = _text_w(ctx, s, size, bold)
    x0 = cx - (px + 16 + tw) / 2
    icon(ctx, name, x0 + px / 2, y - size * 0.36, px, icol or col, style)
    text(ctx, s, x0 + px + 16, y, size, font=FONT, col=col, align="left", bold=bold, max_w=2000)


def _compose(out_path, seed, cfg, cap, frames, ms, lvl, hist, rng):
    pop = cfg["pop"]
    mkind = {g: (k, thr) for k, g, thr in ms}
    G = ms[-1][1]
    END = 210
    n_run = len(frames)
    total = n_run + END
    dur = total / FPS

    # the frame where each milestone's stamp pops
    pop_at = {}
    for i, st in enumerate(frames):
        g = st["gen"]
        if g in mkind and g not in pop_at:
            thr = mkind[g][1]
            if (thr is not None and st["ok"] >= thr) or (thr is None and st.get("hold") == 0):
                pop_at[g] = i
    for g in mkind:                         # threshold never reached in the shown frames: at the result
        if g not in pop_at:
            pop_at[g] = next(i for i, st in enumerate(frames) if st["gen"] == g and st.get("hold") == 0)
    stamp_of = sorted((i, g) for g, i in pop_at.items())

    # sound: original bed, a rising mallet note per success while slow, ticks while fast, a soft
    # thud per crash, a chime when a stamp pops
    mix = sound.Mix(dur + 1)
    mix.add(0, sound.song(dur + 0.5, seed=seed, bpm=104, vol=0.45))
    scale = [0, 2, 4, 7, 9]
    prev = None
    last_tick = -1
    for i, st in enumerate(frames):
        t = i / FPS
        slow = st["K"] <= SLOW + 0.01
        if prev and prev["gen"] == st["gen"] and slow:
            for j in range(min(st["ok"] - prev["ok"], 3)):
                k = st["ok"] - j
                mix.add(t + j * 0.03, sound.mallet(261.6 * 2 ** ((scale[k % 5] + 12 * (k // 5 % 3)) / 12), vol=0.22))
            if st["boom"] > prev["boom"]:
                mix.add(t, sound.kick(vol=0.16 + 0.03 * min(st["boom"] - prev["boom"], 4)))
        if prev and st["gen"] != prev["gen"] and not slow and i - last_tick >= 4:
            mix.add(t, sound.tick(0.12))
            last_tick = i
        prev = st
    for i, g in stamp_of:
        kind = mkind[g][0]
        mix.add(i / FPS, sound.buzz(0.12) if kind in ("first", "hard_first") else sound.win(0.33))
    mix.add(n_run / FPS, sound.whoosh(0.6, 0.25, seed))
    wav = out_path + ".wav"
    mix.write(wav)

    first = Image.open(os.path.join(cap, "f00000.jpg")).convert("RGB")
    fw, fh = first.size
    arr = np.asarray(first, dtype=np.float32) / 255
    top_col = tuple(arr[:6].mean(axis=(0, 1)))
    bot_col = tuple(arr[-6:].mean(axis=(0, 1)))
    ok_by_gen = [x["ok"] for x in hist[:G]]
    total_tries = pop * G

    vid = Video(out_path, wav, fps=FPS)
    ctx = vid.ctx
    surf = None
    level_seen = frames[0]["level"]
    level_toast = None
    for i in range(total):
        f = min(i, n_run - 1)
        st = frames[f]
        g = st["gen"]
        if i < n_run or surf is None:
            surf = pil_to_surface(Image.open(os.path.join(cap, f"f{f:05d}.jpg")))
        ctx.set_source_rgb(*top_col)
        ctx.rectangle(0, 0, W, TOP + 2)
        ctx.fill()
        ctx.set_source_rgb(*bot_col)
        ctx.rectangle(0, TOP + fh - 2, W, H)
        ctx.fill()
        ctx.set_source_surface(surf, 0, TOP)
        ctx.paint()
        gr = cairo.LinearGradient(0, TOP, 0, TOP + 60)
        gr.add_color_stop_rgba(0, *top_col, 1)
        gr.add_color_stop_rgba(1, *top_col, 0)
        ctx.set_source(gr)
        ctx.rectangle(0, TOP, W, 60)
        ctx.fill()

        _icon_text(ctx, cfg["icon"], cfg["title"], W / 2, 200, 64, style="outline")
        text(ctx, "nothing pretrained · it learns by trial and error", W / 2, 262, 32, font=FONT,
             bold=False, col=(0.78, 0.84, 0.95))

        if i < n_run:
            slow = st["K"] <= SLOW + 0.01
            # generation counter + speed tag
            _pill(ctx, W / 2, 386, 640, 112, 0.6)
            text(ctx, f"GENERATION {g:,}", W / 2, 412, 74, font=FONT)
            spd = f"{int(round(st['K'])):,}x speed"
            _pill(ctx, W / 2, 478, 300, 50, 0.5)
            _icon_text(ctx, "player-play" if slow else "player-track-next", spd, W / 2, 490, 30,
                       col=(1, 1, 1) if slow else BLUE, bold=False)
            # counters
            for cx, name, col, v, word in ((W / 2 - 200, "circle-check", GREEN, st["ok"], cfg["ok"]),
                                           (W / 2 + 200, "flame", FIRE, st["boom"], cfg["bad"])):
                _pill(ctx, cx, 566, 360, 84, 0.5)
                icon(ctx, name, cx - 128, 566, 52, col)
                text(ctx, f"{v}", cx - 88, 584, 52, font=FONT, align="left")
                text(ctx, word, cx + 6, 580, 34, font=FONT, bold=False, align="left", col=(0.85, 0.88, 0.95))
            # chart: successes per generation so far
            x0, x1, yb, hh = 130, 950, 700, 62
            rrect(ctx, x0 - 20, yb - hh - 16, x1 - x0 + 40, hh + 30, 16)
            ctx.set_source_rgba(0.03, 0.05, 0.1, 0.35)
            ctx.fill()
            ctx.set_source_rgba(1, 1, 1, 0.25)
            ctx.rectangle(x0, yb - hh * cfg["adv"] / pop, x1 - x0, 1.5)
            ctx.fill()
            bw = (x1 - x0) / G
            ctx.set_source_rgba(*GREEN, 0.95)
            for gi in range(min(g - (0 if st.get("hold") is not None else 1), G)):
                v = ok_by_gen[gi] / pop
                if v > 0:
                    ctx.rectangle(x0 + gi * bw, yb - v * hh, max(1.2, bw), v * hh)
            ctx.fill()
            # caption for a milestone generation while it plays
            kind = mkind.get(g, (None,))[0] if slow else None
            cap_txt = None
            if kind == "first":
                cap_txt = cfg["pre"]["first"]
            elif kind == "hard_first":
                cap_txt = cfg["hard"][lvl][0]
            elif kind and (g not in pop_at or f < pop_at[g]):
                cap_txt = cfg["pre"][kind]
            if cap_txt:
                _pill(ctx, W / 2, 790, min(1000, 40 + 21 * len(cap_txt)), 64, 0.55)
                text(ctx, cap_txt, W / 2, 804, 40, font=FONT, max_w=950)
            # level change while flying through: toast
            if st["level"] != level_seen:
                level_seen = st["level"]
                if not (slow and kind == "hard_first"):
                    level_toast = (i, st["level"])
            if level_toast and i - level_toast[0] < 100:
                a = min(1, (i - level_toast[0]) / 8, (100 - (i - level_toast[0])) / 12)
                s2 = f"LEVEL {level_toast[1] + 1}: {cfg['levels'][level_toast[1]]}"
                _pill(ctx, W / 2, 790, min(1000, 60 + 21 * len(s2)), 64, 0.7 * a)
                ctx.push_group()
                _icon_text(ctx, "arrow-big-up", s2, W / 2, 804, 40, col=GOLD)
                ctx.pop_group_to_source()
                ctx.paint_with_alpha(a)
            # milestone stamp
            if g in pop_at and f >= pop_at[g] and slow:
                k2 = pop_scale((f - pop_at[g]) / FPS, 0.3)
                if k2 > 0.03:
                    kind = mkind[g][0]
                    good = kind not in ("first", "hard_first")
                    ctx.save()
                    ctx.translate(W / 2, 960)
                    ctx.scale(k2, k2)
                    _pill(ctx, 0, -10, 880, 190, 0.75)
                    label = cfg["stamp"][kind] if kind != "first" else "0 out of 60" if st["ok"] == 0 else f"{st['ok']} out of {pop}"
                    if kind == "first":
                        label = "Every single one crashed" if st["ok"] == 0 else f"Only {st['ok']} {cfg['ok']}"
                    _icon_text(ctx, "trophy" if good else "flame", label, 0, -12, 64,
                               col=GOLD if good else (1, 0.6, 0.45), icol=GOLD if good else FIRE)
                    text(ctx, f"{st['ok']} / {pop} {cfg['ok']}", 0, 58, 44, font=FONT, bold=False,
                         col=(0.85, 0.9, 1))
                    ctx.restore()
        else:
            lt = i - n_run
            a = ease(lt / 20)
            ctx.set_source_rgba(0.02, 0.03, 0.08, 0.75 * a)
            ctx.rectangle(0, TOP, W, H)
            ctx.fill()
            k3 = pop_scale(lt / FPS, 0.35)
            if k3 > 0.03:
                ctx.save()
                ctx.translate(W / 2, 560)
                ctx.scale(k3, k3)
                text(ctx, f"{G:,} generations", 0, 0, 92, font=FONT, col=GOLD)
                text(ctx, f"{total_tries:,} {cfg['tries']}", 0, 90, 50, font=FONT, bold=False)
                ctx.restore()
            k4 = pop_scale(lt / FPS - 0.6, 0.35)
            if k4 > 0.03:
                ctx.save()
                ctx.translate(W / 2, 860)
                ctx.scale(k4, k4)
                text(ctx, "Nobody told it how.", 0, 0, 62, font=FONT)
                text(ctx, "It learned from a score alone.", 0, 78, 48, font=FONT, bold=False, col=(0.85, 0.9, 1))
                ctx.restore()
            k5 = pop_scale(lt / FPS - 1.3, 0.35)
            if k5 > 0.03:
                ctx.save()
                ctx.translate(W / 2, 1150)
                ctx.scale(k5, k5)
                _pill(ctx, 0, -18, 900, 120, 0.85)
                _icon_text(ctx, "message-circle", "What should it learn next?", 0, 0, 52, icol=BLUE)
                ctx.restore()
                text(ctx, "comment below · follow for part 2", W / 2, 1260, 36, font=FONT, bold=False,
                     col=(0.8, 0.85, 0.95))
        vid.emit()
    vid.close()
    os.remove(wav)
    return {
        "length_s": round(dur, 2),
        "params": {"sim": cfg["title"], "gens": G, "milestones": [[k, g] for k, g, _ in ms],
                   "level": lvl},
        "title": rng.choice(cfg["titles"]).format(last=G),
        "tags": ["ai", "machine learning", "neural network", "neuroevolution", "simulation", "ai learns", "genetic algorithm"],
        "hashtags": "#shorts #ai #machinelearning #simulation",
    }
