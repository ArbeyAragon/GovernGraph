"""Narration with Kokoro-82M (open text-to-speech model, Apache-2.0), run locally and offline.

Run with a Python that has `kokoro` and `soundfile` installed (for example the CAMPUS audio-pipeline venv):
    python tts_kokoro.py <lang: en|es> <voice> <speed> <lines.json> <out_dir>
lines.json is a list of strings; writes 0.wav, 1.wav, ... to out_dir.
"""
import json, sys
from pathlib import Path
import numpy as np, soundfile as sf
from kokoro import KPipeline

lang, voice, speed, src, out = sys.argv[1:6]
pipe = KPipeline(lang_code={'en': 'a', 'es': 'e'}[lang], repo_id='hexgrad/Kokoro-82M')
gap = np.zeros(int(24000 * 0.22), dtype=np.float32)
for i, text in enumerate(json.loads(Path(src).read_text())):
    parts = []
    for r in pipe(text, voice=voice, speed=float(speed), split_pattern=r'(?<=[.?!:;])\s+'):
        a = r.audio.numpy() if hasattr(r.audio, 'numpy') else np.asarray(r.audio)
        parts += [a.astype(np.float32), gap]
    sf.write(str(Path(out) / f'{i}.wav'), np.concatenate(parts[:-1]), 24000)
