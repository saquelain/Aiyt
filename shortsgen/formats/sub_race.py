"""Subscriber race (12-30, the owner's idea; rebuilt the same day on the owner's feedback).

v1 was "very boring": a plain track, a whoosh, flat physics where nobody overtook. The owner then asked for the
race to use everything from their own marble game "Fall in Tune" (claude.ai artifact PUVnZ8BbSTGwyB4x44DjM6):
"use the ball, marble, instrument, physics all from that". So:
- Look: the game's own stage (js/stage.js, unchanged): its instruments from assets/pieces.glb (glass tube,
  xylophone bar, bell plate, drum pad, tongue drum, crystal bar), each sized and coloured by its note, its glass
  marble, its walls, wooden rails, light and strike glow. Rendered in headless Chromium by
  `shortsgen/race3d/capture.js` + `race.js`. Every racer is one of the game's marbles with its ribbons tinted in
  the racer's colour and their profile picture inside.
- Physics: the game's js/sim.js rules, ported exactly: gravity 14, marble radius 0.14, pieces are capsules of
  half thickness THICK * length, a bounce leaves at 0.8 of the speed into the piece but never under 0.35 (so the
  marble always hops), 98.5% of the sliding speed is kept, the rails give back 72%, steps of 1/240 s. Added for a
  race: marbles bounce off each other (equal masses, 0.9), and a narrower board (the game's is 9.2 m wide).
- Sound: the game's six instrument voices (js/sound.js, ported in `sound.instrument`): every hit rings its piece
  at its note (pentatonic, so the race sounds like a wind chime). The start is a 3-2-1 on a bell and a rising
  arpeggio as the gate drops; each podium place rings a bell; a chord at the end.
- Courses are searched for overtaking: lead changes, no link between start spot and result, several racers on
  screen, and no marble ever stuck (narrow gaps only where no marble can lodge: see `_course`).

The game's files are not committed (this repo is public): `ensure_game()` says how to fetch them into
out/fallintune/ from the owner's artifact with the claude-artifacts read_file tool.
Racers: every subscriber the API can list plus everyone who commented JOIN (`shortsgen/subs.py`).
Look of the overlay: `_look.py` (one caption line with the drama, podium row under it, nothing over the race).
"""
import collections
import colorsys
import json
import math
import os
import random
import re
import shutil
import subprocess
import unicodedata

import cairo
import numpy as np
from PIL import Image, ImageDraw

from .. import sound, subs
from . import _look as L
from ..canvas import Video, W, H, text, pop_scale, ease, pil_to_surface

FPS, SUB = 30, 8                               # 8 steps of 1/240 s per frame, as in sim.js
# The game's physics, played at 0.6x (12-30, the owner: "why is it very much fast paced?"). The board is 3.2x narrower
# than the game's and the camera 3x closer, but gravity is the game's, so on screen everything ran ~1.8x faster than
# in the game (fall time grows with the square root of the distance: sqrt(1.45 / 4.6) = 0.56). All times below
# (hits, finishes, frames) are video time; the physics advances SLOW seconds per video second.
SLOW = 0.6
# Fall in Tune, js/sim.js
G, R, E, SLIP, RAIL, MIN_UP, SOUND_V, THICK = 14.0, 0.14, 0.8, 0.985, 0.72, 0.35, 0.9, 0.12
WIDE = 1.45                                    # half the width between the rails (the game's is 4.6)
KINDS = ("glass", "xylo", "bell", "drum", "tongue", "crystal")
PENTA = (60, 62, 64, 67, 69, 72, 74, 76, 79, 81, 84)
WALL_NAMES = ("plaster", "tiles", "slate", "stone")
PAD = (430, 0, 400, 0)                         # top, right, bottom, left: the race fills y 430..1520
ROOM_Y0, ROOM_Y1 = PAD[0], H - PAD[2]
HOLE = 2 * R + 2 * THICK * 0.735 + 0.05        # a gap any marble falls through
# Moving obstacles (12-30, the owner: "like a spinning wheel ... detailed like these blender models"): modelled in
# Blender by shortsgen/marble/assets/make_obstacles.py in the style of the owner's kit, loaded by race3d/race.js from
# obstacles.glb. Sizes here are the models' (metres). Each part is a capsule from u0 to u1 along the obstacle's arm
# at angle theta(t) + off around its pivot, h half thick. They move on a schedule (kinematic); a marble bounces off
# with the game's rule taken relative to the moving surface, so paddles carry and fling marbles.
OBST = {
    "wheel": dict(parts=[(0.10, 0.495, 0.055, k * math.tau / 6) for k in range(6)] + [(0, 0, 0.11, 0)], reach=0.56,
                  inst="xylo"),
    "spinner": dict(parts=[(-0.58, 0.58, 0.06, 0), (0, 0, 0.11, 0)], reach=0.65, inst="glass"),
    "bumper": dict(parts=[(0, 0, 0.168, 0)], reach=0.17, inst="bell"),
    "pendulum": dict(parts=[(0.05, 0.47, 0.035, -math.pi / 2), (0.62, 0.62, 0.15, -math.pi / 2), (0, 0, 0.07, 0)],
                     reach=0.78, inst="tongue"),
}
# A bumper sends a marble off at least KICK, bounces with BUMP_E and pushes it BUMP_SIDE sideways (12-30: an added
# 3.2 m/s kick shot marbles ~2 m up into the row above, again and again: a pinball trap). Moving parts hop less.
KICK, BUMP_E, BUMP_SIDE, MIN_UP_MOVING = 2.2, 0.55, 1.2, 0.2
STRETCH, OBST_P = (2, 4), 1.0                 # instrument rows between obstacle blocks; how often a block comes                 # a bumper adds 3.2 m/s; moving parts hop marbles less than pieces
MEDAL = [(1.0, 0.8, 0.25), (0.8, 0.83, 0.88), (0.86, 0.55, 0.3)]
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
GAME = os.path.join(ROOT, "out", "fallintune")
CAPTURE = os.path.join(ROOT, "shortsgen", "race3d", "capture.js")
GAME_FILES = ["js/stage.js", "js/sim.js", "shared/3d/three.js", "shared/3d/studio.js", "shared/3d/vendor/three.min.js",
              "shared/3d/vendor/loaders/GLTFLoader.js", "shared/3d/vendor/utils/BufferGeometryUtils.js",
              "shared/3d/vendor/utils/SkeletonUtils.js", "shared/3d/vendor/meshopt_decoder.js", "assets/pieces.glb"] + \
             [f"assets/{w}{s}.webp" for w in WALL_NAMES for s in ("", "-n")]
