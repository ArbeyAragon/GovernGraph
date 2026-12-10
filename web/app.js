'use strict';
const $ = id => document.getElementById(id);
const NS = 'http://www.w3.org/2000/svg';
const num = (n, d = 0) => new Intl.NumberFormat('en', { maximumFractionDigits: d, minimumFractionDigits: d }).format(n);
const usd = n => '$' + num(n);
const el = (tag, text, cls) => { const e = document.createElement(tag); if (text !== undefined) e.textContent = text; if (cls) e.className = cls; return e; };
const svg = (tag, attrs, parent, text) => { const e = document.createElementNS(NS, tag); for (const [k, v] of Object.entries(attrs || {})) e.setAttribute(k, v); if (text !== undefined) e.textContent = text; if (parent) parent.append(e); return e; };
const C = { ink: '#17203A', ink2: '#465068', ink3: '#6B748A', line: '#D9DED8', emerald: '#0B7A5B', emeraldSoft: '#D7EDE5', indigo: '#3F4E8C', indigoSoft: '#E3E6F3', coral: '#C2452F' };

async function api(url, body) {
  const r = await fetch(url, body ? { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) } : undefined);
  const d = await r.json();
  if (!r.ok) throw Error(d.error || 'Request failed (' + r.status + ')');
  return d;
}

let D, TWIN, SIM, selectedPolicy, ASK = new URLSearchParams(location.search).get('ask');

/* ------------------------------------------------------------ policy twin */
const MIXES = {
  'Balanced': null,
  'No new policy': () => 0,
  'People first': p => ({ education: 1.2, research: 0.4, formalization: 0.2, rural: 0.2 }[p.id] || 0),
  'Fast results': p => ({ justice: 0.5, formalization: 0.5, infrastructure: 0.6, rural: 0.4 }[p.id] || 0),
};

function buildLevers() {
  const list = $('leverList'); list.replaceChildren();
  for (const p of TWIN.model.policies) {
    const box = el('div', undefined, 'lever'), top = el('div', undefined, 'lever-top');
    const label = el('label', p.name); label.htmlFor = 'lv-' + p.id;
    const out = el('output'); out.id = 'out-' + p.id;
    top.append(label, out);
    const input = el('input'); Object.assign(input, { type: 'range', id: 'lv-' + p.id, min: 0, max: 2, step: 0.1, value: p.default_spend });
    input.addEventListener('input', () => { pressMix(null); runSim(); });
    box.append(top, el('p', p.plain), input, el('small', 'First effects around ' + (TWIN.model.defaults.start_year + p.lag + 1)));
    list.append(box);
  }
  for (const name of Object.keys(MIXES)) {
    const b = el('button', name); b.type = 'button'; b.setAttribute('aria-pressed', name === 'Balanced');
    b.onclick = () => { for (const p of TWIN.model.policies) $('lv-' + p.id).value = MIXES[name] ? MIXES[name](p) : p.default_spend; pressMix(name); runSim(); };
    $('mixes').append(b);
  }
  $('pGrowth').value = TWIN.facts.base_growth;
  $('growthWindow').textContent = TWIN.facts.base_growth_window;
  for (const id of ['pGrowth', 'pScale', 'pElastic']) $(id).addEventListener('input', runSim);
}
function pressMix(name) { for (const b of $('mixes').children) b.setAttribute('aria-pressed', b.textContent === name); }

let simTimer;
function runSim() {
  const spend = {}; let total = 0;
  for (const p of TWIN.model.policies) { const v = Number($('lv-' + p.id).value); spend[p.id] = v; total += v; $('out-' + p.id).textContent = num(v, 1) + '% of GDP'; }
  $('total').textContent = num(total, 1) + '% of GDP a year';
  $('oGrowth').textContent = num($('pGrowth').value, 2) + '% a year';
  $('oScale').textContent = num($('pScale').value, 1) + '×';
  $('oElastic').textContent = num($('pElastic').value, 1);
  clearTimeout(simTimer);
  simTimer = setTimeout(async () => {
    try {
      SIM = await api('/api/simulate', { spend, base_growth: Number($('pGrowth').value), effect_scale: Number($('pScale').value), poverty_elasticity: Number($('pElastic').value) });
      renderSim();
    } catch (e) { $('chartDesc').textContent = e.message; }
  }, 60);
}

