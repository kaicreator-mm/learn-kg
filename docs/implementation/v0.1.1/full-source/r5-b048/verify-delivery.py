"""Actual fresh extraction and end-to-end checks on exact archive content."""
import pathlib,json,hashlib,subprocess,sys,tempfile,zipfile,os
P=pathlib.Path;R=P(__file__).resolve().parent
sha=lambda p:hashlib.sha256(P(p).read_bytes()).hexdigest()
m=json.loads((R/'manifest.json').read_text())
for p,h in m['files'].items():assert (R/p).resolve().is_relative_to(R) and sha(R/p)==h,p
assert set(str(p.relative_to(R)) for p in R.rglob('*') if p.is_file())==set(m['files'])|{'manifest.json'}
def call(root,*a):
 return json.loads(subprocess.check_output([sys.executable,*a],cwd=root,env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1'),text=True))
out={'canonical':call(R,'verify-canonical.py','canonical'),'navigation':call(R/'r5-b044','r5_unified_navigation.py','selftest'),'learning':call(R/'learning','learning_cli.py','selftest'),'vocabulary':call(R/'r5-b035','r5_l4_vocab_practice_query.py','selftest'),'context':call(R/'r5-b031','r5_l4_context_query.py','selftest')}
with tempfile.TemporaryDirectory(prefix='hsk-fresh-') as td:
 for name,script in [('hsk1-4-v3','r5_d1234_portable_v3.py'),('hsk5','l56_portable.py'),('hsk6','l56_portable.py')]:
  root=P(td)/name;root.mkdir()
  with zipfile.ZipFile(R/'packages'/(name+'.zip')) as z:
   assert z.testzip() is None;z.extractall(root)
  out[name]=call(root,script,'selftest')
a=json.loads((R/'r5-b048/aux79.json').read_text());t=json.loads((R/'r5-b048/topic-members.json').read_text())
assert len(a['vocabulary'])==5600 and {r['ordinal'] for r in a['vocabulary']}==set(range(5401,11001))
assert len(a['characters']['READ'])==1148 and len(a['characters']['WRITE'])==500 and len(a['tasks'])==30
assert t['counts']=={'4':77,'5':72,'6':68,'7-9':92}
assert sum('HOLD' in r['status'] for r in t['groups']['7-9'])==1
out['auxiliary']=a['counts'];out['topics']=t['counts'];out['manifest_files_verified']=len(m['files']);out['status']='PASS_FRESH_UNIFIED_RESEARCH_DELIVERY'
print(json.dumps(out,ensure_ascii=False,indent=2))
