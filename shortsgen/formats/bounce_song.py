"""Bounce Song (12-28, the owner asked for it): a ball falls down a column of glowing bars and every
bounce plays the next note of a famous melody; "Guess the song", the name is shown at the end.

Only PUBLIC-DOMAIN melodies (Beethoven, Grieg, Mozart, folk), played by our own synth: no
copyrighted music (hard rule), so no pop songs, however famous.

How the bars are placed: the note times are fixed by the melody. Between two notes the ball flies a
real parabola under gravity; at each note time a bar is put exactly where the ball is, tilted so it
turns the incoming velocity into the outgoing one (the bar's normal is the change in velocity),
so every bounce lands on its note. The ball keeps a horizontal direction until a wall is near, then
turns back. The camera follows the ball down. Seeds change the horizontal speed, the drop rate and
the colours; a few are tried and the one whose path keeps clear of the other bars is kept.
Look (`_look.py`): one caption line, a plain note count, nothing over the action, the song's name on
the dimmed screen at the end.
"""
import math
import random

import cairo
import numpy as np

from .. import sound
from . import _look as L
from ..canvas import Video, W, H, text, hsv, pop_scale, ease

FPS = 60
G = 1800.0                      # px/s^2
R = 24                          # ball radius
BAR_L, BAR_T = 108, 16
XMIN, XMAX = 120, 960           # keep clear of YouTube's right-edge buttons
BALL_Y = 800                    # where the camera holds the ball on screen
TOP = 390                       # nothing of the scene above this (caption + count live there)
LEAD = 0.9                      # free fall before the first note

# (name, composer line, seconds per unit, [(midi, units until the next note), ...])
SONGS = {
    "fur_elise": ("Für Elise", "Beethoven, 1810", 0.21, [
        (76, 1), (75, 1), (76, 1), (75, 1), (76, 1), (71, 1), (74, 1), (72, 1), (69, 3),
        (60, 1), (64, 1), (69, 1), (71, 3), (64, 1), (68, 1), (71, 1), (72, 3), (64, 1),
        (76, 1), (75, 1), (76, 1), (75, 1), (76, 1), (71, 1), (74, 1), (72, 1), (69, 3),
        (60, 1), (64, 1), (69, 1), (71, 3), (64, 1), (72, 1), (71, 1), (69, 4)]),
    "ode_to_joy": ("Ode to Joy", "Beethoven, 1824", 0.2, [
        (64, 2), (64, 2), (65, 2), (67, 2), (67, 2), (65, 2), (64, 2), (62, 2),
        (60, 2), (60, 2), (62, 2), (64, 2), (64, 3), (62, 1), (62, 4),
        (64, 2), (64, 2), (65, 2), (67, 2), (67, 2), (65, 2), (64, 2), (62, 2),
        (60, 2), (60, 2), (62, 2), (64, 2), (62, 3), (60, 1), (60, 4)]),
    "mountain_king": ("In the Hall of the Mountain King", "Grieg, 1875", 0.2, [
        (59, 1), (61, 1), (62, 1), (64, 1), (66, 1), (62, 1), (66, 2),
        (65, 1), (61, 1), (65, 2), (64, 1), (60, 1), (64, 2),
        (59, 1), (61, 1), (62, 1), (64, 1), (66, 1), (62, 1), (66, 1), (71, 1),
        (69, 1), (66, 1), (62, 1), (66, 1), (69, 4),
        (66, 1), (68, 1), (69, 1), (71, 1), (73, 1), (69, 1), (73, 2),
        (72, 1), (68, 1), (72, 2), (71, 1), (67, 1), (71, 2),
        (66, 1), (68, 1), (69, 1), (71, 1), (73, 1), (69, 1), (73, 1), (78, 1),
        (76, 1), (73, 1), (69, 1), (73, 1), (76, 4)]),
    "turkish_march": ("Turkish March", "Mozart, 1783", 0.16, [
        (71, 1), (69, 1), (68, 1), (69, 1), (72, 4),
        (74, 1), (72, 1), (71, 1), (72, 1), (76, 4),
        (77, 1), (76, 1), (75, 1), (76, 1), (83, 1), (81, 1), (80, 1), (81, 1),
        (83, 1), (81, 1), (80, 1), (81, 1), (84, 6),
        (81, 2), (84, 2), (83, 1), (81, 1), (79, 1), (81, 1), (83, 1), (81, 1), (79, 1), (81, 1),
        (83, 1), (81, 1), (79, 1), (78, 1), (76, 6)]),
    "twinkle": ("Twinkle Twinkle Little Star", "French folk melody, 1761", 0.19, [
        (60, 2), (60, 2), (67, 2), (67, 2), (69, 2), (69, 2), (67, 4),
        (65, 2), (65, 2), (64, 2), (64, 2), (62, 2), (62, 2), (60, 4),
        (67, 2), (67, 2), (65, 2), (65, 2), (64, 2), (64, 2), (62, 4),
        (67, 2), (67, 2), (65, 2), (65, 2), (64, 2), (64, 2), (62, 4)]),
}
ORDER = ["fur_elise", "mountain_king", "ode_to_joy", "turkish_march", "twinkle"]

