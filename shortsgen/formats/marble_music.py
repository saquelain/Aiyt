"""Marble Music (12-28, rebuilt from outside research after the owner called the flat 2D `bounce_song` ugly).

What the big marble-music Shorts do (93M, 82M, 21M, 16M, 14M views; frames in reports/research-2026-12-28.md):
real 3D renders, a glossy glass marble falling past instruments mounted on a coloured wall with pegs
(glowing glass tubes, xylophone keys), soft shadows on the wall, glow on the struck tube, an angled
camera that follows the marble down, and a list caption ("Top 6 most recognizable melodies") whose
blanks fill in as each song plays. Most of them use copyrighted pop songs; we can't (hard rule), so
this plays PUBLIC-DOMAIN melodies only (Beethoven, Mozart, Grieg, Brahms, folk), on our own synth.

Pipeline: this module plans everything (note times, the marble's flight, where each tube sits and
how it is tilted, the camera), `shortsgen/marble/stage.html` (three.js: PBR materials, environment
light, soft shadows, bloom) renders frame by frame in headless Chromium via `render.js`, and the
frames get the caption overlay here (`_look.py`). Physics: between two notes the marble flies a real
parabola under gravity; at each note time a tube sits exactly where the marble is, tilted so it turns
the incoming velocity into the outgoing one (normal = change in velocity), so every hit is on its note.
Software WebGL: about 0.5-1 s a frame, so a 30 s Short takes 10-20 minutes.
"""
import json
import math
import os
import random
import shutil
import subprocess

import cairo
import numpy as np
from PIL import Image

from .. import sound
from . import _look as L
from ..canvas import Video, W, H, text, pop_scale, ease

FPS = 30
G = 18.0                        # world units (1 unit = about 100 px of the old 2D plan) per s^2
R = 0.22                        # marble radius
MZ = 0.62                       # the marble flies this far in front of the wall
XLIM = 2.6
RT = 0.12                       # tube radius
HERE = os.path.dirname(os.path.abspath(__file__))
STAGE = os.path.join(os.path.dirname(HERE), "marble")