const yearText = (y, end) => y ? String(y) : 'After ' + end;
function renderSim() {
  const s = SIM, end = s.end_year, at = (run, key, year) => run[key][run.years.indexOf(year)];
  $('yearBase').textContent = yearText(s.baseline.crossing_year, end);
  $('yearScenario').textContent = yearText(s.scenario.crossing_year, end);
  const same = s.scenario.cost === 0;
  $('yearRange').textContent = same ? 'No new policy selected' :
    'Between ' + yearText(s.high.crossing_year, end).toLowerCase() + ' and ' + yearText(s.low.crossing_year, end).toLowerCase() + ', depending on how well policies work';
  $('tPoverty').textContent = num(at(s.scenario, 'poverty', 2050), 1) + '%';
  $('tPovertyNote').textContent = num(at(s.baseline, 'poverty', 2050), 1) + '% without new policy. ' + num(TWIN.facts.poverty, 1) + '% today (DANE).';
  $('tVuln').textContent = num(at(s.scenario, 'vulnerable', 2050), 1) + '%';
  $('tVulnNote').textContent = num(TWIN.facts.vulnerable, 1) + '% today, ' + num(TWIN.facts.vulnerable_floor, 1) + '% in high-income economies (World Bank).';
  $('tCost').textContent = num(s.scenario.cost, 1) + '% of GDP';
  $('tCostNote').textContent = same ? 'Nothing to pay for.' : s.scenario.payback_year ? 'Per year. Extra tax revenue covers it from ' + s.scenario.payback_year + '.' : 'Per year. Extra tax revenue does not cover it before ' + end + '.';
  drawChart(); drawRanking();
}

