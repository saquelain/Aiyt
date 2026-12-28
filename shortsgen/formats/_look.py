"""The shared look of the satisfying formats (12-28, copied from what the big channels do, not from one video).

What the Shorts with millions of views share (reports/research-2026-12-28.md):
- ONE caption line at the top in sentence case, one or two words in an accent colour
  ("Pick one. Last one left wins.", "Every bounce, the ball GROWS"). Drama is said there
  ("Only 1 rock left!"), never on top of the action.
- A plain count row under it: icon, number. No share bars, legends or sub-captions.
- The action fills the width and sits in the middle. Nothing is drawn over it while it runs.
- At the end the result goes on the board: big winner, one line, one question.
"""
import cairo

from ..canvas import W, text, rrect, pop_scale

FONT = "Inter Display"
WHITE = (1, 1, 1)
GOLD = (1, 0.84, 0.3)
CAP_Y = 250          # caption baseline
COUNT_Y = 330        # centre of the count row


def caption(ctx, parts, y=CAP_Y, size=70, max_w=980, shadow=True):
    """One caption line, centred; parts = [(text, colour), ...]."""
    ctx.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(size)
    ws = [ctx.text_extents(p).x_advance for p, _ in parts]
    k = min(1.0, max_w / max(1, sum(ws)))
    x = W / 2 - sum(ws) * k / 2
    for (p, col), w in zip(parts, ws):
        if shadow:
            text(ctx, p, x + 3, y + 4, size * k, font=FONT, col=(0, 0, 0), align="left", max_w=4000)
        text(ctx, p, x, y, size * k, font=FONT, col=col, align="left", max_w=4000)
        x += w * k


def counts(ctx, items, y=COUNT_Y, gap=None, icon=64, size=58):
    """Count row: items = [(draw_icon(ctx, cx, cy, size), number, colour), ...], spread evenly."""
    n = len(items)
    gap = gap or min(300, (W - 120) / n)
    for j, (draw, num, col) in enumerate(items):
        cx = W / 2 + (j - (n - 1) / 2) * gap
        draw(ctx, cx - 44, y, icon)
        text(ctx, str(num), cx - 2, y + size * 0.36, size, font=FONT, col=col, align="left", max_w=400)


def board(ctx, x0, y0, x1, y1, fill, grid=68, line=(1, 1, 1, 0.07), pad=14, r=22, edge=(0, 0, 0, 0.25)):
    """The arena: one flat rounded card with a soft grid."""
    rrect(ctx, x0 - pad, y0 - pad, x1 - x0 + 2 * pad, y1 - y0 + 2 * pad, r)
    ctx.set_source_rgb(*fill)
    ctx.fill()
    if grid:
        ctx.save()
        rrect(ctx, x0 - pad, y0 - pad, x1 - x0 + 2 * pad, y1 - y0 + 2 * pad, r)
        ctx.clip()
        ctx.set_source_rgba(*line)
        ctx.set_line_width(2)
        x = x0 + grid
        while x < x1:
            ctx.move_to(x, y0 - pad); ctx.line_to(x, y1 + pad); x += grid
        y = y0 + grid
        while y < y1:
            ctx.move_to(x0 - pad, y); ctx.line_to(x1 + pad, y); y += grid
        ctx.stroke()
        ctx.restore()
    if edge:
        rrect(ctx, x0 - pad, y0 - pad, x1 - x0 + 2 * pad, y1 - y0 + 2 * pad, r)
        ctx.set_source_rgba(*edge)
        ctx.set_line_width(6)
        ctx.stroke()


def dim(ctx, x0, y0, x1, y1, a, col=(0.05, 0.08, 0.09), pad=14, r=22):
    rrect(ctx, x0 - pad, y0 - pad, x1 - x0 + 2 * pad, y1 - y0 + 2 * pad, r)
    ctx.set_source_rgba(*col, a)
    ctx.fill()


def result(ctx, ts, draw_icon, head, line, question, y=640, head_col=GOLD, icon=300):
    """End card on the board: big icon, a big head line, one line, one question."""
    kk = pop_scale(ts - 0.1, 0.35)
    if kk > 0.05:
        draw_icon(ctx, W / 2, y + icon / 2, icon * kk)
        text(ctx, head, W / 2, y + icon + 140, 110 * kk, font=FONT, col=head_col, outline=8, outline_col=(0, 0, 0))
    k2 = pop_scale(ts - 0.5, 0.35)
    if k2 > 0.05 and line:
        text(ctx, line, W / 2, y + icon + 230, 56 * k2, font=FONT, col=WHITE)
    k3 = pop_scale(ts - 1.1, 0.35)
    if k3 > 0.05 and question:
        text(ctx, question, W / 2, y + icon + 330, 44 * k3, font=FONT, col=(0.85, 0.9, 0.88), bold=False)
