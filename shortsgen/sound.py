"""Synthesized sound effects and background beats, mixed into one WAV."""
import wave

import numpy as np

SR = 44100
PENTA = [261.63, 293.66, 329.63, 392.00, 440.00]


def _t(dur):
    return np.arange(int(SR * dur)) / SR


def tone(freq, dur=0.3, vol=0.4, decay=8, harmonics=(1, 0.3, 0.1)):
    t = _t(dur)
    w = sum(a * np.sin(2 * np.pi * freq * (i + 1) * t) for i, a in enumerate(harmonics))
    return vol * w * np.exp(-t * decay) * np.minimum(1, t * 400)


def tick(vol=0.35):
    t = _t(0.05)
    return vol * np.sin(2 * np.pi * 1800 * t) * np.exp(-t * 120)


def pop(vol=0.4):
    t = _t(0.12)
    f = 900 * np.exp(-t * 25) + 200
    return vol * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 30)


def ding(freq=1046.5, vol=0.45):
    return tone(freq, 1.2, vol, decay=3.5, harmonics=(1, 0.5, 0.25, 0.12))


def win(vol=0.4):
    out = np.zeros(int(SR * 1.4))
    for j, f in enumerate((523.25, 659.25, 783.99, 1046.5)):
        c = tone(f, 1.0, vol, decay=4, harmonics=(1, 0.4, 0.2))
        i = int(j * 0.09 * SR)
        out[i:i + len(c)] += c[: len(out) - i]
    return out


def buzz(vol=0.3):
    t = _t(0.35)
    return vol * np.sign(np.sin(2 * np.pi * 110 * t)) * np.exp(-t * 6)


def whoosh(dur=0.4, vol=0.25, seed=0):
    t = _t(dur)
    n = np.random.default_rng(seed).normal(0, 1, len(t))
    env = np.sin(np.pi * t / dur) ** 2
    # crude band-limit: moving average
    k = 12
    n = np.convolve(n, np.ones(k) / k, mode="same")
    return vol * n * env * 3


def kick(vol=0.6):
    t = _t(0.25)
    f = 120 * np.exp(-t * 30) + 45
    return vol * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 12)


def hat(vol=0.12, seed=0):
    t = _t(0.05)
    return vol * np.random.default_rng(seed).normal(0, 1, len(t)) * np.exp(-t * 90)