function drawChart() {
  const s = SIM, root = $('chart'); root.replaceChildren();
  const W = 760, H = 400, m = { l: 58, r: 132, t: 16, b: 34 }, x0 = 2010, x1 = s.end_year, yMax = Math.max(22000, s.threshold * 1.5);
  const X = y => m.l + (y - x0) / (x1 - x0) * (W - m.l - m.r), Y = v => H - m.b - Math.min(v, yMax) / yMax * (H - m.t - m.b);
  for (let v = 0; v <= yMax; v += 5000) { svg('line', { x1: m.l, x2: W - m.r, y1: Y(v), y2: Y(v), stroke: C.line, 'stroke-width': 1 }, root); svg('text', { x: m.l - 8, y: Y(v) + 4, 'text-anchor': 'end', 'font-size': 12, fill: C.ink3 }, root, usd(v)); }
  for (let y = 2010; y <= x1; y += 10) svg('text', { x: X(y), y: H - 12, 'text-anchor': 'middle', 'font-size': 12, fill: C.ink3 }, root, y);
  const start = TWIN.model.defaults.start_year;
  svg('line', { x1: X(start), x2: X(start), y1: m.t, y2: H - m.b, stroke: C.ink3, 'stroke-width': 1, 'stroke-dasharray': '2 4' }, root);
  svg('text', { x: X(start) + 6, y: H - m.b - 8, 'font-size': 12, fill: C.ink3 }, root, 'Simulated from here');
  const path = (years, vals) => years.map((y, i) => (i ? 'L' : 'M') + X(y).toFixed(1) + ' ' + Y(vals[i]).toFixed(1)).join(' ');
  // uncertainty band
  const yrs = s.scenario.years;
  svg('path', { d: path(yrs, s.high.gni) + ' ' + yrs.slice().reverse().map((y, i) => 'L' + X(y).toFixed(1) + ' ' + Y(s.low.gni[yrs.length - 1 - i]).toFixed(1)).join(' ') + 'Z', fill: C.emeraldSoft }, root);
  // threshold
  svg('line', { x1: m.l, x2: W - m.r, y1: Y(s.threshold), y2: Y(s.threshold), stroke: C.ink, 'stroke-width': 1.5 }, root);
  svg('text', { x: m.l + 6, y: Y(s.threshold) - 7, 'font-size': 13, 'font-weight': 600, fill: C.ink }, root, 'High-income line ' + usd(s.threshold));
  const hist = TWIN.facts.history;
  svg('path', { d: path(hist.map(h => h.year), hist.map(h => h.value)), fill: 'none', stroke: C.ink, 'stroke-width': 2, 'stroke-linejoin': 'round' }, root);
  svg('path', { d: path(yrs, s.baseline.gni), fill: 'none', stroke: C.indigo, 'stroke-width': 2, 'stroke-dasharray': '6 5' }, root);
  svg('path', { d: path(yrs, s.scenario.gni), fill: 'none', stroke: C.emerald, 'stroke-width': 2.5, 'stroke-linejoin': 'round' }, root);
  // crossing markers and end labels
  const mark = (run, color) => { if (!run.crossing_year) return; svg('circle', { cx: X(run.crossing_year), cy: Y(s.threshold), r: 5, fill: color, stroke: '#fff', 'stroke-width': 2 }, root); };
  mark(s.baseline, C.indigo); mark(s.scenario, C.emerald);
  const last = yrs.length - 1; let yb = Y(s.baseline.gni[last]), ys = Y(s.scenario.gni[last]);
  if (Math.abs(yb - ys) < 30) { const mid = (yb + ys) / 2; ys = mid - 15; yb = mid + 15; }
  const endLabel = (y, title, v, color) => { svg('text', { x: W - m.r + 8, y: y, 'font-size': 12.5, 'font-weight': 600, fill: color }, root, title); svg('text', { x: W - m.r + 8, y: y + 15, 'font-size': 12.5, fill: C.ink2 }, root, usd(v) + ' in ' + x1); };
  if (s.scenario.cost > 0) endLabel(Math.max(m.t + 10, ys), 'With your mix', s.scenario.gni[last], C.emerald);
  endLabel(Math.max(m.t + 40, yb), 'Without new policy', s.baseline.gni[last], C.indigo);
  // hover layer
  const cross = svg('line', { y1: m.t, y2: H - m.b, stroke: C.ink2, 'stroke-width': 1, visibility: 'hidden' }, root);
  const hit = svg('rect', { x: m.l, y: m.t, width: W - m.l - m.r, height: H - m.t - m.b, fill: 'transparent' }, root), tip = $('tip');
  hit.addEventListener('pointermove', ev => {
    const box = root.getBoundingClientRect(), px = (ev.clientX - box.left) / box.width * W;
    const year = Math.round(Math.max(x0, Math.min(x1, x0 + (px - m.l) / (W - m.l - m.r) * (x1 - x0))));
    cross.setAttribute('x1', X(year)); cross.setAttribute('x2', X(year)); cross.setAttribute('visibility', 'visible');
    tip.replaceChildren(el('strong', String(year)));
    const line = t => { tip.append(el('br'), document.createTextNode(t)); };
    if (year <= start) { const h = hist.find(h => h.year === year); if (h) line('Observed ' + usd(h.value)); }
    if (year >= start) { const i = yrs.indexOf(year); line('With your mix ' + usd(s.scenario.gni[i]) + ' (' + usd(s.low.gni[i]) + ' to ' + usd(s.high.gni[i]) + ')'); line('Without new policy ' + usd(s.baseline.gni[i])); }
    tip.hidden = false; tip.style.left = (X(year) / W * box.width) + 'px'; tip.style.top = (ev.clientY - box.top) + 'px';
  });
  hit.addEventListener('pointerleave', () => { tip.hidden = true; cross.setAttribute('visibility', 'hidden'); });
  $('chartDesc').textContent = 'Income per person starts at ' + usd(TWIN.facts.gni) + ' in ' + start + '. Without new policy it crosses the high-income line of ' + usd(s.threshold) + ' in ' + yearText(s.baseline.crossing_year, x1) + '; with the chosen mix, in ' + yearText(s.scenario.crossing_year, x1) + '.';
}

function drawRanking() {
  const box = $('ranking'); box.replaceChildren();
  const max = Math.max(1, ...SIM.ranking.map(r => r.gni_gain_2050));
  for (const r of SIM.ranking) {
    const row = el('div', undefined, 'rank-row'), track = el('div', undefined, 'rank-track'), bar = el('div', undefined, 'rank-bar');
    bar.style.width = (r.gni_gain_2050 / max * 100) + '%'; track.append(bar);
    const val = el('div', '+' + usd(r.gni_gain_2050), 'rank-val');
    val.append(el('small', 'poverty ' + num(r.poverty_change_2050, 1) + ' pts'));
    row.title = 'First effects around ' + r.first_effect_year;
    row.append(el('div', r.name), track, val); box.append(row);
  }
}

