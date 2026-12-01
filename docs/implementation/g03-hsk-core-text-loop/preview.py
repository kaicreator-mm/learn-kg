"""G04/V02 preflight of the new original readable package, not approval."""
import hashlib,json,sys
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2];sys.path.insert(0,str(R))
from tools.knowledge_import.importer import Importer,ManifestPin
P=R/'knowledge/v0.1.0/chinese-confirmation-text-v01';mf=P/'chinese.manifest.json'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pin(p):return dict(path=p.relative_to(R).as_posix(),sha256=sha(p))
m=json.loads(mf.read_text());k=(m['package_id'],m['version']);assert m['rights']=='HOLD' and not m['qualification_receipt_refs'] and not m['dependencies']
files=[pin(mf),pin(H/'lesson.json')]+[pin(P/x['path']) for x in m['files']]
for x in m['files']:assert sha(P/x['path'])==x['sha256']
contracts=[pin(R/x) for x in ('docs/implementation/db01/canonical.schema.json','docs/implementation/db01/mapping-contract.json','docs/implementation/if01/interface-contract.json','tools/knowledge_import/importer.py')]
im=Importer(R,mode='research',catalog={k:ManifestPin(mf.relative_to(R).as_posix(),sha(mf))})
try:
 r=im.run(k);assert len(r['packages'])==1 and r['packages'][0]['records']==54 and r['packages'][0]['typed_refs']==103
 assert all(c.execute('PRAGMA query_only').fetchone()==(1,) and not any(x[2] for x in c.execute('PRAGMA database_list')) for c in im.connections.values())
finally:im.close()
assert not im.connections
out=dict(status='G04_V02_PREPARATION_ORIGINAL_SLICE_ONLY_NOT_FROZEN_NOT_APPROVED',subject='HSK',files=files,contracts=contracts,actual=r,closed=True,rights='HOLD',full_release_manifest='NOT_GRANTED',audio='SEPARATE_LICENSED_REFERENCE_CANDIDATE_NOT_INCLUDED')
(H/'preview-results.json').write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+'\n');print('PREVIEW standalone original package 54/103; no persistence or release')
