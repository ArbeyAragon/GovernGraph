#!/bin/sh
# Gathers everything for the hackathon submission into one folder: entrega/ (copies; the originals stay where they are).
set -e
cd "$(dirname "$0")"
OUT=entrega
rm -rf "$OUT.tmp"; mkdir -p "$OUT.tmp/1-devpost/imagenes" "$OUT.tmp/2-video-pitch" "$OUT.tmp/3-videos-explicativos" "$OUT.tmp/4-curso/es" "$OUT.tmp/4-curso/en" "$OUT.tmp/4-curso/guiones"
cp docs/DEVPOST_SUBMISSION.md "$OUT.tmp/1-devpost/textos-devpost.md"
cp docs/screenshots/*.png docs/screenshots/CAPTIONS.md "$OUT.tmp/1-devpost/imagenes/"
cp videos/governgraph-pitch.mp4 "$OUT.tmp/2-video-pitch/"
[ -f outputs/video/pitch-en/narration.txt ] && cp outputs/video/pitch-en/narration.txt "$OUT.tmp/2-video-pitch/guion-pitch.txt"
cp videos/governgraph-architecture.mp4 videos/governgraph-policies.mp4 "$OUT.tmp/3-videos-explicativos/"
cp videos/course/es/*.mp4 "$OUT.tmp/4-curso/es/"; cp videos/course/en/*.mp4 "$OUT.tmp/4-curso/en/"
cp videos/course/governgraph-course-*.mp4 "$OUT.tmp/4-curso/"
cp -R course/. "$OUT.tmp/4-curso/guiones/"
cp docs/ENTREGA_LEEME.md "$OUT.tmp/LEEME.md"
rm -rf "$OUT"; mv "$OUT.tmp" "$OUT"
du -sh "$OUT"; find "$OUT" -type f | sort
