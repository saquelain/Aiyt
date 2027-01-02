"""3D explainer Shorts with a narrator, in the style of the "what if" 3D-animation niche (01-02; research in
reports/research-2027-01-02-explainer.md): a full-screen 3D scene for every line, the narration in a calm
voice, small word-by-word subtitles, and for number stories a big counter at the top. Our own topics and
our own models only; never a topic Zack D. Films (or anyone) has already made as a Short.

Pieces:
- narration: Kokoro-82M (Apache-2.0) via shortsgen/explain/tts.py, word times from Whisper (base.en);
- 3D: real Blender (Cycles, 8 samples, fast denoise, 720x1280, upscaled), one script per topic
  (shortsgen/explain/<topic>_scene.py), shots rendered in ~40-frame chunks on 4 processes, cached in
  out/explain/<topic>/<key>/;
- overlay and sound here: counter, subtitles, whooshes on cuts, ticks while the counter runs.

Setup once per session:
  bpy: /home/user/bvenv (see the marble_music format)
  TTS: python3 -m venv /home/user/tts/venv && /home/user/tts/venv/bin/pip install kokoro-onnx soundfile scipy
       faster-whisper; then download onnx/model.onnx and voices/<voice>.bin from
       huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX into /home/user/tts (make prints the commands)
  Earth map: NASA "Land ocean ice 2048" (public domain) from upload.wikimedia.org, fetched into out/explain/tex
"""
import hashlib
import json
import math
import os
import subprocess
import wave
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from PIL import Image

from .. import sound
from ..canvas import Video, W, H, text
from ._look import FONT, GOLD, WHITE

FPS = 24
BPY = os.environ.get("BPY", "/home/user/bvenv/bin/python")
TTS_PY = os.environ.get("TTS_PY", "/home/user/tts/venv/bin/python")
HERE = os.path.dirname(__file__)
EXPL = os.path.join(HERE, "..", "explain")
GAP = 0.22                       # seconds between two lines
TEX = "out/explain/tex/Land_ocean_ice_2048.jpg"
TEX_URL = "https://upload.wikimedia.org/wikipedia/commons/c/cd/Land_ocean_ice_2048.jpg"
HF = "https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX/resolve/main"

# A topic: lines (what is said, what the subtitle shows), shots (scene, the lines it covers, how the stack
# grows, what the counter says). "h" is the stack height in metres at the start and end of the shot.
TOPICS = {
    "phones": {
        "scene": "phones_scene.py",
        "title": "What if you stacked every phone sold in one year? 📱",
        "voice": "am_michael", "speed": 1.1,
        "lines": [
            ("What if you stacked every smartphone sold in one year?",
             "What if you stacked every smartphone sold in one year?"),
            ("One phone is about eight millimetres thick.", "One phone is about 8 mm thick."),
            ("Two hundred and twenty phones, and the stack is taller than you.",
             "220 phones, and the stack is taller than you."),
            ("Nine thousand, and it towers over the [[kˈʊtʊb mɪnˈɑːɹ]].", "9,000, and it towers over the Qutub Minar."),
            ("A hundred thousand, and it's as tall as the Burj Khalifa.",
             "100,000, and it's as tall as the Burj Khalifa."),
            ("One point one million phones, and it's taller than Mount Everest.",
             "1.1 million phones, and it's taller than Mount Everest."),
            ("Fifty two million, and it reaches the International Space Station.",
             "52 million, and it reaches the International Space Station."),
            ("In 2025, India alone bought a hundred and fifty two million phones. That stack would be twelve "
             "hundred kilometres tall.",
             "In 2025, India alone bought 152 million phones. That stack would be 1,200 km tall."),
            ("But the whole world bought one point two six billion.", "But the whole world bought 1.26 billion."),
            ("That's a tower over ten thousand kilometres high. Taller than the distance to the centre of the Earth.",
             "That's a tower over 10,000 km high. Taller than the distance to the centre of the Earth."),
            ("How many phones have you owned? Tell me in the comments.",
             "How many phones have you owned? Tell me in the comments."),
        ],
        # per shot: scene, lines, h0, h1, grow window, counter label at the end, extra job keys
        "shots": [
            dict(name="desk", shot="desk", lines=[0, 1], h=(0.008, 0.008), counter_from=1),
            dict(name="person", shot="person", lines=[2], h=(0.008, 1.76), grow=(0.05, 0.8), label="TALLER THAN YOU"),
            dict(name="qutub", shot="qutub", lines=[3], h=(1.76, 72.5), grow=(0.0, 0.75), label="QUTUB MINAR"),
            dict(name="burj", shot="burj", lines=[4], h=(72.5, 828), grow=(0.0, 0.75), label="BURJ KHALIFA"),
            dict(name="everest", shot="everest", lines=[5], h=(828, 8849), grow=(0.0, 0.75), label="MOUNT EVEREST"),
            dict(name="orbit", shot="orbit", lines=[6], h=(8849, 420e3), grow=(0.0, 0.75), label="SPACE STATION"),
            dict(name="india", shot="globe", lines=[7], h=(420e3, 1.216e6), grow=(0.05, 0.6), label="INDIA, 2025"),
            dict(name="world", shot="globe", lines=[8, 9], h=(1.216e6, 10.08e6), grow=(0.05, 0.55), cut=1,
                 label="THE WHOLE WORLD, 2025", note="EARTH'S RADIUS: 6,371 km"),
            dict(name="end", shot="desk", lines=[10], h=(0.008, 0.008), end=True, counter=False),
        ],
        "unit": 0.008,
        "noun": "PHONES",
        "description": ("If you stacked every smartphone sold in one year, how high would it go? One phone is "
                        "about 8 mm thick: 220 are taller than you, 9,063 reach the top of the Qutub Minar "
                        "(72.5 m), 103,500 the Burj Khalifa (828 m), 1.1 million pass Mount Everest (8,849 m) and "
                        "52 million reach the Space Station (~420 km). India bought 152 million smartphones in "
                        "2025 (IDC): 1,216 km. The world bought 1.26 billion (IDC, preliminary): 10,080 km, more "
                        "than the 6,371 km to the centre of the Earth.\n\nSources: IDC Worldwide Quarterly Mobile "
                        "Phone Tracker (January 2026), IDC India (February 2026). The stack is drawn wider than "
                        "it is so it can be seen; the heights are to scale. 3D: our own models in Blender. Earth "
                        "map: NASA (public domain). Voice: Kokoro (open model)."),
        "tags": ["what if", "3d animation", "smartphone", "facts", "science", "space", "india",
                 "qutub minar", "burj khalifa", "everest"],
    },
}


