import unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app import load,report,QUERIES
class DataTests(unittest.TestCase):
 def test_balance(self):
  f=load('flows');self.assertEqual(sum(x['amount_cop'] for x in f if x['destination']=='Initial national budget'),523007132456704);self.assertEqual(sum(x['amount_cop'] for x in f if x['origin']=='Initial national budget'),523007132456704)
 def test_sources(self):
  ids={s['id'] for s in load('sources')};self.assertTrue(all(x['source_id'] in ids for name in ['flows','needs','tax'] for x in load(name)))
 def test_city_scope(self):
  n=load('needs');self.assertEqual(len([r for r in n if r['scope']=='DANE city survey domain' and r['year']==2025]),23);self.assertTrue(all(0<=r['value']<=100 for r in n))
 def test_report(self):
  r=report({n:load(n) for n in QUERIES});self.assertIn('28.0 percent',r);self.assertIn('SOURCES',r);self.assertIn('not a reconciliation',r)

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
 def test_read_only(self):
  with self.assertRaises(Exception):self.con.execute('CREATE (:Hack)').consume()