TITLES = [
    "{n} subscribers race 🏁 are you in it? comment JOIN",
    "My subscribers raced down a wall of instruments 🎵🏁",
    "{n} subscribers, 1 winner 🏆 find yourself!",
]


def sizeOf(midi):
    """sim.js: low notes are long, high ones short, like real bars."""
    return 0.735 - 0.225 * min(1, max(0, (midi - 55) / 29))


def ensure_game():
    missing = [f for f in GAME_FILES if not os.path.exists(os.path.join(GAME, f))]
    if missing:
        raise SystemExit(
            "sub_race needs the owner's game files in out/fallintune/ (not committed, the repo is public). Fetch them "
            "with the claude-artifacts read_file tool, slug b5ffdf38-1a5e-4542-b651-e13e18676fa5, paths=" +
            json.dumps(GAME_FILES) + ", then copy the saved artifact-files/<slug>/ tree to out/fallintune/. Missing: "
            + ", ".join(missing))


def _clean(name):
    s = "".join(c for c in name if unicodedata.category(c)[0] in "LNZ" or c in "._-'&")
    s = re.sub(r"\s+", " ", s).strip(" ._-")
    return (s[:16] + "…") if len(s) > 17 else (s or "Subscriber")


def _edges(q):
    w = q["len"] * math.cos(q["a"]) / 2
    return q["x"] - w, q["x"] + w


def _obstacles(rng, y, kind):
    """One block of moving obstacles under y; returns them and the y below the block. Nothing else sits in the
    block, and every gap between a moving part and anything else stays wider than a marble (>= 0.32 m), so no
    marble can be pinched or lodged. s scales an obstacle across the wall (its depth stays)."""
    o, cols = [], None
    def add(**kw):
        kw.setdefault("midi", rng.choice(PENTA[2:9]))
        kw.setdefault("s", 1.0)
        o.append(kw)
    sp = lambda lo, hi: rng.choice((-1, 1)) * rng.uniform(lo, hi)
    # sizes (12-30, the owner: "make the obstacles bigger so more marbles hit them"); every x range below keeps
    # a gap of >= 0.33 m (a marble and a bit) between a moving part's reach and the rails or the other obstacle
    if kind == "wheel":                                          # 1.6 m across: more than half the board
        s_ = 1.45
        r = 0.56 * s_
        cy = y - 0.65 - r
        add(type="wheel", cx=rng.uniform(-0.3, 0.3), cy=cy, th0=rng.uniform(0, 1), om=sp(1.2, 1.9), s=s_)
        return o, cy - r - 0.65
    if kind == "wheels":                                         # two wheels turning opposite ways
        s_, om = 0.85, sp(1.5, 2.2)
        r = 0.56 * s_
        cy = y - 0.6 - r
        for side in (-1, 1):
            add(type="wheel", cx=side * 0.645, cy=cy + rng.uniform(-0.05, 0.05), th0=rng.uniform(0, 1), om=side * om, s=s_)
        return o, cy - r - 0.65
    if kind == "spinner":
        s_ = 1.4
        r = 0.65 * s_
        cy = y - 0.65 - r
        add(type="spinner", cx=rng.uniform(-0.2, 0.2), cy=cy, th0=rng.uniform(0, 3), om=sp(1.7, 2.4), s=s_)
        return o, cy - r - 0.65
    if kind == "spinners":                                       # two spinners, one below the other's side
        s_ = 0.85
        r = 0.65 * s_
        cy = y - 0.6 - r
        side = rng.choice((-1, 1))
        add(type="spinner", cx=side * 0.56, cy=cy, th0=rng.uniform(0, 3), om=sp(2.0, 2.8), s=s_)
        cy2 = cy - 1.15
        add(type="spinner", cx=-side * 0.56, cy=cy2, th0=rng.uniform(0, 3), om=sp(2.0, 2.8), s=s_)
        return o, cy2 - r - 0.65
    if kind == "pendulum":                                       # 0.84 m arm, 0.4 m bob
        s_ = 1.35
        cy = y - 0.6
        add(type="pendulum", cx=rng.uniform(-0.2, 0.2), cy=cy, A=rng.uniform(0.85, 1.0), w=math.tau / rng.uniform(1.55, 1.85),
            ph=rng.uniform(0, math.tau), s=s_)
        return o, cy - 0.78 * s_ - 0.65
    if kind == "pendulums":                                      # two swinging together (in step: always 0.94 m apart)
        s_ = 1.15
        cy, A, w, ph = y - 0.6, rng.uniform(0.6, 0.65), math.tau / rng.uniform(1.45, 1.7), rng.uniform(0, math.tau)
        for side in (-1, 1):
            add(type="pendulum", cx=side * 0.47, cy=cy, A=A, w=w, ph=ph, s=s_)
        return o, cy - 0.78 * s_ - 0.65
    # bumpers, like a pinball table: rows of 2, 1, 2. Every gap between bumpers or to a rail is >= 0.45 m: a gap
    # just wider than a marble (0.3 m) traps it, kicked from side to side (12-30, the bigger bumpers in rows of 3)
    s_ = 1.45
    yy = y - 0.55
    for xs in ((-0.62, 0.62), (0.0,), (-0.62, 0.62)):
        for x in xs:
            add(type="bumper", cx=x + rng.uniform(-0.04, 0.04), cy=yy - rng.uniform(-0.04, 0.04), s=s_)
        yy -= 0.7
    return o, yy + 0.7 - 0.17 * s_ - 0.55