# name, composer, seconds per unit, [(midi, units until the next note)]: each the famous opening phrase
SONGS = {
    "fur_elise": ("Für Elise", "Beethoven", 0.2, [
        (76, 1), (75, 1), (76, 1), (75, 1), (76, 1), (71, 1), (74, 1), (72, 1), (69, 3),
        (60, 1), (64, 1), (69, 1), (71, 3), (64, 1), (68, 1), (71, 1), (72, 4)]),
    "ode_to_joy": ("Ode to Joy", "Beethoven", 0.19, [
        (64, 2), (64, 2), (65, 2), (67, 2), (67, 2), (65, 2), (64, 2), (62, 2),
        (60, 2), (60, 2), (62, 2), (64, 2), (64, 3), (62, 1), (62, 4)]),
    "fifth": ("Symphony No. 5", "Beethoven", 0.16, [
        (67, 1), (67, 1), (67, 1), (63, 6), (65, 1), (65, 1), (65, 1), (62, 7)]),
    "mountain_king": ("Hall of the Mountain King", "Grieg", 0.19, [
        (59, 1), (61, 1), (62, 1), (64, 1), (66, 1), (62, 1), (66, 2),
        (65, 1), (61, 1), (65, 2), (64, 1), (60, 1), (64, 3)]),
    "turkish_march": ("Turkish March", "Mozart", 0.15, [
        (71, 1), (69, 1), (68, 1), (69, 1), (72, 4), (74, 1), (72, 1), (71, 1), (72, 1), (76, 4),
        (77, 1), (76, 1), (75, 1), (76, 1), (83, 1), (81, 1), (80, 1), (81, 1), (84, 6)]),
    "nachtmusik": ("Eine kleine Nachtmusik", "Mozart", 0.16, [
        (67, 2), (62, 1), (67, 2), (62, 1), (67, 1), (62, 1), (67, 1), (71, 1), (74, 5)]),
    "lullaby": ("Brahms' Lullaby", "Brahms", 0.2, [
        (64, 1), (64, 1), (67, 3), (64, 1), (64, 1), (67, 3), (64, 1), (67, 1), (72, 2), (71, 2), (69, 2), (69, 1), (67, 3)]),
    "twinkle": ("Twinkle Twinkle Little Star", "an unknown composer", 0.19, [
        (60, 2), (60, 2), (67, 2), (67, 2), (69, 2), (69, 2), (67, 4),
        (65, 2), (65, 2), (64, 2), (64, 2), (62, 2), (62, 2), (60, 4)]),
    # traditional Scottish tune (1700s), New Year; one-song modes only (see ONE_ONLY)
    "auld_lang_syne": ("Auld Lang Syne", "a traditional Scottish tune", 0.17, [(60, 2), (65, 3), (65, 1), (65, 2), (69, 2)]),
}
ONE_ONLY = {"auld_lang_syne"}   # not in the 5-song pool, so old list seeds still give the same Short
# Longer versions for the one-song modes (owner 12-30: "increase the time of the song"; play one long
# song; or don't name it and ask for it in the comments). Same public-domain pieces, fuller phrases.
LONG = {
    "auld_lang_syne": (0.165, [
        (60, 2), (65, 3), (65, 1), (65, 2), (69, 2), (67, 3), (65, 1), (67, 2), (69, 2),
        (65, 3), (65, 1), (69, 2), (72, 2), (74, 6), (74, 2),
        (72, 3), (69, 1), (69, 2), (65, 2), (67, 3), (65, 1), (67, 2), (69, 2),
        (65, 3), (62, 1), (62, 2), (60, 2), (65, 6), (74, 2),
        (72, 3), (69, 1), (69, 2), (65, 2), (67, 3), (65, 1), (67, 2), (74, 2),
        (72, 3), (69, 1), (69, 2), (72, 2), (74, 6), (74, 2),
        (72, 3), (69, 1), (69, 2), (65, 2), (67, 3), (65, 1), (67, 2), (69, 2),
        (65, 3), (62, 1), (62, 2), (60, 2), (65, 6)]),
    "fur_elise": (0.19, [
        (76, 1), (75, 1), (76, 1), (75, 1), (76, 1), (71, 1), (74, 1), (72, 1), (69, 3),
        (60, 1), (64, 1), (69, 1), (71, 3), (64, 1), (68, 1), (71, 1), (72, 3),
        (64, 1), (76, 1), (75, 1), (76, 1), (75, 1), (76, 1), (71, 1), (74, 1), (72, 1), (69, 3),
        (60, 1), (64, 1), (69, 1), (71, 3), (64, 1), (72, 1), (71, 1), (69, 3),
        (71, 1), (72, 1), (74, 1), (76, 3), (67, 1), (77, 1), (76, 1), (74, 3),
        (65, 1), (76, 1), (74, 1), (72, 3), (64, 1), (74, 1), (72, 1), (71, 3),
        (64, 1), (76, 1), (75, 1), (76, 1), (75, 1), (76, 1), (71, 1), (74, 1), (72, 1), (69, 3),
        (60, 1), (64, 1), (69, 1), (71, 3), (64, 1), (72, 1), (71, 1), (69, 4)]),
    "ode_to_joy": (0.155, [
        (64, 2), (64, 2), (65, 2), (67, 2), (67, 2), (65, 2), (64, 2), (62, 2),
        (60, 2), (60, 2), (62, 2), (64, 2), (64, 3), (62, 1), (62, 4),
        (64, 2), (64, 2), (65, 2), (67, 2), (67, 2), (65, 2), (64, 2), (62, 2),
        (60, 2), (60, 2), (62, 2), (64, 2), (62, 3), (60, 1), (60, 4),
        (62, 2), (62, 2), (64, 2), (60, 2), (62, 2), (64, 1), (65, 1), (64, 2), (60, 2),
        (62, 2), (64, 1), (65, 1), (64, 2), (62, 2), (60, 2), (62, 2), (55, 4),
        (64, 2), (64, 2), (65, 2), (67, 2), (67, 2), (65, 2), (64, 2), (62, 2),
        (60, 2), (60, 2), (62, 2), (64, 2), (62, 3), (60, 1), (60, 4)]),
    "twinkle": (0.16, [
        (60, 2), (60, 2), (67, 2), (67, 2), (69, 2), (69, 2), (67, 4),
        (65, 2), (65, 2), (64, 2), (64, 2), (62, 2), (62, 2), (60, 4),
        (67, 2), (67, 2), (65, 2), (65, 2), (64, 2), (64, 2), (62, 4),
        (67, 2), (67, 2), (65, 2), (65, 2), (64, 2), (64, 2), (62, 4),
        (60, 2), (60, 2), (67, 2), (67, 2), (69, 2), (69, 2), (67, 4),
        (65, 2), (65, 2), (64, 2), (64, 2), (62, 2), (62, 2), (60, 4)]),
    "mountain_king": (0.17, [
        (59, 1), (61, 1), (62, 1), (64, 1), (66, 1), (62, 1), (66, 2),
        (65, 1), (61, 1), (65, 2), (64, 1), (60, 1), (64, 2),
        (59, 1), (61, 1), (62, 1), (64, 1), (66, 1), (62, 1), (66, 1), (71, 1),
        (69, 1), (66, 1), (62, 1), (66, 1), (69, 4),
        (59, 1), (61, 1), (62, 1), (64, 1), (66, 1), (62, 1), (66, 2),
        (65, 1), (61, 1), (65, 2), (64, 1), (60, 1), (64, 2),
        (59, 1), (61, 1), (62, 1), (64, 1), (66, 1), (62, 1), (66, 1), (71, 1),
        (69, 1), (66, 1), (62, 1), (66, 1), (69, 4)]),
    "turkish_march": (0.15, [
        (71, 1), (69, 1), (68, 1), (69, 1), (72, 4), (74, 1), (72, 1), (71, 1), (72, 1), (76, 4),
        (77, 1), (76, 1), (75, 1), (76, 1), (83, 1), (81, 1), (80, 1), (81, 1),
        (83, 1), (81, 1), (80, 1), (81, 1), (84, 4), (81, 2), (84, 2),
        (71, 1), (69, 1), (68, 1), (69, 1), (72, 4), (74, 1), (72, 1), (71, 1), (72, 1), (76, 4),
        (77, 1), (76, 1), (75, 1), (76, 1), (83, 1), (81, 1), (80, 1), (81, 1),
        (83, 1), (81, 1), (80, 1), (81, 1), (84, 6)]),
    "nachtmusik": (0.15, [
        (67, 2), (62, 1), (67, 2), (62, 1), (67, 1), (62, 1), (67, 1), (71, 1), (74, 5),
        (72, 2), (69, 1), (72, 2), (69, 1), (72, 1), (69, 1), (66, 1), (69, 1), (62, 5),
        (67, 2), (62, 1), (67, 2), (62, 1), (67, 1), (62, 1), (67, 1), (71, 1), (74, 5),
        (72, 2), (69, 1), (72, 2), (69, 1), (72, 1), (69, 1), (66, 1), (69, 1), (67, 5)]),
    "lullaby": (0.18, [
        (64, 1), (64, 1), (67, 3), (64, 1), (64, 1), (67, 3), (64, 1), (67, 1), (72, 2), (71, 2), (69, 2), (69, 1), (67, 3),
        (62, 1), (64, 1), (65, 2), (62, 2), (62, 1), (64, 1), (65, 3), (62, 1), (65, 1), (71, 1), (69, 1), (67, 2), (71, 2), (72, 3),
        (60, 1), (60, 1), (72, 3), (69, 1), (65, 1), (67, 3), (64, 1), (60, 1), (65, 1), (67, 1), (69, 1), (67, 3),
        (60, 1), (60, 1), (72, 3), (69, 1), (65, 1), (67, 3), (64, 1), (60, 1), (65, 1), (64, 1), (62, 1), (60, 4)]),
}
# names people may write in a comment, for the replies to "name this song" (run.py replies)
ALIASES = {
    "auld_lang_syne": ["auld lang syne", "old lang syne", "auld lang", "old lang", "lang syne", "should old acquaintance", "should auld acquaintance", "new year song", "purano shei", "purano sei"],
    "fur_elise": ["fur elise", "fur elisa", "fuer elise", "elise", "for elise", "for elisa"],
    "ode_to_joy": ["ode to joy", "ode of joy", "ode an die freude", "9th symphony", "ninth symphony", "symphony no 9", "symphony 9"],
    "fifth": ["5th symphony", "fifth symphony", "symphony no 5", "symphony 5", "beethoven 5"],
    "mountain_king": ["mountain king", "hall of the mountain", "peer gynt", "in the hall"],
    "turkish_march": ["turkish march", "rondo alla turca", "alla turca", "turkish rondo"],
    "nachtmusik": ["kleine nachtmusik", "nachtmusik", "little night music", "serenade no 13", "eine kleine"],
    "lullaby": ["brahms lullaby", "lullaby", "wiegenlied", "cradle song", "lullaby and goodnight"],
    "twinkle": ["twinkle", "little star", "abc song", "alphabet song", "baa baa", "ah vous dirai"],
}
MODES = ("list", "guess", "long", "age")
# mode=age (01-01): the 5-song list, newest first, each with its age; "how old is your music taste?" (the year the
# piece was written or first played). Idea from the week's biggest marble Shorts (a "music age" quiz, 9.6M / 27k comments).
YEAR = {"mountain_king": 1875, "lullaby": 1868, "ode_to_joy": 1824, "fur_elise": 1810, "fifth": 1808, "nachtmusik": 1787,
        "turkish_march": 1783, "twinkle": 1761}
