"""Website Makeover: a series where a badly designed (made-up) website is reviewed on a phone,
its problems are circled and the score drops, real CSS is typed, a wipe reveals the redesign,
the fixes get green checks and the score climbs. Original background music from sound.song.

Each site lives in shortsgen/web/sites/<id>/ as before.html, after.html and site.json
({"what", "issues": [[selector, label]], "fixes": [[selector, label]], "css": [lines],
"score": [before, after]}). Pages are rendered offline with Playwright (node, render.js).
The format picks the next episode number and a site that hasn't aired (no repeats).
All sites are fictional: never review or copy a real business's website."""
import json
import math
import os
import random
import subprocess

from PIL import Image

from .. import sound
from ..canvas import Video, bg, ease, pil_to_surface, pop_scale, rrect, text, W

HERE = os.path.dirname(os.path.abspath(__file__))
SITES = os.path.join(HERE, "..", "web", "sites")
RENDER = os.path.join(HERE, "..", "web", "render.js")

VX, VY, VW, VH = 124, 446, 832, 1020        # phone viewport on screen (page is 832px wide)
RED, GREEN, YEL = (1, 0.25, 0.32), (0.2, 0.85, 0.45), (1, 0.85, 0.2)
MONO = "JetBrains Mono"

TITLES = [
    "Rating this {what}: {sb}/10… so I fixed it 🔥 | Website Makeover #{ep}",
    "This {what} hurts my eyes 😖 so I redesigned it | Website Makeover #{ep}",
]


def _aired(manifest="manifest.jsonl"):
    if not os.path.exists(manifest):
        return []
    rows = [json.loads(line) for line in open(manifest) if line.strip()]
    return [r["params"]["site"] for r in rows if r.get("format") == "web_makeover" and r.get("video_id")]


def _render(html, png, sels):
    html, png = os.path.abspath(html), os.path.abspath(png)
    r = subprocess.run(["node", RENDER, html, png, json.dumps(sels)], capture_output=True, text=True,
                       cwd=os.path.dirname(RENDER))
    if r.returncode:
        raise SystemExit(f"web_makeover: render failed for {html}: {r.stderr[-500:]}")
    info = json.loads(r.stdout)
    missing = [s for s, b in info["boxes"].items() if b is None]
    if missing:
        raise SystemExit(f"web_makeover: selectors not found in {html}: {missing}")
    return pil_to_surface(Image.open(png)), info


def _scroll_to(box, page_h):
    """Scroll offset that puts a box ~40% down the viewport, kept inside the page."""
    _, y, _, h = box
    return max(0.0, min(page_h - VH, y + h / 2 - VH * 0.42))


def _ring(ctx, box, scroll, col, p, alpha=1.0):
    x, y, w, h = box
    pad = 10
    rx, ry, rw, rh = VX + x - pad, VY + y - scroll - pad, w + 2 * pad, h + 2 * pad
    rx, rw = max(VX + 6, rx), min(VX + VW - 6, rx + rw) - max(VX + 6, rx)
    rrect(ctx, rx, ry, rw, rh, 18)
    per = 2 * (rw + rh)
    ctx.set_dash([per * p, per + 1])
    ctx.set_line_width(9)
    ctx.set_source_rgba(*col, alpha)
    ctx.stroke()
    ctx.set_dash([])


def _label(ctx, box, scroll, s, col, k):
    """A pill label next to a box, kept inside the viewport."""
    if k <= 0:
        return
    x, y, w, h = box
    ctx.select_font_face("DejaVu Sans", 0, 1)
    ctx.set_font_size(38)
    tw = min(ctx.text_extents(s).x_advance, VW - 100)
    pw, ph = tw + 44, 66
    cx = min(max(VX + x + w / 2, VX + 16 + pw / 2), VX + VW - 16 - pw / 2)
    top = VY + y - scroll - 10
    py = top - ph - 14 if top - ph - 14 > VY + 10 else VY + y - scroll + h + 24
    py = min(max(py, VY + 10), VY + VH - ph - 10)
    ctx.save()
    ctx.translate(cx, py + ph / 2)
    ctx.scale(k, k)
    rrect(ctx, -pw / 2, -ph / 2, pw, ph, ph / 2)
    ctx.set_source_rgb(*col)
    ctx.fill()
    text(ctx, s, 0, 13, 38, col=(1, 1, 1), max_w=VW - 100)
    ctx.restore()