TITLES = [
    "Every bounce plays a note 🎵 Can you guess the song?",
    "Guess the song 🎵 every bounce is one note",
    "This ball plays a famous song 🎵 guess it",
]


def _path(song, seed, vx, k):
    """Bounce points p_i (at note times t_i), outgoing velocities, bar normals."""
    _, _, unit, notes = SONGS[song]
    times = [LEAD]
    for _, u in notes[:-1]:
        times.append(times[-1] + u * unit)
    rng = random.Random(seed)
    x0 = rng.uniform(300, 780)
    d = rng.choice([-1, 1])
    p = np.array([x0, 0.0])
    v = np.array([d * vx * 0.6, 0.0])
    v0 = v.copy()
    pts, vout, normals = [], [], []
    t_prev = 0.0
    for i, t in enumerate(times):
        dt = t - t_prev
        p = p + v * dt + np.array([0, 0.5 * G * dt * dt])
        v_in = v + np.array([0, G * dt])
        nxt = times[i + 1] - t if i + 1 < len(times) else 0.6
        if not (XMIN + 60 < p[0] + d * vx * nxt < XMAX - 60):
            d = -d
        dy = k * nxt
        vo = np.array([d * vx, (dy - 0.5 * G * nxt * nxt) / nxt])
        n = vo - v_in
        n = n / (np.linalg.norm(n) + 1e-9)
        pts.append(p.copy()); vout.append(vo); normals.append(n)
        v = vo
        t_prev = t
    return np.array(times), np.array(pts), np.array(vout), np.array(normals), v0


def _bars(pts, normals):
    c = pts - normals * (R + BAR_T / 2)
    tang = np.stack([-normals[:, 1], normals[:, 0]], 1)
    return c, tang


def _ball(times, pts, vout, t, v0=None):
    if t < times[0]:                     # free fall from the start into the first bar
        T = times[0]
        p0 = pts[0] - v0 * T - np.array([0, 0.5 * G * T * T])
        return p0 + v0 * t + np.array([0, 0.5 * G * t * t])
    i = int(np.searchsorted(times, t, side="right") - 1)
    dt = t - times[i]
    return pts[i] + vout[i] * dt + np.array([0, 0.5 * G * dt * dt])


def _clearance(times, pts, vout, normals, v0):
    """How close the flight path comes to bars it shouldn't touch (bigger is better)."""
    c, tang = _bars(pts, normals)
    worst = 1e9
    for t in np.arange(times[0], times[-1], 1 / 120):
        b = _ball(times, pts, vout, t)
        i = int(np.searchsorted(times, t, side="right") - 1)
        for j in range(max(0, i - 6), min(len(pts), i + 7)):
            if j in (i, i + 1):
                continue
            rel = b - c[j]
            along = np.clip(rel @ tang[j], -BAR_L / 2, BAR_L / 2)
            dist = np.linalg.norm(rel - along * tang[j])
            worst = min(worst, dist)
    return worst


