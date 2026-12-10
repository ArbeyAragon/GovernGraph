"""Build narrated English explainer videos from the live Relate graph. Free and local.

Needs macOS `say`, FFmpeg and Google Chrome. Starts the app, reads /api/storyboard,
screenshots each step of web/explainer.html with headless Chrome, narrates it with a
local voice and joins the clips. Numbers in the video are whatever the graph holds now.

Usage: .venv/bin/python build_video.py [pitch] [architecture] [policies]
Output: videos/governgraph-<name>.mp4 and outputs/video/<name>/step-NN.png
"""
import json, subprocess, sys, tempfile, time, urllib.request, urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
PORT, VOICE, RATE = 8791, 'Samantha', '172'
LIMIT = {'pitch': 120}  # hackathon rule: demo video of up to 2 minutes


def run(*cmd):
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def duration(path):
    out = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(path)], capture_output=True, text=True, check=True)
    return float(out.stdout.strip())


def build(name, work):
    base = f'http://127.0.0.1:{PORT}'
    scenes = json.load(urllib.request.urlopen(f'{base}/api/storyboard?video={name}'))['scenes']
    out = ROOT / 'outputs' / 'video' / name; out.mkdir(parents=True, exist_ok=True)
    clips = []
    for i, sc in enumerate(scenes):
        png, aiff, clip = out / f'step-{i+1:02d}.png', work / f'{name}-{i}.aiff', work / f'{name}-{i}.mp4'
        url = f'{base}/explainer.html?' + urllib.parse.urlencode({'video': name, 'scene': i, 'still': 1})
        run(CHROME, '--headless=new', f'--user-data-dir={work}/chrome', '--hide-scrollbars', '--window-size=1920,1080', '--force-device-scale-factor=1',
            '--virtual-time-budget=9000', f'--screenshot={png}', url)
        run('say', '-v', VOICE, '-r', RATE, '-o', str(aiff), sc['narration'])
        secs = duration(aiff) + 0.55
        run('ffmpeg', '-y', '-loop', '1', '-framerate', '30', '-i', str(png), '-i', str(aiff), '-t', f'{secs:.2f}',
            '-vf', 'fade=t=in:st=0:d=0.25,format=yuv420p', '-af', 'apad', '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-r', '30',
            '-c:a', 'aac', '-b:a', '160k', '-ar', '44100', '-ac', '2', str(clip))
        clips.append(clip); print(f'  {name} step {i+1}/{len(scenes)}: {secs:.1f}s  {sc["title"]}', flush=True)
    listing = work / f'{name}.txt'; listing.write_text(''.join(f"file '{c}'\n" for c in clips))
    final = ROOT / 'videos' / f'governgraph-{name}.mp4'; final.parent.mkdir(exist_ok=True)
    run('ffmpeg', '-y', '-f', 'concat', '-safe', '0', '-i', str(listing), '-c', 'copy', '-movflags', '+faststart', str(final))
    (out / 'narration.txt').write_text('\n\n'.join(f"{i+1}. {s['title']}\n{s['narration']}" for i, s in enumerate(scenes)) + '\n')
    total = duration(final); print(f'{final.relative_to(ROOT)}: {total:.1f}s, {final.stat().st_size/1e6:.1f} MB')
    if name in LIMIT and total > LIMIT[name]: raise SystemExit(f'{name} is {total:.0f}s, over the {LIMIT[name]}s limit. Shorten the narration.')


def main():
    names = sys.argv[1:] or ['pitch']
    server = subprocess.Popen([sys.executable, str(ROOT / 'app.py'), '--no-browser', '--port', str(PORT)], stdout=subprocess.DEVNULL)
    try:
        for _ in range(40):
            try: urllib.request.urlopen(f'http://127.0.0.1:{PORT}/api/data'); break
            except OSError: time.sleep(0.5)
        else: raise SystemExit('The app did not start. Run ./run.sh once to install Relate.')
        with tempfile.TemporaryDirectory() as tmp:
            for n in names: build(n, Path(tmp))
    finally:
        server.terminate()


if __name__ == '__main__': main()