def _course(rng, length=60.0):
    """Rows of the game's instruments down the wall; each stretch has one kind. Every gap is a hole a marble
    falls through, or narrow (marbles hop over it). Narrow gaps only where nothing can lodge: at a peak (the left
    piece rolls left, the right one rolls right), or a piece touching a rail with its high end there. (A V, a
    downhill end meeting an uphill end, or a slot by a rail all trap marbles: found on 12-30.)"""
    pieces, feats, y = [], [], -0.9
    deck = []
    while y > -length:
        kind = rng.choice(KINDS)
        for _ in range(rng.randint(*STRETCH)):
            row, x = [], -WIDE
            while True:
                midi = rng.choice(PENTA)
                ln = sizeOf(midi)
                a = rng.choice((-1, 1)) * rng.uniform(0.22, 0.5)   # a < 0: rolls right; a > 0: rolls left
                narrow = rng.random() < 0.6 and (not row or row[-1]["a"] > 0)
                if narrow:
                    a = -abs(a)
                    g = -0.01 if not row else rng.uniform(0.02, 0.07)
                else:
                    g = HOLE + rng.uniform(0, 0.9) * R
                w_ = ln * math.cos(a)
                if x + g + w_ > WIDE + 0.01:
                    break
                x += g
                row.append(dict(x=x + w_ / 2, y=y + rng.uniform(-0.06, 0.06), a=a, midi=midi, kind=kind, len=ln))
                x += w_
            while row:                                           # the right rail: a hole, or a high end touching it
                q = row[-1]
                rem = WIDE - _edges(q)[1]
                if rem >= HOLE:
                    break
                prev_end = _edges(row[-2])[1] if len(row) > 1 else -WIDE
                left_gap = _edges(q)[0] - prev_end
                if q["a"] > 0 and (left_gap + rem + 0.01 >= HOLE or len(row) == 1):
                    q["x"] += rem + 0.01
                    break
                row.pop()
            if row:                                              # every row needs at least one hole
                e = [-WIDE] + [v for q in row for v in _edges(q)] + [WIDE]
                if max(e[k + 1] - e[k] for k in range(0, len(e), 2)) < HOLE:
                    row.pop()
            pieces += row
            y -= rng.uniform(0.62, 0.74)
        y -= 0.25
        if y > -length + 3 and rng.random() < OBST_P:            # a block of moving obstacles after a stretch
            if not deck:
                deck = ["wheel", "wheels", "spinner", "spinners", "bumper", "pendulum", "pendulums"]
                rng.shuffle(deck)
            f_, y = _obstacles(rng, y + 0.25, deck.pop())
            feats += f_
    for p in pieces:                                             # sim.js seg(): the capsule's axis
        h = THICK * p["len"]
        l2 = p["len"] / 2 - h
        ca, sa = math.cos(p["a"]), math.sin(p["a"])
        p.update(h=h, ax=p["x"] - ca * l2, ay=p["y"] - sa * l2, bx=p["x"] + ca * l2, by=p["y"] + sa * l2)
    return pieces, feats


def _angles(F, t):
    """theta and its rate per obstacle at time t"""
    th, om = np.zeros(len(F)), np.zeros(len(F))
    for k, f in enumerate(F):
        if f["type"] in ("wheel", "spinner"):
            th[k], om[k] = f["th0"] + f["om"] * t, f["om"]
        elif f["type"] == "pendulum":
            th[k] = f["A"] * math.sin(f["w"] * t + f["ph"])
            om[k] = f["A"] * f["w"] * math.cos(f["w"] * t + f["ph"])
    return th, om


