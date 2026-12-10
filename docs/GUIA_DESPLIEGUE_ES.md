# GovernGraph — Guía de cuentas, configuración y entrega (español)

Hackathon: **Relate by Neo4j Hackathon** — https://relate.devpost.com/ (reglas: https://relate.devpost.com/rules, leídas el 2026-12-10).

## 0. Fechas y requisitos que no se pueden fallar

| Punto | Detalle |
|---|---|
| **Cierre** | **Viernes 11 de diciembre de 2026, 6:00 PM PST = 9:00 PM hora Colombia** |
| Elegibilidad | Mayor de 18 años. **No pueden participar empleados, contratistas/representantes de entidades del gobierno ni su núcleo familiar.** Revísalo antes de enviar. |
| Proyecto nuevo | Iniciado desde el 11 de noviembre de 2026. |
| Repositorio | **GitHub público con el topic `relate` (obligatorio)**; recomendado también `relate-neo4j-hackathon`. Debe seguir público hasta el 17 de diciembre. |
| Demo | Video de **máximo 2 minutos** (YouTube público o no listado, sin login) o un enlace a una demo funcionando. |
| Declaración | Qué capacidades de Relate, herramientas de terceros y **herramientas de IA** usaste (Claude Code, ChatGPT). |
| Equipo | 1 a 4 personas; un solo envío por equipo. |

Criterios (100 pts): Relate y contexto conectado 30 · Funcionalidad 25 · Utilidad 20 · Documentación/reproducibilidad 15 · Creatividad 10.

## 1. Cuentas necesarias (todas gratuitas)

1. **Devpost** — https://devpost.com/ → *Sign up* (puedes entrar con GitHub). Completa perfil (nombre, país: Colombia).
   Luego abre https://relate.devpost.com/ → **Join hackathon** → acepta las reglas.
2. **GitHub** — https://github.com/signup (si no tienes cuenta). Activa la verificación en dos pasos.
3. **GitHub CLI en la Mac** (opcional, facilita publicar):
   ```bash
   brew install gh
   ```
   ```bash
   gh auth login
   ```
   (elige GitHub.com → HTTPS → login con navegador).
4. **YouTube** — https://studio.youtube.com/ con tu cuenta de Google, para subir el video como *No listado* o *Público*.
5. **Discord de Neo4j Community** (opcional, para dudas técnicas): enlace en la página del concurso.
6. **Relate**: no necesita cuenta, ni API key, ni nube. Es una base de datos embebida (`pip install relate-db`).

No hace falta ninguna tarjeta de crédito ni API de pago.

## 2. Configuración local (ya verificada en esta Mac, Apple Silicon)

Estado verificado el 2026-12-10: `relate-db 1.6.0` y `pyarrow 26.0.1` instalan en Python 3.13 arm64; el modo completo crea `data/governgraph.rl`, responde con **"Relate DB — live Cypher queries"** y los conteos coinciden (10 flujos, 52 observaciones, 12 fuentes, 1 dato DIAN). Los 4 tests pasan.

```bash
cd ~/Documents/GovernGraph
```
```bash
chmod +x run.sh && ./run.sh
```
Abre http://127.0.0.1:8765. `Ctrl+C` para detener. Pruebas:
```bash
python3 -m unittest discover -s tests -v
```

## 3. Publicar el repositorio en GitHub

```bash
cd ~/Documents/GovernGraph && git init -b main && git add . && git commit -m "GovernGraph v0.1: evidence-first fiscal graph on Relate"
```
Con `gh` (crea el repo público y sube el código):
```bash
gh repo create GovernGraph --public --source=. --push --description "Evidence-first graph of Colombia's public money, built on Relate by Neo4j"
```
Agrega los topics obligatorios:
```bash
gh repo edit --add-topic relate --add-topic relate-neo4j-hackathon --add-topic civic-tech --add-topic open-data --add-topic colombia
```
Sin `gh`: crea el repo en https://github.com/new (Public, sin README), luego `git remote add origin https://github.com/<usuario>/GovernGraph.git` y `git push -u origin main`; los topics se agregan con el engranaje ⚙ junto a "About".

Verifica antes de enviar: que `.venv/`, `*.rl` y `.env` **no** se subieron (`.gitignore` ya los excluye) y que el README se ve bien.

## 4. Grabar el video (≤ 2 min, en inglés)

1. `./run.sh` y muestra la etiqueta **"Relate DB — live Cypher queries"**.
2. Graba pantalla con `Shift+Cmd+5` siguiendo el guion de `docs/HACKATHON.md`.
3. Narración local gratuita (opcional): descarga el guion desde la app y
   ```bash
   say -v Samantha -f governgraph-script.txt -o narration.aiff && ffmpeg -i narration.aiff narration.m4a
   ```
4. Sube a YouTube como *No listado*, verifica que se ve en ventana de incógnito.

## 5. Formulario de Devpost

Usa `docs/DEVPOST_SUBMISSION.md` (en inglés, listo para copiar). En Devpost: *Enter a submission* → completa título, tagline, "About the project", "Built with", enlace a GitHub, enlace al video, capturas (al menos 3: Sankey, panel de evidencia, pobreza por ciudad). Puedes editar hasta el cierre; **envía antes de las 9:00 PM hora Colombia del 11 de diciembre**, idealmente con varias horas de margen.

## 6. Sobre el análisis conceptual (cadena educación → empleo → recaudo)

Es buena dirección para la sección *What's next* del envío, pero **no cargues al grafo cifras sin fuente primaria verificada** (OCDE 2026, PISA, informalidad DANE): cada dato debe tener URL, página, fecha y unidad, como exige `CLAUDE.md`. Para la hackathon, preséntalo como hoja de ruta, y el grafo causal como "mecanismos plausibles, no cuantificados".

## Videos y curso (actualizado 2026-12-11)

- Video del pitch para Devpost (1 min 57 s): `videos/governgraph-pitch.mp4`, publicado en YouTube como oculto: https://youtu.be/ugJP5Cco28E (ya pegado en Devpost).
- Otros videos: `videos/governgraph-architecture.mp4` (arquitectura paso a paso) y `videos/governgraph-policies.mp4` (las seis políticas).
- Curso *Colombia como gemelo digital*, seis episodios en español e inglés: `videos/course/es/`, `videos/course/en/` y un video completo por idioma en `videos/course/`. Los guiones están en `course/` con la misma estructura de CAMPUS (curso.json, episodios/EXX.json con objetivo, escenas, quiz, glosario y siguiente).
- Para regenerarlos: `.venv/bin/python build_video.py pitch architecture policies course` (usa las voces de Kokoro-82M instaladas con CAMPUS, o las de macOS si no están; Chrome sin ventana y FFmpeg; no hay servicios pagos).
- Vista paso a paso en el navegador: `http://127.0.0.1:8765/explainer.html?video=E01&lang=es`.

## Estado del envío en Devpost (2026-12-11)

Borrador creado en https://devpost.com/software/governgraph con nombre, lema, miniatura, historia, etiquetas, enlace al repositorio, ocho imágenes con descripción y la información adicional (modo de Relate: archivo único, `data/governgraph.rl`). Falta: marcar la casilla de confirmación en *Additional info*, aceptar los términos y pulsar *Submit project*. En GitHub falta agregar los temas `relate` y `relate-neo4j-hackathon` (engranaje de *About*).
