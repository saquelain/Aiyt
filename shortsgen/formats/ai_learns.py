"""AI Learns (12-24, the owner's idea): the owner's own neuroevolution simulations from the private
repo saquelain/ai-simulations (60 random neural-network brains, the best copied with mutations
each generation; nothing pretrained). One simulation runs unchanged in headless Chromium
(`shortsgen/aisim/capture.js`, Math.random seeded so a run is repeatable, the canvas sized for a
Short and its `evolve` hooked so we know when a generation ends).

One level per Short (owner, 12-26), one continuous run, no cuts (owner, 12-24): every generation
from 1 to the end plays in order. Between important generations the video flies through at hundreds
of times real speed; it slows to 3x real speed (or just enough faster that one lasts at most ~6 s)
for the generations that matter (generation 1, the first success, 20 successes, mastered = the
page's own CF.adv successes, a new record after that) and a stamp pops the moment it happens.

Clean, full-screen look (owner's reference, 12-26): the simulation fills the screen (rendered at
1080x1500, a soft blurred reflection of its bottom under YouTube's caption area); on top only "Generation N",
one "ok / pop" pill and the question "Can my AI learn to ...?". Icons, never emoji.

`sim` picks the simulation (SIMS below; each fixes its level). `tries` seeds are probed and the best
story is kept (everyone fails at first, then a real journey to mastery). 3D pages (three.js) render
with software WebGL: 0.5-1 s per frame.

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
from PIL import Image, ImageEnhance, ImageFilter

from .. import sound
from ..canvas import Video, W, H, text, pil_to_surface, pop_scale, ease, rrect
from ..icons import icon

FONT = "Inter Display"
FPS = 60
CAPTURE = os.path.join(os.path.dirname(__file__), "..", "aisim", "capture.js")
SLOW_X = 3               # milestones play at 3x real time (the pages' default speed)
GREEN, FIRE, GOLD, BLUE = (0.35, 0.9, 0.45), (1, 0.55, 0.2), (1, 0.84, 0.3), (0.6, 0.85, 1)
BOTTOM = 1500            # the simulation picture fills 0..1500 (YouTube covers below); its bottom row is stretched below
INK, GOOD, BADC, BLUEC = (0.08, 0.09, 0.13), (0.1, 0.55, 0.25), (0.85, 0.3, 0.15), (0.2, 0.45, 0.9)

# per simulation: wording, icon (Tabler outline), how many generations to probe
# per simulation: wording, the one level it plays (0-based; owner 12-26: one level per Short, chosen
# from a survey of how long each level takes to master: not instant, not endless), how many
# generations to probe. The wording fits that level; give a new level its own entry.
_D = dict(probe=260)
SIMS = {
    "rocket-landing": dict(_D, title="AI learns to land a rocket", one="rocket", many="rockets", level=0, probe=450,
                           ok="landed", bad="crashed", wins="landings", first_stamp="First landing!", tries="landing attempts"),
    "ski-jumping": dict(_D, title="AI learns to ski fly", one="jumper", many="jumpers", level=5,
                        ok="past K", bad="short / fell", wins="clean jumps", first_stamp="First clean jump!", tries="jumps"),
    "mountain-bike": dict(_D, title="AI learns to ride downhill", one="rider", many="riders", level=5,
                          ok="finished", bad="crashed", wins="finishes", first_stamp="First finish!", tries="rides"),
    "skateboard-halfpipe": dict(_D, title="AI learns a frontside 180", one="skater", many="skaters", level=2,
                                ok="landed", bad="fell", wins="clean 180s", first_stamp="First clean 180!", tries="tries"),
    "plane-landing": dict(_D, title="AI learns to land on a hilltop", one="plane", many="planes", level=5,
                          ok="landed", bad="crashed", wins="landings", first_stamp="First landing!", tries="landing attempts"),
    "pole-vault": dict(_D, title="AI learns to pole vault into a headwind", one="vaulter", many="vaulters", level=3,
                       ok="cleared", bad="missed", wins="clears", first_stamp="First clear!", tries="vaults"),
    "surfing": dict(_D, title="AI learns to surf a big wave", one="surfer", many="surfers", level=4,
                    ok="made it", bad="wiped out", wins="clean rides", first_stamp="First clean ride!", tries="rides"),
    # 3D pages (three.js; software WebGL here, so ~0.5-1 s per recorded frame: 20-40 min per Short)
    "drone": dict(_D, title="AI learns to fly a drone", one="drone", many="drones", level=0,
                  ok="hovered", bad="crashed", wins="hovers", first_stamp="First steady hover!", tries="flights"),
    # owner 12-26: the race car seen from the top (its follow camera, higher and almost straight down)
    "race-car": dict(_D, title="AI learns to drive a race car", one="car", many="cars", level=1, probe=200, view="follow",
                     patch=[["const d=glc.clientWidth<640?20:26;px=lx;py=d*.92;pz=lz+d*.5",
                             "const d=65;px=lx;py=d;pz=lz+d*.12"]],
                     ok="finished", bad="crashed", wins="finishes", first_stamp="First finish!", tries="laps"),
    "truck-parking": dict(_D, title="AI learns to park a truck", one="truck", many="trucks", level=3,
                          ok="parked", bad="missed", wins="parks", first_stamp="First park!", tries="parking attempts"),
    "sailing": dict(_D, title="AI learns to sail through rocks", one="boat", many="boats", level=5, probe=200, view="boat",
                    ok="finished", bad="failed", wins="finishes", first_stamp="First finish!", tries="races"),
    "robot-arm": dict(_D, title="AI learns to pick and place", one="arm", many="arms", level=3, probe=360,
                      ok="placed", bad="failed", wins="placements", first_stamp="First pick and place!", tries="tries"),
    "swimming-fish": dict(_D, title="AI learns to escape a barracuda", one="fish", many="fish", level=5, probe=220, view="fish",
                          ok="escaped", bad="caught", wins="escapes", first_stamp="First escape!", tries="swims"),
}


def _node(plan, tmp):
    path = os.path.join(tmp, "plan.json")
    with open(path, "w") as f:
        json.dump(plan, f)
    env = dict(os.environ)
    root = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
    env["NODE_PATH"] = root + (":" + env["NODE_PATH"] if env.get("NODE_PATH") else "")
    subprocess.run(["node", CAPTURE, path], check=True, env=env)


def _milestones(hist, adv, pop):
    """One level only (owner, 12-26). [(kind, gen, threshold)] in order; threshold = success count
    at which the stamp pops (None = at the end of the generation). None if never mastered."""
    m = next((x for x in hist if x["ok"] >= adv), None)
    if m is None or m["gen"] < 4:
        return None
    ms = [("first", 1, None)]
    fo = next((x for x in hist if x["ok"] >= 1), None)
    tw = next((x for x in hist if x["ok"] >= 20), None)
    if fo and 1 < fo["gen"] < m["gen"] - 1:
        ms.append(("first_ok", fo["gen"], 1))
    if tw and adv > 24 and ms[-1][1] + 2 < tw["gen"] < m["gen"] - 2:
        ms.append(("twenty", tw["gen"], 20))
    ms.append(("mastered", m["gen"], adv))
    after = [x for x in hist if x["gen"] > m["gen"] + 2]
    if after:
        rec = max(after, key=lambda x: x["ok"])
        if rec["ok"] >= adv + max(5, 0.12 * pop):
            ms.append(("record", rec["gen"], rec["ok"]))
    return ms


def _score(ms, hist, pop):
    """Prefer: everyone fails at first, a real journey to mastery (not instant, not endless), more beats."""
    g_m = dict((k, g) for k, g, _ in ms)["mastered"]
    return len(ms) * 6 - hist[0]["ok"] * 2 + min(g_m, 120) * 0.08 - max(0, g_m - 300) * 0.1


def _schedule(ms, hist, slow, fast_s=9.0, r=0.12, cap_s=6.0):
    """stepAll() calls per frame for every generation: `slow` (3x real time) at milestones, or just
    fast enough that a milestone generation lasts at most cap_s seconds; easing to fast between.
    Returns (K per generation, {milestone gen: its K})."""
    G = ms[-1][1]
    mg = [g for _, g, _ in ms]
    steps = [hist[g - 1]["steps"] for g in range(1, G + 1)]
    mk = {g: max(slow, steps[g - 1] / (cap_s * FPS)) for g in mg}
    dist = [min(abs(g - m) for m in mg) for g in range(1, G + 1)]
    n_far = sum(1 for d in dist if d >= 3)
    fmin = max(0.12, min(4.0, fast_s * FPS / max(1, n_far)))
    K = []
    for i in range(G):
        near = min(mg, key=lambda m: abs(m - (i + 1)))
        sf = steps[i] / mk[near]
        f = sf if dist[i] == 0 else max(fmin, sf * r ** dist[i])
        K.append(mk[i + 1] if dist[i] == 0 else max(mk[near], steps[i] / f))
    return K, mk


def make(out_path, seed, sim="rocket-landing", sims_root="/home/user/ai-simulations", tries=3, fast_s=9.0,
         level=None, **_):
    cfg = SIMS[sim]
    seed = int(seed)
    rng = random.Random(seed)
    tmp = tempfile.mkdtemp(prefix="ai_learns_")
    try:
        lvl = int(cfg["level"] if level is None else level)
        best = None
        for k in range(int(tries)):
            base = {"sim": sim, "root": sims_root, "seed": seed * 7919 + 1 + 104729 * k,
                    "width": W, "height": BOTTOM, "level": lvl, "view": cfg.get("view"),
                    "patch": cfg.get("patch")}
            _node({**base, "probe": int(cfg["probe"]), "extra": 40, "out": os.path.join(tmp, f"probe{k}")}, tmp)
            pr = json.load(open(os.path.join(tmp, f"probe{k}", "probe.json")))
            hist, adv = pr["hist"], pr["adv"] or 20
            ms = _milestones(hist, adv, hist[0]["pop"])
            if ms is None:
                continue
            sc = _score(ms, hist, hist[0]["pop"])
            if best is None or sc > best[0]:
                best = (sc, base, ms, pr)
        if best is None:
            raise SystemExit(f"{sim} level {lvl}: no run mastered it within {cfg['probe']} generations")
        _, base, ms, pr = best
        slow = SLOW_X / (pr["dt"] * 60)
        K, mk = _schedule(ms, pr["hist"], slow, float(fast_s))
        cap = os.path.join(tmp, "cap")
        rs = [[x["rs0"], x["rs1"]] for x in pr["hist"][:len(K)]]
        _node({**base, "out": cap, "schedule": {"K": K, "hold": {g: 45 for _, g, _ in ms}, "rs": rs}}, tmp)
        meta = json.load(open(os.path.join(cap, "meta.json")))
        frames = meta["frames"]
        # the recording must have learned exactly like the probe, or the stamps would be wrong
        drift = [(a["gen"], a["ok"], b["ok"]) for a, b in zip(pr["hist"], meta["gens"])
                 if (a["ok"], a["bad"], a["level"]) != (b["ok"], b["bad"], b["level"])]
        if drift:
            raise SystemExit(f"{sim}: recording drifted from the probe at {len(drift)} generations, first {drift[:3]}")
        return _compose(out_path, seed, sim, cfg, cap, frames, ms, pr, mk, rng, lvl)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _pill(ctx, cx, cy, w, h, col=(1, 1, 1), alpha=0.94):
    """White rounded pill with a soft shadow (readable over any simulation picture)."""
    for k, a in ((10, 0.05), (6, 0.07), (3, 0.09)):
        rrect(ctx, cx - w / 2 - k / 2, cy - h / 2 - k / 2 + 5, w + k, h + k, (h + k) / 2)
        ctx.set_source_rgba(0, 0, 0, a * alpha)
        ctx.fill()
    rrect(ctx, cx - w / 2, cy - h / 2, w, h, h / 2)
    ctx.set_source_rgba(*col, alpha)
    ctx.fill()


def _text_w(ctx, s, size, bold=True):
    ctx.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size)
    return ctx.text_extents(s).x_advance


def _pill_text(ctx, s, cx, cy, size, col=INK, bold=True, pad=46, min_w=0, icon_name=None, icol=None):
    """Text centred in a white pill whose centre is (cx, cy)."""
    tw = _text_w(ctx, s, size, bold)
    px = size * 1.05 if icon_name else 0
    gap = 14 if icon_name else 0
    w = max(min_w, min(1000, tw + px + gap + 2 * pad))
    k = min(1, (w - 2 * pad) / (tw + px + gap))
    size, tw, px = size * k, tw * k, px * k
    _pill(ctx, cx, cy, w, size * 1.75)
    x0 = cx - (tw + px + gap) / 2
    base = cy + size * 0.36
    if icon_name:
        icon(ctx, icon_name, x0 + px / 2, cy, px, icol or col)
    text(ctx, s, x0 + px + gap, base, size, font=FONT, col=col, align="left", bold=bold, max_w=4000)


def _big(ctx, s, cx, y, size):
    """Big white heading with a dark outline, readable over sky, sea or ground."""
    text(ctx, s, cx, y, size, font=FONT, col=(1, 1, 1), outline=size * 0.09, outline_col=(0.06, 0.08, 0.13))


def _compose(out_path, seed, sim, cfg, cap, frames, ms, pr, mk, rng, lvl):
    hist, dt, levels = pr["hist"], pr["dt"], pr["levels"]
    pop = hist[0]["pop"]
    mkind = {g: (k, thr) for k, g, thr in ms}
    G = ms[-1][1]
    END = 200
    n_run = len(frames)
    total = n_run + END
    dur = total / FPS
    is_slow = [st["gen"] in mk and st["K"] <= mk[st["gen"]] * 1.01 for st in frames]
    question = "Can my AI learn to " + cfg["title"].split(" learns to ", 1)[1] + "?"

    pop_at = {}                                # frame where each milestone's stamp pops
    for i, st in enumerate(frames):
        g = st["gen"]
        if g in mkind and g not in pop_at and is_slow[i]:
            thr = mkind[g][1]
            if (thr is not None and st["ok"] >= thr) or (thr is None and st.get("hold") == 0):
                pop_at[g] = i
    for g in mkind:
        if g not in pop_at:
            pop_at[g] = next(i for i, st in enumerate(frames) if st["gen"] == g and st.get("hold") == 0)
    stamps = sorted((i, g) for g, i in pop_at.items())

    # sound: original bed, a mallet note per success while slow, ticks while fast, a soft thud
    # per failure, a chime when a stamp pops
    mix = sound.Mix(dur + 1)
    mix.add(0, sound.song(dur + 0.5, seed=seed, bpm=104, vol=0.45))
    scale = [0, 2, 4, 7, 9]
    prev, last_tick = None, -1
    for i, st in enumerate(frames):
        t = i / FPS
        if prev and prev["gen"] == st["gen"] and is_slow[i]:
            for j in range(min(st["ok"] - prev["ok"], 3)):
                k = st["ok"] - j
                mix.add(t + j * 0.03, sound.mallet(261.6 * 2 ** ((scale[k % 5] + 12 * (k // 5 % 3)) / 12), vol=0.22))
            if st["bad"] > prev["bad"]:
                mix.add(t, sound.kick(vol=0.12 + 0.03 * min(st["bad"] - prev["bad"], 4)))
        if prev and st["gen"] != prev["gen"] and not is_slow[i] and i - last_tick >= 4:
            mix.add(t, sound.tick(0.12))
            last_tick = i
        prev = st
    for i, g in stamps:
        mix.add(i / FPS, sound.buzz(0.12) if mkind[g][0] == "first" else sound.win(0.33))
    mix.add(n_run / FPS, sound.whoosh(0.6, 0.25, seed))
    wav = out_path + ".wav"
    mix.write(wav)

    first = Image.open(os.path.join(cap, "f00000.jpg")).convert("RGB")
    fh = first.size[1]

    vid = Video(out_path, wav, fps=FPS)
    ctx = vid.ctx
    surf = None
    bot = None
    for i in range(total):
        f = min(i, n_run - 1)
        st = frames[f]
        g = st["gen"]
        if i < n_run or surf is None:
            im = Image.open(os.path.join(cap, f"f{f:05d}.jpg")).convert("RGB")
            surf = pil_to_surface(im)
            # below the picture (YouTube's caption area): a soft, dimmed reflection of its bottom part
            bot = pil_to_surface(ImageEnhance.Brightness(
                im.crop((0, fh - (H - fh), W, fh)).transpose(Image.FLIP_TOP_BOTTOM).resize((W // 16, (H - fh) // 16))
                .filter(ImageFilter.GaussianBlur(1.5)).resize((W, H - fh + 4))).enhance(0.72))
        ctx.set_source_surface(bot, 0, fh - 2)
        ctx.paint()
        ctx.set_source_surface(surf, 0, 0)
        ctx.paint()

        if i < n_run:
            _big(ctx, f"Generation {g:,}", W / 2, 300, 96)
            _pill_text(ctx, f"{st['ok']} / {pop} {cfg['ok']}", W / 2, 378, 44, min_w=420)
            _pill_text(ctx, question, W / 2, 470, 42, bold=True)
            # milestone stamp, the moment it happens
            slow_now = is_slow[f]
            if g in pop_at and f >= pop_at[g] and slow_now:
                k2 = pop_scale((f - pop_at[g]) / FPS, 0.3)
                if k2 > 0.03:
                    kind = mkind[g][0]
                    good = kind != "first"
                    label = {"first": f"All {pop} {cfg['bad'].split(' /')[0]}" if st["ok"] == 0 else f"Only {st['ok']} by luck",
                             "first_ok": cfg["first_stamp"].capitalize(), "twenty": f"20 {cfg['wins']}!",
                             "mastered": "It learned!", "record": "New record!"}[kind]
                    ctx.save()
                    ctx.translate(W / 2, 600)
                    ctx.scale(k2, k2)
                    _pill_text(ctx, label, 0, 0, 58, col=GOOD if good else BADC,
                               icon_name="trophy" if good else "circle-x", icol=GOLD if good else BADC)
                    ctx.restore()
        else:
            lt = i - n_run
            a = ease(lt / 20)
            ctx.set_source_rgba(0.02, 0.03, 0.08, 0.55 * a)
            ctx.rectangle(0, 0, W, H)
            ctx.fill()
            best = max(x["ok"] for x in hist[:G])
            for dt_s, y, fn in ((0.0, 560, lambda: _big(ctx, f"Generation 1: {hist[0]['ok']} {cfg['ok']}", 0, 0, 74)),
                                (0.35, 680, lambda: _big(ctx, f"Generation {G}: {best} {cfg['ok']}", 0, 0, 74)),
                                (0.9, 860, lambda: _pill_text(ctx, "What should my AI learn next?", 0, 0, 48,
                                                              icon_name="message-circle", icol=BLUEC))):
                kk = pop_scale(lt / FPS - dt_s, 0.35)
                if kk > 0.03:
                    ctx.save()
                    ctx.translate(W / 2, y)
                    ctx.scale(kk, kk)
                    fn()
                    ctx.restore()
        vid.emit()
    vid.close()
    os.remove(wav)
    return {
        "length_s": round(dur, 2),
        "params": {"sim": sim, "gens": G, "milestones": [[k, g] for k, g, _ in ms], "level": lvl + 1,
                   "level_name": levels[lvl] if lvl < len(levels) else ""},
        "title": f"{cfg['title']}: generation 1 vs {G}",
        "tags": ["ai", "machine learning", "neural network", "neuroevolution", "simulation", "ai learns",
                 "genetic algorithm", cfg["many"]],
        "hashtags": "#shorts #ai #machinelearning #simulation",
    }
