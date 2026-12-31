"""The one camera of pixel_cut, shared by the numpy board and the Blender knife (so both line up exactly).

World: metres, board centred at the origin, x to the right, y away from the viewer, z up. The board is B x B,
its blocks' tops at z = HB. Screen: 1080 x 1920, y down. Blender cameras look down their local -Z with +Y up.
"""
import math

import numpy as np

W, H = 1080, 1920
B = 0.20            # board side
HB = 0.012          # height of the board of blocks
TILT = math.radians(33)   # camera axis from straight down
F_PX = 2700.0       # focal length in px (lens = F_PX / W * 36 mm on a 36 mm wide sensor)
BOARD_Y = 845       # where the board's centre lands on screen
BOARD_W = 900       # width of the board's near edge on screen


def _look(C, T):
    f = T - C
    f = f / np.linalg.norm(f)                    # camera -Z
    r = np.cross(f, [0, 0, 1.0])
    r = r / np.linalg.norm(r)                    # camera +X
    u = np.cross(r, f)                           # camera +Y
    return np.array([r, u, -f])                  # rows: world -> camera


def _make(dist, ty):
    T = np.array([0, ty, 0.0])
    C = T + dist * np.array([0, -math.sin(TILT), math.cos(TILT)])
    return C, _look(C, T)


def project(P, C=None, R=None):
    """World points (..., 3) -> screen (..., 2)."""
    if C is None:
        C, R = CAM
    P = np.asarray(P, float)
    pc = (P - C) @ R.T
    z = -pc[..., 2]
    return np.stack([W / 2 + F_PX * pc[..., 0] / z, H / 2 - F_PX * pc[..., 1] / z], -1)


def _solve():
    dist, ty = 0.5, 0.0
    for _ in range(60):
        C, R = _make(dist, ty)
        a, b = project([[-B / 2, -B / 2, HB], [B / 2, -B / 2, HB]], C, R)
        cy = project([0, 0, HB], C, R)[1]
        dist *= (b[0] - a[0]) / BOARD_W
        ty -= (cy - BOARD_Y) / F_PX * dist * 0.8
    return _make(dist, ty)


CAM = _solve()


def blender_matrix():
    """4x4 camera-to-world matrix for Blender (columns: camera X, Y, Z axes and the position)."""
    C, R = CAM
    M = np.eye(4)
    M[:3, :3] = R.T
    M[:3, 3] = C
    return M.tolist()


def lens_mm():
    return F_PX / W * 36.0


def texture_to_world(u, v, ts, z=HB):
    """Board texture px (u right, v down; ts px per side) -> world point on the plane z."""
    return np.stack([(np.asarray(u) / ts - 0.5) * B, (0.5 - np.asarray(v) / ts) * B, np.full(np.shape(u), z)], -1)


def homography(ts, z=HB, extent=(0, 0, None, None)):
    """3x3 H mapping texture px (u, v, 1) on the plane z to screen px."""
    u0, v0, u1, v1 = extent
    u1 = ts if u1 is None else u1
    v1 = ts if v1 is None else v1
    src = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    dst = [tuple(project(texture_to_world(u, v, ts, z))) for u, v in src]
    A, bb = [], []
    for (x, y), (p, q) in zip(src, dst):
        A.append([x, y, 1, 0, 0, 0, -p * x, -p * y]); bb.append(p)
        A.append([0, 0, 0, x, y, 1, -q * x, -q * y]); bb.append(q)
    h = np.linalg.solve(np.array(A, float), np.array(bb, float))
    return np.append(h, 1).reshape(3, 3)
