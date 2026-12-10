# Course: Colombia as a digital twin / Curso: Colombia como gemelo digital

Six narrated episodes, in Spanish and English, that explain which government plans would move Colombia toward high income, using the GovernGraph twin.
Seis episodios narrados, en español e inglés, que explican qué planes de gobierno acercarían a Colombia al ingreso alto, usando el gemelo de GovernGraph.

| Episode | Español | English |
|---|---|---|
| E01 | El destino: qué significa ser un país de ingreso alto | The destination: what high income means |
| E02 | El gemelo digital: Colombia como un grafo | The digital twin: Colombia as a graph |
| E03 | Plan para las personas: educación y ciencia | A plan for people: education and science |
| E04 | Plan para los cimientos: infraestructura y justicia | A plan for the foundations: infrastructure and justice |
| E05 | Plan para el empleo y el territorio | A plan for jobs and territory |
| E06 | El plan de gobierno completo | The full government plan |

Videos: `videos/course/es/E01.mp4 … E06.mp4`, `videos/course/en/…`, and one full-length video per language, `videos/course/governgraph-course-es.mp4` and `governgraph-course-en.mp4`.

## Layout

```
course/curso.json            course card: title, languages, voices, name translations, indicator labels
course/episodios/E01.json …  one file per episode
web/explainer.html           plays an episode step by step (?video=E01&lang=es)
build_video.py               renders the videos:  .venv/bin/python build_video.py course
```

Each episode has `objetivo`, `escenas[]`, `quiz[]`, `glosario[]` and `siguiente`. Each scene has an `id`, a `plantilla` (template), a title `texto`, a `narracion`, optional `datos` and `ref` (source). Every text is `{"es": "…", "en": "…"}`.

Templates: `titulo`, `problema`, `brechas` (Colombia against high-income economies), `tarjetas` (cards), `arquitectura`, `procedencia`, `politica` (routes through the graph), `resultado`, `cierre`. The quiz becomes the last slide.

## Rules

1. **No number is typed into a script.** Narration uses markers such as `{gni}` or `{education_first}`; `course_story()` in `app.py` fills them from the Relate graph when the video is built. An unknown marker stops the build.
2. **Observed and assumed stay apart.** Gaps come from World Bank and DANE values in the graph. Policy effects are model assumptions (see `docs/MODEL.md`) and the narration says so.
3. **Local and free.** Narration is synthetic speech from Kokoro-82M, an open text-to-speech model run offline (voices `ef_dora` in Spanish and `af_heart` in English), the same engine as the CAMPUS courses; without it the build falls back to the macOS voices Paulina and Samantha. Slides are captured with headless Chrome and joined with FFmpeg. No paid service.
4. The narration shown under each slide is the full spoken text, so every video is captioned.
