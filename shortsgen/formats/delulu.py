"""Delulu Diaries: an original cartoon series for the channel "delulu content".

Lulu, a round pink blob, sees one small real event (the setup), spirals through three
increasingly delusional thoughts while the DELULU METER fills, then gets a reality check.
Ends by asking viewers for their own most delulu moment. Every episode is a different,
hand-written script; add new ones to SCRIPTS (never reuse one) and bump `ep` each day.
Emoji live in their own field: Cairo can't draw them in text (Rule 1)."""
import json
import math
import os
import random

from .. import sound
from ..canvas import Video, bg, circle, ease, emoji, pop_scale, rrect, text, wrap, W

# id: (setup, [(thought, emoji) x3], (reality, emoji))
SCRIPTS = {
    "shoes": ("My crush said “nice shoes”",
              [("They noticed me", "🥹"), ("They've liked me for YEARS", "😳"),
               ("Wedding in June. Kids named Mango and Kiwi", "💍")],
              ("They were talking to the guy behind me", "💀")),
    "delivery": ("The delivery guy said “have a nice day”",
                 [("He cares about my day", "🥺"), ("He picked MY order on purpose", "😌"),
                  ("We're basically in a relationship", "💞")],
                 ("He says it to all 47 deliveries", "📦")),
    "story": ("Someone viewed my story at 2 AM",
              [("They can't sleep without me", "🌙"), ("They're writing me a song", "🎸"),
               ("They'll confess tomorrow, I can feel it", "💌")],
              ("It was my mom checking if I'm awake", "👩")),
    "gym": ("I went to the gym once",
            [("Arms already look bigger", "💪"), ("Brands will want to sponsor me", "📸"),
             ("Practising my Olympic speech", "🥇")],
            ("Today I can't lift my water bottle", "🫠")),
    "code": ("One line of my code worked",
             [("I'm basically a senior dev", "💻"), ("Google will call me tomorrow", "📞"),
              ("Which Tesla should I buy first?", "🚗")],
             ("I copied it and have no idea why it works", "🤡")),
    "haha": ("I sent a joke in the group chat",
             [("They're all laughing so hard", "😂"), ("I should do stand-up", "🎤"),
              ("My Netflix special drops in March", "🎬")],
             ("One reply: “ha.” With a full stop.", "😐")),
    "diary": ("I bought a new diary",
              [("New me starts today", "✍️"), ("5 AM wake-ups, 50 books a year", "📚"),
               ("Billionaire morning routine unlocked", "☀️")],
              ("Day 2: the diary is a coaster now", "☕")),
    "barista": ("The barista spelled my name right",
                [("The universe is on my side", "✨"), ("Today I get my dream job", "💼"),
                 ("This is my main character arc", "🎬")],
                ("My name is Sam", "🙃")),
    "likes": ("My new post got 2 likes",
              [("I'm going viral", "📈"), ("Should I hire a manager?", "🤔"),
               ("Planning my world tour", "🌍")],
              ("One of them is my mom", "👩")),
    "look": ("My crush looked in my direction",
             [("Eye contact means love", "👀"), ("They're waiting for me to say hi", "😳"),
              ("Our song is already decided", "🎶")],
             ("There was a clock behind me", "🕰️")),
    "study": ("I studied for 10 minutes",
              [("Topper energy", "📖"), ("My parents will cry happy tears", "🥹"),
               ("Writing my convocation speech", "🎓")],
              ("Then took a 3 hour “break”", "📱")),
    "savings": ("I saved ₹100 this month",
                [("Financial freedom era", "💸"), ("Which flat should I buy?", "🏙️"),
                 ("Retiring at 30 on a beach", "🏝️")],
                ("Spent ₹600 on food delivery tonight", "🍕")),
    "ex": ("My ex liked my photo",
           [("They miss me", "😏"), ("They're crying to our song", "🎧"),
            ("They'll beg me to come back", "🌹")],
           ("Their thumb slipped while scrolling past", "👍")),
    "boss": ("My boss said “we need to talk”",
             [("Promotion incoming", "📈"), ("Corner office with a view", "🏢"),
              ("CEO by next year", "👑")],
             ("They needed my desk for the new intern", "🪑")),
    "sleep": ("I slept 8 hours for once",
              [("I'm a whole new person", "😇"), ("Glowing skin, perfect life", "🌸"),
               ("Nothing can stop me now", "🦋")],
              ("Woke up at 3 PM and missed everything", "⏰")),
    "song": ("A stranger hummed my favourite song",
             [("We're soulmates", "🎵"), ("Fate put us on this bus", "🚌"),
              ("Telling our kids how we met", "👶")],
             ("It was the ringtone of the guy next to them", "📱")),
}

