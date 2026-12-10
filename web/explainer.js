'use strict';
// Step-by-step diagram. Every scene comes from /api/storyboard, which reads the Relate graph when the page loads.
const $ = id => document.getElementById(id), NS = 'http://www.w3.org/2000/svg';
const C = { ink: '#17203A', ink2: '#465068', ink3: '#6B748A', line: '#D9DED8', paper: '#F3F5F2', emerald: '#0B7A5B', emeraldSoft: '#D7EDE5', indigo: '#3F4E8C', indigoSoft: '#E3E6F3', sun: '#F2B90C', sunSoft: '#FCEFC4', coral: '#C2452F' };
let LANG = 'en';
const ES = {"Colombia today": "Colombia hoy", "High-income line": "Línea de ingreso alto", "when Colombia would cross the line": "cuando Colombia cruzaría la línea", "Official sources": "Fuentes oficiales", "Relate graph": "Grafo en Relate", "Cypher, read-only": "Cypher, solo lectura", "Policy twin": "Gemelo de políticas", "Interface": "Interfaz", "Policies": "Políticas", "Cause-effect links": "Enlaces causa-efecto", "Each link has": "Cada enlace tiene", "a strength and a delay": "una fuerza y un retraso", "Band": "Banda", "Policy simulator": "Simulador de políticas", "How policies travel": "Cómo viajan las políticas", "Gaps vs high income": "Brechas frente a ingreso alto", "Budget map": "Mapa del presupuesto", "Cypher console": "Consola Cypher", "Facts per publisher": "Datos por entidad", "Writes are refused": "No acepta escrituras", "Model lives in the graph": "El modelo vive en el grafo", "Runs on your laptop": "Corre en tu computador", "rejected": "rechazado", "Budget flow": "Flujo del presupuesto", "Poverty observation": "Dato de pobreza", "World Bank value": "Valor del Banco Mundial", "Policy assumption": "Supuesto de política", "facts checked by the audit": "datos revisados por la auditoría", "without a source": "sin fuente", "Foundations": "Cimientos", "Engines of growth": "Motores del crecimiento", "What people feel": "Lo que sienten las personas", "Strongest routes found by Relate": "Rutas más fuertes que halla Relate", "income per person by 2050": "de ingreso por persona en 2050", "poverty rate by 2050": "en la tasa de pobreza de 2050", "from 0.5% of GDP a year on this lever alone": "con 0,5% del PIB al año solo en esta palanca", "Without new policy": "Sin política nueva", "With the balanced mix": "Con la mezcla equilibrada", "Poverty in 2050": "Pobreza en 2050", "A model with visible assumptions, not a forecast": "Un modelo con supuestos visibles, no un pronóstico", "A policy twin for Colombia, built on Relate by Neo4j": "Un gemelo de políticas para Colombia, hecho con Relate de Neo4j", "to": "a", "Open source (MIT). Data: World Bank (CC BY 4.0), DANE, DNP, DIAN, Ministry of Finance of Colombia.": "Código abierto (MIT). Datos: Banco Mundial (CC BY 4.0), DANE, DNP, DIAN, Ministerio de Hacienda.", "World Bank": "Banco Mundial", "Finance Ministry": "Min. Hacienda", "Decree 1621 of 2024": "Decreto 1621 de 2024", "DANE poverty report": "Informe de pobreza del DANE", "World Bank Open Data API": "API de datos del Banco Mundial", "Colombia": "Colombia", "High income": "Ingreso alto", "Objective": "Objetivo", "Episode": "Episodio", "Correct answer": "Respuesta correcta", "pts": "pts", "After 2075": "Después de 2075"};
const tr = x => (LANG === 'es' && ES[x]) || x;
const num = (n, d = 0) => new Intl.NumberFormat(LANG === 'es' ? 'es-CO' : 'en', { maximumFractionDigits: d, minimumFractionDigits: d }).format(n);
const s = (tag, attrs, parent, text) => { const e = document.createElementNS(NS, tag); for (const [k, v] of Object.entries(attrs || {})) e.setAttribute(k, v); if (text !== undefined) e.textContent = text; if (parent) parent.append(e); return e; };
const T = (p, x, y, text, size = 26, o = {}) => s('text', { x, y, 'font-size': size, fill: o.fill || C.ink, 'font-weight': o.w || 400, 'text-anchor': o.anchor || 'start', 'font-family': o.display ? 'Bricolage Grotesque, Avenir Next, sans-serif' : 'inherit', 'letter-spacing': o.display ? '-0.02em' : 0 }, p, text);
const box = (p, x, y, w, h, o = {}) => s('rect', { x, y, width: w, height: h, rx: o.rx ?? 14, fill: o.fill || '#fff', stroke: o.stroke || C.line, 'stroke-width': o.sw || 2, opacity: o.opacity ?? 1 }, p);
const arrow = (p, x1, y1, x2, y2, o = {}) => { const g = s('g', { opacity: o.opacity ?? 1 }, p), col = o.color || C.ink2; s('line', { x1, y1, x2: x2 - 14, y2, stroke: col, 'stroke-width': o.sw || 4 }, g); s('path', { d: `M${x2} ${y2} l-20 -11 v22 z`, fill: col }, g); if (o.label) T(g, (x1 + x2) / 2, y1 - 14, o.label, 19, { anchor: 'middle', fill: col, w: 600 }); return g; };
const wrap = (text, max) => { const out = ['']; for (const w of text.split(' ')) { if ((out[out.length - 1] + ' ' + w).trim().length > max) out.push(w); else out[out.length - 1] = (out[out.length - 1] + ' ' + w).trim(); } return out; };
const svgRoot = () => { const c = $('canvas'); c.replaceChildren(); return s('svg', { viewBox: '0 0 1920 768' }, c); };