def _fmt_count(n):
    return f"{int(round(n)):,}"


def _fmt_h(h):
    if h < 1:
        return f"{h * 1000:.0f} mm"
    if h < 100:
        return f"{h:.2f} m" if h < 10 else f"{h:.1f} m"
    if h < 10000:
        return f"{h:,.0f} m"
    return f"{h / 1000:,.0f} km"


def _setup_check():
    missing = []
    if not os.path.exists(BPY):
        missing.append("bpy venv: python3.11 -m venv /home/user/bvenv && /home/user/bvenv/bin/pip install bpy")
    if not os.path.exists(TTS_PY):
        missing.append("TTS venv: python3 -m venv /home/user/tts/venv && /home/user/tts/venv/bin/pip install "
                       "kokoro-onnx soundfile scipy faster-whisper")
    if not os.path.exists("/home/user/tts/onnx/model.onnx"):
        missing.append(f"mkdir -p /home/user/tts/onnx && curl -L -o /home/user/tts/onnx/model.onnx {HF}/onnx/model.onnx")
    if missing:
        raise SystemExit("explainer setup missing:\n  " + "\n  ".join(missing))
    if not os.path.exists(TEX):
        os.makedirs(os.path.dirname(TEX), exist_ok=True)
        subprocess.run(["curl", "-sL", "-A", "Mozilla/5.0 (shorts generator)", "-o", TEX, TEX_URL], check=True)


