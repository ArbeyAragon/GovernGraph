"""Build narrated English explainer videos from the live Relate graph. Free and local.

Needs FFmpeg and Google Chrome. Narration uses Kokoro-82M (local, open TTS) when available, else macOS `say`. Starts the app, reads /api/storyboard,
screenshots each step of web/explainer.html with headless Chrome, narrates it with a
local voice and joins the clips. Numbers in the video are whatever the graph holds now.

Usage: .venv/bin/python build_video.py [pitch] [architecture] [policies] [course]
Output: videos/governgraph-<name>.mp4 and outputs/video/<name>/step-NN.png
"""
import json, os, subprocess, sys, tempfile, time, urllib.request, urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
PORT = int(os.environ.get('GG_VIDEO_PORT', 8791))  # set another port to build two languages at once
LIMIT = {'pitch': 120}  # hackathon rule: demo video of up to 2 minutes


def run(*cmd):
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def shoot(png, url, work):
    """Screenshot one slide. Headless Chrome occasionally hangs, so give it a time limit and try again."""
    for attempt in range(4):
        if png.exists(): png.unlink()
        try:
            subprocess.run([CHROME, '--headless=new', f'--user-data-dir={work}/chrome-{attempt}', '--hide-scrollbars', '--window-size=1920,1080', '--force-device-scale-factor=1',
                            '--virtual-time-budget=9000', f'--screenshot={png}', url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)
        except subprocess.TimeoutExpired:
            pass
        if png.exists() and png.stat().st_size > 20000: return
    raise SystemExit(f'Chrome could not capture {url}')


def duration(path):
    out = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(path)], capture_output=True, text=True, check=True)
    return float(out.stdout.strip())


VOICES = {'en': ('Samantha', '172'), 'es': ('Paulina', '168')}  # fallback: macOS system voices
KOKORO = {'en': ('af_heart', '1.0'), 'es': ('ef_dora', '1.0')}  # preferred: Kokoro-82M, a local open TTS model with natural voices
KOKORO_PY = os.environ.get('GG_KOKORO_PY', str(Path.home() / 'Documents/CAMPUS/audio-pipeline/.venv/bin/python'))  # any Python with `kokoro` installed


def narrate(texts, lang, work, tag, faster=False):
    """Audio file per text. Uses Kokoro when a Python with it exists, else the macOS voice. Nothing is sent to any service."""
    d = work / f'audio-{tag}'; d.mkdir(exist_ok=True)
    if Path(KOKORO_PY).exists():
        lines = d / 'lines.json'; lines.write_text(json.dumps(texts, ensure_ascii=False)); voice, speed = KOKORO[lang]; speed = '1.1' if faster else speed  # the pitch must fit in two minutes
        r = subprocess.run([KOKORO_PY, str(ROOT / 'tts_kokoro.py'), lang, voice, speed, str(lines), str(d)], env={**os.environ, 'HF_HUB_OFFLINE': '1'}, capture_output=True, text=True)
        if r.returncode == 0: print(f'  voice: Kokoro {voice}', flush=True); return [d / f'{i}.wav' for i in range(len(texts))]
        print('  Kokoro failed, using the system voice:', r.stderr.strip().splitlines()[-1] if r.stderr.strip() else '', flush=True)
    voice, rate = VOICES[lang]; out = []
    for i, text in enumerate(texts):
        f = d / f'{i}.aiff'; run('say', '-v', voice, '-r', rate, '-o', str(f), text); out.append(f)
    print(f'  voice: macOS {voice}', flush=True); return out


def build(name, work, lang='en'):
    """One video. `name` is pitch, architecture, policies or a course episode (E01..E06)."""
    base = f'http://127.0.0.1:{PORT}'; course = name.startswith('E'); tag = f'{name}-{lang}'
    story = json.load(urllib.request.urlopen(f'{base}/api/storyboard?' + urllib.parse.urlencode({'video': name, 'lang': lang}))); scenes = story['scenes']
    out = ROOT / 'outputs' / 'video' / tag; out.mkdir(parents=True, exist_ok=True)
    audio = narrate([sc['narration'] for sc in scenes], lang, work, tag, faster=name in LIMIT); clips = []
    for i, sc in enumerate(scenes):
        png, aiff, clip = out / f'step-{i+1:02d}.png', audio[i], work / f'{tag}-{i}.mp4'
        url = f'{base}/explainer.html?' + urllib.parse.urlencode({'video': name, 'scene': i, 'still': 1, 'lang': lang})
        shoot(png, url, work)
        secs = duration(aiff) + (1.0 if course else 0.25)
        run('ffmpeg', '-y', '-loop', '1', '-framerate', '30', '-i', str(png), '-i', str(aiff), '-t', f'{secs:.2f}',
            '-vf', 'fade=t=in:st=0:d=0.25,format=yuv420p', '-af', 'loudnorm=I=-16:TP=-1.5:LRA=11,apad', '-c:v', 'libx264', '-preset', 'medium', '-tune', 'stillimage', '-crf', '22' if course else '20', '-r', '30',
            '-c:a', 'aac', '-b:a', '128k' if course else '160k', '-ar', '44100', '-ac', '2', str(clip))
        clips.append(clip); print(f'  {tag} step {i+1}/{len(scenes)}: {secs:.1f}s  {sc["title"]}', flush=True)
    final = (ROOT / 'videos' / 'course' / lang / f'{name}.mp4') if course else (ROOT / 'videos' / f'governgraph-{name}.mp4')
    join(clips, final, work / f'{tag}.txt')
    (out / 'narration.txt').write_text('\n\n'.join(f"{i+1}. {s['title']}\n{s['narration']}" for i, s in enumerate(scenes)) + '\n')
    total = duration(final); print(f'{final.relative_to(ROOT)}: {total:.1f}s, {final.stat().st_size/1e6:.1f} MB', flush=True)
    if name in LIMIT and total > LIMIT[name]: raise SystemExit(f'{name} is {total:.0f}s, over the {LIMIT[name]}s limit. Shorten the narration.')
    return final


def join(clips, final, listing):
    final.parent.mkdir(parents=True, exist_ok=True); listing.write_text(''.join(f"file '{c}'\n" for c in clips))
    run('ffmpeg', '-y', '-f', 'concat', '-safe', '0', '-i', str(listing), '-c', 'copy', '-movflags', '+faststart', str(final))


def main():
    names = sys.argv[1:] or ['pitch']
    server = subprocess.Popen([sys.executable, str(ROOT / 'app.py'), '--no-browser', '--port', str(PORT)], stdout=subprocess.DEVNULL)
    try:
        for _ in range(40):
            try: urllib.request.urlopen(f'http://127.0.0.1:{PORT}/api/data'); break
            except OSError: time.sleep(0.5)
        else: raise SystemExit('The app did not start. Run ./run.sh once to install Relate.')
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            for n in names:
                if n.startswith('course'):  # every episode in Spanish and English (or `course:es`), plus one full-length video per language
                    curso = json.loads((ROOT / 'course' / 'curso.json').read_text())
                    for lang in ([n.split(':')[1]] if ':' in n else curso['idiomas']):
                        parts = [build(ep, work, lang) for ep in curso['episodios']]
                        full = ROOT / 'videos' / 'course' / f'governgraph-course-{lang}.mp4'; join(parts, full, work / f'course-{lang}.txt')
                        print(f'{full.relative_to(ROOT)}: {duration(full)/60:.1f} min, {full.stat().st_size/1e6:.1f} MB', flush=True)
                else: build(n, work)
    finally:
        server.terminate()


if __name__ == '__main__': main()
