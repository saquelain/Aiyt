"""AI Learns (preview 12-24, the owner's idea): the owner's own neuroevolution simulations from the
private repo saquelain/ai-simulations (60 random neural-network brains, the best copied with
mutations each generation; nothing pretrained). We run one simulation unchanged in headless
Chromium (`shortsgen/aisim/capture.js`, Math.random seeded so a run is repeatable), train it
without drawing, pick the generations that tell the story (generation 1 chaos, the first
progress, the generation that masters level 1, the first try at a harder level and the one that
masters it) and record just those at the page's 3x speed. Overlays: generation banner, live
landed/crashed counters, a fast-forward card between the picked generations, an end card asking
what it should learn next.

The simulation repo is private and this repo is public: never copy its code or frames into this
repo. It must be cloned at `sims_root` (default /home/user/ai-simulations)."""
import json
import os
import random
import shutil
import subprocess
import tempfile

import cairo
import numpy as np
from PIL import Image

from .. import sound
from ..canvas import Video, W, H, text, emoji, pil_to_surface, pop_scale, ease, rrect

FONT = "Inter Display"
FPS = 60
CAPTURE = os.path.join(os.path.dirname(__file__), "..", "aisim", "capture.js")

SIMS = {
    "rocket-landing": {
        "title": "AI learns to land a rocket", "icon": "🚀", "pop": 60,
        "ok": ("✅", "landed"), "bad": ("💥", "crashed"),
        "render_w": 1620, "crop": [270, 0, 1080, 1182],
        # candidate "harder" chapters: level index -> (caption, bonus); the search picks the most dramatic
        "hard": {2: ("Harder: now it starts UPSIDE DOWN", 15), 1: ("Harder: now it starts far off to the side", 0)},
        "captions": {
            "first": "Random brains. Nobody told them how to fly.",
            "mid": "It's starting to figure it out...",
            "clear": "IT LEARNED TO LAND!",
            "hard_clear": "...and it learned that too",
            # shown until the result, so the caption never gives the ending away
            "clear_pre": "Will they stick the landing this time?",
            "hard_clear_pre": "Many generations later...",
        },
        "noun": "rockets", "tries": "landing attempts",
        "titles": ["AI learns to land a rocket 🚀 from zero to perfect landings",
                   "I let an AI learn to land a rocket 🚀 generation 1 vs {last}"],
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


def _story(hist, cfg, hard):
    """Pick generations: first, mid progress, level-1 clear, first hard try, hard clear."""
    pop = cfg["pop"]
    l0 = [x for x in hist if x["level"] == 0]
    clear = l0[-1] if len(l0) < len(hist) else max(l0, key=lambda x: x["ok"])
    mids = [x for x in l0 if x["ok"] >= 0.2 * pop and 20 <= x["gen"] <= clear["gen"] - 60]
    mid = mids[0] if mids else l0[max(1, len(l0) // 3)]
    lvl = hard
    hard = [x for x in hist if x["level"] == lvl]
    picks = [("first", hist[0]), ("mid", mid), ("clear", clear)]
    if hard:
        later = [x for x in hist if x["level"] > lvl]
        hclear = hard[-1] if later else max(hard, key=lambda x: x["ok"])
        picks += [("hard_first", hard[0]), ("hard_clear", hclear)]
    return picks


def _score(picks, cfg):
    """Good story: the harder level's first try mostly fails, its last try mostly lands, and the
    early progress shot is well before level 1 is mastered."""
    pop, d = cfg["pop"], dict(picks)
    if "hard_first" not in d:
        return -1e9
    return (pop - d["hard_first"]["ok"]) * 1.5 + d["hard_clear"]["ok"] + d["clear"]["ok"] * 0.5 \
        + min(d["clear"]["gen"] - d["mid"]["gen"], 150) * 0.1


def _pill(ctx, cx, cy, w, h, alpha=0.55):
    rrect(ctx, cx - w / 2, cy - h / 2, w, h, h / 2)
    ctx.set_source_rgba(0.03, 0.05, 0.1, alpha)
    ctx.fill()


def make(out_path, seed, sim="rocket-landing", sims_root="/home/user/ai-simulations", probe=700, tries=4, **_):
    cfg = SIMS[sim]
    seed = int(seed)
    rng = random.Random(seed)
    tmp = tempfile.mkdtemp(prefix="ai_learns_")
    try:
        best = None
        for k in range(int(tries)):           # a few training runs; keep the one with the best story
            base = {"sim": sim, "root": sims_root, "seed": seed * 7919 + 1 + 104729 * k, "width": cfg["render_w"],
                    "crop": cfg["crop"], "speed": 3, "hold": 40}
            _node({**base, "probe": int(probe), "out": os.path.join(tmp, f"probe{k}")}, tmp)
            hist = json.load(open(os.path.join(tmp, f"probe{k}", "probe.json")))
            for lvl, (_, bonus) in cfg["hard"].items():
                picks = _story(hist, cfg, lvl)
                sc = _score(picks, cfg) + bonus
                if best is None or sc > best[0]:
                    best = (sc, base, picks, lvl)
        _, base, picks, lvl = best
        captions = {**cfg["captions"], "hard_first": cfg["hard"][lvl][0]}
        cap = os.path.join(tmp, "cap")
        _node({**base, "out": cap, "segments": [{"gen": x["gen"], "kind": k} for k, x in picks]}, tmp)
        meta = json.load(open(os.path.join(cap, "meta.json")))
        return _compose(out_path, seed, {**cfg, "captions": captions}, cap, meta, rng)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _compose(out_path, seed, cfg, cap, meta, rng):
    segs, frames = meta["segs"], meta["frames"]
    TR, END = 50, 200                                  # transition and end-card frames
    # timeline: list of (kind, segment index, capture frame, local t)
    tl = []
    for si, s in enumerate(segs):
        for f in range(s["start"], s["end"]):
            tl.append(("run", si, f, f - s["start"]))
        if si + 1 < len(segs):
            tl += [("ff", si, s["end"] - 1, i) for i in range(TR)]
    tl += [("end", len(segs) - 1, segs[-1]["end"] - 1, i) for i in range(END)]
    dur = len(tl) / FPS

    # sound: original bed, a rising note per landing, a soft thud per crash, whooshes
    mix = sound.Mix(dur + 1)
    mix.add(0, sound.song(dur + 0.5, seed=seed, bpm=104, vol=0.45))
    scale = [0, 2, 4, 7, 9]
    prev = None
    for i, (kind, si, f, lt) in enumerate(tl):
        t = i / FPS
        st = frames[f]
        if kind == "run" and prev is not None and prev[0] == si:
            d_ok, d_bad = st["ok"] - prev[1], st["boom"] - prev[2]
            for j in range(min(d_ok, 3)):
                k = st["ok"] - j
                mix.add(t + j * 0.03, sound.mallet(523.25 * 2 ** ((scale[k % 5] + 12 * (k // 5 % 3)) / 12) / 2, vol=0.22))
            if d_bad:
                mix.add(t, sound.kick(vol=0.18 + 0.04 * min(d_bad, 4)))
        if kind == "run" and lt == 0 and si == 0:
            mix.add(t, sound.whoosh(0.5, 0.2, seed))
        if kind == "ff" and lt == 0:
            mix.add(t, sound.whoosh(0.8, 0.3, seed + si))
        if kind == "run" and f == segs[si]["end"] - 40:        # result moment
            ok = segs[si]["result"]["ok"]
            mix.add(t, sound.win(0.35) if ok >= 0.6 * cfg["pop"] else sound.buzz(0.12))
        prev = (si, st["ok"], st["boom"]) if kind == "run" else None
    wav = out_path + ".wav"
    mix.write(wav)

    # colours above and below the picture, sampled from the first frame
    first = Image.open(os.path.join(cap, "f00000.jpg")).convert("RGB")
    fw, fh = first.size
    arr = np.asarray(first, dtype=np.float32) / 255
    top_col = tuple(arr[:6].mean(axis=(0, 1)))
    bot_col = tuple(arr[-6:].mean(axis=(0, 1)))

    vid = Video(out_path, wav, fps=FPS)
    ctx = vid.ctx
    cache = {}
    total_tries = cfg["pop"] * segs[-1]["gen"]
    for i, (kind, si, f, lt) in enumerate(tl):
        seg = segs[si]
        st = frames[f]
        if f not in cache:
            cache.clear()
            cache[f] = pil_to_surface(Image.open(os.path.join(cap, f"f{f:05d}.jpg")))
        ctx.set_source_rgb(*top_col)
        ctx.rectangle(0, 0, W, TOP + 2)
        ctx.fill()
        ctx.set_source_rgb(*bot_col)
        ctx.rectangle(0, TOP + fh - 2, W, H)
        ctx.fill()
        ctx.set_source_surface(cache[f], 0, TOP)
        ctx.paint()
        # soft fade from the plain top colour into the picture
        g = cairo.LinearGradient(0, TOP, 0, TOP + 60)
        g.add_color_stop_rgba(0, *top_col, 1)
        g.add_color_stop_rgba(1, *top_col, 0)
        ctx.set_source(g)
        ctx.rectangle(0, TOP, W, 60)
        ctx.fill()

        # title
        text(ctx, cfg["title"], W / 2, 200, 66, font=FONT, max_w=900)
        ctx.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(min(66, 66 * 900 / max(1, ctx.text_extents(cfg["title"]).x_advance)))
        tw = ctx.text_extents(cfg["title"]).x_advance
        emoji(ctx, cfg["icon"], W / 2 + tw / 2 + 48, 178, 70)
        text(ctx, "nothing pretrained · it learns by trial and error", W / 2, 262, 32, font=FONT,
             bold=False, col=(0.78, 0.84, 0.95))

        if kind in ("run", "ff"):
            # generation banner
            kk = pop_scale(lt / FPS, 0.3) if kind == "run" else 1
            if kk > 0.03:
                ctx.save()
                ctx.translate(W / 2, 410)
                ctx.scale(kk, kk)
                _pill(ctx, 0, -24, 640, 112, 0.6)
                text(ctx, f"GENERATION {seg['gen']:,}", 0, 2, 74, font=FONT)
                ctx.restore()
            cap_txt = cfg["captions"][seg["kind"]]
            if kind == "run" and f < seg["end"] - 40 and seg["kind"] + "_pre" in cfg["captions"]:
                cap_txt = cfg["captions"][seg["kind"] + "_pre"]
            a = ease((lt - 20) / 20) if kind == "run" else 1
            if a > 0:
                _pill(ctx, W / 2, 506, min(980, 30 + 22 * len(cap_txt)), 64, 0.5 * a)
                col = (1, 0.86, 0.3) if cap_txt in (cfg["captions"]["clear"], cfg["captions"]["hard_clear"]) else (1, 1, 1)
                text(ctx, cap_txt, W / 2, 520, 40, font=FONT, col=col, max_w=940)
            # live counters
            (ok_e, ok_w), (bad_e, bad_w) = cfg["ok"], cfg["bad"]
            for cx, e, v, word in ((W / 2 - 200, ok_e, st["ok"], ok_w), (W / 2 + 200, bad_e, st["boom"], bad_w)):
                _pill(ctx, cx, 610, 360, 84, 0.5)
                emoji(ctx, e, cx - 128, 610, 52)
                text(ctx, f"{v}", cx - 88, 628, 52, font=FONT, align="left")
                text(ctx, word, cx + 6, 624, 34, font=FONT, bold=False, align="left", col=(0.85, 0.88, 0.95))
            # result stamp
            hold0 = seg["end"] - 40
            if kind == "run" and f >= hold0:
                k2 = pop_scale((f - hold0) / FPS, 0.3)
                if k2 > 0.03:
                    ok = seg["result"]["ok"]
                    good = ok >= 0.6 * cfg["pop"]
                    ctx.save()
                    ctx.translate(W / 2, 900)
                    ctx.scale(k2, k2)
                    _pill(ctx, 0, -30, 820, 150, 0.72)
                    text(ctx, f"{ok} / {cfg['pop']} {cfg['ok'][1]}", 0, 4, 84, font=FONT,
                         col=(0.5, 1, 0.55) if good else ((1, 0.85, 0.35) if ok else (1, 0.45, 0.4)))
                    ctx.restore()
        if kind == "ff":
            a = min(1, lt / 10, (TR - lt) / 10)
            ctx.set_source_rgba(0.02, 0.03, 0.08, 0.6 * a)
            ctx.rectangle(0, TOP, W, H)
            ctx.fill()
            g0, g1 = seg["gen"], segs[si + 1]["gen"]
            gen = g1 if g1 - g0 <= 1 else int(g0 + (g1 - g0) * ease(lt / (TR - 8)))
            _pill(ctx, W / 2, 930, 760, 230, 0.8 * a)
            if g1 - g0 <= 1:              # straight on to a harder level: no training in between
                text(ctx, "LEVEL UP", W / 2 + 34, 890, 56, font=FONT, col=(1, 0.86, 0.3))
                emoji(ctx, "⬆️", W / 2 - 150, 870, 56)
            else:
                text(ctx, "TRAINING", W / 2 + 34, 890, 56, font=FONT, col=(0.6, 0.85, 1))
                emoji(ctx, "⏩", W / 2 - 150, 870, 56)
            text(ctx, f"generation {gen:,}", W / 2, 985, 80, font=FONT)
        if kind == "end":
            a = ease(lt / 20)
            ctx.set_source_rgba(0.02, 0.03, 0.08, 0.72 * a)
            ctx.rectangle(0, TOP, W, H)
            ctx.fill()
            k3 = pop_scale(lt / FPS, 0.35)
            if k3 > 0.03:
                ctx.save()
                ctx.translate(W / 2, 560)
                ctx.scale(k3, k3)
                text(ctx, f"{seg['gen']:,} generations", 0, 0, 92, font=FONT, col=(1, 0.86, 0.3))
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
                text(ctx, "What should it learn next?", -30, 0, 52, font=FONT)
                emoji(ctx, "👇", 385, -18, 58)
                ctx.restore()
                text(ctx, "comment below · follow for part 2", W / 2, 1260, 36, font=FONT, bold=False,
                     col=(0.8, 0.85, 0.95))
        vid.emit()
    vid.close()
    os.remove(wav)
    return {
        "length_s": round(dur, 2),
        "params": {"sim": cfg["title"], "gens": [s["gen"] for s in segs],
                   "results": [s["result"]["ok"] for s in segs]},
        "title": rng.choice(cfg["titles"]).format(last=segs[-1]["gen"]),
        "tags": ["ai", "machine learning", "neural network", "neuroevolution", "simulation", "ai learns", "genetic algorithm"],
        "hashtags": "#shorts #ai #machinelearning #simulation",
    }