def _voice(topic, d):
    t = TOPICS[topic]
    vb = f"/home/user/tts/voices/{t['voice']}.bin"
    if not os.path.exists(vb):
        subprocess.run(["curl", "-sL", "-o", vb, f"{HF}/voices/{t['voice']}.bin"], check=True)
        if os.path.exists("/home/user/tts/voices.npz"):
            os.remove("/home/user/tts/voices.npz")
    if not os.path.exists(f"{d}/lines.json"):
        job = {"voice": t["voice"], "speed": t["speed"], "lines": [s for s, _ in t["lines"]], "out": d}
        json.dump(job, open(f"{d}/tts_job.json", "w"))
        subprocess.run([TTS_PY, os.path.join(EXPL, "tts.py"), f"{d}/tts_job.json"], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return json.load(open(f"{d}/lines.json"))


def _read_wav(p):
    with wave.open(p) as w:
        return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768


def _chunks(show, words, t0, dur):
    """Subtitle chunks of up to 3 words from our own text, timed along Whisper's words by character share."""
    toks = show.split()
    heard = [(w, a, b) for w, a, b in words if w]
    if not heard:
        heard = [(show, 0.0, dur)]
    # a timeline of (character fraction, time) from the heard words
    tot = sum(len(w) for w, _, _ in heard)
    pts, c = [(0.0, heard[0][1])], 0
    for w, a, b in heard:
        c += len(w)
        pts.append((c / tot, b))
    fr = np.array([p[0] for p in pts])
    tm = np.array([p[1] for p in pts])
    out, cur, start_c = [], [], 0
    total = sum(len(x) for x in toks)
    acc = 0
    for i, tk in enumerate(toks):
        if not cur:
            start_c = acc
        cur.append(tk)
        acc += len(tk)
        brk = len(cur) == 3 or tk[-1] in ",.?!" or i == len(toks) - 1
        if brk:
            a = float(np.interp(start_c / total, fr, tm))
            out.append((t0 + a, " ".join(cur)))
            cur = []
    return out


def _render(topic, shots, d, samples, procs, res):
    t = TOPICS[topic]
    scene = os.path.join(EXPL, t["scene"])
    jobs = []
    for s in shots:
        n = s["n"]
        todo = [i for i in range(n) if not os.path.exists(f"{d}/{s['name']}_{i:04d}.png")]
        if not todo:
            continue
        size = 36
        runs = []
        for i in todo:
            if runs and i == runs[-1][1] + 1 and i - runs[-1][0] < size:
                runs[-1][1] = i
            else:
                runs.append([i, i])
        for a, b in runs:
            job = dict(shot=s["shot"], name=s["name"], n=n, fps=FPS, res=res, samples=samples, threads=1,
                       out=d, tex=os.path.abspath(TEX), first=a, last=b, h0=s["h"][0], h1=s["h"][1],
                       grow=list(s.get("grow", (0.1, 0.9))), cut=s.get("cut", 0), end=s.get("end", False))
            p = f"{d}/job_{s['name']}_{a:04d}.json"
            json.dump(job, open(p, "w"))
            jobs.append(p)
    print(f"explainer: {len(jobs)} render chunks on {procs} processes", flush=True)

    def run(p):
        r = subprocess.run([BPY, scene, p], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
        if r.returncode:
            raise SystemExit(f"explainer: Blender failed on {p}:\n{r.stderr[-1500:]}")
    with ThreadPoolExecutor(int(procs)) as ex:
        list(ex.map(run, jobs))
    # the heights per frame (every chunk writes the whole shot's curve)
    for s in shots:
        if not os.path.exists(f"{d}/{s['name']}_h.json"):
            job = dict(shot=s["shot"], name=s["name"], n=s["n"], fps=FPS, res=res, samples=1, threads=1, out=d,
                       tex=os.path.abspath(TEX), first=0, last=-1, h0=s["h"][0], h1=s["h"][1], dry=1,
                       grow=list(s.get("grow", (0.1, 0.9))), cut=s.get("cut", 0), end=s.get("end", False))
            json.dump(job, open(f"{d}/job_{s['name']}_h.json", "w"))
            run(f"{d}/job_{s['name']}_h.json")


def make(out, seed, topic="phones", samples=8, procs=4, res="720,1280", only=None, **_):
    _setup_check()
    t = TOPICS[topic]
    samples, procs = int(samples), int(procs)
    res = [int(x) for x in str(res).split(",")]
    key = hashlib.sha1((open(os.path.join(EXPL, t["scene"])).read() + json.dumps(t, sort_keys=True, default=str)
                        + str(samples) + str(res)).encode()).hexdigest()[:10]
    d = os.path.abspath(f"out/explain/{topic}/{key}")
    vd = os.path.abspath(f"out/explain/{topic}/voice_" + hashlib.sha1(json.dumps(
        [t["voice"], t["speed"], [s for s, _ in t["lines"]]]).encode()).hexdigest()[:8])
    os.makedirs(d, exist_ok=True)
    os.makedirs(vd, exist_ok=True)
    lines = _voice(topic, vd)
    # timeline: every line starts after the last one plus a gap; a shot lasts as long as its lines
    starts, tcur = [], 0.35
    for ln in lines:
        starts.append(tcur)
        tcur += ln["dur"] + GAP
    end_t = tcur + 0.8
    shots = []
    for s in t["shots"]:
        a = starts[s["lines"][0]] if s["lines"][0] > 0 else 0.0
        nxt = [x for x in t["shots"] if x["lines"][0] > s["lines"][-1]]
        b = starts[nxt[0]["lines"][0]] if nxt else end_t
        shots.append(dict(s, t0=a, t1=b, n=int(round((b - a) * FPS))))
    nfr = sum(s["n"] for s in shots)
    lo, hi = (int(x) for x in only.split(",")) if only else (0, nfr)
    if only:                     # render just what the asked frames need
        want, f0 = [], 0
        for s in shots:
            if f0 + s["n"] > lo and f0 < hi:
                want.append(s)
            f0 += s["n"]
        _render(topic, want, d, samples, procs, res)
    else:
        _render(topic, shots, d, samples, procs, res)
    # sound: the narration, a whoosh on every cut, ticks while the counter climbs, a low hit on each landmark
    dur = nfr / FPS
    mix = sound.Mix(dur + 0.5)
    for i, ln in enumerate(lines):
        mix.add(starts[i], _read_wav(f"{vd}/line{i}.wav") * 0.9)
    f0 = 0
    hs = {}
    for k, s in enumerate(shots):
        hs[s["name"]] = {int(a): b for a, b in json.load(open(f"{d}/{s['name']}_h.json")).items()}
        if k:
            mix.add(s["t0"] - 0.18, sound.whoosh(0.45, 0.16, seed=k))
        g = s.get("grow")
        if g and s["h"][0] != s["h"][1]:
            ga, gb = s["t0"] + g[0] * (s["t1"] - s["t0"]), s["t0"] + g[1] * (s["t1"] - s["t0"])
            tt = ga
            while tt < gb:
                mix.add(tt, sound.tick(0.05))
                tt += 0.07
            mix.add(gb, sound.kick(0.35))
    if shots[0]["shot"] == "desk":
        tt = np.arange(int(sound.SR * 0.12)) / sound.SR
        knock = (np.random.default_rng(1).normal(0, 1, len(tt)) * np.exp(-tt * 70) * 0.5
                 + np.sin(2 * np.pi * 180 * tt) * np.exp(-tt * 40))
        mix.add(0.55, 0.35 * knock)
    tail = np.arange(int(sound.SR * dur)) / sound.SR
    mix.buf[: len(tail)] += 0.018 * (np.sin(2 * np.pi * 55 * tail) + 0.5 * np.sin(2 * np.pi * 82.4 * tail))
    wav = out[:-4] + ".wav"
    mix.write(wav)
    # subtitles
    subs = []
    for i, ln in enumerate(lines):
        ch = _chunks(t["lines"][i][1], ln["words"], starts[i], ln["dur"])
        for j, (a, txt) in enumerate(ch):
            b = ch[j + 1][0] if j + 1 < len(ch) else starts[i] + ln["dur"] + 0.1
            subs.append((a, b, txt))
    v = Video(out, wav, FPS)
    ctx = v.ctx
    buf = np.ndarray((H, W, 4), np.uint8, v.surf.get_data())
    fi = 0
    for s in shots:
        for i in range(s["n"]):
            if not (lo <= fi < hi):
                v.emit()
                fi += 1
                continue
            im = Image.open(f"{d}/{s['name']}_{i:04d}.png").convert("RGB").resize((W, H), Image.LANCZOS)
            arr = np.asarray(im)
            buf[..., 0] = arr[..., 2]
            buf[..., 1] = arr[..., 1]
            buf[..., 2] = arr[..., 0]
            buf[..., 3] = 255
            v.surf.mark_dirty()
            tnow = fi / FPS
            h = hs[s["name"]].get(i, s["h"][1])
            show_counter = s.get("counter", True) and tnow >= starts[s.get("counter_from", s["lines"][0])] - 0.1
            if show_counter:
                n = h / t["unit"]
                text(ctx, f"{_fmt_count(n)} {t['noun'] if round(n) != 1 else 'PHONE'}", W / 2, 250, 52,
                     col=WHITE, font=FONT, outline=7)
                text(ctx, _fmt_h(h), W / 2, 390, 136, col=GOLD, font=FONT, outline=10)
                done = abs(h - s["h"][1]) / max(1e-9, s["h"][1]) < 1e-3
                if done and s.get("label"):
                    text(ctx, s["label"], W / 2, 470, 50, col=WHITE, font=FONT, outline=7)
                    if s.get("note"):
                        text(ctx, s["note"], W / 2, 530, 38, col=(0.55, 0.85, 1.0), font=FONT, outline=6)
            for a, b, txt in subs:
                if a <= tnow < b:
                    text(ctx, txt, W / 2, 1330, 62, col=WHITE, font=FONT, outline=9)
            v.emit()
            fi += 1
    v.close()
    os.remove(wav)
    return {
        "length_s": round(nfr / FPS, 2),
        "params": {"topic": topic, "frames_dir": key, "voice": t["voice"]},
        "title": t["title"],
        "description_extra": t["description"],
        "tags": t["tags"],
        "hashtags": "#shorts #whatif #3danimation",
    }
