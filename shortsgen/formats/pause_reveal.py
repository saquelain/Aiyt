"""Pause and see what you get (12-30, from outside research: "Pause on 2027, which language will you get?"
29M, 10M and 1.2M views in a week, several from channels under 5k subscribers).

What those do: a 6 s seamless loop; a dark, tense scene; a perfect pause turns the WHOLE scene bright
and hands you one of 8 outcomes to comment. Ours has its own mechanic and characters: a crowd of
animals tosses the New Year ball up and it is the 0 of the year for 2 frames per toss.

Physics: one gravity for every toss. The ball is always at the 0's height at the same two moments of a
toss (going up, coming down); each toss is aimed so that one of the two is exactly in the slot,
alternating, which makes the catch points repeat with period 2 and the loop seamless."""
import math
import random

import cairo

from .. import sound
from ..canvas import Video, W, H, circle, emoji, hsv, rrect, text

FPS = 30
TOSS = 23                       # frames per toss
HOLD = 2                        # frames the 0 is complete
SLOT_Y, HAND_Y, APEX_Y = 760, 1215, 640
R = 112                         # ball radius = the 0
GOLD = (1, 0.8, 0.2)
INK = (0.09, 0.06, 0.2)

LUCK = [("LOVE", "❤️", 0.95), ("MONEY", "💰", 0.36), ("TRAVEL", "✈️", 0.55), ("FAME", "⭐", 0.12),
        ("GOOD GRADES", "🎓", 0.62), ("PURE LUCK", "🍀", 0.33), ("A NEW BEST FRIEND", "🐶", 0.07), ("A GLOW UP", "👑", 0.78)]
COUNTRIES = [("INDIA", "IN", 0.08), ("USA", "US", 0.62), ("BRAZIL", "BR", 0.36), ("INDONESIA", "ID", 0.98),
             ("JAPAN", "JP", 0.94), ("NIGERIA", "NG", 0.4), ("GERMANY", "DE", 0.12), ("BANGLADESH", "BD", 0.45),
             ("FRANCE", "FR", 0.6), ("VIETNAM", "VN", 0.0)]
MONTHS = [(m, str(i + 1), h) for i, (m, h) in enumerate(zip(
    "JANUARY FEBRUARY MARCH APRIL MAY JUNE JULY AUGUST SEPTEMBER OCTOBER NOVEMBER DECEMBER".split(),
    (0.55, 0.95, 0.35, 0.8, 0.42, 0.12, 0.02, 0.08, 0.6, 0.06, 0.75, 0.5)))]
THEMES = {
    "luck": dict(items=LUCK, ask="What will 2027 bring you?", got="Your 2027 brings", pill="PAUSE CHALLENGE",
                 title="Pause on 2027 🎆 What will your year bring?"),
    "country": dict(items=COUNTRIES, ask="Which country will you get?", got="You got", pill="PAUSE CHALLENGE",
                    title="Pause on 2027 🌍 Which country will you get?"),
    "month": dict(items=MONTHS, ask="Which is your lucky month?", got="Your lucky month is", pill="PAUSE CHALLENGE",
                  title="Pause on 2027 🍀 Which month is your lucky one?"),
}