def make(out, seed=1, **opts):
    rng = random.Random(seed * 6151 + 11)
    song = opts.get("song") or ORDER[seed % len(ORDER)]
    name, credit, unit, notes = SONGS[song]
    best = None
    for j in range(10):
        vx = 380 + 50 * (j % 4) + rng.uniform(-15, 15)
        k = 440 + 40 * (j // 4) + rng.uniform(-10, 10)
        path = _path(song, seed * 100 + j, vx, k)
        cl = _clearance(*path)
        if best is None or cl > best[0]:
            best = (cl, seed * 100 + j, vx, k)
        if cl > R + 22:
            break
    clear, sub, vx, k = best
    times, pts, vout, normals, v0 = _path(song, sub, vx, k)
    centres, tang = _bars(pts, normals)
    end = times[-1] + 0.6
    dur = end + 3.2
    hue0 = rng.random()
    lo, hi = min(m for m, _ in notes), max(m for m, _ in notes)
    cols = [hsv(hue0 + 0.75 * (m - lo) / max(1, hi - lo), 0.65, 1) for m, _ in notes]

    # sound: a soft piano-like voice per note, with a quiet octave-down for body; one chord at the end
    mix = sound.Mix(dur + 0.5)
    for t, (m, u) in zip(times, notes):
        f = 440 * 2 ** ((m - 69) / 12)
        ln = min(1.6, max(0.5, u * unit * 2.5))
        mix.add(t, sound.tone(f, ln, 0.34, decay=4.5, harmonics=(1, 0.42, 0.18, 0.08)))
        mix.add(t, sound.bell(f, ln * 1.2, 0.08))
        mix.add(t, sound.tone(f / 2, ln, 0.1, decay=5, harmonics=(1, 0.2)))
    last = notes[-1][0]
    for j, iv in enumerate((-12, -5, 0, 4)):
        mix.add(times[-1] + 0.02 + j * 0.03, sound.tone(440 * 2 ** ((last + iv - 69) / 12), 2.4, 0.12, decay=2.2,
                                                        harmonics=(1, 0.3, 0.1)))
    mix.buf = sound.reverb(mix.buf, 1.8, 0.28)
    wav = out[:-4] + ".wav"
    mix.write(wav)

    # camera: follows the ball's height, smoothed, never moving up
    nfr = int(dur * FPS)
    cam = np.zeros(nfr)
    c = pts[0][1] - 1100                    # start: the first bar low on screen, the ball drops in from the top
    for fi in range(nfr):
        t = min(fi / FPS, end)
        want = _ball(times, pts, vout, t, v0)[1] - BALL_Y
        c = max(c, c + (want - c) * 0.12)
        cam[fi] = c

    bg = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
    c0 = cairo.Context(bg)
    g = cairo.LinearGradient(0, 0, 0, H)
    g.add_color_stop_rgb(0, 0.05, 0.05, 0.1); g.add_color_stop_rgb(1, 0.02, 0.02, 0.05)
    c0.set_source(g); c0.paint()

    v = Video(out, wav, FPS)
    ctx = v.ctx
    trail = []
    for fi in range(nfr):
        t = fi / FPS
        cy = cam[fi]
        done = t >= end
        hit = int(np.searchsorted(times, t, side="right"))       # bars already played
        ctx.set_source_surface(bg); ctx.paint()
        ctx.save()
        ctx.rectangle(0, TOP, W, 1500 - TOP + 120); ctx.clip()
        # faint dots scrolling slower than the scene: a sense of falling
        ctx.set_source_rgba(1, 1, 1, 0.05)
        off = (cy * 0.35) % 90
        for yy in np.arange(TOP - off, 1650, 90):
            for xx in range(45, W, 90):
                ctx.arc(xx, yy, 2, 0, 2 * math.pi); ctx.fill()
        ctx.translate(0, -cy)
        # bars: dim until played, then lit in the note's colour; a flash and a ring on the hit
        for i in range(len(pts)):
            y = centres[i][1]
            if y - cy < TOP - 60 or y - cy > 1700:
                continue
            col = cols[i]
            a = centres[i] - tang[i] * BAR_L / 2
            b = centres[i] + tang[i] * BAR_L / 2
            ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            if i < hit:
                age = t - times[i]
                fl = max(0.0, 1 - age / 0.25)
                for lw, al in ((BAR_T * 3.2, 0.12 + 0.2 * fl), (BAR_T, 1.0)):
                    ctx.move_to(*a); ctx.line_to(*b)
                    ctx.set_line_width(lw)
                    cc = tuple(ci + (1 - ci) * fl for ci in col)
                    ctx.set_source_rgba(*cc, al); ctx.stroke()
                if age < 0.45:
                    e = ease(age / 0.45)
                    ctx.new_path(); ctx.arc(*pts[i], R + 8 + 40 * e, 0, 2 * math.pi)
                    ctx.set_line_width(4 * (1 - e) + 1)
                    ctx.set_source_rgba(*col, 0.8 * (1 - e)); ctx.stroke()
            else:
                ctx.move_to(*a); ctx.line_to(*b)
                ctx.set_line_width(BAR_T)
                ctx.set_source_rgba(*col, 0.28); ctx.stroke()
        # ball with a short trail, tinted by the last note
        bp = _ball(times, pts, vout, min(t, end), v0)
        trail.append(bp.copy())
        trail = trail[-14:]
        bc = cols[max(0, hit - 1)] if hit else (1, 1, 1)
        for j, q in enumerate(trail[:-1]):
            al = (j + 1) / len(trail) * 0.35
            ctx.new_path(); ctx.arc(*q, R * (0.4 + 0.6 * (j + 1) / len(trail)), 0, 2 * math.pi)
            ctx.set_source_rgba(*bc, al); ctx.fill()
        gl = cairo.RadialGradient(*bp, 0, *bp, R * 2.6)
        gl.add_color_stop_rgba(0, *bc, 0.45); gl.add_color_stop_rgba(1, *bc, 0)
        ctx.set_source(gl); ctx.arc(*bp, R * 2.6, 0, 2 * math.pi); ctx.fill()
        ctx.new_path(); ctx.arc(*bp, R, 0, 2 * math.pi); ctx.set_source_rgb(1, 1, 1); ctx.fill()
        ctx.restore()
        fade = cairo.LinearGradient(0, TOP, 0, TOP + 120)
        fade.add_color_stop_rgba(0, 0.05, 0.05, 0.1, 1); fade.add_color_stop_rgba(1, 0.05, 0.05, 0.1, 0)
        ctx.set_source(fade); ctx.rectangle(0, TOP, W, 120); ctx.fill()

        # caption + count (12-28 look)
        if done:
            L.caption(ctx, [("It was ", L.WHITE), (f"{name}.", L.GOLD)])
        else:
            L.caption(ctx, [("Guess the song. ", L.GOLD), ("Every bounce is a note.", L.WHITE)])
        text(ctx, f"{hit} / {len(notes)} notes", W / 2, 345, 40, font=L.FONT, bold=False, col=(0.75, 0.77, 0.88))
        if done:
            ts = t - end
            ctx.set_source_rgba(0.02, 0.02, 0.05, min(0.75, ease(ts / 0.4) * 0.75))
            ctx.rectangle(0, TOP, W, H - TOP); ctx.fill()
            kk = pop_scale(ts - 0.1, 0.35)
            if kk > 0.05:
                text(ctx, name, W / 2, 860, 96 * kk, font=L.FONT, col=L.GOLD, outline=7, outline_col=(0, 0, 0), max_w=960)
            k2 = pop_scale(ts - 0.5, 0.35)
            if k2 > 0.05:
                text(ctx, credit, W / 2, 950, 48 * k2, font=L.FONT, col=L.WHITE, bold=False)
            k3 = pop_scale(ts - 1.0, 0.35)
            if k3 > 0.05:
                text(ctx, "did you guess it? which song next?", W / 2, 1080, 44 * k3, font=L.FONT, col=(0.85, 0.88, 0.95))
        v.emit()
    v.close()
    return {
        "length_s": round(dur, 2),
        "params": {"song": song, "notes": len(notes), "sub": sub, "vx": round(vx), "drop": round(k),
                   "clearance": round(float(clear), 1)},
        "title": rng.choice(TITLES),
        "description": f"Every bounce plays one note. The song: {name} ({credit}), public domain, played by our own synth.",
        "tags": ["satisfying", "bouncing ball", "music", "guess the song", "physics", "asmr", "piano", name.lower()],
        "hashtags": "#shorts #satisfying #music #guessthesong #physics",
    }