TITLES = [
    "POV: {setup_l} 🤭 | Delulu Diaries #{ep}",
    "{setup} 💭 (I'm so delulu) | Delulu Diaries #{ep}",
]

PINK = (1.0, 0.56, 0.72)
PINK_D = (0.85, 0.36, 0.55)
INK = (0.08, 0.06, 0.12)
METER_X0, METER_X1, METER_Y = 230, 960, 492


def _lulu(ctx, cx, cy, t, mood, mood_t):
    """Lulu the blob. mood: neutral, happy, smug, love, shock, cry. mood_t: seconds in mood."""
    R = 190
    bounce = math.sin(t * 2 * math.pi * 1.1)
    if mood == "love":
        bounce = math.sin(t * 2 * math.pi * 2.2)
    sx, sy = 1 + 0.035 * bounce, 1 - 0.035 * bounce
    if mood == "shock" and mood_t < 0.25:      # jump of surprise
        cy -= 60 * math.sin(math.pi * mood_t / 0.25)
        sx, sy = 0.9, 1.12
    # shadow
    ctx.save()
    ctx.translate(cx, 1400)
    ctx.scale(1, 0.18)
    circle(ctx, 0, 0, R * 0.9, (0, 0, 0), 0.45)
    ctx.restore()
    # feet
    for dx in (-80, 80):
        ctx.save()
        ctx.translate(cx + dx, cy + R * sy - 8)
        ctx.scale(1, 0.55)
        circle(ctx, 0, 0, 48, PINK_D)
        ctx.restore()
    # body
    ctx.save()
    ctx.translate(cx, cy)
    ctx.scale(sx, sy)
    circle(ctx, 0, 0, R, PINK)
    circle(ctx, -60, -70, 55, (1, 1, 1), 0.18)       # shine
    # tuft
    ctx.new_path()
    ctx.move_to(-14, -R + 6)
    ctx.curve_to(-30, -R - 60, 40, -R - 70, 22, -R - 20)
    ctx.set_source_rgb(*PINK_D)
    ctx.set_line_width(14)
    ctx.set_line_cap(1)
    ctx.stroke()
    ex, ey = 68, -20
    blink = (t % 3.1) < 0.12 and mood in ("neutral", "smug")
    ctx.set_line_width(12)
    ctx.set_source_rgb(*INK)
    if mood in ("happy",) or blink:
        for s in (-1, 1):                      # ^ ^ eyes, or a closed line when blinking
            ctx.new_path()
            if blink:
                ctx.move_to(s * ex - 26, ey)
                ctx.line_to(s * ex + 26, ey)
            else:
                ctx.arc(s * ex, ey + 12, 26, math.pi * 1.15, math.pi * 1.85)
            ctx.stroke()
    elif mood == "smug":
        for s in (-1, 1):
            circle(ctx, s * ex, ey, 30, (1, 1, 1))
            circle(ctx, s * ex + 8, ey + 6, 15, INK)
            ctx.new_path()                     # heavy lids
            ctx.rectangle(s * ex - 34, ey - 34, 68, 30)
            ctx.set_source_rgb(*PINK)
            ctx.fill()
            ctx.new_path()
            ctx.move_to(s * ex - 32, ey - 4)
            ctx.line_to(s * ex + 32, ey - 4)
            ctx.set_source_rgb(*INK)
            ctx.stroke()
    elif mood == "love":
        k = 1 + 0.12 * math.sin(t * 2 * math.pi * 3)
        for s in (-1, 1):
            emoji(ctx, "💖", s * ex, ey, 78 * k)
    elif mood == "shock":
        for s in (-1, 1):
            circle(ctx, s * ex, ey, 40, (1, 1, 1))
            circle(ctx, s * ex, ey, 11, INK)
    elif mood == "cry":
        for s in (-1, 1):
            ctx.new_path()
            ctx.arc(s * ex, ey - 6, 26, math.pi * 0.15, math.pi * 0.85)
            ctx.set_source_rgb(*INK)
            ctx.stroke()
            for k in range(3):                 # falling tears
                ph = (mood_t * 1.6 + k / 3) % 1
                circle(ctx, s * (ex + 10), ey + 30 + ph * 150, 13, (0.45, 0.75, 1), 1 - ph)
    else:                                      # neutral
        for s in (-1, 1):
            circle(ctx, s * ex, ey, 30, (1, 1, 1))
            circle(ctx, s * ex + 4, ey - 6, 15, INK)   # looking up at the thought
    # blush
    if mood in ("happy", "smug", "love"):
        for s in (-1, 1):
            circle(ctx, s * 112, ey + 52, 30, (1, 0.3, 0.45), 0.55)
    # mouth
    ctx.set_source_rgb(*INK)
    ctx.set_line_width(11)
    ctx.new_path()
    if mood in ("happy", "love"):
        ctx.arc(0, 50, 46, 0.15 * math.pi, 0.85 * math.pi)
        ctx.close_path()
        ctx.set_source_rgb(0.45, 0.08, 0.2)
        ctx.fill_preserve()
        ctx.set_source_rgb(*INK)
        ctx.stroke()
    elif mood == "smug":
        ctx.move_to(-20, 72)
        ctx.curve_to(10, 86, 40, 76, 52, 52)
        ctx.stroke()
    elif mood == "shock":
        ctx.save()
        ctx.translate(0, 85)
        ctx.scale(1, 1.3)
        ctx.arc(0, 0, 26, 0, 2 * math.pi)
        ctx.restore()
        ctx.set_source_rgb(0.45, 0.08, 0.2)
        ctx.fill()
    elif mood == "cry":
        for i in range(5):                     # wobbly frown
            x = -48 + i * 24
            y = 92 + (8 if i % 2 else -4) * math.sin(mood_t * 18)
            ctx.line_to(x, y - 18 * math.sin(math.pi * i / 4))
        ctx.stroke()
    else:
        ctx.move_to(-28, 70)
        ctx.curve_to(-10, 82, 10, 82, 28, 70)
        ctx.stroke()
    ctx.restore()
    if mood == "shock":
        emoji(ctx, "💧", cx + 170, cy - 150, 70)


