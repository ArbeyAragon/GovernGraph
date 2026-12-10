"""Bounded unauthenticated staging download; not called by default."""
import json,urllib.request,pathlib,hashlib,shutil,datetime
base=pathlib.Path(__file__).resolve().parent/'data';url='https://www.datos.gov.co/resource/gdxc-w37w.json?$limit=2000'
if shutil.disk_usage(base).free<1024**3:raise SystemExit('Less than 1 GB free')
req=urllib.request.Request(url,headers={'User-Agent':'GovernGraph/0.1 civic research'})
with urllib.request.urlopen(req,timeout=45) as r: b=r.read(10*1024**2+1)
if len(b)>10*1024**2:raise SystemExit('Exceeded 10 MB cap')
rows=json.loads(b)
if not isinstance(rows,list) or not rows or len(rows)>=2000:raise SystemExit('Invalid or potentially truncated response; inspect pagination')
(base/'divipola_staging.json').write_bytes(b)
(base/'divipola_manifest.json').write_text(json.dumps({'url':url,'rows':len(rows),'sha256':hashlib.sha256(b).hexdigest(),'fetched_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'staging, not validated or joined'},indent=2))
print('Staged',len(rows),'records; validate schema before graph import.')
