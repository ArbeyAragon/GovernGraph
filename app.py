"""GovernGraph: free, local, evidence-first fiscal graph and policy twin on Relate."""
import argparse, hashlib, json, math, os, threading, webbrowser
from pathlib import Path
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'data'


def load(name):
    return json.loads((DATA / (name + '.json')).read_text())


# ---------------------------------------------------------------- graph projections
# Every projection must reach a Source through EVIDENCED_BY: no source, no number.
QUERIES = {
    'flows': 'MATCH (a:Account)-[:FUNDS]->(f:Flow)-[:DESTINATION]->(b:Account), (f)-[:EVIDENCED_BY]->(s:Source) RETURN f.id AS id, a.name AS origin, b.name AS destination, f.amount_cop AS amount_cop, f.year AS year, f.stage AS stage, s.id AS source_id, f.status AS status ORDER BY id',
    'needs': 'MATCH (t:Territory)-[:HAS_OBSERVATION]->(n:Observation)-[:EVIDENCED_BY]->(s:Source) RETURN t.name AS territory, n.year AS year, n.indicator AS indicator, n.value AS value, n.unit AS unit, n.scope AS scope, s.id AS source_id ORDER BY year, territory',
    'sources': 'MATCH (s:Source) RETURN s.id AS id, s.publisher AS publisher, s.title AS title, s.url AS url, s.coverage AS coverage ORDER BY id',
    'tax': 'MATCH (n:TaxObservation)-[:EVIDENCED_BY]->(s:Source) RETURN n.year AS year,n.indicator AS indicator,n.value_cop AS value_cop,s.id AS source_id,n.status AS status',
    'indicators': 'MATCH (e:Economy)-[:REPORTS]->(v:IndicatorValue)-[:OF]->(i:Indicator), (v)-[:EVIDENCED_BY]->(s:Source) OPTIONAL MATCH (i)-[:MEASURES]->(c:Capability) RETURN v.id AS id, i.code AS code, i.name AS indicator, e.id AS economy_id, e.name AS economy, v.year AS year, v.value AS value, v.kind AS kind, coalesce(c.id, \'income\') AS capability, i.higher_is_better AS higher_is_better, s.id AS source_id, v.source_url AS source_url, v.source_updated AS source_updated, v.status AS status ORDER BY code, kind, economy_id, year',
}
# The policy twin's structure is also read from the graph.
MODEL_QUERIES = {
    'capabilities': 'MATCH (c:Capability) RETURN c.id AS id, c.name AS name, c.kind AS kind, c.plain AS plain ORDER BY c.position',
    'policies': 'MATCH (p:Policy)-[:TARGETS]->(c:Capability), (p)-[:EVIDENCED_BY]->(s:Source) RETURN p.id AS id, p.name AS name, c.id AS target, p.effect AS effect, p.saturation AS saturation, p.lag AS lag, p.default_spend AS default_spend, p.plain AS plain, p.rationale AS rationale, s.id AS source_id ORDER BY p.position',
    'links': 'MATCH (a:Capability)-[d:DRIVES]->(b:Capability) RETURN a.id AS `from`, b.id AS `to`, d.strength AS strength, d.lag AS lag, d.rationale AS rationale ORDER BY d.position',
    'threshold': 'MATCH (t:Threshold)-[:EVIDENCED_BY]->(s:Source) RETURN t.id AS id, t.name AS name, t.value AS value, t.unit AS unit, t.fiscal_year AS fiscal_year, s.id AS source_id, t.status AS status',
}
PATHS = ('MATCH path=(p:Policy {id:$id})-[:TARGETS]->(:Capability)-[:DRIVES*0..5]->(o:Capability) '
         "WHERE o.kind = 'outcome' OR o.id = 'productivity' "
         'RETURN o.name AS reaches, [n IN nodes(path) | n.name] AS steps, length(path) AS hops, '
         'reduce(w = 1.0, r IN relationships(path) | w * coalesce(r.strength, 1.0)) AS transmission, '
         'reduce(l = p.lag, r IN relationships(path) | l + coalesce(r.lag, 0)) AS years_to_arrive '
         'ORDER BY transmission DESC')

SEED_FILES = ['flows', 'needs', 'sources', 'tax', 'indicators', 'model']


def build_graph():
    """Create the Relate store once per seed version, verify it, then reopen it read-only."""
    import relate
    tag = hashlib.sha256(b''.join((DATA / (n + '.json')).read_bytes() for n in SEED_FILES)).hexdigest()[:12]
    store, seed_tag = DATA / 'governgraph.rl', DATA / 'governgraph.seed'  # single-file store, committed with the repo

    def verify(con):
        for name, q in QUERIES.items():
            if len(con.execute(q).fetchall()) != len(load(name)):
                raise RuntimeError('Graph record count mismatch: ' + name)
        m = load('model')
        for name in ('capabilities', 'policies', 'links'):
            if len(con.execute(MODEL_QUERIES[name]).fetchall()) != len(m[name]):
                raise RuntimeError('Graph model mismatch: ' + name)

    if store.exists() and seed_tag.exists() and seed_tag.read_text().strip() == tag:
        try:  # built from these exact seeds: several read-only processes can share the file
            con = relate.connect(str(store), read_only=True); verify(con); return con
        except Exception:
            pass  # unreadable or incomplete: rebuild below
    build = DATA / ('governgraph-build-' + tag + '.rl')  # derived scratch file, replaced atomically
    if build.exists(): build.unlink()
    con = relate.connect(str(build))
    try:
        seed_graph(con); verify(con)
    finally:
        con.close()
    os.replace(build, store); seed_tag.write_text(tag + '\n')
    # Read-only: Relate itself rejects writes, which keeps the Cypher console safe.
    return relate.connect(str(store), read_only=True)


