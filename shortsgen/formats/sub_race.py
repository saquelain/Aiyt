"""Subscriber race (12-30, the owner's idea: "race among all of them, and then winners shows on the screen";
"profile pictures of all my subscribers"; top 3 on a podium).

Every subscriber the API can list (public subscriptions only) is a marble with their profile picture.
They drop through a course built from the seed (peg fields, zigzag ramps, spinning bars, funnels) with
real rigid-body physics (pymunk: gravity, bounces, friction; nothing steers a marble). The camera
follows the leader. The top row is the podium: 1st, 2nd and 3rd fill in with the picture as each one
crosses the line. At the end the podium goes on the dimmed board with the names, and the call to action
is the point of the format: subscribe to race in the next one.

Look: the satisfying formats' `_look.py` (one caption line on top that carries the drama, a plain row
under it, nothing drawn over the race). Pictures are cached in out/subs/ and never committed.
Research 12-30: no big "subscriber race" niche on Shorts (small channels, tens of thousands of views);
the value is the reason to subscribe, so judge it on subscribers gained, not views.
"""
import math
import random
import re
import unicodedata

import cairo
import numpy as np
import pymunk
from PIL import Image, ImageDraw

from .. import sound, subs
from . import _look as L
from ..canvas import Video, W, H, text, pop_scale, ease, pil_to_surface, hsv

FPS, SUB = 60, 4
R = 44                         # marble radius (px): big enough to recognise a face (30 was too small, 12-30)
X0, X1 = 100, 980              # course walls: inside YouTube's safe play area
VIEW_Y0, VIEW_Y1 = 470, 1500   # where the course is shown on screen
G = 2300.0
MEDAL = [(1.0, 0.8, 0.25), (0.8, 0.83, 0.88), (0.86, 0.55, 0.3)]
TITLES = [
    "{n} subscribers race 🏁 are you in it? comment JOIN",
    "My subscribers raced each other 🏁 who won?",
    "{n} subscribers, 1 winner 🏆 find yourself!",
]


def _clean(name):
    """Letters, digits, spaces and simple punctuation only (the font has no ♤ etc.)."""
    s = "".join(c for c in name if unicodedata.category(c)[0] in "LNZ" or c in "._-'&")
    s = re.sub(r"\s+", " ", s).strip(" ._-")
    return (s[:16] + "…") if len(s) > 17 else (s or "Subscriber")


def _course(rng):
    """Static segments (a, b, radius), pegs (x, y, r), spinners (x, y, half length, speed), finish y."""
    segs, pegs, spins = [], [], []
    y = 330                                                # the gate is at y=300
    kinds = ["pegs", "zig", "spin", "pegs", "funnel", "zig", "spin", "pegs"]
    rng.shuffle(kinds)
    kinds = ["pegs"] + [k for k in kinds if k != kinds[0]][:4] + ["funnel"]
    for kind in kinds:
        if kind == "pegs":
            rows = rng.randint(5, 7)
            sp = rng.choice((176, 186, 196))
            for r_ in range(rows):
                off = sp / 2 if r_ % 2 else 0
                x = X0 + 50 + off + rng.uniform(-6, 6)
                while x < X1 - 30:
                    pegs.append((x, y + 70 + r_ * 140, 12))
                    x += sp
            y += 70 + rows * 140 + 50
        elif kind == "zig":
            n = rng.randint(3, 4)
            side = rng.choice((0, 1))
            gap = 2 * R + 130
            for k in range(n):
                drop = rng.uniform(110, 150)
                if (k + side) % 2 == 0:
                    a, b = (X0, y), (X1 - gap, y + drop)
                else:
                    a, b = (X1, y), (X0 + gap, y + drop)
                segs.append((a, b, 7))
                y += drop + 2 * R + 110
            y += 60
        elif kind == "spin":
            for k in range(2):
                sx = (X0 + X1) / 2 + (-1 if (k + rng.random() > 0.5) else 1) * 200
                spins.append((sx, y + 160, 165, rng.choice((-1, 1)) * rng.uniform(1.8, 2.6)))
                pegs += [(sx - 330 if sx > 540 else sx + 330, y + 160, 13)]
                y += 340
            y += 40
        elif kind == "funnel":
            mid = (X0 + X1) / 2 + rng.uniform(-90, 90)
            segs.append(((X0, y), (mid - 2.6 * R, y + 260), 7))
            segs.append(((X1, y), (mid + 2.6 * R, y + 260), 7))
            y += 400
    finish = y + 120
    return segs, pegs, spins, finish


