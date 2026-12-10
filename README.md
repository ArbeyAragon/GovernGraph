# GovernGraph — Public Capital Intelligence

An independent, evidence-first, English-language civic technology prototype. Follow public money, compare social needs and explore hypothetical allocations. No paid APIs, cloud services, Docker, or local LLM required.

## Run on macOS / Linux

Requires Python 3.9+ (prefer 3.11/3.12) and internet for the first free dependency installation. Unzip, open Terminal in this directory, then:

```sh
chmod +x run.sh
./run.sh
```

Open http://127.0.0.1:8765 if the browser does not open. Ctrl+C stops the server. The launcher installs Relate and PyArrow in a virtual environment, exports compressed Parquet and creates a persistent `.rl` graph. It does not silently switch engines if Relate fails. No keys required.

For an offline preview with the Python standard library only:

```sh
./run.sh --preview
```

Preview is explicitly marked as static and is NOT the hackathon graph integration. Full mode was verified on macOS arm64 (Python 3.13, relate-db 1.6.0, pyarrow 26.0.1) on 2026-12-10: the header reads "Relate DB — live Cypher queries" and every graph projection returns all bundled records. If a first graph build fails midway, remove only the generated `data/govern-*.rl` corresponding to that build before retrying. Do not delete user databases.

## What works in preview
- Interactive national budget Sankey (original 2025 plan; not spending execution).
- Source inspection per ribbon and source catalog.
- 23 DANE city survey domains plus national, urban and rural observations (2024–2025).
- Equal and poverty-rate-weighted hypothetical allocations; not causal estimates.
- English evidence-based script, text export, optional local browser text-to-speech.
- CSV and JSON seed data; compressed Parquet created during full startup.

The full mode reads the same facts through graph traversals using Relate, with persisted provenance. The web is a local prototype, not yet a deployed public service. See `CLAUDE.md`, `docs/DATA_LIMITATIONS.md`, `docs/DATA_SOURCES.md`, `docs/HACKATHON.md`, `docs/ACCOUNTS.md`, and `docs/MEDIA.md`.

## How Relate is used
Relate runs embedded in the Python process (`relate.connect('data/govern-<hash>.rl')`), with no server or account. The graph has `Account`, `Flow`, `Territory`, `Observation`, `TaxObservation` and `Source` nodes linked by `FUNDS`, `DESTINATION`, `HAS_OBSERVATION` and `EVIDENCED_BY`. Every API response is produced by Cypher traversals that must reach a `Source` through `EVIDENCED_BY` (see `QUERIES` in `app.py`), so an unsourced fact cannot be displayed. At startup the app checks that each traversal returns every seed record, then closes the writer and serves everything from a `read_only=True` connection.

### Graph Explorer (full mode)
- **Provenance trace:** click any Sankey ribbon to see its live graph path `Account -FUNDS-> Flow -DESTINATION-> Account`, `Flow -EVIDENCED_BY-> Source`, the hop count, how many other facts cite the same document, and the Cypher used.
- **Named graph questions:** schema, relationship types, provenance audit (facts without a source; must be 0), derived values that are not observed money, source coverage and data gaps, and poverty change 2024→2025 joined through `Territory` nodes. Each shows its Cypher.
- **Read-only Cypher console:** judges can ask their own questions (up to 500 rows). Writes are rejected by Relate itself (`WriteOnReadOnlyAccessDatabase`), not by string filtering.
- API: `GET /api/explore`, `GET /api/explore?q=<name>`, `GET /api/trace?id=<flow>`, `POST /api/cypher {"query": "..."}`.

## AI-assisted development
Built with help from Anthropic's Claude Code and ChatGPT (research framing). Figures were transcribed from the official documents in `data/sources.csv`; no AI is called at runtime.

## License
MIT (see `LICENSE`). Data remain subject to the terms of their official publishers.

## Tests
`.venv/bin/python -m unittest discover -s tests -v` (8 tests; the 4 graph tests run against Relate and are skipped without it) and `node --check web/app.js` (Node optional). No paid services required.