def seed_graph(con):
    for s in load('sources'):
        con.execute('CREATE (:Source {id:$id,publisher:$publisher,title:$title,url:$url,coverage:$coverage})', s)
    for f in load('flows'):
        con.execute('MERGE (a:Account {name:$origin}) MERGE (b:Account {name:$destination}) CREATE (f:Flow {id:$id,amount_cop:$amount_cop,year:$year,stage:$stage,status:$status}) CREATE (a)-[:FUNDS]->(f)-[:DESTINATION]->(b) WITH f MATCH (s:Source {id:$source_id}) CREATE (f)-[:EVIDENCED_BY]->(s)', f)
    for n in load('needs'):
        con.execute('MERGE (t:Territory {name:$territory}) CREATE (n:Observation {year:$year,indicator:$indicator,value:$value,unit:$unit,scope:$scope}) CREATE (t)-[:HAS_OBSERVATION]->(n) WITH n MATCH (s:Source {id:$source_id}) CREATE (n)-[:EVIDENCED_BY]->(s)', n)
    for n in load('tax'):
        con.execute('CREATE (n:TaxObservation {year:$year,indicator:$indicator,value_cop:$value_cop,status:$status}) WITH n MATCH (s:Source {id:$source_id}) CREATE (n)-[:EVIDENCED_BY]->(s)', n)
    m = load('model')
    for i, c in enumerate(m['capabilities']):
        con.execute('CREATE (:Capability {id:$id,name:$name,kind:$kind,plain:$plain,position:$position})', {**c, 'position': i})
    for i, p in enumerate(m['policies']):
        con.execute("MATCH (c:Capability {id:$target}), (s:Source {id:'model'}) CREATE (p:Policy {id:$id,name:$name,effect:$effect,saturation:$saturation,lag:$lag,default_spend:$default_spend,plain:$plain,rationale:$rationale,status:'assumption',position:$position}) CREATE (p)-[:TARGETS]->(c) CREATE (p)-[:EVIDENCED_BY]->(s)", {**p, 'position': i})
    for i, l in enumerate(m['links']):
        con.execute("MATCH (a:Capability {id:$from}), (b:Capability {id:$to}) CREATE (a)-[:DRIVES {strength:$strength,lag:$lag,rationale:$rationale,status:'assumption',source_id:'model',position:$position}]->(b)", {**l, 'position': i})
    con.execute('MATCH (s:Source {id:$source_id}) CREATE (t:Threshold {id:$id,name:$name,value:$value,unit:$unit,fiscal_year:$fiscal_year,status:$status}) CREATE (t)-[:EVIDENCED_BY]->(s)', m['threshold'])
    for r in load('indicators'):
        con.execute('MERGE (e:Economy {id:$economy_id}) SET e.name=$economy MERGE (i:Indicator {code:$code}) SET i.name=$indicator, i.higher_is_better=$higher_is_better '
                    'CREATE (v:IndicatorValue {id:$id,year:$year,value:$value,kind:$kind,source_url:$source_url,source_updated:$source_updated,status:$status}) '
                    'CREATE (e)-[:REPORTS]->(v)-[:OF]->(i) WITH v, i MATCH (s:Source {id:$source_id}) CREATE (v)-[:EVIDENCED_BY]->(s) '
                    'WITH i OPTIONAL MATCH (c:Capability {id:$capability}) FOREACH (x IN CASE WHEN c IS NULL THEN [] ELSE [c] END | MERGE (i)-[:MEASURES]->(x))', r)


