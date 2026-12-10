# GovernGraph — a policy twin for Colombia, built on Relate

When does Colombia become a high-income country, and which public policies move that date? GovernGraph puts official statistics, the national budget and a transparent policy model into one **Relate** graph, and lets anyone explore them: citizens with sliders, analysts with Cypher.

Independent civic prototype for the Relate by Neo4j Hackathon. English interface. No paid APIs, no cloud, no Docker, no LLM at runtime.

## Run it (macOS / Linux, Python 3.9+)

```sh
git clone https://github.com/ArbeyAragon/GovernGraph && cd GovernGraph
chmod +x run.sh
./run.sh
```

Open http://127.0.0.1:8765 if the browser does not open. The top bar must read **"Relate, live Cypher queries"**. `Ctrl+C` stops it. The first run needs internet once to install `relate-db` and `pyarrow` into `.venv`; no keys or accounts.

Verified on macOS arm64, Python 3.13, relate-db 1.6.0, on 2026-12-10.

`./run.sh --preview` runs with the standard library only and no graph. It is labelled "Static preview, not Relate" and the graph explorer is disabled.

## What you can do
1. **Policy twin.** Set extra spending on six policy levers (% of GDP). See when income per person crosses the World Bank high-income line (US$14,375) against the no-policy path, with an uncertainty band, poverty and vulnerable employment in 2050, yearly cost and payback, and a ranking of levers.
2. **How policies travel.** A mechanism graph from policies to household income and the tax base. Pick a policy and Relate finds every route with a variable-length traversal, with the share of the effect that arrives and how long it takes.
3. **The gaps.** 13 World Bank indicators, Colombia against high-income economies, each linked to its API source.
4. **Public money.** Sankey of the 2025 initial national budget (COP 523.007 trillion). Click a stream to see its path in the graph to the decree or report it comes from. Derived values (the 12 trillion financing gap) are hatched and labelled.
5. **Poverty by city.** DANE's 23 city survey areas, 2024 and 2025.
6. **Ask the graph.** Nine explained questions and a read-only Cypher console.

## How Relate is used
**Mode: single file.** Relate runs embedded in the Python process and the whole graph is one persistent file, [`data/governgraph.rl`](data/governgraph.rl), committed with the repo (`relate.connect('data/governgraph.rl', read_only=True)`). No server or account. A single file fits because the graph is small, public and read-only at run time: judges can clone, open and query the same store the app serves, and `./run.sh` rebuilds it from the seed files whenever they change (`data/governgraph.seed` records the seed hash).

```
(Account)-[:FUNDS]->(Flow)-[:DESTINATION]->(Account)          budget
(Territory)-[:HAS_OBSERVATION]->(Observation)                 DANE poverty
(Economy)-[:REPORTS]->(IndicatorValue)-[:OF]->(Indicator)     World Bank
(Indicator)-[:MEASURES]->(Capability)
(Policy)-[:TARGETS]->(Capability)-[:DRIVES {strength, lag}]->(Capability)   the twin
(Flow | Observation | IndicatorValue | Policy | Threshold)-[:EVIDENCED_BY]->(Source)
```

- **No source, no number.** Every projection the interface reads is a Cypher traversal that must reach a `Source` through `EVIDENCED_BY`. An audit query counts facts without a source; it returns 0.
- **The model is the graph.** The simulator reads policies, capabilities and `DRIVES` links from Relate and propagates effects along them. Change the graph and the simulation changes.
- **Path queries.** `(:Policy)-[:TARGETS]->()-[:DRIVES*0..5]->(outcome)` with `reduce()` over relationships gives transmission and delay per route.
- **Safe console.** After seeding and verifying, the app reopens the store with `read_only=True`. Relate itself rejects writes (`WriteOnReadOnlyAccessDatabase`). The API only answers this page on this machine (Host and Origin checks, JSON-only POST).
- API: `GET /api/data`, `/api/twin`, `/api/paths?id=`, `/api/explore[?q=]`, `/api/trace?id=`; `POST /api/simulate`, `/api/cypher`.

## Data and honesty
- Official data: Decree 1621 of 2024, DNP, DANE, DIAN, World Bank Open Data (CC BY 4.0). See `data/sources.csv` and `docs/DATA_SOURCES.md`.
- The policy effects are **assumptions**, listed in the interface and in `docs/MODEL.md`. The twin is a scenario tool, not a forecast or a causal estimate.
- Limits are in `docs/DATA_LIMITATIONS.md`.

## Tests
`.venv/bin/python -m unittest discover -s tests -v` runs 15 tests: data balance and sources, simulator behaviour, and six that query Relate (skipped if `relate-db` is missing). `node --check web/app.js` is optional.

## AI-assisted development
Built with help from Anthropic's Claude Code, and ChatGPT for early research framing. Figures come from the official documents and APIs in `data/sources.csv`; no AI is called at runtime.

## License
MIT (see `LICENSE`). Data remain subject to the terms of their publishers.
