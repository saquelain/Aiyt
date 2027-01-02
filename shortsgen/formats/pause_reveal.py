"""Pause and see what you get (12-30, from outside research: "Pause on 2027, which language will you get?"
29M, 10M and 1.2M views in a week, several from channels under 5k subscribers).

What those do: a 6 s seamless loop; a dark, tense scene; a perfect pause turns the WHOLE scene bright
and hands you one of 8 outcomes to comment. Ours has its own mechanic and characters: a crowd of
animals tosses the New Year ball up and it is the 0 of the year for 2 frames per toss.

Physics: one gravity for every toss. The ball is always at the 0's height at the same two moments of a
toss (going up, coming down); each toss is aimed so that one of the two is exactly in the slot,
alternating, which makes the catch points repeat with period 2 and the loop seamless.

12-30: the first set (bulb digits on a stand, clock, badge, skyline) was too close to the reference and was
replaced before anything aired: foil-balloon digits on strings, snowy mountains, no clock, no badge.

01-01: evergreen themes without the year. The balloons spell a four-letter WORD whose second letter is an O and the
ball is that O: LOVE (a letter of your soulmate), HOME (which country you will live in), DOST (Hinglish: which friend
are you). The crowd is denser and turns into the result too (painted faces, things held up), as the winners' do."""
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
TEAMS = [("ARGENTINA", "AR", 0.55), ("PORTUGAL", "PT", 0.98), ("SPAIN", "ES", 0.12), ("ENGLAND", "EN", 0.62),
         ("MOROCCO", "MA", 0.36), ("NETHERLANDS", "NL", 0.06), ("ITALY", "IT", 0.4), ("BRAZIL", "BR", 0.3),
         ("INDIA", "IN", 0.08), ("FRANCE", "FR", 0.6), ("GERMANY", "DE", 0.14)]
PETS = [("A PUPPY", "🐶", 0.08), ("A KITTEN", "🐱", 0.12), ("A PENGUIN", "🐧", 0.55), ("A BABY DINO", "🦖", 0.33),
        ("A UNICORN", "🦄", 0.85), ("A TURTLE", "🐢", 0.42), ("A MONKEY", "🐵", 0.05), ("THE SECRET DRAGON", "🐲", 0.76)]
POWERS = [("SUPER SPEED", "⚡", 0.14), ("FLYING", "🦅", 0.56), ("INVISIBILITY", "👻", 0.72), ("TIME TRAVEL", "⏳", 0.09),
          ("MIND READING", "🧠", 0.92), ("ICE POWER", "❄️", 0.52), ("FIRE POWER", "🔥", 0.03), ("SUPER STRENGTH", "💪", 0.36)]
LETTERS = [(c, c, h) for c, h in (("A", 0.95), ("S", 0.55), ("M", 0.08), ("R", 0.75), ("K", 0.36), ("J", 0.14), ("N", 0.47),
                                  ("P", 0.86), ("D", 0.62), ("H", 0.02))]
HOMES = [("INDIA", "IN", 0.08), ("JAPAN", "JP", 0.94), ("USA", "US", 0.62), ("SWITZERLAND", "CH", 0.0), ("DUBAI", "AE", 0.4),
         ("ITALY", "IT", 0.34), ("CANADA", "CA", 0.99), ("NORWAY", "NO", 0.58), ("SPAIN", "ES", 0.13), ("FRANCE", "FR", 0.66)]
DOSTS = [("SABSE KANJOOS", "💸", 0.36), ("HAMESHA LATE", "⏰", 0.02), ("DRAMA QUEEN", "👑", 0.86), ("PADHAKU", "📚", 0.58),
         ("KHAANE WALA DOST", "🍕", 0.08), ("NEEND KA RAJA", "😴", 0.7), ("JUGAADU", "🔧", 0.48), ("DIL SE SACCHA", "💛", 0.13)]
SOULS = [("A WOLF", "🐺", 0.6), ("AN OWL", "🦉", 0.09), ("A LION", "🦁", 0.12), ("A DOLPHIN", "🐬", 0.53), ("A BUTTERFLY", "🦋", 0.56),
         ("A FOX", "🦊", 0.05), ("A SLEEPY SLOTH", "🦥", 0.35), ("THE SECRET UNICORN", "🦄", 0.84)]
JOBS = [("AN ASTRONAUT", "🚀", 0.66), ("A DOCTOR", "💉", 0.48), ("A YOUTUBER", "🎬", 0.0), ("A CRICKET STAR", "🏏", 0.3), ("A PILOT", "✈️", 0.55),
        ("A SINGER", "🎤", 0.86), ("THE BIG BOSS", "👑", 0.12), ("A PRO GAMER", "🎮", 0.75)]
FOODS = [("PIZZA", "🍕", 0.06), ("BIRYANI", "🍛", 0.11), ("A BURGER", "🍔", 0.09), ("SUSHI", "🍣", 0.97), ("NOODLES", "🍜", 0.02),
         ("TACOS", "🌮", 0.14), ("ICE CREAM", "🍦", 0.88), ("ONLY SALAD", "🥗", 0.34)]