# ---------------------------------------------------------------- explorer
EXPLORE = {
    'schema': {'title': 'What is in the graph', 'why': 'Nodes per label in the Relate store.',
               'cypher': 'MATCH (n) RETURN labels(n)[0] AS label, count(*) AS nodes ORDER BY nodes DESC'},
    'relationships': {'title': 'How it connects', 'why': 'How facts, accounts, territories, policies and sources connect.',
                      'cypher': 'MATCH (a)-[r]->(b) RETURN labels(a)[0] AS from_label, type(r) AS relationship, labels(b)[0] AS to_label, count(*) AS edges ORDER BY edges DESC'},
    'audit': {'title': 'Facts without a source', 'why': 'No source, no number: every fact must reach a Source via EVIDENCED_BY. The last column must be 0.',
              'cypher': 'MATCH (n) WHERE n:Flow OR n:Observation OR n:TaxObservation OR n:IndicatorValue OR n:Policy OR n:Threshold OPTIONAL MATCH (n)-[:EVIDENCED_BY]->(s:Source) RETURN labels(n)[0] AS fact_type, count(n) AS facts, count(s) AS with_source, count(n)-count(s) AS without_source ORDER BY facts DESC'},
    'gaps': {'title': 'Colombia vs high-income economies', 'why': 'Latest World Bank value for each indicator, joined through the graph to the capability it measures.',
             'cypher': "MATCH (:Economy {id:'COL'})-[:REPORTS]->(c:IndicatorValue {kind:'latest'})-[:OF]->(i:Indicator)<-[:OF]-(h:IndicatorValue {kind:'latest'})<-[:REPORTS]-(:Economy {id:'XD'}) OPTIONAL MATCH (i)-[:MEASURES]->(cap:Capability) RETURN coalesce(cap.name,'Income') AS capability, i.name AS indicator, c.value AS colombia, c.year AS col_year, h.value AS high_income, h.year AS hi_year ORDER BY capability, indicator"},
    'policy_paths': {'title': 'How education reaches households', 'why': 'Variable-length traversal: every mechanism path from one policy lever to an outcome, with its assumed transmission and delay.',
                     'cypher': PATHS.replace('$id', "'education'")},
    'assumptions': {'title': 'Model assumptions', 'why': 'Mechanism links are assumptions stored in the graph, never presented as measured effects.',
                    'cypher': 'MATCH (a:Capability)-[d:DRIVES]->(b:Capability) RETURN a.name AS cause, b.name AS effect, d.strength AS strength, d.lag AS lag_years, d.status AS status, d.rationale AS rationale ORDER BY d.position'},
    'impact': {'title': 'Impact analysis: if infrastructure stalls', 'why': 'Digital-twin dependency analysis: everything downstream of one capability, how far away it is and how much of the change reaches it.',
               'cypher': "MATCH path=(c:Capability {id:'infrastructure'})-[:DRIVES*1..5]->(d:Capability) RETURN d.name AS affected, min(length(path)) AS hops_away, count(path) AS routes, round(max(reduce(w = 1.0, r IN relationships(path) | w * r.strength))*100)/100 AS strongest_transmission ORDER BY hops_away, affected"},
    'root_cause': {'title': 'Root cause: what feeds household income', 'why': 'Upstream traversal from an outcome back to every policy that can reach it, adding up all routes.',
                   'cypher': "MATCH path=(p:Policy)-[:TARGETS|DRIVES*1..6]->(o:Capability {id:'household_income'}) RETURN p.name AS policy, count(path) AS routes, round(sum(reduce(w = 1.0, r IN relationships(path) | w * coalesce(r.strength, 1.0)))*100)/100 AS total_transmission ORDER BY total_transmission DESC"},
    'recommend': {'title': 'Recommendation: where the gap is widest', 'why': 'Joins each policy to the official indicators of the capability it targets and ranks by how far Colombia is from the high-income level. Observed data only, no model assumptions.',
                  'cypher': "MATCH (p:Policy)-[:TARGETS]->(c:Capability)<-[:MEASURES]-(i:Indicator), (:Economy {id:'COL'})-[:REPORTS]->(a:IndicatorValue {kind:'latest'})-[:OF]->(i)<-[:OF]-(b:IndicatorValue {kind:'latest'})<-[:REPORTS]-(:Economy {id:'XD'}) WITH p, c, i, CASE WHEN i.higher_is_better THEN a.value / b.value ELSE b.value / a.value END AS reached RETURN p.name AS policy, c.name AS capability, round(avg(reached)*100) AS pct_of_high_income_level, count(i) AS indicators ORDER BY pct_of_high_income_level"},
    'derived': {'title': 'Derived budget values', 'why': 'Accounting bridges the platform computes and labels; never shown as collected revenue.',
                'cypher': "MATCH (a:Account)-[:FUNDS]->(f:Flow)-[:DESTINATION]->(b:Account) WHERE f.status STARTS WITH 'derived' RETURN f.id AS flow, a.name AS origin, b.name AS destination, f.amount_cop AS amount_cop, f.status AS status"},
    'coverage': {'title': 'Sources and data gaps', 'why': 'Which official sources back facts today and which are catalogued but not yet imported.',
                 'cypher': "MATCH (s:Source) OPTIONAL MATCH (s)<-[:EVIDENCED_BY]-(fact) RETURN s.id AS source, s.publisher AS publisher, count(fact) AS facts, CASE WHEN count(fact)=0 THEN 'gap: pending import' ELSE 'in graph' END AS state ORDER BY facts DESC, source"},
    'poverty_change': {'title': 'Poverty change by city', 'why': 'Joins the 2024 and 2025 observations of each territory through the graph.',
                       'cypher': 'MATCH (t:Territory)-[:HAS_OBSERVATION]->(a:Observation {year:2024}), (t)-[:HAS_OBSERVATION]->(b:Observation {year:2025}) WHERE a.indicator=b.indicator RETURN t.name AS territory, b.scope AS scope, a.value AS pct_2024, b.value AS pct_2025, round((b.value-a.value)*10)/10 AS change_pp ORDER BY change_pp DESC'},
}
TRACE = ('MATCH path=(a:Account)-[:FUNDS]->(f:Flow {id:$id})-[:DESTINATION]->(b:Account), (f)-[:EVIDENCED_BY]->(s:Source) '
         'OPTIONAL MATCH (s)<-[:EVIDENCED_BY]-(other) WHERE other<>f '
         'RETURN a.name AS origin, f.id AS flow, f.amount_cop AS amount_cop, f.stage AS stage, f.status AS status, b.name AS destination, '
         's.id AS source_id, s.title AS source_title, s.url AS source_url, length(path) AS hops, count(other) AS other_facts_from_same_source')
MAX_ROWS = 500