NOW = 2027
TITLES_AGE = ["How old is your music taste? 🎵 {a} or {b} years?"]
WALLS = [  # wall colour, tile grid, exposure, key light, fill. Dark since 12-30: the struck bars' glow shows
    ("#2b2f3c", False, 1.0, 1.9, 0.15),     # graphite
    ("#25305c", False, 1.0, 1.9, 0.15),     # midnight blue
    ("#17474a", True, 1.0, 1.8, 0.15),      # dark teal tiles
    ("#41264f", False, 1.0, 1.9, 0.15),     # plum
]
MARBLES = [("#f4f6ff", "#2a62ff", "#18c37e"), ("#fff4ec", "#ff3b3b", "#ffb21e"), ("#f3fbff", "#7b2cff", "#22d3ee")]
TITLES = [
    "5 melodies everyone knows 🎵 can you name them all?",
    "Name all 5 songs 🎵 every bounce is one note",
    "Marble music: 5 famous melodies 🎵 how many do you know?",
]

TITLES_GUESS = [
    "Can you name this song? 🎵 every bounce is one note",
    "Name this song in the comments 🎵",
    "Everyone knows this song 🎵 but can you name it?",
]
TITLES_LONG = [
    "{name} on one marble 🎵 every bounce is one note",
    "{name}, but it's a marble 🎵",
]


def _hex(rgb):
    return "#%02x%02x%02x" % tuple(int(max(0, min(1, c)) * 255) for c in rgb)


def _hsv(h, s, v):
    import colorsys
    return colorsys.hsv_to_rgb(h % 1, s, v)


def _choreo(gaps, starts, seed):
    """One shape per phrase (owner, 12-30: left-right-left-right on every note was monotonous).
    Per note: (shape, place in the shape, id of the shape). Shapes: `row` = level bars side by side, `stairs` =
    even steps one way, `zig` = a zigzag that widens, `leap` = one wide arc across the board on a long note."""
    rng = random.Random(seed * 13 + 1)
    out, last, sid = [], None, -1
    i, N = 0, len(gaps)
    while i < N:
        sid += 1
        if gaps[i] > 0.5:
            out.append(("leap", 0, sid))
            i += 1
            continue
        stop = i + 1                                 # a shape ends at a long note, a new song or its own length
        while stop < N and gaps[stop] <= 0.5 and stop not in starts:
            stop += 1
        kind = rng.choice([q for q in ("row", "stairs", "stairs", "zig") if q != last])
        m = min(stop - i, rng.randint(*{"row": (3, 5), "stairs": (4, 7), "zig": (3, 4)}[kind]))
        out += [(kind, j, sid) for j in range(m)]
        last = kind
        i += m
    return out


