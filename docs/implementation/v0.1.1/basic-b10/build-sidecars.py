"""Rebind B09 lexical relations to B10 and add four newly supported collocations."""
import collections,hashlib,json,pathlib
ROOT=pathlib.Path(__file__).resolve().parents[4];D=pathlib.Path(__file__).resolve().parent;B10=ROOT/'knowledge/v0.1.1/chinese-integrated-b10';V='0.1.1-hsk-integrated-b10'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ref(kind,owner,id):return dict(package_id='chinese',version=V,kind=kind,owner=owner,stable_id=id)
def rewrite(x):
 if isinstance(x,list):return [rewrite(v) for v in x]
 if isinstance(x,dict):
  if set(x)=={'package_id','version','kind','owner','stable_id'}:return {**x,'version':V}
  return {k:rewrite(v) for k,v in x.items()}
 return x
def main():
 base=json.loads((B10/'chinese.manifest.json').read_text());manifest_sha=sha(B10/'chinese.manifest.json');oldsem=json.loads((ROOT/'docs/implementation/v0.1.1/semantic-b09/semantic-relations.json').read_text());oldcol=json.loads((ROOT/'docs/implementation/v0.1.1/semantic-b09/collocations.json').read_text());inputs=json.loads((D/'candidate-inputs.json').read_text());rows=inputs['source_examples']
 records=[]
 for f in base['files']:
  if f['format']!='JSONL_RECORDS':continue
  records += list(map(json.loads,(B10/f['path']).read_text().splitlines()))
 byid={(r['kind'],r['stable_id']):r for r in records}
 def get(kind,id):return byid[(kind,id)]
 def find_example(text):
  x=next((r for r in rows if r['example']==text),None)
  if x:return dict(text=text,source={k:x[k] for k in ('source_path','source_sha256','json_pointer','source_status')})
  # Search the exact provenance pointers already attached to a B10 sense.
  for r in records:
   if r['kind']!='Sense':continue
   for p in r['provenance']:
    q=ROOT/p['source_path']
    if sha(q)!=p['source_sha256']:continue
    src=json.loads(q.read_text());z=src
    for part in p['json_pointer'][1:].split('/'):
     if not part:continue
     part=part.replace('~1','/').replace('~0','~');z=z[int(part)] if isinstance(z,list) else z[part]
    if isinstance(z,dict) and z.get('example')==text:return dict(text=text,source={k:p[k] for k in ('source_path','source_sha256','json_pointer','source_status')})
  raise ValueError('example not found '+text)
 sem=rewrite(oldsem);sem['version']=V;sem['manifest_sha256']=manifest_sha;sem['status']='CANDIDATE_OWNER_RESEARCH_SIDECAR'
 col=rewrite(oldcol);col['version']=V;col['manifest_sha256']=manifest_sha;col['status']='CANDIDATE_OWNER_RESEARCH_SIDECAR'
 specs=[('坐车','坐','H03.B10.SENSE.ZUO.TRANSPORT','车','H03.CORE.L073.SENSE',['下雨的话，我们坐车。','我们坐车或者走路都可以。'],'VERB_OBJECT'),('坐地铁','坐','H03.B10.SENSE.ZUO.TRANSPORT','地铁','H03.B04.L0335.SENSE',['我坐地铁上班。','我选择坐地铁。'],'VERB_OBJECT'),('看电视','看','H03.B10.SENSE.KAN.VIEWING','电视','H03.B01.Lb0d1474732f41d83.SENSE',['我晚上看电视。'],'VERB_OBJECT'),('看电影','看','H03.B10.SENSE.KAN.VIEWING','电影','H03.B01.Lf61c2ee0c45f8f1a.SENSE',['我们去看电影。','她和男朋友去看电影。'],'VERB_OBJECT')]
 new=[]
 for i,(phrase,head,hs,tail,ts,examples,pattern) in enumerate(specs,23):
  hl=get('Lexeme',{'坐':'H03.B03.L0298','看':'H03.CORE.L006'}[head]);tl=get('Lexeme',{'车':'H03.CORE.L073','地铁':'H03.B04.L0335','电视':'H03.B01.Lb0d1474732f41d83','电影':'H03.B01.Lf61c2ee0c45f8f1a'}[tail]);hsen=get('Sense',hs);tsen=get('Sense',ts)
  ev=[find_example(x) for x in examples]
  new.append(dict(id=f'B10.COL.{i:03d}',phrase=phrase,pattern=pattern,components=[dict(lexeme_ref=ref('Lexeme','H03',hl['stable_id']),sense_ref=ref('Sense','H03',hsen['stable_id']),form=head,part_of_speech='动词',gloss=hsen['gloss']),dict(lexeme_ref=ref('Lexeme','H03',tl['stable_id']),sense_ref=ref('Sense','H03',tsen['stable_id']),form=tail,part_of_speech='名词',gloss=tsen['gloss'])],project_example_attestations=len(ev),examples=ev,conditions=['在项目现有 HSK 原创例句中直接出现。','仅作为常用搭配候选，不声称来自大规模自然语料频次统计。'],negative_boundary='搭配不意味着词项合并；只使用新增的明确义项，不自动推广到其他宾语、语境或句法框架。',status='CANDIDATE_NOT_CANONICAL_RELATION'))
 col['collocations']=col['collocations']+new;col['counts']['collocation_candidates']=len(col['collocations']);col['counts']['project_example_attestations']=sum(x['project_example_attestations'] for x in col['collocations'])
 col['excluded_examples']=[dict(phrase='打电话/睡觉/上班/开车',reason='这些表达已作为完整 Lexeme 进入 B08；保留整体词项，不拆分内部字符或误连为普通动宾边。'),dict(phrase='告诉我地址',reason='地址已登记为 HOLD 词项/读音，但 word.json 的 POS 为 undefined，尚无 Sense；暂不建立语义搭配边。')]
 lexical=[]
 for form,id in [('打电话','H03.B01.Le90a93227b99f067'),('睡觉','H03.B03.L0195'),('上班','H03.B03.L0176'),('开车','H03.B03.L0098')]:
  l=get('Lexeme',id);s=next(r for r in records if r['kind']=='Sense' and r['lexeme_ref']['stable_id']==id);ev=[]
  for p in s['provenance']:
   q=ROOT/p['source_path'];raw=json.loads(q.read_text());z=raw
   for part in p['json_pointer'][1:].split('/'):
    if not part:continue
    part=part.replace('~1','/').replace('~0','~');z=z[int(part)] if isinstance(z,list) else z[part]
   if isinstance(z,dict) and isinstance(z.get('example'),str):ev.append(dict(text=z['example'],source={k:p[k] for k in ('source_path','source_sha256','json_pointer','source_status')}))
  lexical.append(dict(form=form,classification='LEXICALIZED_WHOLE_LEXEME',lexeme_ref=ref('Lexeme','H03',id),sense_ref=ref('Sense','H03',s['stable_id']),decomposition_allowed=False,examples=ev[:2],note='按整体词项消费；不自动拆成单字义或一般动宾关系。'))
 pending=dict(phrase='告诉我地址',status='HOLD_PENDING_POS_AND_SENSE',components=[dict(lexeme_ref=ref('Lexeme','H03','H03.B04.L0343'),form='告诉'),dict(lexeme_ref=ref('Lexeme','H03','H03.B10.L.ADDRESS'),form='地址',sense_ref=None)],reason='word.json 原词性为 undefined；B10 暂只登记地址词形/拼音，不创建 Sense。',evidence=[find_example('请告诉我地址。')])
 sempath=D/'semantic-relations.json';colpath=D/'collocations.json';lexpath=D/'lexicalized-expressions.json';pendpath=D/'pending-collocations.json'
 for p,x in [(sempath,sem),(colpath,col),(lexpath,dict(package_id='chinese',version=V,manifest_sha256=manifest_sha,status='CANDIDATE_OWNER_RESEARCH_SIDECAR',expressions=lexical)),(pendpath,dict(package_id='chinese',version=V,manifest_sha256=manifest_sha,status='HOLD',pending=[pending]))]:p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
 all_e=[e for r in sem['relations'] for e in r['source_examples']]+[e for r in col['collocations'] for e in r['examples']]+[e for r in lexical for e in r['examples']]+pending['evidence']
 result=dict(status='B10_SIDECARS_BUILT_CANDIDATE',base_manifest_sha256=manifest_sha,semantic_relation_candidates=len(sem['relations']),collocation_candidates=len(col['collocations']),collocation_example_attestations=col['counts']['project_example_attestations'],new_collocations=len(new),lexicalized_whole_expressions=len(lexical),pending_collocations=1,evidence_records=len(all_e),evidence_source_files=len({e['source']['source_path'] for e in all_e}),hashes={p.name:sha(p) for p in (sempath,colpath,lexpath,pendpath)})
 (D/'sidecar-build-results.json').write_text(json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