def plain(v):
    """Turn Relate graph values into JSON-friendly structures."""
    kind = type(v).__name__
    if kind == 'Node': return {'_labels': list(v.labels), **{k: plain(x) for k, x in v.properties.items()}}
    if kind == 'Relationship': return {'_type': v.type, **{k: plain(x) for k, x in v.properties.items()}}
    if kind == 'Path': return {'_path': [plain(n) for n in v.nodes], '_relationships': [r.type for r in v.relationships]}
    if isinstance(v, (list, tuple)): return [plain(x) for x in v]
    if isinstance(v, dict): return {k: plain(x) for k, x in v.items()}
    return v


def run_cypher(con, query, params=None):
    rows = []
    for r in con.execute(query, params or {}):
        rows.append({k: plain(v) for k, v in dict(r).items()})
        if len(rows) >= MAX_ROWS: break
    return {'cypher': query, 'params': params or {}, 'rows': rows, 'truncated': len(rows) >= MAX_ROWS}


# ---------------------------------------------------------------- policy twin
def get_model(con):
    """The twin's structure: from Relate via Cypher in full mode, from the seed file in preview."""
    seed = load('model')
    if con is None:
        m = {k: seed[k] for k in ('capabilities', 'policies', 'links')}
        m['threshold'] = seed['threshold']
    else:
        m = {k: run_cypher(con, q)['rows'] for k, q in MODEL_QUERIES.items()}
        m['threshold'] = m['threshold'][0]
    m['defaults'] = seed['defaults']
    return m


def baseline_facts(indicators, needs):
    """Observed starting points, each traceable to an official source."""
    col = [r for r in indicators if r['economy_id'] == 'COL']
    latest = lambda code: next(r for r in col if r['code'] == code and r['kind'] == 'latest')
    growth = [r for r in col if r['code'] == 'NY.GDP.PCAP.KD.ZG' and r['kind'] == 'series' and 2015 <= r['year'] <= 2025]
    hi_vuln = next(r for r in indicators if r['economy_id'] == 'XD' and r['code'] == 'SL.EMP.VULN.ZS' and r['kind'] == 'latest')
    pov = next(r for r in needs if r['territory'] == 'Colombia' and r['year'] == 2025)
    return {
        'gni': latest('NY.GNP.PCAP.CD')['value'], 'gni_year': latest('NY.GNP.PCAP.CD')['year'],
        'base_growth': round(sum(r['value'] for r in growth) / len(growth), 2), 'base_growth_window': '2015–2025',
        'poverty': pov['value'], 'vulnerable': latest('SL.EMP.VULN.ZS')['value'], 'vulnerable_floor': hi_vuln['value'],
        'tax_ratio': latest('GC.TAX.TOTL.GD.ZS')['value'],
        'history': sorted(({'year': r['year'], 'value': r['value']} for r in col if r['code'] == 'NY.GNP.PCAP.CD' and r['kind'] == 'series'), key=lambda r: r['year']),
    }


def topo_order(caps, links):
    order, placed, ids = [], set(), [c['id'] for c in caps]
    while len(order) < len(ids):
        ready = [c for c in ids if c not in placed and all(l['from'] in placed for l in links if l['to'] == c)]
        if not ready: raise RuntimeError('Mechanism graph has a cycle')
        order += ready; placed |= set(ready)
    return order


def project(model, facts, spend, params, scale):
    """One deterministic run. Growth rates are decimals per year; year 0 is the last observed year."""
    d = model['defaults']
    years = list(range(d['start_year'], d['end_year'] + 1)); T = len(years)
    base = params['base_growth'] / 100
    g = {c['id']: [0.0] * T for c in model['capabilities']}
    for cap in topo_order(model['capabilities'], model['links']):
        for t in range(1, T):
            v = 0.0
            for p in model['policies']:
                if p['target'] == cap and t > p['lag']:  # diminishing returns to spending
                    v += p['effect'] * scale * (1 - math.exp(-spend.get(p['id'], 0) / p['saturation']))
            for l in model['links']:
                if l['to'] == cap and t - l['lag'] >= 1:
                    v += l['strength'] * g[l['from']][t - l['lag']]
            g[cap][t] = v
    gni, pov, vul, tax = [facts['gni']], [facts['poverty']], [facts['vulnerable']], [1.0]
    for t in range(1, T):
        gni.append(gni[-1] * (1 + base + g['productivity'][t]))
        pov.append(max(3.0, pov[-1] * (1 - params['poverty_elasticity'] * (base + g['household_income'][t]))))
        vul.append(max(facts['vulnerable_floor'], vul[-1] * (1 - d['formalization_elasticity'] * g['formal_employment'][t])))
        tax.append(tax[-1] * (1 + g['tax_base'][t]))
    threshold = model['threshold']['value']
    cross = next((y for y, v in zip(years, gni) if v >= threshold), None)
    cost = sum(spend.values())
    revenue = [facts['tax_ratio'] * (x - 1) for x in tax]  # extra revenue, % of baseline GDP
    payback = next((y for y, r in zip(years, revenue) if cost > 0 and r >= cost), None)
    idx = {}
    for c in model['capabilities']:
        x = 1.0
        for t in range(1, min(T, 2050 - years[0] + 1)): x *= 1 + g[c['id']][t]
        idx[c['id']] = round((x - 1) * 100, 1)
    return {'years': years, 'gni': [round(v) for v in gni], 'poverty': [round(v, 1) for v in pov], 'vulnerable': [round(v, 1) for v in vul],
            'extra_revenue': [round(r, 2) for r in revenue], 'crossing_year': cross, 'payback_year': payback, 'cost': round(cost, 2),
            'capability_gain_2050': idx, 'peak_growth': round((base + max(g['productivity'])) * 100, 2)}