def _plan_path(notes_t, seed, vx, k, budget=600, moves=None):
    """notes_t: note times (s). Returns bounce points, outgoing velocities, normals, start velocity and
    the number of notes that could not be placed cleanly.

    Every bounce must be physically possible: the marble leaves the tube on the side it came from
    (outgoing velocity . normal > 0, normal = change in velocity) and the tube faces up. Long notes: a real
    upward arc. Short notes: the marble zigzags or steps down. Each bounce must also keep clear of its own
    tube (a grazing hit curves back into it) and of the tubes and path already placed; when no bounce at a
    note is clear, the search goes back and changes earlier bounces (up to `budget` steps back).
    """
    rng = random.Random(seed)
    d0 = rng.choice([-1, 1])
    p0 = np.array([rng.uniform(-1.0, 1.0), 0.0])
    v0 = np.array([d0 * vx * 0.5, 0.0])
    N = len(notes_t)
    grav = np.array([0, -0.5 * G])

    def arc(p, v, s):
        return p[None] + v[None] * s[:, None] + grav[None] * s[:, None] ** 2

    # per placed note: (p, v_out, n, d, tube centre, tangent, arc into this note)
    st = []
    cand_lists = [None] * N
    ptr = [0] * N
    invalid = 0
    i = 0
    while i < N:
        if st:
            p_prev, v_prev, _, d, *_ = st[-1]
            tp = notes_t[i - 1]
        else:
            p_prev, v_prev, d, tp = None, v0, d0, 0.0
        t = notes_t[i]
        dt = t - tp
        if p_prev is None:

            p = p0 + v0 * t + np.array([0, -0.5 * G * t * t])
        else:
            p = p_prev + v_prev * dt + np.array([0, -0.5 * G * dt * dt])
        v_in = v_prev + np.array([0, -G * dt])
        nxt = notes_t[i + 1] - t if i + 1 < N else 0.7

        if cand_lists[i] is None:
            def out(dd, drop, f=1.0):
                room = XLIM - 0.6 - dd * p[0]
                sx = max(0.5, min(vx * f, max(0.0, room) / nxt))
                return np.array([dd * sx, (-drop + 0.5 * G * nxt * nxt) / nxt])

            def ok(vo, graze=0.3):
                n = vo - v_in
                nn = np.linalg.norm(n) + 1e-9
                # leaves on the side it came from, and the tube faces up (sits on its mounts the right way)
                if not (vo @ n / (np.linalg.norm(vo) * nn) > graze and n[1] / nn > 0.15):
                    return False
                n = n / nn
                tg = np.array([-n[1], n[0]])
                # the arcs into and out of this note must not dip back into this tube
                for vv, ss in ((v_in, -np.arange(0.004, dt if st else 0.0, 1 / 400)), (vo, np.arange(0.004, nxt, 1 / 400))):
                    if not len(ss):
                        continue
                    rel = arc(np.zeros(2), vv, ss) + n * (R + RT)
                    if np.any((np.abs(rel @ n) < R + RT - 0.004) & (np.abs(rel @ tg) < 0.28 + R + 0.04)):
                        return False
                return True

            def clear(vo):
                """The new tube and the arc after it keep clear of the tubes and path already placed."""
                n = vo - v_in
                n = n / (np.linalg.norm(n) + 1e-9)
                c = p - n * (R + RT)
                tg = np.array([-n[1], n[0]])
                a1, a2 = c - tg * 0.32, c + tg * 0.32
                after = arc(p, vo, np.arange(0.004, nxt, 1 / 200))
                for (_, _, _, _, c2, tg2, _) in st[-8:]:
                    b1, b2 = c2 - tg2 * 0.32, c2 + tg2 * 0.32
                    if min(_seg_pt(a1, a2, b1), _seg_pt(a1, a2, b2), _seg_pt(b1, b2, a1), _seg_pt(b1, b2, a2)) < 2 * RT + 0.08:
                        return False
                    rel = after - c2
                    ax = np.clip(rel @ tg2, -0.32, 0.32)
                    if np.any(np.linalg.norm(rel - ax[:, None] * tg2, axis=1) < R + RT + 0.05):
                        return False
                past = [x[6] for x in st[-12:-1] if x[6] is not None]   # the path before the previous note
                if past:
                    rel = np.concatenate(past) - c
                    ax = np.clip(rel @ tg, -0.32, 0.32)
                    if np.any(np.linalg.norm(rel - ax[:, None] * tg, axis=1) < R + RT + 0.05):
                        return False
                return True

            drop = k * nxt
            cands = [(d, drop, 1.0), (-d, drop, 1.0)]                       # keep going, or zigzag back
            cands += [(dd, drop * fd, fx) for fd in (1.0, 0.6, 0.3, 0.0, -0.3) for fx in (0.7, 1.3) for dd in (d, -d)]
            cands += [(dd, drop * fd, 1.0) for fd in (0.6, 0.3, 0.0, -0.3) for dd in (d, -d)]
            good = []
            wish = []
            if moves:
                kind, j, _ = moves[i]
                away = -1 if p[0] > 0 else 1                       # the side with more room
                run = away if j == 0 else d                        # a new shape starts towards the open side
                if kind == "row":
                    wish = [(run, st_, dr) for dr in (0.0, 0.12, 0.25) for st_ in (0.98, 1.1)]
                elif kind == "stairs":
                    wish = [(run, st_, dr) for dr in (0.5, 0.65, 0.4, 0.85) for st_ in (0.72, 0.85, 0.6, 1.0)]
                elif kind == "zig":
                    wide = 0.9 + 0.35 * j
                    wish = [(-d, wide * q, dr) for dr in (0.7, 0.95, 0.5) for q in (1.0, 0.8, 1.2)]
                else:
                    wish = [(away, abs(p[0]) + q, dr) for dr in (0.5, 0.8, 1.2) for q in (1.5, 1.1, 0.7)]
                if kind != "zig":                                  # out of room: turn round on a lower level
                    wish += [(-run, st_, dr) for dr in (0.9, 1.15) for st_ in (0.8, 1.0, 1.2)]
            for dd, stp, dr in wish:
                vo = np.array([dd * stp / nxt, (-dr + 0.5 * G * nxt * nxt) / nxt])
                if ok(vo, 0.12) and abs(p[0] + dd * stp) < XLIM - 0.4:
                    good.append((dd, vo, clear(vo)))
            for dd, dr, fx in cands:
                vo = out(dd, dr, fx)
                if ok(vo) and abs(p[0] + vo[0] * nxt) < XLIM - 0.4:
                    good.append((dd, vo, clear(vo)))
            clean = [(dd, vo) for dd, vo, c in good if c]
            cand_lists[i] = (clean, [(dd, vo) for dd, vo, c in good], out(*cands[-1]))
            ptr[i] = 0
        clean, anyok, fallback = cand_lists[i]
        if ptr[i] < len(clean):
            dd, vo = clean[ptr[i]]
        elif budget > 0 and i > 0:                     # nothing clear here: change an earlier bounce
            budget -= 1
            cand_lists[i] = None
            st.pop()
            i -= 1
            ptr[i] += 1
            continue
        else:                                          # out of search: take the best there is
            invalid += 1
            dd, vo = anyok[0] if anyok else (d, fallback)
            clean.append((dd, vo))
        n = vo - v_in
        n /= np.linalg.norm(n) + 1e-9
        a_in = arc(p, v_in, np.arange(-dt, 0, 1 / 200)) if st else None
        st.append((p.copy(), vo, n, dd, p - n * (R + RT), np.array([-n[1], n[0]]), a_in))
        i += 1
    pts = np.array([x[0] for x in st])
    vout = np.array([x[1] for x in st])
    nrm = np.array([x[2] for x in st])
    return pts, vout, nrm, v0, invalid


