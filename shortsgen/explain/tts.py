"""Narration for the explainer format: Kokoro-82M (Apache-2.0, open weights), run with onnxruntime.

    /home/user/tts/venv/bin/python tts.py job.json
job: {"voice": "am_michael", "speed": 1.05, "lines": ["...", ...], "out": dir}
A line may spell a word in IPA between [[ ]] (names Kokoro gets wrong: "the [[kˈʊtʊb mɪnˈɑːɹ]]").
writes {out}/line{i}.wav (44.1 kHz mono 16-bit, silence trimmed) and {out}/lines.json: [{"dur": s, "words": [[w, t0, t1]]}]
Word times come from Whisper (base.en, word_timestamps) on each line, for the subtitles.
Setup once per session (see the explainer format's docstring): a venv at /home/user/tts with kokoro-onnx,
soundfile, scipy and faster-whisper, and the model files from huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX.
"""
import glob
import json
import os
import re
import sys

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

HOME = os.environ.get("TTS_HOME", "/home/user/tts")


def main():
    job = json.load(open(sys.argv[-1]))
    from kokoro_onnx import Kokoro
    from faster_whisper import WhisperModel
    vz = f"{HOME}/voices.npz"
    if not os.path.exists(vz):
        np.savez(vz, **{os.path.basename(p)[:-4]: np.fromfile(p, dtype=np.float32).reshape(-1, 1, 256)
                        for p in glob.glob(f"{HOME}/voices/*.bin")})
    k = Kokoro(f"{HOME}/onnx/model.onnx", vz)
    asr = WhisperModel("base.en", device="cpu", compute_type="int8")
    out = job["out"]
    os.makedirs(out, exist_ok=True)
    res = []
    for i, line in enumerate(job["lines"]):
        if "[[" in line:                 # splice IPA for the [[ ]] parts into the phonemized rest
            ph = "".join(part if j % 2 else k.tokenizer.phonemize(part, "en-us") + (" " if part.endswith(" ") else "")
                         for j, part in enumerate(re.split(r"\[\[|\]\]", line)))
            a, sr = k.create(ph, voice=job.get("voice", "am_michael"), speed=job.get("speed", 1.05), is_phonemes=True)
        else:
            a, sr = k.create(line, voice=job.get("voice", "am_michael"), speed=job.get("speed", 1.05), lang="en-us")
        a = np.asarray(a, np.float32)
        loud = np.nonzero(np.abs(a) > 0.01)[0]
        a = a[max(0, loud[0] - int(0.03 * sr)): loud[-1] + int(0.08 * sr)]
        sf.write(f"{out}/line{i}.wav", resample_poly(a, 147, 80).astype(np.float32), 44100, subtype="PCM_16")
        segs, _ = asr.transcribe(resample_poly(a, 16000, sr).astype(np.float32), word_timestamps=True)
        words = [[w.word.strip(), round(w.start, 3), round(w.end, 3)] for s in segs for w in s.words]
        res.append({"dur": round(len(a) / sr, 3), "sr": sr, "words": words, "heard": " ".join(x[0] for x in words)})
        print(i, res[-1]["dur"], "|", res[-1]["heard"], flush=True)
    json.dump(res, open(f"{out}/lines.json", "w"), indent=1)


if __name__ == "__main__":
    main()