def _simulate(racers, seed, max_t=48.0):
    rng = random.Random(seed)
    segs, pegs, spins, finish = _course(rng)
    space = pymunk.Space()
    space.gravity = (0, G)
    st = space.static_body
    bottom = finish + 900
    shapes = [pymunk.Segment(st, (X0, -400), (X0, bottom), 6), pymunk.Segment(st, (X1, -400), (X1, bottom), 6),
              pymunk.Segment(st, (X0, bottom), (X1, bottom), 6)]
    shapes += [pymunk.Segment(st, a, b, r) for a, b, r in segs]
    shapes += [pymunk.Circle(st, r, (x, y)) for x, y, r in pegs]
    for s in shapes:
        s.elasticity, s.friction = 0.55, 0.5
    space.add(*shapes)
    gate = pymunk.Segment(st, (X0, 300), (X1, 300), 6)
    gate.elasticity, gate.friction = 0.2, 0.5
    space.add(gate)
    spin_bodies = []
    for sx, sy, half, w in spins:
        b = pymunk.Body(body_type=pymunk.Body.KINEMATIC)
        b.position, b.angular_velocity, b.angle = (sx, sy), w, rng.uniform(0, math.pi)
        s = pymunk.Segment(b, (-half, 0), (half, 0), 9)
        s.elasticity, s.friction = 0.6, 0.5
        space.add(b, s)
        spin_bodies.append((b, half))
    # start grid: 2 rows across the width, in an order shuffled by the seed
    order = list(range(len(racers)))
    rng.shuffle(order)
    per = int((X1 - X0) // (2 * R + 22))
    balls = []
    for slot, i in enumerate(order):
        row, col = divmod(slot, per)
        n_row = min(per, len(racers) - row * per)
        x = X0 + (X1 - X0) * (col + 0.5) / n_row + rng.uniform(-4, 4)
        b = pymunk.Body(1, pymunk.moment_for_circle(1, 0, R))
        b.position = (x, 300 - R - 8 - row * (2 * R + 16))
        c = pymunk.Circle(b, R)
        c.elasticity, c.friction = 0.55, 0.5
        space.add(b, c)
        balls.append((i, b))
    release = 2.6                                         # time to find yourself on the start grid
    dt = 1 / (FPS * SUB)
    frames, done, t, prev_v = [], {}, 0.0, {}
    hits = []
    while t < max_t:
        if t >= release and gate is not None:
            space.remove(gate)
            gate = None
        for _ in range(SUB):
            space.step(dt)
        t += 1 / FPS
        fr = []
        for i, b in balls:
            x, y = b.position
            v = b.velocity
            if i in prev_v:
                dv = math.hypot(v.x - prev_v[i][0], v.y - prev_v[i][1])
                if dv > 260 and y < finish:
                    hits.append((t, min(1.0, dv / 1200), i))
            prev_v[i] = (v.x, v.y)
            if y > finish and i not in done:
                done[i] = t
            fr.append((x, y, b.angle))
        frames.append((fr, [b.angle for b, _ in spin_bodies]))
        if len(done) >= min(len(racers), 3) and t > done[sorted(done, key=done.get)[min(len(racers), 3) - 1]] + 2.2:
            break
    rank = sorted(done, key=done.get)
    return dict(segs=segs, pegs=pegs, spins=spins, finish=finish, frames=frames, done=done, rank=rank, hits=hits,
                release=release, order=[i for i, _ in balls])


def _leader_changes(sim):
    lead, n = None, 0
    for fr, _ in sim["frames"][int(sim["release"] * FPS):]:
        un = [(y, i) for i, (x, y, a) in zip(sim["order"], fr) if i not in sim["done"]]
        if not un:
            break
        cur = max(un)[1]
        if cur != lead:
            n += lead is not None
            lead = cur
    return n


def _avatar(path, name, col, size):
    """A round picture (or the initial on the racer's colour)."""
    s = size * 2
    if path:
        im = Image.open(path).convert("RGB")
        w, h = im.size
        m = min(w, h)
        im = im.crop(((w - m) // 2, (h - m) // 2, (w + m) // 2, (h + m) // 2)).resize((s, s), Image.LANCZOS)
    else:
        im = Image.new("RGB", (s, s), tuple(int(c * 255) for c in col))
        ImageDraw.Draw(im).text((s / 2, s / 2), name[:1].upper(), fill="white", anchor="mm",
                                font_size=int(s * 0.6))
    mask = Image.new("L", (s * 4, s * 4), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, s * 4 - 1, s * 4 - 1), fill=255)
    im.putalpha(mask.resize((s, s), Image.LANCZOS))
    return pil_to_surface(im)


def _draw_pic(ctx, surf, cx, cy, r, ring, ring_w=5, angle=0.0, shadow=True):
    if shadow:
        ctx.set_source_rgba(0, 0, 0, 0.35)
        ctx.arc(cx + 4, cy + 7, r, 0, 2 * math.pi)
        ctx.fill()
    ctx.save()
    ctx.translate(cx, cy)
    ctx.rotate(angle)
    sc = r / (surf.get_width() / 2)
    ctx.scale(sc, sc)
    ctx.set_source_surface(surf, -surf.get_width() / 2, -surf.get_height() / 2)
    ctx.paint()
    ctx.restore()
    ctx.set_source_rgb(*ring)
    ctx.set_line_width(ring_w)
    ctx.arc(cx, cy, r, 0, 2 * math.pi)
    ctx.stroke()


def make(out, seed=1, **opts):
    rng = random.Random(seed * 9173 + 7)
    skip = {s.strip().lower() for s in str(opts.get("exclude", "")).split(",") if s.strip()}
    racers = [s for s in subs.racers(refresh=not opts.get("cached")) if s["name"].lower() not in skip and s["id"].lower() not in skip]
    if len(racers) < 4:
        raise SystemExit("sub_race: fewer than 4 listable subscribers")
    n = len(racers)
    names = [_clean(s["name"]) for s in racers]
    cols = [hsv((k / n + rng.random() * 0.02) % 1, 0.75, 1.0) for k in range(n)]

    # search courses: the podium decided in ~18-32 s, lead changes, no one stuck before 3rd crosses
    best = None
    for k in range(int(opts.get("tries", 24))):
        sim = _simulate(racers, seed * 1000 + k)
        if len(sim["rank"]) < 3:
            continue
        t3 = sim["done"][sim["rank"][2]]
        score = -abs(t3 - float(opts.get("target", 24))) + 1.5 * min(_leader_changes(sim), 6) \
            - 4 * max(0, sim["done"][sim["rank"][1]] - sim["done"][sim["rank"][0]] - 4)
        if best is None or score > best[0]:
            best = (score, sim, seed * 1000 + k)
    if best is None:
        raise SystemExit("sub_race: no course finished; try another seed")
    _, sim, sub = best
    frames, done, rank, finish = sim["frames"], sim["done"], sim["rank"], sim["finish"]
    t_end_race = len(frames) / FPS
    dur = t_end_race + 3.6
    pics = [_avatar(s["pic"], names[i], cols[i], 64) for i, s in enumerate(racers)]
    pics_big = [_avatar(racers[i]["pic"], names[i], cols[i], 160) for i in rank[:3]]

    # camera: the leader sits low in the view so the pack behind is on screen; never scrolls back up
    view_h = VIEW_Y1 - VIEW_Y0
    cams, cam = [], 300 - 0.62 * view_h
    for fi, (fr, _) in enumerate(frames):
        un = [y for i, (x, y, a) in zip(sim["order"], fr) if i not in done or done[i] > fi / FPS]
        lead = max(un) if un else finish
        target = min(lead, finish + 120) - 0.7 * view_h
        cam = max(cam, cam + (target - cam) * 0.08)
        cams.append(cam)

    # sound: soft clicks on hits (rate-limited), a bell per podium place, a chord at the end
    mix = sound.Mix(dur + 0.5)
    last_hit = -1
    for t, s_, i in sim["hits"]:
        if t - last_hit > 0.045:
            mix.add(t, sound.tone(880 * 2 ** (rng.randint(0, 7) / 12), 0.12, 0.05 + 0.08 * s_, decay=30))
            last_hit = t
    mix.add(sim["release"], sound.whoosh(0.5, 0.25, seed))
    for p, i in enumerate(rank[:3]):
        mix.add(done[i], sound.bell([1046.5, 880, 784][p], 1.6, 0.35))
    mix.add(t_end_race + 0.1, sound.win(0.4))
    mix.buf = sound.reverb(mix.buf, 1.4, 0.2)
    wav = out[:-4] + ".wav"
    mix.write(wav)

    v = Video(out, wav, FPS)
    ctx = v.ctx
    for fi in range(int(dur * FPS)):
        t = fi / FPS
        fr, sp = frames[min(fi, len(frames) - 1)]
        cam = cams[min(fi, len(cams) - 1)]
        g = cairo.LinearGradient(0, 0, 0, H)
        g.add_color_stop_rgb(0, 0.07, 0.08, 0.13); g.add_color_stop_rgb(1, 0.04, 0.05, 0.08)
        ctx.set_source(g); ctx.paint()
        L.board(ctx, X0, VIEW_Y0, X1, VIEW_Y1, (0.12, 0.14, 0.2), grid=0)
        ctx.save()
        ctx.rectangle(X0 - 14, VIEW_Y0 - 14, X1 - X0 + 28, view_h + 28)
        ctx.clip()
        ctx.translate(0, VIEW_Y0 - cam)
        # finish line: a checkered strip
        sq = 22
        for k in range(int((X1 - X0) / sq) + 1):
            for row in range(2):
                ctx.set_source_rgb(*((0.95, 0.95, 0.95) if (k + row) % 2 else (0.1, 0.1, 0.12)))
                ctx.rectangle(X0 + k * sq, finish - sq + row * sq, sq, sq)
                ctx.fill()
        if t < sim["release"]:
            ctx.set_source_rgba(1, 0.84, 0.3, 0.9 if int(t * 4) % 2 else 0.5)
            ctx.set_line_width(10); ctx.move_to(X0, 300); ctx.line_to(X1, 300); ctx.stroke()
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        for a, b, r in sim["segs"]:
            ctx.set_source_rgb(0.62, 0.68, 0.82)
            ctx.set_line_width(2 * r + 4); ctx.move_to(*a); ctx.line_to(*b); ctx.stroke()
        for x, y, r in sim["pegs"]:
            if cam - 40 < y < cam + view_h + 40:
                gr = cairo.RadialGradient(x - r * 0.4, y - r * 0.4, 1, x, y, r + 2)
                gr.add_color_stop_rgb(0, 1, 1, 1); gr.add_color_stop_rgb(1, 0.55, 0.62, 0.8)
                ctx.set_source(gr); ctx.arc(x, y, r + 2, 0, 2 * math.pi); ctx.fill()
        for (sx, sy, half, w), ang in zip(sim["spins"], sp):
            dx, dy = math.cos(ang) * half, math.sin(ang) * half
            ctx.set_source_rgb(1, 0.6, 0.25); ctx.set_line_width(22)
            ctx.move_to(sx - dx, sy - dy); ctx.line_to(sx + dx, sy + dy); ctx.stroke()
            ctx.set_source_rgb(0.95, 0.95, 1); ctx.arc(sx, sy, 9, 0, 2 * math.pi); ctx.fill()
        for i, (x, y, a) in sorted(zip(sim["order"], fr), key=lambda z: z[1][1]):
            if cam - 2 * R < y < cam + view_h + 2 * R:
                _draw_pic(ctx, pics[i], x, y, R, cols[i], 5)      # upright: faces must stay readable
        ctx.restore()

        # caption (the drama goes here) and the podium row under it
        fin = [i for i in rank if done[i] <= t]
        if t < sim["release"]:
            cap = [("Find yourself! ", L.GOLD), ("Race starts…", L.WHITE)]
        elif not fin:
            cap = [(f"{n} subscribers ", L.GOLD), ("race to the finish", L.WHITE)]
        elif len(fin) == 1:
            cap = [(names[fin[0]], L.GOLD), (" wins! Who's 2nd?", L.WHITE)]
        elif len(fin) == 2:
            cap = [("Who takes ", L.WHITE), ("3rd place?", L.GOLD)]
        else:
            cap = [("The podium ", L.WHITE), ("is set!", L.GOLD)]
        L.caption(ctx, cap, size=64)
        for p in range(3):
            cx, cy = W / 2 + (p - 1) * 250, 370
            if p < len(fin):
                k = pop_scale(t - done[fin[p]], 0.3)
                _draw_pic(ctx, pics[fin[p]], cx, cy, 44 * max(k, 0.05), MEDAL[p], 6, 0, shadow=False)
                text(ctx, names[fin[p]], cx, cy + 82, 26, font=L.FONT, col=L.WHITE, max_w=230)
            else:
                ctx.set_source_rgba(1, 1, 1, 0.08); ctx.arc(cx, cy, 44, 0, 2 * math.pi); ctx.fill()
                ctx.set_source_rgb(*MEDAL[p]); ctx.set_line_width(4); ctx.arc(cx, cy, 44, 0, 2 * math.pi); ctx.stroke()
                text(ctx, str(p + 1), cx, cy + 16, 44, font=L.FONT, col=MEDAL[p])

        # the end: the podium on the dimmed board
        if t >= t_end_race:
            ts = t - t_end_race
            L.dim(ctx, X0, VIEW_Y0, X1, VIEW_Y1, min(0.86, ease(ts / 0.4) * 0.86))
            for p, (dx, dy, rr) in enumerate(((0, 0, 125), (-280, 70, 95), (280, 110, 85))):
                k = pop_scale(ts - 0.15 - 0.25 * (2 - p) * (p > 0), 0.35)
                if k > 0.05:
                    cx, cy = W / 2 + dx, 760 + dy
                    _draw_pic(ctx, pics_big[p], cx, cy, rr * k, MEDAL[p], 9)
                    text(ctx, ["1st", "2nd", "3rd"][p], cx, cy + rr + 62, 46 * k, font=L.FONT, col=MEDAL[p])
                    text(ctx, names[rank[p]], cx, cy + rr + 108, 34 * k, font=L.FONT, col=L.WHITE, max_w=300)
            k2 = pop_scale(ts - 0.9, 0.35)
            if k2 > 0.05:
                text(ctx, "Comment JOIN to race", W / 2, 1180, 72 * k2, font=L.FONT, col=L.GOLD, outline=7, outline_col=(0, 0, 0))
                text(ctx, "in the next one!", W / 2, 1265, 72 * k2, font=L.FONT, col=L.GOLD, outline=7, outline_col=(0, 0, 0))
            k3 = pop_scale(ts - 1.5, 0.35)
            if k3 > 0.05:
                text(ctx, "and subscribe · did you find yourself?", W / 2, 1360, 38 * k3, font=L.FONT,
                     col=(0.88, 0.9, 0.95), bold=False, max_w=860)
        v.emit()
    v.close()
    top = [names[i] for i in rank[:3]]
    return {
        "length_s": round(dur, 2),
        "params": {"racers": n, "sub": sub, "podium": top, "t_podium": round(done[rank[2]], 2),
                   "lead_changes": _leader_changes(sim)},
        "title": rng.choice(TITLES).format(n=n),
        "description_extra": (f"{n} of our subscribers raced, each as a marble with their profile picture "
                              f"(our subscribers and everyone who commented JOIN). "
                              f"Congrats {top[0]} (1st), {top[1]} (2nd) and {top[2]} (3rd)! "
                              "Want to race in the next one? Comment JOIN on any of our Shorts and subscribe! "
                              "Rather not be in it? Comment \"skip me\"."),
        "tags": ["marble race", "subscriber race", "satisfying", "race", "physics", "who wins"],
        "hashtags": "#shorts #marblerace #satisfying",
    }