/* ------------------------------------------------------------ mechanism graph */
function drawMechanism() {
  const root = $('mech'); root.replaceChildren();
  const m = TWIN.model, cols = { policy: 20, foundation: 290, engine: 560, outcome: 800 }, W = 170, H = 44;
  const pos = {};
  const place = (items, x, key) => { const gap = 440 / items.length; items.forEach((it, i) => pos[key + it.id] = { x, y: 28 + gap * i + gap / 2 - H / 2, item: it }); };
  place(m.policies, cols.policy, 'p:');
  for (const kind of ['foundation', 'engine', 'outcome']) place(m.capabilities.filter(c => c.kind === kind), cols[kind], 'c:');
  // downstream set of the selected policy
  const active = new Set(), activeEdges = new Set(), sel = m.policies.find(p => p.id === selectedPolicy);
  if (sel) { const queue = [sel.target]; active.add('p:' + sel.id); activeEdges.add('p:' + sel.id + '>' + sel.target);
    while (queue.length) { const c = queue.shift(); if (active.has('c:' + c)) continue; active.add('c:' + c); for (const l of m.links) if (l.from === c) { activeEdges.add(l.from + '>' + l.to); queue.push(l.to); } } }
  const edge = (a, b, key, w, title) => {
    const on = activeEdges.has(key), x1 = a.x + W, y1 = a.y + H / 2, x2 = b.x, y2 = b.y + H / 2, dx = Math.max(60, (x2 - x1) / 2);
    const p = svg('path', { d: `M${x1} ${y1} C${x1 + dx} ${y1},${x2 - dx} ${y2},${x2} ${y2}`, fill: 'none', stroke: on ? C.emerald : '#B9C0CF', 'stroke-width': w, opacity: on ? 1 : .55 }, root);
    svg('title', {}, p, title);
  };
  for (const l of m.links) {
    const a = pos['c:' + l.from], b = pos['c:' + l.to];
    if (a.x === b.x) { // same column: bow out to the right
      const on = activeEdges.has(l.from + '>' + l.to), x = a.x + W, y1 = a.y + H / 2, y2 = b.y + H / 2;
      const p = svg('path', { d: `M${x} ${y1} C${x + 46} ${y1},${x + 46} ${y2},${x} ${y2}`, fill: 'none', stroke: on ? C.emerald : '#B9C0CF', 'stroke-width': 1 + l.strength * 5, opacity: on ? 1 : .55 }, root);
      svg('title', {}, p, `${a.item.name} to ${b.item.name}: ${l.rationale} Assumed strength ${l.strength}, delay ${l.lag} years.`);
    } else edge(a, b, l.from + '>' + l.to, 1 + l.strength * 5, `${a.item.name} to ${b.item.name}: ${l.rationale} Assumed strength ${l.strength}, delay ${l.lag} years.`);
  }
  for (const p of m.policies) edge(pos['p:' + p.id], pos['c:' + p.target], 'p:' + p.id + '>' + p.target, 2, `${p.name} strengthens ${pos['c:' + p.target].item.name} after ${p.lag} years.`);
  const wrapText = (t, max) => { const words = t.split(' '), lines = ['']; for (const w of words) { if ((lines[lines.length - 1] + ' ' + w).trim().length > max) lines.push(w); else lines[lines.length - 1] = (lines[lines.length - 1] + ' ' + w).trim(); } return lines.slice(0, 2); };
  for (const [key, n] of Object.entries(pos)) {
    const isPolicy = key.startsWith('p:'), on = active.has(key), g = svg('g', isPolicy ? { tabindex: 0, role: 'button', 'aria-label': 'Follow ' + n.item.name, style: 'cursor:pointer' } : {}, root);
    const fill = isPolicy ? (on ? C.ink : '#fff') : on ? C.emeraldSoft : n.item.kind === 'outcome' ? '#FCEFC4' : C.indigoSoft;
    svg('rect', { x: n.x, y: n.y, width: W, height: H, rx: 8, fill, stroke: isPolicy ? C.ink : on ? C.emerald : 'none', 'stroke-width': 1.5 }, g);
    const lines = wrapText(n.item.name, 24);
    lines.forEach((t, i) => svg('text', { x: n.x + 10, y: n.y + H / 2 + 4 + (i - (lines.length - 1) / 2) * 15, 'font-size': 12.5, 'font-weight': 600, fill: isPolicy && on ? '#fff' : C.ink }, g, t));
    if (!isPolicy) svg('title', {}, g, n.item.plain);
    if (isPolicy) { const go = () => selectPolicy(n.item.id); g.addEventListener('click', go); g.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); go(); } }); }
  }
  for (const [label, x] of [['Policies', cols.policy], ['Foundations', cols.foundation], ['Engines of growth', cols.engine], ['What people feel', cols.outcome]])
    svg('text', { x, y: 16, 'font-size': 13, fill: C.ink3 }, root, label);
}