const DRAW = {
  problem(d) {
    const p = svgRoot(), x0 = 120, x1 = 1800, max = 16000, X = v => x0 + v / max * (x1 - x0), y = 250;
    s('rect', { x: x0, y, width: x1 - x0, height: 36, rx: 6, fill: C.indigoSoft }, p);
    s('rect', { x: x0, y, width: X(d.facts.gni) - x0, height: 36, rx: 6, fill: C.indigo }, p);
    s('line', { x1: X(d.threshold), x2: X(d.threshold), y1: y - 70, y2: y + 90, stroke: C.ink, 'stroke-width': 4 }, p);
    T(p, X(d.facts.gni), y - 24, tr('Colombia today'), 26, { anchor: 'end', fill: C.ink2 });
    T(p, X(d.facts.gni), y + 96, '$' + num(d.facts.gni), 64, { anchor: 'end', w: 750, display: true });
    T(p, X(d.threshold) - 18, y - 84, tr('High-income line'), 26, { anchor: 'end', fill: C.ink2 });
    T(p, X(d.threshold) + 18, y - 24, '$' + num(d.threshold), 64, { w: 750, display: true });
    T(p, x0, 520, (LANG === 'es' ? 'Ingreso por persona al año (INB, método Atlas del Banco Mundial, ' : 'Income per person a year (GNI, World Bank Atlas method, ') + d.facts.gni_year + ')', 26, { fill: C.ink3 });
    T(p, x0, 690, String(d.baseline.crossing_year || tr('After 2075')), 170, { w: 750, display: true, fill: C.indigo });
    T(p, x0 + 500, 640, tr('when Colombia would cross the line'), 34, { fill: C.ink2 });
    T(p, x0 + 500, 690, (LANG === 'es' ? 'creciendo ' + num(d.facts.base_growth, 2) + '% al año, su promedio ' + d.facts.base_growth_window : 'at ' + num(d.facts.base_growth, 2) + '% growth a year, its ' + d.facts.base_growth_window + ' average'), 34, { fill: C.ink2 });
  },
  architecture(d) {
    const p = svgRoot(), W = 316, gap = 60, y = 96, H = 560, xs = [0, 1, 2, 3, 4].map(i => 50 + i * (W + gap));
    const heads = [tr('Official sources'), tr('Relate graph'), tr('Cypher, read-only'), tr('Policy twin'), tr('Interface')];
    const pubs = {}; for (const r of d.sources) pubs[r.publisher] = (pubs[r.publisher] || 0) + r.facts;
    const bodies = [
      Object.entries(pubs).map(([k, v]) => [tr(k.replace('Ministry of Finance', 'Finance Ministry')), num(v)]),
      d.schema.slice(0, 7).map(r => [r.label, num(r.nodes)]),
      [['MATCH (f)-[:EVIDENCED_BY]', ''], ['      ->(s:Source)', ''], ['RETURN ...', ''], ['', ''], ['CREATE ...', tr('rejected')]],
      [[tr('Policies'), num(d.policies)], [tr('Cause-effect links'), num(d.links)], [tr('Each link has'), ''], [tr('a strength and a delay'), ''], [tr('Band'), '0.5x to 1.5x']],
      [[tr('Policy simulator'), ''], [tr('How policies travel'), ''], [tr('Gaps vs high income'), ''], [tr('Budget map'), ''], [tr('Cypher console'), '']],
    ];
    const foot = [tr('Facts per publisher'), num(d.nodes) + (LANG === 'es' ? ' nodos, un archivo .rl' : ' nodes, one .rl file'), tr('Writes are refused'), tr('Model lives in the graph'), tr('Runs on your laptop')];
    xs.forEach((x, i) => {
      const state = i + 1 < d.step ? 'past' : i + 1 === d.step ? 'now' : 'next', g = s('g', { opacity: state === 'next' ? 0.2 : 1 }, p);
      box(g, x, y, W, H, { stroke: state === 'now' ? C.emerald : C.line, sw: state === 'now' ? 6 : 2 });
      s('rect', { x, y, width: W, height: 78, rx: 14, fill: state === 'now' ? C.emerald : C.ink }, g); s('rect', { x, y: y + 60, width: W, height: 18, fill: state === 'now' ? C.emerald : C.ink }, g);
      T(g, x + 22, y + 50, heads[i], 29, { fill: '#fff', w: 700, display: true });
      bodies[i].forEach(([a, b], n) => { const yy = y + 134 + n * 56, mono = i === 2;
        const t = T(g, x + 22, yy, a, mono ? 20 : 24, { w: mono ? 500 : 600 }); if (mono) t.setAttribute('font-family', 'ui-monospace, Menlo, monospace');
        if (b) T(g, x + W - 22, yy, b, 22, { anchor: 'end', fill: b === tr('rejected') ? C.coral : C.ink2, w: b === tr('rejected') ? 700 : 400 });
        if (!mono && a) s('line', { x1: x + 22, x2: x + W - 22, y1: yy + 18, y2: yy + 18, stroke: C.line, 'stroke-width': 1.5 }, g); });
      T(g, x + 22, y + H - 26, foot[i], 22, { fill: state === 'now' ? C.emerald : C.ink3, w: 600 });
      if (i < 4) arrow(p, x + W + 6, y + H / 2, x + W + gap - 6, y + H / 2, { opacity: i + 2 <= d.step ? 1 : 0.2, color: i + 2 === d.step ? C.emerald : C.ink2 });
    });
    T(p, 50, 60, (LANG === 'es' ? 'Paso ' + d.step + ' de 5' : 'Step ' + d.step + ' of 5'), 26, { fill: C.emerald, w: 700 });
  },
  provenance(d) {
    const p = svgRoot(), facts = [tr('Budget flow'), tr('Poverty observation'), tr('World Bank value'), tr('Policy assumption')], src = [tr('Decree 1621 of 2024'), tr('DANE poverty report'), tr('World Bank Open Data API'), 'docs/MODEL.md'];
    facts.forEach((f, i) => { const y = 70 + i * 132;
      box(p, 90, y, 380, 86, { fill: C.indigoSoft, stroke: 'none' }); T(p, 116, y + 54, f, 28, { w: 600 });
      arrow(p, 484, y + 43, 820, y + 43, { label: 'EVIDENCED_BY', color: C.emerald });
      box(p, 834, y, 420, 86, { fill: C.emeraldSoft, stroke: C.emerald }); T(p, 860, y + 54, src[i], 28, { w: 600 }); });
    T(p, 90, 640, 'MATCH (fact) OPTIONAL MATCH (fact)-[:EVIDENCED_BY]->(s:Source)', 24, { fill: C.ink2 }).setAttribute('font-family', 'ui-monospace, Menlo, monospace');
    T(p, 90, 680, 'RETURN count(fact) - count(s) AS without_source', 24, { fill: C.ink2 }).setAttribute('font-family', 'ui-monospace, Menlo, monospace');
    T(p, 1380, 250, num(d.facts), 150, { w: 750, display: true });
    T(p, 1384, 300, tr('facts checked by the audit'), 30, { fill: C.ink2 });
    T(p, 1380, 520, num(d.missing), 190, { w: 750, display: true, fill: C.emerald });
    T(p, 1384, 572, tr('without a source'), 30, { fill: C.ink2 });
  },
  policy(d) {
    const p = svgRoot(), m = d.model, W = 250, H = 64, cols = { policy: 40, foundation: 370, engine: 700, outcome: 1010 }, pos = {};
    const place = (items, x, key) => { const gp = 690 / items.length; items.forEach((it, i) => pos[key + it.id] = { x, y: 56 + gp * i + gp / 2 - H / 2, item: it }); };
    place(m.policies, cols.policy, 'p:'); for (const k of ['foundation', 'engine', 'outcome']) place(m.capabilities.filter(c => c.kind === k), cols[k], 'c:');
    const sel = m.policies.find(x => x.id === d.policy), active = new Set(['p:' + sel.id]), edges = new Set(['p:' + sel.id + '>' + sel.target]), queue = [sel.target];
    while (queue.length) { const c = queue.shift(); if (active.has('c:' + c)) continue; active.add('c:' + c); for (const l of m.links) if (l.from === c) { edges.add(l.from + '>' + l.to); queue.push(l.to); } }
    const edge = (a, b, key, w) => { const on = edges.has(key), col = on ? C.emerald : '#B9C0CF';
      if (a.x === b.x) { const x = a.x + W, y1 = a.y + H / 2, y2 = b.y + H / 2; s('path', { d: `M${x} ${y1} C${x + 70} ${y1},${x + 70} ${y2},${x} ${y2}`, fill: 'none', stroke: col, 'stroke-width': w, opacity: on ? 1 : .5 }, p); return; }
      const x1 = a.x + W, y1 = a.y + H / 2, x2 = b.x, y2 = b.y + H / 2, dx = Math.max(50, (x2 - x1) / 2);
      s('path', { d: `M${x1} ${y1} C${x1 + dx} ${y1},${x2 - dx} ${y2},${x2} ${y2}`, fill: 'none', stroke: col, 'stroke-width': w, opacity: on ? 1 : .5 }, p); };
    for (const l of m.links) edge(pos['c:' + l.from], pos['c:' + l.to], l.from + '>' + l.to, 2 + l.strength * 9);
    for (const x of m.policies) edge(pos['p:' + x.id], pos['c:' + x.target], 'p:' + x.id + '>' + x.target, 4);
    for (const [key, n] of Object.entries(pos)) { const isP = key.startsWith('p:'), on = active.has(key);
      box(p, n.x, n.y, W, H, { rx: 10, fill: isP ? (on ? C.ink : '#fff') : on ? C.emeraldSoft : n.item.kind === 'outcome' ? C.sunSoft : C.indigoSoft, stroke: isP ? C.ink : on ? C.emerald : 'none', sw: 2.5, opacity: on || !isP ? 1 : .55 });
      const lines = wrap(n.item.name, 21).slice(0, 2); lines.forEach((t, i) => T(p, n.x + 14, n.y + H / 2 + 7 + (i - (lines.length - 1) / 2) * 23, t, 19.5, { w: 600, fill: isP && on ? '#fff' : C.ink })); }
    [[tr('Policies'), cols.policy], [tr('Foundations'), cols.foundation], [tr('Engines of growth'), cols.engine], [tr('What people feel'), cols.outcome]].forEach(([l, x]) => T(p, x, 34, l, 22, { fill: C.ink3 }));
    const px = 1370; T(p, px, 80, tr('Strongest routes found by Relate'), 26, { w: 700, display: true });
    d.paths.forEach((r, i) => { const y = 120 + i * 150; box(p, px, y, 500, 128, { stroke: C.line });
      wrap(r.steps.slice(1).join(' > '), 40).slice(0, 2).forEach((t, n) => T(p, px + 20, y + 38 + n * 28, t, 21, { w: 600 }));
      T(p, px + 20, y + 106, num(r.transmission * 100) + (LANG === 'es' ? '% llega, tras unos ' + r.years_to_arrive + ' años' : '% arrives, after about ' + r.years_to_arrive + ' years'), 21, { fill: C.emerald, w: 600 }); });
    T(p, px, 620, d.rank.gni_gain_2050 > 0 ? '+$' + num(d.rank.gni_gain_2050) : num(d.rank.poverty_change_2050, 1) + ' pts', 80, { w: 750, display: true, fill: C.emerald });
    T(p, px, 664, d.rank.gni_gain_2050 > 0 ? tr('income per person by 2050') : tr('poverty rate by 2050'), 23, { fill: C.ink2 });
    T(p, px, 696, tr('from 0.5% of GDP a year on this lever alone'), 23, { fill: C.ink2 });
  },
  result(d) {
    const p = svgRoot(), L = 110, R = 1180, Tp = 40, B = 680, x0 = 2010, x1 = 2075, yMax = 22000;
    const X = y => L + (y - x0) / (x1 - x0) * (R - L), Y = v => B - Math.min(v, yMax) / yMax * (B - Tp);
    for (let v = 0; v <= yMax; v += 5000) { s('line', { x1: L, x2: R, y1: Y(v), y2: Y(v), stroke: C.line, 'stroke-width': 1.5 }, p); T(p, L - 14, Y(v) + 8, '$' + num(v), 21, { anchor: 'end', fill: C.ink3 }); }
    for (let y = 2010; y <= x1; y += 10) T(p, X(y), B + 36, y, 21, { anchor: 'middle', fill: C.ink3 });
    const path = (ys, vs) => ys.map((y, i) => (i ? 'L' : 'M') + X(y).toFixed(1) + ' ' + Y(vs[i]).toFixed(1)).join(' '), yrs = d.scenario.years;
    s('path', { d: path(yrs, d.high.gni) + ' ' + yrs.slice().reverse().map((y, i) => 'L' + X(y).toFixed(1) + ' ' + Y(d.low.gni[yrs.length - 1 - i]).toFixed(1)).join(' ') + 'Z', fill: C.emeraldSoft }, p);
    s('line', { x1: L, x2: R, y1: Y(d.threshold), y2: Y(d.threshold), stroke: C.ink, 'stroke-width': 3 }, p); T(p, L + 12, Y(d.threshold) - 14, tr('High-income line') + ' $' + num(d.threshold), 23, { w: 600 });
    const h = d.facts.history; s('path', { d: path(h.map(r => r.year), h.map(r => r.value)), fill: 'none', stroke: C.ink, 'stroke-width': 4 }, p);
    s('path', { d: path(yrs, d.baseline.gni), fill: 'none', stroke: C.indigo, 'stroke-width': 4, 'stroke-dasharray': '12 9' }, p);
    s('path', { d: path(yrs, d.scenario.gni), fill: 'none', stroke: C.emerald, 'stroke-width': 5 }, p);
    for (const [run, col] of [[d.baseline, C.indigo], [d.scenario, C.emerald]]) if (run.crossing_year) s('circle', { cx: X(run.crossing_year), cy: Y(d.threshold), r: 11, fill: col, stroke: '#fff', 'stroke-width': 4 }, p);
    const px = 1290; T(p, px, 80, tr('Without new policy'), 28, { fill: C.ink2 }); T(p, px, 200, String(d.baseline.crossing_year || 'After 2075'), 130, { w: 750, display: true, fill: C.indigo });
    T(p, px, 290, tr('With the balanced mix'), 28, { fill: C.ink2 }); T(p, px, 410, String(d.scenario.crossing_year || 'After 2075'), 130, { w: 750, display: true, fill: C.emerald });
    T(p, px, 452, (LANG === 'es' ? 'entre ' + d.high.crossing_year + ' y ' + d.low.crossing_year + ' según la banda' : 'between ' + d.high.crossing_year + ' and ' + d.low.crossing_year + ' across the band'), 23, { fill: C.ink2 });
    T(p, px, 560, tr('Poverty in 2050'), 28, { fill: C.ink2 }); T(p, px, 640, num(d.poverty_mix, 1) + '%', 76, { w: 750, display: true });
    T(p, px + 250, 640, (LANG === 'es' ? 'en lugar de ' : 'instead of ') + num(d.poverty_base, 1) + '%', 28, { fill: C.ink2 });
    T(p, px, 700, tr('A model with visible assumptions, not a forecast'), 23, { fill: C.coral, w: 600 });
  },
  usecases() {
    const p = svgRoot(), rows = [
      ['Public sector', 'Decision context across agencies', 'Budget, social needs and policies in one graph'],
      ['Digital twin', 'If-then scenarios on a live model', 'The policy simulator reads its model from Relate'],
      ['Network and IT operations', 'Impact and root-cause analysis', 'What depends on a capability, what feeds an outcome'],
      ['Knowledge graph', 'Answers with traceable sources', 'EVIDENCED_BY on every fact, cited briefing script'],
      ['Recommendations', 'Traversal over observed data', 'Policies ranked by the widest official gap'],
      ['Fraud detection', 'Rings and concentration', 'Not yet: needs contract data (SECOP), on the roadmap'],
    ], xs = [80, 560, 1130];
    ['Neo4j use case', 'Graph pattern', 'In GovernGraph'].forEach((h, i) => T(p, xs[i], 64, h, 24, { fill: C.ink3 }));
    rows.forEach((r, i) => { const y = 96 + i * 106, last = i === rows.length - 1;
      box(p, 56, y, 1808, 88, { fill: last ? C.paper : '#fff', stroke: C.line });
      T(p, xs[0], y + 54, r[0], 30, { w: 700, display: true, fill: last ? C.ink3 : C.ink }); T(p, xs[1], y + 54, r[1], 25, { fill: C.ink2 }); T(p, xs[2], y + 54, r[2], 25, { w: 600, fill: last ? C.ink3 : C.emerald }); });
  },
  close(d) {
    const p = svgRoot(); s('rect', { x: 0, y: 0, width: 1920, height: 768, fill: C.ink }, p);
    T(p, 120, 250, 'GovernGraph', 190, { w: 750, display: true, fill: '#fff' });
    T(p, 126, 340, tr('A policy twin for Colombia, built on Relate by Neo4j'), 44, { fill: '#DCE1EE' });
    T(p, 126, 500, String(d.baseline.crossing_year), 110, { w: 750, display: true, fill: '#AEB7D0' }); T(p, 440, 500, tr('to'), 44, { fill: '#DCE1EE' }); T(p, 530, 500, String(d.scenario.crossing_year), 110, { w: 750, display: true, fill: C.sun });
    T(p, 126, 620, 'github.com/ArbeyAragon/GovernGraph', 38, { fill: '#fff', w: 600 });
    T(p, 126, 684, tr('Open source (MIT). Data: World Bank (CC BY 4.0), DANE, DNP, DIAN, Ministry of Finance of Colombia.'), 26, { fill: '#C9D0E3' });
  },
  title(d) {
    const p = svgRoot(); s('rect', { x: 0, y: 0, width: 1920, height: 768, fill: C.ink }, p);
    T(p, 120, 130, tr('Episode') + ' ' + d.episode.slice(1).replace(/^0/, ''), 40, { fill: C.sun, w: 700, display: true });
    wrap(d.course, 62).slice(0, 2).forEach((l, i) => T(p, 120, 220 + i * 62, l, 50, { fill: '#fff', w: 700, display: true }));
    s('rect', { x: 120, y: 400, width: 8, height: 250, fill: C.sun }, p);
    T(p, 160, 440, tr('Objective'), 30, { fill: '#AEB7D0', w: 600 });
    wrap(d.objective, 70).slice(0, 4).forEach((l, i) => T(p, 160, 500 + i * 52, l, 40, { fill: '#fff' }));
  },
  gaps(d) {
    const p = svgRoot(), n = d.rows.length, rh = Math.min(200, 660 / n), x0 = 120, bw = 1100, y0 = 60 + (660 - rh * n) / 2;
    s('rect', { x: 1500, y: 14, width: 26, height: 26, rx: 5, fill: C.indigo }, p); T(p, 1536, 36, 'Colombia', 24, { fill: C.ink2 });
    s('rect', { x: 1680, y: 14, width: 26, height: 26, rx: 5, fill: C.emerald }, p); T(p, 1716, 36, tr('High income'), 24, { fill: C.ink2 });
    d.rows.forEach((r, i) => { const y = y0 + i * rh, max = Math.max(r.col, r.hi) || 1, bh = Math.min(38, rh * 0.2);
      T(p, x0, y + 34, r.label, 32, { w: 700, display: true });
      [[r.col, C.indigo, r.col_year], [r.hi, C.emerald, r.hi_year]].forEach(([v, col, yr], k) => { const yy = y + 54 + k * (bh + 10), w = Math.max(6, v / max * bw);
        s('rect', { x: x0, y: yy, width: bw, height: bh, rx: 6, fill: '#E9ECE8' }, p); s('rect', { x: x0, y: yy, width: w, height: bh, rx: 6, fill: col }, p);
        T(p, x0 + bw + 30, yy + bh - 8, num(v, r.dec), 36, { w: 750, display: true, fill: col }); T(p, x0 + bw + 300, yy + bh - 10, String(yr), 22, { fill: C.ink3 }); }); });
  },
  cards(d) {
    const p = svgRoot(), n = d.items.length, cols = n <= 4 ? Math.min(n, 2) + (n === 3 ? 1 : 0) : 3, rows = Math.ceil(n / cols), gap = 32, W = (1920 - 160 - gap * (cols - 1)) / cols, H = Math.min(290, (620 - gap * (rows - 1)) / rows), y0 = 30 + (620 - (H * rows + gap * (rows - 1))) / 2;
    d.items.forEach((it, i) => { const x = 80 + (i % cols) * (W + gap), y = y0 + Math.floor(i / cols) * (H + gap);
      box(p, x, y, W, H, { stroke: C.line }); s('rect', { x, y, width: 10, height: H, rx: 4, fill: C.emerald }, p);
      T(p, x + 40, y + 70, it.h, 40, { w: 700, display: true });
      wrap(it.t, Math.floor(W / 17)).slice(0, 4).forEach((l, k) => T(p, x + 40, y + 124 + k * 40, l, 29, { fill: C.ink2 })); });
    if (d.nota) T(p, 80, 730, d.nota, 25, { fill: C.coral, w: 600 });
  },
  quiz(d) {
    const p = svgRoot(); wrap(d.p, 70).slice(0, 2).forEach((l, i) => T(p, 120, 90 + i * 60, l, 48, { w: 700, display: true }));
    d.op.forEach((o, i) => { const y = 220 + i * 130, ok = i === d.ok; box(p, 120, y, 1680, 104, { fill: ok ? C.emeraldSoft : '#fff', stroke: ok ? C.emerald : C.line, sw: ok ? 5 : 2 });
      T(p, 160, y + 64, String.fromCharCode(65 + i), 36, { w: 750, display: true, fill: ok ? C.emerald : C.ink3 }); T(p, 230, y + 64, o, 34, { w: ok ? 700 : 400 });
      if (ok) T(p, 1770, y + 64, tr('Correct answer'), 26, { anchor: 'end', fill: C.emerald, w: 700 }); });
    wrap(d.porque, 105).slice(0, 2).forEach((l, i) => T(p, 120, 660 + i * 40, l, 30, { fill: C.ink2 }));
  },
  app(d) { const c = $('canvas'); c.replaceChildren(); const f = document.createElement('iframe'); f.src = d.url; f.title = 'GovernGraph app'; c.append(f); },
};

