"""Knife poses for pixel_cut: where the chef's knife is on every frame (world metres, see camera.py).

A cut is a rocking chop: the knife comes down tip first (the blade tilted, heel up), the heel follows, the
whole edge meets the line at the moment of the cut and sinks a few millimetres between the blocks, then it
lifts heel first and slides to the next line. Vertical lines are cut with the handle towards the viewer, rows
with the handle on the right (a right-handed cook); between the two the knife lifts higher and turns.
How high it lifts and how far it rocks shrink with the time per cut, down to a fast tap-tap-tap.
"""
import math

import numpy as np

from .camera import B, HB, project

GAP = 0.012              # heel this far outside the board
ROLL = math.radians(-21)
BL = 0.24


def _smooth(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def heel_for(axis, b, n):
    """Line `b` (cells of n) -> heel point (x, y), yaw: axis 0 = a vertical line (column boundary)."""
    p = (b / n - 0.5) * B
    if axis == 0:
        return np.array([p, -B / 2 - GAP]), math.pi / 2        # blade along +y, handle towards the viewer
    return np.array([B / 2 + GAP, -p]), math.pi                 # blade along -x, handle on the right


def matrix(heel_xy, z, yaw, pitch, roll=0.0):
    """4x4 knife-to-world: heel of the edge at (x, y, z); yaw = direction of the blade; pitch > 0 lifts the heel
    (the blade points down to the tip)."""
    d = np.array([math.cos(pitch) * math.cos(yaw), math.cos(pitch) * math.sin(yaw), -math.sin(pitch)])
    u = np.array([math.sin(pitch) * math.cos(yaw), math.sin(pitch) * math.sin(yaw), math.cos(pitch)])
    n = np.cross(d, u)
    if roll:                                     # lean the blade about its own length
        c, s_ = math.cos(roll), math.sin(roll)
        u, n = u * c + n * s_, n * c - u * s_
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2] = d, u, n
    M[:3, 3] = [heel_xy[0], heel_xy[1], z]
    return M


def poses(tl, n, fps, nfr, t_end):
    """tl: [(t, axis, b, level, d)] cut times. Returns per frame (matrix, sink) where sink in [0, 1] says how deep
    the blade is in the board (for the halves pushing apart)."""
    out = []
    keys = [(0.0, 0, n // 2, 0, 0.6)] + list(tl)
    ki = 0
    for fi in range(nfr):
        t = fi / fps
        while ki + 1 < len(keys) and keys[ki + 1][0] <= t:
            ki += 1
        tp, pax, pb, _, _ = keys[ki]
        if ki + 1 < len(keys):
            tc, ax, b, k, d = keys[ki + 1]
        else:                                                  # after the last cut: lift away and leave
            tc, ax, b, k, d = tp + 1.0, pax, pb, 0, 1.0
        span = max(tc - tp, 1e-4)
        ph = (t - tp) / span                                   # 0 at the last cut, 1 at the next
        amp = min(1.0, (span / 0.55) ** 0.75)
        turn = ax != pax
        lift = (0.055 if turn else 0.05) * max(amp, 0.45 if turn else 0) + 0.004
        rock = math.radians(11) * amp + math.radians(1.5)
        h0, y0 = heel_for(pax, pb, n)
        h1, y1 = heel_for(ax, b, n)
        if turn and abs(y1 - y0) > math.pi:
            y1 -= 2 * math.pi * np.sign(y1 - y0)
        # sink after the last cut, then up
        sink_t = min(0.09, 0.32 * span)
        sink = math.sin(math.pi * min(1.0, (t - tp) / sink_t)) if t - tp < sink_t and ki > 0 else 0.0
        mv = _smooth((ph - 0.12) / 0.6)
        heel = h0 + (h1 - h0) * mv
        yaw = y0 + (y1 - y0) * _smooth((ph - 0.1) / 0.62)
        # height of the heel and the tip above the board: up heel first, down tip first
        up = 1.0 if ki == 0 else _smooth(ph / 0.3)
        down = (ph - 0.62) / 0.38
        tip_h = lift * 0.55 * up * (1 - _smooth(down / 0.75)) if ph < 1 else 0
        heel_h = lift * up * (1 - min(1, max(0, down)) ** 2) if ph < 1 else 0
        if t >= t_end:                                         # done: lift away out of the frame
            a = _smooth((t - t_end) / 0.5)
            heel_h = 0.05 + 0.25 * a
            tip_h = heel_h
            heel = h0 + np.array([0.45, -0.25]) * a
        depth = (0.006 * amp + 0.0015) * sink
        pitch = math.atan2(heel_h - tip_h, BL * 0.9)
        z = HB + heel_h - depth
        # columns are cut with the blade leaning a little to the right (a real cook's grip), so its flat shows;
        # it straightens as it turns to the rows
        roll = ROLL * (1 - _smooth(abs(yaw - math.pi / 2) / (math.pi / 2)))
        M = matrix(heel, z, yaw, pitch, roll)
        out.append((M, sink * amp))
    return out


def bbox(M):
    """Screen box of the knife and its shadow (light from the front left, see knife3d.py)."""
    xs, ys, zs = (-0.14, 0.245), (-0.004, 0.052), (-0.012, 0.012)
    pts = np.array([[x, y, z, 1] for x in xs for y in ys for z in zs]) @ M.T
    p = pts[:, :3]
    h = np.maximum(p[:, 2] - HB, 0)
    shadow = p.copy()
    shadow[:, 0] += h * 0.45 / 0.75 * 1.5
    shadow[:, 1] += h * 0.35 / 0.75 * 1.5
    shadow[:, 2] = HB
    s = project(np.vstack([p, shadow]))
    m = 110
    return [float(s[:, 0].min() - m), float(s[:, 1].min() - m), float(s[:, 0].max() + m), float(s[:, 1].max() + m)]