async function selectPolicy(id) {
  selectedPolicy = id;
  for (const b of $('policyTabs').children) b.setAttribute('aria-pressed', b.dataset.id === id);
  drawMechanism();
  const p = TWIN.model.policies.find(p => p.id === id), box = $('policyDetail');
  box.replaceChildren(el('h3', p.name), el('p', p.plain + ' ' + p.rationale));
  try {
    const d = await api('/api/paths?id=' + encodeURIComponent(id));
    if (selectedPolicy !== id) return;
    const more = el('details', undefined, 'fold'); more.append(el('summary', 'Show the weaker routes'));
    d.rows.forEach((r, n) => {
      const row = el('div', undefined, 'route');
      r.steps.forEach((s, i) => { if (i) row.append(el('span', 'then', 'route-sep')); row.append(el('span', s, 'step' + (i === 0 ? ' first' : i === r.steps.length - 1 ? ' last' : ''))); });
      row.append(el('span', num(r.transmission * 100) + '% of the effect arrives, after about ' + r.years_to_arrive + ' years', 'route-meta'));
      (n < 5 ? box : more).append(row);
    });
    if (d.rows.length > 5) box.append(more);
    const det = el('details', undefined, 'fold'); det.append(el('summary', 'Cypher that found these routes'), el('pre', d.cypher + '\n// params: ' + JSON.stringify(d.params), 'code')); box.append(det);
  } catch (e) { box.append(el('p', e.message)); }
}

function buildMechanism() {
  for (const p of TWIN.model.policies) { const b = el('button', p.name); b.type = 'button'; b.dataset.id = p.id; b.onclick = () => selectPolicy(p.id); $('policyTabs').append(b); }
  const names = Object.fromEntries(TWIN.model.capabilities.map(c => [c.id, c.name]));
  table($('assumptions'), TWIN.model.links.map(l => ({ Cause: names[l.from], Effect: names[l.to], 'Share passed on': l.strength, 'Delay (years)': l.lag, Why: l.rationale })));
  selectPolicy(TWIN.model.policies[0].id);
}

/* ------------------------------------------------------------ gaps */
const SHORT = { 'NY.GNP.PCAP.CD': 'Income per person (GNI, US$)', 'SL.GDP.PCAP.EM.KD': 'Output per worker (PPP $)', 'SE.LPV.PRIM': 'Children who cannot read a simple text by age 10 (%)', 'SE.TER.ENRR': 'Tertiary enrolment (%)', 'GB.XPD.RSDV.GD.ZS': 'R&D spending (% of GDP)', 'TX.VAL.TECH.MF.ZS': 'High-tech share of manufactured exports (%)', 'LP.LPI.OVRL.XQ': 'Logistics performance (1 to 5)', 'IT.NET.USER.ZS': 'People using the internet (%)', 'NE.GDI.TOTL.ZS': 'Investment (% of GDP)', 'SL.EMP.VULN.ZS': 'Vulnerable employment (%)', 'SL.UEM.TOTL.ZS': 'Unemployment (%)', 'GC.TAX.TOTL.GD.ZS': 'Central government tax revenue (% of GDP)', 'EG.ELC.ACCS.RU.ZS': 'Rural access to electricity (%)' };
function renderGaps() {
  const latest = D.indicators.filter(r => r.kind === 'latest'), box = $('gapList'); box.replaceChildren();
  const caps = [{ id: 'income', name: 'Income' }, ...TWIN.model.capabilities];
  for (const cap of caps) {
    const rows = latest.filter(r => r.capability === cap.id && r.economy_id === 'COL').map(c => ({ c, h: latest.find(r => r.code === c.code && r.economy_id === 'XD') })).filter(p => p.h && SHORT[p.c.code]);
    if (!rows.length) continue;
    const group = el('div', undefined, 'gap-group'), list = el('div'); group.append(el('h3', cap.name), list);
    for (const { c, h } of rows) {
      const share = Math.max(0, Math.min(1, c.higher_is_better ? c.value / h.value : h.value / c.value));
      const row = el('div', undefined, 'gap-row'), track = el('div', undefined, 'gap-track'), fill = el('div', undefined, 'gap-fill');
      fill.style.width = (share * 100) + '%'; track.append(fill); track.title = num(share * 100) + '% of the high-income level';
      const d = c.value >= 1000 ? 0 : c.value >= 10 ? 1 : 2, vals = el('div', undefined, 'gap-vals');
      const a = el('a'); a.href = c.source_url; a.target = '_blank'; a.rel = 'noopener noreferrer'; a.append(el('b', num(c.value, d)));
      vals.append('Colombia ', a, ' (' + c.year + '), high income ' + num(h.value, d) + ' (' + h.year + ')');
      row.append(el('div', SHORT[c.code]), track, vals); list.append(row);
    }
    box.append(group);
  }
}