const q = new URLSearchParams(location.search);
let story = { scenes: [] }, at = Math.max(0, Number(q.get('scene') || 0));
function fit() { const k = Math.min(innerWidth / 1920, innerHeight / 1080); $('stage').style.transform = `scale(${k})`; $('stage').style.left = (innerWidth - 1920 * k) / 2 + 'px'; $('stage').style.top = (innerHeight - 1080 * k) / 2 + 'px'; }
function show(i) {
  at = Math.max(0, Math.min(story.scenes.length - 1, i)); const sc = story.scenes[at]; if (!sc) return;
  $('title').textContent = sc.title; const cap = sc.caption || sc.narration; $('narration').textContent = cap; $('narration').style.fontSize = cap.length > 250 ? '29px' : ''; $('count').textContent = (LANG === 'es' ? 'Paso ' + (at + 1) + ' de ' : 'Step ' + (at + 1) + ' of ') + story.scenes.length;
  DRAW[sc.kind](sc.data);
  $('prev').disabled = at === 0; $('next').disabled = at === story.scenes.length - 1;
}
async function load(video) {
  try { const r = await fetch('/api/storyboard?video=' + encodeURIComponent(video) + '&lang=' + encodeURIComponent(q.get('lang') || 'en')), d = await r.json(); if (!r.ok) throw Error(d.error); story = d; LANG = d.lang === 'es' ? 'es' : 'en'; document.documentElement.lang = LANG; show(at); }
  catch (e) { $('title').textContent = 'The step-by-step view needs the graph'; $('narration').textContent = e.message; }
}
if (q.get('still')) document.body.classList.add('still');
$('video').value = q.get('video') || 'pitch';
$('video').onchange = () => { at = 0; load($('video').value); };
$('prev').onclick = () => show(at - 1); $('next').onclick = () => show(at + 1); $('open').onclick = () => { location.href = '/'; };
addEventListener('keydown', e => { if (e.key === 'ArrowRight') show(at + 1); if (e.key === 'ArrowLeft') show(at - 1); });
addEventListener('resize', fit); fit(); load($('video').value);