SECRET = ("THE SECRET DRAGON", "THE SECRET UNICORN")      # rarer: on screen for 1 frame, the others for 2
OWN = ("dost", "soul", "jobs", "food")    # the crowd holds up the result itself
FLAGS = ("country", "team", "home")       # themes whose outcome is a flag
THEMES = {
    "love": dict(items=LETTERS, word="LOVE", ask="Which letter is your soulmate?", got="Your soulmate's letter is", scene="hearts",
                 title="Pause on LOVE ❤️ Which letter is your soulmate?", held="❤️"),
    "home": dict(items=HOMES, word="HOME", ask="Where will you live one day?", got="One day you will live in", scene="street",
                 title="Pause on HOME 🏠 Which country will you live in?"),
    "dost": dict(items=DOSTS, word="DOST", wait="Pause karo jab DOST bane", ask="Tum kaunse wale dost ho?", got="Tum ho...",
                 scene="camp", title="DOST pe pause karo 🤝 Tum kaunse wale dost ho?", lang="hi"),
    "soul": dict(items=SOULS, word="SOUL", ask="Your soul animal? One is SECRET", got="Your soul animal is", scene="aurora",
                 title="Pause on SOUL 🐺 Can you get the SECRET animal?"),
    "jobs": dict(items=JOBS, word="JOBS", ask="Which job will you get one day?", got="One day you will be", scene="city",
                 title="Pause on JOBS 💼 Which job will you get?"),
    "food": dict(items=FOODS, word="FOOD", ask="What are you eating tonight?", got="Tonight you eat", scene="market",
                 title="Pause on FOOD 🍩 What will you eat tonight?"),
    "team": dict(items=TEAMS, ask="Which football team will you get?", got="Your team is", scene="stadium",
                 title="Pause on 2027 ⚽ Which team will you get?"),
    "pet": dict(items=PETS, ask="Which pet hatches? One is SECRET", got="You hatched", scene="hills",
                title="Pause on 2027 🥚 Can you hatch the SECRET one?"),
    "power": dict(items=POWERS, ask="Which superpower will you get?", got="Your 2027 superpower", scene="space",
                  title="Pause on 2027 ⚡ Which superpower will you get?"),
    "luck": dict(items=LUCK, ask="What will 2027 bring you?", got="Your 2027 brings", 
                 title="Pause on 2027 🎆 What will your year bring?"),
    "country": dict(items=COUNTRIES, ask="Which country will you get?", got="You got", 
                    title="Pause on 2027 🌍 Which country will you get?"),
    "month": dict(items=MONTHS, ask="Which is your lucky month?", got="Your lucky month is", 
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
    elif code == "AR":
        band([(0.45, 0.68, 0.9), w, (0.45, 0.68, 0.9)])
        circle(ctx, 0, 0, r * 0.2, (0.96, 0.7, 0.1))
    elif code == "PT":
        ctx.set_source_rgb(0.85, 0.05, 0.1); ctx.rectangle(-r, -r, 2 * r, 2 * r); ctx.fill()
        ctx.set_source_rgb(0, 0.42, 0.2); ctx.rectangle(-r, -r, 0.8 * r, 2 * r); ctx.fill()
        circle(ctx, -r * 0.2, 0, r * 0.38, (1, 0.85, 0.1))
        rrect(ctx, -r * 0.42, -r * 0.24, r * 0.44, r * 0.5, r * 0.14); ctx.set_source_rgb(0.85, 0.05, 0.1); ctx.fill()
        rrect(ctx, -r * 0.33, -r * 0.16, r * 0.26, r * 0.33, r * 0.08); ctx.set_source_rgb(*w); ctx.fill()
    elif code == "ES":
        band([(0.78, 0.06, 0.1), (1, 0.77, 0), (1, 0.77, 0), (0.78, 0.06, 0.1)])
    elif code == "EN":
        band([w])
        ctx.set_source_rgb(0.81, 0.05, 0.14)
        ctx.rectangle(-r * 0.17, -r, r * 0.34, 2 * r); ctx.rectangle(-r, -r * 0.17, 2 * r, r * 0.34); ctx.fill()
    elif code == "MA":
        band([(0.76, 0.1, 0.16)])
        ctx.new_path()
        for i in range(5):
            a = -math.pi / 2 + i * 4 * math.pi / 5
            ctx.line_to(r * 0.5 * math.cos(a), r * 0.5 * math.sin(a) + 0.03 * r)
        ctx.close_path()
        ctx.set_source_rgb(0, 0.38, 0.2); ctx.set_line_width(r * 0.09); ctx.stroke()
    elif code == "NL":
        band([(0.68, 0.11, 0.16), w, (0.13, 0.27, 0.55)])
    elif code == "IT":
        band([(0, 0.55, 0.27), w, (0.8, 0.13, 0.17)], True)
    elif code == "CH":
        ctx.set_source_rgb(0.85, 0.05, 0.1); ctx.rectangle(-r, -r, 2 * r, 2 * r); ctx.fill()
        ctx.set_source_rgb(*w)
        ctx.rectangle(-r * 0.17, -r * 0.56, r * 0.34, r * 1.12); ctx.rectangle(-r * 0.56, -r * 0.17, r * 1.12, r * 0.34); ctx.fill()
    elif code == "AE":
        band([(0, 0.48, 0.2), w, (0.05, 0.05, 0.05)])
        ctx.set_source_rgb(0.9, 0.05, 0.1); ctx.rectangle(-r, -r, r * 0.62, 2 * r); ctx.fill()
    elif code == "NO":
        band([(0.73, 0.05, 0.18)])
        for c, q in ((w, 0.24), ((0, 0.13, 0.36), 0.12)):
            ctx.set_source_rgb(*c)
            ctx.rectangle(-r * 0.25 - r * q, -r, 2 * r * q, 2 * r); ctx.rectangle(-r, -r * q, 2 * r, 2 * r * q); ctx.fill()
    elif code == "CA":
        band([(0.85, 0.05, 0.1), w, w, (0.85, 0.05, 0.1)], True)
        half = ((0, -.5), (.1, -.33), (.2, -.38), (.15, -.12), (.28, -.26), (.32, -.18), (.48, -.2), (.42, -.04), (.5, .02),
                (.27, .2), (.3, .29), (.03, .25), (.03, .5))
        ctx.new_path()
        for x, y in half + tuple((-x, y) for x, y in half[::-1]):
            ctx.line_to(x * r, y * r)
        ctx.close_path(); ctx.set_source_rgb(0.85, 0.05, 0.1); ctx.fill()
    elif code == "VN":
        band([(0.85, 0.11, 0.11)])
        star(0, 0.03 * r, r * 0.55, (1, 0.93, 0))


def _ball(ctx, x, y, a, hit, item, theme):
    ctx.save()
    ctx.translate(x, y)
    if theme == "pet":                          # an egg: a tall 0 that wobbles in the air, upright in the slot
        if not hit:
            ctx.rotate(0.35 * math.sin(a * 1.7))
        ctx.scale(0.86, 1.06)
        if hit:
            _hatched(ctx, item)
            ctx.restore()
            return
    circle(ctx, 0, 0, R + 9, INK)
    ctx.save()
    ctx.new_path()
    ctx.arc(0, 0, R, 0, 7)
    ctx.clip()
    if hit and theme in FLAGS:
        _flag(ctx, item[1], R)
    elif hit:
        g = cairo.RadialGradient(-30, -40, 5, 0, 0, R)
        g.add_color_stop_rgb(0, 1, 0.98, 0.85)
        g.add_color_stop_rgb(1, 1, 0.8, 0.3)
        ctx.set_source(g)
        ctx.paint()
    elif theme in ("country", "home"):          # a turning globe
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
    elif theme == "team":                       # a turning football
        ctx.set_source_rgb(0.97, 0.97, 0.99)
        ctx.paint()
        gold = (1 + math.sqrt(5)) / 2           # black patches at an icosahedron's corners, seams between them
        ico = [(0, p, q * gold) for p in (-1, 1) for q in (-1, 1)]
        ico = [t for v in ico for t in (v, (v[1], v[2], v[0]), (v[2], v[0], v[1]))]
        ico = [tuple(c / math.hypot(1, gold) for c in v) for v in ico]
        ca, sa, cb, sb = math.cos(a), math.sin(a), math.cos(0.5), math.sin(0.5)

        def rot(v):
            x_, y_, z_ = v[0] * ca + v[2] * sa, v[1], -v[0] * sa + v[2] * ca
            return x_ * cb - y_ * sb, x_ * sb + y_ * cb, z_
        ctx.set_source_rgb(*INK)
        ctx.set_line_width(6)
        for i, p in enumerate(ico):
            near = [q for q in ico if 0 < sum((u - w_) ** 2 for u, w_ in zip(p, q)) < 1.2]
            pr = rot(p)
            if pr[2] < -0.45:
                continue
            u0 = near[0]                         # order the 5 neighbours around p
            d0 = [u0[k] - p[k] * sum(m * n for m, n in zip(u0, p)) for k in range(3)]
            e0 = [p[1] * d0[2] - p[2] * d0[1], p[2] * d0[0] - p[0] * d0[2], p[0] * d0[1] - p[1] * d0[0]]
            near.sort(key=lambda q: math.atan2(sum(m * n for m, n in zip(q, e0)), sum(m * n for m, n in zip(q, d0))))
            corner = []
            for q in near:
                c = [0.68 * m + 0.32 * n for m, n in zip(p, q)]
                ln = math.sqrt(sum(m * m for m in c))
                corner.append(rot([m / ln for m in c]))
                far = [0.5 * (m + n) for m, n in zip(p, q)]
                ln = math.sqrt(sum(m * m for m in far))
                far = rot([m / ln for m in far])
                if far[2] > 0 and corner[-1][2] > 0:
                    ctx.move_to(corner[-1][0] * R, corner[-1][1] * R)
                    ctx.line_to(far[0] * R, far[1] * R)
                    ctx.stroke()
            if all(c[2] > -0.05 for c in corner):
                ctx.new_path()
                for c in corner:
                    ctx.line_to(c[0] * R, c[1] * R)
                ctx.close_path()
                ctx.fill()
    elif theme == "pet":                        # a spotted egg
        ctx.set_source_rgb(1, 0.95, 0.84)
        ctx.paint()
        for x_, y_, q, c in ((-.5, -.35, .2, (.35, .75, .62)), (.25, -.6, .15, (1, .55, .45)), (.5, 0, .2, (.35, .75, .62)),
                             (-.1, -.05, .17, (1, .55, .45)), (-.6, .3, .15, (1, .75, .25)), (.05, .55, .2, (.35, .75, .62)),
                             (.5, .55, .13, (1, .55, .45))):
            circle(ctx, x_ * R, y_ * R, q * R, c)
    elif theme == "power":                      # a ball of energy
        g = cairo.RadialGradient(0, 0, 4, 0, 0, R)
        g.add_color_stop_rgb(0, 1, 1, 1)
        g.add_color_stop_rgb(0.4, 0.45, 0.95, 1)
        g.add_color_stop_rgb(1, 0.25, 0.2, 0.95)
        ctx.set_source(g)
        ctx.paint()
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        for i in range(6):                       # sparks from the core to the rim
            b = i * math.pi / 3 + a * 0.6
            ctx.new_path()
            for j in range(7):
                q = 0.18 + 0.14 * j
                jag = 0.22 * (-1) ** j * (0.6 + 0.4 * math.sin(i * 2.1 + a * 3 + j))
                ctx.line_to(R * q * math.cos(b + jag), R * q * math.sin(b + jag))
            ctx.set_line_width(7)
            ctx.set_source_rgba(1, 1, 1, 0.85)
            ctx.stroke()
    elif theme == "love":                       # a heart that turns with the ball
        ctx.set_source_rgb(1, 0.45, 0.62)
        ctx.paint()
        for q in (0, math.pi / 2, math.pi, 3 * math.pi / 2):
            z = math.cos(q + a)
            if z > 0.05:
                ctx.save(); ctx.translate(R * 0.98 * math.sin(q + a), 0); ctx.scale(z, 1)
                _heart(ctx, 0, 4, R * 0.62, (1, 0.95, 0.97)); ctx.restore()
    elif theme == "dost":                       # a beach ball
        ctx.set_source_rgb(1, 1, 1)
        ctx.paint()
        ctx.rotate(a)
        for i, c in enumerate(((1, 0.3, 0.3), (0.2, 0.65, 1), (1, 0.8, 0.15))):
            ctx.new_path(); ctx.move_to(-R * 0.15, -R * 0.1)
            ctx.arc(-R * 0.15, -R * 0.1, 2 * R, i * 2 * math.pi / 3, i * 2 * math.pi / 3 + math.pi / 3)
            ctx.close_path(); ctx.set_source_rgb(*c); ctx.fill()
        circle(ctx, -R * 0.15, -R * 0.1, R * 0.17, (1, 1, 1))
    elif theme == "soul":                       # a glowing spirit orb with a turning paw print
        g = cairo.RadialGradient(0, 0, 4, 0, 0, R)
        g.add_color_stop_rgb(0, 0.9, 1, 0.97)
        g.add_color_stop_rgb(0.6, 0.35, 0.9, 0.8)
        g.add_color_stop_rgb(1, 0.1, 0.45, 0.6)
        ctx.set_source(g)
        ctx.paint()
        for q in (0, math.pi / 2, math.pi, 3 * math.pi / 2):
            z = math.cos(q + a)
            if z > 0.05:
                ctx.save(); ctx.translate(R * 0.98 * math.sin(q + a), 4); ctx.scale(z, 1)
                for x_, y_, rx, ry in ((0, .2, .3, .25), (-.38, -.1, .12, .16), (-.14, -.34, .12, .17), (.14, -.34, .12, .17), (.38, -.1, .12, .16)):
                    ctx.save(); ctx.translate(x_ * R, y_ * R); ctx.scale(rx * R, ry * R)
                    ctx.new_path(); ctx.arc(0, 0, 1, 0, 7); ctx.restore()
                    ctx.set_source_rgb(0.05, 0.25, 0.4); ctx.fill()
                ctx.restore()
    elif theme == "jobs":                       # a gold coin, its star turning
        ctx.set_source_rgb(0.9, 0.56, 0.08)
        ctx.paint()
        circle(ctx, 0, 0, R * 0.84, (1, 0.8, 0.22))
        ctx.rotate(a)
        ctx.new_path()
        for i in range(10):
            q, b = R * (0.58 if i % 2 == 0 else 0.25), -math.pi / 2 + i * math.pi / 5
            ctx.line_to(q * math.cos(b), q * math.sin(b))
        ctx.close_path(); ctx.set_source_rgb(0.86, 0.5, 0.05); ctx.fill()
    elif theme == "food":                       # an iced donut
        ctx.set_source_rgb(0.87, 0.58, 0.28)
        ctx.paint()
        ctx.rotate(a)
        ctx.new_path()
        for i in range(61):
            b = i * math.pi / 30
            q = R * (0.86 + 0.06 * math.sin(7 * b))
            ctx.line_to(q * math.cos(b), q * math.sin(b))
        ctx.close_path(); ctx.set_source_rgb(1, 0.5, 0.72); ctx.fill()
        ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_width(9)
        for i in range(16):
            b, q = i * 2.4, R * (0.48 + 0.26 * ((i * 7) % 5) / 4)
            x_, y_, t_ = q * math.cos(b), q * math.sin(b), i * 1.7
            ctx.move_to(x_ - 7 * math.cos(t_), y_ - 7 * math.sin(t_)); ctx.line_to(x_ + 7 * math.cos(t_), y_ + 7 * math.sin(t_))
            ctx.set_source_rgb(*((1, 1, 1), (1, 0.9, 0.3), (0.35, 0.8, 1), (0.5, 0.95, 0.55))[i % 4]); ctx.stroke()
        circle(ctx, 0, 0, R * 0.34, (0.72, 0.43, 0.18))
        circle(ctx, 0, 0, R * 0.27, INK)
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
    if hit and theme in ("luck", "power") + OWN:
        emoji(ctx, item[1], 0, 2, 138)
    elif hit and theme == "love":
        _heart(ctx, 0, 6, R * 0.86, (0.95, 0.13, 0.3))
        text(ctx, item[1], 0, 36, 104, col=(1, 1, 1), outline=0)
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


def _heart(ctx, x, y, r, col):
    ctx.new_path()
    ctx.move_to(x, y + r * 0.85)
    ctx.curve_to(x - r * 1.5, y - r * 0.1, x - r * 0.75, y - r * 1.15, x, y - r * 0.38)
    ctx.curve_to(x + r * 0.75, y - r * 1.15, x + r * 1.5, y - r * 0.1, x, y + r * 0.85)
    ctx.close_path()
    ctx.set_source_rgb(*col)
    ctx.fill()


def _hatched(ctx, item):
    """The hit frame of the egg: the animal looks out of the broken shell (still an upright 0)."""
    secret = item[0] in SECRET
    circle(ctx, 0, 0, R + 9, INK)
    g = cairo.RadialGradient(0, 0, 5, 0, 0, R)
    g.add_color_stop_rgb(0, 1, 1, 0.9)
    g.add_color_stop_rgb(1, *((0.8, 0.45, 1) if secret else (1, 0.82, 0.35)))
    circle(ctx, 0, 0, R, (1, 1, 1))
    ctx.arc(0, 0, R, 0, 7); ctx.set_source(g); ctx.fill()
    ctx.save(); ctx.scale(1 / 0.86, 1 / 1.06); emoji(ctx, item[1], 0, -14, 142); ctx.restore()
    ctx.new_path()                               # the lower shell, with a jagged edge
    for i in range(9):
        ctx.line_to(-R * 0.91 + i * R * 0.2275, R * (0.62 if i % 2 else 0.4))
    ctx.arc(0, 0, R, 0.42, math.pi - 0.42)
    ctx.close_path()
    ctx.set_source_rgb(1, 0.95, 0.84); ctx.fill_preserve()
    ctx.set_source_rgb(*INK); ctx.set_line_width(7); ctx.stroke()
    circle(ctx, -R * 0.2, R * 0.8, R * 0.1, (0.35, 0.75, 0.62))
    circle(ctx, R * 0.35, R * 0.74, R * 0.1, (1, 0.55, 0.45))


def _scene(ctx, scene, lit, hue, night, seedpts):
    """What stands behind the crowd, per theme (the first themes have the snowy mountains)."""
    n1 = night[1]

    def tone(k, dv=0.62, ds=0.5):
        return hsv(hue + 0.06, ds, min(1, dv * k)) if lit else tuple(min(1, c * (0.55 + 0.35 * k)) for c in n1)
    if scene == "stadium":
        for sd in (-1, 1):                       # floodlight masts
            x = W / 2 + sd * 455
            if lit:
                ctx.new_path(); ctx.move_to(x, 640); ctx.line_to(W / 2 - sd * 60, 1420); ctx.line_to(W / 2 + sd * 420, 1420)
                ctx.close_path(); ctx.set_source_rgba(1, 1, 0.85, 0.22); ctx.fill()
            ctx.rectangle(x - 9, 980, 18, 440); ctx.set_source_rgb(*tone(0.5)); ctx.fill()
            rrect(ctx, x - 76, 930, 152, 84, 12); ctx.set_source_rgb(*tone(0.4)); ctx.fill()
            for i in range(4):
                for j in range(2):
                    circle(ctx, x - 54 + 36 * i, 953 + 38 * j, 14, (1, 1, 0.8) if lit else (0.55, 0.6, 0.62))
        for k, (y0, h) in enumerate(((1075, 130), (1185, 240))):    # two tiers of fans
            ctx.new_path(); ctx.move_to(-20, y0 - 40); ctx.curve_to(W * .3, y0 + 60, W * .7, y0 + 60, W + 20, y0 - 40)
            ctx.line_to(W + 20, y0 + h); ctx.line_to(-20, y0 + h); ctx.close_path()
            ctx.set_source_rgb(*tone(0.7 + 0.35 * k)); ctx.fill()
        for i, (qx, qy) in enumerate(seedpts):
            x = qx * W
            y = 1085 + qy * 330 + 75 * (1 - (2 * qx - 1) ** 2) - 25
            circle(ctx, x, y, 11, hsv(qx * 7 + qy, 0.55, 1) if lit else tuple(c * 1.5 + 0.05 for c in n1), 0.95 if lit else 0.5)
    elif scene == "hills":
        for k, (cx, cy, rx, ry) in enumerate(((170, 1520, 470, 370), (930, 1540, 520, 440), (540, 1560, 620, 300))):
            ctx.save(); ctx.translate(cx, cy); ctx.scale(rx, ry); ctx.arc(0, 0, 1, 0, 7); ctx.restore()
            ctx.set_source_rgb(*tone(0.75 + 0.2 * k)); ctx.fill()
        for i, (x, y, q) in enumerate(((70, 1165, 1.0), (250, 1150, .75), (850, 1105, .85), (1010, 1100, 1.1), (520, 1262, .6))):
            ctx.rectangle(x - 9 * q, y, 18 * q, 90 * q); ctx.set_source_rgb(*tone(0.35)); ctx.fill()
            for dx, dy, rr in ((-34, 0, 40), (34, 0, 40), (0, -38, 46)):
                circle(ctx, x + dx * q, y + dy * q, rr * q, tone(0.55 + 0.1 * (i % 3)))
    elif scene == "hearts":                      # rolling hills with heart-shaped trees
        for k, (cx, cy, rx, ry) in enumerate(((120, 1540, 520, 430), (960, 1560, 560, 400), (540, 1580, 640, 330))):
            ctx.save(); ctx.translate(cx, cy); ctx.scale(rx, ry); ctx.arc(0, 0, 1, 0, 7); ctx.restore()
            ctx.set_source_rgb(*tone(0.7 + 0.2 * k)); ctx.fill()
        for i, (x, y, q) in enumerate(((75, 1085, 88), (262, 1135, 62), (815, 1150, 66), (985, 1120, 92))):
            ctx.rectangle(x - 8, y, 16, 120); ctx.set_source_rgb(*tone(0.35)); ctx.fill()
            _heart(ctx, x, y, q, (1, 0.4 + 0.1 * (i % 2), 0.55) if lit else tone(0.9 + 0.25 * (i % 2)))
    elif scene == "street":                      # a row of little houses
        for i, (x, w_, h) in enumerate(((-30, 215, 250), (185, 190, 190), (375, 170, 150), (545, 170, 165), (715, 185, 205), (900, 220, 265))):
            y = 1420 - h
            wall = hsv(0.07 + i * 0.17, 0.38, 1) if lit else tone(0.8 + 0.18 * (i % 3))
            ctx.rectangle(x + 8, y, w_ - 16, h + 20); ctx.set_source_rgb(*wall); ctx.fill()
            if i % 2:
                ctx.rectangle(x + w_ * 0.68, y - 92, 26, 70); ctx.set_source_rgb(*tone(0.3)); ctx.fill()
            ctx.move_to(x - 12, y + 4); ctx.line_to(x + w_ / 2, y - 105); ctx.line_to(x + w_ + 12, y + 4); ctx.close_path()
            ctx.set_source_rgb(*(hsv(0.02 + i * 0.13, 0.7, 0.8) if lit else tone(0.3))); ctx.fill()
            for wx in (0.28, 0.72):
                rrect(ctx, x + w_ * wx - 22, y + 28, 44, 52, 7)
                ctx.set_source_rgb(*((1, 0.97, 0.7) if lit else (0.85, 0.66, 0.28) if (i + int(wx * 2)) % 3 else tone(0.2))); ctx.fill()
    elif scene == "camp":                        # tents between pine trees
        for i in range(9):
            x, h = -20 + 138 * i, 250 + 70 * ((i * 5) % 3)
            for j in range(3):
                y = 1400 - h * (0.25 + 0.25 * j)
                hw = 92 - 20 * j
                ctx.move_to(x - hw, y); ctx.line_to(x, y - h * 0.42); ctx.line_to(x + hw, y); ctx.close_path()
                ctx.set_source_rgb(*tone(0.45 + 0.1 * j + 0.1 * (i % 2))); ctx.fill()
        for i, (x, q) in enumerate(((235, 1.0), (850, 1.1))):
            y = 1345
            ctx.move_to(x - 165 * q, y); ctx.line_to(x, y - 200 * q); ctx.line_to(x + 165 * q, y); ctx.close_path()
            ctx.set_source_rgb(*(((1, 0.5, 0.2), (0.25, 0.7, 1))[i] if lit else tone(1.35))); ctx.fill()
            ctx.move_to(x - 48 * q, y); ctx.line_to(x, y - 200 * q); ctx.line_to(x + 48 * q, y); ctx.close_path()
            ctx.set_source_rgb(*((1, 0.95, 0.6) if lit else (0.75, 0.55, 0.22))); ctx.fill()
    elif scene == "aurora":                      # northern lights over a pine forest
        for j in range(3):
            base = 560 + 130 * j
            for k_ in range(0, W, 4):             # thin columns and a soft lower edge, or it looks like steps
                x, i = k_, k_ / 30
                y = base + 70 * math.sin(i * 0.21 + j * 1.9) + 26 * math.sin(i * 0.5 + j)
                h = 250 + 60 * math.sin(i * 0.33 + j * 2.2)
                g = cairo.LinearGradient(0, y - h, 0, y)
                c = hsv(0.4 + 0.13 * j, 0.6, 1)
                g.add_color_stop_rgba(0, *c, 0); g.add_color_stop_rgba(0.72, *c, 0.34 if lit else 0.24); g.add_color_stop_rgba(1, *c, 0)
                ctx.rectangle(x, y - h, 4, h); ctx.set_source(g); ctx.fill()
        for row, (n_, q, y0, k_) in enumerate(((15, 0.75, 1330, 0.85), (10, 1.15, 1440, 0.5))):
            for i in range(n_):
                x = -30 + i * (W + 60) / (n_ - 1)
                h = q * (230 + 75 * ((i * 7 + row) % 4) / 3 - 90 * math.sin(math.pi * i / (n_ - 1)) * (row == 1))
                for j in range(4):
                    y = y0 - h * 0.2 * j
                    hw = q * (70 - 13 * j)
                    ctx.move_to(x - hw, y); ctx.line_to(x, y - h * 0.4); ctx.line_to(x + hw, y); ctx.close_path()
                    ctx.set_source_rgb(*tone(k_ + 0.06 * j)); ctx.fill()
    elif scene == "city":                        # office towers with lit windows
        for i, (x, w_, h) in enumerate(((-20, 150, 480), (120, 130, 390), (240, 120, 310), (350, 190, 255), (540, 190, 240), (725, 115, 320), (835, 130, 410), (955, 150, 500))):
            y = 1420 - h
            ctx.rectangle(x, y, w_ - 8, h + 20); ctx.set_source_rgb(*(hsv(0.52 + 0.06 * i, 0.4, 0.95) if lit else tone(0.7 + 0.25 * (i % 3)))); ctx.fill()
            if i in (0, 7):
                ctx.rectangle(x + w_ / 2 - 9, y - 70, 10, 70); ctx.set_source_rgb(*tone(0.4)); ctx.fill()
                circle(ctx, x + w_ / 2 - 4, y - 74, 11, (1, 0.3, 0.3))
            nx = int((w_ - 20) // 32)
            for a_ in range(nx):
                for b_ in range(int(h // 46)):
                    on = (a_ * 5 + b_ * 3 + i * 7) % 4
                    ctx.rectangle(x + 14 + a_ * 32, y + 18 + b_ * 46, 18, 26)
                    ctx.set_source_rgb(*((1, 0.98, 0.75) if lit else (0.9, 0.72, 0.32) if on == 0 else tone(0.35))); ctx.fill()
    elif scene == "market":                      # food stalls with striped awnings under a string of lanterns
        for i in range(4):
            x, w_ = -25 + 285 * i, 265
            ctx.rectangle(x + 14, 1180, w_ - 28, 260); ctx.set_source_rgb(*((1, 0.9, 0.68) if lit else (0.5, 0.33, 0.14))); ctx.fill()
            for sd in (14, w_ - 28):
                ctx.rectangle(x + sd, 1180, 14, 260); ctx.set_source_rgb(*tone(0.3)); ctx.fill()
            for j in range(6):
                c = ((1, 1, 1) if j % 2 else hsv(0.0 + 0.27 * i, 0.72, 0.95)) if lit else tone(1.5 if j % 2 else 0.75)
                u = x + j * w_ / 6
                ctx.new_path(); ctx.move_to(x + 26 + j * (w_ - 52) / 6, 1085); ctx.line_to(x + 26 + (j + 1) * (w_ - 52) / 6, 1085)
                ctx.line_to(u + w_ / 6, 1185); ctx.arc(u + w_ / 12, 1185, w_ / 12, 0, math.pi); ctx.close_path()
                ctx.set_source_rgb(*c); ctx.fill()
        ctx.new_path(); ctx.move_to(-10, 960); ctx.curve_to(W * .3, 1060, W * .7, 1060, W + 10, 960)
        ctx.set_line_width(5); ctx.set_source_rgb(*tone(0.35)); ctx.stroke()
        for i in range(8):
            q = (i + 0.5) / 8
            y = 960 + 75 * 4 * q * (1 - q) + 30
            circle(ctx, q * W, y, 46, (1, 0.85, 0.4), 0.22)
            circle(ctx, q * W, y, 25, (1, 0.55 + 0.25 * (i % 2), 0.3) if lit else (0.95, 0.5 + 0.2 * (i % 2), 0.22))
    elif scene == "space":
        px, py, pr = 905, 1075, 92                # a ringed planet and a small moon
        ctx.save(); ctx.translate(px, py); ctx.rotate(-0.35); ctx.scale(1.75, 0.42)
        ctx.new_path(); ctx.arc(0, 0, pr, 0, 7); ctx.restore()
        ctx.set_line_width(20); ctx.set_source_rgb(*tone(1.2)); ctx.stroke()
        circle(ctx, px, py, pr, tone(0.9))
        circle(ctx, px - 24, py - 28, pr * 0.3, tone(1.1))
        ctx.save(); ctx.translate(px, py); ctx.rotate(-0.35); ctx.scale(1.75, 0.42)
        ctx.new_path(); ctx.arc(0, 0, pr, 0.15, math.pi - 0.15); ctx.restore()
        ctx.set_line_width(20); ctx.set_source_rgb(*tone(1.3)); ctx.stroke()
        circle(ctx, 130, 1040, 46, tone(1.1)); circle(ctx, 115, 1028, 12, tone(0.8)); circle(ctx, 146, 1054, 9, tone(0.8))
        ctx.save(); ctx.translate(W / 2, 1900); ctx.scale(1150, 640); ctx.arc(0, 0, 1, 0, 7); ctx.restore()
        ctx.set_source_rgb(*tone(1.0)); ctx.fill()
        for x, y, q in ((190, 1360, 60), (420, 1300, 34), (700, 1305, 52), (900, 1380, 46)):   # craters
            ctx.save(); ctx.translate(x, y); ctx.scale(q, q * 0.36); ctx.arc(0, 0, 1, 0, 7); ctx.restore()
            ctx.set_source_rgb(*tone(0.6)); ctx.fill()


STROKES = {"7": [((-62, -92), (62, -92), (-14, 94))], "L": [((-46, -92), (-46, 92), (54, 92))],
           "V": [((-62, -92), (0, 92), (62, -92))], "E": [((54, -92), (-46, -92), (-46, 92), (54, 92)), ((-46, 0), (38, 0))],
           "H": [((-54, -92), (-54, 92)), ((54, -92), (54, 92)), ((-54, 0), (54, 0))],
           "M": [((-68, 92), (-60, -92), (0, 20), (60, -92), (68, 92))], "T": [((-62, -92), (62, -92)), ((0, -92), (0, 92))],
           "F": [((54, -92), (-46, -92), (-46, 92)), ((-46, 0), (38, 0))]}


def _digit(ctx, ch, cx, cy, lit, f, cols):
    """A foil-balloon digit: a fat rounded stroke with a broken shine line, 224 high."""
    def path():
        ctx.new_path()
        if ch == "2":
            ctx.arc(cx, cy - 46, 58, math.pi * 1.06, math.pi * 2.18)
            ctx.line_to(cx - 60, cy + 92)
            ctx.line_to(cx + 64, cy + 92)
        elif ch == "S":
            ctx.arc_negative(cx, cy - 46, 52, -math.pi * 0.12, -math.pi * 1.5)
            ctx.arc(cx, cy + 46, 52, -math.pi * 0.5, math.pi * 0.88)
        elif ch == "U":
            ctx.move_to(cx - 56, cy - 92); ctx.line_to(cx - 56, cy + 36)
            ctx.arc_negative(cx, cy + 36, 56, math.pi, 0); ctx.line_to(cx + 56, cy - 92)
        elif ch == "O":                          # FOOD: the second O is a balloon
            ctx.save(); ctx.translate(cx, cy); ctx.scale(66, 92); ctx.arc(0, 0, 1, 0, 7); ctx.close_path(); ctx.restore()
        elif ch == "J":
            ctx.move_to(cx + 44, cy - 92); ctx.line_to(cx + 44, cy + 40)
            ctx.arc(cx - 8, cy + 40, 52, 0, math.pi)
        elif ch == "B":
            ctx.move_to(cx - 50, cy - 92); ctx.line_to(cx, cy - 92)
            ctx.arc(cx + 2, cy - 46, 46, -math.pi / 2, math.pi / 2); ctx.line_to(cx - 50, cy)
            ctx.move_to(cx, cy); ctx.arc(cx + 8, cy + 46, 46, -math.pi / 2, math.pi / 2)
            ctx.line_to(cx - 50, cy + 92); ctx.line_to(cx - 50, cy - 92)
        elif ch == "D":
            ctx.move_to(cx - 52, cy - 92); ctx.line_to(cx - 30, cy - 92)
            ctx.curve_to(cx + 92, cy - 92, cx + 92, cy + 92, cx - 30, cy + 92)
            ctx.line_to(cx - 52, cy + 92); ctx.close_path()
        else:
            for line in STROKES[ch]:
                for i, (x, y) in enumerate(line):
                    (ctx.line_to if i else ctx.move_to)(cx + x, cy + y)
    ctx.save()
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.translate(0, 12)
    for w, c in ((78, INK),):
        path(); ctx.set_line_width(w); ctx.set_source_rgb(*c); ctx.stroke()
    ctx.translate(0, -12)
    for w, c in ((76, INK), (58, cols[0] if lit else (0.17, 0.19, 0.42)),
                 (46, cols[1] if lit else (0.25, 0.28, 0.56))):
        path(); ctx.set_line_width(w); ctx.set_source_rgb(*c); ctx.stroke()
    ctx.translate(-9, -11)                       # foil shine
    path()
    ctx.set_line_width(9)
    ctx.set_dash([46, 38, 10, 60])
    ctx.set_source_rgba(1, 1, 1, 0.85 if lit else 0.22)
    ctx.stroke()
    ctx.set_dash([])
    ctx.restore()


ANIMALS = [  # kind, body, belly/face
    ("cat", (0.98, 0.62, 0.2), (1, 0.87, 0.68)), ("panda", (0.97, 0.97, 0.98), (0.13, 0.13, 0.2)),
    ("bear", (0.66, 0.42, 0.26), (0.93, 0.76, 0.56)), ("bunny", (1, 0.76, 0.85), (1, 0.92, 0.95)),
    ("frog", (0.42, 0.78, 0.33), (0.82, 0.95, 0.6)), ("chick", (1, 0.86, 0.25), (1, 0.95, 0.6)),
    ("fox", (0.93, 0.42, 0.18), (1, 0.95, 0.9)), ("mouse", (0.68, 0.72, 0.84), (0.98, 0.8, 0.86))]


def _animal(ctx, kind, body, soft, x, y, s, lit, look, up, hat, wob, code=None, held=None, paint=False):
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
        elif lit and held and sd == 1:
            emoji(ctx, held, hx + 6, hy - 52, 104)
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
    if lit and paint and code:                    # the whole face painted in the flag
        ctx.save(); ctx.new_path(); ell(0, -48, 128, 108)(); ctx.clip()
        ctx.translate(0, -48); ctx.scale(1, 0.86); _flag(ctx, code, 130); ctx.restore()
    elif kind in ("fox", "cat", "bear", "mouse", "frog", "bunny"):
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
         "month": ((0.07, 0.02, 0.13), (0.25, 0.09, 0.32)), "team": ((0.01, 0.07, 0.05), (0.04, 0.24, 0.17)),
         "pet": ((0.1, 0.04, 0.03), (0.33, 0.16, 0.1)), "power": ((0.02, 0.01, 0.07), (0.2, 0.12, 0.42)),
         "love": ((0.1, 0.01, 0.07), (0.36, 0.06, 0.22)), "home": ((0.01, 0.04, 0.14), (0.07, 0.17, 0.38)),
         "dost": ((0.01, 0.06, 0.07), (0.05, 0.25, 0.22)), "soul": ((0.01, 0.03, 0.09), (0.03, 0.17, 0.27)),
         "jobs": ((0.03, 0.03, 0.1), (0.16, 0.16, 0.36)), "food": ((0.07, 0.02, 0.05), (0.28, 0.1, 0.13))}
GOLD_FOIL = ((0.85, 0.42, 0.02), (1, 0.76, 0.12))
BALLOON = {"team": ((0.55, 0.6, 0.7), (0.97, 0.98, 1)), "pet": ((0.85, 0.2, 0.35), (1, 0.45, 0.5)),   # lit digits
           "power": ((0.05, 0.5, 0.75), (0.25, 0.9, 1)), "love": ((0.8, 0.05, 0.25), (1, 0.28, 0.42)),
           "home": ((0.85, 0.42, 0.02), (1, 0.76, 0.12)), "dost": ((0.9, 0.35, 0.05), (1, 0.62, 0.15)),
           "soul": ((0.1, 0.5, 0.55), (0.45, 1, 0.88)), "jobs": ((0.12, 0.35, 0.8), (0.35, 0.68, 1)),
           "food": ((0.85, 0.2, 0.45), (1, 0.5, 0.7))}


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
    word = T.get("word", "2027")
    evergreen = word != "2027"
    n = int(opts.get("n", 8))
    n += n % 2                                   # an even number of tosses closes the loop
    items = list(T["items"])
    if theme == "team":                          # Argentina, Portugal, Brazil and India always; the rest rotates
        keep = [i for i in items if i[1] in ("AR", "PT", "BR", "IN")]
        items = keep + rng.sample([i for i in items if i not in keep], n - 4)
    elif theme in ("country", "home"):           # India is always in; the rest rotates with the seed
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
    peaks = [(rng.uniform(-60, 60) + 270 * i, rng.uniform(250, 420), rng.uniform(230, 330)) for i in range(5)]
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
    far = [(-10 + 110 * i, 1262 + 16 * (i % 2), 0.42) for i in range(11)] if evergreen else []      # a denser crowd
    hats = [rng.random() for _ in range(14)]
    if evergreen:                                # party hats belong to New Year
        hats = [None] * 14

    scene = T.get("scene")
    fans = [(rng.random(), rng.random()) for _ in range(420)]

    v = Video(out, wav, FPS)
    ctx = v.ctx
    for f in range(total):
        bx, by, ti = at(f)
        item = items[ti]
        lit = hits[ti] <= f < hits[ti] + (1 if item[0] in SECRET else HOLD)
        hue = item[2]
        if lit:
            bx, by = sx, SLOT_Y
        _sky(ctx, lit, hue, stars, night)
        if lit:
            for q, (fx, fy, r) in enumerate(((120, 560, 110), (965, 545, 125), (90, 1010, 95), (1000, 1010, 100), (540, 560, 70))):
                _firework(ctx, fx, fy, r, hue + 0.35 + 0.17 * q)
        if scene:
            _scene(ctx, scene, lit, hue, night, fans)
        for (px, ph, pw), tone in () if scene else zip(peaks, (0.8, 1.0, 0.9, 0.75, 1.0)):   # snowy mountains
            y0 = 1420
            base = hsv(hue + 0.06, 0.5, 0.62 * tone) if lit else [c * (0.62 + 0.25 * tone) for c in night[1]]
            ctx.move_to(px - pw, y0); ctx.line_to(px, y0 - ph); ctx.line_to(px + pw, y0); ctx.close_path()
            ctx.set_source_rgb(*base); ctx.fill()
            q = 0.3
            ctx.move_to(px, y0 - ph)
            for k, (u, dn) in enumerate(((-q, q), (-q * .5, q * .72), (0, q * 1.1), (q * .5, q * .72), (q, q))):
                ctx.line_to(px + u * pw, y0 - ph + dn * ph)
            ctx.close_path()
            ctx.set_source_rgb(*((1, 1, 1) if lit else [c * 0.5 + 0.22 for c in night[1]])); ctx.fill()
        for x in xs[:1] + xs[2:]:                    # balloon strings, held by the crowd
            ctx.move_to(x, SLOT_Y + 120)
            ctx.curve_to(x + 26, 1010, x - 30, 1150, x + (W / 2 - x) * 0.12, 1420)
            ctx.set_line_width(5)
            ctx.set_source_rgba(1, 1, 1, 0.9 if lit else 0.35)
            ctx.stroke()
        for ch, x in ((word[0], xs[0]), (word[2], xs[2]), (word[3], xs[3])):
            _digit(ctx, ch, x, SLOT_Y, lit, f, BALLOON.get(theme, GOLD_FOIL))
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

        # crowd
        look = (bx, by)
        code = item[1] if theme in FLAGS else None
        held = item[1] if theme in OWN else T.get("held")
        kw = dict(code=code, held=held, paint=evergreen)
        for i, (x, y, s) in enumerate(far):
            _animal(ctx, *cast[(i * 5 + 2) % 8], x, y, s, lit, look, 1 if lit else 0.15, None, i + ti + 1, **kw)
        for i, (x, y, s) in enumerate(back):
            kd = cast[(i * 3 + 1) % 8]
            _animal(ctx, *kd, x, y, s, lit, look, 1 if lit else 0.15, hats[i] if i % 2 else None, i + ti, **kw)
        rrect(ctx, -40, 1440, W + 80, 600, 60)      # the ground, so no buildings show between bodies
        ctx.set_source_rgb(*(hsv(hue + 0.1, 0.45, 0.7) if lit else [c * 0.6 for c in night[1]]))
        ctx.fill()
        for i, (x, y, s) in enumerate(mid):
            _animal(ctx, *cast[4 + i], x, y, s, lit, look, 1 if lit else 0.2, hats[i + 5], i + ti + 2, **kw)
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
            _animal(ctx, *cast[j], x, y, s, lit, look, 1 if lit else up, hats[8 + j], j + ti, **kw)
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
                if 600 < y < 900 or 1180 < y < (1920 if theme == "love" else 1330):
                    continue                      # keep the year and flags clear
                if theme == "love":
                    _heart(ctx, x, y, 15, hsv(0.9 + 0.12 * h, 0.5, 1))
                    continue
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
        if lit:
            text(ctx, T["got"], W / 2, 290, 56, outline=12, outline_col=INK)
            text(ctx, item[0] + "!", W / 2, 432, 118, col=(1, 0.93, 0.3), outline=20, outline_col=INK, max_w=W - 170)
        else:
            text(ctx, T.get("wait") or (f"Pause when it says {word}" if evergreen else "Pause when it's 2027"), W / 2, 290, 86, outline=14, outline_col=INK, max_w=W - 130)
            text(ctx, T["ask"], W / 2, 385, 54, col=GOLD, outline=8, outline_col=INK, max_w=W - 170)
        v.emit()
    v.close()
    return {
        "length_s": round(dur, 2),
        "params": {"theme": theme, "items": [i[0] for i in items], "hit_frames": hits, "hold": HOLD},
        "title": T["title"],
        "lang": T.get("lang", "en"),
        "description_extra": (f"Is loop mein {n} alag results hain. Jab ball {word} ka O ban jaye tab pause karo aur comment "
                              "mein batao kya aaya 👇" if T.get("lang") == "hi" else
                              f"{n} different results are hiding in this loop. Pause when the ball becomes the "
                              f"{'O of ' + word if evergreen else '0 of 2027'} and comment which one you got 👇")
                             + (" The secret one is there for a single frame." if any(i[0] in SECRET for i in items) else ""),
        "tags": ["pause challenge", "pause game", "which one will you get", "pause and see what you get"]
                + ([f"pause on {word.lower()}", theme] if evergreen else
                   ["pause on 2027", "2027", "new year 2027", "happy new year 2027", "new year challenge"]),
        "hashtags": "#shorts #pausechallenge #pausegame" if evergreen else "#shorts #newyear #2027 #pausechallenge",
    }
