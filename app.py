"""GovernGraph: free, local, evidence-first fiscal graph."""
import argparse,json,os,sys,threading,webbrowser
from pathlib import Path
from http.server import SimpleHTTPRequestHandler,HTTPServer
from urllib.parse import urlparse,parse_qs
ROOT=Path(__file__).resolve().parent
DATA=ROOT/'data'
def load(name): return json.loads((DATA/(name+'.json')).read_text())
QUERIES={
 'flows':'MATCH (a:Account)-[:FUNDS]->(f:Flow)-[:DESTINATION]->(b:Account), (f)-[:EVIDENCED_BY]->(s:Source) RETURN f.id AS id, a.name AS origin, b.name AS destination, f.amount_cop AS amount_cop, f.year AS year, f.stage AS stage, s.id AS source_id, f.status AS status ORDER BY id',
 'needs':'MATCH (t:Territory)-[:HAS_OBSERVATION]->(n:Observation)-[:EVIDENCED_BY]->(s:Source) RETURN t.name AS territory, n.year AS year, n.indicator AS indicator, n.value AS value, n.unit AS unit, n.scope AS scope, s.id AS source_id ORDER BY year, territory',
 'sources':'MATCH (s:Source) RETURN s.id AS id, s.publisher AS publisher, s.title AS title, s.url AS url, s.coverage AS coverage ORDER BY id',
 'tax':'MATCH (n:TaxObservation)-[:EVIDENCED_BY]->(s:Source) RETURN n.year AS year,n.indicator AS indicator,n.value_cop AS value_cop,s.id AS source_id,n.status AS status',
}
def build_graph():
 import relate
 # Rebuild in a dedicated disposable store; never delete the user's other files.
 import hashlib
 tag=hashlib.sha256(b''.join((DATA/(n+'.json')).read_bytes() for n in QUERIES)).hexdigest()[:12]
 store=DATA/('govern-'+tag+'.rl')
 con=relate.connect(str(store))
 try:
  existing=con.execute('MATCH (s:Source) RETURN count(s) AS n').single()['n']
  if not existing:
   for s in load('sources'):
    con.execute('CREATE (:Source {id:$id,publisher:$publisher,title:$title,url:$url,coverage:$coverage})',s)
   for f in load('flows'):
    con.execute('MERGE (a:Account {name:$origin}) MERGE (b:Account {name:$destination}) CREATE (f:Flow {id:$id,amount_cop:$amount_cop,year:$year,stage:$stage,status:$status}) CREATE (a)-[:FUNDS]->(f)-[:DESTINATION]->(b) WITH f MATCH (s:Source {id:$source_id}) CREATE (f)-[:EVIDENCED_BY]->(s)',f)
   for n in load('needs'):
    con.execute('MERGE (t:Territory {name:$territory}) CREATE (n:Observation {year:$year,indicator:$indicator,value:$value,unit:$unit,scope:$scope}) CREATE (t)-[:HAS_OBSERVATION]->(n) WITH n MATCH (s:Source {id:$source_id}) CREATE (n)-[:EVIDENCED_BY]->(s)',n)
   for n in load('tax'):
    con.execute('CREATE (n:TaxObservation {year:$year,indicator:$indicator,value_cop:$value_cop,status:$status}) WITH n MATCH (s:Source {id:$source_id}) CREATE (n)-[:EVIDENCED_BY]->(s)',n)
  # Verify that graph projections contain all bundled records.
  for name,q in QUERIES.items():
   if len(con.execute(q).fetchall()) != len(load(name)): raise RuntimeError('Graph record count mismatch: '+name)
 finally:
  con.close()
 # Serve from a read-only connection: Relate itself rejects any write, which makes the
 # judge-facing Cypher console safe without parsing queries.
 return relate.connect(str(store),read_only=True)

