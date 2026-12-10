# Policy twin: what is data and what is assumption

The twin answers one question: under stated assumptions, when would Colombia's income per person cross the World Bank high-income line, and what would six kinds of policy change? It is a transparent scenario model, **not a forecast and not a causal estimate**.

## Observed starting points (official, in the graph with a source)
| Fact | Value | Source |
|---|---|---|
| GNI per capita, Atlas method, 2025 | US$7,900 | World Bank Open Data, `NY.GNP.PCAP.CD` |
| High-income threshold, fiscal year 2027 | above US$14,375 | World Bank Country and Lending Groups |
| Growth without new policy | 1.28% a year | Mean of World Bank `NY.GDP.PCAP.KD.ZG`, Colombia 2015–2025 |
| Monetary poverty, 2025 | 28.0% | DANE |
| Vulnerable employment, 2025 | 43.0% (high income: 8.0%) | World Bank `SL.EMP.VULN.ZS` (ILO modelled) |
| Central government tax revenue | 15.2% of GDP | World Bank `GC.TAX.TOTL.GD.ZS` |

Refresh with `python3 fetch_worldbank.py` (no key; writes `data/indicators.json` and a manifest with URLs and checksums).

## Assumptions (stored in the graph as `Policy` nodes and `DRIVES` relationships with `status: 'assumption'`)
All values live in `data/model.json`. They are the author's central guesses, chosen to be modest and readable; none is estimated from data.

- **Policy levers.** Each lever strengthens one capability. Spending `s` (% of GDP a year) adds `effect × (1 − e^(−s / saturation))` to that capability's yearly growth once `lag` years have passed. This gives diminishing returns.
- **Mechanism links.** A capability passes `strength` of its extra growth to the next one after `lag` years. The graph has no cycles: extra tax revenue is reported but not reinvested automatically.
- **Income.** GNI per capita grows at the no-policy rate plus the extra growth of *Productivity*. Dollars are held at 2025 value and the threshold is held fixed, although the World Bank revises it every year.
- **Poverty.** Falls by `poverty elasticity × household income growth` each year (default 1.5), never below 3%.
- **Vulnerable employment.** Falls by `1.5 ×` the extra growth of *Formal employment*, never below the high-income level.
- **Fiscal.** Extra revenue = tax ratio × growth of the *Tax base* index. Payback year is the first year it covers the yearly cost.
- **Uncertainty band.** The same run with every policy effect at 0.5× and 1.5×.

## What it cannot tell you
It ignores financing costs, legal earmarks, implementation capacity, politics, shocks, exchange rates and interactions outside the listed links. Two levers (formal work, rural development) act on jobs and poverty only, so they show no national income gain by construction. Use it to compare assumptions, not to predict years.

## Figures still to verify
A background note prepared with ChatGPT cited DANE informality (54.5%; rural 82.6%), extreme poverty (9.6%), an OECD deficit projection (7.3% of GDP), OECD potential growth (~2.5%) and PISA mathematics (29% vs 65%). These were **not** checked against primary documents and are not in the graph or the interface.
