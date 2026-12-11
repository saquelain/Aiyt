"""Website Makeover: a badly designed (made-up) website is reviewed on a phone, its problems
get highlighted and the score drops, the redesign's real code types itself, a sparkle wipe
reveals the new site built with Aceternity UI, the fixes get checked and the score climbs.
Original background music from sound.song.

Video is rendered by a React stage (shortsgen/web/stage: Vite + Tailwind + Motion + Aceternity
UI components fetched from Aceternity's registry at build time, Tabler icons, Simple Icons
logos), captured frame by frame with Playwright's fake clock (stage/capture.mjs).

Each site: shortsgen/web/sites/<id>/before.html (deliberately bad; {{IconName:size}} for
Tabler icons, no emoji) + site.json ({"what", "issues": [[selector, label]] x4,
"fixes": [[selector, label]] x3, "code", "filename", "score": [before, after]}) and its
redesign as a React page in stage/src/sites/<id>.tsx, registered in stage/src/sites/index.ts.
The format picks the next episode number and a site that hasn't aired (no repeats).
All sites are fictional: never review or copy a real business's website."""
import json
import os
import random
import subprocess

from .. import sound

HERE = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.normpath(os.path.join(HERE, "..", "web"))
SITES = os.path.join(WEB, "sites")
STAGE = os.path.join(WEB, "stage")

TITLES = [
    "Rating this {what}: {sb}/10… so I rebuilt it 🔥 | Website Makeover #{ep}",
    "This {what} hurts my eyes 😖 so I redesigned it | Website Makeover #{ep}",
    "Rate this {what} 1-10 👇 then watch the redesign | Website Makeover #{ep}",
]


def _aired(manifest="manifest.jsonl"):
    if not os.path.exists(manifest):
        return []
    rows = [json.loads(line) for line in open(manifest) if line.strip()]
    return [r["params"]["site"] for r in rows if r.get("format") == "web_makeover" and r.get("video_id")]


def _run(cmd, what):
    r = subprocess.run(cmd, cwd=STAGE, capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(f"web_makeover: {what} failed:\n{(r.stdout + r.stderr)[-2000:]}")
    return r.stdout


def _newest(path):
    return max(os.path.getmtime(os.path.join(d, f)) for d, _, fs in os.walk(path) for f in fs)


def ensure_stage():
    """npm ci once per machine, and rebuild dist/ whenever the stage source is newer."""
    if not os.path.isdir(os.path.join(STAGE, "node_modules")):
        _run(["npm", "ci", "--no-audit", "--no-fund"], "npm ci")
    dist = os.path.join(STAGE, "dist", "index.html")
    src = max(_newest(os.path.join(STAGE, "src")), os.path.getmtime(os.path.join(STAGE, "index.html")))
    if not os.path.exists(dist) or os.path.getmtime(dist) < src or not os.path.isdir(os.path.join(STAGE, "public", "img")):
        _run(["npm", "run", "build"], "stage build (fetches Aceternity components and Unsplash photos: needs ui.aceternity.com, images.unsplash.com)")


def make(out, seed=1, **opts):
    rng = random.Random(seed)
    aired = _aired()
    sites = sorted(d for d in os.listdir(SITES) if os.path.exists(os.path.join(SITES, d, "site.json")))
    fresh = [s for s in sites if s not in aired]
    if not opts.get("site") and not fresh:
        raise SystemExit("web_makeover: every site has aired; build new ones (see this module's docstring)")
    sid = opts.get("site") or rng.choice(fresh)
    if sid in aired:
        raise SystemExit(f"web_makeover: site {sid!r} already aired; pick another")
    meta = json.load(open(os.path.join(SITES, sid, "site.json")))
    ep = int(opts.get("ep", len(aired) + 1))
    sb, sa = meta["score"]
    issues, fixes = meta["issues"], meta["fixes"]

    fps = 30
    tB, DI, DC, DW, DF, DE = 1.2, 1.45, 2.6, 1.0, 1.45, 2.4
    tC = tB + len(issues) * DI
    tD = tC + DC
    tE = tD + DW
    tF = tE + len(fixes) * DF
    dur = round(tF + DE, 2)
    times = dict(tB=tB, DI=DI, tC=tC, DC=DC, tD=tD, DW=DW, tE=tE, DF=DF, tF=tF, dur=dur)

    base = os.path.abspath(out[:-4])
    episode = dict(ep=ep, site=sid, before_html=open(os.path.join(SITES, sid, "before.html")).read(),
                   issues=issues, fixes=fixes, code=meta["code"], filename=meta["filename"],
                   score=[sb, sa], fps=fps, times=times, seed=seed)
    with open(base + ".ep.json", "w") as f:
        json.dump(episode, f, ensure_ascii=False)
    ensure_stage()
    _run(["node", "capture.mjs", base + ".ep.json", base + ".video.mp4"], "frame capture")

    mix = sound.Mix(dur)
    mix.add(0, sound.song(dur, seed=seed, bpm=104, vol=0.8))
    for i in range(len(issues)):
        mix.add(tB + i * DI + 0.3, sound.whoosh(0.25, 0.18, seed + i))
        mix.add(tB + i * DI + 0.5, sound.pop(0.35))
    n_chars = len(meta["code"])
    for j in range(0, n_chars, 4):
        mix.add(tC + 0.3 + 2.0 * j / n_chars, sound.tick(0.16))
    mix.add(tD, sound.whoosh(0.6, 0.45, seed))
    mix.add(tD + 0.8, sound.win(0.35))
    for i in range(len(fixes)):
        mix.add(tE + i * DF + 0.35, sound.ding(880 * 1.122 ** i, 0.3))
    mix.add(tF, sound.pop(0.4))
    mix.write(base + ".wav")
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", base + ".video.mp4", "-i", base + ".wav",
                        "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", out])
    if r.returncode:
        raise SystemExit("web_makeover: mux failed")

    title = rng.choice(TITLES).format(what=meta["what"], sb=sb, ep=ep)
    return {
        "length_s": dur,
        "params": {"site": sid, "ep": ep, "score": [sb, sa], "engine": "aceternity"},
        "title": title[:100],
        "description_extra": ("The 'before' site is a made-up example I built to show common web design mistakes; "
                              "the 'after' is a real React redesign using Aceternity UI components, Tabler icons "
                              "and Tailwind CSS. Own a small business website? Comment its address and I may redesign it "
                              "for free in a future episode (only submit a site you own or run)."),
        "tags": ["web design", "web development", "aceternity ui", "react", "tailwind css", "ui design",
                 "website redesign", "frontend", "coding", "before and after"],
        "hashtags": "#shorts #webdesign #webdevelopment #react #tailwindcss #uidesign",
    }