# Named, explainable graph questions shown in the Graph Explorer panel.
EXPLORE={
 'schema':{'title':'Graph schema: nodes per label','why':'What the Relate store contains.',
  'cypher':'MATCH (n) RETURN labels(n)[0] AS label, count(*) AS nodes ORDER BY nodes DESC'},
 'relationships':{'title':'Relationship types','why':'How facts, accounts, territories and sources connect.',
  'cypher':'MATCH (a)-[r]->(b) RETURN labels(a)[0] AS from_label, type(r) AS relationship, labels(b)[0] AS to_label, count(*) AS edges ORDER BY edges DESC'},
 'audit':{'title':'Provenance audit: facts without a source','why':'"No source, no number": every fact must reach a Source via EVIDENCED_BY.',
  'cypher':'MATCH (n) WHERE n:Flow OR n:Observation OR n:TaxObservation OPTIONAL MATCH (n)-[:EVIDENCED_BY]->(s:Source) RETURN labels(n)[0] AS fact_type, count(n) AS facts, count(s) AS with_source, count(n)-count(s) AS without_source ORDER BY facts DESC'},
 'derived':{'title':'Derived values (not observed money)','why':'Accounting bridges the platform computes and labels; never shown as collected revenue.',
  'cypher':"MATCH (a:Account)-[:FUNDS]->(f:Flow)-[:DESTINATION]->(b:Account) WHERE f.status STARTS WITH 'derived' RETURN f.id AS flow, a.name AS origin, b.name AS destination, f.amount_cop AS amount_cop, f.status AS status"},
 'coverage':{'title':'Source coverage and data gaps','why':'Which official sources back facts today and which are catalogued but not yet imported.',
  'cypher':'MATCH (s:Source) OPTIONAL MATCH (s)<-[:EVIDENCED_BY]-(fact) RETURN s.id AS source, s.publisher AS publisher, count(fact) AS facts, CASE WHEN count(fact)=0 THEN \'gap: pending import\' ELSE \'in graph\' END AS state ORDER BY facts DESC, source'},
 'poverty_change':{'title':'Poverty change 2024→2025 by territory','why':'Joins two observations of the same territory through the graph.',
  'cypher':'MATCH (t:Territory)-[:HAS_OBSERVATION]->(a:Observation {year:2024}), (t)-[:HAS_OBSERVATION]->(b:Observation {year:2025}) WHERE a.indicator=b.indicator RETURN t.name AS territory, b.scope AS scope, a.value AS pct_2024, b.value AS pct_2025, round((b.value-a.value)*10)/10 AS change_pp ORDER BY change_pp DESC'},
}
TRACE=('MATCH path=(a:Account)-[:FUNDS]->(f:Flow {id:$id})-[:DESTINATION]->(b:Account), (f)-[:EVIDENCED_BY]->(s:Source) '
 'OPTIONAL MATCH (s)<-[:EVIDENCED_BY]-(other) WHERE other<>f '
 'RETURN a.name AS origin, f.id AS flow, f.amount_cop AS amount_cop, f.stage AS stage, f.status AS status, b.name AS destination, '
 's.id AS source_id, s.title AS source_title, s.url AS source_url, length(path) AS hops, count(other) AS other_facts_from_same_source')
MAX_ROWS=500

def plain(v):
 """Turn Relate graph values into JSON-friendly structures."""
 kind=type(v).__name__
 if kind=='Node':return {'_labels':list(v.labels),**{k:plain(x) for k,x in v.properties.items()}}
 if kind=='Relationship':return {'_type':v.type,**{k:plain(x) for k,x in v.properties.items()}}
 if kind=='Path':return {'_path':[plain(n) for n in v.nodes],'_relationships':[r.type for r in v.relationships]}
 if isinstance(v,(list,tuple)):return [plain(x) for x in v]
 if isinstance(v,dict):return {k:plain(x) for k,x in v.items()}
 return v

def run_cypher(con,query,params=None):
 rows=[]
 for r in con.execute(query,params or {}):
  rows.append({k:plain(v) for k,v in dict(r).items()})
  if len(rows)>=MAX_ROWS:break
 return {'cypher':query,'params':params or {},'rows':rows,'truncated':len(rows)>=MAX_ROWS}

