import pathlib,json,subprocess,base64,hashlib,concurrent.futures
p=pathlib.Path('.'); plan=json.loads((p/'replay-plan.json').read_text()); dest=p/'replay-deltas';dest.mkdir(exist_ok=True)
def get(x):
 c=x['commit'];l,n=x['level'],x['n']
 name=f'r4-owner-c{n:02d}-canonical-delta.jsonl' if l==1 else ('r4-owner-l3sy01-canonical-delta.jsonl' if n==19 else f'r4-owner-l{l}c{n:02d}-canonical-delta.jsonl')
 url='repos/kaicreator-mm/learn-kg/contents/docs/implementation/v0.1.1/full-source/'+name+'?ref='+c
 def api(u):return json.loads(subprocess.check_output(['gh','api',u],stderr=subprocess.PIPE))
 try:
  try:r=api(url)
  except subprocess.CalledProcessError:
   co=api('repos/kaicreator-mm/learn-kg/commits/'+c)
   paths=[f['filename'] for f in co['files'] if 'delta' in f['filename'] and f['filename'].endswith('.jsonl')]
   assert len(paths)==1,paths
   r=api('repos/kaicreator-mm/learn-kg/contents/'+paths[0]+'?ref='+co['sha'])
  b=base64.b64decode(r['content']);h=hashlib.sha256(b).hexdigest()
  assert not x['sha256'] or x['sha256']==h,(x,h)
  assert len(b)>0
  (dest/f'{l}-{n:02}.jsonl').write_bytes(b)
  return dict(x,path=r['path'],blob_sha=r['sha'],actual_sha256=h,rows=len(b.splitlines()),status='PASS')
 except Exception as e:return dict(x,status='HOLD',error=str(e))
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
 out=list(pool.map(get,plan))
(p/'replay-fetch-receipt.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps({'passed':sum(x['status']=='PASS' for x in out),'holds':[x for x in out if x['status']!='PASS']}),flush=True)