def _page(ctx, surf, scroll, clip_top=VY, clip_bot=VY + VH):
    ctx.save()
    ctx.rectangle(VX, clip_top, VW, max(0, clip_bot - clip_top))
    ctx.clip()
    ctx.set_source_rgb(1, 1, 1)
    ctx.paint()
    ctx.set_source_surface(surf, VX, VY - scroll)
    ctx.paint()
    ctx.restore()


def make(out, seed=1, **opts):
    rng = random.Random(seed)
    aired = _aired()
    sites = sorted(d for d in os.listdir(SITES) if os.path.exists(os.path.join(SITES, d, "site.json")))
    fresh = [s for s in sites if s not in aired]
    if not opts.get("site") and not fresh:
        raise SystemExit("web_makeover: every site has aired; build new ones in shortsgen/web/sites/")
    sid = opts.get("site") or rng.choice(fresh)
    if sid in aired:
        raise SystemExit(f"web_makeover: site {sid!r} already aired; pick another")
    d = os.path.join(SITES, sid)
    meta = json.load(open(os.path.join(d, "site.json")))
    ep = int(opts.get("ep", len(aired) + 1))
    base = out[:-4]
    before, binfo = _render(os.path.join(d, "before.html"), base + "_before.png", [s for s, _ in meta["issues"]])
    after, ainfo = _render(os.path.join(d, "after.html"), base + "_after.png", [s for s, _ in meta["fixes"]])
    sb, sa = meta["score"]
    issues = [(binfo["boxes"][s], lab) for s, lab in meta["issues"]]
    fixes = [(ainfo["boxes"][s], "✓ " + lab) for s, lab in meta["fixes"]]
    css = meta["css"]

    fps = 30
    tA, DI, DC, DW, DF, DE = 1.2, 1.45, 2.6, 1.0, 1.45, 2.4
    tB = tA
    tC = tB + len(issues) * DI
    tD = tC + DC
    tE = tD + DW
    tF = tE + len(fixes) * DF
    dur = tF + DE

    mix = sound.Mix(dur)
    mix.add(0, sound.song(dur, seed=seed, bpm=104, vol=0.8))
    for i in range(len(issues)):
        mix.add(tB + i * DI + 0.35, sound.buzz(0.22))
        mix.add(tB + i * DI + 0.5, sound.pop(0.35))
    n_chars = sum(len(line) for line in css)
    for j in range(0, n_chars, 3):
        mix.add(tC + 0.3 + 2.0 * j / n_chars, sound.tick(0.18))
    mix.add(tD, sound.whoosh(0.6, 0.45, seed))
    mix.add(tD + 0.8, sound.win(0.35))
    for i in range(len(fixes)):
        mix.add(tE + i * DF + 0.35, sound.ding(880 * 1.122 ** i, 0.3))
    mix.add(tF, sound.pop(0.4))
    wav = base + ".wav"
    mix.write(wav)

    v = Video(out, wav, fps)
    ctx = v.ctx
    b_scrolls = [_scroll_to(b, binfo["height"]) for b, _ in issues]
    a_scrolls = [_scroll_to(b, ainfo["height"]) for b, _ in fixes]

    def scroll_at(t, t0, step, targets, start=0.0):
        """Ease from one target scroll to the next during the first 0.4s of each step."""
        i = min(len(targets) - 1, int((t - t0) // step)) if t >= t0 else -1
        if i < 0:
            return start
        prev = targets[i - 1] if i > 0 else start
        return prev + (targets[i] - prev) * ease((t - t0 - i * step) / 0.4)

    for fi in range(int(dur * fps)):
        t = fi / fps
        bg(ctx, (0.04, 0.05, 0.09), (0.08, 0.06, 0.16))
        # header: series badge, headline, score
        rrect(ctx, W / 2 - 340, 158, 680, 78, 39)
        ctx.set_source_rgb(0.42, 0.55, 1)
        ctx.fill()
        text(ctx, f"WEBSITE MAKEOVER · #{ep}", W / 2, 212, 44, col=(1, 1, 1), max_w=620)
        if t < tC:
            head, hcol = "RATING THIS WEBSITE", (1, 1, 1)
        elif t < tD:
            head, hcol = "LET'S FIX IT", YEL
        elif t < tF:
            head, hcol = "AFTER", GREEN
        else:
            head, hcol = "WHICH SITE SHOULD I FIX NEXT?", YEL
        text(ctx, head, W / 2, 304, 62, col=hcol, outline=7, max_w=940)
        if t < tB + 0.4:
            score, scol = "?", (0.6, 0.6, 0.7)
        elif t < tE:
            done = min(len(issues), max(0, int((t - tB - 0.35) // DI) + 1))
            score, scol = str(round(10 - (10 - sb) * done / len(issues))), RED
        else:
            done = min(len(fixes), max(0, int((t - tE - 0.35) // DF) + 1))
            score, scol = str(round(sb + (sa - sb) * done / len(fixes))), GREEN if done else RED
        rrect(ctx, W / 2 - 130, 330, 260, 72, 36)
        ctx.set_source_rgba(*scol, 0.95)
        ctx.fill()
        text(ctx, f"{score} / 10", W / 2, 385, 50, col=(1, 1, 1), outline=4)
        # phone frame
        rrect(ctx, VX - 16, VY - 16, VW + 32, VH + 32, 58)
        ctx.set_source_rgb(0.11, 0.11, 0.14)
        ctx.fill()
        rrect(ctx, VX - 16, VY - 16, VW + 32, VH + 32, 58)
        ctx.set_source_rgba(1, 1, 1, 0.18)
        ctx.set_line_width(3)
        ctx.stroke()

        if t < tD:                                    # before page, issues, code panel
            if t < tC:
                sc = scroll_at(t, tB, DI, b_scrolls)
            else:
                sc = b_scrolls[-1] * (1 - ease((t - tC) / 0.5))
            _page(ctx, before, sc)
            ctx.save()
            ctx.rectangle(VX, VY, VW, VH)
            ctx.clip()
            for i, (box, lab) in enumerate(issues):
                lt = t - tB - i * DI
                if lt > 0.35:
                    _ring(ctx, box, sc, RED, ease((lt - 0.35) / 0.3), alpha=1.0 if lt < DI else 0.55)
            ctx.restore()
            for i, (box, lab) in enumerate(issues):
                lt = t - tB - i * DI
                if 0.5 < lt < DI and t < tC:
                    _label(ctx, box, sc, lab, RED, pop_scale(lt - 0.5, 0.25))
            if t >= tC:                               # code panel slides up and types the CSS
                ct = t - tC
                ph = 600
                py = VY + VH - ph * ease(ct / 0.3)
                ctx.save()
                ctx.rectangle(VX, VY, VW, VH)
                ctx.clip()
                rrect(ctx, VX, py, VW, ph + 40, 30)
                ctx.set_source_rgba(0.05, 0.06, 0.09, 0.97)
                ctx.fill()
                for k, c in enumerate(((1, 0.37, 0.34), (1, 0.75, 0.2), (0.3, 0.8, 0.35))):
                    ctx.new_path()
                    ctx.arc(VX + 40 + k * 34, py + 36, 10, 0, 2 * math.pi)
                    ctx.set_source_rgb(*c)
                    ctx.fill()
                text(ctx, "style.css", VX + 160, py + 46, 30, col=(0.6, 0.63, 0.7), bold=False, font=MONO,
                     align="left")
                shown = int(n_chars * max(0.0, min(1.0, (ct - 0.3) / 2.0)))
                y = py + 110
                for line in css:
                    part = line[:max(0, shown)]
                    shown -= len(line)
                    if ":" in part and not part.rstrip().endswith("{"):
                        prop, val = part.split(":", 1)
                        text(ctx, prop + ":", VX + 40, y, 36, col=(0.5, 0.75, 1), font=MONO, align="left",
                             bold=False)
                        ctx.select_font_face(MONO, 0, 0)
                        ctx.set_font_size(36)
                        dx = ctx.text_extents(prop + ":").x_advance
                        text(ctx, val, VX + 40 + dx, y, 36, col=(1, 0.66, 0.4), font=MONO, align="left",
                             bold=False)
                    else:
                        text(ctx, part, VX + 40, y, 36, col=(0.95, 0.95, 0.98), font=MONO, align="left",
                             bold=False)
                    y += 50
                ctx.restore()
        elif t < tE:                                  # wipe: the redesign sweeps in from the top
            p = ease((t - tD) / (DW * 0.85))
            edge = VY + VH * p
            _page(ctx, before, 0, edge, VY + VH)
            _page(ctx, after, 0, VY, edge)
            if p < 1:
                ctx.save()
                ctx.rectangle(VX, VY, VW, VH)
                ctx.clip()
                for k, a in ((26, 0.18), (12, 0.35), (4, 1.0)):
                    ctx.rectangle(VX, edge - k / 2, VW, k)
                    ctx.set_source_rgba(0.6, 0.85, 1, a)
                    ctx.fill()
                ctx.restore()
        else:                                         # after page with the fixes
            sc = scroll_at(t, tE, DF, a_scrolls) if t < tF else a_scrolls[-1] * (1 - ease((t - tF) / 0.8))
            _page(ctx, after, sc)
            ctx.save()
            ctx.rectangle(VX, VY, VW, VH)
            ctx.clip()
            for i, (box, lab) in enumerate(fixes):
                lt = t - tE - i * DF
                if lt > 0.35 and t < tF:
                    _ring(ctx, box, sc, GREEN, ease((lt - 0.35) / 0.3), alpha=1.0 if lt < DF else 0.5)
            ctx.restore()
            for i, (box, lab) in enumerate(fixes):
                lt = t - tE - i * DF
                if 0.5 < lt < DF and t < tF:
                    _label(ctx, box, sc, lab, (0.13, 0.62, 0.33), pop_scale(lt - 0.5, 0.25))
            if t >= tF:
                rrect(ctx, VX + 40, VY + VH - 150, VW - 80, 110, 30)
                ctx.set_source_rgba(0.05, 0.06, 0.09, 0.92)
                ctx.fill()
                text(ctx, "comment a website type ↓", W / 2, VY + VH - 100, 40, col=YEL)
                text(ctx, f"new makeover every day · follow for #{ep + 1}", W / 2, VY + VH - 56, 32,
                     col=(0.85, 0.85, 0.9), bold=False)
        v.emit()
    v.close()
    title = rng.choice(TITLES).format(what=meta["what"], sb=sb, ep=ep)
    return {
        "length_s": round(dur, 1),
        "params": {"site": sid, "ep": ep, "score": [sb, sa]},
        "title": title[:100],
        "description_extra": ("The 'before' site is a made-up example I built to show common web design "
                              "mistakes; the 'after' is a real HTML/CSS redesign. Which kind of website "
                              "should I fix next? Tell me in the comments."),
        "tags": ["web design", "web development", "css", "html", "ui design", "website redesign", "frontend",
                 "coding", "ux", "before and after"],
        "hashtags": "#shorts #webdesign #webdevelopment #css #coding #uidesign",
    }