def simulate(model, facts, body):
    d = model['defaults']
    spend = {p['id']: min(3.0, max(0.0, float((body.get('spend') or {}).get(p['id'], p['default_spend'])))) for p in model['policies']}
    params = {'base_growth': min(6.0, max(-1.0, float(body.get('base_growth', facts['base_growth'])))),
              'poverty_elasticity': min(4.0, max(0.0, float(body.get('poverty_elasticity', d['poverty_elasticity']))))}
    scale = min(2.0, max(0.0, float(body.get('effect_scale', d['effect_scale']))))
    zero = {p['id']: 0.0 for p in model['policies']}
    out = {'spend': spend, 'params': {**params, 'effect_scale': scale},
           'baseline': project(model, facts, zero, params, scale),
           'scenario': project(model, facts, spend, params, scale),
           'low': project(model, facts, spend, params, scale * d['uncertainty_low']),
           'high': project(model, facts, spend, params, scale * d['uncertainty_high']),
           'threshold': model['threshold']['value'], 'end_year': d['end_year']}
    # Which lever matters most under these assumptions: put the same extra 0.5% of GDP on each lever alone.
    at = lambda run, year: run['gni'][run['years'].index(year)]
    rank = []
    for p in model['policies']:
        alone = project(model, facts, {**zero, p['id']: 0.5}, params, scale)
        rank.append({'id': p['id'], 'name': p['name'], 'gni_gain_2050': at(alone, 2050) - at(out['baseline'], 2050),
                     'poverty_change_2050': round(alone['poverty'][alone['years'].index(2050)] - out['baseline']['poverty'][out['baseline']['years'].index(2050)], 1),
                     'first_effect_year': d['start_year'] + p['lag'] + 1})
    out['ranking'] = sorted(rank, key=lambda r: -r['gni_gain_2050'])
    return out