def report(data):
 f=data['flows']; n=data['needs']; tax=data['tax'][0]; total=sum(x['amount_cop'] for x in f if x['destination']=='Initial national budget'); a=next(x for x in n if x['territory']=='Colombia' and x['year']==2025)
 lines=[f"Colombia's initial national spending plan for 2025 was {total/1e12:.3f} trillion Colombian pesos. [law]",f"The revenue plan was 511.007 trillion pesos, leaving a 12 trillion financing gap in the original plan. [law, dnp]",f"The tax authority reported gross tax collection of {tax['value_cop']/1e12:.0f} trillion pesos in 2025. This is a separate actual measure, not a reconciliation to budget revenues. [dian]",f"DANE estimated monetary poverty at {a['value']:.1f} percent nationally in 2025. [dane]",'These statistics do not establish that particular expenditures caused changes in poverty. The platform shows evidence, not a recommendation to move legally restricted funds.']
 return '\n\n'.join(lines)+'\n\nSOURCES\n'+'\n'.join(f"[{s['id']}] {s['title']}: {s['url']}" for s in data['sources'] if s['id'] in ['law','dnp','dian','dane'])

def export_parquet():
 import pyarrow as pa,pyarrow.parquet as pq
 for name in QUERIES:
  pq.write_table(pa.Table.from_pylist(load(name)),DATA/(name+'.parquet'),compression='zstd')

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--preview',action='store_true');ap.add_argument('--port',type=int,default=8765);ap.add_argument('--no-browser',action='store_true');ap.add_argument('--parquet',action='store_true');args=ap.parse_args()
 if args.parquet: export_parquet()
 con=None if args.preview else build_graph()
 def getdata():
  if con is None:return {**{n:load(n) for n in QUERIES},'engine':'Static preview — NOT Relate'}
  return {**{n:[dict(r) for r in con.execute(q).fetchall()] for n,q in QUERIES.items()},'engine':'Relate DB — live Cypher queries'}
 class Handler(SimpleHTTPRequestHandler):
  def __init__(self,*a,**kw):super().__init__(*a,directory=str(ROOT/'web'),**kw)
  def reply(self,code,obj):
   b=json.dumps(obj,ensure_ascii=False,default=str).encode();self.send_response(code);self.send_header('Content-Type','application/json; charset=utf-8');self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b)
  def need_graph(self):
   if con is None:self.reply(503,{'error':'Graph Explorer needs full mode with Relate (./run.sh). Preview mode has no graph.'});return False
   return True
  def do_GET(self):
   u=urlparse(self.path);qs=parse_qs(u.query)
   try:
    if u.path in ('/api/data','/api/report'):
     d=getdata();self.reply(200,d if u.path.endswith('data') else {'script':report(d)})
    elif u.path=='/api/explore':
     if not self.need_graph():return
     key=qs.get('q',[''])[0]
     if key=='':self.reply(200,{k:{'title':v['title'],'why':v['why'],'cypher':v['cypher']} for k,v in EXPLORE.items()});return
     if key not in EXPLORE:self.reply(404,{'error':'Unknown question'});return
     self.reply(200,{**run_cypher(con,EXPLORE[key]['cypher']),'title':EXPLORE[key]['title'],'why':EXPLORE[key]['why']})
    elif u.path=='/api/trace':
     if not self.need_graph():return
     self.reply(200,run_cypher(con,TRACE,{'id':qs.get('id',[''])[0]}))
    else:super().do_GET()
   except Exception as e:self.reply(500,{'error':str(e)})
  def do_POST(self):
   if urlparse(self.path).path!='/api/cypher':self.reply(404,{'error':'Not found'});return
   if not self.need_graph():return
   try:
    n=int(self.headers.get('Content-Length') or 0)
    if n>8000:self.reply(413,{'error':'Query too long'});return
    q=(json.loads(self.rfile.read(n) or b'{}').get('query') or '').strip()
    if not q:self.reply(400,{'error':'Empty query'});return
    self.reply(200,run_cypher(con,q))
   except Exception as e:self.reply(400,{'error':str(e),'note':'The console is read-only: Relate rejects writes.'})
 server=HTTPServer(('127.0.0.1',args.port),Handler);url=f'http://127.0.0.1:{args.port}';print(url,flush=True)
 if not args.no_browser:threading.Timer(.5,lambda:webbrowser.open(url)).start()
 try:server.serve_forever()
 except KeyboardInterrupt:pass
 finally:
  server.server_close()
  if con:con.close()
if __name__=='__main__':main()
