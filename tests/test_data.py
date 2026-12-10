import unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app import load,report,QUERIES,simulate,baseline_facts,get_model
class DataTests(unittest.TestCase):
 def test_balance(self):
  f=load('flows');self.assertEqual(sum(x['amount_cop'] for x in f if x['destination']=='Initial national budget'),523007132456704);self.assertEqual(sum(x['amount_cop'] for x in f if x['origin']=='Initial national budget'),523007132456704)
 def test_sources(self):
  ids={s['id'] for s in load('sources')};self.assertTrue(all(x['source_id'] in ids for name in ['flows','needs','tax','indicators'] for x in load(name)))
 def test_city_scope(self):
  n=load('needs');self.assertEqual(len([r for r in n if r['scope']=='DANE city survey domain' and r['year']==2025]),23);self.assertTrue(all(0<=r['value']<=100 for r in n))
 def test_report(self):
  r=report({n:load(n) for n in QUERIES});self.assertIn('28.0 percent',r);self.assertIn('SOURCES',r);self.assertIn('not a reconciliation',r)

class TwinTests(unittest.TestCase):
 def setUp(self):
  self.m=get_model(None);self.f=baseline_facts(load('indicators'),load('needs'))
 def test_baseline_from_official_data(self):
  self.assertEqual(self.f['gni'],7900);self.assertEqual(self.f['poverty'],28.0);self.assertAlmostEqual(self.f['base_growth'],1.28)
  self.assertEqual(self.m['threshold']['value'],14375)
 def test_no_policy_equals_baseline(self):
  s=simulate(self.m,self.f,{'spend':{p['id']:0 for p in self.m['policies']}})
  self.assertEqual(s['scenario']['gni'],s['baseline']['gni']);self.assertEqual(s['scenario']['cost'],0);self.assertIsNone(s['scenario']['payback_year'])
 def test_more_spending_never_hurts_and_costs_add_up(self):
  lo=simulate(self.m,self.f,{'spend':{p['id']:0.2 for p in self.m['policies']}});hi=simulate(self.m,self.f,{'spend':{p['id']:1.0 for p in self.m['policies']}})
  self.assertTrue(all(a<=b for a,b in zip(lo['scenario']['gni'],hi['scenario']['gni'])))
  self.assertAlmostEqual(hi['scenario']['cost'],len(self.m['policies'])*1.0)
  self.assertLessEqual(hi['scenario']['crossing_year'],lo['scenario']['crossing_year'])
 def test_uncertainty_band_brackets_scenario(self):
  s=simulate(self.m,self.f,{})
  self.assertTrue(all(l<=c<=h for l,c,h in zip(s['low']['gni'],s['scenario']['gni'],s['high']['gni'])))
 def test_inputs_are_clamped(self):
  s=simulate(self.m,self.f,{'spend':{'education':999},'effect_scale':50,'base_growth':99})
  self.assertEqual(s['spend']['education'],3.0);self.assertEqual(s['params']['effect_scale'],2.0);self.assertEqual(s['params']['base_growth'],6.0)

try:
 import relate  # noqa: F401
 HAVE_RELATE=True
except ImportError:
 HAVE_RELATE=False

@unittest.skipUnless(HAVE_RELATE,'relate-db not installed; run tests with .venv/bin/python')
class GraphTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  from app import build_graph
  cls.con=build_graph()
 @classmethod
 def tearDownClass(cls):cls.con.close()
 def test_every_fact_has_source(self):
  from app import EXPLORE,run_cypher
  rows=run_cypher(self.con,EXPLORE['audit']['cypher'])['rows']
  self.assertTrue(rows);self.assertTrue(all(r['without_source']==0 for r in rows))
 def test_all_presets_run(self):
  from app import EXPLORE,run_cypher
  for k,q in EXPLORE.items():self.assertTrue(run_cypher(self.con,q['cypher'])['rows'],k)
 def test_trace(self):
  from app import TRACE,run_cypher
  r=run_cypher(self.con,TRACE,{'id':'gap'})['rows'][0]
  self.assertEqual((r['status'],r['source_id'],r['hops']),('derived_difference','law',2))
 def test_model_in_graph_matches_seed(self):
  g=get_model(self.con);s=get_model(None)
  for k in ('capabilities','policies','links'):self.assertEqual(len(g[k]),len(s[k]))
  a=simulate(g,baseline_facts(load('indicators'),load('needs')),{});b=simulate(s,baseline_facts(load('indicators'),load('needs')),{})
  self.assertEqual(a['scenario']['gni'],b['scenario']['gni'])
 def test_policy_paths_traversal(self):
  from app import PATHS,run_cypher
  rows=run_cypher(self.con,PATHS,{'id':'education'})['rows']
  self.assertEqual(rows[0]['steps'],['Learning from early childhood','Human capital','Productivity']);self.assertAlmostEqual(rows[0]['transmission'],0.35)
 def test_read_only(self):
  with self.assertRaises(Exception):self.con.execute('CREATE (:Hack)').consume()