/* ------------------------------------------------------------ budget sankey */
function sourceLink(id) { const s = D.sources.find(s => s.id === id), a = el('a', s.title); a.href = s.url; a.target = '_blank'; a.rel = 'noopener noreferrer'; return a; }
function drawSankey() {
  const root = $('sankey'); root.replaceChildren();
  const hub = 'Initial national budget', ins = D.flows.filter(f => f.destination === hub).sort((a, b) => b.amount_cop - a.amount_cop), outs = D.flows.filter(f => f.origin === hub).sort((a, b) => b.amount_cop - a.amount_cop);
  const total = ins.reduce((s, f) => s + f.amount_cop, 0), scale = 300 / total, slot = 34, top = 34;
  const layout = rows => { let y = top; return rows.map(f => { const h = f.amount_cop * scale, o = { f, y, h }; y += Math.max(h, slot - 8) + 10; return o; }); };
  const L = layout(ins), R = layout(outs.filter(f => f.amount_cop * scale > 0.01));
  const height = Math.max(L[L.length - 1].y + 50, R[R.length - 1].y + 50, top + 300 + 40), W = 980, xl = 270, xr = 710, xm1 = 480, xm2 = 500;
  root.setAttribute('viewBox', `0 0 ${W} ${height}`);
  const hatch = svg('pattern', { id: 'hatch', width: 6, height: 6, patternUnits: 'userSpaceOnUse', patternTransform: 'rotate(45)' }, svg('defs', {}, root));
  svg('rect', { width: 6, height: 6, fill: '#F8E3DE' }, hatch); svg('line', { x1: 0, y1: 0, x2: 0, y2: 6, stroke: C.coral, 'stroke-width': 2 }, hatch);
  const head = (x, t, anchor) => svg('text', { x, y: 16, 'font-size': 13, fill: C.ink3, 'text-anchor': anchor }, root, t);
  head(xl - 12, 'Where it comes from', 'end'); head((xm1 + xm2) / 2, 'National budget, ' + num(total / 1e12, 2) + ' trillion pesos', 'middle'); head(xr + 12, 'Where it goes', 'start');
  let mid = top;
  const ribbon = (n, left) => {
    const derived = n.f.status.startsWith('derived'), x1 = left ? xl : xm2, x2 = left ? xm1 : xr, y1 = left ? n.y : mid, y2 = left ? mid : n.y, cx = (x2 - x1) / 2;
    const p = svg('path', { d: `M${x1} ${y1} C${x1 + cx} ${y1},${x2 - cx} ${y2},${x2} ${y2} L${x2} ${y2 + n.h} C${x2 - cx} ${y2 + n.h},${x1 + cx} ${y1 + n.h},${x1} ${y1 + n.h}Z`, fill: derived ? 'url(#hatch)' : left ? C.indigo : C.emerald, opacity: derived ? .8 : .45, tabindex: 0, role: 'button', 'aria-label': `${n.f.origin} to ${n.f.destination}, ${num(n.f.amount_cop / 1e12, 2)} trillion pesos` }, root);
    svg('title', {}, p, `${left ? n.f.origin : n.f.destination}: COP ${num(n.f.amount_cop / 1e12, 2)} trillion`);
    const pick = () => { root.querySelectorAll('path.on').forEach(e => e.classList.remove('on')); p.classList.add('on'); showFlow(n.f); };
    p.addEventListener('click', pick); p.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); pick(); } });
    svg('rect', { x: left ? xl - 6 : xr, y: n.y, width: 6, height: Math.max(n.h, 1.5), fill: derived ? C.coral : left ? C.indigo : C.emerald }, root);
    const tx = left ? xl - 14 : xr + 14, anchor = left ? 'end' : 'start', ty = n.y + Math.max(n.h, slot - 8) / 2;
    svg('text', { x: tx, y: ty - 2, 'font-size': 13.5, 'font-weight': 600, fill: C.ink, 'text-anchor': anchor }, root, (left ? n.f.origin : n.f.destination) + (derived ? ' (derived)' : ''));
    svg('text', { x: tx, y: ty + 14, 'font-size': 12.5, fill: C.ink2, 'text-anchor': anchor }, root, n.f.amount_cop >= 1e11 ? num(n.f.amount_cop / 1e12, 2) + ' trillion' : 'COP ' + num(n.f.amount_cop));
    mid += n.h;
  };
  L.forEach(n => ribbon(n, true)); mid = top; R.forEach(n => ribbon(n, false));
  svg('rect', { x: xm1, y: top, width: xm2 - xm1, height: 300, fill: C.ink }, root);
}
async function showFlow(f) {
  const box = $('detail'); box.replaceChildren(el('strong', `${f.origin} to ${f.destination}: COP ${num(f.amount_cop / 1e12, 2)} trillion`), el('br'));
  box.append(f.status.startsWith('derived') ? 'A value this platform derived, not money that was collected or spent. ' : 'Official figure, ' + f.year + ' initial plan. ', 'Source: ', sourceLink(f.source_id));
  try {
    const d = await api('/api/trace?id=' + encodeURIComponent(f.id)), r = d.rows[0]; if (!r) return;
    const row = el('div', undefined, 'route');
    [[r.origin, 'step first'], ['funds', 'route-sep'], ['Flow "' + r.flow + '"', 'step'], ['goes to', 'route-sep'], [r.destination, 'step'], ['evidenced by', 'route-sep'], [r.source_title, 'step last']].forEach(([t, c]) => row.append(el('span', t, c)));
    box.append(row, el('small', `Path of ${r.hops} hops in the graph. ${r.other_facts_from_same_source} other facts cite the same document.`));
    const det = el('details', undefined, 'fold'); det.append(el('summary', 'Cypher used'), el('pre', d.cypher, 'code')); box.append(det);
  } catch (e) { box.append(el('br'), el('small', e.message)); }
}