def _bubble(ctx, x, y, w, h, fill, border, trail_to=None, a=1.0):
    """A thought cloud: rounded box with scalloped edge and a trail of puffs."""
    ctx.save()
    bumps = []
    n_w, n_h = 7, 3
    for i in range(n_w + 1):
        bumps += [(x + w * i / n_w, y), (x + w * i / n_w, y + h)]
    for j in range(1, n_h):
        bumps += [(x, y + h * j / n_h), (x + w, y + h * j / n_h)]
    for pass_ in (0, 1):                       # border pass, then fill pass
        col, grow = (border, 8) if pass_ == 0 else (fill, 0)
        for bx, by in bumps:
            circle(ctx, bx, by, 46 + grow, col, a)
        rrect(ctx, x - grow, y - grow, w + 2 * grow, h + 2 * grow, 40)
        ctx.set_source_rgba(*col, a)
        ctx.fill()
        if trail_to:
            (x0, y0), (x1, y1) = (x + w * 0.62, y + h + 40), trail_to
            for k, r in enumerate((26, 19, 13)):
                f = (k + 1) / 4
                circle(ctx, x0 + (x1 - x0) * f, y0 + (y1 - y0) * f, r + grow, col, a)
    ctx.restore()


def _aired(manifest="manifest.jsonl"):
    """Scripts already uploaded, in upload order."""
    if not os.path.exists(manifest):
        return []
    rows = [json.loads(line) for line in open(manifest) if line.strip()]
    return [r["params"]["script"] for r in rows if r.get("format") == "delulu" and r.get("video_id")]


