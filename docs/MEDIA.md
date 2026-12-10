# Free media studio
The app generates deterministic scripts from observed facts and includes evidence links. Browser speech synthesis selects an installed local English voice; it may be unavailable. No LLM or paid TTS is called. MP4 export is an optional local command with FFmpeg and an OS TTS tool, not a browser feature. On macOS download the script from the UI and run:

```sh
# Check disk before installing ffmpeg; skip if no space.
# Homebrew users: brew install ffmpeg
say -v Samantha -f governgraph-script.txt -o narration.aiff
ffmpeg -i narration.aiff narration.m4a
```

Record the Sankey using macOS screen recording (Shift+Cmd+5), then narrate using the generated script. The recorded screen and source citations can be combined offline. Full automatic animation/video rendering remains a roadmap item.
