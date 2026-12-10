"""Fetch a small, bounded set of World Bank Open Data indicators (no key, CC BY 4.0).

Writes data/indicators.json (seed used by the graph) and data/indicators_manifest.json
(URLs, row counts, sha256). Not called at startup: the committed seed keeps the app offline.
Usage: python3 fetch_worldbank.py
"""
import json,urllib.request,pathlib,hashlib,datetime
BASE=pathlib.Path(__file__).resolve().parent/'data'
API='https://api.worldbank.org/v2/country/{c}/indicator/{i}?format=json&per_page=100&{q}'
# code: (capability it measures in the model, True if higher is better)
INDICATORS={
 'NY.GNP.PCAP.CD':('income',True),'NY.GDP.PCAP.KD.ZG':('income',True),
 'SL.GDP.PCAP.EM.KD':('productivity',True),
 'SE.LPV.PRIM':('human_capital',False),'SE.TER.ENRR':('human_capital',True),
 'GB.XPD.RSDV.GD.ZS':('innovation',True),'TX.VAL.TECH.MF.ZS':('innovation',True),
 'LP.LPI.OVRL.XQ':('infrastructure',True),'IT.NET.USER.ZS':('infrastructure',True),
 'NE.GDI.TOTL.ZS':('private_investment',True),
 'SL.EMP.VULN.ZS':('formal_employment',False),'SL.UEM.TOTL.ZS':('formal_employment',False),
 'GC.TAX.TOTL.GD.ZS':('tax_base',True),
 'EG.ELC.ACCS.RU.ZS':('rural_inclusion',True),
 'SI.POV.GINI':('household_income',False),
}
SERIES=['NY.GNP.PCAP.CD','NY.GDP.PCAP.KD.ZG']  # Colombia history 2010-2025 for the trajectory chart
ECON={'COL':'Colombia','XD':'High income','OED':'OECD members'}
def get(url):
 req=urllib.request.Request(url,headers={'User-Agent':'GovernGraph/0.2 civic research'})
 with urllib.request.urlopen(req,timeout=45) as r:b=r.read(2*1024**2)
 d=json.loads(b)
 if not isinstance(d,list) or len(d)<2:raise SystemExit('Unexpected response: '+url)
 return d[0],d[1] or [],hashlib.sha256(b).hexdigest()
rows=[];manifest=[]
def add(meta,data,url,kind,code):
 for r in data:
  if r['value'] is None:continue
  eid=r['country']['id'] if r['country']['id'] in ECON else {'CO':'COL','OE':'OED'}.get(r['country']['id'],r['countryiso3code'])
  if eid=='HIC':eid='XD'
  cap,hib=INDICATORS[code]
  rows.append({'id':f"{code}|{eid}|{r['date']}",'code':code,'indicator':r['indicator']['value'],'economy_id':eid,'economy':ECON[eid],
   'year':int(r['date']),'value':r['value'],'kind':kind,'capability':cap,'higher_is_better':hib,
   'source_id':'wb','source_url':url,'source_updated':meta.get('lastupdated'),'status':'official'})
for code in INDICATORS:
 url=API.format(c='COL;HIC;OED',i=code,q='mrnev=1');meta,data,sha=get(url);add(meta,data,url,'latest',code)
 manifest.append({'url':url,'rows':len(data),'sha256':sha})
for code in SERIES:
 url=API.format(c='COL',i=code,q='date=2010:2025');meta,data,sha=get(url);add(meta,data,url,'series',code)
 manifest.append({'url':url,'rows':len(data),'sha256':sha})
seen={};[seen.setdefault(r['id']+r['kind'],r) for r in rows];rows=sorted(seen.values(),key=lambda r:(r['code'],r['kind'],r['economy_id'],r['year']))
if len(rows)<40:raise SystemExit('Too few rows; not overwriting seed')
tmp=BASE/'indicators.json.tmp';tmp.write_text(json.dumps(rows,ensure_ascii=False,indent=1));tmp.replace(BASE/'indicators.json')
(BASE/'indicators_manifest.json').write_text(json.dumps({'fetched_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'license':'CC BY 4.0, World Bank Open Data','requests':manifest},indent=1))
print('Wrote',len(rows),'indicator rows')