def beat(duration, bpm=110, seed=0, root=None, vol=1.0):
    """A simple loopable lo-fi beat: kick, hats and a pentatonic bass line."""
    rng = np.random.default_rng(seed)
    root = root or float(rng.choice([55.0, 61.74, 65.41, 73.42]))
    step = 60 / bpm / 2          # eighth notes
    out = np.zeros(int(SR * (duration + 1)))
    bass_pat = rng.choice([0, 0, 2, 3, 4], size=8)
    n = int(duration / step)
    for i in range(n):
        t0 = i * step
        if i % 4 == 0:
            _add(out, t0, kick(0.5 * vol))
        _add(out, t0, hat(0.06 * vol, seed=i))
        if i % 2 == 0:
            f = root * PENTA[bass_pat[(i // 2) % 8]] / PENTA[0]
            _add(out, t0, tone(f, step * 1.8, 0.22 * vol, decay=5, harmonics=(1, 0.5, 0.2)))
    return out[: int(SR * duration)]


def _add(buf, start, clip):
    i = int(start * SR)
    if i >= len(buf) or i + len(clip) <= 0:
        return
    j = min(len(buf), i + len(clip))
    buf[max(0, i):j] += clip[max(0, -i): j - i]


class Mix:
    def __init__(self, duration):
        self.buf = np.zeros(int(SR * duration))

    def add(self, t, clip):
        _add(self.buf, t, clip)

    def write(self, path):
        b = self.buf
        peak = np.max(np.abs(b)) or 1
        b = np.tanh(b / peak * 1.4) * 0.85
        with wave.open(path, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes((b * 32767).astype(np.int16).tobytes())


# chord progressions as scale degrees in a major key (semitones of each chord's root)
PROGRESSIONS = [(0, 7, 9, 5), (9, 5, 0, 7), (0, 9, 5, 7), (5, 7, 9, 9), (0, 4, 9, 5)]
MAJOR = {0: (0, 4, 7), 5: (0, 4, 7), 7: (0, 4, 7), 9: (0, 3, 7), 4: (0, 3, 7), 2: (0, 3, 7)}


def song(duration, seed=0, bpm=100, vol=1.0):
    """An original, upbeat background track (no samples): soft chord pads, a plucked
    arpeggio and a light beat. Different key, progression and pattern per seed."""
    rng = np.random.default_rng(seed)
    key = 220.0 * 2 ** (int(rng.integers(0, 7)) / 12)          # A3..E4
    prog = PROGRESSIONS[int(rng.integers(len(PROGRESSIONS)))]
    pattern = rng.permutation([0, 1, 2, 3, 2, 1, 3, 0])
    beat_s = 60 / bpm
    bar = 4 * beat_s
    out = np.zeros(int(SR * (duration + 2)))
    t_bar = _t(bar + 0.3)
    n_bars = int(np.ceil(duration / bar))
    for b in range(n_bars):
        root = prog[b % 4]
        f0 = key * 2 ** (root / 12)
        notes = [f0 * 2 ** (iv / 12) for iv in MAJOR[root]]
        # pad: three detuned sines with a slow swell
        env = np.minimum(1, t_bar / 0.25) * np.exp(-t_bar * 0.6)
        pad = sum(np.sin(2 * np.pi * f * t_bar) + 0.5 * np.sin(2 * np.pi * f * 1.003 * t_bar) for f in notes)
        _add(out, b * bar, 0.05 * vol * pad * env)
        _add(out, b * bar, tone(f0 / 2, bar * 0.9, 0.22 * vol, decay=1.2, harmonics=(1, 0.4)))   # bass
        arp = notes + [notes[0] * 2]
        for i in range(8):                                                   # eighth-note pluck
            f = arp[pattern[i]] * 2
            _add(out, b * bar + i * beat_s / 2, tone(f, 0.35, 0.11 * vol, decay=9, harmonics=(1, 0.25, 0.08)))
    _add(out, 0, beat(duration, bpm=bpm, seed=seed, root=key / 4, vol=0.55 * vol))
    return out[: int(SR * duration)]


# --- richer timbres for the satisfying formats -------------------------------------------

def mallet(freq, dur=0.6, vol=0.4):
    """Marimba-like note: fundamental plus the bar's 4th and 10th partials, which die fast."""
    t = _t(dur)
    w = (np.sin(2 * np.pi * freq * t) * np.exp(-t * 6)
         + 0.35 * np.sin(2 * np.pi * freq * 3.93 * t) * np.exp(-t * 22)
         + 0.12 * np.sin(2 * np.pi * freq * 9.54 * t) * np.exp(-t * 45))
    return vol * w * np.minimum(1, t * 900)


def bell(freq, dur=2.2, vol=0.4):
    """Glassy bell: inharmonic partials with long, staggered decays."""
    t = _t(dur)
    parts = ((1, 1.0, 1.6), (2.0, 0.45, 2.4), (2.76, 0.4, 3.2), (5.4, 0.2, 5.5), (8.9, 0.1, 9))
    w = sum(a * np.sin(2 * np.pi * freq * m * t) * np.exp(-t * d) for m, a, d in parts)
    return vol * w * np.minimum(1, t * 1500) / 1.6


def shatter(vol=0.25, seed=0):
    """Short glassy crackle: bright, high-passed noise grains."""
    rng = np.random.default_rng(seed)
    out = np.zeros(int(SR * 0.5))
    for _ in range(14):
        g = rng.normal(0, 1, int(SR * rng.uniform(0.01, 0.04)))
        g = np.diff(g, prepend=0) * np.exp(-np.arange(len(g)) / (SR * 0.008))    # high-pass + fast decay
        _add(out, rng.uniform(0, 0.18), g * rng.uniform(0.3, 1))
    return vol * out / (np.max(np.abs(out)) or 1)


def reverb(buf, seconds=1.6, wet=0.22, seed=7):
    """Room reverb: convolve with exponentially decaying, slightly low-passed noise (FFT)."""
    n = int(SR * seconds)
    ir = np.random.default_rng(seed).normal(0, 1, n) * np.exp(-np.arange(n) / (SR * seconds / 6.5))
    ir = np.convolve(ir, np.ones(6) / 6, mode="same")
    ir /= np.sqrt(np.sum(ir ** 2))
    m = len(buf) + n
    size = 1 << (m - 1).bit_length()
    wetbuf = np.fft.irfft(np.fft.rfft(buf, size) * np.fft.rfft(ir, size), size)[: len(buf)]
    return buf + wet * wetbuf * (np.max(np.abs(buf)) / (np.max(np.abs(wetbuf)) or 1))


# The six instruments of the owner's marble game "Fall in Tune" (js/sound.js, ported 12-30 for sub_race):
# each note is a few pure partials that die away at their own pace, plus the short knock of the marble.
# [ratio above the note, level, ring time in s]
BODY = {
    "glass": dict(t=[(1, 1, .95), (2.01, .42, .6), (3.02, .2, .34), (5.43, .16, .12)], knock=(.10, 5200, .006), len=2.2, vol=.8),
    "xylo": dict(t=[(1, 1, .42), (3.98, .4, .13), (9.2, .16, .05)], knock=(.34, 1900, .011), len=1.5, vol=1.05),
    "bell": dict(t=[(1, 1, 1.25), (2, .5, .8), (2.41, .2, .6), (3.02, .3, .42), (4.23, .2, .22), (5.45, .12, .12)],
                 knock=(.12, 3800, .006), len=2.6, vol=.66),
    "drum": dict(t=[(1, 1, .2), (1.59, .5, .11), (2.14, .32, .08), (2.92, .16, .05)], knock=(.55, 1300, .018), len=.8,
                 vol=1.25, bend=.16),
    "tongue": dict(t=[(1, 1, 1.05), (2, .34, .55), (3, .13, .3), (4.97, .05, .1)], knock=(.14, 900, .012), len=2.4, vol=.95),
    "crystal": dict(t=[(1, .8, 1.3), (1.0035, .5, 1.3), (2.004, .3, .9), (4.1, .2, .34), (6.75, .12, .12)],
                    knock=(.08, 6800, .004), len=2.6, vol=.72),
}
_INST = {}


def instrument(kind, midi, vol=1.0):
    """One struck note of a Fall in Tune instrument (cached), scaled by `vol`."""
    key = (kind, midi)
    if key not in _INST:
        b = BODY[kind]
        n = int(b["len"] * SR)
        d = np.zeros(n)
        f = 440 * 2 ** ((midi - 69) / 12)
        hi = (f / 520) ** -.35
        i = np.arange(n)
        for r, v, l in b["t"]:
            if f * r > SR * .45:
                continue
            m = min(n, int(round(l * hi * 7 * SR)))
            w = 2 * np.pi * f * r / SR
            step = w * (1 + b["bend"] * np.exp(-i[:m] / SR * 26)) if b.get("bend") else np.full(m, w)
            d[:m] += np.sin(np.cumsum(step)) * v * np.exp(-i[:m] / (l * hi * SR))
        kv, kf, kl = b["knock"]
        a = 1 - np.exp(-2 * np.pi * kf / SR)
        rng = np.random.default_rng(midi * 7 + len(kind))
        y = q = 0.0
        kn = int(kl * 7 * SR)
        noise = rng.uniform(-1, 1, kn)
        for j in range(kn):
            y += (noise[j] - y) * a
            q += (y - q) * .08
            d[j] += (y - q) * kv * 1.8 * np.exp(-j / SR / kl)
        at, fade = int(.0012 * SR), int(.05 * SR)
        d[:at] *= np.arange(at) / at
        d[n - fade:] *= np.arange(fade, 0, -1) / fade
        d *= b["vol"] * .5 / (np.max(np.abs(d)) or 1)
        _INST[key] = d
    return _INST[key] * vol
