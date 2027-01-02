"""Blend the ball's box renders (scene.py render mode) into the clean background."""
import json

import numpy as np
from PIL import Image

W, H = 1080, 1920


def frame(bg, tile_path, box, feather=36):
    """bg: float32 HxWx3 array. box: [x0, x1, y0, y1] as camera fractions (y up)."""
    t = np.asarray(Image.open(tile_path).convert("RGB"), np.float32)
    x0 = int(round(box[0] * W))
    y0 = int(round((1 - box[3]) * H))
    h, w = t.shape[:2]
    out = bg.copy()
    yy = np.arange(h, dtype=np.float32)[:, None]
    xx = np.arange(w, dtype=np.float32)[None, :]
    # feather only the sides that are inside the frame
    dx = np.minimum(xx if x0 > 0 else 1e9, (w - 1 - xx) if x0 + w < W else 1e9)
    dy = np.minimum(yy if y0 > 0 else 1e9, (h - 1 - yy) if y0 + h < H else 1e9)
    a = np.clip(np.minimum(dx, dy) / feather, 0, 1)[..., None]
    reg = out[y0:y0 + h, x0:x0 + w]
    out[y0:y0 + h, x0:x0 + w] = reg * (1 - a) + t[:reg.shape[0], :reg.shape[1]] * a
    return out
