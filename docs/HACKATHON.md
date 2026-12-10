# Submission handoff
Official event: https://relate.devpost.com/ and rules https://relate.devpost.com/rules . Confirm deadline, eligibility, repository tags, licensing, video duration and exact fields directly before submission; do not assume previous summaries are authoritative. Make the repo public, include reproducible install instructions, source attribution, and disclose AI-assisted development. Check that the live Relate integration actually runs. Do not submit the static preview as an embedded database project.

## Draft English project description
GovernGraph is an evidence-first fiscal graph that traces Colombia's initial national budget from revenue categories to expenditure classes, connects each recorded fact to its official source, and puts social indicators alongside a transparent illustrative allocation tool. It uses Relate to store linked accounts, flows, territories, observations and evidence; the public-facing prototype turns graph queries into interactive visualizations and traceable English scripts without paid APIs. The initial dataset is a small national and city-domain extract, not a comprehensive fiscal model.

## English demo outline (aim under 2 minutes; verify rules)
0:00–0:15 Problem: public money is hard to follow across disconnected reports.
0:15–0:45 Show live Relate label, click a Sankey ribbon and show its graph path to the source; click the financing gap to show it is labelled derived.
0:45–1:05 Graph Explorer: run the provenance audit (0 facts without a source), then type one Cypher question in the read-only console and show that a CREATE is rejected by Relate.
1:05–1:25 Poverty change 2024→2025 via the graph; survey domains are not municipal budgets. Two hypothetical allocation rules (no funds moved, no causal forecast).
1:25–1:45 Generate English evidence-based script and source list.
1:45–1:55 Show persistent graph and explain next verified territorial data joins.
