"""AI Learns (12-24, the owner's idea): the owner's own neuroevolution simulations from the private
repo saquelain/ai-simulations (60 random neural-network brains, the best copied with mutations
each generation; nothing pretrained). One simulation runs unchanged in headless Chromium
(`shortsgen/aisim/capture.js`, Math.random seeded so a run is repeatable, the canvas sized for a
Short and its `evolve` hooked so we know when a generation ends).

One continuous run, no cuts (owner, 12-24): every generation from 1 to the end plays in order.
Between important generations the video flies through at hundreds of times real speed; it eases
down to 3x real speed (or just enough faster that one lasts at most ~6 s) for the generations that matter (generation 1, the first success, 20
successes, mastering level 1, the first try at a harder level, mastering that) and a stamp pops
the moment the milestone happens. Live generation counter, speed tag, success/fail counters and
a per-generation chart. Icons, never emoji (owner, 12-24): Tabler icons via `shortsgen.icons`.

`sim` picks the simulation (SIMS below). Each training run is probed first; of `tries` seeds and
every harder level, the most dramatic story is kept (the harder level's first try fails, then it
is mastered; later levels score higher).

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
from ..canvas import Video, W, H, text, pil_to_surface, pop_scale, ease, rrect
from ..icons import icon

FONT = "Inter Display"
FPS = 60
CAPTURE = os.path.join(os.path.dirname(__file__), "..", "aisim", "capture.js")
SLOW_X = 3               # milestones play at 3x real time (the pages' default speed)
GREEN, FIRE, GOLD, BLUE = (0.35, 0.9, 0.45), (1, 0.55, 0.2), (1, 0.84, 0.3), (0.6, 0.85, 1)
TOP, BOTTOM = 650, 1500  # the simulation picture fills this band (YouTube covers below 1500)
BAND = (0.055, 0.075, 0.13)

# per simulation: wording, icon (Tabler outline), how many generations to probe
SIMS = {
    "rocket-landing": dict(title="AI learns to land a rocket", icon="rocket", one="rocket", many="rockets",
                           verb="fly", win="land", wins="landings", ok="landed", bad="crashed", probe=700,
                           first_stamp="FIRST LANDING!", tries="landing attempts"),
    "ski-jumping": dict(title="AI learns to ski jump", icon="ski-jumping", one="jumper", many="jumpers",
                        verb="jump", win="land past the K-line", wins="clean jumps", ok="past K", bad="short / fell",
                        probe=260, first_stamp="FIRST CLEAN JUMP!", tries="jumps"),
    "mountain-bike": dict(title="AI learns to ride a mountain bike", icon="bike", one="rider", many="riders",
                          verb="ride", win="reach the finish", wins="finishes", ok="finished", bad="crashed / stuck",
                          probe=200, first_stamp="FIRST FINISH!", tries="rides"),
    "skateboard-halfpipe": dict(title="AI learns to skateboard", icon="skateboarding", one="skater", many="skaters",
                                verb="skate", win="pull it off", wins="clean runs", ok="made it", bad="failed",
                                probe=200, first_stamp="FIRST CLEAN RUN!", tries="runs"),
    "plane-landing": dict(title="AI learns to land a plane", icon="plane-arrival", one="plane", many="planes",
                          verb="fly", win="land", wins="landings", ok="landed", bad="crashed",
                          probe=260, first_stamp="FIRST LANDING!", tries="landing attempts"),
    "pole-vault": dict(title="AI learns to pole vault", icon="run", one="vaulter", many="vaulters",
                       verb="vault", win="clear the bar", wins="clears", ok="cleared", bad="missed",
                       probe=200, first_stamp="FIRST CLEAR!", tries="vaults"),
    "surfing": dict(title="AI learns to surf", icon="ripple", one="surfer", many="surfers",
                    verb="surf", win="ride it out", wins="clean rides", ok="made it", bad="wiped out",
                    probe=200, first_stamp="FIRST CLEAN RIDE!", tries="rides"),
}


def _node(plan, tmp):
    path = os.path.join(tmp, "plan.json")
    with open(path, "w") as f:
        json.dump(plan, f)
    env = dict(os.environ)
    root = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
    env["NODE_PATH"] = root + (":" + env["NODE_PATH"] if env.get("NODE_PATH") else "")
    subprocess.run(["node", CAPTURE, path], check=True, env=env)


def _milestones(hist, adv, hard):
    """[(kind, gen, threshold)] in order; threshold = success count at which the stamp pops
    (None = at the end of the generation). None if `hard` was never mastered."""
    l0 = [x for x in hist if x["level"] == 0]
    if len(l0) == len(hist):
        return None
    clear = l0[-1]
    ms = [("first", 1, None)]
    fo = next((x for x in l0 if x["ok"] >= 1), None)
    tw = next((x for x in l0 if x["ok"] >= 20), None)
    if fo and 1 < fo["gen"] < clear["gen"]:
        ms.append(("first_ok", fo["gen"], 1))
    if tw and tw["gen"] < clear["gen"] and tw["gen"] > ms[-1][1] + 2 and adv > 22:
        ms.append(("twenty", tw["gen"], 20))
    ms.append(("clear", clear["gen"], adv))
    hl = [x for x in hist if x["level"] == hard]
    if not hl:
        return None
    if any(x["level"] > hard for x in hist):
        hc = hl[-1]
    else:
        hc = max(hl, key=lambda x: x["ok"])
        if hc["ok"] < adv:
            return None
    if hc["gen"] == hl[0]["gen"]:
        return None
    ms += [("hard_first", hl[0]["gen"], None), ("hard_clear", hc["gen"], min(adv, hc["ok"]))]
    return ms


def _score(ms, hist, pop):
    d = {k: hist[g - 1] for k, g, _ in ms}
    return (pop - d["hard_first"]["ok"]) * 1.2 + d["hard_clear"]["ok"] + len(ms) * 6 \
        + 12 * d["hard_first"]["level"] - max(0, d["hard_clear"]["gen"] - 600) * 0.1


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


def make(out_path, seed, sim="rocket-landing", sims_root="/home/user/ai-simulations", tries=4, fast_s=9.0, **_):
    cfg = SIMS[sim]
    seed = int(seed)
    rng = random.Random(seed)
    tmp = tempfile.mkdtemp(prefix="ai_learns_")
    try:
        best = None
        for k in range(int(tries)):
            base = {"sim": sim, "root": sims_root, "seed": seed * 7919 + 1 + 104729 * k,
                    "width": W, "height": BOTTOM - TOP}
            _node({**base, "probe": int(cfg["probe"]), "out": os.path.join(tmp, f"probe{k}")}, tmp)
            pr = json.load(open(os.path.join(tmp, f"probe{k}", "probe.json")))
            hist, adv = pr["hist"], pr["adv"] or 40
            for lvl in range(1, len(pr["levels"])):
                ms = _milestones(hist, adv, lvl)
                if ms is None:
                    continue
                sc = _score(ms, hist, hist[0]["pop"])
                if best is None or sc > best[0]:
                    best = (sc, base, ms, pr)
        if best is None:
            raise SystemExit(f"{sim}: no run mastered a harder level within {cfg['probe']} generations")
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
        return _compose(out_path, seed, sim, cfg, cap, frames, ms, pr, mk, rng)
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


def _icon_text(ctx, name, s, cx, y, size, col=(1, 1, 1), icol=None, style="filled", bold=True, max_w=980):
    """Icon then text, centred together on cx (y = text baseline); shrinks to fit max_w."""
    tw = _text_w(ctx, s, size, bold)
    k = min(1, max_w / (size * 1.05 + 16 + tw))
    size *= k
    tw *= k
    px = size * 1.05
    x0 = cx - (px + 16 + tw) / 2
    icon(ctx, name, x0 + px / 2, y - size * 0.36, px, icol or col, style)
    text(ctx, s, x0 + px + 16, y, size, font=FONT, col=col, align="left", bold=bold, max_w=4000)


def _caption(ctx, s, y, alpha=1.0, col=(1, 1, 1), name=None, icol=None):
    w = min(1010, 60 + _text_w(ctx, s, 40) + (56 if name else 0))
    _pill(ctx, W / 2, y - 14, w, 66, 0.62 * alpha)
    if name:
        _icon_text(ctx, name, s, W / 2, y, 40, col=col, icol=icol)
    else:
        text(ctx, s, W / 2, y, 40, font=FONT, col=col, max_w=960)


def _compose(out_path, seed, sim, cfg, cap, frames, ms, pr, mk, rng):
    hist, dt, levels = pr["hist"], pr["dt"], pr["levels"]
    pop = hist[0]["pop"]
    mkind = {g: (k, thr) for k, g, thr in ms}
    hard_lvl = hist[ms[-1][1] - 1]["level"]
    G = ms[-1][1]
    END = 210
    n_run = len(frames)
    total = n_run + END
    dur = total / FPS
    is_slow = [st["gen"] in mk and st["K"] <= mk[st["gen"]] * 1.01 for st in frames]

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

    pre = {"first": f"Random brains. Nobody told them how to {cfg['verb']}.",
           "first_ok": f"Will a single {cfg['one']} {cfg['win']}?",
           "twenty": f"Can 20 of them {cfg['win']}?",
           "clear": "Mastering this unlocks the next level...",
           "hard_clear": "Can it master this level too?"}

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
        mix.add(i / FPS, sound.buzz(0.12) if mkind[g][0] in ("first", "hard_first") else sound.win(0.33))
    mix.add(n_run / FPS, sound.whoosh(0.6, 0.25, seed))
    wav = out_path + ".wav"
    mix.write(wav)

    first = Image.open(os.path.join(cap, "f00000.jpg")).convert("RGB")
    fh = first.size[1]
    bot_col = tuple((np.asarray(first, dtype=np.float32)[-6:] / 255).mean(axis=(0, 1)))
    ok_by_gen = [x["ok"] for x in hist[:G]]

    vid = Video(out_path, wav, fps=FPS)
    ctx = vid.ctx
    surf = None
    level_seen, toast = frames[0]["level"], None
    for i in range(total):
        f = min(i, n_run - 1)
        st = frames[f]
        g = st["gen"]
        if i < n_run or surf is None:
            surf = pil_to_surface(Image.open(os.path.join(cap, f"f{f:05d}.jpg")))
        gr = cairo.LinearGradient(0, 0, 0, TOP)
        gr.add_color_stop_rgb(0, *BAND)
        gr.add_color_stop_rgb(1, BAND[0] * 1.5, BAND[1] * 1.5, BAND[2] * 1.5)
        ctx.set_source(gr)
        ctx.rectangle(0, 0, W, TOP + 2)
        ctx.fill()
        ctx.set_source_rgb(*bot_col)
        ctx.rectangle(0, TOP + fh - 2, W, H)
        ctx.fill()
        ctx.set_source_surface(surf, 0, TOP)
        ctx.paint()

        _icon_text(ctx, cfg["icon"], cfg["title"], W / 2, 205, 62, style="outline", max_w=960)
        text(ctx, "nothing pretrained · it learns by trial and error", W / 2, 258, 32, font=FONT,
             bold=False, col=(0.72, 0.78, 0.9))

        if i < n_run:
            slow_now = is_slow[f]
            text(ctx, f"GENERATION {g:,}", W / 2, 372, 76, font=FONT)
            xs = st["K"] * dt * 60
            spd = f"{xs:,.0f}x speed"
            _icon_text(ctx, "player-play" if slow_now else "player-track-next", spd, W / 2, 428, 30,
                       col=(0.85, 0.88, 0.95) if slow_now else BLUE, bold=False)
            for cx, name, col, v, word in ((W / 2 - 215, "circle-check", GREEN, st["ok"], cfg["ok"]),
                                           (W / 2 + 215, "circle-x", FIRE, st["bad"], cfg["bad"])):
                _pill(ctx, cx, 500, 400, 76, 0.9)
                icon(ctx, name, cx - 158, 500, 48, col)
                text(ctx, f"{v}", cx - 120, 517, 48, font=FONT, align="left")
                text(ctx, word, cx - 50, 513, 30, font=FONT, bold=False, align="left",
                     col=(0.8, 0.84, 0.92), max_w=240)
            # chart: successes per generation so far
            x0, x1, yb, hh = 110, 970, 622, 54
            ctx.set_source_rgba(1, 1, 1, 0.06)
            ctx.rectangle(x0, yb - hh, x1 - x0, hh)
            ctx.fill()
            bw = (x1 - x0) / G
            ctx.set_source_rgba(*GREEN, 0.95)
            for gi in range(min(g - (0 if st.get("hold") is not None else 1), G)):
                v = ok_by_gen[gi] / pop
                if v > 0:
                    ctx.rectangle(x0 + gi * bw, yb - v * hh, max(1.2, bw), v * hh)
            ctx.fill()
            # caption while a milestone generation plays (never gives the result away)
            kind = mkind.get(g, (None,))[0] if slow_now else None
            if kind == "hard_first":
                _caption(ctx, f"Harder: level {hard_lvl + 1}, {levels[hard_lvl]}", 712, col=GOLD,
                         name="arrow-big-up", icol=GOLD)
            elif kind and (f < pop_at[g] or kind == "first"):
                _caption(ctx, pre[kind], 712)
            # level change while flying through
            if st["level"] != level_seen:
                level_seen = st["level"]
                if not (slow_now and kind == "hard_first"):
                    toast = (i, st["level"])
            if toast and i - toast[0] < 90 and not kind:
                a = min(1, (i - toast[0]) / 8, (90 - (i - toast[0])) / 12)
                if a > 0:
                    ctx.push_group()
                    _caption(ctx, f"Level {toast[1] + 1} unlocked: {levels[toast[1]]}", 712, col=GOLD,
                             name="arrow-big-up", icol=GOLD)
                    ctx.pop_group_to_source()
                    ctx.paint_with_alpha(a)
            # milestone stamp
            if g in pop_at and f >= pop_at[g] and slow_now:
                k2 = pop_scale((f - pop_at[g]) / FPS, 0.3)
                if k2 > 0.03:
                    kind = mkind[g][0]
                    good = kind not in ("first", "hard_first")
                    label = {"first": "Every single one failed" if st["ok"] == 0 else f"Only {st['ok']} by luck",
                             "first_ok": cfg["first_stamp"], "twenty": f"20 {cfg['wins'].upper()}!",
                             "clear": "LEVEL 1 MASTERED!",
                             "hard_first": "Back to failing" if st["ok"] <= pop * 0.15 else f"Only {st['ok']} on the first try",
                             "hard_clear": f"LEVEL {hard_lvl + 1} MASTERED!"}[kind]
                    ctx.save()
                    ctx.translate(W / 2, 930)
                    ctx.scale(k2, k2)
                    _pill(ctx, 0, -10, 900, 180, 0.78)
                    _icon_text(ctx, "trophy" if good else "circle-x", label, 0, -14, 62,
                               col=GOLD if good else (1, 0.62, 0.48), icol=GOLD if good else FIRE, max_w=840)
                    text(ctx, f"{st['ok']} of {pop} {cfg['ok']}", 0, 54, 42, font=FONT, bold=False, col=(0.85, 0.9, 1))
                    ctx.restore()
        else:
            lt = i - n_run
            a = ease(lt / 20)
            ctx.set_source_rgba(0.02, 0.03, 0.08, 0.8 * a)
            ctx.rectangle(0, 300, W, H)
            ctx.fill()
            for dt_s, y, lines in ((0, 560, [(f"{G:,} generations", 92, GOLD, True),
                                             (f"{pop * G:,} {cfg['tries']}", 50, (1, 1, 1), False)]),
                                   (0.6, 860, [("Nobody told it how.", 62, (1, 1, 1), True),
                                               ("It learned from a score alone.", 48, (0.85, 0.9, 1), False)])):
                kk = pop_scale(lt / FPS - dt_s, 0.35)
                if kk > 0.03:
                    ctx.save()
                    ctx.translate(W / 2, y)
                    ctx.scale(kk, kk)
                    for j, (s2, sz, col, bold) in enumerate(lines):
                        text(ctx, s2, 0, 0 if j == 0 else 86, sz, font=FONT, col=col, bold=bold)
                    ctx.restore()
            k5 = pop_scale(lt / FPS - 1.3, 0.35)
            if k5 > 0.03:
                ctx.save()
                ctx.translate(W / 2, 1150)
                ctx.scale(k5, k5)
                _pill(ctx, 0, -18, 900, 120, 0.9)
                _icon_text(ctx, "message-circle", "What should it learn next?", 0, 0, 52, icol=BLUE)
                ctx.restore()
                text(ctx, "comment below · follow for part 2", W / 2, 1260, 36, font=FONT, bold=False,
                     col=(0.8, 0.85, 0.95))
        vid.emit()
    vid.close()
    os.remove(wav)
    return {
        "length_s": round(dur, 2),
        "params": {"sim": sim, "gens": G, "milestones": [[k, g] for k, g, _ in ms], "hard_level": hard_lvl + 1,
                   "hard_name": levels[hard_lvl]},
        "title": f"{cfg['title']}: generation 1 vs {G}",
        "tags": ["ai", "machine learning", "neural network", "neuroevolution", "simulation", "ai learns",
                 "genetic algorithm", cfg["many"]],
        "hashtags": "#shorts #ai #machinelearning #simulation",
    }