/* ------------------------------------------------------------ poverty */
function renderPoverty() {
  const year = Number($('year').value), rows = D.needs.filter(n => n.year === year).sort((a, b) => b.value - a.value), box = $('povertyBars'); box.replaceChildren();
  const max = Math.max(...rows.map(r => r.value));
  for (const r of rows) {
    const row = el('div', undefined, 'bar-row' + (r.scope === 'DANE city survey domain' ? '' : ' total')), track = el('div', undefined, 'bar-track'), fill = el('div', undefined, 'bar-fill');
    fill.style.width = (r.value / max * 100) + '%'; track.append(fill); row.title = r.territory + ', ' + year + ': ' + num(r.value, 1) + '% (' + r.scope + ')';
    row.append(el('div', r.territory), track, el('div', num(r.value, 1) + '%', 'bar-val')); box.append(row);
  }
}

/* ------------------------------------------------------------ graph explorer */
const cell = v => v === null || v === undefined ? 'n/a' : typeof v === 'number' ? num(v, Number.isInteger(v) ? 0 : 2) : typeof v === 'object' ? (Array.isArray(v) && v.every(x => typeof x !== 'object') ? v.join(' > ') : JSON.stringify(v)) : String(v);
function table(t, rows) {
  t.replaceChildren(); if (!rows.length) { t.append(el('caption', 'The query ran and returned no rows.')); return; }
  const cols = Object.keys(rows[0]), head = el('tr'); cols.forEach(c => head.append(el('th', c)));
  const th = el('thead'); th.append(head); const tb = el('tbody');
  rows.forEach(r => { const tr = el('tr'); cols.forEach(c => tr.append(el('td', /year/i.test(c) && Number.isInteger(r[c]) ? String(r[c]) : cell(r[c])))); tb.append(tr); }); t.append(th, tb);
}
function showResult(d) { $('cypher').textContent = d.cypher; table($('result'), d.rows); if (d.truncated) $('result').append(el('caption', 'Showing the first 500 rows.')); }
function showError(e) { const c = el('caption', e.message, 'error'); $('result').replaceChildren(c); }
async function buildExplorer() {
  const press = b => { for (const x of $('presets').children) x.setAttribute('aria-pressed', x === b); };
  try {
    const qs = await api('/api/explore'); let first = true;
    for (const [key, q] of Object.entries(qs)) {
      const b = el('button', q.title); b.type = 'button';
      b.onclick = async () => { press(b); $('why').textContent = q.why; try { showResult(await api('/api/explore?q=' + encodeURIComponent(key))); } catch (e) { showError(e); } };
      $('presets').append(b); if (ASK ? key === ASK : first) { first = false; b.click(); }
    }
  } catch (e) { $('why').textContent = e.message; $('cypher').hidden = true; }
  $('run').onclick = async () => { press(null); $('why').textContent = 'Your query, run read-only on Relate.'; $('cypher').hidden = false; try { showResult(await api('/api/cypher', { query: $('console').value })); } catch (e) { $('cypher').textContent = $('console').value; showError(e); } };
}