def make(out, seed=1, **opts):
    rng = random.Random(seed)
    aired = _aired()
    # default: the next episode number and a script that has never aired (no repeats)
    fresh = sorted(set(SCRIPTS) - set(aired))
    if not opts.get("script") and not fresh:
        raise SystemExit("delulu: every script has aired; write new ones in SCRIPTS")
    sid = opts.get("script") or rng.choice(fresh)
    if sid in aired:
        raise SystemExit(f"delulu: script {sid!r} already aired; pick another")
    setup, thoughts, (reality, r_emoji) = SCRIPTS[sid]
    ep = int(opts.get("ep", len(aired) + 1))
    fps = 30
    t0 = 1.3                     # setup alone
    beat = float(opts.get("beat", 2.3))
    t_real = t0 + 3 * beat
    t_end = t_real + 2.4         # end card starts
    dur = t_end + 1.8

    mix = sound.Mix(dur)
    mix.add(0, sound.beat(t_real, bpm=118, seed=seed, vol=0.5))
    for k in range(3):
        mix.add(t0 + k * beat, sound.pop(0.5))
        mix.add(t0 + k * beat + 0.15, sound.tone(523.25 * (1.26 ** k), 0.5, 0.25, decay=6))
    mix.add(t0 + 2 * beat + 0.3, sound.win(0.3))
    mix.add(t_real, sound.whoosh(0.35, 0.4, seed))
    mix.add(t_real + 0.05, sound.buzz(0.45))
    for k, f in enumerate((392.0, 349.2, 311.1, 261.6)):    # sad trombone-ish fall
        mix.add(t_real + 0.5 + k * 0.32, sound.tone(f, 0.4, 0.3, decay=4, harmonics=(1, 0.6, 0.3)))
    mix.add(t_end, sound.ding(880, 0.35))
    wav = out[:-4] + ".wav"
    mix.write(wav)

    v = Video(out, wav, fps)
    ctx = v.ctx
    for fi in range(int(dur * fps)):
        t = fi / fps
        k = min(2, int((t - t0) // beat)) if t >= t0 else -1
        real = t >= t_real
        end = t >= t_end
        shake = 14 * math.sin(t * 90) * max(0.0, 1 - (t - t_real) / 0.35) if real else 0.0

        bg(ctx, (0.05, 0.03, 0.09), (0.12, 0.05, 0.16))
        ctx.save()
        ctx.translate(shake, 0)
        # series badge
        rrect(ctx, W / 2 - 330, 165, 660, 84, 42)
        ctx.set_source_rgb(*PINK)
        ctx.fill()
        text(ctx, f"DELULU DIARIES · #{ep}", W / 2, 224, 48, col=INK, max_w=600)
        # setup line, or the comment ask on the end card
        if end:
            text(ctx, "COMMENT YOUR MOST\nDELULU MOMENT", W / 2, 330, 66, col=(1, 0.85, 0.2), outline=8)
        else:
            size = 60
            lines = wrap(ctx, setup, size, 900)
            text(ctx, "\n".join(lines), W / 2, 330 if len(lines) > 1 else 360, size, outline=7)
        # delulu meter
        if t < t_real:
            lvl = 0.0 if k < 0 else (k + ease((t - t0 - k * beat) / 0.4)) / 3
        else:
            lvl = max(0.0, 1 - (t - t_real) / 0.5)
        if end:
            text(ctx, "new episode every day · follow", W / 2, METER_Y + 24, 44, col=(0.85, 0.85, 0.9),
                 outline=4)
        else:
            rrect(ctx, METER_X0, METER_Y, METER_X1 - METER_X0, 40, 20)
            ctx.set_source_rgba(1, 1, 1, 0.12)
            ctx.fill()
            if lvl > 0.01:
                rrect(ctx, METER_X0, METER_Y, max(40, (METER_X1 - METER_X0) * lvl), 40, 20)
                ctx.set_source_rgb(*(PINK if not real else (1, 0.3, 0.35)))
                ctx.fill()
            text(ctx, "DELULU", 150, METER_Y + 33, 34, col=PINK, max_w=130)
            pct = "999%" if (k == 2 and not real and t - t0 - 2 * beat > 0.4) else f"{round(lvl * 100)}%"
            text(ctx, pct, (METER_X0 + METER_X1) / 2, METER_Y + 32, 32, col=(1, 1, 1), outline=4)
        # thought bubble / reality box
        bx, by, bw, bh = 150, 610, 780, 230
        if not real and k >= 0:
            lt = t - t0 - k * beat
            a = min(1.0, lt / 0.12) if k == 0 else 1.0
            _bubble(ctx, bx, by, bw, bh, (1, 1, 1), PINK, trail_to=(640, 965), a=a)
            s = pop_scale(lt, 0.25)
            if s > 0:
                ctx.save()
                ctx.translate(W / 2, by + bh / 2)
                ctx.scale(s, s)
                lines = wrap(ctx, thoughts[k][0], 62, bw - 40)
                n = len(lines)
                text(ctx, "\n".join(lines), 0, -((n - 1) * 62 * 1.18) / 2 + 22, 62, col=INK, max_w=bw - 40)
                ctx.restore()
                emoji(ctx, thoughts[k][1], bx + bw - 10, by - 30, 120 * pop_scale(lt - 0.15, 0.3),
                      angle=0.15 * math.sin(t * 4))
        elif not real:                         # before the first thought: "..." puffs
            for i in range(3):
                on = (t * 3) % 3 >= i
                circle(ctx, W / 2 - 60 + i * 60, by + bh / 2, 18, PINK, 0.9 if on else 0.25)
        else:
            lt = t - t_real
            s = pop_scale(lt, 0.25)
            rrect(ctx, 110, 600, 860, 260, 36)
            ctx.set_source_rgb(1, 0.27, 0.33)
            ctx.fill()
            text(ctx, "REALITY CHECK", W / 2, 668, 50, col=(1, 0.92, 0.3), outline=5)
            if s > 0:
                ctx.save()
                ctx.translate(W / 2, 760)
                ctx.scale(s, s)
                lines = wrap(ctx, reality, 56, 780)
                n = len(lines)
                text(ctx, "\n".join(lines), 0, -((n - 1) * 56 * 1.18) / 2 + 20, 56, outline=5, max_w=780)
                ctx.restore()
            emoji(ctx, r_emoji, 905, 590, 120 * pop_scale(lt - 0.2, 0.3))
        # Lulu
        if real:
            mood, mt = ("shock", t - t_real) if t - t_real < 0.7 else ("cry", t - t_real - 0.7)
        elif k < 0:
            mood, mt = "neutral", t
        else:
            mood, mt = ("happy", "smug", "love")[k], t - t0 - k * beat
        _lulu(ctx, W / 2, 1185, t, mood, mt)
        ctx.restore()
        v.emit()
    v.close()
    setup_l = setup[0].lower() + setup[1:] if not setup.startswith("I ") else setup
    title = rng.choice(TITLES).format(setup=setup, setup_l=setup_l, ep=ep)
    return {
        "length_s": round(dur, 1),
        "params": {"script": sid, "ep": ep, "beat": beat},
        "title": title[:100],
        "description_extra": (f"Delulu Diaries #{ep}: {setup}. Lulu gets a little carried away. "
                              "What's the most delulu thing you've ever believed? Tell me in the comments."),
        "tags": ["delulu", "delulu is the solulu", "relatable", "pov", "funny", "cartoon", "animation",
                 "overthinking", "comedy", "delulu diaries"],
        "hashtags": "#shorts #delulu #relatable #pov #funny #animation",
    }
