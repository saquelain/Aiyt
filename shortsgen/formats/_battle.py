"""Shared pieces for the Colour Battle family (color_war and its modes): themes, a dithered
background, the live share bar, the end ranking board and the closing lines."""
import math

import cairo
import numpy as np

from ..canvas import W, H, text, pop_scale, ease

FONT = "Inter Display"

THEMES = {
    # dark arcade (the original tiles mode)
    "night": {"bg": ((0.06, 0.06, 0.1), (0.02, 0.02, 0.04)), "ink": (1, 1, 1), "sub": (0.7, 0.7, 0.8),
              "panel": (0.1, 0.1, 0.15), "dim": (0.02, 0.02, 0.05),
              "cols": [("RED", (0.98, 0.29, 0.36)), ("BLUE", (0.24, 0.56, 0.98)),
                       ("GREEN", (0.2, 0.83, 0.5)), ("YELLOW", (1.0, 0.79, 0.18))]},
    # neon on deep violet
    "neon": {"bg": ((0.09, 0.03, 0.16), (0.01, 0.0, 0.04)), "ink": (1, 1, 1), "sub": (0.78, 0.7, 0.9),
             "panel": (0.14, 0.07, 0.22), "dim": (0.03, 0.0, 0.07),
             "cols": [("PINK", (1.0, 0.25, 0.65)), ("CYAN", (0.15, 0.9, 1.0)),
                      ("LIME", (0.65, 1.0, 0.2)), ("ORANGE", (1.0, 0.55, 0.12))]},
    # warm paper with ink colours
    "paper": {"bg": ((0.97, 0.95, 0.9), (0.92, 0.89, 0.82)), "ink": (0.13, 0.12, 0.14), "sub": (0.42, 0.4, 0.38),
              "panel": (0.88, 0.85, 0.78), "dim": (0.97, 0.95, 0.9),
              "cols": [("INDIGO", (0.22, 0.25, 0.62)), ("CORAL", (0.93, 0.38, 0.33)),
                       ("TEAL", (0.07, 0.56, 0.53)), ("MUSTARD", (0.88, 0.65, 0.12))]},
    # pastel candy on a soft light background
    "candy": {"bg": ((0.99, 0.95, 0.97), (0.93, 0.92, 0.99)), "ink": (0.2, 0.16, 0.3), "sub": (0.45, 0.42, 0.55),
              "panel": (0.86, 0.84, 0.93), "dim": (0.99, 0.96, 0.98),
              "cols": [("BERRY", (0.93, 0.3, 0.55)), ("SKY", (0.35, 0.62, 0.98)),
                       ("MINT", (0.27, 0.8, 0.6)), ("LEMON", (0.98, 0.78, 0.2))]},
}


def background(theme, seed, radial=None):
    """Gradient (vertical, or radial around `radial`=(x, y)) with +-1 level dither against banding."""
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    c = cairo.Context(surf)
    top, bottom = theme["bg"]
    if radial:
        g = cairo.RadialGradient(radial[0], radial[1], 40, radial[0], radial[1], 1300)
    else:
        g = cairo.LinearGradient(0, 0, 0, H)
    g.add_color_stop_rgb(0, *top)
    g.add_color_stop_rgb(1, *bottom)
    c.set_source(g)
    c.paint()
    surf.flush()
    px = np.ndarray((H, W, 4), np.uint8, surf.get_data())
    noise = np.random.default_rng(seed).integers(-1, 2, (H, W, 1))
    px[..., :3] = np.clip(px[..., :3].astype(np.int16) + noise, 0, 255).astype(np.uint8)
    surf.mark_dirty()
    return surf


def share_hud(ctx, theme, cols, cnt, title, sub=None, sub_col=None, pct=True):
    """Title, a stacked share bar and one number per team (percent or count)."""
    total = sum(cnt) or 1
    text(ctx, title, W / 2, 212, 70, font=FONT, col=theme["ink"])
    bx, bw, by, bh = 60, W - 120, 250, 30
    x = bx
    for k, (_, col) in enumerate(cols):
        w = bw * cnt[k] / total
        ctx.rectangle(x, by, w, bh)
        ctx.set_source_rgb(*col)
        ctx.fill()
        x += w
    n = len(cols)
    gap = min(240, (W - 160) / max(1, n - 1)) if n > 1 else 0
    for k, (_, col) in enumerate(cols):
        cx = W / 2 + (k - (n - 1) / 2) * gap
        label = f"{100 * cnt[k] / total:.0f}%" if pct else str(cnt[k])
        text(ctx, label, cx, 345, 58, font=FONT, col=col)
    if sub:
        text(ctx, sub, W / 2, 425, 40, font=FONT, col=sub_col or theme["sub"])


def ranking(ctx, theme, cols, order, values, t_since, cy, fmt):
    """Pop-in ranking rows (1. ● NAME  value) centred on cy."""
    n = len(order)
    for row, k in enumerate(order):
        kk = pop_scale(t_since - 0.2 - 0.12 * row, 0.3)
        if kk <= 0:
            continue
        name, col = cols[k]
        ctx.save()
        ctx.translate(W / 2, cy + (row - (n - 1) / 2) * 100)
        ctx.scale(kk, kk)
        ctx.new_path()
        ctx.arc(-200, -20, 20, 0, 2 * math.pi)
        ctx.set_source_rgb(*col)
        ctx.fill()
        text(ctx, f"{row + 1}.", -290, 0, 52, font=FONT, col=theme["sub"], align="left")
        text(ctx, name, -165, 0, 52, font=FONT, col=col, align="left")
        text(ctx, fmt(values[k]), 130, 0, 52, font=FONT, col=theme["ink"], align="left")
        ctx.restore()


def dim(ctx, theme, t_since, rect=None, alpha=0.75):
    a = ease(t_since / 0.3) * alpha
    if rect:
        ctx.rectangle(*rect)
    else:
        ctx.rectangle(0, 440, W, 1080)
    ctx.set_source_rgba(*theme["dim"], a)
    ctx.fill()


def closing(ctx, theme, t_since, y, line="did your pick win?"):
    kk = pop_scale(t_since - 0.75, 0.3)
    if kk > 0:
        ctx.save()
        ctx.translate(W / 2, y)
        ctx.scale(kk, kk)
        text(ctx, line, 0, 0, 56, font=FONT, col=theme["ink"])
        ctx.restore()
        text(ctx, "comment below · follow for more", W / 2, y + 60, 34, font=FONT, bold=False, col=theme["sub"])


def winner_title(ctx, theme, cols, order, values):
    tie = values[order[0]] == values[order[1]]
    name, col = cols[order[0]]
    text(ctx, "IT'S A TIE!" if tie else f"{name} WINS!", W / 2, 212, 76, font=FONT,
         col=theme["ink"] if tie else col)