def _flag(ctx, code, r):
    """A flag filling the circle of radius r at the origin (already clipped)."""
    def band(cols, vert=False):
        n = len(cols)
        for i, c in enumerate(cols):
            ctx.set_source_rgb(*c)
            a = -r + 2 * r * i / n
            ctx.rectangle(*((a, -r, 2 * r / n + 1, 2 * r) if vert else (-r, a, 2 * r, 2 * r / n + 1)))
            ctx.fill()

    def star(x, y, s, c):
        ctx.new_path()
        for i in range(10):
            q = s if i % 2 == 0 else s * 0.39
            a = -math.pi / 2 + i * math.pi / 5
            ctx.line_to(x + q * math.cos(a), y + q * math.sin(a))
        ctx.close_path()
        ctx.set_source_rgb(*c)
        ctx.fill()

    w = (1, 1, 1)
    if code == "IN":
        band([(1, 0.6, 0.2), w, (0.07, 0.53, 0.03)])
        navy = (0, 0, 0.5)
        ctx.set_source_rgb(*navy)
        ctx.set_line_width(r * 0.05)
        ctx.new_path()
        ctx.arc(0, 0, r * 0.27, 0, 7)
        ctx.stroke()
        ctx.set_line_width(r * 0.022)
        for i in range(24):
            a = i * math.pi / 12
            ctx.move_to(0, 0)
            ctx.line_to(r * 0.27 * math.cos(a), r * 0.27 * math.sin(a))
        ctx.stroke()
    elif code == "US":
        band([(0.7, 0.13, 0.2) if i % 2 == 0 else w for i in range(13)])
        ctx.rectangle(-r, -r, r * 1.05, 2 * r * 7 / 13)
        ctx.set_source_rgb(0.23, 0.23, 0.43)
        ctx.fill()
        for j in range(5):
            for i in range(5):
                star(-r * 0.9 + i * r * 0.2, -r * 0.88 + j * r * 0.2, r * 0.07, w)
    elif code == "BR":
        band([(0, 0.6, 0.23)])
        ctx.new_path()
        for x, y in ((-0.88, 0), (0, -0.66), (0.88, 0), (0, 0.66)):
            ctx.line_to(x * r, y * r)
        ctx.close_path()
        ctx.set_source_rgb(1, 0.87, 0)
        ctx.fill()
        circle(ctx, 0, 0, r * 0.36, (0, 0.15, 0.46))
        ctx.set_source_rgb(*w)
        ctx.set_line_width(r * 0.07)
        ctx.new_path()
        ctx.arc(-r * 0.12, r * 0.62, r * 0.68, -math.pi * 0.61, -math.pi * 0.27)
        ctx.stroke()
    elif code == "ID":
        band([(0.86, 0.08, 0.16), w])
    elif code == "JP":
        band([w])
        circle(ctx, 0, 0, r * 0.5, (0.74, 0, 0.18))
    elif code == "NG":
        band([(0, 0.53, 0.32), w, (0, 0.53, 0.32)], True)
    elif code == "DE":
        band([(0.05, 0.05, 0.05), (0.87, 0, 0), (1, 0.81, 0)])
    elif code == "BD":
        band([(0, 0.42, 0.31)])
        circle(ctx, -r * 0.08, 0, r * 0.48, (0.96, 0.16, 0.25))
    elif code == "FR":
        band([(0, 0.15, 0.58), w, (0.93, 0.16, 0.22)], True)
    elif code == "VN":
        band([(0.85, 0.11, 0.11)])
        star(0, 0.03 * r, r * 0.55, (1, 0.93, 0))