def _seg_pt(a, b, p):
    ab = b - a
    t = np.clip((p - a) @ ab / (ab @ ab + 1e-9), 0, 1)
    return float(np.linalg.norm(a + t * ab - p))


def _pos(times, pts, vout, v0, t):
    if t < times[0]:
        T = times[0]
        p0 = pts[0] - v0 * T - np.array([0, -0.5 * G * T * T])
        return p0 + v0 * t + np.array([0, -0.5 * G * t * t])
    i = int(np.searchsorted(times, t, side="right") - 1)
    dt = t - times[i]
    return pts[i] + vout[i] * dt + np.array([0, -0.5 * G * dt * dt])


def _clearance(times, pts, vout, v0, nrm, lens, rt):
    c = pts - nrm * (R + rt)
    tang = np.stack([-nrm[:, 1], nrm[:, 0]], 1)
    worst = 1e9
    for t in np.arange(times[0], times[-1], 1 / 120):
        b = _pos(times, pts, vout, v0, t)
        i = int(np.searchsorted(times, t, side="right") - 1)
        for j in range(max(0, i - 6), min(len(pts), i + 7)):
            if j in (i, i + 1):
                continue
            rel = b - c[j]
            along = np.clip(rel @ tang[j], -lens[j] / 2, lens[j] / 2)
            worst = min(worst, float(np.linalg.norm(rel - along * tang[j])) - rt - R)
    return worst


def _verify(times, pts, vout, v0, nrm, lens, rt, step=1 / 1000):
    """Exact check of the final plan: the deepest the marble ever cuts into any tube (m, >0 = through it),
    and which note's tube. The strike itself is a touch (0), so only real cuts count."""
    c = pts - nrm * (R + rt)
    tang = np.stack([-nrm[:, 1], nrm[:, 0]], 1)
    worst, at = 0.0, -1
    for t in np.arange(0, times[-1] + 0.6, step):
        b = _pos(times, pts, vout, v0, t)
        rel = b - c
        ax = np.clip(np.einsum("ij,ij->i", rel, tang), -lens / 2, lens / 2)
        d = np.linalg.norm(rel - ax[:, None] * tang, axis=1) - R - rt
        j = int(np.argmin(d))
        if -d[j] > worst:
            worst, at = float(-d[j]), j
    return worst, at


BPY = os.environ.get("BPY", "/home/user/bvenv/bin/python")   # Python 3.11 venv with the `bpy` wheel


