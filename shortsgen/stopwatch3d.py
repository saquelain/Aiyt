"""look=3d for stop_timer and stop_levels: the owner's Blender stopwatch, put together from the still pictures in
assets/stopwatch/layers (made once by assets/stopwatch/render_layers.py), so no Blender is needed here.

The ring was rendered black, white and glowing. Light adds up, so in linear light
    any colour = black + colour * (white - black) + glow colour * (glow - black)."""
import functools
import math
import os

import cairo
import numpy as np
from PIL import Image, ImageFilter

from .canvas import W, pil_to_surface, text

DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "stopwatch", "layers")
PX = 550                        # pixels per metre; the dial is 1 m wide, the watch 1.47 x 1.715
CX, CY = W / 2, 955             # dial centre: the watch fills y 416-1359
GREEN = (0.17, 1.0, 0.35)
HIT = (0.3, 1, 0.4)


def _lin(c):
    c = np.asarray(c, np.float32)
    return np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)


def _load(name):
    return np.asarray(Image.open(os.path.join(DIR, name + ".png")).convert("RGBA"), np.float32) / 255


@functools.lru_cache(maxsize=1)
def _parts():
    out = {}
    for k in ("body", "press"):
        black, white = _load(k + "_black"), _load(k + "_white")
        lo = _lin(black[..., :3])
        out[k] = (lo, np.maximum(_lin(white[..., :3]) - lo, 0), black[..., 3:])
    out["glow"] = np.maximum(_lin(_load("body_glow")[..., :3]) - out["body"][0], 0)
    return out


@functools.lru_cache(maxsize=32)
def _body(acc, lit, pressed):
    p = _parts()
    lo, tint, alpha = p["press" if pressed else "body"]
    if lit:                     # a dark green ring plus its own light
        rgb = lo + tint * _lin((0.1, 0.5, 0.2)) + p["glow"] * _lin(GREEN) * 1.6
    else:
        rgb = lo + tint * _lin(acc)
    rgb = np.clip(rgb, 0, 1)
    rgb = np.where(rgb > 0.0031308, 1.055 * rgb ** (1 / 2.4) - 0.055, rgb * 12.92)
    return pil_to_surface(Image.fromarray((np.concatenate([rgb, alpha], 2) * 255 + 0.5).astype(np.uint8), "RGBA"))


@functools.lru_cache(maxsize=1)
def _moving():
    hand = Image.open(os.path.join(DIR, "hand.png")).convert("RGBA")
    shadow = Image.new("RGBA", hand.size, (0, 0, 0, 0))
    shadow.putalpha(hand.getchannel("A").point(lambda a: int(a * 0.55)).filter(ImageFilter.GaussianBlur(8)))
    cap = Image.open(os.path.join(DIR, "cap.png")).convert("RGBA")
    return pil_to_surface(shadow), pil_to_surface(hand), pil_to_surface(cap)


def _put(ctx, surf, scale=1.0, angle=0.0, dx=0.0, dy=0.0):
    ctx.save()
    ctx.translate(CX + dx, CY + dy)
    ctx.rotate(angle)
    ctx.scale(scale, scale)
    ctx.set_source_surface(surf, -surf.get_width() / 2, -surf.get_height() / 2)
    ctx.get_source().set_filter(cairo.FILTER_GOOD)
    ctx.paint()
    ctx.restore()


def hue(h):
    """Keeps the ring away from green, which is kept for the perfect frame."""
    h %= 1
    return (h + 0.3) % 1 if 0.22 < h < 0.47 else h


def _digits(ctx, val, col):
    """Digits of equal width with a narrow point: about a tenth bigger than the font's own spacing allows."""
    size, cell, point = 108, 65, 33
    x, y = CX - (4 * cell + point) / 2, CY + 0.18 * PX + size * 0.365
    for ch in f"{val:05.2f}":
        w = point if ch == "." else cell
        text(ctx, ch, x + w / 2, y, size, col=col, outline=8, font="DejaVu Sans Mono")
        x += w


def draw(ctx, val, acc, hit=False, pressed=False, label=None):
    """The watch showing `val` (one turn of the hand = 1 s); `label` replaces the digits on the end card."""
    g = cairo.RadialGradient(CX, CY, 150, CX, CY, 620)
    glow = GREEN if hit else acc
    g.add_color_stop_rgba(0, *glow, 0.55 if hit else 0.16)
    g.add_color_stop_rgba(1, *glow, 0)
    ctx.set_source(g)
    ctx.paint()
    shadow, hand, cap = _moving()
    turn = 2 * math.pi * (val % 1.0)
    _put(ctx, _body(tuple(acc), hit, pressed or hit))
    _put(ctx, shadow, 0.5, turn, 4, 7)
    _put(ctx, hand, 0.5, turn)
    _put(ctx, cap)
    if label:
        text(ctx, label, CX, CY + 0.18 * PX + 30, 84, outline=8, max_w=270)
    else:
        _digits(ctx, val, HIT if hit else (1, 1, 1))
