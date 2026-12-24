"""Vector icons for overlays (Tabler Icons, MIT licence, see tabler/LICENSE), rendered with
cairosvg into cairo surfaces. Use these instead of emoji where the owner asked for icons."""
import functools
import io
import os

import cairo
import cairosvg

DIR = os.path.join(os.path.dirname(__file__), "tabler")


@functools.lru_cache(maxsize=128)
def surface(name, px, col=(1, 1, 1), style="filled", stroke=2.0):
    with open(os.path.join(DIR, style, name + ".svg")) as f:
        svg = f.read()
    hexcol = "#%02x%02x%02x" % tuple(int(round(c * 255)) for c in col)
    svg = svg.replace("currentColor", hexcol).replace('stroke-width="2"', f'stroke-width="{stroke}"')
    png = cairosvg.svg2png(bytestring=svg.encode(), output_width=px, output_height=px)
    return cairo.ImageSurface.create_from_png(io.BytesIO(png))


def icon(ctx, name, cx, cy, px, col=(1, 1, 1), style="filled", alpha=1.0, stroke=2.0):
    """Draw icon `name` centred at (cx, cy), px wide."""
    px = int(round(px))
    if px < 2:
        return
    s = surface(name, px, tuple(col), style, stroke)
    ctx.set_source_surface(s, cx - px / 2, cy - px / 2)
    ctx.paint_with_alpha(alpha)