def storyboard(con, data, video):
    """Scenes for the step-by-step explainer and the generated videos. Every number is read from the graph now."""
    model = get_model(con); facts = baseline_facts(data['indicators'], data['needs']); sim = simulate(model, facts, {})
    q = lambda key: run_cypher(con, EXPLORE[key]['cypher'])['rows']
    schema, audit, coverage = q('schema'), q('audit'), q('coverage')
    nodes = sum(r['nodes'] for r in schema); facts_n = sum(r['facts'] for r in audit); missing = sum(r['without_source'] for r in audit)
    at = lambda run, key: run[key][run['years'].index(2050)]
    base_y, scen_y = sim['baseline']['crossing_year'], sim['scenario']['crossing_year']
    thr = model['threshold']['value']; rank = {r['id']: r for r in sim['ranking']}
    arch = {'sources': [r for r in coverage if r['facts'] > 0 and r['source'] != 'model'], 'schema': schema, 'nodes': nodes, 'facts': facts_n, 'missing': missing,
            'policies': len(model['policies']), 'links': len(model['links'])}
    result = {'facts': facts, 'threshold': thr, 'baseline': sim['baseline'], 'scenario': sim['scenario'], 'low': sim['low'], 'high': sim['high'],
              'poverty_base': at(sim['baseline'], 'poverty'), 'poverty_mix': at(sim['scenario'], 'poverty')}

    def policy_scene(p, lead):
        paths = run_cypher(con, PATHS, {'id': p['id']})['rows']; best = paths[0]; r = rank[p['id']]
        gain = (f"Half a percent of GDP here adds {r['gni_gain_2050']} dollars per person by 2050." if r['gni_gain_2050'] > 0
                else f"In this model it acts on jobs and poverty, not on national income: poverty in 2050 is {abs(r['poverty_change_2050'])} points lower.")
        return {'kind': 'policy', 'title': p['name'], 'data': {'model': model, 'policy': p['id'], 'paths': paths[:3], 'rank': r},
                'narration': f"{lead}{p['name']}. {p['plain']} First effects around {r['first_effect_year']}. Relate finds {len(paths)} routes through the graph. "
                             f"On the strongest, {round(best['transmission']*100)} percent of the effect reaches {best['reaches'].lower()} after about {best['years_to_arrive']} years. {gain}"}

    problem = {'kind': 'problem', 'title': 'When does Colombia become a high-income country?', 'data': result,
               'narration': f"Colombia earns {facts['gni']:,.0f} dollars per person. The World Bank's high-income line is {thr:,.0f}. At the pace of the last decade, Colombia does not cross it until {base_y}."}
    a_steps = [
        ('Start from official public data', f"It starts with official public data: the World Bank, Colombia's statistics office, the national budget decree and the tax authority."),
        ('One Relate graph, embedded', f"Everything is loaded into one Relate graph: {nodes} nodes in a single file, embedded in Python. No server, no account, no keys."),
        ('Cypher, read-only', "The app reopens the graph read-only and reads everything with Cypher. Relate itself rejects any write."),
        ('The policy twin reads the graph', f"The policy twin reads its own model from the graph: {len(model['policies'])} policies and {len(model['links'])} cause and effect links, each with a strength and a delay."),
        ('An interface anyone can question', "The interface turns those answers into a simulator, a budget map and an open Cypher console."),
    ]
    arch_scene = lambda i: {'kind': 'architecture', 'title': a_steps[i][0], 'data': {**arch, 'step': i + 1}, 'narration': a_steps[i][1]}
    provenance = {'kind': 'provenance', 'title': 'No source, no number', 'data': arch,
                  'narration': f"Every fact must link to its source through an evidenced-by relationship. A Cypher audit checks all {facts_n} facts for a missing source. It finds {missing if missing else 'none'}."}
    result_scene = {'kind': 'result', 'title': 'What the policy mix changes', 'data': result,
                    'narration': f"With a balanced package of {sim['scenario']['cost']:g} percent of GDP a year, the crossing moves from {base_y} to {scen_y}, and poverty in 2050 falls from {result['poverty_base']:g} to {result['poverty_mix']:g} percent. It is a model with visible assumptions, not a forecast."}
    usecases = {'kind': 'usecases', 'title': 'Graph patterns from Neo4j use cases, applied to a country', 'data': {},
                'narration': "The same graph covers patterns Neo4j names across its use cases: public sector decisions, a digital twin with impact analysis, lineage from every number to its document, and recommendations from observed gaps."}
    close = {'kind': 'close', 'title': 'GovernGraph', 'data': result,
             'narration': "GovernGraph. Evidence and mechanism in one open-source graph, built on Relate."}
    app_scene = lambda title, url, text: {'kind': 'app', 'title': title, 'data': {'url': url}, 'narration': text}
    pol = model['policies']
    if video == 'architecture':
        scenes = [problem] + [arch_scene(i) for i in range(5)] + [provenance, usecases, close]
    elif video == 'policies':
        scenes = [problem] + [policy_scene(p, '') for p in pol] + [result_scene, close]
    else:  # the two-minute pitch
        scenes = [
            problem,
            app_scene('A policy twin for Colombia', '/?shot=1#simulator', "GovernGraph is a policy twin for Colombia. Move six policy levers and see how that date changes, with every assumption visible."),
            {**arch_scene(1), 'narration': a_steps[0][1] + ' ' + a_steps[1][1]},
            provenance,
            {**arch_scene(3)},
            policy_scene(pol[0], 'Take one policy. '),
            result_scene,
            app_scene('Follow public money', '/?flow=investment#sankey', "The same graph follows public money. Select any stream of the national budget and trace it to the decree it comes from."),
            app_scene('Ask the graph', '/?ask=impact#presets', "And anyone can question the graph with a read-only Cypher console. Here: if infrastructure stalls, what else is affected?"),
            close,
        ]
        scenes[5]['narration'] = (f"Take one policy: education. Relate finds every route to household income with a variable-length traversal. "
                                  f"{round(scenes[5]['data']['paths'][0]['transmission']*100)} percent of the effect reaches productivity, after about {scenes[5]['data']['paths'][0]['years_to_arrive']} years.")
    return {'video': video, 'scenes': scenes}


COURSE = ROOT / 'course'
KIND = {'titulo': 'title', 'problema': 'problem', 'brechas': 'gaps', 'tarjetas': 'cards', 'arquitectura': 'architecture', 'procedencia': 'provenance',
        'politica': 'policy', 'resultado': 'result', 'quiz': 'quiz', 'cierre': 'close'}