def make(out, seed=1, **opts):
    rng = random.Random(seed * 7349 + 5)
    mode = opts.get("mode", "list")
    assert mode in MODES, f"mode must be one of {MODES}"
    one = mode in ("guess", "long")                          # guess / long: one long song
    n_songs = 1 if one else int(opts.get("songs", 5))
    pool = list(LONG) if one else [k for k in SONGS if k not in ONE_ONLY]
    rng.shuffle(pool)
    if opts.get("pick"):
        pool = opts["pick"].split(",")
    attempt = int(opts.get("_attempt", 0))
    if attempt:                                   # a retry: same songs, another order
        r2 = random.Random(seed * 31 + attempt)
        head = pool[:n_songs]
        r2.shuffle(head)
        pool = head + pool[n_songs:]
    picks = pool[:n_songs]
    if mode == "age":                             # newest first, so the age climbs
        picks.sort(key=lambda k: -YEAR[k])
    lead, gap = 0.4, 0.55                         # first note after a short drop: instruments on screen from frame 1
    notes, times, song_of, ends = [], [], [], []
    t = lead
    for si, key in enumerate(picks):
        unit, mel = LONG[key] if one else SONGS[key][2:]
        for j, (m, u) in enumerate(mel):
            notes.append(m); times.append(t); song_of.append(si)
            t += u * unit + (gap if j == len(mel) - 1 else 0)
        ends.append(t - gap + 0.15)
    times = np.array(times)
    end = times[-1] + 0.6
    dur = end + 2.2                               # end card ~1.5 s; a longer empty tail loses viewers (12-30)

    # tubes: lower notes are longer (like real chimes); each song gets its own colour family
    lo, hi = min(notes), max(notes)
    lens = np.array([0.92 - 0.24 * (m - lo) / max(1, hi - lo) for m in notes])
    rt = RT
    hue0 = rng.random()
    cols = []
    for m, si in zip(notes, song_of):
        h = hue0 + si * 0.21 + 0.08 * (m - lo) / max(1, hi - lo)
        if one:                                   # one song: the colour drifts along the board instead
            h = hue0 + 0.55 * len(cols) / len(notes) + 0.06 * (m - lo) / max(1, hi - lo)
        cols.append(_hex(_hsv(h, 0.78, 1.0)))

    def fit(sub, vx, k):
        """Plan the path, then shorten tubes the marble would pass through; (bad tubes, total cut, ...)."""
        moves = _choreo(np.diff(np.append(times, times[-1] + 0.7)), starts, sub)
        pts, vout, nrm, v0, invalid = _plan_path(times, sub, vx, k, moves=moves)
        sg = np.sign(np.diff(pts[:, 0]))
        turn = float(np.mean(sg[1:] != sg[:-1]))
        if invalid or turn > 0.68:                      # not clean, or left-right on nearly every note again
            return 100 + invalid, turn, sub, vx, k, lens0, (pts, vout, nrm, v0)
        ln = lens0.copy()
        centres = pts - nrm * (R + rt)
        tang = np.stack([-nrm[:, 1], nrm[:, 0]], 1)
        samp_t = np.arange(0, times[-1] + 0.6, 1 / 1000)       # fine: at ~15 m/s, 1/240 s skips 6 cm
        samp = np.array([_pos(times, pts, vout, v0, tt) for tt in samp_t])
        bad, cut = invalid, 0.0
        bad += int(np.sum(nrm[:, 1] < 0.05))                # never strike a tube from below (it would hang upside down)
        for j in range(len(pts)):
            lo_t = times[j - 1] if j > 0 else 0
            hi_t = times[j + 1] if j + 1 < len(times) else 1e9
            far = (samp_t < lo_t) | (samp_t > hi_t)
            rel = samp - centres[j]
            ax = rel @ tang[j]
            off = np.linalg.norm(rel - ax[:, None] * tang[j], axis=1)
            # away from its own notes: keep a margin; on the arcs into and out of its own note: the marble
            # may touch the tube only at the strike itself, never cut into it (owner's check, 12-28)
            hit = (far & (off < R + rt + 0.04)) | (~far & (off < R + rt - 0.004) & (np.abs(samp_t - times[j]) > 0.003))
            if hit.any():
                # the tube must end before the marble reaches it: the marble centre has to stay R + rt (+ margin)
                # from the tube's end cap too, not only from its side (12-28: end caps were clipped)
                marg = np.where(far[hit], 0.04, -0.004)
                reach = np.sqrt(np.maximum(0.0, (R + rt + marg) ** 2 - off[hit] ** 2))
                L = 2 * float(np.min(np.abs(ax[hit]) - reach))
                if L < ln[j]:
                    cut += ln[j] - max(L, 0)
                    ln[j] = L
                    if L < 0.55:
                        bad += 1
        # tubes must not overlap each other either
        for j in range(len(pts)):
            for i2 in range(max(0, j - 5), j):
                for _ in range(30):
                    a1, a2 = centres[j] - tang[j] * ln[j] / 2, centres[j] + tang[j] * ln[j] / 2
                    b1, b2 = centres[i2] - tang[i2] * ln[i2] / 2, centres[i2] + tang[i2] * ln[i2] / 2
                    dmin = min(_seg_pt(a1, a2, b1), _seg_pt(a1, a2, b2), _seg_pt(b1, b2, a1), _seg_pt(b1, b2, a2),
                               _seg_pt(a1, a2, centres[i2]), _seg_pt(b1, b2, centres[j]))
                    if dmin >= 2 * rt + 0.06 or (ln[j] <= 0.5 and ln[i2] <= 0.5):
                        break
                    big = j if ln[j] >= ln[i2] else i2
                    ln[big] -= 0.05
                    cut += 0.05
                if dmin < 2 * rt + 0.06:
                    bad += 1
        return bad, (turn if not bad else cut), sub, vx, k, ln, (pts, vout, nrm, v0)

    lens0 = lens.copy()
    starts = {i for i in range(1, len(song_of)) if song_of[i] != song_of[i - 1]}
    best, clean = None, 0
    for j in range(120):
        vx = 2.6 + 0.4 * (j % 4) + rng.uniform(-0.1, 0.1)     # a narrow, dense column that fits the view
        k = 3.4 + 0.8 * ((j // 4) % 4) + rng.uniform(-0.1, 0.1)
        r = fit(seed * 100 + j + (1000 * attempt if one else 0), vx, k)   # one song: a retry tries other paths
        if best is None or r[:2] < best[:2]:
            best = r
        clean += r[0] == 0
        if clean >= 2:                              # the more varied of two clean plans
            break
    bad, cut, sub, vx, k, lens, (pts, vout, nrm, v0) = best
    if not bad:
        depth, at = _verify(times, pts, vout, v0, nrm, lens, rt)
        if depth > 0.01:                          # cuts more than 1 cm into a tube: not clean
            bad = 1
            print(f"marble_music: seed {seed} attempt {attempt}: marble cuts {depth:.3f} m into tube {at}")
    if os.environ.get("MM_DEBUG"):
        print("attempt", attempt, "bad", bad, "cut", round(float(cut), 2))
    if bad and attempt < 6:                       # a tube would still be in the marble's way: reorder the songs
        return make(out, seed, **{**opts, "_attempt": attempt + 1})
    if bad:
        raise SystemExit(f"marble_music: no clean path for seed {seed}; try another seed")
    moves = _choreo(np.diff(np.append(times, times[-1] + 0.7)), starts, sub)
    sgn = np.sign(np.diff(pts[:, 0]))
    turns = round(float(np.mean(sgn[1:] != sgn[:-1])), 2)      # 1.0 = left-right-left-right on every note
    if opts.get("dry"):                           # plan only: for checks
        depth, at = _verify(times, pts, vout, v0, nrm, lens, rt)
        return {"length_s": 0, "title": "", "params": {"attempt": attempt, "cut_in": round(depth, 4), "at": at,
                "min_ny": round(float(nrm[:, 1].min()), 3), "notes": len(times), "turns": turns, "bars": [[float(x) for x in (*c_, a_, l_)] for c_, a_, l_ in zip(pts - nrm * (R + rt), np.arctan2(-nrm[:, 0], nrm[:, 1]), lens)], "shortened": round(float(np.sum(lens0 - lens)), 2)}}
    shortened = round(float(np.sum(lens0 - lens)), 2)
    clear = -float(bad)
    centres = pts - nrm * (R + rt)
    angles = np.arctan2(-nrm[:, 0], nrm[:, 1])          # tube axis along the tangent

    # frames: marble position, roll, smoothed camera (goes back up only for a hop out of view)
    nfr = int(dur * FPS)
    frames, roll, prev = [], 0.0, None
    cy = cx = None
    for fi in range(nfr):
        tt = min(fi / FPS, end)
        p = _pos(times, pts, vout, v0, tt)
        if prev is not None:
            roll -= (p[0] - prev[0]) / R
        prev = p
        cy = p[1] if cy is None else min(cy, cy + (p[1] - cy) * 0.14)
        cy = max(cy, p[1] - 1.3)                  # a high hop between songs: rise with it, the marble never leaves the view
        cx = p[0] * 0.6 if cx is None else cx + (p[0] * 0.6 - cx) * 0.12   # the column fits the view: follow x gently
        frames.append([round(fi / FPS, 4), round(float(p[0]), 4), round(float(p[1]), 4), round(roll, 4),
                       round(float(cx), 4), round(float(cy), 4)])
    wall = WALLS[seed % len(WALLS)]
    scale = float(opts.get("scale", 1.0))          # <1 for quick previews
    plan = {
        "width": int(W * scale) // 2 * 2, "height": int(H * scale) // 2 * 2,
        "wall": wall[0], "tiles": wall[1], "exposure": wall[2], "key": wall[3], "fill": wall[4],
        "marble": list(MARBLES[seed % len(MARBLES)]), "r": R, "mz": MZ,
        "fov": 40, "cam": [1.0, 2.6, 9.6], "look": -1.0, "env": 0.45,
        "bloom": [0.45, 0.45, 0.9], "idle": 0.0, "lit": 0.9, "flash": 3.2,
        "bars": [{"x": float(c[0]), "y": float(c[1]), "z": MZ, "angle": float(a), "len": float(l), "r": rt,
                  "color": col, "t": float(tm), "kind": mv[2]} for c, a, l, col, tm, mv in zip(centres, angles, lens, cols, times, moves)],
        "frames": frames,
    }
    work = os.path.abspath(out[:-4] + "_frames")
    shutil.rmtree(work, ignore_errors=True)
    os.makedirs(work)
    with open(work + ".json", "w") as f:
        json.dump(plan, f)
    last = opts.get("only")                                 # e.g. only=0,90: render a slice for checks
    if opts.get("engine", "blender") == "blender" and os.path.exists(BPY):
        # real Blender (Cycles path tracing): soft area shadows, real glass; see marble/blender_render.py
        plan["blender_scale"] = float(opts.get("bscale", 0.5)) * scale
        plan["samples"] = int(opts.get("samples", 8))      # 8 looks the same as 16 after denoising (12-30), half the time
        with open(work + ".json", "w") as f:
            json.dump(plan, f)
        span = [0, len(frames) - 1] if not last else [int(v) for v in str(last).split(",")]
        procs = int(opts.get("procs", 2))                   # Cycles uses all cores; 2 processes overlap set-up
        cuts = [span[0] + (span[1] - span[0] + 1) * k // procs for k in range(procs + 1)]
        ps = [subprocess.Popen([BPY, os.path.join(STAGE, "blender_render.py"), work + ".json", work,
                                str(cuts[k]), str(cuts[k + 1] - 1)], cwd=STAGE, stdout=subprocess.DEVNULL)
              for k in range(procs) if cuts[k + 1] > cuts[k]]
        for p in ps:
            if p.wait():
                raise RuntimeError("blender render failed")
    else:
        args = ["node", os.path.join(STAGE, "render.js"), work + ".json", work]
        if last:
            args += str(last).split(",")
        subprocess.run(args, check=True, cwd=STAGE)
    if last:                                                # a check render: frames only
        return {"length_s": 0, "params": {"frames_dir": work, "clearance": round(clear, 3), "shortened": shortened}, "title": ""}

    # sound: a glassy chime per note (struck tube), a soft low octave for body, one chord at the end
    mix = sound.Mix(dur + 0.5)
    for tt, m in zip(times, notes):
        f = 440 * 2 ** ((m - 69) / 12)
        mix.add(tt, sound.tone(f, 1.4, 0.3, decay=3.2, harmonics=(1, 0.55, 0.22, 0.12, 0.05)))
        mix.add(tt, sound.bell(f * 2, 0.9, 0.06))
        mix.add(tt, sound.tone(f / 2, 0.9, 0.08, decay=4, harmonics=(1, 0.2)))
    for j, iv in enumerate((-12, -5, 0, 4, 7)):
        mix.add(end + 0.05 + j * 0.03, sound.tone(440 * 2 ** ((notes[-1] + iv - 69) / 12), 2.6, 0.1, decay=2,
                                                  harmonics=(1, 0.3, 0.1)))
    mix.buf = sound.reverb(mix.buf, 2.0, 0.3)
    wav = out[:-4] + ".wav"
    mix.write(wav)

    names = [SONGS[s][0] for s in picks]
    ages = [NOW - YEAR[s] for s in picks] if mode == "age" else []
    v = Video(out, wav, FPS)
    ctx = v.ctx
    files = sorted(os.listdir(work))
    for fi in range(nfr):
        t = fi / FPS
        fn = os.path.join(work, files[min(fi, len(files) - 1)])
        im = Image.open(fn).convert("RGB")
        if im.size != (W, H):
            im = im.resize((W, H), Image.LANCZOS)
        a = np.asarray(im)
        buf = np.empty((H, W, 4), np.uint8)
        buf[..., 0], buf[..., 1], buf[..., 2], buf[..., 3] = a[..., 2], a[..., 1], a[..., 0], 255
        surf = cairo.ImageSurface.create_for_data(memoryview(buf), cairo.FORMAT_RGB24, W, H)
        ctx.set_source_surface(surf); ctx.paint()
        if t >= end:                                   # the end: the whole scene dims softly
            ctx.set_source_rgba(0, 0, 0, min(0.55, ease((t - end) / 0.5) * 0.55))
            ctx.paint()
        # a soft dark band behind the caption so it reads on any wall
        g = cairo.LinearGradient(0, 120, 0, 700)
        g.add_color_stop_rgba(0, 0, 0, 0, 0.55); g.add_color_stop_rgba(1, 0, 0, 0, 0)
        ctx.set_source(g); ctx.rectangle(0, 0, W, 700); ctx.fill()
        if mode == "guess":                            # the song is never named on screen: it's the comment question
            L.caption(ctx, [("Name ", L.GOLD), ("this song", L.WHITE)], y=245, size=72)
            text(ctx, "Comment your answer, we reply to every one", W / 2, 310, 40, font=L.FONT,
                 col=(0.92, 0.92, 0.96), bold=False, max_w=940)
        elif mode == "long":
            L.caption(ctx, [(names[0], L.GOLD)], y=245, size=70)
            text(ctx, "on one marble, every bounce is one note", W / 2, 310, 40, font=L.FONT,
                 col=(0.92, 0.92, 0.96), bold=False, max_w=940)
        elif mode == "age":
            L.caption(ctx, [("How old is your ", L.WHITE), ("music taste?", L.GOLD)], y=245, size=66)
            text(ctx, "It's as old as the oldest song you know", W / 2, 305, 42, font=L.FONT, col=(0.92, 0.92, 0.96), bold=False)
        else:
            L.caption(ctx, [(f"{n_songs} melodies ", L.GOLD), ("everyone knows", L.WHITE)], y=245, size=66)
            text(ctx, "Can you name them all?", W / 2, 305, 44, font=L.FONT, col=(0.92, 0.92, 0.96), bold=False)
        for si in range(0 if one else n_songs):
            y = 385 + si * 54
            text(ctx, f"{si + 1}:", 120, y, 42, font=L.FONT, col=L.WHITE, align="left")
            if t >= ends[si]:
                kr = min(1.0, (t - ends[si]) / 0.25)
                col = tuple(c1 + (c2 - c1) * min(1.0, (t - ends[si]) / 0.8) for c1, c2 in zip(L.GOLD, L.WHITE))
                text(ctx, names[si] + (f"  ·  {ages[si]} years" if ages else ""), 175, y, 42 * (0.8 + 0.2 * kr), font=L.FONT, col=col, align="left", max_w=800)
            elif si == sum(1 for e in ends if t >= e) and t >= times[0]:
                text(ctx, "?", 175, y, 42, font=L.FONT, col=L.GOLD, align="left")
        if t >= end:
            ts = t - end
            q, sub_q = {"guess": ("What song was it?", "comment it, we'll tell you if you're right"),
                        "long": ("Which song should it play next?", "comment a classical piece"),
                        "age": ("So how old is your taste?", f"comment your years: {ages[0]} to {ages[-1]}" if ages else "")}.get(
                mode, ("How many did you get?", f"comment 0 to {n_songs}"))
            kk = pop_scale(ts - 0.2, 0.35)
            if kk > 0.05:
                text(ctx, q, W / 2, 1020, 76 * kk, font=L.FONT, col=L.GOLD, outline=7, outline_col=(0, 0, 0), max_w=980)
            k2 = pop_scale(ts - 0.7, 0.35)
            if k2 > 0.05:
                text(ctx, sub_q, W / 2, 1110, 50 * k2, font=L.FONT, col=L.WHITE, max_w=980)
        v.emit()
    v.close()
    if not opts.get("keep"):
        shutil.rmtree(work, ignore_errors=True)
        os.remove(work + ".json")
    return {
        "length_s": round(dur, 2),
        "params": {"mode": mode, "attempt": attempt, "songs": picks, "sub": sub, "vx": round(vx, 2), "drop": round(k, 2), "turns": turns, "clearance": round(clear, 2), "shortened": shortened,
                   "wall": wall[0]},
        "title": rng.choice(TITLES_GUESS if mode == "guess" else
                            [t.format(name=names[0]) for t in TITLES_LONG] if mode == "long" else
                            [t.format(a=ages[0], b=ages[-1]) for t in TITLES_AGE] if mode == "age" else TITLES),
        # guess: the description must not give the answer away (the replies do, run.py replies)
        "description_extra": ("Every bounce plays one note of a famous public-domain melody, played by our "
                              "own synth. Can you name it? Comment your answer, we reply to every one." if mode == "guess" else
                              "Every bounce plays one note. All melodies are public domain (" +
                              ", ".join(f"{SONGS[s][0]} by {SONGS[s][1]}" for s in picks) + "), played by our own synth."),
        "tags": ["marble music", "satisfying", "guess the song", "music", "3d animation", "asmr", "classical music"],
        "hashtags": "#shorts #marblemusic #satisfying #guessthesong",
    }