/* ------------------------------------------------------------ sources + script */
function renderSources() {
  const used = new Set([...D.flows, ...D.needs, ...D.tax, ...D.indicators].map(r => r.source_id)); used.add('wbclass');
  const box = $('sourceList'); box.replaceChildren();
  const order = s => s.id === 'model' ? 1 : used.has(s.id) ? 0 : 2;
  for (const s of D.sources.slice().sort((a, b) => order(a) - order(b))) {
    const kind = order(s), div = el('div', undefined, 'source' + (kind === 2 ? ' pending' : '')), a = sourceLink(s.id);
    div.append(a, el('span', ['In use', 'Assumptions', 'Pending'][kind], 'tag' + ['', ' model', ' pending'][kind]), el('p', s.publisher + '. ' + s.coverage)); box.append(div);
  }
}
let script = '';
$('generate').onclick = async () => { try { script = (await api('/api/report')).script; $('script').textContent = script; $('script').hidden = false; $('download').disabled = false; } catch (e) { $('script').textContent = e.message; $('script').hidden = false; } };
$('download').onclick = () => { const u = URL.createObjectURL(new Blob([script], { type: 'text/plain' })), a = el('a'); a.href = u; a.download = 'governgraph-script.txt'; a.click(); URL.revokeObjectURL(u); };

/* ------------------------------------------------------------ start */
async function init() {
  [D, TWIN] = await Promise.all([api('/api/data'), api('/api/twin')]);
  const eng = $('engine'); eng.textContent = D.engine; eng.classList.add(D.live ? 'live' : 'off');
  $('factGni').textContent = usd(TWIN.facts.gni) + ' (' + TWIN.facts.gni_year + ')';
  $('factLine').textContent = usd(TWIN.model.threshold.value);
  buildLevers(); runSim(); buildMechanism(); renderGaps(); drawSankey(); renderPoverty(); renderSources(); buildExplorer();
  $('year').onchange = renderPoverty;
  // deep links: ?flow=<id> selects a budget stream, ?ask=<question> runs an explorer question
  const q = new URLSearchParams(location.search);
  if (q.get('flow')) { const f = D.flows.find(f => f.id === q.get('flow')); if (f) showFlow(f); }
  if (q.get('ask')) ASK = q.get('ask');
  // content above a section arrives after load, so land on the requested section again once it has settled
  if (location.hash && (q.has('flow') || q.has('ask') || q.has('shot'))) {
    const land = () => { const t = document.querySelector(location.hash); if (t) { document.documentElement.style.scrollBehavior = 'auto'; t.scrollIntoView(); } };
    land(); setTimeout(land, 500); setTimeout(land, 1500);
  }
}
init().catch(e => { const eng = $('engine'); eng.textContent = 'Could not load data: ' + e.message; eng.classList.add('off'); });