def course_story(con, data, episode, lang):
    """One course episode as scenes. Texts come from course/episodios/*.json; every {number} is filled from the graph now."""
    import re
    lang = 'es' if lang == 'es' else 'en'
    curso = json.loads((COURSE / 'curso.json').read_text())
    if episode not in curso['episodios']: raise ValueError('Unknown episode')
    ep = json.loads((COURSE / 'episodios' / (episode + '.json')).read_text())
    base = storyboard(con, data, 'architecture')['scenes']; result, arch = base[0]['data'], base[1]['data']
    model = get_model(con); facts = result['facts']; sim = simulate(model, facts, {}); rank = {r['id']: r for r in sim['ranking']}
    name = (lambda s: curso['nombres'].get(s, s)) if lang == 'es' else (lambda s: s)

    def context(spoken):
        def fmt(v, dec=0):
            s = f'{v:,.{dec}f}'
            if lang != 'es': return s
            return s.replace(',', '' if spoken else '\u00a0').replace('.', ',').replace('\u00a0', '.')  # the Spanish voice reads plain digits; captions keep separators

        g = lambda v: fmt(v, 0 if float(v).is_integer() else 1 if round(v, 1) == round(v, 2) else 2)
        ctx = {'gni': fmt(facts['gni']), 'threshold': fmt(result['threshold']), 'growth': fmt(facts['base_growth'], 2), 'pov_now': g(facts['poverty']),
               'base_year': sim['baseline']['crossing_year'], 'mix_year': sim['scenario']['crossing_year'], 'band_lo': sim['high']['crossing_year'], 'band_hi': sim['low']['crossing_year'],
               'cost': g(sim['scenario']['cost']), 'payback': sim['scenario']['payback_year'], 'pov_base': g(result['poverty_base']), 'pov_mix': g(result['poverty_mix']),
               'nodes': arch['nodes'], 'facts': arch['facts'], 'missing': arch['missing'], 'n_pol': arch['policies'], 'n_links': arch['links']}
        for key, row in gaps.items(): ctx[key + '_col'], ctx[key + '_hi'] = fmt(row['col'], row['dec']), fmt(row['hi'], row['dec'])
        for pol in model['policies']:
            rows, r, k = paths[pol['id']], rank[pol['id']], pol['id'] + '_'
            ctx.update({k + 'routes': len(rows), k + 'share': round(rows[0]['transmission'] * 100), k + 'reach': name(rows[0]['reaches']).lower(), k + 'years': rows[0]['years_to_arrive'],
                        k + 'first': r['first_effect_year'], k + 'gain': fmt(r['gni_gain_2050']), k + 'pov': g(abs(r['poverty_change_2050'])), k + 'spend': g(pol['default_spend'])})
        return ctx

    gaps = {}
    for row in run_cypher(con, EXPLORE['gaps']['cypher'])['rows']:
        for key, spec in curso['indicadores'].items():
            if row['indicator'].startswith(spec['match']):
                gaps[key] = {'label': spec['nombre'][lang], 'col': row['colombia'], 'hi': row['high_income'], 'col_year': row['col_year'], 'hi_year': row['hi_year'],
                             'dec': spec['dec'], 'lower_better': bool(spec.get('menor_es_mejor'))}
    paths = {pol['id']: run_cypher(con, PATHS, {'id': pol['id']})['rows'] for pol in model['policies']}
    shown, spoken = context(False), context(True)

    def fill(x, ctx=None):
        ctx = shown if ctx is None else ctx
        if isinstance(x, dict) and set(x) == {'es', 'en'}: x = x[lang]
        if isinstance(x, str): return re.sub(r'\{(\w+)\}', lambda m: str(ctx[m.group(1)]), x)  # a missing key fails loudly: no invented numbers
        if isinstance(x, list): return [fill(i, ctx) for i in x]
        if isinstance(x, dict): return {k: fill(v, ctx) for k, v in x.items()}
        return x

    labelled = {**model, 'policies': [{**x, 'name': name(x['name'])} for x in model['policies']], 'capabilities': [{**c, 'name': name(c['name'])} for c in model['capabilities']]}
    scenes = []
    for sc in ep['escenas']:
        kind, d = KIND[sc['plantilla']], fill(sc.get('datos', {}))
        if kind == 'title': d = {'objective': fill(ep['objetivo']), 'course': fill(curso['titulo']), 'episode': ep['id']}
        elif kind in ('problem', 'result', 'close'): d = result
        elif kind == 'gaps': d = {'rows': [gaps[k] for k in d['indicadores']]}
        elif kind == 'architecture': d = {**arch, 'step': d['paso']}
        elif kind == 'provenance': d = arch
        elif kind == 'policy':
            rows = [{**r, 'steps': [name(s) for s in r['steps']]} for r in paths[d['politica']][:3]]
            d = {'model': labelled, 'policy': d['politica'], 'paths': rows, 'rank': rank[d['politica']]}
        scenes.append({'id': sc['id'], 'kind': kind, 'title': fill(sc['texto']), 'narration': fill(sc['narracion'], spoken), 'caption': fill(sc['narracion']), 'data': d, 'ref': sc.get('ref', [])})
    for i, qz in enumerate(ep.get('quiz', [])):
        qz = fill(qz); intro = 'Una pregunta para repasar. ' if lang == 'es' else 'A question to review. '; ans = ' La respuesta: ' if lang == 'es' else ' The answer: '
        say = intro + qz['p'] + ans + qz['op'][qz['ok']] + '. ' + qz['porque'] + (' Sigue: ' if lang == 'es' else ' Next: ') + fill(ep['siguiente'])
        scenes.append({'id': f'Q{i + 1}', 'kind': 'quiz', 'title': 'Repaso' if lang == 'es' else 'Review', 'data': qz, 'narration': say, 'caption': say})
    return {'video': episode, 'lang': lang, 'title': fill(ep['titulo']), 'scenes': scenes}


def report(data):
    f = data['flows']; n = data['needs']; tax = data['tax'][0]
    total = sum(x['amount_cop'] for x in f if x['destination'] == 'Initial national budget')
    a = next(x for x in n if x['territory'] == 'Colombia' and x['year'] == 2025)
    lines = [f"Colombia's initial national spending plan for 2025 was {total/1e12:.3f} trillion Colombian pesos. [law]",
             "The revenue plan was 511.007 trillion pesos, leaving a 12 trillion financing gap in the original plan. [law, dnp]",
             f"The tax authority reported gross tax collection of {tax['value_cop']/1e12:.0f} trillion pesos in 2025. This is a separate actual measure, not a reconciliation to budget revenues. [dian]",
             f"DANE estimated monetary poverty at {a['value']:.1f} percent nationally in 2025. [dane]",
             'These statistics do not establish that particular expenditures caused changes in poverty. The platform shows evidence, not a recommendation to move legally restricted funds.']
    return '\n\n'.join(lines) + '\n\nSOURCES\n' + '\n'.join(f"[{s['id']}] {s['title']}: {s['url']}" for s in data['sources'] if s['id'] in ['law', 'dnp', 'dian', 'dane'])