def _simulate(n, seed, max_t, finish=None):
    rng = random.Random(seed)
    P, F = _course(rng)
    parts = [(k, q[0] * f["s"], q[1] * f["s"], q[2] * f["s"], q[3]) for k, f in enumerate(F) for q in OBST[f["type"]]["parts"]]
    q_f = np.array([q[0] for q in parts], int) if parts else np.zeros(0, int)
    q_u0, q_u1, q_h, q_off = (np.array([q[j] for q in parts]) for j in (1, 2, 3, 4))
    q_cx = np.array([F[k]["cx"] for k in q_f]); q_cy = np.array([F[k]["cy"] for k in q_f])
    q_reach = np.maximum(np.abs(q_u0), np.abs(q_u1)) + q_h + R + 0.05
    q_kick = np.array([F[k]["type"] == "bumper" for k in q_f])
    fhits, thetas = [], []
    ax = np.array([p["ax"] for p in P]); ay = np.array([p["ay"] for p in P])
    bx = np.array([p["bx"] for p in P]); by = np.array([p["by"] for p in P])
    ph = np.array([p["h"] for p in P])
    dx, dy = bx - ax, by - ay
    dd = dx * dx + dy * dy
    pmid = (ay + by) / 2
    per = int(2 * WIDE // (2 * R + 0.05))                        # the start grid above the gate, shuffled
    slots = list(range(n))
    rng.shuffle(slots)
    pos = np.zeros((n, 2)); vel = np.zeros((n, 2))
    for i, s in enumerate(slots):
        row, col = divmod(s, per)
        k = min(per, n - row * per)
        pos[i] = (-WIDE + 2 * WIDE * (col + 0.5) / k, R + 0.03 + row * (2 * R + 0.05))
    start_row = pos[:, 1].copy()
    release = 2.6
    dt = 1 / (FPS * SUB)
    h = dt * SLOW                                                # physics step
    frames, vels, hits, clacks, done = [], [], [], [], {}
    t, fi = 0.0, 0
    while t < max_t:
        fi += 1
        if fi / FPS > release:
            if (fi - 1) / FPS <= release:
                vel[:, 0] = [rng.uniform(-0.2, 0.2) for _ in range(n)]
            for _ in range(SUB):
                t += dt
                if parts:
                    th, om = _angles(F, t * SLOW)
                    ang = th[q_f] + q_off
                    ca_, sa_ = np.cos(ang), np.sin(ang)
                    qax, qay = q_cx + ca_ * q_u0, q_cy + sa_ * q_u0
                    qdx, qdy = ca_ * (q_u1 - q_u0), sa_ * (q_u1 - q_u0)
                    qdd = np.maximum(qdx * qdx + qdy * qdy, 1e-12)
                    qom = om[q_f]
                pos[:, 0] += vel[:, 0] * h
                pos[:, 1] += vel[:, 1] * h - G / 2 * h * h
                vel[:, 1] -= G * h
                for i in range(n):
                    if i in done:
                        continue
                    x, y = pos[i]
                    near = np.where(np.abs(pmid - y) < 0.7)[0]
                    if len(near):                                    # instruments (none inside an obstacle block)
                        tt = np.clip(((x - ax[near]) * dx[near] + (y - ay[near]) * dy[near]) / dd[near], 0, 1)
                        qx, qy = ax[near] + dx[near] * tt, ay[near] + dy[near] * tt
                        dist = np.hypot(x - qx, y - qy)
                        gap = dist - ph[near] - R
                        j = int(np.argmin(gap))
                        if gap[j] < 0:
                            k = near[j]
                            dl = dist[j] or 1e-9
                            ux, uy = (x - qx[j]) / dl, (y - qy[j]) / dl
                            pos[i] = (qx[j] + ux * (ph[k] + R + 1e-5), qy[j] + uy * (ph[k] + R + 1e-5))
                            vn = vel[i, 0] * ux + vel[i, 1] * uy
                            if vn < 0:
                                tx, ty = vel[i, 0] - vn * ux, vel[i, 1] - vn * uy
                                up = max(-vn * E, MIN_UP)
                                vel[i] = (tx * SLIP + ux * up, ty * SLIP + uy * up)
                                if -vn >= SOUND_V:
                                    hits.append((t, int(k), float(-vn), i, float(pos[i, 0] - ux * R),
                                                 float(pos[i, 1] - uy * R)))
                    if not parts:
                        continue
                    x, y = pos[i]
                    near = np.where((np.abs(q_cy - y) < q_reach) & (np.abs(q_cx - x) < q_reach))[0]
                    if not len(near):
                        continue
                    tt = np.clip(((x - qax[near]) * qdx[near] + (y - qay[near]) * qdy[near]) / qdd[near], 0, 1)
                    px_, py_ = qax[near] + qdx[near] * tt, qay[near] + qdy[near] * tt
                    dist = np.hypot(x - px_, y - py_)
                    gap = dist - q_h[near] - R
                    j = int(np.argmin(gap))
                    if gap[j] < 0:
                        k = near[j]
                        dl = dist[j] or 1e-9
                        ux, uy = (x - px_[j]) / dl, (y - py_[j]) / dl
                        pos[i] = (px_[j] + ux * (q_h[k] + R + 1e-5), py_[j] + uy * (q_h[k] + R + 1e-5))
                        # the surface's own velocity where the marble touches it
                        sx, sy = -qom[k] * (py_[j] - q_cy[k]), qom[k] * (px_[j] - q_cx[k])
                        rx, ry = vel[i, 0] - sx, vel[i, 1] - sy
                        vn = rx * ux + ry * uy
                        if vn < 0:
                            tx, ty = rx - vn * ux, ry - vn * uy
                            if q_kick[k]:                        # bumper: a sure kick, soft bounce, pushed aside
                                up = max(-vn * BUMP_E, KICK)
                                side = math.copysign(BUMP_SIDE, ux if abs(ux) > 1e-3 else rng.choice((-1, 1)))
                                vel[i] = (tx * SLIP + ux * up + side, ty * SLIP + uy * up)
                            else:
                                up = max(-vn * E, MIN_UP_MOVING)
                                vel[i] = (sx + tx * SLIP + ux * up, sy + ty * SLIP + uy * up)
                            if -vn >= SOUND_V or q_kick[k]:
                                fhits.append((t, int(q_f[k]), float(max(-vn, 2.0 if q_kick[k] else 0)), i,
                                              float(pos[i, 0] - ux * R), float(pos[i, 1] - uy * R)))
                out = np.abs(pos[:, 0]) > WIDE - R                   # the side rails
                if out.any():
                    pos[out, 0] = np.sign(pos[out, 0]) * (WIDE - R)
                    vel[out, 0] = -vel[out, 0] * RAIL
                d = pos[:, None, :] - pos[None, :, :]                # marbles against each other
                ii, jj = np.where(np.triu((d ** 2).sum(-1) < (2 * R) ** 2, 1))
                for a_, b_ in zip(ii, jj):
                    if a_ in done or b_ in done:
                        continue
                    dv = pos[a_] - pos[b_]
                    dl = math.hypot(*dv) or 1e-6
                    nx_, ny_ = dv / dl
                    over = 2 * R - dl
                    pos[a_] += (nx_ * over / 2, ny_ * over / 2)
                    pos[b_] -= (nx_ * over / 2, ny_ * over / 2)
                    rel = (vel[a_, 0] - vel[b_, 0]) * nx_ + (vel[a_, 1] - vel[b_, 1]) * ny_
                    if rel < 0:
                        jv = -(1 + 0.9) * rel / 2
                        vel[a_] += (jv * nx_, jv * ny_)
                        vel[b_] -= (jv * nx_, jv * ny_)
                        if -rel > 1.0:
                            clacks.append((t, float(-rel)))
        else:
            t = fi / FPS
        frames.append(pos.copy())
        vels.append(vel.copy())
        thetas.append(_angles(F, fi / FPS * SLOW)[0])
        if finish is not None:
            for i in range(n):
                if i not in done and pos[i, 1] < finish:
                    done[i] = t
            k3 = min(3, n)
            if len(done) >= k3 and t > sorted(done.values())[k3 - 1] + 2.0:
                break
    return dict(P=P, F=F, frames=frames, vels=vels, hits=hits, fhits=fhits, thetas=thetas, clacks=clacks, done=done,
                release=release, start_row=start_row)


def _run(n, seed, target):
    """Simulate once without a finish, put the finish where the 3rd marble is at `target` s (in a clear band
    between two rows, so the line never crosses an instrument), then run again with it."""
    probe = _simulate(n, seed, max_t=target + 2.6)
    finish = float(np.sort(probe["frames"][-1][:, 1])[2])
    spans = sorted([(min(p["ay"], p["by"]) - p["h"] - 0.1, max(p["ay"], p["by"]) + p["h"] + 0.1) for p in probe["P"]]
                   + [(f["cy"] - OBST[f["type"]]["reach"] * f["s"] - 0.1, f["cy"] + OBST[f["type"]]["reach"] * f["s"] + 0.1) for f in probe["F"]])
    gaps, reach = [], spans[0][1]
    for lo, hi in spans[1:]:
        if lo > reach + 0.2:
            gaps.append((reach + lo) / 2)
        reach = max(reach, hi)
    if gaps:
        finish = min(gaps, key=lambda g: abs(g - finish))
    sim = _simulate(n, seed, max_t=target + 20, finish=finish)
    sim["finish"] = finish
    return sim


HW0, HW1 = WIDE + 0.3, WIDE + 0.55            # half width the camera shows: the board, up to pulled back
CAM_RATE, CAM_LOW = 12.0, 0.25                 # how fast the camera follows; the leader sits this far below the middle


def _camera(sim, n):
    """Per frame (x, y, half width, half height) for the stage's look(): the leader low in the view and the current
    3rd place inside it, pulling back when they spread. Smoothed like the game's eye (k = 5 per second)."""
    frames, finish = sim["frames"], sim.get("finish", -1e9)
    asp = (ROOM_Y1 - ROOM_Y0) / W
    k = 1 - math.exp(-CAM_RATE / FPS)
    # start high enough to show every row of a big field under the caption (01-02: 45 racers, top rows hidden)
    top = float(frames[0][:, 1].max()) + R + 0.1
    hw, cy, out = HW0, max(-0.55, top - HW0 * asp), []
    for fi, fr in enumerate(frames):
        t = fi / FPS
        if t > sim["release"] + 0.2:
            # the fight for the podium places still open: a finished marble stays in it for 0.7 s (its crossing),
            # then the camera goes back up to the next ones; the finish line comes into view as they reach it
            done = sim["done"]
            gone = [i for i in range(n) if i in done and t > done[i] + 0.7]
            if len(gone) >= min(3, n):                           # the podium is set: stay on the finish line
                out.append((0.0, cy, hw, hw * asp))
                continue
            left = sorted(float(fr[i, 1]) for i in range(n) if i not in gone)
            if not left:
                left = [finish]
            ys = [max(y, finish - 0.35) for y in left]
            lead, third = ys[0], ys[min(max(0, 2 - len(gone)), len(ys) - 1)]
            want = min(HW1, max(HW0, (third - lead + 1.0) / (2 * asp * 0.8)))
            hw += (want - hw) * k * 0.5
            cy += (max(lead + CAM_LOW * hw * asp, finish - 0.6 + hw * asp) - cy) * k
        out.append((0.0, cy, hw, hw * asp))
    return out


def _overlap(sim, n):
    """How deep (m) any racing marble sinks into a moving obstacle on any frame. 12-30: the obstacles had no
    collisions inside their blocks (the instrument check skipped the step when no instrument was near), and
    marbles went straight through them. make() refuses a race over 3 cm (real contacts stay under 1 cm)."""
    F, done, worst = sim["F"], sim["done"], 0.0
    parts = [(k, q[0] * f["s"], q[1] * f["s"], q[2] * f["s"], q[3]) for k, f in enumerate(F) for q in OBST[f["type"]]["parts"]]
    for fi, fr in enumerate(sim["frames"]):
        t = (fi + 1) / FPS                                       # frames[k] is the state after step k + 1
        live = np.array([not (i in done and done[i] <= t) for i in range(n)])
        if not live.any():
            break
        th, _ = _angles(F, t * SLOW)
        for k, u0, u1, h, off in parts:
            f = F[k]
            a = th[k] + off
            c, s_ = math.cos(a), math.sin(a)
            ax, ay, dx, dy = f["cx"] + c * u0, f["cy"] + s_ * u0, c * (u1 - u0), s_ * (u1 - u0)
            tt = np.clip(((fr[:, 0] - ax) * dx + (fr[:, 1] - ay) * dy) / max(dx * dx + dy * dy, 1e-12), 0, 1)
            d = np.hypot(fr[:, 0] - ax - dx * tt, fr[:, 1] - ay - dy * tt) - h - R
            worst = max(worst, float(-d[live].min()))
    return worst


def _quality(sim, n):
    """Lead changes, how much the result follows the start spot (want ~0), racers on screen, stuck marbles."""
    rel = int(sim["release"] * FPS)
    fr, done = sim["frames"], sim["done"]
    lead, changes = None, 0
    for f_ in fr[rel + FPS:]:
        live = [i for i in range(n) if i not in done]
        if not live:
            break
        cur = min(live, key=lambda i: f_[i, 1])
        if cur != lead:
            changes += lead is not None
            lead = cur
    cams = _camera(sim, n)
    first = min(done.values()) if done else 1e9
    seen = []
    for fi in range(rel + FPS, len(fr), 3):
        if fi / FPS >= first:
            break
        _, cy, _, hh = cams[fi]
        seen.append(int(np.sum((fr[fi][:, 1] < cy + hh) & (fr[fi][:, 1] > cy - hh))))
    sim["crowd"] = float(np.mean(seen)) if seen else 0.0
    sim["stuck"] = sum(1 for i in range(n) if i not in done and len(fr) > 4 * FPS
                       and abs(fr[-1][i, 1] - fr[-4 * FPS][i, 1]) < 0.3)
    rank = sorted(done, key=done.get)
    rest = sorted([i for i in range(n) if i not in done], key=lambda i: fr[-1][i, 1])
    place = np.argsort(rank + rest)
    corr = float(np.corrcoef(sim["start_row"], place)[0, 1]) if np.std(sim["start_row"]) > 0 else 0.0
    return changes, corr


def _face(path, name, col, size, out=None):
    """A round picture (or the first letter on the racer's colour) with alpha."""
    s = size
    if path:
        im = Image.open(path).convert("RGB")
        w, h = im.size
        m = min(w, h)
        im = im.crop(((w - m) // 2, (h - m) // 2, (w + m) // 2, (h + m) // 2)).resize((s, s), Image.LANCZOS)
    else:
        im = Image.new("RGB", (s, s), tuple(int(c * 255) for c in col))
        ImageDraw.Draw(im).text((s / 2, s / 2), name[:1].upper(), fill="white", anchor="mm", font_size=int(s * 0.6))
    mask = Image.new("L", (s * 4, s * 4), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, s * 4 - 1, s * 4 - 1), fill=255)
    im.putalpha(mask.resize((s, s), Image.LANCZOS))
    if out:
        im.save(out)
    return im


def _ring(ctx, surf, cx, cy, r, ring, ring_w=5):
    """A round picture with a coloured rim and a glassy highlight (the podium row and the end card)."""
    ctx.save()
    ctx.translate(cx, cy)
    sc = r / (surf.get_width() / 2)
    ctx.scale(sc, sc)
    ctx.set_source_surface(surf, -surf.get_width() / 2, -surf.get_height() / 2)
    ctx.paint()
    ctx.restore()
    g = cairo.RadialGradient(cx - r * 0.35, cy - r * 0.4, r * 0.05, cx, cy, r)
    g.add_color_stop_rgba(0, 1, 1, 1, 0.45); g.add_color_stop_rgba(0.35, 1, 1, 1, 0.06)
    g.add_color_stop_rgba(0.85, 1, 1, 1, 0.0); g.add_color_stop_rgba(1, 0, 0, 0, 0.2)
    ctx.set_source(g); ctx.arc(cx, cy, r, 0, 2 * math.pi); ctx.fill()
    ctx.set_source_rgb(*ring)
    ctx.set_line_width(ring_w)
    ctx.arc(cx, cy, r, 0, 2 * math.pi)
    ctx.stroke()


def _hex(c):
    return "#" + "".join(f"{int(max(0, min(1, v)) * 255):02x}" for v in c)


def make(out, seed=1, **opts):
    ensure_game()
    rng = random.Random(seed * 9173 + 7)
    skip = {s.strip().lower() for s in str(opts.get("exclude", "")).split(",") if s.strip()}
    racers = [s for s in subs.racers(refresh=not opts.get("cached"))
              if s["name"].lower() not in skip and s["id"].lower() not in skip]
    if len(racers) < 4:
        raise SystemExit("sub_race: fewer than 4 racers")
    n = len(racers)
    names = [_clean(s["name"]) for s in racers]
    hues = [(k / n) % 1 for k in range(n)]
    cols = [colorsys.hsv_to_rgb(h, 0.75, 1.0) for h in hues]
    target = float(opts.get("target", 20))

    best = None
    for k in range(int(opts.get("tries", 12))):
        sim = _run(n, seed * 1000 + k, target)
        if len(sim["done"]) < 3:
            continue
        changes, corr = _quality(sim, n)
        d = sim["done"]
        rank = sorted(d, key=d.get)
        score = (min(changes, 12) - 10 * abs(corr) - 2 * max(0, d[rank[1]] - d[rank[0]] - 3) - 2 * max(0, d[rank[2]] - d[rank[1]] - 3)
                 - 20 * sim["stuck"] - 0.5 * abs(d[rank[2]] - target) + 4 * sim["crowd"])
        if opts.get("debug"):
            print(f"sub_race try {k}: lead changes {changes}, start->result corr {corr:+.2f}, stuck {sim['stuck']}, "
                  f"crowd {sim['crowd']:.1f}, podium at {[round(d[i], 1) for i in rank[:3]]}, score {score:.1f}",
                  flush=True)
        if best is None or score > best[0]:
            best = (score, sim, seed * 1000 + k, changes, corr)
    if best is None:
        raise SystemExit("sub_race: no course finished; try another seed")
    _, sim, sub, changes, corr = best
    deep = _overlap(sim, n)
    if deep > 0.03:
        raise SystemExit(f"sub_race: a marble goes {deep * 100:.0f} cm into an obstacle: the collisions are broken")
    P, frames, vels, done, finish = sim["P"], sim["frames"], sim["vels"], sim["done"], sim["finish"]
    rank = sorted(done, key=done.get)
    t_end = len(frames) / FPS
    dur = t_end + 3.6
    nf = int(dur * FPS)
    cams = _camera(sim, n)
    wall = seed % len(WALL_NAMES)
    rel = sim["release"]

    # the hits that ring (rate-limited): the stage lights exactly the ones the sound plays
    F = sim["F"]
    last_piece, recent, rings, orings = {}, [], [], []
    allh = [(t, ("p", k), v, i, hx, hy) for t, k, v, i, hx, hy in sim["hits"]] + \
           [(t, ("o", k), v, i, hx, hy) for t, k, v, i, hx, hy in sim["fhits"]]
    for t, k, v, i, hx, hy in sorted(allh):
        if t - last_piece.get(k, -1) < (0.12 if k[0] == "o" else 0.07):
            continue
        recent = [q for q in recent if t - q < 1.0]
        if len(recent) >= 16 and k[0] == "p":
            continue
        last_piece[k] = t
        recent.append(t)
        (rings if k[0] == "p" else orings).append((t, k[1], v, hx, hy))

    work = out[:-4] + "_race3d"
    shutil.rmtree(work, ignore_errors=True)
    os.makedirs(work)
    hits_at = {}
    for t, k, v, hx, hy in rings:
        hits_at.setdefault(min(nf - 1, int(t * FPS)), []).append([k, round(hx, 3), round(hy, 3), round(v, 2)])
    shown = [i for i, p in enumerate(P) if max(p["ay"], p["by"]) + p["h"] > finish + 0.02]
    remap = {k: j for j, k in enumerate(shown)}
    oshown = [k for k, f in enumerate(F) if f["cy"] + OBST[f["type"]]["reach"] * f["s"] > finish + 0.02]
    oremap = {k: j for j, k in enumerate(oshown)}
    ohits_at = {}
    for t, k, v, hx, hy in orings:
        if k in oremap:
            ohits_at.setdefault(min(nf - 1, int(t * FPS)), []).append([oremap[k], round(hx, 3), round(hy, 3), round(v, 2)])
    thetas = sim["thetas"]
    fdata = []
    for fi in range(nf):
        f = min(fi, len(frames) - 1)
        m = []
        for i in range(n):
            x, y = frames[f][i]
            gone = i in done and y < finish - 1.2
            m.append([round(float(x), 4), round(float(y), 4), round(float(vels[f][i, 0]) * SLOW, 3),
                      round(float(vels[f][i, 1]) * SLOW, 3), 0 if gone else 1])         # on-screen speed, for the spin
        th = thetas[f] if fi < len(frames) else _angles(F, fi / FPS * SLOW)[0]
        fdata.append(dict(m=m, hits=[[remap[h[0]]] + h[1:] for h in hits_at.get(fi, []) if h[0] in remap],
                          oh=ohits_at.get(fi, []), th=[round(float(th[k]), 4) for k in oshown],
                          cam=[round(c, 4) for c in cams[f]]))
    racer_js = []
    for i, s in enumerate(racers):
        fp = os.path.join(work, f"face_{i}.png")
        _face(s["pic"], names[i], cols[i], 256, fp)
        h = hues[i]
        racer_js.append(dict(pic=fp, col=[_hex(colorsys.hsv_to_rgb(h, 0.9, 0.95)), _hex(colorsys.hsv_to_rgb(h, 0.25, 1)),
                                         _hex(colorsys.hsv_to_rgb((h + 0.08) % 1, 0.9, 0.55))]))
    race = dict(w=W, h=H, pad=list(PAD), wall=wall, R=R, face=0.84, wide=WIDE, fps=FPS, release=rel, finish=finish,
                gate=0.0, racers=racer_js, frames=fdata,
                pieces=[dict(x=round(P[k]["x"], 4), y=round(P[k]["y"], 4), a=round(P[k]["a"], 4), midi=P[k]["midi"],
                             kind=P[k]["kind"]) for k in shown],
                obstacles=[dict(type=F[k]["type"], cx=round(F[k]["cx"], 4), cy=round(F[k]["cy"], 4), midi=F[k]["midi"], s=F[k]["s"])
                           for k in oshown])
    js = os.path.join(work, "race.json")
    with open(js, "w") as f:
        json.dump(race, f)

    # render the 3D frames in parallel chunks (each warms up 20 frames before its first)
    procs = int(opts.get("procs", 3))
    fdir = os.path.join(work, "frames")
    only = opts.get("only")
    lo_f, hi_f = (int(v) for v in str(only).split(",")) if only else (0, nf)
    cuts = np.linspace(lo_f, hi_f, procs + 1).astype(int)
    ps = [subprocess.Popen(["node", CAPTURE, GAME, js, fdir, str(cuts[k]), str(cuts[k + 1])],
                           stdout=open(os.path.join(work, f"log{k}.txt"), "w"), stderr=subprocess.STDOUT)
          for k in range(procs)]
    if any(p.wait() for p in ps):
        raise RuntimeError("race3d capture failed: see " + work + "/log*.txt")

    # sound: the game's instruments on every ring; a 3-2-1 and an arpeggio at the start; a chord at the end
    mix = sound.Mix(dur + 0.5)
    for t, k, v, hx, hy in rings:
        mix.add(t, sound.instrument(P[k]["kind"], P[k]["midi"], min(1.0, 0.25 + v / 6)))
    for t, k, v, hx, hy in orings:                               # the obstacles' own voices
        f = F[k]
        if f["type"] == "bumper":
            mix.add(t, sound.instrument("bell", f["midi"] + 12, 0.75))
            mix.add(t, sound.instrument("crystal", f["midi"] + 19, 0.35))
        else:
            mix.add(t, sound.instrument(OBST[f["type"]]["inst"], f["midi"] - (12 if f["type"] == "pendulum" else 0),
                                        min(1.0, 0.3 + v / 6)))
    for t, v in sim["clacks"][::2]:
        mix.add(t, sound.instrument("glass", 96, min(0.22, v / 20)))
    for tt in (rel - 2.4, rel - 1.6, rel - 0.8):
        mix.add(tt, sound.instrument("bell", 67, 0.8))
    for j, m in enumerate((60, 64, 67, 72, 76)):
        mix.add(rel + j * 0.07, sound.instrument("crystal", m, 0.7))
    for p_, i in enumerate(rank[:3]):
        mix.add(done[i], sound.instrument("bell", [84, 79, 76][p_], 0.9))
    for j, m in enumerate((48, 60, 64, 67, 72)):
        mix.add(t_end + 0.1 + j * 0.05, sound.instrument("tongue" if m < 60 else "glass", m, 0.8))
    mix.buf = sound.reverb(mix.buf, 1.9, 0.3)
    wav = out[:-4] + ".wav"
    mix.write(wav)

    # composite: the 3D frame, a dark band behind the caption, the caption, the podium row, the end card
    pics = [pil_to_surface(_face(s["pic"], names[i], cols[i], 160)) for i, s in enumerate(racers)]
    pics_big = [pil_to_surface(_face(racers[i]["pic"], names[i], cols[i], 320)) for i in rank[:3]]
    vid = Video(out, wav, FPS)
    ctx = vid.ctx
    for fi in range(lo_f, hi_f):
        t = fi / FPS
        im = Image.open(os.path.join(fdir, f"{fi:05d}.jpg")).convert("RGBA")
        ctx.set_source_surface(pil_to_surface(im), 0, 0)
        ctx.paint()
        g = cairo.LinearGradient(0, 0, 0, ROOM_Y0 + 20)
        g.add_color_stop_rgba(0, 0.03, 0.03, 0.05, 0.82); g.add_color_stop_rgba(0.75, 0.03, 0.03, 0.05, 0.6)
        g.add_color_stop_rgba(1, 0.03, 0.03, 0.05, 0)
        ctx.set_source(g); ctx.rectangle(0, 0, W, ROOM_Y0 + 20); ctx.fill()
        fin = [i for i in rank if done[i] <= t]
        if t < rel:
            cap = [("Find yourself! ", L.GOLD), (f"Starts in {max(1, math.ceil(rel - t - 0.2))}", L.WHITE)]
        elif not fin:
            cap = [(f"{n} subscribers ", L.GOLD), ("race to the finish", L.WHITE)]
        elif len(fin) == 1:
            cap = [(names[fin[0]], L.GOLD), (" wins! Who's 2nd?", L.WHITE)]
        elif len(fin) == 2:
            cap = [("Who takes ", L.WHITE), ("3rd place?", L.GOLD)]
        else:
            cap = [("The podium ", L.WHITE), ("is set!", L.GOLD)]
        L.caption(ctx, cap, size=64)
        for p_ in range(3) if t >= rel else ():                  # nothing over the faces during 'Find yourself!'
            cx, cy = W / 2 + (p_ - 1) * 250, 345
            if p_ < len(fin):
                kk = pop_scale(t - done[fin[p_]], 0.3)
                _ring(ctx, pics[fin[p_]], cx, cy, 42 * max(kk, 0.05), MEDAL[p_], 6)
                text(ctx, names[fin[p_]], cx, cy + 76, 26, font=L.FONT, col=L.WHITE, max_w=230)
            else:
                ctx.set_source_rgba(0, 0, 0, 0.35); ctx.arc(cx, cy, 42, 0, 2 * math.pi); ctx.fill()
                ctx.set_source_rgb(*MEDAL[p_]); ctx.set_line_width(4); ctx.arc(cx, cy, 42, 0, 2 * math.pi); ctx.stroke()
                text(ctx, str(p_ + 1), cx, cy + 16, 44, font=L.FONT, col=MEDAL[p_])
        if t >= t_end:                                           # the podium on the dimmed board
            ts = t - t_end
            L.dim(ctx, 40, ROOM_Y0 + 20, W - 40, ROOM_Y1, min(0.84, ease(ts / 0.4) * 0.84))
            for p_, (dx, dy, rr) in enumerate(((0, 0, 125), (-280, 70, 95), (280, 110, 85))):
                kk = pop_scale(ts - 0.15 - 0.25 * (2 - p_) * (p_ > 0), 0.35)
                if kk > 0.05:
                    cx, cy = W / 2 + dx, 760 + dy
                    _ring(ctx, pics_big[p_], cx, cy, rr * kk, MEDAL[p_], 9)
                    text(ctx, ["1st", "2nd", "3rd"][p_], cx, cy + rr + 62, 46 * kk, font=L.FONT, col=MEDAL[p_])
                    text(ctx, names[rank[p_]], cx, cy + rr + 108, 34 * kk, font=L.FONT, col=L.WHITE, max_w=300)
            k2 = pop_scale(ts - 0.9, 0.35)
            if k2 > 0.05:
                text(ctx, "Comment JOIN to race", W / 2, 1180, 72 * k2, font=L.FONT, col=L.GOLD, outline=7,
                     outline_col=(0, 0, 0))
                text(ctx, "in the next one!", W / 2, 1265, 72 * k2, font=L.FONT, col=L.GOLD, outline=7,
                     outline_col=(0, 0, 0))
            k3 = pop_scale(ts - 1.5, 0.35)
            if k3 > 0.05:
                text(ctx, "and subscribe · did you find yourself?", W / 2, 1360, 38 * k3, font=L.FONT,
                     col=(0.88, 0.9, 0.95), bold=False, max_w=860)
        vid.emit()
    vid.close()
    if not opts.get("keep"):
        shutil.rmtree(fdir, ignore_errors=True)
    top = [names[i] for i in rank[:3]]
    return {
        "length_s": round((hi_f - lo_f) / FPS, 2),
        "params": {"racers": n, "sub": sub, "podium": top, "t_podium": round(done[rank[2]], 2),
                   "wall": WALL_NAMES[wall], "lead_changes": changes, "start_corr": round(corr, 2),
                   "crowd": round(sim["crowd"], 1), "pieces": len(shown), "overlap_cm": round(deep * 100, 1),
                   "obstacles": dict(collections.Counter(F[k]["type"] for k in oshown)), "engine": "fallintune"},
        "title": rng.choice(TITLES).format(n=n),
        "description_extra": (f"{n} of our subscribers raced, each as a glass marble with their profile picture "
                              f"(our subscribers and everyone who commented JOIN), down a wall of musical instruments: "
                              f"every bounce rings the instrument it hits. "
                              f"Congrats {top[0]} (1st), {top[1]} (2nd) and {top[2]} (3rd)! "
                              "Want to race in the next one? Comment JOIN on any of our Shorts and subscribe! "
                              "Rather not be in it? Comment \"skip me\"."),
        "tags": ["marble race", "subscriber race", "satisfying", "marble music", "race", "physics", "who wins"],
        "hashtags": "#shorts #marblerace #satisfying",
    }