def _ball(ctx, x, y, a, hit, item, theme):
    ctx.save()
    ctx.translate(x, y)
    circle(ctx, 0, 0, R + 9, INK)
    ctx.save()
    ctx.new_path()
    ctx.arc(0, 0, R, 0, 7)
    ctx.clip()
    if hit and theme == "country":
        _flag(ctx, item[1], R)
    elif hit:
        g = cairo.RadialGradient(-30, -40, 5, 0, 0, R)
        g.add_color_stop_rgb(0, 1, 0.98, 0.85)
        g.add_color_stop_rgb(1, 1, 0.8, 0.3)
        ctx.set_source(g)
        ctx.paint()
    elif theme == "country":                    # a turning globe
        ctx.set_source_rgb(0.22, 0.55, 0.95)
        ctx.paint()
        ctx.rotate(0.3)
        for lon, lat, w, h in ((0, -.45, .5, .3), (.35, .25, .3, .45), (1.9, -.3, .62, .38), (2.3, .35, .36, .4),
                               (3.6, -.5, .7, .28), (4.3, .1, .4, .3), (4.9, .55, .34, .2), (3.0, .85, 1, .12)):
            q = (lon + a + math.pi) % (2 * math.pi) - math.pi
            if abs(q) < math.pi / 2 + 0.3:
                ctx.save()
                ctx.translate(R * math.sin(max(-1.57, min(1.57, q))) * math.sqrt(max(0, 1 - lat * lat)), R * lat)
                ctx.scale(max(0.05, R * w * abs(math.cos(q))), R * h)
                ctx.new_path(); ctx.arc(0, 0, 1, 0, 7)
                ctx.restore()
                ctx.set_source_rgb(0.36, 0.78, 0.38)
                ctx.fill()
    elif theme == "month":                      # a full moon
        ctx.set_source_rgb(0.98, 0.94, 0.78)
        ctx.paint()
        ctx.rotate(a * 0.35)
        for x_, y_, q in ((-.45, -.3, .24), (.3, -.5, .16), (.38, .22, .28), (-.2, .45, .18), (-.7, .3, .12), (.05, -.05, .1)):
            circle(ctx, x_ * R, y_ * R, q * R, (0.86, 0.79, 0.6))
            circle(ctx, x_ * R + 3, y_ * R + 4, q * R * 0.82, (0.91, 0.85, 0.67))
    else:                                       # the mirror ball: tiles that turn with the ball
        ctx.set_source_rgb(0.62, 0.66, 0.85)
        ctx.paint()
        ctx.rotate(0.35)
        n = 7
        for j in range(n):
            y0, y1 = [R * math.sin(math.pi * (q / n - 0.5)) for q in (j, j + 1)]
            wd = R * math.cos(math.pi * ((j + 0.5) / n - 0.5))
            for i in range(-1, 12):
                p0, p1 = [(i + q) * math.pi / 10 + (a % (math.pi / 5)) - math.pi / 2 for q in (0, 1)]
                p0, p1 = [max(-math.pi / 2, min(math.pi / 2, p)) for p in (p0, p1)]
                if p1 <= p0:
                    continue
                k = (i + j - 2 * int(a // (math.pi / 5))) % 2
                q = 0.5 + 0.5 * math.sin(i * 2.3 + j * 1.7)
                ctx.set_source_rgb(*((0.98, 0.98, 1) if q > 0.86 else (0.78, 0.83, 1) if k else (0.42, 0.46, 0.75)))
                ctx.rectangle(wd * math.sin(p0) + 2, y0 + 2, wd * (math.sin(p1) - math.sin(p0)) - 3, y1 - y0 - 3)
                ctx.fill()
    ctx.restore()
    if hit and theme == "luck":
        emoji(ctx, item[1], 0, 2, 138)
    elif hit and theme == "month":
        text(ctx, item[1], 0, 48, 132, col=(0.75, 0.12, 0.2), outline=0)
    g = cairo.RadialGradient(-R * 0.4, -R * 0.45, 2, -R * 0.3, -R * 0.3, R * 1.3)      # gloss + shade
    g.add_color_stop_rgba(0, 1, 1, 1, 0.55)
    g.add_color_stop_rgba(0.35, 1, 1, 1, 0.03)
    g.add_color_stop_rgba(1, 0, 0, 0.2, 0.38)
    ctx.set_source(g)
    ctx.arc(0, 0, R, 0, 7)
    ctx.fill()
    ctx.restore()


def _digit(ctx, ch, cx, cy, lit, f):
    """A marquee digit: a fat rounded stroke with bulbs along its centre line, 224 high."""
    def path():
        ctx.new_path()
        if ch == "2":
            ctx.arc(cx, cy - 46, 58, math.pi * 1.06, math.pi * 2.18)
            ctx.line_to(cx - 60, cy + 92)
            ctx.line_to(cx + 64, cy + 92)
        else:
            ctx.move_to(cx - 62, cy - 92)
            ctx.line_to(cx + 62, cy - 92)
            ctx.line_to(cx - 14, cy + 94)
    ctx.save()
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.translate(0, 12)
    for w, c in ((78, INK),):
        path(); ctx.set_line_width(w); ctx.set_source_rgb(*c); ctx.stroke()
    ctx.translate(0, -12)
    for w, c in ((76, INK), (58, (0.85, 0.42, 0.02) if lit else (0.17, 0.19, 0.42)),
                 (46, (1, 0.76, 0.12) if lit else (0.25, 0.28, 0.56))):
        path(); ctx.set_line_width(w); ctx.set_source_rgb(*c); ctx.stroke()
    path()
    ctx.set_line_width(13)
    ctx.set_dash([0, 27])
    ctx.set_source_rgb(*((1, 1, 0.88) if lit else (0.42, 0.47, 0.78)))
    ctx.stroke()
    ctx.restore()


ANIMALS = [  # kind, body, belly/face
    ("cat", (0.98, 0.62, 0.2), (1, 0.87, 0.68)), ("panda", (0.97, 0.97, 0.98), (0.13, 0.13, 0.2)),
    ("bear", (0.66, 0.42, 0.26), (0.93, 0.76, 0.56)), ("bunny", (1, 0.76, 0.85), (1, 0.92, 0.95)),
    ("frog", (0.42, 0.78, 0.33), (0.82, 0.95, 0.6)), ("chick", (1, 0.86, 0.25), (1, 0.95, 0.6)),
    ("fox", (0.93, 0.42, 0.18), (1, 0.95, 0.9)), ("mouse", (0.68, 0.72, 0.84), (0.98, 0.8, 0.86))]


def _animal(ctx, kind, body, soft, x, y, s, lit, look, up, hat, wob, code=None):
    """An animal from the chest up; (x, y) is its chin, s its scale. up = arms raised 0..1."""
    ctx.save()
    ctx.translate(x, y + (-16 * s * abs(math.sin(wob)) if lit else 0))
    ctx.scale(s, s)
    lw = 9

    def blob(fn, col):
        ctx.new_path()
        fn()
        ctx.set_source_rgb(*INK)
        ctx.set_line_width(lw * 2)
        ctx.stroke_preserve()
        ctx.set_source_rgb(*col)
        ctx.fill()

    def ell(cx, cy, rx, ry, rot=0.0):
        def fn():
            ctx.save()
            ctx.translate(cx, cy)
            ctx.rotate(rot)
            ctx.scale(rx, ry)
            ctx.arc(0, 0, 1, 0, 7)
            ctx.restore()
        return fn

    dark = soft if kind == "panda" else body
    # arms
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for sd in (-1, 1):
        hx, hy = sd * (150 - 18 * up), 60 - 195 * up
        for w, c in ((62, INK), (44, dark)):
            ctx.new_path()
            ctx.move_to(sd * 88, 96)
            ctx.curve_to(sd * 150, 90, sd * 158, 40 - 60 * up, hx, hy)
            ctx.set_line_width(w)
            ctx.set_source_rgb(*c)
            ctx.stroke()
        if lit and code and sd == 1:            # a little flag in one paw
            ctx.set_line_width(9)
            ctx.set_source_rgb(*INK)
            ctx.move_to(hx, hy + 20)
            ctx.line_to(hx + 10, hy - 92)
            ctx.stroke()
            ctx.save()
            ctx.translate(hx + 58, hy - 70)
            ctx.rectangle(-52, -34, 104, 68)
            ctx.stroke_preserve()
            ctx.clip()
            ctx.scale(1, 0.66)
            _flag(ctx, code, 52)
            ctx.restore()
    blob(ell(0, 330, 128, 290), dark)
    if kind != "panda":
        ctx.new_path(); ell(0, 350, 82, 230)(); ctx.set_source_rgb(*soft); ctx.fill()
    # ears
    if kind in ("cat", "fox"):
        for sd in (-1, 1):
            blob(lambda: (ctx.move_to(sd * 104, -92), ctx.line_to(sd * 96, -196), ctx.line_to(sd * 24, -140), ctx.close_path()), body)
            ctx.new_path(); ctx.move_to(sd * 88, -118); ctx.line_to(sd * 84, -166); ctx.line_to(sd * 50, -138)
            ctx.set_source_rgb(1, 0.72, 0.72); ctx.fill()
    elif kind in ("panda", "bear", "mouse"):
        q = 56 if kind == "mouse" else 38
        for sd in (-1, 1):
            blob(ell(sd * 92, -132, q, q), dark)
            if kind != "panda":
                ctx.new_path(); ell(sd * 92, -132, q * .55, q * .55)(); ctx.set_source_rgb(*soft); ctx.fill()
    elif kind == "bunny":
        for sd in (-1, 1):
            blob(ell(sd * 52, -200, 27, 82, sd * 0.14), body)
            ctx.new_path(); ell(sd * 52, -196, 12, 56, sd * 0.14)(); ctx.set_source_rgb(1, 0.5, 0.65); ctx.fill()
    elif kind == "frog":
        for sd in (-1, 1):
            blob(ell(sd * 58, -140, 42, 42), body)
    blob(ell(0, -48, 128, 108), body)
    if kind in ("fox", "cat", "bear", "mouse", "frog", "bunny"):
        ctx.new_path(); ell(0, -4, 72 if kind != "fox" else 96, 50)(); ctx.set_source_rgb(*soft); ctx.fill()
    # eyes
    ey = -138 if kind == "frog" else -66
    for sd in (-1, 1):
        ex = sd * (58 if kind == "frog" else 50)
        if kind == "panda":
            ctx.new_path(); ell(ex * 1.06, ey + 4, 36, 42, sd * 0.5)(); ctx.set_source_rgb(*soft); ctx.fill()
        if lit:
            ctx.new_path()
            ctx.arc(ex, ey + 12, 22, math.pi * 1.08, math.pi * 1.92)
            ctx.set_line_width(12)
            ctx.set_source_rgb(*((1, 1, 1) if kind == "panda" else INK))
            ctx.stroke()
        else:
            circle(ctx, ex, ey, 27, INK)
            circle(ctx, ex, ey, 22, (1, 1, 1))
            dx, dy = look[0] - x, look[1] - (y + ey * s)
            d = math.hypot(dx, dy) or 1
            circle(ctx, ex + 10 * dx / d, ey + 10 * dy / d, 11, INK)
    for sd in (-1, 1):
        circle(ctx, sd * 88, -22, 17, (1, 0.45, 0.5), 0.55)
    # nose and mouth
    if kind == "chick":
        blob(lambda: (ctx.move_to(-24, -34), ctx.line_to(24, -34), ctx.line_to(0, 2 if not lit else 12), ctx.close_path()), (1, 0.55, 0.1))
    else:
        if kind != "frog":
            ctx.new_path(); ell(0, -30, 14, 10)(); ctx.set_source_rgb(*INK); ctx.fill()
        ctx.new_path()
        if lit:
            ctx.arc(0, -6, 30, 0, math.pi); ctx.close_path()
            ctx.set_source_rgb(0.55, 0.05, 0.15); ctx.fill_preserve()
            ctx.set_source_rgb(*INK); ctx.set_line_width(7); ctx.stroke()
        else:
            ell(0, 14, 12, 14)(); ctx.set_source_rgb(*INK); ctx.fill()
    # party hat
    if hat is not None:
        c = hsv(hat, 0.75, 1)
        ty = -146 if kind not in ("bunny", "frog") else -140
        ctx.save(); ctx.translate(0, ty); ctx.rotate(0.1)
        blob(lambda: (ctx.move_to(-46, 0), ctx.line_to(46, 0), ctx.line_to(0, -112), ctx.close_path()), c)
        circle(ctx, -8, -28, 9, (1, 1, 1)); circle(ctx, 14, -14, 8, (1, 1, 1)); circle(ctx, 4, -62, 7, (1, 1, 1))
        circle(ctx, 0, -112, 20, INK); circle(ctx, 0, -112, 14, (1, 1, 1))
        ctx.restore()
    ctx.restore()


NIGHT = {"luck": ((0.02, 0.03, 0.12), (0.09, 0.11, 0.31)), "country": ((0.01, 0.07, 0.11), (0.03, 0.22, 0.28)),
         "month": ((0.07, 0.02, 0.13), (0.25, 0.09, 0.32))}


def _sky(ctx, lit, hue, rng_stars, night):
    g = cairo.LinearGradient(0, 0, 0, 1300)
    if lit:
        g.add_color_stop_rgb(0, *hsv(hue, 0.78, 0.55))
        g.add_color_stop_rgb(0.55, *hsv(hue + 0.05, 0.62, 0.92))
        g.add_color_stop_rgb(1, *hsv(hue + 0.12, 0.35, 1))
    else:
        g.add_color_stop_rgb(0, *night[0])
        g.add_color_stop_rgb(1, *night[1])
    ctx.set_source(g)
    ctx.paint()
    if lit:                                      # sunburst behind the year
        for i in range(18):
            a = i * math.pi / 9
            ctx.move_to(W / 2, SLOT_Y)
            ctx.line_to(W / 2 + 1700 * math.cos(a), SLOT_Y + 1700 * math.sin(a))
            ctx.line_to(W / 2 + 1700 * math.cos(a + .17), SLOT_Y + 1700 * math.sin(a + .17))
            ctx.close_path()
        ctx.set_source_rgba(1, 1, 1, 0.13)
        ctx.fill()
    for x, y, r in rng_stars:
        circle(ctx, x, y, r, (1, 1, 1), 0.9 if lit else 0.55)


def _firework(ctx, x, y, r, hue):
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for k, (n, q0, q1, w) in enumerate(((16, .2, .62, 7), (16, .72, .8, 11), (16, .93, 1.0, 9))):
        ctx.set_line_width(w)
        ctx.set_source_rgb(*hsv(hue + 0.06 * k, 0.45 - 0.12 * k, 1))
        for i in range(n):
            a = (i + 0.5 * (k % 2)) * 2 * math.pi / n
            ctx.move_to(x + r * q0 * math.cos(a), y + r * q0 * math.sin(a))
            ctx.line_to(x + r * q1 * math.cos(a), y + r * q1 * math.sin(a))
        ctx.stroke()


def make(out, seed=1, **opts):
    rng = random.Random(seed)
    theme = opts.get("theme", "luck")
    T = THEMES[theme]
    n = int(opts.get("n", 8))
    n += n % 2                                   # an even number of tosses closes the loop
    items = list(T["items"])
    if theme == "country":                       # India is always in; the rest rotates with the seed
        items = [items[0]] + rng.sample(items[1:], n - 1)
    elif len(items) > n:
        items = rng.sample(items, n)
    if theme != "month" or n < 12:
        rng.shuffle(items)
    total = n * TOSS
    night = NIGHT[theme]
    dur = total / FPS

    xs = [218, 432, 648, 862]                    # digit centres; the 0 is the second
    sx = xs[1]
    # height is 1 - (2u - 1)^2 of the way up: when is the ball level with the slot?
    k = math.sqrt(1 - (HAND_Y - SLOT_Y) / (HAND_Y - APEX_Y))
    u1, u2 = (1 - k) / 2, (1 + k) / 2
    d0 = -98                                     # first catch point, left of the slot
    tosses, x0 = [], sx + d0
    for i in range(n):
        u = u1 if i % 2 == 0 else u2
        x1 = x0 + (sx - x0) / u
        tosses.append((x0, x1, u))
        x0 = x1
    assert abs(x0 - (sx + d0)) < 1e-6
    hits = [i * TOSS + round(tosses[i][2] * TOSS) for i in range(n)]

    def at(f):
        i, q = divmod(f, TOSS)
        u = q / TOSS
        a, b, _ = tosses[int(i) % n]
        return a + (b - a) * u, HAND_Y - (HAND_Y - APEX_Y) * (1 - (2 * u - 1) ** 2), int(i) % n

    mix = sound.Mix(dur)
    mix.add(0, sound.song(dur, seed=seed, bpm=round(60 * FPS / TOSS * 2), vol=0.75))
    scale = [523.25, 587.33, 659.25, 783.99, 880, 1046.5, 1174.66, 1318.5]
    for i, h in enumerate(hits):
        mix.add(i * TOSS / FPS, sound.pop(0.35))
        mix.add(h / FPS, sound.bell(scale[i % 8], 0.9, 0.3))
        mix.add(h / FPS, sound.kick(0.4))
    wav = out[:-4] + ".wav"
    mix.write(wav)

    stars = [(rng.uniform(0, W), rng.uniform(0, 1100), rng.uniform(1.2, 3.4)) for _ in range(110)]
    confetti = [(rng.uniform(0, W), rng.uniform(0, 1750), rng.random(), rng.uniform(0, 3.1)) for _ in range(120)]
    sky = [(i * 72 - 10, rng.uniform(90, 300), rng.uniform(60, 92)) for i in range(16)]
    windows = [[(rng.random() < 0.4) for _ in range(40)] for _ in sky]
    cast = ANIMALS[:]
    rng.shuffle(cast)
    # the ball is caught by two front animals: put one under each catch point
    front = [(tosses[1][0] - 0, 1500, 1.0), (tosses[0][0] - 0, 1500, 1.0)]
    left = min(front)[0]
    right = max(front)[0]
    front = [(left, 1500, 1.12), (right, 1500, 1.12)]
    side = [(left - 300, 1560, 1.0), (right + 300, 1560, 1.0)]
    mid = [((left + right) / 2 + 330 * q, 1430, 0.8) for q in (-1, 0, 1)]
    back = [(40 + 143 * i, 1345 + 22 * (i % 2), 0.55) for i in range(8)]
    hats = [rng.random() for _ in range(14)]

    v = Video(out, wav, FPS)
    ctx = v.ctx
    for f in range(total):
        bx, by, ti = at(f)
        lit = hits[ti] <= f < hits[ti] + HOLD
        item = items[ti]
        hue = item[2]
        if lit:
            bx, by = sx, SLOT_Y
        _sky(ctx, lit, hue, stars, night)
        if lit:
            for q, (fx, fy, r) in enumerate(((120, 560, 110), (965, 545, 125), (90, 1010, 95), (1000, 1010, 100), (540, 560, 70))):
                _firework(ctx, fx, fy, r, hue + 0.35 + 0.17 * q)
        for (x, h, w), win in zip(sky, windows):                          # skyline
            y = 1330 - h
            ctx.rectangle(x, y, w, 700)
            ctx.set_source_rgb(*(hsv(hue + 0.08, 0.6, 0.62) if lit else [c * 0.68 for c in night[1]]))
            ctx.fill()
            for i, on in enumerate(win):
                wy = y + 18 + (i // 3) * 30
                if (on or lit) and wy < 1300:
                    ctx.rectangle(x + 12 + (i % 3) * (w - 24) / 3, wy, 12, 15)
                    ctx.set_source_rgba(1, 0.88, 0.45, 0.95 if lit else 0.35)
                    ctx.fill()
        # the year sign: stand, clock, digits, the empty 0
        for x in (170, W - 170):
            ctx.rectangle(x - 13, 905, 26, 520)
            ctx.set_source_rgb(*INK)
            ctx.fill()
        rrect(ctx, 96, 896, W - 192, 44, 22)
        ctx.set_source_rgb(*INK); ctx.fill()
        rrect(ctx, 104, 903, W - 208, 30, 15)
        ctx.set_source_rgb(*((0.72, 0.2, 0.55) if lit else (0.2, 0.18, 0.42))); ctx.fill()
        for i in range(26):
            on = lit or (i + f // 6) % 3 == 0
            circle(ctx, 128 + i * 33, 918, 6.5, (1, 0.95, 0.7) if on else (0.36, 0.36, 0.62))
        for ch, x in (("2", xs[0]), ("2", xs[2]), ("7", xs[3])):
            _digit(ctx, ch, x, SLOT_Y, lit, f)
        if not lit:
            ctx.new_path()
            ctx.arc(sx, SLOT_Y, R, 0, 7)
            ctx.set_source_rgba(0.02, 0.03, 0.12, 0.75)
            ctx.fill_preserve()
            ctx.set_dash([20, 14], 0)
            ctx.set_line_width(8)
            ctx.set_source_rgb(*GOLD)
            ctx.stroke()
            ctx.set_dash([])
        rrect(ctx, W / 2 - 170, 956, 340, 92, 18)
        ctx.set_source_rgb(0.03, 0.02, 0.06); ctx.fill_preserve()
        ctx.set_line_width(7); ctx.set_source_rgb(*INK); ctx.stroke()
        text(ctx, "00:00:00" if lit else "23:59:59", W / 2, 1022, 56,
             col=(0.35, 1, 0.45) if lit else (1, 0.25, 0.25), font="DejaVu Sans Mono")

        # crowd
        look = (bx, by)
        code = item[1] if theme == "country" else None
        for i, (x, y, s) in enumerate(back):
            kd = cast[(i * 3 + 1) % 8]
            _animal(ctx, *kd, x, y, s, lit, look, 1 if lit else 0.15, hats[i] if i % 2 else None, i + ti, code)
        rrect(ctx, -40, 1440, W + 80, 600, 60)      # the ground, so no buildings show between bodies
        ctx.set_source_rgb(*(hsv(hue + 0.1, 0.45, 0.7) if lit else [c * 0.6 for c in night[1]]))
        ctx.fill()
        for i, (x, y, s) in enumerate(mid):
            _animal(ctx, *cast[4 + i], x, y, s, lit, look, 1 if lit else 0.2, hats[i + 5], i + ti + 2, code)
        if not lit:                                # the back rows sit in the dark
            ctx.rectangle(0, 1100, W, 820)
            g = cairo.LinearGradient(0, 1100, 0, 1330)
            g.add_color_stop_rgba(0, 0.03, 0.04, 0.17, 0)
            g.add_color_stop_rgba(1, 0.03, 0.04, 0.17, 0.62)
            ctx.set_source(g)
            ctx.fill()
        q = (f % TOSS) / TOSS
        for j, (x, y, s) in enumerate(side + front):
            up = 0.25
            if j >= 2:                             # the thrower and the catcher reach for the ball
                me = x
                if abs(tosses[ti][0] - me) < 5:
                    up = max(up, 1 - 2.6 * q)
                if abs(tosses[ti][1] - me) < 5:
                    up = max(up, 1 - 2.6 * (1 - q))
            _animal(ctx, *cast[j], x, y, s, lit, look, 1 if lit else up, hats[8 + j], j + ti, code)
        if not lit:
            ctx.set_source_rgba(0.04, 0.05, 0.22, 0.42)
            ctx.rectangle(0, 1100, W, 820)
            g = cairo.LinearGradient(0, 1100, 0, 1330)
            g.add_color_stop_rgba(0, 0.03, 0.04, 0.2, 0)
            g.add_color_stop_rgba(1, 0.03, 0.04, 0.2, 0.45)
            ctx.set_source(g)
            ctx.fill()
        if lit:
            for x, y, h, a in confetti:
                if 600 < y < 900 or 1180 < y < 1330 or (940 < y < 1060 and 350 < x < 730):
                    continue                      # keep the year, clock and flags clear
                ctx.save(); ctx.translate(x, y); ctx.rotate(a)
                ctx.rectangle(-9, -5, 18, 10)
                ctx.set_source_rgb(*hsv(h, 0.6, 1)); ctx.fill(); ctx.restore()
        else:                                       # motion trail
            for m in (3, 2, 1):
                if f % TOSS >= m:
                    px, py, _ = at(f - m)
                    circle(ctx, px, py, R * (1 - 0.1 * m), (0.75, 0.82, 1), 0.10)
        _ball(ctx, bx, by, f * 0.13, lit, item, theme)

        # caption
        label = f"{ti + 1} OF {n}" if lit else T["pill"]
        rrect(ctx, W / 2 - 200, 178, 400, 62, 31)
        ctx.set_source_rgb(*INK); ctx.fill_preserve()
        ctx.set_line_width(4); ctx.set_source_rgb(*GOLD); ctx.stroke()
        text(ctx, label, W / 2, 222, 34, col=GOLD, max_w=360)
        if lit:
            text(ctx, T["got"], W / 2, 312, 52, outline=12, outline_col=INK)
            text(ctx, item[0] + "!", W / 2, 432, 118, col=(1, 0.93, 0.3), outline=20, outline_col=INK, max_w=W - 170)
        else:
            text(ctx, "Pause on 2027", W / 2, 340, 104, outline=14, outline_col=INK, max_w=W - 150)
            text(ctx, T["ask"], W / 2, 424, 50, col=(0.88, 0.91, 1), outline=8, outline_col=INK, max_w=W - 170)
        v.emit()
    v.close()
    return {
        "length_s": round(dur, 2),
        "params": {"theme": theme, "items": [i[0] for i in items], "hit_frames": hits, "hold": HOLD},
        "title": T["title"],
        "description_extra": f"{n} different results are hiding in this loop. Pause when the ball becomes the 0 of 2027 "
                             "and comment which one you got 👇",
        "tags": ["pause on 2027", "pause challenge", "2027", "new year 2027", "happy new year 2027", "pause game",
                 "which one will you get", "new year challenge"],
        "hashtags": "#shorts #newyear #2027 #pausechallenge",
    }