def export_parquet():
    import pyarrow as pa, pyarrow.parquet as pq
    for name in QUERIES:
        pq.write_table(pa.Table.from_pylist(load(name)), DATA / (name + '.parquet'), compression='zstd')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--preview', action='store_true'); ap.add_argument('--port', type=int, default=8765)
    ap.add_argument('--no-browser', action='store_true'); ap.add_argument('--parquet', action='store_true')
    args = ap.parse_args()
    if args.parquet: export_parquet()
    # Relate connections are thread-affine: open the graph and run every query on one dedicated thread,
    # while the HTTP server stays multi-threaded so an idle browser socket cannot block the app.
    from concurrent.futures import ThreadPoolExecutor
    graph_thread = ThreadPoolExecutor(max_workers=1)
    con = None if args.preview else graph_thread.submit(build_graph).result()
    allowed_hosts = {f'127.0.0.1:{args.port}', f'localhost:{args.port}'}
    no_graph = (503, {'error': 'The graph explorer needs full mode with Relate. Start the app with ./run.sh (without --preview).'})

    def getdata():
        if con is None:
            return {**{n: load(n) for n in QUERIES}, 'engine': 'Static preview, not Relate', 'live': False}
        return {**{n: run_cypher(con, q)['rows'] for n, q in QUERIES.items()}, 'engine': 'Relate, live Cypher queries', 'live': True}

    def api_get(path, qs):
        one = lambda k: qs.get(k, [''])[0]
        if path == '/api/data': return 200, getdata()
        if path == '/api/report': return 200, {'script': report(getdata())}
        if path == '/api/twin':
            d = getdata()
            return 200, {'model': get_model(con), 'facts': baseline_facts(d['indicators'], d['needs']), 'live': con is not None, 'cypher': MODEL_QUERIES}
        if path in ('/api/paths', '/api/explore', '/api/trace', '/api/storyboard') and con is None: return no_graph
        if path == '/api/paths': return 200, run_cypher(con, PATHS, {'id': one('id')})
        if path == '/api/trace': return 200, run_cypher(con, TRACE, {'id': one('id')})
        if path == '/api/storyboard':
            video = one('video') or 'pitch'
            if video.startswith('E'):
                try: return 200, course_story(con, getdata(), video, one('lang'))
                except ValueError as e: return 404, {'error': str(e)}
            return 200, storyboard(con, getdata(), video)
        if path == '/api/explore':
            key = one('q')
            if key == '': return 200, EXPLORE
            if key not in EXPLORE: return 404, {'error': 'Unknown question'}
            return 200, {**run_cypher(con, EXPLORE[key]['cypher']), 'title': EXPLORE[key]['title'], 'why': EXPLORE[key]['why']}
        return 404, {'error': 'Not found'}

    def api_post(path, body):
        if path == '/api/simulate':
            d = getdata(); return 200, simulate(get_model(con), baseline_facts(d['indicators'], d['needs']), body)
        if con is None: return no_graph
        q = (body.get('query') or '').strip()
        if not q: return 400, {'error': 'Write a Cypher query first.'}
        return 200, run_cypher(con, q)

    class Handler(SimpleHTTPRequestHandler):
        def __init__(self, *a, **kw): super().__init__(*a, directory=str(ROOT / 'web'), **kw)

        def log_message(self, *a): pass

        def reply(self, code, obj):
            b = json.dumps(obj, ensure_ascii=False, default=str).encode()
            self.send_response(code); self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.send_header('Content-Length', str(len(b))); self.send_header('X-Content-Type-Options', 'nosniff'); self.end_headers(); self.wfile.write(b)

        def local_only(self):
            """Block DNS rebinding and cross-site requests: only this page on this machine may call the API."""
            if self.headers.get('Host') not in allowed_hosts:
                self.reply(403, {'error': 'Forbidden host'}); return False
            origin = self.headers.get('Origin')
            if origin and urlparse(origin).netloc not in allowed_hosts:
                self.reply(403, {'error': 'Forbidden origin'}); return False
            return True

        def do_GET(self):
            u = urlparse(self.path)
            if not u.path.startswith('/api/'): return super().do_GET()
            if not self.local_only(): return
            try: self.reply(*graph_thread.submit(api_get, u.path, parse_qs(u.query)).result())
            except Exception as e: self.reply(500, {'error': str(e)})

        def do_POST(self):
            path = urlparse(self.path).path
            if not self.local_only(): return
            if path not in ('/api/cypher', '/api/simulate'): return self.reply(404, {'error': 'Not found'})
            if (self.headers.get('Content-Type') or '').split(';')[0].strip() != 'application/json':
                return self.reply(415, {'error': 'Content-Type must be application/json'})
            try:
                n = int(self.headers.get('Content-Length') or 0)
                if n > 8000: return self.reply(413, {'error': 'Request too long'})
                self.reply(*graph_thread.submit(api_post, path, json.loads(self.rfile.read(n) or b'{}')).result())
            except Exception as e:
                self.reply(400, {'error': str(e)})

    server = ThreadingHTTPServer(('127.0.0.1', args.port), Handler); server.daemon_threads = True
    url = f'http://127.0.0.1:{args.port}'; print(url, flush=True)
    if not args.no_browser: threading.Timer(.5, lambda: webbrowser.open(url)).start()
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally:
        server.server_close()
        if con: graph_thread.submit(con.close).result()
        graph_thread.shutdown()


if __name__ == '__main__': main()
